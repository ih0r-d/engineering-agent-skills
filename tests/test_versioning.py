"""Exercise version commands in disposable Git checkouts."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

TOOLING = Path(__file__).resolve().parents[1] / "tooling"
sys.path.insert(0, str(TOOLING))

import skills
import versioning


class SemanticVersionTests(unittest.TestCase):
    def test_accepts_stable_versions_and_compares_components_numerically(self) -> None:
        for text, parts in (("0.0.0", (0, 0, 0)), ("0.1.0", (0, 1, 0)), ("12.30.400", (12, 30, 400))):
            with self.subTest(version=text):
                self.assertEqual(parts, skills.version_parts(text))
        ordered = ["0.9.12", "0.10.0", "1.0.0", "2.9.0", "2.9.10", "10.0.0"]
        self.assertEqual(ordered, sorted(reversed(ordered), key=skills.version_parts))

    def test_rejects_noncanonical_or_unsupported_versions(self) -> None:
        for value in (None, False, 1, 0.1, [], "", "0.1", "0.1.0.0", "v0.1.0", "0.01.0", "01.1.0",
                      "0.1.00", "0.1.-1", "0.+1.0", " 0.1.0", "0.1.0\n", "٠.١.٠", "0.1.0-rc.1", "0.1.0+build"):
            with self.subTest(version=value), self.assertRaisesRegex(ValueError, "MAJOR.MINOR.PATCH"):
                skills.version_parts(value)

    def test_increments_reset_lower_components(self) -> None:
        for bumps, expected in (("patch", "0.9.10"), ("minor", "0.10.0"), ("major", "1.0.0")):
            self.assertEqual(expected, versioning.increment("0.9.9", bumps))
        with self.assertRaisesRegex(skills.SkillError, "Unknown increment"):
            versioning.increment("0.9.9", "auto")


@unittest.skipUnless(shutil.which("git"), "Git is required for local baseline comparisons")
class VersionCommandTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / "fixture checkout"
        self.root.mkdir()
        self.tools = self.root / "tooling"
        self.tools.mkdir()
        for script in ("skills.py", "versioning.py"):
            shutil.copyfile(TOOLING / script, self.tools / script)
        self.catalog = self.root / "catalog.json"
        self.env = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
                    "GIT_ALLOW_PROTOCOL": "", "GIT_TERMINAL_PROMPT": "0"}
        self.git("init", "-q")
        self.data = {"name": "engineering-agent-skills", "version": "0.1.0", "categories": [
            {"id": "engineering", "name": "Engineering", "skills": [
                {"id": "alpha", "version": "0.1.0"}, {"id": "beta", "version": "0.1.0"},
            ]},
            {"id": "delivery", "name": "Delivery", "skills": [{"id": "gamma", "version": "0.1.0"}]},
        ]}
        self.write_catalog()
        for category, entry in skills.catalog_entries(self.data):
            self.create_skill(category, entry["id"])
        self.alpha = self.root / "skills/engineering/alpha"
        self.reference = self.alpha / "references/nested/guide.md"
        self.reference.parent.mkdir(parents=True)
        self.reference.write_bytes(b"# Original guide\n")
        self.baseline = self.commit()

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", "-c", "user.name=Version Fixture", "-c", "user.email=fixture@example.invalid",
             "-c", "core.filemode=true", *args], cwd=self.root, env=self.env,
            check=True, capture_output=True, text=True, timeout=10,
        ).stdout.strip()

    def commit(self) -> str:
        self.git("add", "--all")
        self.git("commit", "-qm", "Fixture baseline")
        return self.git("rev-parse", "HEAD")

    def run_cli(self, *args: str, status: int = 0) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            [sys.executable, "-B", str(self.tools / "versioning.py"), *args], cwd=self.root.parent,
            env=self.env, capture_output=True, text=True, timeout=10, check=False,
        )
        self.assertEqual(status, result.returncode, result.stdout + result.stderr)
        return result

    def create_skill(self, category: str, name: str) -> None:
        directory = self.root / "skills" / category / name
        directory.mkdir(parents=True)
        (directory / "SKILL.md").write_text(f"---\nname: {name}\ndescription: Fixture.\n---\n# Instructions\n",
                                           encoding="utf-8")

    def write_catalog(self) -> None:
        self.catalog.write_text(json.dumps(self.data, indent=2) + "\n", encoding="utf-8")

    def skill_entry(self, name: str) -> dict:
        return next(entry for _, entry in skills.catalog_entries(self.data) if entry["id"] == name)

    def versions(self) -> tuple[str, dict[str, str]]:
        catalog = skills.read_catalog(self.catalog)
        return catalog["version"], {entry["id"]: entry["version"] for _, entry in skills.catalog_entries(catalog)}

    def diff(self, revision: str | None = None) -> tuple[dict, dict]:
        report = json.loads(self.run_cli("diff", "--base", revision or self.baseline).stdout)
        return report, {entry["id"]: entry for entry in report["skills"]}

    def test_show_list_check_and_diff_are_read_only(self) -> None:
        self.assertEqual("0.1.0\n", self.run_cli("show").stdout)
        self.assertEqual("alpha\t0.1.0\nbeta\t0.1.0\ngamma\t0.1.0\n", self.run_cli("list").stdout)
        self.run_cli("check")
        report, changes = self.diff()
        self.assertEqual(self.baseline, report["base"])
        self.assertEqual("working tree", report["target"])
        self.assertEqual(["unchanged"] * 3, [entry["status"] for entry in changes.values()])
        self.assertEqual(self.run_cli("diff", "--base", self.baseline).stdout,
                         self.run_cli("diff", "--base", "HEAD").stdout)
        self.assertEqual("", self.git("status", "--porcelain"))

    def test_dry_run_preserves_catalog_and_working_tree(self) -> None:
        before = self.catalog.read_bytes()
        preview = self.run_cli("bump", "patch", "--skill", "gamma", "--skill", "alpha", "--dry-run")
        self.assertEqual("DRY RUN alpha: 0.1.0 -> 0.1.1\nDRY RUN gamma: 0.1.0 -> 0.1.1\n", preview.stdout)
        self.assertEqual(before, self.catalog.read_bytes())
        self.assertEqual("", self.git("status", "--porcelain"))

    def test_single_multi_product_and_explicit_bulk_updates_are_independent(self) -> None:
        self.run_cli("bump", "patch", "--skill", "alpha")
        self.assertEqual(("0.1.0", {"alpha": "0.1.1", "beta": "0.1.0", "gamma": "0.1.0"}), self.versions())
        self.run_cli("bump", "minor", "--skill", "beta", "--skill", "gamma")
        self.assertEqual(("0.1.0", {"alpha": "0.1.1", "beta": "0.2.0", "gamma": "0.2.0"}), self.versions())
        self.run_cli("bump", "major", "--product")
        self.assertEqual(("1.0.0", {"alpha": "0.1.1", "beta": "0.2.0", "gamma": "0.2.0"}), self.versions())
        self.run_cli("bump", "patch", "--all-skills")
        self.assertEqual(("1.0.0", {"alpha": "0.1.2", "beta": "0.2.1", "gamma": "0.2.1"}), self.versions())
        catalog = skills.read_catalog(self.catalog)
        self.assertEqual(["name", "version", "categories"], list(catalog))
        self.assertEqual(["engineering", "delivery"], [entry["id"] for entry in catalog["categories"]])
        self.assertEqual(json.dumps(catalog, indent=2) + "\n", self.catalog.read_text(encoding="utf-8"))
        self.assertEqual(" M catalog.json".strip(), self.git("status", "--porcelain"))
        self.assertEqual(self.baseline, self.git("rev-parse", "HEAD"))
        self.assertEqual("", self.git("tag", "--list"))

    def test_invalid_mutations_leave_catalog_intact(self) -> None:
        before = self.catalog.read_bytes()
        for args in (("auto", "--product"), ("patch",), ("patch", "--all-skills", "--product"),
                     ("patch", "--skill", "alpha", "--skill", "unknown"),
                     ("patch", "--skill", "alpha", "--skill", "alpha")):
            with self.subTest(args=args):
                self.run_cli("bump", *args, status=2)
                self.assertEqual(before, self.catalog.read_bytes())
                self.assertEqual("", self.git("status", "--porcelain"))
        self.assertIn("Unknown skill IDs: unknown", self.run_cli("bump", "patch", "--skill", "unknown", status=2).stderr)

    def test_failed_replace_and_conflicting_bump_preserve_original_bytes(self) -> None:
        original = self.catalog.read_bytes()
        args = versioning.create_parser().parse_args(["bump", "patch", "--skill", "alpha"])
        staged = self.root / ".catalog.json.tmp"
        with patch.object(skills, "CATALOG", self.catalog), patch.object(Path, "replace", side_effect=OSError("fixture")):
            with self.assertRaisesRegex(OSError, "fixture"):
                versioning.apply_bump(args)
        self.assertEqual(original, self.catalog.read_bytes())
        self.assertFalse(staged.exists())
        self.assertEqual("", self.git("status", "--porcelain"))
        staged.write_bytes(b"another process")
        failure = self.run_cli("bump", "patch", "--product", status=2)
        self.assertIn("Another bump", failure.stderr)
        self.assertEqual(b"another process", staged.read_bytes())
        self.assertEqual(original, self.catalog.read_bytes())

    def test_static_check_rejects_missing_version_or_missing_skill(self) -> None:
        del self.skill_entry("alpha")["version"]
        self.write_catalog()
        self.assertIn("skill object", self.run_cli("check", status=2).stderr)
        self.skill_entry("alpha")["version"] = "0.1.0"
        self.write_catalog()
        (self.alpha / "SKILL.md").unlink()
        self.assertIn("unknown skill 'alpha'", self.run_cli("check", status=2).stderr)

    def test_reports_additions_removals_modifications_and_version_only_changes(self) -> None:
        self.reference.write_bytes(b"# Changed guide\n")
        self.skill_entry("beta")["version"] = "0.2.0"
        shutil.rmtree(self.root / "skills/delivery/gamma")
        self.data["categories"][1]["skills"] = [{"id": "delta", "version": "0.1.0"}]
        self.create_skill("delivery", "delta")
        self.write_catalog()

        _, changes = self.diff()
        self.assertEqual(["alpha", "beta", "delta", "gamma"], list(changes))
        self.assertEqual(["modified", "unchanged", "added", "removed"],
                         [entry["status"] for entry in changes.values()])
        self.assertEqual({"before": "0.1.0", "after": "0.2.0", "changed": True}, changes["beta"]["version"])
        self.assertIsNone(changes["delta"]["version"]["before"])
        self.assertIsNone(changes["gamma"]["version"]["after"])

    def test_detects_each_resource_path_content_and_executable_change(self) -> None:
        original = self.reference.read_bytes()
        extra = self.reference.with_name("added file.md")
        self.reference.write_bytes(b"Changed")
        self.git("add", "--all")
        self.assertEqual("modified", self.diff()[1]["alpha"]["status"])
        self.reference.write_bytes(original)
        self.assertEqual("unchanged", self.diff()[1]["alpha"]["status"], "index must not override working bytes")

        extra.write_bytes(original)
        self.assertEqual("modified", self.diff()[1]["alpha"]["status"])
        extra.unlink()
        self.reference.rename(extra)
        self.assertEqual("modified", self.diff()[1]["alpha"]["status"])
        extra.unlink()
        self.assertEqual("modified", self.diff()[1]["alpha"]["status"])
        self.reference.write_bytes(original)
        self.reference.chmod(0o755)
        self.assertEqual("modified", self.diff()[1]["alpha"]["status"])
        self.reference.chmod(0o644)
        self.assertEqual("unchanged", self.diff()[1]["alpha"]["status"])

    def test_relocation_is_independent_of_content_and_version_changes(self) -> None:
        self.data["categories"][1]["skills"].append(self.data["categories"][0]["skills"].pop(0))
        relocated = self.root / "skills/delivery/alpha"
        self.alpha.rename(relocated)
        self.write_catalog()
        change = self.diff()[1]["alpha"]
        self.assertEqual("unchanged", change["status"])
        self.assertTrue(change["relocated"])
        self.assertEqual("skills/engineering/alpha", change["path_before"])
        self.assertEqual("skills/delivery/alpha", change["path_after"])
        self.assertFalse(change["version"]["changed"])
        (relocated / "SKILL.md").write_text("Edited fixture", encoding="utf-8")
        self.skill_entry("alpha")["version"] = "0.2.0"
        self.write_catalog()
        change = self.diff()[1]["alpha"]
        self.assertEqual("modified", change["status"])
        self.assertTrue(change["relocated"])
        self.assertTrue(change["version"]["changed"])

    def test_repository_only_changes_do_not_modify_packages(self) -> None:
        (self.root / "README.md").write_bytes(b"Changed")
        (self.root / "evals").mkdir()
        (self.root / "evals/case.txt").write_bytes(b"Changed fixture")
        with (self.tools / "skills.py").open("ab") as source:
            source.write(b"\n# Changed installer\n")
        self.data["categories"][0]["name"] = "Renamed category"
        self.data["version"] = "0.2.0"
        self.write_catalog()
        report, changes = self.diff()
        self.assertEqual({"before": "0.1.0", "after": "0.2.0", "changed": True}, report["product_version"])
        for change in changes.values():
            self.assertEqual("unchanged", change["status"])
            self.assertFalse(change["relocated"])
            self.assertFalse(change["version"]["changed"])

    def test_legacy_catalog_uses_unknown_versions_and_can_compare_flat_paths(self) -> None:
        legacy = {"categories": [{**category, "skills": [entry["id"] for entry in category["skills"]]}
                                 for category in self.data["categories"]]}
        self.catalog.write_text(json.dumps(legacy), encoding="utf-8")
        categorized = self.commit()
        flat = self.root / "skills/alpha"
        self.alpha.rename(flat)
        flat_revision = self.commit()
        flat.rename(self.alpha)
        self.write_catalog()

        report, changes = self.diff(categorized)
        self.assertEqual({"before": None, "after": "0.1.0", "changed": None}, report["product_version"])
        self.assertEqual(report["product_version"], changes["alpha"]["version"])
        self.assertEqual("unchanged", changes["alpha"]["status"])
        change = self.diff(flat_revision)[1]["alpha"]
        self.assertEqual("unchanged", change["status"])
        self.assertTrue(change["relocated"])
        self.assertEqual("skills/alpha", change["path_before"])
        self.assertIn("no version metadata", self.run_cli("check", "--toolkit-base", categorized, status=1).stderr)
        self.assertIn("no skill version metadata", self.run_cli("check", "--skill-base", f"alpha={categorized}",
                                                                status=1).stderr)

    def test_bad_baseline_and_malformed_skill_baseline_are_actionable(self) -> None:
        for revision in ("missing", "--not-an-option"):
            failure = self.run_cli("diff", f"--base={revision}", status=2)
            self.assertIn("Choose a local Git commit, branch, or tag", failure.stderr)
        self.assertIn("ID=REV", self.run_cli("check", "--skill-base", "alpha", status=2).stderr)
        self.assertIn("unknown skill", self.run_cli("check", "--skill-base", f"unknown={self.baseline}", status=1).stderr)
        self.assertIn("Choose only one", self.run_cli("check", "--skill-base", "alpha=HEAD", "--skill-base", "alpha=HEAD",
                                                       status=2).stderr)
        self.assertEqual("", self.git("status", "--porcelain"))

    def test_toolkit_and_independent_releases_enforce_their_own_immutability(self) -> None:
        self.run_cli("check", "--toolkit-base", self.baseline)
        self.reference.write_bytes(b"New skill content")
        self.run_cli("check")
        failure = self.run_cli("check", "--toolkit-base", self.baseline, status=1).stderr
        self.assertIn("Toolkit catalog or package snapshot changed", failure)
        self.assertIn("alpha: package changed at already released version 0.1.0", failure)
        self.run_cli("bump", "patch", "--skill", "alpha")
        self.run_cli("check", "--skill-base", f"alpha={self.baseline}")
        self.assertEqual("0.1.0", self.versions()[0])
        self.assertIn("Toolkit catalog or package snapshot changed",
                      self.run_cli("check", "--toolkit-base", self.baseline, status=1).stderr)
        self.run_cli("bump", "minor", "--product")
        self.run_cli("check", "--toolkit-base", self.baseline, "--skill-base", f"alpha={self.baseline}")
        self.assertEqual("0.1.0", self.versions()[1]["beta"])

    def test_retiring_category_changes_toolkit_identity_without_changing_retained_skills(self) -> None:
        self.data["categories"].pop()
        self.write_catalog()
        shutil.rmtree(self.root / "skills/delivery")
        refined = self.commit()
        _, changes = self.diff()
        self.assertEqual({"alpha": "unchanged", "beta": "unchanged", "gamma": "removed"},
                         {skill: change["status"] for skill, change in changes.items()})
        self.run_cli("check", "--rev", refined, "--skill-base", f"alpha={self.baseline}")
        check = self.run_cli("check", "--rev", refined, "--toolkit-base", self.baseline, status=1)
        self.assertIn("Toolkit catalog or package snapshot changed", check.stderr)

    def test_latest_skill_baseline_is_checked_alongside_older_toolkit_baseline(self) -> None:
        self.reference.write_bytes(b"Published alpha content")
        self.skill_entry("alpha")["version"] = "0.1.1"
        self.skill_entry("beta")["version"] = "0.9.0"  # The independent alpha release leaves beta unpublished.
        self.write_catalog()
        published_alpha = self.commit()
        self.data["version"] = "0.2.0"
        self.skill_entry("beta")["version"] = "0.1.0"
        self.write_catalog()

        self.reference.write_bytes(b"Unreleased alpha content")
        check = ("check", "--toolkit-base", self.baseline, "--skill-base", f"alpha={published_alpha}",
                 "--skill-base", f"beta={self.baseline}")
        self.run_cli("check", "--toolkit-base", self.baseline)
        failures = self.run_cli(*check, status=1).stderr
        self.assertIn("alpha: package changed at already released version 0.1.1", failures)
        self.assertNotIn("beta:", failures)
        self.reference.write_bytes(b"Published alpha content")
        self.run_cli(*check)

    def test_rejects_toolkit_and_skill_version_regressions(self) -> None:
        self.data["version"] = "0.10.0"
        self.skill_entry("alpha")["version"] = "0.10.0"
        self.write_catalog()
        released = self.commit()
        self.data["version"] = "0.9.0"
        self.skill_entry("alpha")["version"] = "0.9.0"
        self.write_catalog()
        failure = self.run_cli("check", "--toolkit-base", released, status=1).stderr
        self.assertIn("Toolkit version regressed from 0.10.0 to 0.9.0", failure)
        self.assertIn("alpha: version regressed from 0.10.0 to 0.9.0", failure)
        independent = self.run_cli("check", "--skill-base", f"alpha={released}", status=1).stderr
        self.assertIn("alpha: version regressed", independent)
        self.assertNotIn("Toolkit version regressed", independent)

    def test_committed_candidate_checks_ignore_working_tree_and_apply_release_rules(self) -> None:
        original = self.reference.read_bytes()
        self.reference.write_bytes(b"Changed without a bump")
        baselines = ("--toolkit-base", self.baseline, "--skill-base", f"alpha={self.baseline}")
        self.run_cli("check", *baselines, status=1)
        self.run_cli("check", "--rev", self.baseline, *baselines)
        changed = self.commit()
        self.reference.write_bytes(original)
        self.run_cli("check", *baselines)
        failure = self.run_cli("check", "--rev", changed, *baselines, status=1)
        self.assertIn("Toolkit catalog or package snapshot changed", failure.stderr)
        self.assertIn("alpha: package changed at already released version", failure.stderr)
