"""Test release preparation and publication with local commits and a fake remote."""

from __future__ import annotations

import copy
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

TOOLING = Path(__file__).resolve().parents[1] / "tooling"
sys.path.insert(0, str(TOOLING))

import github_release
import release
import skills
import versioning


class FakeGitHub:
    def __init__(self, tip: str) -> None:
        self.tip = tip
        self.protected = True
        self.reviewers = True
        self.tags: dict[str, str] = {}
        self.records: dict[str, dict] = {}
        self.files: dict[int, dict] = {}
        self.events: list[tuple] = []
        self.fail_upload = False
        self.fail_publish: str | None = None
        self.latest: str | None = None

    def default_branch(self) -> tuple[str, str, bool]:
        return "main", self.tip, self.protected

    def has_release_reviewers(self) -> bool:
        return self.reviewers

    def tag_commit(self, tag: str) -> str | None:
        return self.tags.get(tag)

    def releases(self) -> list[dict]:
        return copy.deepcopy(list(self.records.values()))

    def assets(self, release_id: int) -> list[dict]:
        return copy.deepcopy(list(self.files[release_id].values()))

    def release(self, release_id: int) -> dict:
        return next(record for record in self.releases() if record["id"] == release_id)

    def create_draft(self, tag: str, commit: str, title: str, notes: Path) -> None:
        if tag in self.records or self.tags.get(tag) != commit:
            raise AssertionError("Draft creation needs an unused release and the approved tag")
        release_id = len(self.records) + 1
        self.files[release_id] = {}
        self.records[tag] = {"tag_name": tag, "id": release_id, "draft": True, "prerelease": False,
                             "body": notes.read_text(encoding="utf-8"), "published_at": None}
        self.events.append(("draft", tag))

    def upload(self, tag: str, paths: list[Path]) -> None:
        record = self.records[tag]
        if not record["draft"]:
            raise AssertionError("Cannot upload to a published release")
        assets = self.files[record["id"]]
        for path in paths:
            if path.name in assets:
                raise AssertionError("Cannot replace an uploaded asset")
            size, digest = release.file_digest(path)
            assets[path.name] = {"name": path.name, "size": size, "digest": digest, "state": "uploaded"}
            self.events.append(("upload", tag, path.name))
            if self.fail_upload:
                self.fail_upload = False
                raise skills.SkillError("fixture upload interrupted")

    def publish(self, release_id: int, *, latest: bool) -> dict:
        record = next(item for item in self.records.values() if item["id"] == release_id)
        tag = record["tag_name"]
        if self.fail_publish == tag:
            self.fail_publish = None
            raise skills.SkillError("fixture publication interrupted")
        if not record["draft"]:
            raise AssertionError("Cannot republish an existing release")
        record.update(draft=False, published_at="2026-11-29T00:00:00Z")
        self.events.append(("publish", tag, latest))
        if latest:
            self.latest = tag
        return copy.deepcopy(record)


