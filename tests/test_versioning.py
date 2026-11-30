"""Check unified version metadata and release immutability."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

TOOLING = Path(__file__).resolve().parents[1] / "tooling"
sys.path.insert(0, str(TOOLING))

import skills
import versioning


class UnifiedVersionTests(unittest.TestCase):
    def test_stable_version_parsing_and_increment(self) -> None:
        self.assertEqual((12, 30, 400), skills.version_parts("12.30.400"))
        self.assertEqual("0.2.0", versioning.increment("0.1.9", "minor"))
        with self.assertRaises(ValueError):
            skills.version_parts("v0.1.0")

    def test_catalog_has_one_version_source_for_all_skills(self) -> None:
        catalog = skills.read_catalog()
        self.assertEqual("0.1.0", catalog["version"])
        entries = list(skills.catalog_entries(catalog))
        self.assertEqual(23, len(entries))
        self.assertTrue(all(set(entry) == {"id"} for _, entry in entries))
        snapshot = versioning.working_snapshot(catalog)
        self.assertEqual({"0.1.0"}, {package.version for package in snapshot.packages.values()})

    def test_v010_catalog_with_skill_versions_remains_readable(self) -> None:
        historic = {"name": "engineering-agent-skills", "version": "0.1.0", "categories": [
            {"id": "engineering", "name": "Engineering", "skills": [
                {"id": "prototype", "version": "0.1.0"},
            ]},
        ]}
        parsed = skills.parse_catalog(json.dumps(historic).encode(), allow_legacy=True)
        self.assertEqual("0.1.0", parsed["version"])
        with self.assertRaisesRegex(skills.SkillError, "expected a skill object"):
            skills.parse_catalog(json.dumps(historic).encode())

    def test_release_bump_changes_only_authoritative_catalog_version(self) -> None:
        catalog = skills.read_catalog()
        args = type("Args", (), {"increment": "patch"})()
        self.assertEqual([("engineering-agent-skills", "0.1.0", "0.1.1")],
                         versioning.bump_catalog(catalog, args))
        self.assertEqual("0.1.1", catalog["version"])
        self.assertTrue(all(set(entry) == {"id"} for _, entry in skills.catalog_entries(catalog)))

    def test_released_toolkit_version_cannot_reuse_changed_contents(self) -> None:
        catalog = skills.read_catalog()
        current = versioning.working_snapshot(catalog)
        altered = dict(current.packages)
        name = next(iter(altered))
        package = altered[name]
        altered[name] = versioning.Package(package.path, package.version, {**package.files, "new.md": ("100644", "changed")})
        changed = versioning.Snapshot(current.catalog, altered)
        self.assertTrue(any("already released version" in issue
                            for issue in versioning.released_toolkit_issues(current, changed)))


if __name__ == "__main__":
    unittest.main()
