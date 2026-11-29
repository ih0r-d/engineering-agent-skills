"""Exercise version and changelog preparation, PR recovery, and the publication gate."""

import contextlib
import io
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


class PreparationRemote(FakeGitHub):
    repository = "example/skills"
    token = "fixture-credential"

    def __init__(self, tip):
        super().__init__(tip)
        self.head = None
        self.pull = None
        self.writes = []
        self.lightweight = set()

    def tag_commit(self, tag, *, annotated=False):
        if annotated and tag in self.lightweight:
            raise skills.SkillError("Release tag must be annotated")
        return super().tag_commit(tag, annotated=annotated)

    def preparation_pulls(self, _branch):
        if not self.pull:
            return []
        return [self.pull | {"head": self.pull["head"] | {"sha": self.head}}]

    def write_preparation_pull(self, fields, number=None):
        self.writes.append(number)
        pull = self.pull if number else {
            "number": 7, "head": {"ref": release_prepare.BRANCH, "repo": {"full_name": self.repository}},
            "base": {"ref": "main", "repo": {"full_name": self.repository}},
        }
        self.pull = pull | {key: fields[key] for key in ("title", "body")}
        return self.pull


@unittest.skipUnless(shutil.which("git"), "Git is required for release preparation")
class PreparationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(temporary.name)
        self.root = self.workspace / "source"
        self.root.mkdir()
        self.set_mock(patch.object(skills, "REPOSITORY", self.root))
        self.set_mock(patch.dict(os.environ, {
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_AUTHOR_NAME": "Fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
            "GIT_COMMITTER_NAME": "Fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
        }))
        self.git("init", "-q", "-b", "main")
        self.git("remote", "add", "origin", "https://github.com/example/skills.git")
        (self.root / "catalog.json").write_text(json.dumps({
            "name": "engineering-agent-skills", "version": "0.1.0",
            "categories": [{"id": "engineering", "name": "Engineering",
                            "skills": [{"id": name, "version": "0.1.0"} for name in ("alpha", "beta")]}],
        }) + "\n")
        (self.root / "README.md").write_text(
            f"# Fixture\n\n{BEGIN}\n\n**Development version:** `0.1.0`\n\n{END}\n")
        (self.root / "CHANGELOG.md").write_text("# Changelog\n\nNo toolkit releases have been published.\n")
        for name in ("alpha", "beta"):
            path = self.root / f"skills/engineering/{name}/SKILL.md"
            path.parent.mkdir(parents=True)
            path.write_text(f"---\nname: {name}\ndescription: Fixture\n---\n# Fixture\n")
        self.source = self.commit("feat: add fixture packages")
        self.remote = PreparationRemote(self.source)
        self.renderer = self.set_mock(patch.object(release.changelog, "render_changes",
                                                  side_effect=self.fixture_changes))

    def set_mock(self, manager):
        result = manager.start()
        self.addCleanup(manager.stop)
        return result

    def git(self, *args):
        return versioning.git(*args).decode().strip()

    def commit(self, message):
        self.git("add", ".")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    @staticmethod
    def fixture_changes(commit, base, *, skill=None, path=""):
        return f"### Changes\n- {skill or 'toolkit'} since {base or 'root'} at {commit}"

    def propose(self, **options):
        env = {f"PREPARE_{key.upper()}": value for key, value in options.items()}
        return release_prepare.prepare_proposal(self.source, self.remote, env)

    def make_candidate(self, proposal):
        commit = release_prepare.make_commit(proposal, None)
        self.remote.tip = commit
        _, snapshot = versioning.baseline_snapshot(commit)
        return release.Plan(commit, snapshot, proposal.candidate.targets)

    def publish_candidate(self, plan, bundle):
        self.remote.tags.update({target.tag: plan.commit for target in plan.targets})
        approved = ",".join(target.tag for target in plan.targets)
        env = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_SHA": plan.commit,
               "GITHUB_REF": "refs/heads/main", "RELEASE_PUBLICATION_ENABLED": "true",
               "RELEASE_APPROVED_TAGS": approved}
        release.publish(release.Plan(plan.commit, plan.snapshot, plan.targets, True), self.remote, bundle, env)
        return env

    def apply_args(self, proposal, **changes):
        return {"PREPARE_APPLY": "true", "GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch",
                "GITHUB_SHA": self.source, "GITHUB_REF": "refs/heads/main",
                "PREPARE_EXPECTED_DIGEST": proposal.digest, **changes}

    def git_operation(self, _remote, args):
        if args[0] == "ls-remote":
            return f"{self.remote.head}\t{release_prepare.REF}\n" if self.remote.head else ""
        if args[0] == "fetch":
            self.git("cat-file", "-e", args[-1])
            return ""
        if args[0] == "push":
            update = args[-1].split(":")
            self.assertEqual(release_prepare.REF, update[1])
            self.assertIn("--atomic", args)
            self.assertIn(f"--force-with-lease={release_prepare.REF}:{self.remote.head or ''}", args)
            self.remote.head = update[0]
            return ""
        raise AssertionError(args)

    def test_initial_toolkit_and_initial_combined_preserve_versions_and_preview_is_read_only(self):
        initial = self.propose(initial="true")
        combined = self.propose(mode="combined", all_skills="true", initial="true")
        self.assertEqual(["v0.1.0"], [target.tag for target in initial.candidate.targets])
        self.assertEqual(["alpha/v0.1.0", "beta/v0.1.0", "v0.1.0"],
                         [target.tag for target in combined.candidate.targets])
        self.assertEqual(self.propose(mode="combined", all_skills="true", initial="true"), combined)
        self.assertEqual(["CHANGELOG.md"], [file for file, contents in combined.files.items()
                                           if contents != (self.root / file).read_text()])
        self.assertEqual("chore(release): prepare v0.1.0", combined.candidate.commit_message)
        self.assertEqual("", self.git("status", "--porcelain"))
        self.assertEqual("", self.git("tag", "--list"))
        self.assertEqual(self.source, self.git("rev-parse", "HEAD"))
        self.assertEqual([], self.remote.writes)
        self.assertEqual([], self.remote.events)

    def test_versions_only_change_selected_components_and_commit_has_only_generated_files(self):
        toolkit = self.propose(versions="toolkit=patch")
        snapshot = json.loads(toolkit.files["catalog.json"])
        self.assertEqual("0.1.1", snapshot["version"])
        self.assertEqual({"0.1.0"}, {entry["version"] for _, entry in skills.catalog_entries(snapshot)})
        one = self.propose(mode="skills", skills="alpha", versions="alpha=minor")
        self.assertEqual("chore(release): prepare alpha/v0.2.0", one.candidate.commit_message)
        many = self.propose(mode="skills", skills="beta, alpha", versions="beta=2.0.0,alpha=major")
        self.assertEqual("chore(release): prepare skills alpha/v1.0.0, beta/v2.0.0", many.candidate.commit_message)
        snap = json.loads(many.files["catalog.json"])
        self.assertEqual("0.1.0", snap["version"])
        plan = self.make_candidate(toolkit)
        self.assertEqual("CHANGELOG.md\nREADME.md\ncatalog.json", self.git("diff", "--name-only", self.source, plan.commit))
        self.assertEqual(toolkit.candidate.commit_message, self.git("show", "-s", "--format=%s", plan.commit))
        self.assertEqual("", self.git("status", "--porcelain"))

    def test_invalid_scope_decisions_downgrade_draft_and_tag_conflict_are_rejected(self):
        for args in ({"mode": "combined", "skills": "alpha", "all_skills": "true"},
                     {"versions": "toolkit=0.0.9"}, {"versions": "toolkit=banana"},
                     {"versions": "alpha=minor"}, {"versions": "toolkit=patch,toolkit=major"},
                     {"versions": "toolkit=patch", "initial": "true"},
                     {"mode": "combined", "skills": "alpha", "versions": "toolkit=keep"}):
            with self.subTest(args=args), self.assertRaises((ValueError, skills.SkillError)):
                self.propose(**args)
        self.remote.records["v0.1.0"] = {"tag_name": "v0.1.0", "draft": True}
        self.assertFalse(release.released_history(self.remote).published)
        with self.assertRaisesRegex(skills.SkillError, "existing|exists"):
            self.propose(initial="true")
        del self.remote.records["v0.1.0"]
        self.remote.tags["v0.1.0"] = "1" * 40
        with self.assertRaisesRegex(skills.SkillError, "different commit"):
            self.propose(initial="true")

    def test_subsequent_changelog_preserves_published_toolkit_and_skill_entries(self):
        first = self.make_candidate(self.propose(mode="combined", skills="alpha", initial="true"))
        bundle = self.workspace / "first"
        release.prepare(first, self.remote, bundle)
        self.publish_candidate(first, bundle)
        self.git("reset", "--hard", first.commit)
        path = self.root / "skills/engineering/alpha/SKILL.md"
        path.write_text(path.read_text() + "\nAn improvement.\n")
        self.source = self.commit("fix(alpha): improve fixture")
        self.remote.tip = self.source
        with self.assertRaisesRegex(skills.SkillError, "already released version"):
            self.propose(versions="toolkit=patch")
        with self.assertRaisesRegex(skills.SkillError, "already released|exists"):
            self.propose(mode="skills", skills="alpha", versions="alpha=keep")
        second = self.propose(mode="combined", skills="alpha", versions="toolkit=patch,alpha=minor")
        text = second.files["CHANGELOG.md"]
        self.assertEqual(1, text.count("## v0.1.0\n"))
        self.assertEqual(1, text.count("## v0.1.1\n"))
        self.assertEqual(1, text.count("## alpha/v0.1.0\n"))
        self.assertEqual(1, text.count("## alpha/v0.2.0\n"))
        self.assertNotIn("## beta/", text)
        previous = release_candidate.read_candidate((self.root / "CHANGELOG.md").read_text())
        self.assertIn(previous.changes["alpha/v0.1.0"], text)
        self.assertIn(previous.changes["v0.1.0"], text)
        self.assertIn(f"Since `{first.commit}`", text)
        self.assertEqual(second, self.propose(mode="combined", skills="alpha",
                                             versions="alpha=minor,toolkit=patch"))

    def test_prepared_scope_source_tags_notes_and_catalog_are_required(self):
        unprepared = release.plan_for_revision(self.source, "toolkit", [], False)
        with self.assertRaisesRegex(skills.SkillError, "no merged release preparation"):
            release.prepare(unprepared, self.remote, self.workspace / "unprepared")
        proposal = self.propose(mode="combined", skills="alpha", initial="true")
        plan = self.make_candidate(proposal)
        with self.assertRaisesRegex(skills.SkillError, "scope"):
            release.prepare(release.Plan(plan.commit, plan.snapshot, [release.Target(None, "0.1.0")]),
                            self.remote, self.workspace / "wrong")
        forged = release_prepare.Proposal(proposal.candidate, proposal.files | {
            "CHANGELOG.md": proposal.files["CHANGELOG.md"].replace("### Changes", "### Fake", 1),
        }, "", "")
        bad_plan = self.make_candidate(forged)
        with self.assertRaisesRegex(skills.SkillError, "does not match its verified history"):
            release.prepare(bad_plan, self.remote, self.workspace / "forged")
        bundle = self.workspace / "valid"
        release.prepare(plan, self.remote, bundle)
        self.assertEqual([], self.remote.events)
        self.remote.tip = plan.commit
        self.remote.lightweight.add("v0.1.0")
        with self.assertRaisesRegex(skills.SkillError, "must be annotated"):
            self.publish_candidate(plan, bundle)
        self.remote.lightweight.clear()
        self.remote.tags["v0.1.0"] = self.source
        authorized = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch",
                      "GITHUB_REF": "refs/heads/main", "GITHUB_SHA": plan.commit,
                      "RELEASE_PUBLICATION_ENABLED": "true"}
        approved = release.Plan(plan.commit, plan.snapshot, plan.targets, True)
        with self.assertRaisesRegex(skills.SkillError, "different commit"):
            release.publish(approved, self.remote, bundle, authorized)
        notes = bundle / "toolkit/notes.md"
        notes.write_text(notes.read_text() + "Unexpected text\n")
        with self.assertRaisesRegex(skills.SkillError, "disagree"):
            self.publish_candidate(plan, bundle)
        self.assertEqual([], self.remote.events)

    def test_apply_reuses_branch_and_pull_and_fast_forwards_after_main_advances(self):
        proposal = self.propose(initial="true")
        with patch.object(release_prepare, "git_transport", side_effect=self.git_operation) as transport:
            self.assertEqual("https://github.com/example/skills/pull/7",
                             release_prepare.apply(proposal, self.remote, self.apply_args(proposal, PREPARE_INITIAL="true")))
            first_head = self.remote.head
            release_prepare.apply(proposal, self.remote, self.apply_args(proposal, PREPARE_INITIAL="true"))
            self.assertEqual(first_head, self.remote.head)
            self.assertEqual([None], self.remote.writes)
            self.assertEqual(1, sum(call.args[1][0] == "push" for call in transport.call_args_list))
            (self.root / "notes.txt").write_text("Main advanced\n")
            self.source = self.commit("docs: advance main")
            self.remote.tip = self.source
            updated = self.propose(initial="true")
            release_prepare.apply(updated, self.remote, self.apply_args(updated, PREPARE_INITIAL="true"))
            self.git("merge-base", "--is-ancestor", first_head, self.remote.head)
            self.assertEqual("CHANGELOG.md", self.git("diff", "--name-only", self.source, self.remote.head))
            self.assertEqual([None, 7], self.remote.writes)

    def test_apply_rejects_wrong_digest_concurrent_branch_unrelated_work_and_main_moves(self):
        proposal = self.propose(initial="true")
        apply_env = self.apply_args(proposal, PREPARE_INITIAL="true")
        with patch.object(release_prepare, "git_transport", side_effect=self.git_operation) as transport:
            with self.assertRaisesRegex(skills.SkillError, "matching validated preview"):
                release_prepare.apply(proposal, self.remote, apply_env | {"PREPARE_EXPECTED_DIGEST": "wrong"})
            transport.assert_not_called()
            self.remote.tip = "a" * 40
            with self.assertRaisesRegex(skills.SkillError, "Main advanced"):
                release_prepare.apply(proposal, self.remote, apply_env)
            self.remote.tip = self.source
            with patch.object(release_prepare, "branch_tip", side_effect=[None, "b" * 40]):
                with self.assertRaisesRegex(skills.SkillError, "concurrently"):
                    release_prepare.apply(proposal, self.remote, apply_env)
            self.git("commit", "--allow-empty", "-qm", "docs: unrelated")
            self.remote.head = self.git("rev-parse", "HEAD")
            with self.assertRaisesRegex(skills.SkillError, "unrelated commits"):
                release_prepare.apply(proposal, self.remote, apply_env)
            self.assertFalse(any(call.args[1][0] == "push" for call in transport.call_args_list))
        self.assertEqual([], self.remote.writes)

    def test_uncertain_pull_creation_is_reconciled_without_repeating_writes(self):
        proposal = self.propose(initial="true")
        self.remote.head = self.make_candidate(proposal).commit
        real = self.remote.write_preparation_pull

        def lost_response(fields, number=None):
            real(fields, number)
            raise release.GitHubError("response incomplete", transient=True)

        with patch.object(self.remote, "write_preparation_pull", side_effect=lost_response) as write:
            self.assertEqual(7, release_prepare.open_pull(self.remote, proposal, self.remote.head))
        write.assert_called_once()

    def test_combined_recovery_validates_prepared_metadata_and_preserves_partial_publication(self):
        plan = self.make_candidate(self.propose(mode="combined", skills="alpha", initial="true"))
        bundle = self.workspace / "initial"
        release.prepare(plan, self.remote, bundle)
        original = self.remote.publish

        def interrupted(release_id, *, latest, branch):
            if latest:
                raise release.GitHubError("fixture interrupted", status=403)
            return original(release_id, latest=latest, branch=branch)

        with patch.object(self.remote, "publish", side_effect=interrupted):
            with self.assertRaisesRegex(release.GitHubError, "fixture interrupted"):
                self.publish_candidate(plan, bundle)
        independent = self.remote.records["alpha/v0.1.0"]
        draft = self.remote.records["v0.1.0"]
        self.assertFalse(independent["draft"])
        self.assertTrue(draft["draft"])
        rebuilt = self.workspace / "retry"
        release.prepare(plan, self.remote, rebuilt)
        self.assertEqual((bundle / "toolkit/notes.md").read_bytes(), (rebuilt / "toolkit/notes.md").read_bytes())
        notes = draft["body"]
        draft["body"] += "\nUnverified edits\n"
        with self.assertRaisesRegex(skills.SkillError, "Existing release preserved"):
            self.publish_candidate(plan, rebuilt)
        draft["body"] = notes
        self.remote.events.clear()
        self.publish_candidate(plan, rebuilt)
        self.assertEqual([("publish", "v0.1.0", True)], self.remote.events)

    def test_preview_cli_does_not_mutate_and_api_errors_remain_fail_closed(self):
        args = ["release_prepare.py", "preview", "--initial"]
        with patch.dict(os.environ, {"GITHUB_REPOSITORY": "example/skills"}, clear=True):
            with patch.object(sys, "argv", args), patch.object(release_prepare, "GitHub", return_value=self.remote):
                with contextlib.redirect_stdout(io.StringIO()) as stdout:
                    with contextlib.redirect_stderr(io.StringIO()) as stderr:
                        result = release_prepare.main()
                    self.assertEqual(0, result, stderr.getvalue())
                self.assertIn("v0.1.0", stdout.getvalue())
                error = release.GitHubError("GitHub API returned HTTP 403 for GET /releases", status=403)
                with patch.object(self.remote, "releases", side_effect=error):
                    with contextlib.redirect_stderr(io.StringIO()) as stderr:
                        result = release_prepare.main()
                    self.assertEqual(2, result, stderr.getvalue())
                    self.assertIn("HTTP 403", stderr.getvalue())
                    self.assertNotIn(self.remote.token, stderr.getvalue())
        self.assertEqual("", self.git("status", "--porcelain"))
        self.assertEqual([], self.remote.writes)
        self.assertEqual([], self.remote.events)

    def test_preview_cli_isolated_from_inherited_github_actions_metadata(self):
        args = ["release_prepare.py", "preview", "--initial"]
        ci_metadata = {
            "GITHUB_ACTIONS": "true",
            "GITHUB_EVENT_NAME": "workflow_dispatch",
            "GITHUB_REF": "refs/heads/main",
            "GITHUB_SHA": "0" * 40,
        }
        with patch.dict(os.environ, ci_metadata, clear=False):
            self.assertEqual(ci_metadata["GITHUB_SHA"], os.environ["GITHUB_SHA"])
            with patch.dict(os.environ, {"GITHUB_REPOSITORY": "example/skills"}, clear=True):
                with patch.object(sys, "argv", args), patch.object(release_prepare, "GitHub", return_value=self.remote):
                    with contextlib.redirect_stdout(io.StringIO()) as stdout:
                        with contextlib.redirect_stderr(io.StringIO()) as stderr:
                            result = release_prepare.main()
                    self.assertEqual(0, result, stderr.getvalue())
                    self.assertIn("v0.1.0", stdout.getvalue())
        self.assertEqual([], self.remote.writes)
        self.assertEqual([], self.remote.events)

    @unittest.skipUnless(shutil.which("git-cliff"), "git-cliff integration tool is unavailable")
    def test_real_git_cliff_marks_breaking_changes_and_is_deterministic(self):
        with patch.object(release.changelog, "render_changes", wraps=render_real):
            self.git("commit", "--allow-empty", "-qm", "feat!: change interface")
            self.git("commit", "--allow-empty", "-qm", "feat: switch protocol",
                     "-m", "BREAKING CHANGE: remove compatibility mode")
            self.source = self.git("rev-parse", "HEAD")
            self.remote.tip = self.source
            prepared = self.propose(initial="true")
            self.assertEqual(prepared, self.propose(initial="true"))
        text = prepared.files["CHANGELOG.md"]
        self.assertIn("**BREAKING:** change interface", text)
        self.assertIn("**BREAKING:** switch protocol", text)
        self.assertIn("remove compatibility mode", text)
        self.assertEqual(1, text.count("add fixture packages"))
        self.assertEqual(1, text.count("change interface"))


render_real = release.changelog.render_changes
