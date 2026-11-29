"""Verify local release tag preparation in disposable Git repositories."""

from pathlib import Path
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tooling"))

import release_tags
import skills
import versioning


class ReleaseTagsTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        root = patch.object(skills, "REPOSITORY", self.root)
        root.start()
        self.addCleanup(root.stop)
        env = patch.dict(os.environ, {
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_COMMITTER_NAME": "Tag Fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
            "GIT_AUTHOR_NAME": "Tag Fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
        })
        env.start()
        self.addCleanup(env.stop)
        versioning.git("init", "-q")
        self.catalog = {"name": "engineering-agent-skills", "version": "0.1.0", "categories": [
            {"id": "engineering", "name": "Engineering",
             "skills": [{"id": name, "version": "0.1.0"} for name in ("alpha", "beta")]},
        ]}
        for name in ("alpha", "beta"):
            folder = self.root / "skills/engineering" / name
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: Fixture.\n---\n# Workflow\n")
        self.commit = self.record()
        self.origin = release_tags.Origin("example/project", "main", self.commit, {})
        self.remote = Mock()
        self.remote.releases.return_value = []

    def record(self) -> str:
        (self.root / "catalog.json").write_text(json.dumps(self.catalog))
        versioning.git("add", ".")
        versioning.git("commit", "-qm", "feat: fixture")
        return versioning.git("rev-parse", "HEAD").decode().strip()

    def plan(self, mode="combined", names=None, all_skills=True):
        return release_tags.plan_tags(self.commit, mode, names or [], all_skills, self.origin, self.remote)

    def test_modes_and_preview_are_read_only(self) -> None:
        for mode, names, all_skills, tags in [
            ("toolkit", [], False, ["v0.1.0"]),
            ("skills", ["alpha"], False, ["alpha/v0.1.0"]),
            ("skills", [], True, ["alpha/v0.1.0", "beta/v0.1.0"]),
            ("combined", [], True, ["alpha/v0.1.0", "beta/v0.1.0", "v0.1.0"]),
        ]:
            with self.subTest(mode=mode, names=names):
                plan = self.plan(mode, names, all_skills)
                self.assertEqual(tags, [target.tag for target in plan.targets])
                report = release_tags.describe(plan, self.origin, {}, mode, all_skills, False)
                self.assertIn("approved_tags: " + ",".join(tags), report)
                self.assertIn("git push --atomic origin", report)
                self.assertEqual({}, release_tags.local_tags())

    def test_new_tags_are_annotated_and_matching_tags_are_idempotent(self) -> None:
        plan = self.plan()
        release_tags.write_tags(plan, {}, self.origin)
        local = release_tags.local_tags()
        self.assertEqual(3, len(local))
        for tag, (obj, commit) in local.items():
            self.assertEqual(b"tag", versioning.git("cat-file", "-t", obj).strip())
            self.assertEqual(self.commit, commit, tag)
        release_tags.check_conflicts(plan, local, self.origin)
        release_tags.write_tags(plan, local, self.origin)
        self.assertEqual(local, release_tags.local_tags())

    def test_remote_matching_tag_is_omitted_from_push_and_untouched(self) -> None:
        self.origin.tags["alpha/v0.1.0"] = self.commit
        plan = self.plan()
        release_tags.write_tags(plan, {}, self.origin)
        self.assertNotIn("alpha/v0.1.0", release_tags.local_tags())
        report = release_tags.describe(plan, self.origin, {}, "combined", True, True)
        self.assertNotIn("refs/tags/alpha/v0.1.0", report)
        self.assertIn("approved_tags: alpha/v0.1.0,beta/v0.1.0,v0.1.0", report)

    def test_local_and_remote_conflicts_and_dirty_tree_fail(self) -> None:
        plan = self.plan()
        with self.assertRaisesRegex(skills.SkillError, "Local tag"):
            release_tags.check_conflicts(plan, {"v0.1.0": ("a" * 40, "b" * 40)}, self.origin)
        self.origin.tags["alpha"] = self.commit
        with self.assertRaisesRegex(skills.SkillError, "origin ref namespace"):
            release_tags.check_conflicts(plan, {}, self.origin)
        self.origin.tags.clear()
        self.origin.tags["v0.1.0"] = "b" * 40
        with self.assertRaisesRegex(skills.SkillError, "different commit"):
            self.plan()
        (self.root / "untracked").touch()
        with self.assertRaisesRegex(skills.SkillError, "clean working tree"):
            release_tags.write_tags(plan, {}, self.origin)

    def test_concurrent_ref_conflict_cannot_leave_a_partial_batch(self) -> None:
        plan = self.plan()
        git = versioning.git

        def race(*args, **kwargs):
            if args[0] == "update-ref":
                git("update-ref", "refs/tags/beta/v0.1.0", self.commit)
            return git(*args, **kwargs)

        with patch.object(release_tags, "git", side_effect=race):
            with self.assertRaises(skills.SkillError):
                release_tags.write_tags(plan, {}, self.origin)
        self.assertEqual({"beta/v0.1.0"}, release_tags.local_tags().keys())

    def test_origin_keeps_peeled_annotated_tag_and_rejects_different_push_repository(self) -> None:
        versioning.git("remote", "add", "origin", "git@github.com:example/project.git")
        response = Mock(stdout=f"ref: refs/heads/main\tHEAD\n{self.commit}\tHEAD\n"
                               f"{'a' * 40}\trefs/tags/alpha/v0.1.0\n"
                               f"{self.commit}\trefs/tags/alpha/v0.1.0^{{}}\n")
        real_run = release_tags.subprocess.run

        def run(command, **kwargs):
            return response if command[1] == "ls-remote" else real_run(command, **kwargs)

        with patch.object(release_tags.subprocess, "run", side_effect=run):
            origin = release_tags.read_origin()
            self.assertEqual({"alpha/v0.1.0": self.commit}, origin.tags)
        versioning.git("remote", "set-url", "--push", "origin", "git@github.com:somewhere/else.git")
        with self.assertRaisesRegex(skills.SkillError, "both the fetch and push URL"):
            release_tags.read_origin()
