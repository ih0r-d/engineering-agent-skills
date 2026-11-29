# Release workflow

The manual **Prepare or publish a release** workflow resolves one committed source, runs the
existing Linux and macOS validation gates, and builds a verified GitHub Actions artifact.
Publication and GitHub attestations require separate opt-ins. The ordinary push and pull request
workflow continues to validate the repository. [Release workflow](../.github/workflows/release.yml)
· [Validation workflow](../.github/workflows/validate.yml)

## Dispatch inputs

| Input            | Meaning                                                                                                                                      |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| `mode`           | `toolkit` prepares the complete toolkit snapshot. `skills` prepares standalone releases. `combined` prepares both. The default is `toolkit`. |
| `revision`       | Full lowercase Git commit SHA. Blank selects the dispatch commit.                                                                            |
| `skills`         | Comma-separated skill IDs for `skills` or `combined`.                                                                                        |
| `all_skills`     | Explicitly select all standalone skills in the committed catalog. Leave `skills` blank when using it.                                        |
| `publish`        | Requests publication. Defaults to `false`.                                                                                                   |
| `approved_tags`  | Exact comma-separated set of existing release tags. Required only with `publish: true`.                                                      |
| `recover_drafts` | Optional comma-separated `tag=ID` pairs for existing releases verified by a maintainer. Each tag must be approved for publication.           |
| `attest`         | Opt in to build attestations for ZIPs with `publish: true`. Requires the source to be the dispatch commit and defaults to `false`.           |

Start with `publish: false`. For a first-release preview, choose `combined` and `all_skills` to
prepare one toolkit release and every standalone release. Download the `verified-release-bundle-*`
Actions artifact and review `notes.md` and `assets/` under `toolkit/` and each `skill-<id>/`. An
Actions artifact is a preparation result.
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

Run the release workflow with `publish: false` to check published-version baselines. That workflow
reads GitHub release records and fails if it cannot verify the required metadata.

```sh
task release:tags:toolkit -- --rev main
task release:tags:skills -- --rev main --skill review-code --skill test-code
task release:tags:all -- --rev main
task release:tags:combined -- --rev main --all-skills --dry-run
```

Pass `--apply` to create the missing annotated local tags in one transaction. Existing tags must be
annotated and resolve to the selected commit. A local tag and its counterpart at origin must agree
on the tag object as well as the commit. Tag preparation prints the release workflow inputs and,
once the pending local tags exist, a separate atomic push command. That command pins the tag object
IDs and expects the destination tags to be absent. Review it before pushing.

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

## Generate the changelog

Install git-cliff 2.14.2 on your PATH. The prepare job installs the same version with a pinned
checksum. Render or check the published toolkit changelog at an explicit committed upper bound.

```sh
task changelog:generate -- --rev main
task changelog:check -- --rev main
```

The changelog uses verified published toolkit releases. The release preview includes Conventional
Commits for each proposed package and keeps independent skill history separate from toolkit history.
Skill notes follow the stable ID across category moves and include changes to its package paths.
Commits after the selected revision, draft releases, and bare tags do not contribute release
boundaries. Versions come from the committed catalog.
[git-cliff documentation](https://git-cliff.org/docs/)

The reused validation workflow scans the selected source's complete Git history for secrets with
checksum-verified Gitleaks 8.30.0. A finding blocks artifact preparation and publication. Scan the
same revision locally with `task security:secrets -- REV`.
[Local validation prerequisites](../CONTRIBUTING.md#verify-changes)

## Approval and repository settings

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

Preparation uses read-only contents permission. The gated publication job has `contents: write` and
`actions: read` to verify environment settings. Optional native GitHub build provenance uses a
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

For recovery of the initial combined release, select revision
`81b7c5b72d93f9fc8c0b1875266228eaafb98aa1`, mode `combined`, and `all_skills: true`. Leave `skills`
empty. To publish, request `publish: true` with the original 25 approved tags and approve the
publication environment when prompted. Keep the original tags at the verified source.

After `0.1.0` is published, refresh the toolkit changelog. For a subsequent toolkit patch release,
explicitly bump the toolkit to `0.1.1` in a separate change if release tooling fixes are the only
changes. Keep the unchanged skill versions and select a toolkit-only release from the new versioned
commit.

For local dry-run coverage, run `python3 -B -m unittest discover -s tests -p 'test_release.py' -v`.
These tests use disposable Git repositories and mocked GitHub operations. The planned marketplace
tooling can consume each release's manifest and ZIP directly.
[ih0r-d/marketplace](https://github.com/ih0r-d/marketplace)
