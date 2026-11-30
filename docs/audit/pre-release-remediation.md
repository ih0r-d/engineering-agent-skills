# Pre-release remediation

## 1. Executive summary

The implementation reduces the public toolkit to 21 skills in six categories and keeps maintainer
authoring and deterministic evaluation in the repository. Requirements can carry existing
identifiers through design, planning, implementation, and verification. Optional local tickets use
`.engineering/tasks/<task-id>/` when no project convention or explicit path applies.

Both the refined and original candidates are reproducible locally. Product and skill versions remain
at `0.1.0`. The project retains the original release tags and awaits the maintainer's
distribution-rights and release-strategy decisions.

## 2. Audit findings and remediation status

The findings and comparison history remain in the [original audit](pre-release-audit.md). Links to
removed resources resolve to its recorded historical baseline.

| Finding | Original issue and affected files                                                     | Implemented change and verification                                                                                                                               | Status and limits                                                                                |
| ------- | ------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| O1      | Client instruction adapter overlap in `CLAUDE.md`                                     | Retained the functional adapter. Only formatting changed in the standalone Markdown pass.                                                                         | Resolved for this pass. Origins of generic phrasing remain unknown.                              |
| O2–O4   | Conceptual overlap in review, debugging, testing, specifications, and implementation  | Kept the existing evidence-based workflows and their independently justified boundaries. Added AM-1 traceability cases.                                           | Resolved for this pass. The audit compared a bounded sample.                                     |
| O5      | Shape shared with the Agent Skills specification and authoring conventions            | Kept standard frontmatter and resource conventions. Specification validation passed for 21 packages.                                                              | Resolved.                                                                                        |
| O6      | ADR structure uses an established methodological tradition                            | Credited Michael Nygard in `design-system/references/adr-guide.md`.                                                                                               | Resolved for documented credit.                                                                  |
| O7      | Common imports, official documentation links, and build conventions                   | Retained the bundled commit validator and existing official source links for retained packages.                                                                   | Resolved for this pass.                                                                          |
| L1      | No recorded license or redistribution decision                                        | Preserved the existing README notice.                                                                                                                             | Blocked pending maintainer decision.                                                             |
| L2      | Comparator licenses vary and provenance is bounded                                    | No third-party skill content was imported. The prior comparison did not establish substantive copying requiring attribution or removal.                           | Partially resolved. Distribution clearance remains a separate decision.                          |
| L3      | Maintainer dependencies must stay outside portable packages                           | Manifest and package verification confirm only skill contents and the committed catalog enter the toolkit archive.                                                | Resolved locally.                                                                                |
| P1      | Three public AI tooling skills broadened scope                                        | Removed the category and migrated engineering-relevant guidance into existing docs and handoff resources. Installer tests cover deliberate retirement.            | Resolved locally.                                                                                |
| P2      | Criteria were hard to trace across independently invoked workflows                    | Reused AM-1 across the shared fixture and kept smaller tasks direct.                                                                                              | Resolved in workflow text and offline fixtures.                                                  |
| E1      | Offline tests cannot establish observed agent behavior                                | Retained deterministic tests, documented limits and independent scoring.                                                                                          | Deferred for manual behavioral verification.                                                     |
| E2      | Weak end-to-end traceability and Dockerfile coverage                                  | Added independently runnable AM-1 cases and an offline Dockerfile context fixture.                                                                                | Resolved for offline coverage.                                                                   |
| T1      | Shell guidance treated `pipefail` as universally non-POSIX                            | Updated `shell-review.md` and probes by shell.                                                                                                                    | Resolved for tested implementations.                                                             |
| T2      | Java guidance combined different JDK pinning and ScopedValue behavior                 | Updated `virtual-threads.md` and a diagnostic case.                                                                                                               | Resolved from primary sources. Local runtime verification was limited to the installed JDK.      |
| T3      | JUnit reference contained a stale retrieval note                                      | Tied `junit-jupiter.md` and the evaluation to declared JUnit and engine configuration.                                                                            | Resolved.                                                                                        |
| T4      | SemVer guidance blurred declared APIs, 0.x, and stable releases                       | Updated `release-lifecycle.md` and release-readiness expectations.                                                                                                | Resolved.                                                                                        |
| S1      | Prose was repeated within release, Docker, Python, CI/CD, build, and handoff packages | Consolidated or narrowed the overlapping references. Retained specialized guidance and resource links.                                                            | Resolved.                                                                                        |
| S2      | Simplification could disrupt compatibility                                            | Preserved historical installer wrappers and owning-package references. Architecture docs record the native cutover contract.                                      | Resolved for implemented scope. Hosted client checks remain pending.                             |
| R1      | Historical combined release failed during draft discovery                             | Earlier REST ID recovery stays in place. Tests verify historical-source recovery with matching draft assets.                                                      | Partially resolved. Live draft and asset state needs maintainer access.                          |
| R2      | Unpublished but public tags constrain reuse                                           | Preserved tags, kept identity enforcement, and added bounded inspection and deletion workflows.                                                                   | Partially resolved. An explicit release strategy is still required.                              |
| R3      | A truncated HTTP body could escape uncertain-outcome reconciliation                   | `tooling/github_release.py` handles `IncompleteRead`. Offline mocks cover truncated GET, truncated create, recovery, unresolved state, and no duplicate creation. | Resolved locally.                                                                                |
| G1      | Hosted gate and current release settings require verification                         | Kept all publication controls and verified static workflow checks.                                                                                                | Partially resolved. Hosted settings and hosted checks on the approved revision remain pending.   |
| G2      | Artifact identity depends on reproducible committed content                           | Verified both committed revisions and byte-compared two complete batches for each.                                                                                | Resolved for artifact integrity. Publisher provenance depends on the approved distribution path. |
| M1      | The pinned native client layout needed validation                                     | Documented the six-category upstream cutover. No marketplace edits were needed here.                                                                              | Deferred. Verify both client versions and update behavior at cutover.                            |

