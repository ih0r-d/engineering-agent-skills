"""Inspect release tags or preview and apply bounded tag changes."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import os
import re
import shlex
import subprocess
import sys

import package_skills as packaging
import skills
from release_plan import (Plan, plan_for_revision, preparation_metadata, target_from_tag, verify_main_revision,
                          verify_preparation_source)
from skills import SkillError, version_parts
from versioning import baseline_snapshot, git

TAG_PREFIX = "refs/tags/"


@dataclass(frozen=True)
class Origin:
    branch: str
    tip: str
    tags: dict[str, TagRef]


@dataclass(frozen=True)
class TagRef:
    object_id: str
    peeled: str
    kind: str


@dataclass(frozen=True)
class TagEntry:
    tag: str
    local: TagRef | None
    remote: TagRef | None

    @property
    def status(self) -> str:
        if self.local and self.remote:
            return "synchronized" if self.local == self.remote else "conflict"
        return "local-only" if self.local else "remote-only"


def remote_name(name: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]*", name):
        raise SkillError("Use a configured Git remote name")
    git("remote", "get-url", name)
    return name


def require_same_remote(remote: str) -> None:
    fetch = git("remote", "get-url", "--all", remote).decode().splitlines()
    push = git("remote", "get-url", "--push", "--all", remote).decode().splitlines()
    if len(fetch) != 1 or fetch != push:
        raise SkillError(f"Configure one identical fetch and push URL for {remote}")


def network_git(args: list[str], *, config: dict[str, str] | None = None) -> str:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_ALLOW_PROTOCOL": "https:ssh:file"}
    if config:
        env["GIT_CONFIG_COUNT"] = str(len(config))
        for index, (key, value) in enumerate(config.items()):
            env[f"GIT_CONFIG_KEY_{index}"] = key
            env[f"GIT_CONFIG_VALUE_{index}"] = value
    return subprocess.run(["git", *args], cwd=skills.REPOSITORY, env=env, capture_output=True,
                          check=True, text=True, timeout=30).stdout


def read_remote_refs(remote: str, *, default_branch: bool = False) -> tuple[str, dict[str, str]]:
    args = ["ls-remote", "--symref", "--", remote, "HEAD", "refs/tags/*"] if default_branch else [
        "ls-remote", "--", remote, "refs/tags/*"]
    try:
        output = network_git(args)
    except (subprocess.SubprocessError, OSError) as error:
        raise SkillError(f"Could not read {remote} refs. Check the remote URL and Git access.") from error
    refs = {}
    branch = ""
    for line in output.splitlines():
        value, separator, ref = line.partition("\t")
        if separator and ref == "HEAD" and not branch and value.startswith("ref: refs/heads/"):
            branch = value.removeprefix("ref: refs/heads/")
        elif (separator and (ref == "HEAD" or ref.startswith(TAG_PREFIX))
              and re.fullmatch(r"[0-9a-f]{40}", value) and ref not in refs):
            refs[ref] = value
        else:
            raise SkillError(f"{remote} returned incomplete or duplicate refs")
    if any(ref.endswith("^{}") and ref[:-3] not in refs for ref in refs):
        raise SkillError(f"{remote} returned a peeled tag without its ref")
    return branch, refs


def remote_inventory(remote: str, refs: dict[str, str] | None = None) -> dict[str, TagRef]:
    if refs is None:
        _, refs = read_remote_refs(remote)
    tags = {}
    for ref, oid in refs.items():
        if ref.startswith(TAG_PREFIX) and not ref.endswith("^{}"):
            peeled = refs.get(ref + "^{}")
            tags[ref.removeprefix(TAG_PREFIX)] = TagRef(oid, peeled or oid,
                                                       "annotated" if peeled else "lightweight")
    return tags


def read_origin() -> Origin:
    require_same_remote("origin")
    branch, refs = read_remote_refs("origin", default_branch=True)
    if not branch or "HEAD" not in refs:
        raise SkillError("Could not determine the default branch and its commit at origin")
    return Origin(branch, refs["HEAD"], remote_inventory("origin", refs))


def require_clean() -> None:
    if git("status", "--porcelain=v1", "--untracked-files=all"):
        raise SkillError("Start with a clean working tree and index")


def local_inventory() -> dict[str, TagRef]:
    records = git("for-each-ref", "--format=%(refname)%09%(objectname)%09%(objecttype)%09%(symref)",
                  TAG_PREFIX)
    tags = {}
    for line in records.decode().splitlines():
        ref, obj, kind, symref = line.split("\t")
        peeled = git("rev-parse", f"{ref}^{{}}").decode().strip() if kind == "tag" else obj
        label = "symbolic" if symref else "annotated" if kind == "tag" else "lightweight"
        tags[ref.removeprefix(TAG_PREFIX)] = TagRef(obj, peeled, label)
    return tags


def check_conflicts(plan: Plan, local: dict[str, TagRef], origin: Origin) -> None:
    for target in plan.targets:
        tag = target.tag
        for label, refs in (("local", local), ("origin", origin.tags)):
            if any(other.startswith(tag + "/") or tag.startswith(other + "/") for other in refs):
                raise SkillError(f"Tag {tag} conflicts with the {label} ref namespace")
            ref = refs.get(tag)
            if ref and (ref.kind != "annotated" or ref.peeled != plan.commit):
                raise SkillError(f"Tag {tag} at {label} must be annotated and peel to {plan.commit}")
        if tag in local and tag in origin.tags and local[tag] != origin.tags[tag]:
            raise SkillError(f"Conflicting local and origin identities for {tag}")


def write_tags(plan: Plan, local: dict[str, TagRef], origin: Origin) -> dict[str, TagRef]:
    require_clean()
    missing = [target for target in plan.targets if target.tag not in local and target.tag not in origin.tags]
    if not missing:
        return local
    tagger = git("var", "GIT_COMMITTER_IDENT").decode().strip()
    commands = ["start"]
    created = {}
    for target in plan.targets:
        if target.tag in local:
            commands.append(f"verify {TAG_PREFIX}{target.tag} {local[target.tag].object_id}")
    for target in missing:
        annotation = f"object {plan.commit}\ntype commit\ntag {target.tag}\ntagger {tagger}\n\nRelease {target.title}\n"
        obj = git("mktag", input_data=annotation.encode()).decode().strip()
        created[target.tag] = TagRef(obj, plan.commit, "annotated")
        commands.append(f"create {TAG_PREFIX}{target.tag} {obj}")
    git("update-ref", "-m", "Prepare release tags", "--no-deref", "--stdin",
        input_data=("\n".join([*commands, "prepare", "commit"]) + "\n").encode())
    return local | created


def plan_tags(revision: str, mode: str, names: list[str], all_skills: bool, origin: Origin) -> Plan:
    plan = plan_for_revision(revision, mode, names, all_skills)
    try:
        verify_main_revision(plan.commit, origin.tip)
    except SkillError as error:
        raise SkillError("The release source must be reachable from the origin default branch. Fetch origin and retry.") from error
    has_changelog = git("ls-tree", plan.commit, "--", "CHANGELOG.md")
    text = git("show", f"{plan.commit}:CHANGELOG.md").decode() if has_changelog else ""
    metadata = preparation_metadata(text)
    if metadata is None:
        raise SkillError("New release tags require the merged release preparation revision")
    verify_preparation_source(metadata["source"], plan.commit)
    if any(metadata["versions"].get(target.skill or "toolkit") != target.version for target in plan.targets):
        raise SkillError("Selected tags must match versions in the merged release preparation")
    return plan


def describe(plan: Plan, origin: Origin, local: dict[str, TagRef],
             mode: str, all_skills: bool, created: set[str]) -> str:
    lines = [f"Source: {plan.commit}", f"Dispatch from: {origin.branch}"]
    pending = []
    for target in plan.targets:
        tag = target.tag
        state = ("already at origin" if tag in origin.tags else "created locally" if tag in created
                 else "already local" if tag in local else "would create locally")
        lines.append(f"  {tag}: {state}")
        if tag not in origin.tags:
            pending.append(tag)
    if not pending:
        command = "(all tags already at origin)"
    elif not all(tag in local for tag in pending):
        command = "(run tag preparation with --apply to obtain object IDs for new tags)"
    else:
        command = shlex.join(["git", "push", "--atomic", "--no-follow-tags", "--no-mirror",
                              *(f"--force-with-lease={TAG_PREFIX}{tag}:" for tag in pending),
                              "--", "origin", *(f"{local[tag].object_id}:{TAG_PREFIX}{tag}" for tag in pending)])
    lines.extend(["", f"Atomic push: {command}", "", f"mode: {mode}", f"revision: {plan.commit}",
                  "skills: " + ("" if all_skills else ",".join(t.skill for t in plan.targets if t.skill)),
                  f"all_skills: {str(all_skills).lower()}", "publish: true", "attest: false", "recover_drafts: ",
                  "approved_tags: " + ",".join(target.tag for target in plan.targets)])
    return "\n".join(lines)


def inventory(remote: str) -> list[TagEntry]:
    local = local_inventory()
    upstream = remote_inventory(remote)
    return [TagEntry(tag, local.get(tag), upstream.get(tag)) for tag in sorted(local.keys() | upstream.keys())]


def filter_tags(entries: list[TagEntry], *, version: str | None, skill: str | None,
                product: bool, commit: str | None) -> list[TagEntry]:
    selected = []
    for entry in entries:
        if version or skill or product:
            try:
                target = target_from_tag(entry.tag)
            except SkillError:
                continue
            if (target is None or (version and target.version != version)
                    or (skill and target.skill != skill) or (product and target.skill is not None)):
                continue
        if commit and not any(ref and ref.peeled == commit for ref in (entry.local, entry.remote)):
            continue
        selected.append(entry)
    return selected


def describe_inventory(entries: list[TagEntry]) -> str:
    def describe_ref(ref: TagRef | None) -> str:
        return f"{ref.kind} {ref.object_id}, peeled {ref.peeled}" if ref else "absent"

    return "\n".join(
        f"{entry.tag} [{entry.status}]\n  local:  {describe_ref(entry.local)}"
        f"\n  remote: {describe_ref(entry.remote)}" for entry in entries
    ) or "No tags match the selection."


def resolve_source(revision: str) -> str:
    try:
        return git("rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}").decode().strip()
    except SkillError as error:
        raise SkillError(f"Cannot resolve {revision!r}. Choose a local Git commit, branch, or tag.") from error


def deletion_selection(entries: list[TagEntry], revision: str, version: str | None,
                       names: list[str]) -> tuple[str, list[TagEntry]]:
    commit, snapshot = baseline_snapshot(revision)
    if snapshot.catalog["version"] is None:
        raise SkillError("The selected source catalog predates release version metadata")
    managed = {f"v{snapshot.catalog['version']}"} | {
        f"{skill}/v{package.version}" for skill, package in snapshot.packages.items() if package.version
    }
    if names:
        if len(set(names)) != len(names) or set(names) - managed:
            raise SkillError("Explicit tags must be unique release identities in the selected source catalog")
        selected = [entry for entry in entries if entry.tag in names]
        missing = set(names) - {entry.tag for entry in selected}
        if missing:
            raise SkillError("Selected tags are absent locally and remotely: " + ", ".join(sorted(missing)))
    else:
        selected = [entry for entry in filter_tags(entries, version=version, skill=None, product=False,
                                                  commit=commit) if entry.tag in managed]
    if not selected:
        raise SkillError("No release tags match the selected version and source commit")
    for entry in selected:
        if entry.status == "conflict":
            raise SkillError(f"Conflicting identities for {entry.tag}\n{describe_inventory([entry])}")
        if any(ref and (ref.kind != "annotated" or ref.peeled != commit)
               for ref in (entry.local, entry.remote)):
            raise SkillError(f"{entry.tag} must be annotated and peel to {commit}\n{describe_inventory([entry])}")
    return commit, selected


def remote_delete_args(remote: str, refs: dict[str, TagRef]) -> list[str]:
    return ["push", "--atomic", "--no-follow-tags", "--no-mirror",
            *(f"--force-with-lease={TAG_PREFIX}{tag}:{ref.object_id}" for tag, ref in refs.items()),
            "--", remote, *(f":{TAG_PREFIX}{tag}" for tag in refs)]


def apply_delete(remote: str, local_refs: dict[str, TagRef], remote_refs: dict[str, TagRef],
                 *, verify_remote: set[str]) -> None:
    current = local_inventory()
    if any(current.get(tag) != ref for tag, ref in local_refs.items()):
        raise SkillError("Local tag identities changed after planning. Inspect the inventory before retrying.")
    if remote_refs:
        try:
            network_git(remote_delete_args(remote, remote_refs))
        except (subprocess.SubprocessError, OSError):
            raise SkillError("Atomic remote deletion failed or could not be confirmed. Check tag protection, "
                             "permissions, and remote tag identities. Local deletion did not run.") from None
    if verify_remote:
        try:
            remaining = remote_inventory(remote).keys() & verify_remote
        except SkillError as error:
            raise SkillError("Remote verification failed after the push. Inspect the remote before retrying. "
                             "Local deletion did not run.") from error
        if remaining:
            raise SkillError("Remote tags remain: " + ", ".join(sorted(remaining)) + ". Local deletion did not run.")
        if remote_refs:
            print("Verified remote deletion: " + ", ".join(remote_refs))
    if local_refs:
        commands = ["start",
                    *(f"delete {TAG_PREFIX}{tag} {ref.object_id}" for tag, ref in local_refs.items()),
                    "prepare", "commit"]
        try:
            git("update-ref", "-m", "Delete approved release tags", "--no-deref", "--stdin",
                input_data=("\n".join(commands) + "\n").encode())
        except SkillError as error:
            detail = " after verified remote deletion" if remote_refs else ""
            raise SkillError(f"Local tag transaction failed{detail}. Inspect the inventory before retrying: {error}") from error
        if local_inventory().keys() & local_refs.keys():
            raise SkillError("Selected local tags still exist after deletion. Inspect the inventory before retrying.")
        print("Verified local deletion: " + ", ".join(local_refs))


def manage_tags(operation: str) -> int:
    parser = argparse.ArgumentParser(prog=f"{sys.argv[0]} {operation}")
    if operation == "list":
        parser.add_argument("--version", help="Stable release version")
        parser.add_argument("--rev", help="Filter by peeled source revision")
        group = parser.add_mutually_exclusive_group()
        group.add_argument("--skill", help="Filter by skill ID")
        group.add_argument("--product", action="store_true", help="Show toolkit release tags")
        parser.add_argument("--remote", default="origin", help="Configured Git remote name")
    else:
        parser.add_argument("--rev", required=True, help="Source revision the tags must peel to")
        selection = parser.add_mutually_exclusive_group(required=True)
        selection.add_argument("--version", help="Stable release version from the source catalog")
        selection.add_argument("--tag", action="append", default=[], help="Exact tag name; repeat to select several")
        parser.add_argument("--local", action="store_true", help="Select local refs for deletion")
        parser.add_argument("--remote", action="store_true", help="Select remote refs for deletion")
        parser.add_argument("--remote-name", default="origin", help="Configured Git remote name")
        action = parser.add_mutually_exclusive_group()
        action.add_argument("--apply", action="store_true", help="Authorize deletion of the selected refs")
        action.add_argument("--dry-run", action="store_true", help="Preview the deletion (default)")
    args = parser.parse_args(sys.argv[2:])
    try:
        if args.version is not None:
            version_parts(args.version)
        if operation == "list":
            commit = resolve_source(args.rev) if args.rev else None
            print(describe_inventory(filter_tags(inventory(remote_name(args.remote)), version=args.version,
                                                 skill=args.skill, product=args.product, commit=commit)))
            return 0
        if not (args.local or args.remote):
            raise SkillError("Select --local, --remote, or both")
        remote = remote_name(args.remote_name)
        require_same_remote(remote)
        commit, entries = deletion_selection(inventory(remote), args.rev, args.version, args.tag)
        local_refs = {entry.tag: entry.local for entry in entries if args.local and entry.local}
        remote_refs = {entry.tag: entry.remote for entry in entries if args.remote and entry.remote}
        if not (local_refs or remote_refs):
            raise SkillError("Selected tags are absent from the requested deletion sides")
        print(f"Deletion plan at {commit} ({remote})\n{describe_inventory(entries)}", flush=True)
        if local_refs:
            print("Local transaction: " + ", ".join(f"{TAG_PREFIX}{tag}@{ref.object_id}"
                                                    for tag, ref in local_refs.items()), flush=True)
        if remote_refs:
            print("Remote transaction: " + shlex.join(["git", *remote_delete_args(remote, remote_refs)]), flush=True)
        print("Before deleting public tags, verify associated published releases and drafts.", flush=True)
        if args.apply:
            verify_remote = {entry.tag for entry in entries} if args.remote else set()
            apply_delete(remote, local_refs, remote_refs, verify_remote=verify_remote)
        else:
            print("Dry run. No refs changed.")
    except (SkillError, OSError, KeyError, TypeError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    return 0


def main() -> int:
    if sys.argv[1:2] in (["list"], ["delete"]):
        return manage_tags(sys.argv[1])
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
        plan = plan_tags(args.rev, args.mode, args.skill, args.all_skills, origin)
        local = local_inventory()
        check_conflicts(plan, local, origin)
        prepared = write_tags(plan, local, origin) if args.apply else local
        print(describe(plan, origin, prepared, args.mode, args.all_skills, prepared.keys() - local.keys()))
    except (SkillError, OSError, KeyError, TypeError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
