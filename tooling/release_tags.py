"""Preview or atomically create local annotated release tags."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import os
import re
import shlex
import subprocess
import sys

import package_skills as packaging
import release
import skills
from github_release import GitHub, SHA
from skills import SkillError
from versioning import git

GITHUB_ORIGIN = re.compile(r"(?:git@github\.com:|ssh://git@github\.com/|https://github\.com/)"
                           r"([A-Za-z0-9-]+/[A-Za-z0-9_.-]+?)(?:\.git)?/?")
TAG_PREFIX = "refs/tags/"


@dataclass(frozen=True)
class Origin:
    repository: str
    branch: str
    tip: str
    tags: dict[str, str]


def repository_from_origin() -> str:
    urls = [git("remote", "get-url", *args, "--all", "origin").decode().splitlines() for args in ((), ("--push",))]
    matches = [GITHUB_ORIGIN.fullmatch(value[0]) if len(value) == 1 else None for value in urls]
    if not all(matches) or matches[0][1].lower() != matches[1][1].lower():
        raise SkillError("Configure one GitHub repository as both the fetch and push URL for origin")
    return matches[0][1]


def read_origin() -> Origin:
    repository = repository_from_origin()
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_ALLOW_PROTOCOL": "https:ssh"}
    try:
        result = subprocess.run(["git", "ls-remote", "--symref", "origin", "HEAD", "refs/tags/*"],
                                cwd=skills.REPOSITORY, env=env, capture_output=True, check=True,
                                text=True, timeout=30)
    except (subprocess.SubprocessError, OSError) as error:
        raise SkillError("Could not read origin refs. Check the origin URL and Git access.") from error
    refs = {}
    branch = ""
    for line in result.stdout.splitlines():
        value, ref = line.split("\t", 1)
        if ref == "HEAD" and value.startswith("ref: refs/heads/"):
            branch = value.removeprefix("ref: refs/heads/")
        elif SHA.fullmatch(value) and ref not in refs:
            refs[ref] = value
        else:
            raise SkillError("Origin returned incomplete or duplicate refs")
    if not branch or "HEAD" not in refs:
        raise SkillError("Could not determine the default branch and its commit at origin")
    tags = {ref.removeprefix(TAG_PREFIX): refs.get(ref + "^{}", oid) for ref, oid in refs.items()
            if ref.startswith(TAG_PREFIX) and not ref.endswith("^{}")}
    return Origin(repository, branch, refs["HEAD"], tags)


def require_clean() -> None:
    if git("status", "--porcelain=v1", "--untracked-files=all"):
        raise SkillError("Start with a clean working tree and index")


def local_tags() -> dict[str, tuple[str, str]]:
    records = git("for-each-ref", "--format=%(refname) %(objectname) %(objecttype)", TAG_PREFIX)
    tags = {}
    for line in records.decode().splitlines():
        ref, obj, kind = line.split()
        commit = obj if kind == "commit" else git("rev-parse", f"{ref}^{{}}").decode().strip()
        tags[ref.removeprefix(TAG_PREFIX)] = (obj, commit)
    return tags


def check_conflicts(plan: release.Plan, local: dict[str, tuple[str, str]], origin: Origin) -> None:
    for target in plan.targets:
        tag = target.tag
        for label, refs in (("local", local), ("origin", origin.tags)):
            if any(other.startswith(tag + "/") or tag.startswith(other + "/") for other in refs):
                raise SkillError(f"Tag {tag} conflicts with the {label} ref namespace")
        if tag in local and local[tag][1] != plan.commit:
            raise SkillError(f"Local tag {tag} already points to a different object")
        if tag in origin.tags and origin.tags[tag] != plan.commit:
            raise SkillError(f"Origin tag {tag} already points to a different object")


def write_tags(plan: release.Plan, local: dict[str, tuple[str, str]], origin: Origin) -> None:
    require_clean()
    missing = [target for target in plan.targets if target.tag not in local and target.tag not in origin.tags]
    if not missing:
        return
    tagger = git("var", "GIT_COMMITTER_IDENT").decode().strip()
    commands = ["start"]
    for target in plan.targets:
        if target.tag in local:
            commands.append(f"verify {TAG_PREFIX}{target.tag} {local[target.tag][0]}")
    for target in missing:
        annotation = f"object {plan.commit}\ntype commit\ntag {target.tag}\ntagger {tagger}\n\nRelease {target.title}\n"
        obj = git("mktag", input_data=annotation.encode()).decode().strip()
        commands.append(f"create {TAG_PREFIX}{target.tag} {obj}")
    git("update-ref", "-m", "Prepare release tags", "--stdin",
        input_data=("\n".join([*commands, "prepare", "commit"]) + "\n").encode())


def plan_tags(revision: str, mode: str, names: list[str], all_skills: bool,
              origin: Origin, remote: GitHub) -> release.Plan:
    plan = release.plan_for_revision(revision, mode, names, all_skills)
    try:
        git("merge-base", "--is-ancestor", plan.commit, origin.tip)
    except SkillError as error:
        raise SkillError("The release source must be reachable from the origin default branch. Fetch origin and retry.") from error
    history = release.released_history(remote)
    release.check_plan(plan, history, origin.tags.get)
    for target in plan.targets:
        record = history.releases.get(target.tag)
        if record and release.marker(record.get("body"), target.tag)[0] != plan.commit:
            raise SkillError(f"Existing release {target.tag} records a different source commit")
    return plan


def describe(plan: release.Plan, origin: Origin, local: dict[str, tuple[str, str]],
             mode: str, all_skills: bool, applied: bool) -> str:
    lines = [f"Source: {plan.commit}", f"Dispatch from: {origin.branch}"]
    pending = []
    for target in plan.targets:
        present = target.tag in origin.tags
        state = ("already at origin" if present else "already local" if target.tag in local
                 else "created locally" if applied else "would create locally")
        lines.append(f"  {target.tag}: {state}")
        if not present:
            pending.append(TAG_PREFIX + target.tag)
    command = shlex.join(["git", "push", "--atomic", "origin", *pending]) if pending else "(all tags already at origin)"
    lines.extend(["", f"Atomic push: {command}", "", f"mode: {mode}", f"revision: {plan.commit}",
                  "skills: " + ("" if all_skills else ",".join(t.skill for t in plan.targets if t.skill)),
                  f"all_skills: {str(all_skills).lower()}", "publish: true", "attest: false", "recover_drafts: ",
                  "approved_tags: " + ",".join(target.tag for target in plan.targets)])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=packaging.MODES)
    parser.add_argument("--rev", required=True, help="Committed source revision")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--skill", action="append", default=[])
    selection.add_argument("--all-skills", action="store_true")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--apply", action="store_true", help="Create missing local tags")
    action.add_argument("--dry-run", action="store_true", help="Preview without writing (default)")
    args = parser.parse_args()
    try:
        require_clean()
        origin = read_origin()
        remote = GitHub(origin.repository, os.environ.get("GH_TOKEN", ""), public=True)
        plan = plan_tags(args.rev, args.mode, args.skill, args.all_skills, origin, remote)
        local = local_tags()
        check_conflicts(plan, local, origin)
        if args.apply:
            write_tags(plan, local, origin)
        print(describe(plan, origin, local, args.mode, args.all_skills, args.apply))
    except (SkillError, OSError, KeyError, TypeError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
