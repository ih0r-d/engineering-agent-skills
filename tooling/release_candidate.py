"""Render and validate the release candidate recorded in CHANGELOG.md."""

from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json
import re

import changelog
import generate_readme
import skills
import versioning
from release_plan import Plan, PREPARATION_HEADER, Target, preparation_metadata, target_from_tag, verify_preparation_source
from skills import SkillError, version_parts

EMPTY = "No Conventional Commits in the relevant history."
HEADING = re.compile(r"^## (\S+)$", re.MULTILINE)


@dataclass(frozen=True)
class Candidate:
    source: str
    versions: dict[str, str]  # toolkit or skill ID -> target version
    baselines: dict[str, str]  # published tag -> verified source
    changes: dict[str, str]   # prepared tag -> release-note changes

    @property
    def targets(self) -> list[Target]:
        return [Target(None if name == "toolkit" else name, version)
                for name, version in sorted(self.versions.items(), key=lambda item: (item[0] == "toolkit", item[0]))]

    @property
    def commit_message(self) -> str:
        tags = [target.tag for target in self.targets]
        toolkit = next((target.tag for target in self.targets if target.skill is None), None)
        identity = toolkit or (tags[0] if len(tags) == 1 else "skills " + ", ".join(tags))
        title = f"chore(release): prepare {identity}"
        if len(title) > 256:
            digest = hashlib.sha256("\n".join(tags).encode()).hexdigest()[:16]
            return f"chore(release): prepare {len(tags)} skills ({digest})"
        return title


def source_file(commit: str, name: str) -> str:
    return versioning.git("show", f"{commit}:{name}").decode("utf-8")


def sections(text: str) -> dict[str, str]:
    headings = list(HEADING.finditer(text))
    result = {}
    for index, heading in enumerate(headings):
        tag = heading[1]
        if target_from_tag(tag) is None or tag in result:
            raise SkillError("Invalid or duplicated release changelog heading")
        end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        result[tag] = text[heading.end():end].strip()
    return result


def read_candidate(text: str) -> Candidate | None:
    data = preparation_metadata(text)
    if data is None:
        return None
    try:
        candidate = Candidate(**data, changes={})
        blocks = sections(text)
        expected = {target.tag for target in candidate.targets}
        if set(blocks) != expected | candidate.baselines.keys() or expected & candidate.baselines.keys():
            raise ValueError("changelog entries do not match preparation metadata")
        for target in candidate.targets:
            status, separator, changes = blocks[target.tag].partition("\n\n")
            if status != "Prepared candidate. Verify publication on GitHub." or not separator or not changes:
                raise ValueError(f"missing prepared entry for {target.tag}")
            candidate.changes[target.tag] = changes
        return candidate
    except (AttributeError, KeyError, TypeError, ValueError) as error:
        raise SkillError("Invalid release preparation metadata or changelog entries") from error


def proposed_snapshot(snapshot: versioning.Snapshot, versions: dict[str, str]) -> versioning.Snapshot:
    catalog = json.loads(json.dumps(snapshot.catalog))
    packages = dict(snapshot.packages)
    entries = dict((entry["id"], entry) for _, entry in skills.catalog_entries(catalog))
    for name, version in versions.items():
        entry = catalog if name == "toolkit" else entries.get(name)
        if entry is None:
            raise SkillError(f"Unknown release component {name}")
        if version_parts(version) < version_parts(entry["version"]):
            raise SkillError(f"{name}: target {version} downgrades {entry['version']}")
        entry["version"] = version
        if name != "toolkit":
            packages[name] = replace(packages[name], version=version)
    return versioning.Snapshot(catalog, packages)


def release_metadata_files(candidate: Candidate, snapshot: versioning.Snapshot) -> dict[str, str]:
    readme = source_file(candidate.source, "README.md")
    start = readme.index(generate_readme.BEGIN) + len(generate_readme.BEGIN)
    end = readme.index(generate_readme.END)
    block = readme[start:end]
    original = versioning.baseline_snapshot(candidate.source)[1]
    old_version = generate_readme.development_version(original.catalog)
    if block.count(old_version) != 1:
        raise SkillError("Regenerate the README catalog on main before preparing the release")
    catalog = (original.catalog_file[1].decode("utf-8") if original.catalog == snapshot.catalog else
               json.dumps(snapshot.catalog, ensure_ascii=False, indent=2) + "\n")
    return {"catalog.json": catalog,
            "README.md": readme[:start] + block.replace(old_version, generate_readme.development_version(
                snapshot.catalog)) + readme[end:]}


