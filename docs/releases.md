# Release workflow

Use **Prepare release pull request** to review and merge version metadata and changelog changes.
After merging, create the annotated tags and use **Preview or publish a release** to build and
approve the artifacts. Both workflows run the existing validation jobs on Linux and macOS.
[Preparation workflow](../.github/workflows/release-prepare.yml) ·
[Publication workflow](../.github/workflows/release.yml) ·
[Validation workflow](../.github/workflows/validate.yml)

## Prepare the release pull request

Dispatch **Prepare release pull request** from the current protected `main`. The workflow reads
published release history, validates the scope and versions, and supplies a summary and a
`release-preparation-*` Actions artifact with the proposed changelog and diff.

| Input        | Meaning                                                                                                       |
| ------------ | ------------------------------------------------------------------------------------------------------------- |
| `mode`       | `toolkit`, `skills`, or `combined`. The default is `toolkit`.                                                 |
| `skills`     | Comma-separated standalone skill IDs. Use only with `skills` or `combined`.                                   |
| `all_skills` | Select all standalone skills from the catalog. Leave `skills` blank.                                          |
| `initial`    | Preserve current versions when the selected components have no published baseline. Leave `versions` blank.    |
| `versions`   | One `ID=keep\|patch\|minor\|major\|VERSION` decision per selected component. Use `toolkit` as the toolkit ID. |
| `apply`      | Create or update the preparation branch and pull request after validation. Defaults to `false`.               |

For the first combined release, select `mode: combined`, `all_skills: true`, and `initial: true`.
Leave `skills` and `versions` blank. The current catalog yields 22 release identities at `0.1.0`.
Preview with `apply: false`, then repeat the dispatch with `apply: true` after reviewing the
proposed changes.

For later releases, choose the increment deliberately. For example, select `toolkit` with
`toolkit=patch`, `skills` with `skills: review-code,test-code` and
`versions: review-code=minor,test-code=0.2.1`, or add `toolkit=major` to those decisions in
`combined` mode. Use `ID=keep` when main already contains the intended unpublished version or when
preparing a standalone release of the exact version previously distributed in a toolkit snapshot. A
published standalone release identity cannot be prepared again. For a toolkit release, changed
packages must have increments even if they are distributed only through the toolkit. Explicit
`all_skills` selection still requires an explicit decision for every selected component.

Optional local preview uses the same planner, an up-to-date fetch of `main`, git-cliff 2.14.2 on
`PATH`, and a GitHub token supplied to the process as `GH_TOKEN` with access to the repository's
release metadata. Keep tokens out of commands, logs, and shell history. The hosted workflow supplies
its built-in token. Local version inspection and Git tag operations use no GitHub token.

```sh
task version
task version:list
task version:check
task release:prepare:preview -- --mode combined --all-skills --initial --rev origin/main
task release:prepare:preview -- --mode toolkit --versions toolkit=patch
```

Use `--rev` to pin the preview to the main tip you reviewed. The apply job reruns the planner,
compares its generated files with the same run's verified preview, and opens or updates the
dedicated `release/prepare` pull request. It changes only `CHANGELOG.md`, the catalog if versions
change, and the generated README version if the toolkit version changes. Commit titles use
`chore(release): prepare v<VERSION>`, `chore(release): prepare <skill>/v<VERSION>`, or
`chore(release): prepare skills <tag>, <tag>` with skill tags sorted by ID. If that list exceeds
GitHub's title limit, the title uses the skill count and a digest of the ordered tags.

Review the pull request and approve any pending **Validate skills** workflow runs. Manually merge
after the required checks and reviews pass. If main advances, rerun preparation before merging to
bring the candidate up to date. Squash or merge the PR and use the resulting immutable **merged
commit SHA** on main's first-parent history for tags and publication. A rebase that replays multiple
preparation commits does not preserve the required direct parent.

## Preview and publish artifacts

| Input            | Meaning                                                                                        |
| ---------------- | ---------------------------------------------------------------------------------------------- |
| `mode`           | Same scope used in the merged preparation.                                                     |
| `revision`       | Full lowercase SHA of the merged preparation. Blank selects the dispatch commit.               |
| `skills`         | Same standalone selection used in preparation, when selecting by ID.                           |
| `all_skills`     | Select all standalone skills in the committed catalog. Leave `skills` blank.                   |
| `publish`        | Requests publication. Defaults to `false`.                                                     |
| `approved_tags`  | Exact comma-separated set of existing release tags. Required only with `publish: true`.        |
| `recover_drafts` | Optional comma-separated `tag=ID` pairs for drafts confirmed by a maintainer.                  |
| `attest`         | Opt in to build attestations for ZIPs. Requires publication and the dispatch commit as source. |

