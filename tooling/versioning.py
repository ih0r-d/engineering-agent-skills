
#!/usr/bin/env python3
"""Manage toolkit and skill versions and compare local Git baselines."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from typing import Any

import skills

INCREMENTS = ("major", "minor", "patch")


def increment(version: str, kind: str) -> str:
    parts = list(skills.version_parts(version))
    if kind not in INCREMENTS:
        raise skills.SkillError(f"Unknown increment {kind!r}")
    index = INCREMENTS.index(kind)
    parts[index] += 1
    parts[index + 1:] = [0] * (2 - index)
    return ".".join(map(str, parts))


def bump_catalog(catalog: dict[str, Any], args: argparse.Namespace) -> list[tuple[str, str, str]]:
    entries = {entry["id"]: entry for _, entry in skills.catalog_entries(catalog)}
    if args.product:
        targets = [(catalog["name"], catalog)]
    else:
        selected = list(entries) if args.all_skills else args.skill
        if not selected or len(selected) != len(set(selected)):
            raise skills.SkillError("Select at least one skill and specify each skill only once")
        unknown = sorted(set(selected) - entries.keys())
        if unknown:
            raise skills.SkillError(f"Unknown skill IDs: {', '.join(unknown)}")
        targets = [(name, entry) for name, entry in entries.items() if name in selected]

    changes = []
    for name, entry in targets:
        before = entry["version"]
        after = increment(before, args.increment)
        changes.append((name, before, after))
        entry["version"] = after
    return changes


def apply_bump(args: argparse.Namespace) -> list[tuple[str, str, str]]:
    path = skills.CATALOG
    if args.dry_run:
        return bump_catalog(skills.read_catalog(), args)

    # The exclusively created sibling doubles as a lock for concurrent bump commands.
    staged = path.with_name(f".{path.name}.tmp")
    try:
        stream = staged.open("xb")
    except FileExistsError as error:
        raise skills.SkillError(f"Another bump may be in progress: {staged.name} already exists") from error
    try:
        with stream:
            original = path.read_bytes()
            catalog = skills.parse_catalog(original)
            changes = bump_catalog(catalog, args)
            data = json.dumps(catalog, ensure_ascii=False, indent=2) + "\n"
            stream.write(data.encode("utf-8"))
            staged.chmod(stat.S_IMODE(path.stat().st_mode))
        if path.read_bytes() != original:
            raise skills.SkillError("catalog.json changed during the bump. Recheck the catalog and retry.")
        staged.replace(path)
    except BaseException:
        staged.unlink(missing_ok=True)
        raise
    return changes


def git(*args: str, input_data: bytes | None = None, overrides: dict[str, str] | None = None) -> bytes:
    env = {**os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "",
           **(overrides or {})}
    try:
        return subprocess.run(["git", *args], cwd=skills.REPOSITORY, env=env, check=True, input=input_data,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout
    except subprocess.CalledProcessError as error:
        raise skills.SkillError(os.fsdecode(error.stderr).strip() or "Git command failed") from error


@dataclass(frozen=True)
class Package:
    path: str
    version: str | None
    files: dict[str, tuple[str, str]]


@dataclass(frozen=True)
class Snapshot:
    catalog: dict[str, Any]
    packages: dict[str, Package]
    catalog_file: tuple[str, bytes] | None = None


def baseline_snapshot(revision: str) -> tuple[str, Snapshot]:
    try:
        commit = git("rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}").decode().strip()
    except skills.SkillError as error:
        raise skills.SkillError(f"Cannot resolve baseline {revision!r}. Choose a local Git commit, branch, or tag.") from error
    try:
        catalog_bytes = git("show", f"{commit}:catalog.json")
        catalog = skills.parse_catalog(catalog_bytes, allow_legacy=True)
        tree = {}
        for record in git("ls-tree", "-rz", commit, "--", "catalog.json", "skills").split(b"\0"):
            if record:
                metadata, path = record.split(b"\t", 1)
                mode, _, oid = metadata.decode().split()
                tree[os.fsdecode(path)] = (mode, oid)
        catalog_mode = tree.get("catalog.json", (None, None))[0]
        if catalog_mode not in {"100644", "100755"}:
            raise skills.SkillError("Expected catalog.json to be a committed regular file")

        packages = {}
        for category, entry in skills.catalog_entries(catalog):
            name = entry["id"]
            path = f"skills/{category}/{name}"
            if f"{path}/SKILL.md" not in tree and catalog["version"] is None:
                path = f"skills/{name}"
            if f"{path}/SKILL.md" not in tree:
                raise skills.SkillError(f"catalog skill {name!r} has no tracked SKILL.md at {path}")
            prefix = path + "/"
            files = {file[len(prefix):]: data for file, data in tree.items() if file.startswith(prefix)}
            packages[name] = Package(path, entry["version"], files)
    except skills.SkillError as error:
        raise skills.SkillError(f"Cannot read baseline {revision!r}: {error}") from error
    return commit, Snapshot(catalog, packages, (catalog_mode, catalog_bytes))


def validate_layout(catalog: dict[str, Any]) -> None:
    locations = skills.discover_skill_locations()
    complete = {path.name for path in locations if not skills.is_redirect(path)
                and (path / "SKILL.md").is_file() and not (path / "SKILL.md").is_symlink()}
    issues = skills.catalog_layout_issues(catalog, complete, locations)
    if issues:
        raise skills.SkillError("\n".join(issues))


def working_snapshot(catalog: dict[str, Any]) -> Snapshot:
    algorithm = git("rev-parse", "--show-object-format").decode().strip()
    packages = {}
    for category, entry in skills.catalog_entries(catalog):
        path = f"skills/{category}/{entry['id']}"
        directory = skills.REPOSITORY / path
        files = {}
        for file in skills.tree_entries(directory):
            if file.is_file():
                data = file.read_bytes()
                mode = "100755" if file.stat().st_mode & stat.S_IXUSR else "100644"
                digest = hashlib.new(algorithm, usedforsecurity=False)
                digest.update(f"blob {len(data)}\0".encode())
                digest.update(data)
                files[file.relative_to(directory).as_posix()] = (mode, digest.hexdigest())
        packages[entry["id"]] = Package(path, entry["version"], files)
    return Snapshot(catalog, packages)


def version_change(before: str | None, after: str | None) -> dict[str, Any]:
    return {"before": before, "after": after,
            "changed": before != after if before is not None and after is not None else None}


def compare(commit: str, baseline: Snapshot, current: Snapshot) -> dict[str, Any]:
    changes = []
    for name in sorted(baseline.packages.keys() | current.packages.keys()):
        before = baseline.packages.get(name)
        after = current.packages.get(name)
        if before is None:
            status = "added"
        elif after is None:
            status = "removed"
        else:
            status = "modified" if before.files != after.files else "unchanged"
        changes.append({"id": name, "status": status,
                        "version": version_change(before.version if before else None, after.version if after else None),
                        "path_before": before.path if before else None,
                        "path_after": after.path if after else None,
                        "relocated": bool(before and after and before.path != after.path)})
    return {"base": commit, "target": "working tree",
            "product_version": version_change(baseline.catalog["version"], current.catalog["version"]),
            "skills": changes}


def released_skill_issues(name: str, before: Package, after: Package) -> list[str]:
    if before.version is None:
        return [f"{name}: released baseline has no skill version metadata"]
    if skills.version_parts(after.version) < skills.version_parts(before.version):
        return [f"{name}: version regressed from {before.version} to {after.version}"]
    if before.version == after.version and before.files != after.files:
        return [f"{name}: package changed at already released version {after.version}"]
    return []


def released_toolkit_issues(baseline: Snapshot, current: Snapshot) -> list[str]:
    before = baseline.catalog["version"]
    after = current.catalog["version"]
    if before is None:
        return ["Toolkit baseline has no version metadata. Choose a versioned released revision."]

    issues = []
    if skills.version_parts(after) < skills.version_parts(before):
        issues.append(f"Toolkit version regressed from {before} to {after}")
    snapshot_changed = (baseline.catalog["categories"] != current.catalog["categories"]
                        or baseline.packages != current.packages)
    if before == after and snapshot_changed:
        issues.append(f"Toolkit catalog or package snapshot changed at already released version {after}")
    for name in sorted(baseline.packages.keys() & current.packages.keys()):
        issues.extend(released_skill_issues(name, baseline.packages[name], current.packages[name]))
    return issues


def selected_baselines(values: list[str]) -> dict[str, str]:
    result = {}
    for value in values:
        name, separator, revision = value.partition("=")
        if not separator or not skills.valid_name(name) or not revision:
            raise skills.SkillError(f"Expected --skill-base ID=REV, got {value!r}")
        if name in result:
            raise skills.SkillError(f"Choose only one released baseline for {name!r}")
        result[name] = revision
    return result


def check_released(toolkit_base: str | None, skill_bases: dict[str, str], current: Snapshot) -> list[str]:
    issues = []
    revisions = list(skill_bases.values())
    if toolkit_base is not None:
        revisions.insert(0, toolkit_base)
    baselines = {revision: baseline_snapshot(revision)[1] for revision in dict.fromkeys(revisions)}
    if toolkit_base is not None:
        issues.extend(f"{toolkit_base}: {issue}" for issue in released_toolkit_issues(baselines[toolkit_base], current))
    for name, revision in sorted(skill_bases.items()):
        if name not in current.packages:
            issues.append(f"{name}: unknown skill in the candidate catalog")
        elif name not in baselines[revision].packages:
            issues.append(f"{name}: no skill in released baseline {revision!r}")
        else:
            issues.extend(f"{revision}: {issue}" for issue in released_skill_issues(
                name, baselines[revision].packages[name], current.packages[name]))
    return issues


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("show", help="Print the current toolkit version")
    commands.add_parser("list", help="List skill IDs and versions in catalog order")
    check = commands.add_parser("check", help="Validate catalog metadata and optionally check released baselines")
    check.add_argument("--rev", metavar="REV", help="Check a committed candidate instead of the working tree")
    check.add_argument("--toolkit-base", metavar="REV", help="Compare against an explicitly released toolkit revision")
    check.add_argument("--skill-base", action="append", default=[], metavar="ID=REV",
                       help="Compare one skill against its explicitly released revision. Repeat for multiple skills.")
    diff = commands.add_parser("diff", help="Compare a Git revision with the working tree")
    diff.add_argument("--base", required=True, metavar="REV")
    bump = commands.add_parser("bump", help="Increment explicitly selected versions")
    bump.add_argument("increment", choices=INCREMENTS)
    targets = bump.add_mutually_exclusive_group(required=True)
    targets.add_argument("--product", action="store_true", help="Increment only the toolkit version")
    targets.add_argument("--skill", action="append", metavar="ID", help="Repeat to select several skills")
    targets.add_argument("--all-skills", action="store_true", help="Increment every individual skill version")
    bump.add_argument("--dry-run", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = create_parser().parse_args(argv)
    try:
        if args.command == "bump":
            prefix = "DRY RUN " if args.dry_run else ""
            for name, before, after in apply_bump(args):
                print(f"{prefix}{name}: {before} -> {after}")
            return 0

        candidate = None
        if args.command == "check" and args.rev is not None:
            _, candidate = baseline_snapshot(args.rev)
            if candidate.catalog["version"] is None:
                raise skills.SkillError("Candidate revision has no version metadata. Choose a versioned commit.")
        catalog = candidate.catalog if candidate is not None else skills.read_catalog()
        if args.command == "show":
            print(catalog["version"])
        elif args.command == "list":
            for _, entry in skills.catalog_entries(catalog):
                print(f"{entry['id']}\t{entry['version']}")
        else:
            if candidate is None:
                validate_layout(catalog)
            if args.command == "diff":
                commit, baseline = baseline_snapshot(args.base)
                print(json.dumps(compare(commit, baseline, working_snapshot(catalog)), indent=2))
            else:
                skill_bases = selected_baselines(args.skill_base)
                if args.toolkit_base is not None or skill_bases:
                    current = candidate if candidate is not None else working_snapshot(catalog)
                    issues = check_released(args.toolkit_base, skill_bases, current)
                    if issues:
                        print("\n".join(f"FAIL: {issue}" for issue in issues), file=sys.stderr)
                        return 1
                    print("PASS: catalog and explicit released baselines")
                else:
                    print("PASS: catalog versions and skill layout")
    except (skills.SkillError, OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
