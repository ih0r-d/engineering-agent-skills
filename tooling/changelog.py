"""Render explicit, published-baseline ranges with git-cliff."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys

import skills
from github_release import GitHub
from skills import SkillError, version_parts
from versioning import git

CONFIG = Path(__file__).resolve().parents[1] / "cliff.toml"

GITHUB_ORIGIN = re.compile(r"(?:git@github\.com:|ssh://git@github\.com/|https://github\.com/)"
                           r"([A-Za-z0-9-]+/[A-Za-z0-9_.-]+?)(?:\.git)?/?")


def github_repository() -> str:
    urls = [git("remote", "get-url", *args, "--all", "origin").decode().splitlines()
            for args in ((), ("--push",))]
    matches = [GITHUB_ORIGIN.fullmatch(value[0]) if len(value) == 1 else None for value in urls]
    if not all(matches) or matches[0][1].lower() != matches[1][1].lower():
        raise SkillError("Configure one GitHub repository as both the fetch and push URL for origin")
    return matches[0][1]


def skill_paths(revision_range: str, skill: str, current_path: str) -> set[str]:
    paths = {current_path}
    # A relocation touches SKILL.md even when its bytes are unchanged. Finding
    # these paths also covers intermediate category locations and the flat layout.
    files = git("log", "--full-history", "--no-renames", "--format=", "--name-only", "-z", revision_range,
                "--", f":(glob)skills/*/{skill}/SKILL.md", f":(literal)skills/{skill}/SKILL.md")
    paths.update(os.fsdecode(path).removesuffix("/SKILL.md") for path in files.split(b"\0") if path)
    return paths


def render_changes(commit: str, base: str | None, *, skill: str | None = None, path: str = "") -> str:
    if base == commit:
        return ""
    revision_range = f"{base}..{commit}" if base else commit
    command = ["git-cliff", "--config", str(CONFIG), "--repository", str(skills.REPOSITORY),
               "--offline", "--no-exec", "--strip", "all"]
    if skill:
        for directory in sorted(skill_paths(revision_range, skill, path)):
            command.extend(["--include-path", directory + "/**"])
    # Exclude ambient git-cliff overrides and credentials from changelog rendering.
    env = {key: value for key, value in os.environ.items()
           if not key.startswith("GIT_CLIFF") and not key.endswith("_TOKEN")}
    try:
        result = subprocess.run([*command, "--", revision_range], cwd=skills.REPOSITORY, env=env,
                                capture_output=True, check=True, text=True, timeout=60)
    except FileNotFoundError as error:
        raise SkillError("Install git-cliff 2.14.2 to generate changelogs and prepare release notes") from error
    except subprocess.SubprocessError as error:
        raise SkillError(f"git-cliff could not render the selected history {revision_range}") from error
    return result.stdout.strip()


def toolkit_changelog(revision: str, history) -> str:
    from release import Target, published_before, target_from_tag

    ancestors = set(git("rev-list", revision).decode().splitlines())
    published = [(target_from_tag(tag).version, record) for tag, record in history.published.items()
                 if target_from_tag(tag).skill is None and record.commit in ancestors]
    lines = ["# Changelog", "", "This changelog records published toolkit releases.", ""]
    if not published:
        lines.append("No toolkit releases have been published.")
    for version, record in sorted(published, key=lambda item: version_parts(item[0]), reverse=True):
        baseline = published_before(Target(None, version), record.commit, history)
        changes = render_changes(record.commit, baseline.commit if baseline else None)
        lines.extend([f"## {version}", "", f"Source commit `{record.commit}`.", "",
                      changes or "No Conventional Commits in this range.", ""])
    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    from release import released_history
    from release_candidate import read_candidate, render, source_file
    from versioning import baseline_snapshot

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rev", required=True, help="Committed candidate or upper bound for legacy published history")
    parser.add_argument("--check", action="store_true", help="Verify CHANGELOG.md without writing it")
    args = parser.parse_args()
    try:
        revision = git("rev-parse", "--verify", "--end-of-options", f"{args.rev}^{{commit}}").decode().strip()
        remote = GitHub(github_repository(), os.environ.get("GH_TOKEN", ""), public=True)
        history = released_history(remote)
        prepared = read_candidate(source_file(revision, "CHANGELOG.md"))
        text = (render(prepared, baseline_snapshot(revision)[1], history) if prepared else
                toolkit_changelog(revision, history))
        output = skills.REPOSITORY / "CHANGELOG.md"
        if args.check:
            if output.read_text(encoding="utf-8") != text:
                raise SkillError("CHANGELOG.md differs from verified release history. Check the selected revision.")
            print("PASS: CHANGELOG.md matches verified release history")
        else:
            output.write_text(text, encoding="utf-8")
            print("Wrote CHANGELOG.md from verified release history")
    except (SkillError, OSError, KeyError, TypeError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
