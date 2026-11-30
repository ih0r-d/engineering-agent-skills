"""Cover deterministic unified release preparation and scope boundaries."""

import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tooling"))

import release
import release_candidate
import release_prepare
import skills
import versioning
from generate_readme import BEGIN, END
from test_release import FakeGitHub


@unittest.skipUnless(shutil.which("git"), "Git is required for release preparation")
class PreparationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(temporary.name)
        self.root = self.workspace / "source"
        self.root.mkdir()
        self.mock(patch.object(skills, "REPOSITORY", self.root))
        self.mock(patch.dict(os.environ, {
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_AUTHOR_NAME": "Fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
            "GIT_COMMITTER_NAME": "Fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
        }))
        self.git("init", "-q", "-b", "main")
        self.git("remote", "add", "origin", "https://github.com/example/skills.git")
        (self.root / "catalog.json").write_text(json.dumps({
            "name": "engineering-agent-skills", "version": "0.1.0",
            "categories": [{"id": "engineering", "name": "Engineering",
                            "skills": [{"id": name} for name in ("alpha", "beta")]}],
        }) + "\n")
        (self.root / "README.md").write_text(
            f"# Fixture\n\n{BEGIN}\n\n**Development version:** `0.1.0`\n\n{END}\n")
        (self.root / "CHANGELOG.md").write_text("# Changelog\n\nNo toolkit releases have been published.\n")
        for name in ("alpha", "beta"):
            path = self.root / f"skills/engineering/{name}/SKILL.md"
            path.parent.mkdir(parents=True)
            path.write_text(f"---\nname: {name}\ndescription: Fixture\n---\n# Fixture\n")
        self.source = self.commit("feat: add fixture packages")
        self.remote = FakeGitHub(self.source)
        self.mock(patch.object(release.changelog, "render_changes", return_value="### Changes\n\n- Add feature"))

    def mock(self, manager):
        manager.start()
        self.addCleanup(manager.stop)

    def git(self, *args):
        return versioning.git(*args).decode().strip()

    def commit(self, message):
        self.git("add", ".")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def propose(self, **options):
        env = {"PREPARE_VERSIONS": "toolkit=patch", **{f"PREPARE_{key.upper()}": value
                                                         for key, value in options.items()}}
        return release_prepare.prepare_proposal(self.source, self.remote, env)

    def test_next_patch_updates_only_unified_catalog_readme_and_changelog(self):
        proposal = self.propose()
        self.assertEqual({"toolkit": "0.1.1"}, proposal.candidate.versions)
        self.assertEqual(["v0.1.1"], [target.tag for target in proposal.candidate.targets])
        catalog = json.loads(proposal.files["catalog.json"])
        self.assertEqual("0.1.1", catalog["version"])
        self.assertTrue(all(set(entry) == {"id"} for _, entry in skills.catalog_entries(catalog)))
        self.assertIn("## v0.1.1", proposal.files["CHANGELOG.md"])
        self.assertEqual({"CHANGELOG.md", "README.md", "catalog.json"}, proposal.files.keys())
        self.assertEqual("0.1.0", skills.read_catalog(self.root / "catalog.json")["version"])

    def test_independent_skill_release_selection_is_rejected(self):
        with self.assertRaises(skills.SkillError):
            self.propose(mode="skills", skills="alpha", versions="alpha=patch")

    def test_prepared_candidate_verifies_catalog_and_generated_files(self):
        proposal = self.propose()
        commit = release_prepare.make_commit(proposal, None)
        _, snapshot = versioning.baseline_snapshot(commit)
        plan = release.Plan(commit, snapshot, proposal.candidate.targets)
        candidate = release_candidate.verify(plan, release.History({}, None, {}), regenerate=True)
        self.assertEqual("0.1.1", candidate.versions["toolkit"])
        self.assertEqual("", self.git("status", "--porcelain"))

    def test_new_changelog_keeps_legacy_skill_baselines_without_skill_release_sections(self):
        from release import Published

        candidate = release_candidate.Candidate(self.source, {"toolkit": "0.1.1"},
                                                {"alpha/v0.1.0": self.source}, {})
        history = release.History({}, None, {}, {"alpha/v0.1.0": Published(self.source, None)})
        rendered = release_candidate.render(candidate, versioning.baseline_snapshot(self.source)[1], history)
        self.assertIn("## v0.1.1", rendered)
        self.assertNotIn("## alpha/v0.1.0", rendered)
        self.assertNotIn("Prepared candidate", rendered)
        self.assertNotIn("Published from", rendered)
        self.assertEqual({"alpha/v0.1.0"}, release_candidate.read_candidate(rendered).baselines.keys())


if __name__ == "__main__":
    unittest.main()
