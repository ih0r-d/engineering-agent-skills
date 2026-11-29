"""Verify local release tag preparation in disposable Git repositories."""

from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tooling"))

import release_tags
import skills
import versioning


class ReleaseTagsFixture(unittest.TestCase):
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


class ReleaseTagsTests(ReleaseTagsFixture):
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


class ReleaseTagManagementTests(ReleaseTagsFixture):
    def setUp(self) -> None:
        super().setUp()
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.upstream = Path(directory.name)
        self.remote_git("init", "--bare", "-q")
        versioning.git("remote", "add", "origin", "git@github.com:example/project.git")
        self.api = Mock()
        self.api.request.return_value = {"full_name": "example/project", "permissions": {"push": True}}
        self.api.releases.return_value = []
        api = patch.object(release_tags, "GitHub", return_value=self.api)
        api.start()
        self.addCleanup(api.stop)
        network = patch.object(release_tags, "network_git", side_effect=self.transport)
        self.network = network.start()
        self.addCleanup(network.stop)
        self.release_tags = ("alpha/v0.1.0", "beta/v0.1.0", "v0.1.0")
        release_tags.write_tags(self.plan(), {}, self.origin)
        self.seed_remote(*self.release_tags)

    def remote_git(self, *args: str) -> str:
        return subprocess.run(["git", *args], cwd=self.upstream, check=True,
                              capture_output=True, text=True).stdout

    def transport(self, args: list[str]) -> str:
        command = [str(self.upstream) if arg == "origin" else arg for arg in args]
        return subprocess.run(["git", *command], cwd=self.root,
                              env={**os.environ, "GIT_ALLOW_PROTOCOL": "file"}, check=True,
                              capture_output=True, text=True).stdout

    def seed_remote(self, *tags: str) -> None:
        self.transport(["push", "origin", *(f"refs/tags/{tag}" for tag in tags)])

    def invoke(self, *args: str, token: str = "fixture") -> tuple[int, str]:
        output = io.StringIO()
        with (patch.object(sys, "argv", ["release_tags.py", *args]),
              patch.dict(os.environ, {"GH_TOKEN": token}), redirect_stdout(output), redirect_stderr(output)):
            status = release_tags.main()
        return status, output.getvalue()

    def delete(self, *args: str, token: str = "fixture") -> tuple[int, str]:
        return self.invoke("delete", "--rev", self.commit, *args, token=token)

    def test_inventory_filters_and_exposes_object_ids_and_type(self) -> None:
        versioning.git("tag", "notes")
        versioning.git("tag", "beta/v0.2.0")
        code, report = self.invoke("list", "--version", "0.1.0", "--skill", "alpha", "--rev", self.commit)
        self.assertEqual(0, code, report)
        self.assertIn("alpha/v0.1.0 [synchronized]", report)
        self.assertIn(release_tags.local_tags()["alpha/v0.1.0"][0], report)
        self.assertIn(f"peeled {self.commit}", report)
        self.assertNotIn("beta/v0.1.0", report)
        _, report = self.invoke("list", "--product", "--remote", "origin")
        self.assertNotIn("alpha", report)
        self.assertIn("v0.1.0 [synchronized]", report)
        _, report = self.invoke("list")
        self.assertIn("notes [local-only]", report)
        self.assertIn(f"lightweight {self.commit}", report)
        _, report = self.invoke("list", "--rev", self.record_distinct())
        self.assertIn("No tags", report)

    def record_distinct(self) -> str:
        (self.root / "notes").touch()
        return self.record()

    def test_version_preview_and_missing_metadata_never_delete(self) -> None:
        code, report = self.delete("--version", "0.1.0", "--local", "--remote", token="")
        self.assertEqual(0, code, report)
        self.assertIn("--atomic", report)
        self.assertIn("--force-with-lease=refs/tags/v0.1.0:", report)
        self.assertIn("Release and draft state unverified", report)
        self.assertIn("Dry run", report)
        code, report = self.delete("--version", "0.1.0", "--local", "--apply", token="")
        self.assertEqual(2, code, report)
        self.assertIn("authorized GH_TOKEN", report)
        self.assertFalse(any(call.args[0][0] == "push" for call in self.network.call_args_list))
        self.assertEqual(set(self.release_tags), release_tags.local_tags().keys())
        self.assertEqual(set(self.release_tags), release_tags.remote_inventory("origin").keys())

    def test_local_and_remote_only_deletion(self) -> None:
        code, report = self.delete("--tag", "alpha/v0.1.0", "--local", "--apply")
        self.assertEqual(0, code, report)
        self.assertIn("Verified local deletion", report)
        self.assertNotIn("alpha/v0.1.0", release_tags.local_tags())
        self.assertIn("alpha/v0.1.0", release_tags.remote_inventory("origin"))
        code, report = self.delete("--tag", "beta/v0.1.0", "--remote", "--apply")
        self.assertEqual(0, code, report)
        self.assertIn("Verified remote deletion", report)
        self.assertIn("beta/v0.1.0", release_tags.local_tags())
        self.assertNotIn("beta/v0.1.0", release_tags.remote_inventory("origin"))
        _, report = self.invoke("list")
        self.assertIn("alpha/v0.1.0 [remote-only]", report)
        self.assertIn("beta/v0.1.0 [local-only]", report)

    def test_combined_deletion_preserves_unrelated_tags(self) -> None:
        versioning.git("tag", "-am", "Unrelated", "other/v0.1.0")
        self.seed_remote("other/v0.1.0")
        code, report = self.delete("--version", "0.1.0", "--local", "--remote", "--apply")
        self.assertEqual(0, code, report)
        self.assertLess(report.index("Verified remote deletion"), report.index("Verified local deletion"))
        self.assertEqual({"other/v0.1.0"}, release_tags.local_tags().keys())
        self.assertEqual({"other/v0.1.0"}, release_tags.remote_inventory("origin").keys())

    def test_reject_lightweight_and_unselected_revision(self) -> None:
        git = versioning.git
        git("update-ref", "refs/tags/alpha/v0.1.0", self.commit)
        self.remote_git("update-ref", "refs/tags/alpha/v0.1.0", self.commit)
        code, report = self.delete("--tag", "alpha/v0.1.0", "--local", "--apply")
        self.assertEqual(2, code, report)
        self.assertIn("must be annotated", report)
        code, report = self.invoke("delete", "--rev", self.record_distinct(), "--tag",
                                   "beta/v0.1.0", "--remote", "--apply")
        self.assertEqual(2, code, report)
        self.assertIn("peel to", report)

    def test_conflict_includes_same_commit_with_different_annotated_tag_object(self) -> None:
        versioning.git("tag", "-fam", "Different annotation", "v0.1.0")
        _, report = self.invoke("list")
        self.assertIn("v0.1.0 [conflict]", report)
        code, report = self.delete("--tag", "v0.1.0", "--local", "--apply")
        self.assertEqual(2, code, report)
        self.assertIn("Conflicting identities", report)

    def test_metadata_protects_published_immutable_and_draft_records(self) -> None:
        for record, message in [
            ({"tag_name": "v0.1.0", "draft": False, "immutable": False}, "published or immutable"),
            ({"tag_name": "v0.1.0", "draft": True, "immutable": True}, "published or immutable"),
            ({"id": 12, "tag_name": "v0.1.0", "draft": True, "immutable": False}, "draft #12"),
            ({"tag_name": "v0.1.0", "draft": True}, "did not confirm"),
            ({}, "incomplete release record"),
        ]:
            with self.subTest(record=record):
                self.api.releases.return_value = [record]
                code, report = self.delete("--tag", "v0.1.0", "--remote", "--apply")
                self.assertEqual(2, code, report)
                self.assertIn(message, report)
        self.api.request.return_value = {"full_name": "example/project", "permissions": {"push": False}}
        code, report = self.delete("--tag", "v0.1.0", "--local", "--apply")
        self.assertEqual(2, code, report)
        self.assertIn("draft visibility", report)
        self.assertFalse(any(call.args[0][0] == "push" for call in self.network.call_args_list))

    def test_remote_concurrent_change_rejects_the_entire_atomic_push(self) -> None:
        def race(args: list[str]) -> str:
            if args[0] == "push":
                self.remote_git("update-ref", "refs/tags/alpha/v0.1.0", self.commit)
            return self.transport(args)

        self.network.side_effect = race
        code, report = self.delete("--version", "0.1.0", "--remote", "--local", "--apply")
        self.assertEqual(2, code, report)
        self.assertIn("Atomic remote deletion failed", report)
        self.assertEqual(set(self.release_tags), release_tags.local_tags().keys())
        self.assertEqual(set(self.release_tags), release_tags.remote_inventory("origin").keys())

    def test_uncertain_verification_preserves_local_tags_after_remote_success(self) -> None:
        self.api.releases.side_effect = skills.SkillError("listing unavailable")
        code, report = self.delete("--tag", "v0.1.0", "--remote", "--local", "--apply")
        self.assertEqual(2, code, report)
        self.assertIn("listing unavailable", report)
        self.api.releases.side_effect = None

        written = False

        def unreadable(args: list[str]) -> str:
            nonlocal written
            if written:
                raise subprocess.TimeoutExpired(args, 30)
            result = self.transport(args)
            written = args[0] == "push"
            return result

        self.network.side_effect = unreadable
        code, report = self.delete("--tag", "v0.1.0", "--remote", "--local", "--apply")
        self.assertEqual(2, code, report)
        self.assertIn("Remote verification failed after the push", report)
        self.assertIn("v0.1.0", release_tags.local_tags())
        self.assertNotIn("v0.1.0", self.remote_git("tag", "--list").splitlines())

    def test_remote_rejection_leaves_local_refs_in_place(self) -> None:
        def reject(args: list[str]) -> str:
            if args[0] == "push":
                raise subprocess.CalledProcessError(1, args, stderr="private remote details")
            return self.transport(args)

        self.network.side_effect = reject
        code, report = self.delete("--tag", "v0.1.0", "--remote", "--local", "--apply")
        self.assertEqual(2, code, report)
        self.assertIn("Local deletion did not run", report)
        self.assertNotIn("private remote details", report)
        self.assertIn("v0.1.0", release_tags.local_tags())
        self.assertIn("v0.1.0", release_tags.remote_inventory("origin"))

    def test_concurrent_symbolic_tag_cannot_delete_an_unrelated_ref(self) -> None:
        git = versioning.git
        object_id = release_tags.local_tags()["beta/v0.1.0"][0]
        git("update-ref", "refs/tags/keeper", object_id)

        def race(*args: str, **kwargs) -> bytes:
            if args[0] == "update-ref":
                git("symbolic-ref", "refs/tags/beta/v0.1.0", "refs/tags/keeper")
            return git(*args, **kwargs)

        with patch.object(release_tags, "git", side_effect=race):
            self.delete("--version", "0.1.0", "--local", "--apply")
        self.assertIn("keeper", release_tags.local_tags())
        self.assertEqual(object_id, release_tags.local_tags()["keeper"][0])

    def test_local_race_after_remote_success_leaves_no_partial_local_batch(self) -> None:
        git = versioning.git

        def race(*args: str, **kwargs) -> bytes:
            if args[0] == "update-ref":
                git("update-ref", "refs/tags/alpha/v0.1.0", self.commit)
            return git(*args, **kwargs)

        with patch.object(release_tags, "git", side_effect=race):
            code, report = self.delete("--version", "0.1.0", "--remote", "--local", "--apply")
        self.assertEqual(2, code, report)
        self.assertIn("after verified remote deletion", report)
        self.assertEqual(set(self.release_tags), release_tags.local_tags().keys())
        self.assertEqual({}, release_tags.remote_inventory("origin"))
        code, report = self.delete("--tag", "v0.1.0", "--remote", "--local", "--apply")
        self.assertEqual(0, code, report)
        self.assertNotIn("v0.1.0", release_tags.local_tags())