## 3. Final product catalog

| Category ID                     | Public skills                                                                                       |
| ------------------------------- | --------------------------------------------------------------------------------------------------- |
| `software-engineering`          | `implement`, `review-code`, `refactor-code`                                                         |
| `software-architecture`         | `design-system`, `review-architecture`                                                              |
| `bug-fixing-and-reliability`    | `debug`, `analyze-performance`, `analyze-incident`                                                  |
| `testing-and-quality-assurance` | `test-code`, `review-security`                                                                      |
| `software-delivery`             | `maintain-build`, `maintain-containers`, `manage-ci-cd`, `manage-git`, `release-software`, `deploy` |
| `engineering-productivity`      | `clarify-requirements`, `write-spec`, `plan-work`, `write-docs`, `handoff`                          |

[Canonical catalog](../../catalog.json)

## 4. Retired skills and migrated content

| Retired package        | Maintainer or engineering destination                                                                                                                                                                                                                                        |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `author-skills`        | Specification compliance, standalone packages, activation and near misses, selective loading, resource checks and side-effect boundaries in [skill authoring](../skill-authoring.md).                                                                                        |
| `evaluate-skills`      | Controlled comparisons, independent scoring, pilot fixtures and observed-versus-expected evidence in the [evaluation guide](../../evals/README.md).                                                                                                                          |
| `manage-agent-context` | Authoritative sources, exact revision and working state, governing constraints, failures, skipped and unexecuted checks, and resumable handoff in [context architecture](../context-architecture.md) and the handoff package. Generic prompt and token optimization retired. |

## 5. Originality and attribution

The audit's bounded comparison did not establish substantive copying that required removing a
workflow or adding attribution beyond the methodological ADR credit. The remediation preserves
ordinary engineering vocabulary, standard Agent Skills conventions, client adapters and official
source links where the guidance remains in distribution. It makes no originality, agent
effectiveness, or token-saving claim. No project license was selected.

## 6. Specification-driven verification and local workspaces

