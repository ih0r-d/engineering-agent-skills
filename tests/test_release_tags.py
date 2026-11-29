"""Verify local release tag preparation in disposable Git repositories."""

from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import json
import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tooling"))

import release_tags
from release_plan import PREPARATION_HEADER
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
        os.environ.pop("GH_TOKEN", None)
        os.environ.pop("GITHUB_TOKEN", None)
        versioning.git("init", "-q")
        self.catalog = {"name": "engineering-agent-skills", "version": "0.1.0", "categories": [
            {"id": "engineering", "name": "Engineering",
             "skills": [{"id": name, "version": "0.1.0"} for name in ("alpha", "beta")]},
        ]}
        for name in ("alpha", "beta"):
            folder = self.root / "skills/engineering" / name
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: Fixture.\n---\n# Workflow\n")
        self.base = self.record()
        data = {"source": self.base, "baselines": {},
                "versions": {"toolkit": "0.1.0", "alpha": "0.1.0", "beta": "0.1.0"}}
        (self.root / "CHANGELOG.md").write_text(f"# Changelog\n\n{PREPARATION_HEADER}{json.dumps(data)} -->\n")
        self.commit = self.record()
        self.origin = release_tags.Origin("main", self.commit, {})

    def record(self) -> str:
        (self.root / "catalog.json").write_text(json.dumps(self.catalog))
        versioning.git("add", ".")
        versioning.git("commit", "-qm", "feat: fixture")
        return versioning.git("rev-parse", "HEAD").decode().strip()

    def plan(self, mode="combined", names=None, all_skills=True):
        return release_tags.plan_tags(self.commit, mode, names or [], all_skills, self.origin)

    def connect_remote(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.upstream = Path(directory.name)
        self.remote_git("init", "--bare", "-q")
        self.remote_git("symbolic-ref", "HEAD", "refs/heads/main")
        versioning.git("remote", "add", "origin", str(self.upstream))
        self.transport(["push", "origin", f"{self.commit}:refs/heads/main"])

    def remote_git(self, *args: str) -> str:
        return subprocess.run(["git", *args], cwd=self.upstream, check=True,
                              capture_output=True, text=True).stdout

    def transport(self, args: list[str]) -> str:
        return subprocess.run(["git", *args], cwd=self.root,
                              env={**os.environ, "GIT_ALLOW_PROTOCOL": "file"}, check=True,
                              capture_output=True, text=True).stdout

    def seed_remote(self, *tags: str) -> None:
        self.transport(["push", "origin", *(f"refs/tags/{tag}" for tag in tags)])

    def invoke(self, *args: str) -> tuple[int, str]:
        output = io.StringIO()
        with (patch.object(sys, "argv", ["release_tags.py", *args]),
              redirect_stdout(output), redirect_stderr(output)):
            status = release_tags.main()
        return status, output.getvalue()


class ReleaseTagsTests(ReleaseTagsFixture):
    def test_creation_requires_the_merged_preparation_revision(self) -> None:
        with self.assertRaisesRegex(skills.SkillError, "require the merged release preparation revision"):
            release_tags.plan_tags(self.base, "toolkit", [], False, self.origin)
        later = self.record_distinct()
        with self.assertRaisesRegex(skills.SkillError, "first parent"):
            release_tags.plan_tags(later, "toolkit", [], False, release_tags.Origin("main", later, {}))
        tree = versioning.git("rev-parse", f"{self.commit}^{{tree}}").decode().strip()
        merged = versioning.git("commit-tree", tree, "-p", self.base, "-p", self.commit,
                                "-m", "Merge release preparation").decode().strip()
        origin = release_tags.Origin("main", merged, {})
        with self.assertRaisesRegex(skills.SkillError, "reachable from the origin default branch"):
            release_tags.plan_tags(self.commit, "toolkit", [], False, origin)
        self.assertEqual(merged, release_tags.plan_tags(merged, "toolkit", [], False, origin).commit)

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
                report = release_tags.describe(plan, self.origin, {}, mode, all_skills, set())
                self.assertIn("approved_tags: " + ",".join(tags), report)
                self.assertIn("would create locally", report)
                self.assertEqual({}, release_tags.local_inventory())

    def test_new_tags_are_annotated_and_matching_tags_are_idempotent(self) -> None:
        plan = self.plan()
        release_tags.write_tags(plan, {}, self.origin)
        local = release_tags.local_inventory()
        self.assertEqual(3, len(local))
        for tag, ref in local.items():
            self.assertEqual(b"tag", versioning.git("cat-file", "-t", ref.object_id).strip())
            self.assertEqual(self.commit, ref.peeled, tag)
        release_tags.check_conflicts(plan, local, self.origin)
        release_tags.write_tags(plan, local, self.origin)
        self.assertEqual(local, release_tags.local_inventory())

    def test_remote_matching_tag_is_omitted_from_push_and_untouched(self) -> None:
        self.origin.tags["alpha/v0.1.0"] = release_tags.TagRef("a" * 40, self.commit, "annotated")
        plan = self.plan()
        local = release_tags.write_tags(plan, {}, self.origin)
        self.assertNotIn("alpha/v0.1.0", local)
        report = release_tags.describe(plan, self.origin, local, "combined", True, set(local))
        self.assertNotIn("refs/tags/alpha/v0.1.0", report)
        self.assertIn("approved_tags: alpha/v0.1.0,beta/v0.1.0,v0.1.0", report)

    def test_local_and_remote_conflicts_and_dirty_tree_fail(self) -> None:
        plan = self.plan()
        with self.assertRaisesRegex(skills.SkillError, "at local must be annotated"):
            release_tags.check_conflicts(
                plan, {"v0.1.0": release_tags.TagRef("a" * 40, "b" * 40, "annotated")}, self.origin)
        self.origin.tags["alpha"] = release_tags.TagRef(self.commit, self.commit, "lightweight")
        with self.assertRaisesRegex(skills.SkillError, "origin ref namespace"):
            release_tags.check_conflicts(plan, {}, self.origin)
        self.origin.tags.clear()
        self.origin.tags["v0.1.0"] = release_tags.TagRef("a" * 40, "b" * 40, "annotated")
        with self.assertRaisesRegex(skills.SkillError, "at origin must be annotated"):
            release_tags.check_conflicts(plan, {}, self.origin)
        unpublished = self.record_distinct()
        with self.assertRaisesRegex(skills.SkillError, "reachable from the origin default branch"):
            release_tags.plan_tags(unpublished, "toolkit", [], False, self.origin)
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
        self.assertEqual({"beta/v0.1.0"}, release_tags.local_inventory().keys())

    def record_distinct(self) -> str:
        (self.root / "notes").touch()
        return self.record()

    def test_origin_retains_tag_identity_and_rejects_different_push_destination(self) -> None:
        self.connect_remote()
        versioning.git("tag", "-am", "Test", "alpha/v0.1.0")
        self.seed_remote("alpha/v0.1.0")
        origin = release_tags.read_origin()
        self.assertEqual(self.commit, origin.tip)
        self.assertEqual("main", origin.branch)
        self.assertEqual(release_tags.local_inventory(), origin.tags)
        versioning.git("remote", "set-url", "--push", "origin", str(self.upstream / "different.git"))
        with self.assertRaisesRegex(skills.SkillError, "identical fetch and push URL"):
            release_tags.read_origin()
        code, report = self.invoke("delete", "--rev", self.commit, "--tag", "alpha/v0.1.0", "--remote", "--apply")
        self.assertEqual(2, code, report)
        self.assertIn("identical fetch and push URL", report)
        self.assertIn("alpha/v0.1.0", self.remote_git("tag", "--list").splitlines())

    def test_printed_push_pins_the_annotation_and_refuses_to_replace_origin_tags(self) -> None:
        self.connect_remote()
        code, report = self.invoke("combined", "--rev", self.commit, "--all-skills")
        self.assertEqual(0, code, report)
        self.assertIn("would create locally", report)
        self.assertEqual({}, release_tags.local_inventory())
        self.assertEqual({}, release_tags.remote_inventory("origin"))

        code, report = self.invoke("combined", "--rev", self.commit, "--all-skills", "--apply")
        self.assertEqual(0, code, report)
        command = shlex.split(next(line.removeprefix("Atomic push: ") for line in report.splitlines()
                                   if line.startswith("Atomic push: ")))
        approved = release_tags.local_inventory()
        self.assertIn("--atomic", command)
        self.assertIn(f"{approved['v0.1.0'].object_id}:refs/tags/v0.1.0", command)
        self.assertEqual({}, release_tags.remote_inventory("origin"))

        versioning.git("tag", "-fam", "Concurrent annotation", "v0.1.0")
        self.seed_remote("v0.1.0")
        unexpected = release_tags.remote_inventory("origin")
        with self.assertRaises(subprocess.CalledProcessError):
            self.transport(command[1:])
        self.assertEqual({"v0.1.0"}, unexpected.keys())
        self.assertEqual(unexpected, release_tags.remote_inventory("origin"))

        self.remote_git("update-ref", "-d", "refs/tags/v0.1.0", unexpected["v0.1.0"].object_id)
        self.transport(command[1:])
        self.assertEqual(approved, release_tags.remote_inventory("origin"))
        code, report = self.invoke("toolkit", "--rev", self.commit, "--apply")
        self.assertEqual(2, code, report)
        self.assertIn("Conflicting local and origin identities", report)


class ReleaseTagManagementTests(ReleaseTagsFixture):
    def setUp(self) -> None:
        super().setUp()
        self.connect_remote()
        network = patch.object(release_tags, "network_git", wraps=release_tags.network_git)
        self.network = network.start()
        self.addCleanup(network.stop)
        self.release_tags = ("alpha/v0.1.0", "beta/v0.1.0", "v0.1.0")
        release_tags.write_tags(self.plan(), {}, self.origin)
        self.seed_remote(*self.release_tags)

    def delete(self, *args: str) -> tuple[int, str]:
        return self.invoke("delete", "--rev", self.commit, *args)

    def test_inventory_filters_and_exposes_object_ids_and_type(self) -> None:
        versioning.git("tag", "notes")
        versioning.git("tag", "beta/v0.2.0")
        code, report = self.invoke("list", "--version", "0.1.0", "--skill", "alpha", "--rev", self.commit)
        self.assertEqual(0, code, report)
        self.assertIn("alpha/v0.1.0 [synchronized]", report)
        self.assertIn(release_tags.local_inventory()["alpha/v0.1.0"].object_id, report)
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

    def test_version_preview_never_writes(self) -> None:
        code, report = self.delete("--version", "0.1.0", "--local", "--remote")
        self.assertEqual(0, code, report)
        self.assertIn("--atomic", report)
        self.assertIn("--force-with-lease=refs/tags/v0.1.0:", report)
        self.assertIn("verify associated published releases and drafts", report)
        self.assertIn("Dry run", report)
        self.assertFalse(any(call.args[0][0] == "push" for call in self.network.call_args_list))
        self.assertEqual(set(self.release_tags), release_tags.local_inventory().keys())
        self.assertEqual(set(self.release_tags), release_tags.remote_inventory("origin").keys())

    def test_local_and_remote_only_deletion(self) -> None:
        code, report = self.delete("--tag", "alpha/v0.1.0", "--local", "--apply")
        self.assertEqual(0, code, report)
        self.assertIn("Verified local deletion", report)
        self.assertNotIn("alpha/v0.1.0", release_tags.local_inventory())
        self.assertIn("alpha/v0.1.0", release_tags.remote_inventory("origin"))
        code, report = self.delete("--tag", "beta/v0.1.0", "--remote", "--apply")
        self.assertEqual(0, code, report)
        self.assertIn("Verified remote deletion", report)
        self.assertIn("beta/v0.1.0", release_tags.local_inventory())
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
        self.assertEqual({"other/v0.1.0"}, release_tags.local_inventory().keys())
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

    def test_unavailable_git_inventory_blocks_deletion(self) -> None:
        self.network.side_effect = subprocess.TimeoutExpired(["git", "ls-remote"], 30)
        code, report = self.delete("--tag", "v0.1.0", "--local", "--remote", "--apply")
        self.assertEqual(2, code, report)
        self.assertIn("Could not read origin refs", report)
        self.assertFalse(any(call.args[0][0] == "push" for call in self.network.call_args_list))
        self.assertIn("v0.1.0", release_tags.local_inventory())
        self.assertIn("v0.1.0", self.remote_git("tag", "--list").splitlines())

    def test_remote_concurrent_change_rejects_the_entire_atomic_push(self) -> None:
        def race(args: list[str]) -> str:
            if args[0] == "push":
                self.remote_git("update-ref", "refs/tags/alpha/v0.1.0", self.commit)
            return self.transport(args)

        self.network.side_effect = race
        code, report = self.delete("--version", "0.1.0", "--remote", "--local", "--apply")
        self.assertEqual(2, code, report)
        self.assertIn("Atomic remote deletion failed", report)
        self.assertEqual(set(self.release_tags), release_tags.local_inventory().keys())
        self.assertEqual(set(self.release_tags), release_tags.remote_inventory("origin").keys())

    def test_uncertain_verification_preserves_local_tags_after_remote_success(self) -> None:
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
        self.assertIn("v0.1.0", release_tags.local_inventory())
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
        self.assertIn("v0.1.0", release_tags.local_inventory())
        self.assertIn("v0.1.0", release_tags.remote_inventory("origin"))

    def test_concurrent_symbolic_tag_cannot_delete_an_unrelated_ref(self) -> None:
        git = versioning.git
        object_id = release_tags.local_inventory()["beta/v0.1.0"].object_id
        git("update-ref", "refs/tags/keeper", object_id)

        def race(*args: str, **kwargs) -> bytes:
            if args[0] == "update-ref":
                git("symbolic-ref", "refs/tags/beta/v0.1.0", "refs/tags/keeper")
            return git(*args, **kwargs)

        with patch.object(release_tags, "git", side_effect=race):
            self.delete("--version", "0.1.0", "--local", "--apply")
        self.assertIn("keeper", release_tags.local_inventory())
        self.assertEqual(object_id, release_tags.local_inventory()["keeper"].object_id)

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
        self.assertEqual(set(self.release_tags), release_tags.local_inventory().keys())
        self.assertEqual({}, release_tags.remote_inventory("origin"))
        code, report = self.delete("--tag", "v0.1.0", "--remote", "--local", "--apply")
        self.assertEqual(0, code, report)
        self.assertNotIn("v0.1.0", release_tags.local_inventory())