def frozen_history(candidate: Candidate, history):
    from release import History

    ancestors = set(versioning.git("rev-list", candidate.source).decode().splitlines())
    expected = {tag for tag, record in history.published.items() if record.commit in ancestors}
    if expected != candidate.baselines.keys():
        raise SkillError("Prepared changelog does not cover the verified published baselines at its source")
    published = {}
    for tag, commit in candidate.baselines.items():
        record = history.published.get(tag)
        if record is None or record.commit != commit or commit not in ancestors:
            raise SkillError(f"Could not verify prepared published baseline {tag} at {commit}")
        published[tag] = record
    return History({}, None, {}, published)


def changes_for(target: Target, source: str, snapshot: versioning.Snapshot, history) -> str:
    from release import published_before

    baseline = published_before(target, source, history)
    intro = f"Since `{baseline.commit}`:" if baseline else "Initial release for this target."
    changes = changelog.render_changes(source, baseline.commit if baseline else None, skill=target.skill,
                                       path=snapshot.packages[target.skill].path if target.skill else "")
    return f"{intro}\n\n{changes or EMPTY}"


def render(candidate: Candidate, snapshot: versioning.Snapshot, history) -> str:
    history = frozen_history(candidate, history)
    metadata = json.dumps({"source": candidate.source, "versions": candidate.versions,
                           "baselines": candidate.baselines}, sort_keys=True, separators=(",", ":"))
    lines = ["# Changelog", "", f"{PREPARATION_HEADER}{metadata} -->", "",
             "This changelog records prepared candidates and verified published releases.", ""]
    for target in candidate.targets:
        lines.extend([f"## {target.tag}", "", "Prepared candidate. Verify publication on GitHub.", "",
                      changes_for(target, candidate.source, snapshot, history), ""])
    tags = sorted(history.published, key=lambda tag: (target_from_tag(tag).skill or "",
                                                     version_parts(target_from_tag(tag).version)), reverse=True)
    for tag in tags:
        record = history.published[tag]
        text = source_file(record.commit, "CHANGELOG.md") if versioning.git(
            "ls-tree", record.commit, "--", "CHANGELOG.md") else ""
        prepared = read_candidate(text)
        changes = prepared.changes.get(tag) if prepared else None
        if changes is None:
            changes = changes_for(target_from_tag(tag), record.commit, record.snapshot, history)
        lines.extend([f"## {tag}", "", f"Published from `{record.commit}`.", "", changes, ""])
    return "\n".join(lines)


def verify(plan: Plan, history, *, regenerate: bool = False) -> Candidate:
    text = source_file(plan.commit, "CHANGELOG.md")
    candidate = read_candidate(text)
    if candidate is None:
        raise SkillError("The selected revision has no merged release preparation metadata")
    if set(plan.targets) != set(candidate.targets):
        raise SkillError("The publication scope and catalog versions must match the prepared release exactly")
    verify_preparation_source(candidate.source, plan.commit)
    _, base = versioning.baseline_snapshot(candidate.source)
    expected = proposed_snapshot(base, candidate.versions)
    if plan.snapshot.catalog != expected.catalog:
        raise SkillError("Catalog changes disagree with the prepared version selection")
    for name, content in (release_metadata_files(candidate, expected) | {"CHANGELOG.md": text}).items():
        if not versioning.git("ls-tree", plan.commit, "--", name).startswith(b"100644 blob ") or (
                source_file(plan.commit, name) != content):
            raise SkillError(f"{name} does not match the prepared release")
    frozen_history(candidate, history)
    if regenerate and text != render(candidate, expected, history):
        raise SkillError("Prepared changelog does not match its verified history")
    return candidate
