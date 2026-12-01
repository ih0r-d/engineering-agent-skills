"""Cover deterministic unified release preparation and scope boundaries."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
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


def hosted_apply(source, baseline, previous):
    remote = FakeGitHub(source)
    remote.repository = "example/skills"
    remote.token = "fixture-token"
    remote.tags["v0.1.0"] = baseline
    digest = "sha256:" + "a" * 64
    remote.records["v0.1.0"] = {
        "tag_name": "v0.1.0", "id": 1, "draft": False, "prerelease": False,
        "published_at": "2026-11-29T00:00:00Z",
        "body": f"<!-- engineering-agent-skills-release {baseline} {digest} -->",
    }
    remote.files[1] = {name: {"name": name, "size": 1, "state": "uploaded", "digest": digest}
                       for name in release.Target(None, "0.1.0").filenames}
    head = previous

    def transport(_, args):
        nonlocal head
        if args[0] == "ls-remote":
            return f"{head}\t{release_prepare.REF}\n"
        if args[0] == "fetch":
            assert args[-1] == previous
            return ""
        assert args == ["push", "--atomic", "--no-follow-tags", "--no-mirror",
                        f"--force-with-lease={release_prepare.REF}:{head}", "--", "origin", args[-1]]
        head, ref = args[-1].split(":")
        assert ref == release_prepare.REF
        return ""

    env = {"PATH": os.environ.get("PATH", os.defpath),
           "GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REF": "refs/heads/main",
           "GITHUB_SHA": source, "GITHUB_REPOSITORY": remote.repository, "GH_TOKEN": remote.token,
           "PREPARE_APPLY": "true"}
    with (patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", [
            "tooling/release_prepare.py", "apply", "--increment", "patch"]),
            patch.object(release_prepare, "GitHub", return_value=remote),
            patch.object(remote, "require_source_ci", create=True) as require_ci,
            patch.object(remote, "preparation_pulls", return_value=[], create=True),
            patch.object(remote, "write_preparation_pull", return_value={"number": 7}, create=True) as write_pull,
            patch.object(release_prepare, "git_transport", side_effect=transport),
            redirect_stdout(StringIO()), redirect_stderr(StringIO()) as errors):
        result = release_prepare.main()
    require_ci.assert_called_once_with(source)
    return result, errors.getvalue(), head, write_pull.call_args, remote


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

    def test_hosted_apply_reuses_published_legacy_preparation_branch(self):
        catalog = skills.read_catalog(self.root / "catalog.json")
        legacy = json.loads(json.dumps(catalog))
        for _, entry in skills.catalog_entries(legacy):
            entry["version"] = "0.1.0"
        files = {"catalog.json": json.dumps(legacy) + "\n",
                 "CHANGELOG.md": release_candidate.PREPARATION_HEADER + json.dumps({
                     "source": self.source, "versions": {"toolkit": "0.1.0", "alpha": "0.1.0"},
                     "baselines": {},
                 }) + " -->\n\n## v0.1.0\n\n- Initial toolkit\n\n## alpha/v0.1.0\n\n- Initial alpha\n"}
        candidate = release_candidate.Candidate(self.source, {"toolkit": "0.1.0"}, {}, {})
        previous = release_prepare.make_commit(release_prepare.Proposal(candidate, files, "", ""), None)
        baseline = self.git("commit-tree", f"{previous}^{{tree}}", "-p", self.source, "-m", "chore: publish baseline")
        self.git("reset", "--hard", baseline)
        (self.root / "catalog.json").write_text(json.dumps(catalog) + "\n")
        (self.root / "CHANGELOG.md").write_text("# Changelog\n\n## v0.1.0\n\n- Initial toolkit\n")
        source = self.commit("feat: add unified toolkit workflows")

        modified_files = files | {"README.md": "# Unpublished alteration\n"}
        modified = release_prepare.make_commit(release_prepare.Proposal(candidate, modified_files, "", ""), None)
        result, errors, head, pull, remote = hosted_apply(source, baseline, modified)
        self.assertEqual(2, result)
        self.assertIn("does not match a verified published toolkit tree", errors)
        self.assertEqual(modified, head)
        self.assertIsNone(pull)
        self.assertEqual([], remote.events)

        result, errors, head, pull, remote = hosted_apply(source, baseline, previous)
        self.assertEqual(0, result, errors)
        self.assertEqual(f"{head} {source} {previous}", self.git("rev-list", "--parents", "-1", head))
        self.assertEqual({"CHANGELOG.md", "README.md", "catalog.json"},
                         set(self.git("diff", "--name-only", source, head).splitlines()))
        _, prepared = versioning.baseline_snapshot(head)
        self.assertEqual(catalog | {"version": "0.1.1"}, prepared.catalog)
        self.assertEqual({"0.1.1"}, {package.version for package in prepared.packages.values()})
        self.assertIn("| alpha | 0.1.0 | 0.1.0 | 0.1.1 |", pull.args[0]["body"])
        self.assertEqual({"v0.1.0": baseline}, remote.tags)
        self.assertEqual([], remote.events)

    def test_prepared_candidate_verifies_catalog_and_generated_files(self):
        proposal = self.propose()
        commit = release_prepare.make_commit(proposal, None)
        _, snapshot = versioning.baseline_snapshot(commit)
        plan = release.Plan(commit, snapshot, proposal.candidate.targets)
        candidate = release_candidate.verify(plan, release.History({}, None, {}), regenerate=True)
        self.assertEqual("0.1.1", candidate.versions["toolkit"])
        self.assertEqual("", self.git("status", "--porcelain"))

    def test_new_changelog_preserves_curated_toolkit_history_from_source(self):
        path = self.root / "CHANGELOG.md"
        path.write_text("# Changelog\n\n## v0.1.0\n\nPrepared candidate. Verify publication.\n"
                        "\n## alpha/v0.1.0\n\nPublished from an obsolete workflow.\n")
        baseline = self.commit("chore: record legacy preparation")
        toolkit_section = "## v0.1.0\n\n- Initial toolkit with 21 skills.\n"
        path.write_text(f"# Changelog\n\n{toolkit_section}")
        catalog_path = self.root / "catalog.json"
        catalog = skills.read_catalog(catalog_path)
        catalog["categories"][0]["skills"].append({"id": "gamma"})
        catalog_path.write_text(json.dumps(catalog) + "\n")
        skill_path = self.root / "skills/engineering/gamma/SKILL.md"
        skill_path.parent.mkdir()
        skill_path.write_text("---\nname: gamma\ndescription: Fixture\n---\n# Fixture\n")
        source = self.commit("feat: improve the toolkit")
        published = release.Published(baseline, versioning.baseline_snapshot(baseline)[1])
        baselines = {"v0.1.0": baseline, "alpha/v0.1.0": baseline}
        history = release.History({}, published, {}, dict.fromkeys(baselines, published))
        candidate = release_candidate.Candidate(source, {"toolkit": "0.1.1"}, baselines, {})
        snapshot = versioning.baseline_snapshot(source)[1]
        generate = release.changelog.render_changes
        generate.reset_mock()
        rendered = release_candidate.render(candidate, snapshot, history)
        generate.assert_called_once_with(source, baseline, skill=None, path="")
        self.assertIn("## v0.1.1\n\n### Changes\n\n- Add feature", rendered)
        self.assertIn("### Added skills\n\n- `gamma`", rendered)
        self.assertTrue(rendered.endswith(toolkit_section))
        self.assertNotIn("## alpha/v0.1.0", rendered)
        self.assertNotIn("Prepared candidate", rendered)
        self.assertNotIn("Published from", rendered)
        self.assertEqual(baselines, release_candidate.read_candidate(rendered).baselines)

        path.write_text("# Changelog\n")
        missing_history = self.commit("docs: remove the historical section")
        candidate = release_candidate.Candidate(missing_history, candidate.versions, baselines, {})
        with self.assertRaisesRegex(skills.SkillError, "must match verified published releases"):
            release_candidate.render(candidate, snapshot, history)


if __name__ == "__main__":
    unittest.main()