@unittest.skipUnless(shutil.which("git"), "Git is required for release planning")
class ReleaseTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(temporary.name).resolve()
        self.root = self.workspace / "source"
        self.root.mkdir()
        root = patch.object(skills, "REPOSITORY", self.root)
        root.start()
        self.addCleanup(root.stop)
        self.git_env = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
                        "GIT_ALLOW_PROTOCOL": "", "GIT_TERMINAL_PROMPT": "0"}
        self.git("init", "-q")
        self.catalog = {"name": "engineering-agent-skills", "version": "0.1.0", "categories": [
            {"id": "engineering", "name": "Engineering", "skills": [
                {"id": "alpha", "version": "0.1.0"}, {"id": "beta", "version": "0.1.0"},
            ]},
        ]}
        for skill in ("alpha", "beta"):
            folder = self.root / "skills/engineering" / skill
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text(f"---\nname: {skill}\ndescription: Fixture.\n---\n# Instructions\n",
                                             encoding="utf-8")
        self.commit = self.record_commit()
        self.remote = FakeGitHub(self.commit)
        self.bundle = self.workspace / "bundle"

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-c", "user.name=Release Fixture", "-c", "user.email=fixture@example.invalid",
                               *args], cwd=self.root, env=self.git_env, capture_output=True, check=True,
                              text=True, timeout=10).stdout.strip()

    def record_commit(self, message: str = "Fixture snapshot") -> str:
        (self.root / "catalog.json").write_text(json.dumps(self.catalog), encoding="utf-8")
        self.git("add", "--all")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def change(self, skill: str, version: str) -> None:
        entry = next(item for item in self.catalog["categories"][0]["skills"] if item["id"] == skill)
        entry["version"] = version
        with (self.root / "skills/engineering" / skill / "SKILL.md").open("a", encoding="utf-8") as file:
            file.write(f"Change for {version}.\n")

    def env(self, **overrides: str) -> dict[str, str]:
        return {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_SHA": self.commit,
                "GITHUB_REF": "refs/heads/main", **overrides}

    def authorized(self, *tags: str, **options: str) -> tuple[release.Plan, dict]:
        env = self.env(RELEASE_PUBLISH="true", RELEASE_PUBLICATION_ENABLED="true",
                       RELEASE_APPROVED_TAGS=",".join(tags), **options)
        plan = release.plan_from_env(env)
        self.remote.tags.update({tag: plan.commit for tag in tags})
        return plan, env

    def seed(self, commit: str, target: release.Target) -> None:
        """Seed a historical record using canonical per-target artifact bytes."""
        _, snapshot = versioning.baseline_snapshot(commit)
        plan = release.Plan(commit, snapshot, [target])
        bundle = self.workspace / f"seed-{len(self.remote.records)}"
        release.prepare(plan, FakeGitHub(commit), bundle)
        directory = bundle / target.directory
        self.remote.tags[target.tag] = commit
        self.remote.create_draft(target.tag, commit, target.title, directory / release.NOTES)
        self.remote.upload(target.tag, list((directory / release.ASSETS).iterdir()))
        self.remote.publish(self.remote.records[target.tag]["id"], latest=target.skill is None)
        self.remote.events.clear()

    def test_initial_toolkit_prepare_needs_no_tags_or_publication_permissions(self) -> None:
        plan = release.plan_from_env(self.env())
        self.assertEqual(["v0.1.0"], [target.tag for target in plan.targets])
        release.prepare(plan, self.remote, self.bundle)
        self.assertEqual(1, len(release.bundle_files(plan, self.bundle)))
        notes = (self.bundle / "toolkit/notes.md").read_text(encoding="utf-8")
        self.assertIn("Initial release", notes)
        self.assertIn("`alpha` `0.1.0`", notes)
        self.assertEqual([], self.remote.events)
        self.assertEqual({}, self.remote.tags)
        self.assertEqual("", self.git("status", "--porcelain"))

    def test_skills_and_combined_keep_independent_batches_and_manifests(self) -> None:
        for mode, options, directories in (
            ("skills", {"RELEASE_SKILLS": "beta, alpha"}, {"skill-alpha", "skill-beta"}),
            ("combined", {"RELEASE_ALL_SKILLS": "true"}, {"toolkit", "skill-alpha", "skill-beta"}),
        ):
            with self.subTest(mode=mode):
                plan = release.plan_from_env(self.env(RELEASE_MODE=mode, **options))
                bundle = self.workspace / mode
                release.prepare(plan, self.remote, bundle)
                self.assertEqual(directories, {entry.name for entry in bundle.iterdir()})
                for target, files in release.bundle_files(plan, bundle).items():
                    self.assertEqual(target.filenames, files.keys())
                    manifest = json.loads((bundle / target.directory / "assets/manifest.json").read_bytes())
                    self.assertEqual(self.commit, manifest["source_revision"])
                    self.assertEqual(1, len(manifest["artifacts"]))
                    self.assertEqual(target.skill, manifest["artifacts"][0]["skill_id"])
                self.assertEqual([], self.remote.events)

    def test_input_validation_rejects_missing_selection_injection_and_wrong_approval(self) -> None:
        for options in ({"RELEASE_REVISION": "HEAD"}, {"RELEASE_MODE": "other"}, {"RELEASE_MODE": "skills"},
                        {"RELEASE_MODE": "skills", "RELEASE_SKILLS": "alpha; echo unsafe"},
                        {"RELEASE_MODE": "combined", "RELEASE_SKILLS": "alpha,,beta"},
                        {"RELEASE_MODE": "combined", "RELEASE_SKILLS": "alpha", "RELEASE_ALL_SKILLS": "true"},
                        {"RELEASE_ALL_SKILLS": "true"}, {"RELEASE_PUBLISH": "true"},
                        {"RELEASE_PUBLISH": "true", "RELEASE_APPROVED_TAGS": "v0.2.0"},
                        {"RELEASE_APPROVED_TAGS": "v0.1.0"}, {"RELEASE_ATTEST": "true"}):
            with self.subTest(options=options), self.assertRaises(skills.SkillError):
                release.plan_from_env(self.env(**options))

    def test_publication_gate_requires_manual_authorization_and_protected_ancestry(self) -> None:
        plan, env = self.authorized("v0.1.0")
        release.prepare(plan, self.remote, self.bundle)
        for overrides in ({"RELEASE_PUBLICATION_ENABLED": "false"}, {"GITHUB_EVENT_NAME": "push"},
                          {"GITHUB_ACTIONS": "false"}, {"GITHUB_REF": "refs/heads/topic"}):
            with self.subTest(overrides=overrides), self.assertRaises(skills.SkillError):
                release.publish(plan, self.remote, self.bundle, {**env, **overrides})
        self.remote.protected = False
        with self.assertRaisesRegex(skills.SkillError, "protected default branch"):
            release.publish(plan, self.remote, self.bundle, env)
        self.remote.protected = True
        self.remote.reviewers = False
        with self.assertRaisesRegex(skills.SkillError, "required reviewers"):
            release.publish(plan, self.remote, self.bundle, env)
        self.remote.reviewers = True
        self.remote.tip = "a" * 40
        with self.assertRaisesRegex(skills.SkillError, "reachable"):
            release.publish(plan, self.remote, self.bundle, env)
        self.assertEqual([], self.remote.events)

    def test_expected_tag_must_exist_and_match_the_candidate_commit(self) -> None:
        plan, env = self.authorized("v0.1.0")
        release.prepare(plan, self.remote, self.bundle)
        self.remote.tags.clear()
        with self.assertRaisesRegex(skills.SkillError, "existing approved tag"):
            release.publish(plan, self.remote, self.bundle, env)
        self.remote.tags["v0.1.0"] = "a" * 40
        with self.assertRaisesRegex(skills.SkillError, "different commit"):
            release.publish(plan, self.remote, self.bundle, env)
        self.assertEqual([], self.remote.events)

    def test_history_uses_semver_and_includes_skills_from_every_toolkit_release(self) -> None:
        self.seed(self.commit, release.Target(None, "0.1.0"))
        self.change("alpha", "0.10.0")
        newer = self.record_commit("Improve alpha @example")
        self.seed(newer, release.Target("alpha", "0.10.0"))
        self.change("beta", "0.9.0")
        self.catalog["version"] = "0.2.0"
        toolkit = self.record_commit()
        self.seed(toolkit, release.Target(None, "0.2.0"))
        history = release.released_history(self.remote)
        self.assertEqual(toolkit, history.toolkit.commit)
        self.assertEqual(newer, history.skills["alpha"].commit)
        self.assertEqual(toolkit, history.skills["beta"].commit)

        self.change("alpha", "0.9.0")
        self.catalog["version"] = "0.3.0"
        candidate = self.record_commit()
        plan = release.plan_from_env(self.env(RELEASE_REVISION=candidate, RELEASE_MODE="combined",
                                              RELEASE_SKILLS="alpha"))
        with self.assertRaisesRegex(skills.SkillError, "regressed from 0.10.0 to 0.9.0"):
            release.prepare(plan, self.remote, self.bundle)
        self.assertFalse(self.bundle.exists())

    def test_renamed_repository_resolves_published_baselines(self) -> None:
        self.seed(self.commit, release.Target(None, "0.1.0"))
        self.change("alpha", "0.2.0")
        newer = self.record_commit()
        self.seed(newer, release.Target("alpha", "0.2.0"))
        for tag, record in self.remote.records.items():
            record["html_url"] = f"https://github.com/example/former-name/releases/tag/{tag}"
        responses = {"/releases?per_page=100&page=1": self.remote.releases()}
        for tag, record in self.remote.records.items():
            responses[f"/git/ref/tags/{tag}"] = {
                "ref": f"refs/tags/{tag}", "object": {"type": "commit", "sha": self.remote.tags[tag]},
            }
            responses[f"/releases/{record['id']}/assets?per_page=100&page=1"] = [
                {"id": index, **asset} for index, asset in enumerate(self.remote.assets(record["id"]), 1)
            ]
        api = "https://api.github.com/repos/ih0r-d/skills"
        remote = github_release.GitHub("ih0r-d/skills", "mock-token")

        def respond(request, *, timeout):
            self.assertTrue(request.full_url.startswith(api + "/"))
            return BytesIO(json.dumps(responses[request.full_url.removeprefix(api)]).encode())

        with patch.object(remote.opener, "open", side_effect=respond):
            history = release.released_history(remote)
        self.assertEqual(self.commit, history.toolkit.commit)
        self.assertEqual(newer, history.skills["alpha"].commit)
        self.assertEqual(self.commit, history.skills["beta"].commit)

    def test_older_toolkit_cannot_bypass_newer_independent_baseline(self) -> None:
        self.seed(self.commit, release.Target(None, "0.1.0"))
        self.change("alpha", "0.2.0")
        published = self.record_commit()
        self.seed(published, release.Target("alpha", "0.2.0"))
        self.change("alpha", "0.2.0")
        self.catalog["version"] = "0.2.0"
        changed = self.record_commit()
        plan = release.plan_from_env(self.env(RELEASE_REVISION=changed))
        with self.assertRaisesRegex(skills.SkillError, "package changed at already released version 0.2.0"):
            release.prepare(plan, self.remote, self.bundle)

    def test_incomplete_or_inconsistent_published_history_fails_closed(self) -> None:
        self.seed(self.commit, release.Target(None, "0.1.0"))
        self.remote.tags["v0.1.0"] = "a" * 40
        with self.assertRaisesRegex(skills.SkillError, "no longer resolves"):
            release.released_history(self.remote)
        self.remote.tags["v0.1.0"] = self.commit
        self.remote.files[1].pop("manifest.json")
        with self.assertRaisesRegex(skills.SkillError, "Incomplete or conflicting assets"):
            release.released_history(self.remote)

    def test_history_rejects_inconsistent_skill_content_at_one_published_version(self) -> None:
        self.seed(self.commit, release.Target(None, "0.1.0"))
        self.change("alpha", "0.1.0")
        self.seed(self.record_commit(), release.Target("alpha", "0.1.0"))
        with self.assertRaisesRegex(skills.SkillError, "Published history reused alpha 0.1.0"):
            release.released_history(self.remote)

    def test_drafts_and_unrelated_tags_are_not_baselines(self) -> None:
        self.remote.tags["v0.2.0"] = "a" * 40  # A tag without a GitHub Release.
        self.remote.records["v0.9.0"] = {"id": 1, "tag_name": "v0.9.0", "draft": True}
        self.remote.records["docs-2026"] = {"id": 2, "tag_name": "docs-2026", "draft": False}
        history = release.released_history(self.remote)
        self.assertIsNone(history.toolkit)
        self.assertEqual({}, history.skills)
        release.prepare(release.plan_from_env(self.env()), self.remote, self.bundle)
        self.assertEqual([], self.remote.events)

    def test_duplicate_published_release_is_idempotent_and_preserves_latest(self) -> None:
        toolkit, env = self.authorized("v0.1.0")
        release.prepare(toolkit, self.remote, self.bundle)
        release.publish(toolkit, self.remote, self.bundle, env)
        actions = self.remote.events.copy()
        release.publish(toolkit, self.remote, self.bundle, env)
        self.assertEqual(actions, self.remote.events)

        independent, env = self.authorized("alpha/v0.1.0", "beta/v0.1.0", RELEASE_MODE="skills",
                                           RELEASE_SKILLS="alpha,beta")
        bundle = self.workspace / "independent"
        release.prepare(independent, self.remote, bundle)
        release.publish(independent, self.remote, bundle, env)
        self.assertEqual("v0.1.0", self.remote.latest)
        self.assertIn(("publish", "alpha/v0.1.0", False), self.remote.events)
        self.assertIn(("publish", "beta/v0.1.0", False), self.remote.events)

    def test_retry_resumes_partial_upload_and_partial_combined_publication(self) -> None:
        plan, env = self.authorized("alpha/v0.1.0", "beta/v0.1.0", "v0.1.0", RELEASE_MODE="combined",
                                    RELEASE_ALL_SKILLS="true")
        release.prepare(plan, self.remote, self.bundle)
        self.remote.fail_upload = True
        with self.assertRaisesRegex(skills.SkillError, "upload interrupted"):
            release.publish(plan, self.remote, self.bundle, env)
        self.assertTrue(all(record["draft"] for record in self.remote.records.values()))

        self.remote.fail_publish = "beta/v0.1.0"
        with self.assertRaisesRegex(skills.SkillError, "publication interrupted"):
            release.publish(plan, self.remote, self.bundle, env)
        self.assertFalse(self.remote.records["alpha/v0.1.0"]["draft"])
        self.assertTrue(self.remote.records["v0.1.0"]["draft"])

        release.publish(plan, self.remote, self.bundle, env)
        self.assertFalse(any(item["draft"] for item in self.remote.records.values()))
        self.assertEqual(9, sum(event[0] == "upload" for event in self.remote.events))
        self.assertEqual([("publish", "alpha/v0.1.0", False), ("publish", "beta/v0.1.0", False),
                          ("publish", "v0.1.0", True)], [event for event in self.remote.events if event[0] == "publish"])

    def test_unrelated_draft_and_tampered_transfer_are_preserved(self) -> None:
        plan, env = self.authorized("v0.1.0")
        release.prepare(plan, self.remote, self.bundle)
        asset = self.bundle / "toolkit/assets/manifest.json"
        original = asset.read_bytes()
        asset.write_bytes(original + b" ")
        with self.assertRaisesRegex(skills.SkillError, "manifest.json"):
            release.publish(plan, self.remote, self.bundle, env)
        asset.write_bytes(original)
        self.remote.records["v0.1.0"] = {"tag_name": "v0.1.0", "id": 1, "draft": True,
                                        "prerelease": False, "body": "New draft from elsewhere"}
        with self.assertRaisesRegex(skills.SkillError, "no verified source"):
            release.publish(plan, self.remote, self.bundle, env)
        self.assertEqual([], self.remote.events)


