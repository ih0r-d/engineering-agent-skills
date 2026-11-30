"""Verify git-cliff rendering ranges and toolkit changelog membership."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tooling"))

import changelog
import release
import skills
import versioning


class ChangelogTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        root = patch.object(skills, "REPOSITORY", self.root)
        root.start()
        self.addCleanup(root.stop)
        env = patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
                                      "GIT_AUTHOR_NAME": "Changelog Fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
                                      "GIT_COMMITTER_NAME": "Changelog Fixture",
                                      "GIT_COMMITTER_EMAIL": "fixture@example.invalid"})
        env.start()
        self.addCleanup(env.stop)
        versioning.git("init", "-q")
        (self.root / "skills/first/alpha").mkdir(parents=True)
        (self.root / "skills/first/alpha/SKILL.md").write_text("Initial alpha\n")
        self.first = self.record("feat(alpha): add alpha @fixture")
        (self.root / "skills/next").mkdir()
        versioning.git("mv", "skills/first/alpha", "skills/next/alpha")
        self.move = self.record("refactor(alpha): relocate alpha")
        (self.root / "skills/next/alpha/examples.txt").write_text("An example\n")
        self.revision = self.record("fix(alpha): add example")
        versioning.git("tag", "v0.1.0", self.move)
        versioning.git("tag", "alpha/v0.1.0", self.move)
        (self.root / "README.md").write_text("Development notes\n")
        self.head = self.record("docs: later change")
        (self.root / "README.md").write_text("Formatted development notes\n")
        self.noise = self.record("chore: format Markdown")
        (self.root / "README.md").write_text("Adjusted validation notes\n")
        self.noise = self.record("ci: tune validation gate")

    def record(self, message: str) -> str:
        versioning.git("add", ".")
        versioning.git("commit", "-qm", message)
        return versioning.git("rev-parse", "HEAD").decode().strip()

    def test_initial_changelog_and_published_toolkit_history(self) -> None:
        history = release.History({"v0.1.0": {"draft": True}}, None, {})
        initial = changelog.toolkit_changelog(self.revision, history)
        self.assertIn("No toolkit releases have been published", initial)
        self.assertNotIn("## 0.1.0", initial)
        snapshot = versioning.Snapshot({}, {})
        history.published.update({
            "v0.1.0": release.Published(self.first, snapshot),
            "alpha/v0.2.0": release.Published(self.move, snapshot),
            "v0.2.0": release.Published(self.revision, snapshot),
            "v0.3.0": release.Published(self.head, snapshot),
        })
        with patch.object(changelog, "render_changes", return_value="### Features\n- Verified fixture") as render:
            current = changelog.toolkit_changelog(self.revision, history)
        self.assertIn("## 0.2.0", current)
        self.assertIn("## 0.1.0", current)
        self.assertNotIn("## 0.3.0", current)
        self.assertEqual([(self.revision, self.first), (self.first, None)],
                         [call.args for call in render.call_args_list])

    def test_git_cliff_command_uses_resolved_range_and_historical_paths(self) -> None:
        real_run = subprocess.run

        def run_command(command, **kwargs):
            if command[0] == "git-cliff":
                return subprocess.CompletedProcess(command, 0, "notes")
            return real_run(command, **kwargs)

        with patch.object(changelog.subprocess, "run", side_effect=run_command) as run:
            self.assertEqual("notes", changelog.render_changes(self.revision, self.first, skill="alpha",
                                                               path="skills/next/alpha"))
        command = run.call_args.args[0]
        self.assertIn("--no-exec", command)
        self.assertIn("--offline", command)
        self.assertIn("skills/first/alpha/**", command)
        self.assertIn("skills/next/alpha/**", command)
        self.assertEqual(f"{self.first}..{self.revision}", command[-1])

    @unittest.skipUnless(shutil.which("git-cliff"), "git-cliff integration tool is unavailable")
    def test_git_cliff_ignores_coincident_bare_tags_and_honors_historical_bound(self) -> None:
        rendered = changelog.render_changes(self.revision, None, skill="alpha", path="skills/next/alpha")
        self.assertIn("add alpha (at)fixture", rendered)
        self.assertIn("relocate alpha", rendered)
        self.assertIn("add example", rendered)
        self.assertNotIn("later change", rendered)
        toolkit = changelog.render_changes(self.head, self.first)
        self.assertIn("later change", toolkit)
        self.assertNotIn("add alpha", toolkit)
        public = changelog.render_changes(self.noise, self.first)
        self.assertNotIn("format Markdown", public)
        self.assertNotIn("tune validation gate", public)
        self.assertNotIn("### Maintenance", public)