Clarification separates decision owners, unresolved questions and agreed acceptance criteria.
Specification review reuses the source and identifiers. Design records relevant trade-offs only
where justified. Planning maps work and checks to criteria. Implementation proceeds directly from
agreed scope when a separate plan adds no value. Testing distinguishes observed results from gaps.
Code review ties findings to the requirement and changed code without modifying either.

The optional consumer workspace defaults to `.engineering/tasks/<task-id>/`. Explicit user paths and
existing project conventions take priority. Task identities are stable and disambiguated when
trackers or projects overlap. The plan-work ticket template records parent and local IDs, scope,
exclusions, constraints, requirement links, criteria, dependencies, verification, status and open
decisions. Ticket updates and handoff artifacts require authorization. The convention uses Markdown
and repository-local Git exclusion (`git rev-parse --git-path info/exclude`) when approved for
private files. It requires no provider, tracker, mandatory configuration, orchestration or automatic
cleanup.
[Workspace convention and examples](../context-architecture.md#optional-local-engineering-workspace)

## 7. Version-sensitive technical corrections

| Area                 | Corrected guidance                                                                                                                                                                                                                                                                                 | Evidence                                                                                                                                                                                                                                                                                                                           |
| -------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| POSIX shell          | POSIX.1-2024 defines `pipefail`; earlier portability targets and actual installed shell capabilities still matter. Process substitution remains a separate check.                                                                                                                                  | Disposable `sh`, Bash, zsh and ksh probes supported `pipefail`; dash rejected it. Bash, zsh and ksh supported the tested process substitution; `sh` and dash rejected it. mksh, ash and BusyBox were unavailable. [POSIX.1-2024 shell command language](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html) |
| Java virtual threads | JDK 21 monitor pinning is distinct from JDK 24 behavior after JEP 491. Native calls and some class-loading or initialization paths can still pin. Diagnostic support depends on the runtime. ScopedValue was preview in JDK 21 and finalized in JDK 25. Change synchronization only with evidence. | JDK 21.0.2 was installed. JDK 24 and 25 guidance was checked against the JEPs and Oracle docs; those runtimes were unavailable for probes. [JEP 444](https://openjdk.org/jeps/444) · [JEP 491](https://openjdk.org/jeps/491) · [JEP 506](https://openjdk.org/jeps/506)                                                             |
| JUnit                | Detect the project's JUnit version and execution engine; choose applicable Jupiter APIs and commands. Existing projects need no upgrade for this guidance.                                                                                                                                         | [JUnit user guide](https://docs.junit.org/current/user-guide/)                                                                                                                                                                                                                                                                     |
| SemVer               | Identify the declared public API and channel, distinguish initial 0.x policy from stable 1.x and later compatibility, and avoid drawing release conclusions from a local tag alone.                                                                                                                | [Semantic Versioning 2.0.0](https://semver.org/)                                                                                                                                                                                                                                                                                   |

## 8. Reference consolidation

`release-lifecycle.md` now carries candidate identity, version policy, quality gates, provenance,
side-effect authorization, partial failure recovery, and rollback. The separate
`release-checklist.md` was removed; the `release-readiness-checklist.md` asset still records
operational evidence. Artifact verification and hotfix references remain separately selectable.

## 9. Internal duplication removed

Dockerfile review owns build context and image inputs. Cache/platform guidance concentrates on
correctness with cold and warm caches and target-specific behavior. Python runtime diagnostics
retain memory measurement, interpreter and concurrency guidance; the state-ownership reference
handles alias tracing. The generic CI/CD checklist covers trust and pipeline invariants while
provider guidance records provider-specific evidence. The build reproducibility reference covers
inputs, change experiments and cache semantics; tool-specific contracts stay in their references.
The handoff checklist focuses on recovery decisions and the template records the evidence.

## 10. Evaluation migration and coverage

The 14 retired AI Engineering cases were removed with the three packages. The authoring near miss
now routes an internal authoring request to no public skill. Retained cases cover unchanged
behavior, explicit authorization, selective references and optional delegation. New coverage adds
one Java diagnostic case, three AM-1 cases plus extensions to the existing implementation and
verification cases, one Dockerfile case, and five workspace cases. The resulting 144 cases equal 148
minus 14 plus 10. The count exceeds the early estimate because multiple independent workflows share
the fixture and workspace scenarios each check a distinct authorization boundary.

The AM-1 fixture distinguishes baseline success from the candidate excluding the exact threshold.
The Dockerfile fixture checks the source path under the actual build context without a builder. The
workspace cases cover the default location, reuse of a custom path, independently selected ticket
implementation, blocked dependencies, and recorded failed verification without closing a ticket.
Small changes keep their original direct workflow. Filesystem tests for the fixtures and structural
case validation are offline. No agent sessions ran.

## 11. Installer compatibility

Installer regression tests verify each retained package independently in the Codex and Claude Code
layouts and in copy and relative-symlink modes. The explicit uninstall option checks ownership for
retired AI Engineering IDs, including verified dangling links and unchanged managed copies. Current
catalog discovery and bulk operations exclude them. Unmanaged or locally modified content is
preserved. Existing wrappers remain available. [Migration and retired skills](../compatibility.md)

## 12. Release recovery and tag management

The GitHub client treats incomplete reads as transient only within bounded safe-read retries. A
truncated write response is uncertain and reconciles against release identity, provenance and
existing assets. The request is sent once. Existing draft and immutable-release safeguards stand.

```sh
task release:tags:list -- --version 0.1.0 --rev 81b7c5b72d93f9fc8c0b1875266228eaafb98aa1
task release:tags:list -- --skill review-code --remote origin
task release:tags:list -- --product
task release:tags:delete -- --version 0.1.0 --rev 81b7c5b72d93f9fc8c0b1875266228eaafb98aa1 --local --remote --dry-run
```

Deletion requires a revision, checked annotated identities drawn from its committed catalog, and
either one explicit version or repeatable exact `--tag` values. Select `--local`, `--remote`, or
both. `--remote-name` replaces the default remote for deletion. The tag commands now use Git only.
Before passing `--apply` for public tags, a maintainer must verify published and immutable releases
and draft state separately. Keep tags associated with published or immutable releases, and reconcile
associated drafts before reconsidering a deletion. The release workflow still checks
published-version baselines through GitHub. Atomic Git pushes use exact remote object leases and
explicit refs. Combined mode verifies remote deletion before guarded local deletion. The local
transaction never dereferences a selected tag into another ref. Coordinate with other maintainers to
prevent concurrent publication. A completed remote deletion can precede a rejected local
transaction. Inspect both sides before any retry. Git tag regressions use a disposable bare remote;
release workflow regressions mock GitHub responses.
[Historical tag inventory and retirement analysis](pre-release-audit.md#18-current-local-and-remote-tag-status)

## 13. Repository changes

The categorized package layout, install wrappers, bundled scripts, CI definitions, marketplace
boundary and version schema remain. New artifacts are one ticket template, the shared fixture
extensions, and a static Dockerfile fixture. Release tag inspection and deletion extend
`tooling/release_tags.py` and the existing Taskfile. The separately requested Prettier pass includes
its own configuration and tasks. The generated README catalog is excluded from formatting so the
canonical docs check remains deterministic.

## 14. Inventory

| Resource                                | Original release candidate | Remediated catalog |
| --------------------------------------- | -------------------------: | -----------------: |
| Categories                              |                          7 |                  6 |
| Skills                                  |                         24 |                 21 |
| References                              |                         83 |                 77 |
| Assets                                  |                          7 |                  8 |
| Bundled scripts                         |                          1 |                  1 |
| Evaluation cases                        |                        148 |                144 |
| Toolkit and each included skill version |                      0.1.0 |              0.1.0 |

## 15. Package-level version impact

`task version:diff -- --base 81b7c5b72d93f9fc8c0b1875266228eaafb98aa1` compares the complete package
contents. Prettier formatting changed tracked bytes even for packages whose workflow did not change.
Consequently every retained package is **changed** by published-package criteria, three are
**retired**, and none are byte-unchanged. Versions below are recommendations only.

| Skill                  | Classification | Relevant delta                                                     | Plan B recommendation |
| ---------------------- | -------------- | ------------------------------------------------------------------ | --------------------- |
| `analyze-incident`     | Changed        | Markdown formatting                                                | 0.1.1                 |
| `analyze-performance`  | Changed        | Markdown formatting                                                | 0.1.1                 |
| `author-skills`        | Retired        | Maintainer guidance migrated                                       | Keep historical 0.1.0 |
| `clarify-requirements` | Changed        | Agreement evidence and optional workspace record                   | 0.1.1                 |
| `debug`                | Changed        | Java and Python runtime guidance                                   | 0.1.1                 |
| `deploy`               | Changed        | Markdown formatting                                                | 0.1.1                 |
| `design-system`        | Changed        | Existing decisions, ADR credit, optional design artifact           | 0.1.1                 |
| `evaluate-skills`      | Retired        | Offline repository evaluation retained                             | Keep historical 0.1.0 |
| `handoff`              | Changed        | Evidence, recovery, ticket progress                                | 0.1.1                 |
| `implement`            | Changed        | Existing criteria and optional ticket-scoped edits                 | 0.1.1                 |
| `maintain-build`       | Changed        | Reproducibility and tool-specific guidance                         | 0.1.1                 |
| `maintain-containers`  | Changed        | Clarified Docker review and cache/platform boundaries              | 0.1.1                 |
| `manage-agent-context` | Retired        | Engineering handoff and source-selection guidance migrated         | Keep historical 0.1.0 |
| `manage-ci-cd`         | Changed        | Generic and GitHub guidance narrowed                               | 0.1.1                 |
| `manage-git`           | Changed        | Markdown formatting                                                | 0.1.1                 |
| `plan-work`            | Changed        | New optional local ticket deliverable and template                 | 0.2.0                 |
| `refactor-code`        | Changed        | Markdown formatting                                                | 0.1.1                 |
| `release-software`     | Changed        | SemVer guidance and consolidated readiness                         | 0.1.1                 |
| `review-architecture`  | Changed        | Markdown formatting                                                | 0.1.1                 |
| `review-code`          | Changed        | Shell portability and specification evidence                       | 0.1.1                 |
| `review-security`      | Changed        | Markdown formatting                                                | 0.1.1                 |
| `test-code`            | Changed        | Version-aware JUnit and optional ticket verification               | 0.1.1                 |
| `write-docs`           | Changed        | Markdown formatting                                                | 0.1.1                 |
| `write-spec`           | Changed        | Existing criterion references and optional workspace specification | 0.1.1                 |

The toolkit recommendation under Plan B is `0.2.0` because three public packages retire. A toolkit
release can include the new package versions before or without separate independent publication.
Publish selected independent versions only if approved.

## 16. Verification

| Check                                                                                      | Actual result                                                                                                                                                                                                                                                                                                  |
| ------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `task docs:generate`, `task docs:check`, `task format:markdown:check`                      | Generated catalog and inventory, local links and formatting passed.                                                                                                                                                                                                                                            |
| `UV_OFFLINE=1 task ci`                                                                     | Passed on macOS with workspace-local UV cache and pinned maintainer tools. 172 offline regression tests and seven specification tests passed. The skills gate validated all 21.                                                                                                                                |
| `task eval:check`                                                                          | 18 deterministic tests passed.                                                                                                                                                                                                                                                                                 |
| `task version:check`, `python3 -B tooling/skills.py validate`                              | Passed. All catalog versions remain 0.1.0.                                                                                                                                                                                                                                                                     |
| Installer, versioning, packaging and release regressions                                   | 33 installer, 20 versioning, 12 packaging and 47 release tests passed, including 18 tag tests. Counts are included in the offline regression suite.                                                                                                                                                            |
| git-cliff, Gitleaks, actionlint and workflow security                                      | Three changelog tests passed with git-cliff 2.14.2. The public, read-only `task changelog:check -- --rev HEAD` matched published toolkit history. Gitleaks 8.30.0 detected zero leaks for the original source and refined branch. The CI shell, actionlint, and zizmor checks passed under the current policy. |
| `task version:check -- --rev HEAD --toolkit-base 81b7c5b72d93f9fc8c0b1875266228eaafb98aa1` | Expected rejection when the original candidate is supplied as an immutable release baseline. The toolkit and 21 retained package contents would reuse version 0.1.0. This simulates the released-baseline constraint.                                                                                          |
| `git diff --check` and tag comparison                                                      | Diff passed. Local refs matched the pre-implementation inventory. Read-only `task release:tags:list` found 25 synchronized annotated identities at the original candidate commit.                                                                                                                              |

## 17. Packaging and reproducibility

The candidate `58580c0822a1402be5d8db5cc5f7e763f07cc9eb` and original
`81b7c5b72d93f9fc8c0b1875266228eaafb98aa1` were built in separate temporary directories using
`task package:combined -- --rev REV --all-skills --output DIR`. Both runs per revision verified
every ZIP against its committed catalog and source using `task package:verify`. The two directories
per revision matched byte-for-byte, including `manifest.json` and `SHA256SUMS`. The refined batch
contains 22 ZIPs and the original batch 25. The report adds documentation only. Packaging success
verifies integrity and source correspondence. Release eligibility is assessed by the version
baseline and publication gates.

## 18. Remaining release blockers and decisions

- Record approved ownership and redistribution terms. The repository currently records no license.
- Prefer Plan B because public tags and prior build outputs can be pinned, cached or mirrored. Keep
  the 25 historical tag identities. With approved versions, preview
  `task version:bump -- minor --product --dry-run` and
  `task version:bump -- minor --skill plan-work --dry-run`. Preview an explicit patch increment for
  the other changed skills using repeated `--skill` flags. Recheck against applicable toolkit and
  independent baselines, commit approved metadata, verify hosted CI, and preview
  `task release:tags:combined -- --rev APPROVED_SHA --all-skills --dry-run` if all standalone
  publications are intended.
- Plan A requires a separate maintainer decision accepting public-identity replacement risks.
  Suspend publication through the approved gate, record the original SHA, raw and peeled tags,
  confirm published/immutable state and draft assets with authorized access, and reconcile any
  obsolete unpublished drafts separately. If GitHub denies deletion under current rules, only the
  authorized maintainer can decide whether to change those rules. Review the exact local/remote
  deletion preview in section 12. Any later approved apply must use the same bounded selection.
  Verify removal before preparing replacement tags, restore protection, verify the new hosted
  preview and artifacts, and use the ordinary publication gate. No reset or publication ran.
- Confirm live draft IDs/assets, repository immutability and tag rules, required checks, and the
  publication environment and reviewers before any release. Local mocks and read-only public records
  do not establish these private settings.

## 19. Marketplace cutover

Keep the registry configuration-only. Reference the six retained categories at the approved upstream
Git SHA in the separate marketplace repository. In disposable Codex and Claude Code configurations,
verify pinned source resolution, skill discovery, nested resource access, and installation and
update behavior. Preserve the bundled executable and unrelated client state. No plugin manifest,
duplicate package tree, or marketplace changes were made in this repository.

## 20. Commits and working tree

| Commit    | Change                                                               |
| --------- | -------------------------------------------------------------------- |
| `3b282e6` | Handle incomplete HTTP responses safely                              |
| `212c3f7` | Focus the public catalog                                             |
| `f467df0` | Correct version-sensitive guidance and credit ADR methodology        |
| `e67c3d7` | Apply the separately requested Prettier changes                      |
| `f5cf9a5` | Add safe tag inspection and deletion                                 |
| `d4e87e1` | Consolidate engineering references                                   |
| `10abe8f` | Strengthen specification-driven verification and Dockerfile coverage |
| `4f30fad` | Add optional engineering workspaces and ticket decomposition         |
| `58580c0` | Preserve official links and explain evaluation fixtures              |

The branch is `audit/skill-originality`. The working tree was clean before adding this report. No
project tag operations, network writes, GitHub publication, push, or merge were performed.