class GitHubProtocolTests(unittest.TestCase):
    def setUp(self) -> None:
        self.remote = github_release.GitHub("example/project", "mock-token")

    def test_pagination_and_incomplete_pages(self) -> None:
        records = [{"id": number} for number in range(100)]
        with patch.object(self.remote, "request", side_effect=[records, [{"id": 100}]]):
            self.assertEqual(101, len(self.remote.releases()))
        with patch.object(self.remote, "request", side_effect=[records, [{"id": 2}]]):
            with self.assertRaisesRegex(skills.SkillError, "duplicated"):
                self.remote.releases()

    def test_release_cli_uses_current_repository_slug(self) -> None:
        remote = github_release.GitHub("ih0r-d/skills", "mock-token")
        with patch.object(github_release.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)) as run:
            remote.upload("v0.1.0", [Path("artifact.zip")])
        self.assertEqual([
            "gh", "release", "upload", "v0.1.0", "artifact.zip", "--repo", "github.com/ih0r-d/skills",
        ], run.call_args.args[0])

    def test_repository_redirect_fails_with_current_name_guidance(self) -> None:
        url = "https://api.github.com/repos/example/project/releases?per_page=100&page=1"
        redirect = HTTPError(url, 301, "Moved Permanently",
                             {"Location": "https://api.github.com/repositories/123/releases"}, None)
        with patch.object(self.remote.opener, "open", side_effect=redirect) as opener:
            with self.assertRaisesRegex(skills.SkillError, "Use the repository's current owner/name"):
                self.remote.releases()
        opener.assert_called_once()

    def test_annotated_tag_is_peeled_and_exact_ref_checked(self) -> None:
        target = "alpha/v0.1.0"
        ref = {"ref": "refs/tags/" + target, "object": {"type": "tag", "sha": "a" * 40}}
        tag = {"object": {"type": "commit", "sha": "b" * 40}}
        with patch.object(self.remote, "request", side_effect=[ref, tag]):
            self.assertEqual("b" * 40, self.remote.tag_commit(target))
        with patch.object(self.remote, "request", return_value=ref):
            with self.assertRaisesRegex(skills.SkillError, "exact tag"):
                self.remote.tag_commit("beta/v0.1.0")

    def test_create_requires_existing_tag_and_upload_has_no_overwrite_flag(self) -> None:
        with patch.object(self.remote, "gh") as gh:
            self.remote.create_draft("v0.1.0", "a" * 40, "Toolkit", Path("notes.md"))
            self.assertIn("--verify-tag", gh.call_args.args)
            self.assertIn("--draft", gh.call_args.args)
            self.remote.upload("v0.1.0", [Path("artifact.zip")])
            self.assertEqual(("upload", "v0.1.0", "artifact.zip"), gh.call_args.args)

    def test_approval_environment_must_have_required_reviewers(self) -> None:
        environment = {"name": "release-publication", "protection_rules": []}
        with patch.object(self.remote, "request", return_value=environment):
            self.assertFalse(self.remote.has_release_reviewers())
            environment["protection_rules"] = [{"type": "required_reviewers", "reviewers": [{"type": "Team"}]}]
            self.assertTrue(self.remote.has_release_reviewers())
