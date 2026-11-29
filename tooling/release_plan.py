"""Plan release targets from a committed catalog."""

from __future__ import annotations

from dataclasses import dataclass
import re

import package_skills as packaging
import versioning
from skills import PRODUCT_NAME, SkillError, valid_name, version_parts


@dataclass(frozen=True)
class Target:
    skill: str | None
    version: str

    @property
    def tag(self) -> str:
        return f"{self.skill}/v{self.version}" if self.skill else f"v{self.version}"

    @property
    def directory(self) -> str:
        return f"skill-{self.skill}" if self.skill else "toolkit"

    @property
    def title(self) -> str:
        return f"{self.skill or PRODUCT_NAME} {self.version}"

    @property
    def zip_name(self) -> str:
        return f"{self.skill or PRODUCT_NAME}-{self.version}.zip"

    @property
    def filenames(self) -> set[str]:
        return {self.zip_name, packaging.MANIFEST, packaging.SUMS}


@dataclass(frozen=True)
class Plan:
    commit: str
    snapshot: versioning.Snapshot
    targets: list[Target]
    publish: bool = False


def plan_for_revision(revision: str, mode: str, names: list[str], all_skills: bool, publish: bool = False) -> Plan:
    if all_skills and names:
        raise SkillError("Choose either selected skills or all skills")
    commit, snapshot = versioning.baseline_snapshot(revision)
    if snapshot.catalog["version"] is None:
        raise SkillError("The release source must have a versioned catalog")
    selected = packaging.select_skills(mode, names, all_skills, snapshot.packages)
    targets = [Target(name, snapshot.packages[name].version) for name in selected]
    if mode in {"toolkit", "combined"}:
        targets.append(Target(None, snapshot.catalog["version"]))
    return Plan(commit, snapshot, targets, publish)


def target_from_tag(tag: str) -> Target | None:
    prefix, separator, suffix = tag.partition("/")
    skill = prefix if separator else None
    version = suffix if separator else prefix
    if (skill is not None and not valid_name(skill)) or not re.match(r"^v[0-9]", version):
        return None
    version = version[1:]
    try:
        version_parts(version)
    except ValueError as error:
        raise SkillError(f"Managed release tag {tag!r} must use a stable catalog version") from error
    return Target(skill, version)