After merging, prepare and push the exact annotated tag set using the commands below. Dispatch
**Preview or publish a release** with the merged SHA, the same scope, and `publish: false`. Inspect
`notes.md` and `assets/` in the resulting `verified-release-bundle-*` artifact. Verify the source,
versions, tag identities, ZIPs, and checksums before enabling publication. Then repeat the dispatch
with the same SHA and scope, `publish: true`, and the exact tags printed by the tag tool. Approve
the protected environment only after reviewing the verified bundle.
[GitHub Actions artifacts](https://docs.github.com/en/actions/concepts/workflows-and-actions/workflow-artifacts)

## Release identities and baselines

A toolkit release uses `v<toolkit-version>`, such as `v0.1.0`. An independent skill uses
`<skill-id>/v<skill-version>`, such as `review-code/v0.1.0`. A combined run prepares one release per
selected skill plus one toolkit release. All versions come from the committed catalog. Only the
toolkit release updates GitHub's **Latest** designation. [Versioning policy](versioning.md) ·
[GitHub Releases API](https://docs.github.com/en/rest/releases/releases#update-a-release)

The planner reads the paginated GitHub Releases listing and resolves managed release tags, including
annotated tags, to commits. The published toolkit and each skill use their highest applicable
published semantic version. A skill's history includes versions from every published toolkit
snapshot and its own independent releases. Drafts and bare tags do not advance baselines. An
existing draft or bare tag can still block a proposed release if it conflicts. An empty managed
release history permits the initial release.

The workflow requires complete records for managed releases, including the GitHub asset digests and
a release-note marker that binds the source commit and the `SHA256SUMS` digest. Managed releases
with missing or inconsistent history stop the workflow for maintainer review. Unrelated release
names are ignored. A versioned release is checked for content reuse and regression using the same
rules as `tooling/versioning.py`. Release notes include the version, the toolkit's included skill
versions where applicable, relevant commits since the selected baseline, and verification commands.
[GitHub release listing](https://docs.github.com/en/rest/releases/releases#list-releases) ·
[Git tag references](https://docs.github.com/en/rest/git/refs#get-a-reference)

## Prepare local release tags

Use a clean checkout and an explicit committed revision reachable from the current default branch at
`origin`. Tag commands use Git and the configured remote's ordinary Git access. They require no
GitHub token or CLI. For preparation and deletion, configure a single identical fetch and push URL
for the selected remote so the inspected and written refs belong to the same destination.

Always use the merged preparation SHA for new release tags. The publication workflow validates the
prepared changelog, committed catalog, release scope, and annotated tag targets. It fails if GitHub
release metadata cannot be verified. The Git commands verify that the selected tags match the
committed preparation and that the revision is on the default branch's first-parent history.

```sh
task release:tags:toolkit -- --rev MERGED_SHA
task release:tags:skills -- --rev MERGED_SHA --skill review-code --skill test-code
task release:tags:all -- --rev MERGED_SHA
task release:tags:combined -- --rev MERGED_SHA --all-skills --dry-run
```

Pass `--apply` to create the missing annotated local tags in one transaction. Existing tags must be
annotated and resolve to the selected commit. A local tag and its counterpart at origin must agree
on the tag object as well as the commit. Tag preparation prints the release workflow inputs and,
once the pending local tags exist, a separate atomic push command. That command pins the tag object
IDs and expects the destination tags to be absent. Review it before pushing. If you create a
prepared tag set in multiple commands, combine all approved tags and use the full prepared scope
when dispatching publication.

## Inspect or retire release tags

1. Inspect local and remote identities. Compare raw annotated tag objects and peeled commits. A
   conflict can mean different annotations at the same commit. Lightweight tags appear in the
   inventory and are ineligible for deletion through this command.

   ```bash
   task release:tags:list -- --version 0.1.0 --rev SOURCE_SHA --remote origin
   task release:tags:list -- --skill review-code
   task release:tags:list -- --product
   ```

2. Preview deletion of obsolete tags using their committed catalog and original source. Select
   exactly one version or repeat `--tag` for explicit names. Choose `--local`, `--remote`, or both
   and use `--remote-name` to select a remote other than `origin`. Deletion defaults to dry-run.

   ```bash
   task release:tags:delete -- --version 0.1.0 --rev SOURCE_SHA --local --remote --dry-run
   task release:tags:delete -- --tag review-code/v0.1.0 --rev SOURCE_SHA --local --dry-run
   ```

3. Before deleting public tags, a maintainer must inspect the associated published releases and
   drafts with sufficient repository access. The Git-only command has no release metadata. Keep tags
   associated with published or immutable releases. Reconcile any associated draft separately, then
   check again. Stop if you cannot verify the release and draft state.
4. Obtain explicit maintainer approval. Preserve the original commit and inventory, and prevent
   concurrent publication while retiring tags. Public tags can be pinned, mirrored, and cached even
   when no GitHub Release exists. Reusing their names for different content can break consumers.
   Preserve the published identities and increment versions when prior use cannot be ruled out.
5. Apply the same approved selection with `--apply` in place of `--dry-run`. The tool checks Git
   identities and uses one atomic remote push with an exact object lease per ref. Server policy can
   reject that operation. In combined mode it verifies remote absence before using a guarded local
   transaction.
6. Verify removal with `task release:tags:list` and retain the evidence. If the remote operation
   succeeds but a local ref changes, the already-completed remote deletion remains visible. Inspect
   both sides, then preview the remaining scope before any further apply.
7. Prepare new tags using the approved revision and version policy. Review the creation preview.
8. Run the release preview, then verify the artifacts against the approved commit.
9. Publish only after the usual release approval and environment gate.

Maintain separation between the manual release-state check and the Git ref transaction. Coordinate a
maintenance window to avoid creating a release or recreating a ref during retirement. The tool does
not change releases, drafts, or repository protection.
[GitHub release visibility](https://docs.github.com/en/rest/releases/releases#list-releases) ·
[Git atomic push and leases](https://git-scm.com/docs/git-push)

## Generate or verify the changelog

Preparation writes the candidate entries before publication. git-cliff uses explicit committed
ranges with verified published baselines, separates toolkit and standalone skill entries, and keeps
meaningful breaking-change markers. Skill histories follow stable IDs across package path
relocations. Bare tags and drafts are excluded. A skill's version history also accounts for packages
already distributed in toolkit snapshots.

A prepared entry links its version to a source and frozen published baselines. GitHub release notes
reuse the entry's changes verbatim and add the source SHA and artifact verification instructions.
The committed status says to verify publication on GitHub. The next preparation labels confirmed
releases as published and preserves their historical change entries. Publication does not update
main or require a follow-up changelog commit.

Install git-cliff 2.14.2 locally to regenerate or check an existing candidate in a checkout of that
candidate. These operations verify GitHub release history before rendering.

```sh
task changelog:check -- --rev MERGED_SHA
task changelog:generate -- --rev MERGED_SHA
```

[git-cliff documentation](https://git-cliff.org/docs/)

The reused validation workflow scans the selected source's complete Git history for secrets with
checksum-verified Gitleaks 8.30.0. A finding blocks artifact preparation and publication. Scan the
same revision locally with `task security:secrets -- REV`.
[Local validation prerequisites](../CONTRIBUTING.md#verify-changes)

## Approval and repository settings

For preparation, enable **Allow GitHub Actions to create and approve pull requests** in repository
Actions settings if organization policy permits it. Keep required reviews and checks on protected
`main`, dismiss stale approvals when the branch changes, and allow the workflow token to write the
dedicated `release/prepare` branch. Preview and validation have read-only permissions. Apply alone
has `contents: write` and `pull-requests: write`. The workflow uses the built-in token and requests
neither auto-approval nor auto-merge.

GitHub documents that token-created or token-updated pull requests can create approval-required
`pull_request` workflow runs. Inspect the PR's **Checks** tab and approve those runs as a
maintainer. Push workflows from the built-in token normally do not run. If required pull request
checks do not start, use a permitted maintainer-triggered PR event and confirm the required checks
on the resulting revision before merging. Do not substitute a preview run for required pull request
checks.
[GitHub Actions token behavior](https://docs.github.com/en/actions/concepts/security/github_token) ·
[Repository Actions settings](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository)

For publication:

1. Confirm public distribution is approved, including the current licensing decision. Create the
   `release-publication` environment with required reviewers and restrict deployments to the
   protected default branch. Configure the environment for independent review and disable bypass
   where available. The workflow checks that reviewers are configured before attesting or
   publishing.
2. Protect the default branch and set tag rules for `v*` and `<skill>/v*` release tags. Permit only
   approved maintainers to create the release tags. Block tag changes and deletions, and keep the
   Actions token outside the tag rules' bypass list.
3. Enable GitHub immutable releases before publication to lock published assets and tags and receive
   GitHub's native release attestation. Enable artifact attestations for the repository if using the
   optional build provenance step.
4. Once those controls are in place, set the repository Actions variable
   `RELEASE_PUBLICATION_ENABLED` to the literal `true`. While it is unset or false, publication and
   attestation jobs are disabled.

Dispatch from the protected default branch with `publish: true` and the exact approved tags. The
workflow confirms both the source and dispatch commits are reachable from the current protected
default branch. Review the prepared artifact and approve the environment gate. Release tags must
already exist and point to the selected source.
[Deployment environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)
·
[Immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases)
· [License status](../README.md#license)

## Artifact verification and provenance

Each target transfers its unchanged ZIP, `manifest.json`, and `SHA256SUMS` through the same workflow
run. The attestation and publication jobs download by artifact ID and verify the bundle again
against the selected Git commit. Independent releases get their own manifest and checksums. Use
`task package:verify -- --rev SHA --output DIR` to reproduce that check on a downloaded release.
[Packaging guide](packaging.md)

Artifact preview uses read-only contents permission. The gated publication job has `contents: write`
and `actions: read` to verify environment settings. Optional native GitHub build provenance uses a
separate gated job with `attestations: write` and `id-token: write` for the verified ZIPs. When
enabled, that job must succeed before publication. `gh attestation verify FILE --repo ih0r-d/skills`
verifies build provenance. GitHub immutable release attestations bind the release tag, commit, and
release assets. SHA-256 checks integrity against trusted digests. Publisher authenticity relies on
trusted provenance or independently verified source.
[GitHub build attestations](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations)
·
[Immutable release attestations](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases)

The release workflow gets the current repository name from GitHub Actions and uses the stable
repository ID to serialize publication. Release baselines are tied to tags, commits, and asset
digests. When verifying a pre-rename attestation offline, use the owner and repository recorded in
the signing certificate and compare its repository ID with the current repository's ID.
[GitHub offline attestation verification](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/verify-attestations-offline#confirming-the-repository-in-an-offline-environment)

## Retry and recovery

Publication is serialized. It rechecks history and the existing approved tags, then uses release IDs
returned by the GitHub REST API to upload and verify assets before making any draft public.
Ambiguous writes are reconciled with bounded reads. A combined run publishes the independent skill
releases before the toolkit. Publication across multiple GitHub Releases is a sequence of separate
operations. [GitHub release API](https://docs.github.com/en/rest/releases/releases) ·
[GitHub release assets API](https://docs.github.com/en/rest/releases/assets)

After a failure, inspect Releases with maintainer access. Record confirmed draft IDs from the API or
workflow log and supply `recover_drafts` if needed, for example `analyze-incident/v0.1.0=12345`. A
matching draft resumes its missing asset uploads. A matching published release is verified and left
in place. A draft with conflicting assets, a failed upload placeholder, or a mismatched provenance
marker requires maintainer review. A new dispatch should use the updated `main` workflow with the
same source revision, mode, and approved tags. Keep `attest: false` when the source and workflow
commits differ.

If preparation was interrupted after the branch was pushed, dispatch the same apply request again.
The workflow reuses identical commits and pull requests and reconciles uncertain API writes by
reading state. If main advances before the push, rerun from main. If it advances after the push, the
next apply fast-forwards the managed branch against current main. If the branch contains unrelated
commits or the PR targets another branch, the workflow stops. Inspect it before retrying. After a
release preparation has merged, complete publication or revert the unfinished preparation through a
reviewed PR before preparing a different release.

Preview may have limited draft visibility with a read-only token. The write-enabled apply and
publication jobs verify release and draft state before making changes. If GitHub returns an
authorization, network, or inconsistent metadata error, restore access and resume through preview.
Do not infer that an unavailable release listing is empty. For conflicting tag identities, inspect
local and remote tag objects, preserve published tags, and use a new version if necessary.

For local dry-run coverage, run `python3 -B -m unittest discover -s tests -p 'test_release*.py' -v`.
These tests use disposable Git repositories and mocked GitHub operations. The planned marketplace
tooling can consume each release's manifest and ZIP directly.
[ih0r-d/marketplace](https://github.com/ih0r-d/marketplace)
