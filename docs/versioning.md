# Toolkit and skill versioning

`catalog.json` owns the toolkit name and development version and the independent version of each
skill. The root has `name`, `version`, and `categories`. A category has `id`, `name`, and `skills`,
and each skill entry has `id` and `version`. Category and skill IDs derive the source path
`skills/<category-id>/<skill-id>/`. Descriptions live in `SKILL.md`. A future artifact builder may
derive frontmatter version metadata from the catalog. [Catalog](../catalog.json) ·
[Agent Skills specification](https://agentskills.io/specification)

## Version policy

Use stable `MAJOR.MINOR.PATCH` values with numeric components and no leading zeroes or `v` prefix.
Managed catalog versions currently exclude prereleases and build metadata. The toolkit and all
skills started at `0.1.0`. Developers choose increments explicitly.
[Semantic Versioning 2.0.0](https://semver.org/)

| Increment | During `0.x` development                                                  | From `1.0.0` onward                            |
| --------- | ------------------------------------------------------------------------- | ---------------------------------------------- |
| Patch     | Corrections, compatible fixes, and minor improvements                     | Backward-compatible bug fixes                  |
| Minor     | New capabilities, substantial technical guidance, or incompatible changes | Backward-compatible additions and deprecations |
| Major     | An explicitly approved transition to a stable public contract             | Incompatible changes to the public contract    |

A catalog version describes the working candidate. It becomes immutable when published for that
product or skill. Unreleased edits can share a development version. If the contents of a published
package change, the next publication needs a new version. The published artifact and its source
revision must remain reproducible.

## Compatibility contracts

**An individual skill** exposes its stable ID, responsibilities, activation conditions, expected
inputs and outputs, and observable workflow behavior. This includes authorization boundaries and
modes, standalone installability, bundled script arguments and effects, and resource paths or
formats that callers are told to consume. A category move can preserve this contract when the
package contents and installed ID are unchanged.

**The toolkit** exposes the catalog schema, documented installer CLI and public tooling entrypoints,
ownership protections, copy and relative-symlink modes, and supported project and user layouts.
Internal changes are breaking only when they alter a public promise. Fixing an internal
implementation or clarifying documentation can remain compatible.

## Developer commands

```sh
task version
task version:list
task version:check
task version:diff -- --base HEAD
task version:bump -- patch --skill review-code --dry-run
task version:bump -- minor --skill implement --skill test-code
task version:bump -- minor --product
task version:bump -- patch --all-skills --dry-run
```

Omit `--dry-run` to apply a previewed bump. A command targets the toolkit, one or more named skills,
or all skills explicitly. For a combined release, make separate toolkit and skill bumps so each can
use the increment its changes warrant. Bumps replace only `catalog.json`, preserve ordering, and
create no commits or tags. Regenerate the README after bumping the toolkit version.

The matching direct entrypoint is `python3 -B tooling/versioning.py`. Its commands are `show`,
`list`, `check`, `diff --base REV`, and `bump INCREMENT` with the same options shown above.
`task ci` validates catalog versions and layout through `task validate` and runs the offline
regression suite.

Release checks use the current working tree by default. Pass `task version:check -- --rev REV` with
the applicable release baseline options to evaluate the committed candidate used for packaging.
[Packaging and artifact verification](packaging.md)

## Comparing changes

`version:diff` compares an explicit local Git commit with the current working tree. A named branch
or tag resolves to a commit. The comparison reads committed blobs on the baseline side and actual
working files on the current side, including staged, unstaged, and untracked package files. Changes
confined to the index are excluded. Git checkout filters or line-ending conversion can produce byte
differences.

The ordered JSON report identifies skills by stable ID. It reports additions, removals, package
modifications, and unchanged packages. Version changes and source directory moves have separate
fields and can appear alongside a content change. Package identity compares relative file paths,
file bytes, and the executable bit tracked by Git, including nested references, assets, scripts, and
other files. Git records files, so empty directories are excluded. Changes to the README, evaluation
data, installer, or category labels do not change skill package contents.

Earlier string-based catalogs work as comparison baselines, including the former flat package
layout. Their versions are unknown and appear as `null`. A revision must contain a readable catalog
and the packages it names. No tags, credentials, or network access are needed.

## Release modes and baselines

| Release           | Version and snapshot                                                                                                                                                                                     | Source tag                                      |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------- |
| Toolkit           | Advance the toolkit version as appropriate. The released catalog records the exact versions of all included skills and the source revision fixes their contents. Unchanged skills retain their versions. | `v0.1.0`                                        |
| Independent skill | Release one or more selected skills with their own versions. The toolkit and unrelated skill versions can stay unchanged.                                                                                | One per skill, for example `review-code/v0.1.1` |
| Combined          | Release the toolkit snapshot and selected skill versions from the same source revision. Choose the increments separately.                                                                                | Toolkit tag plus one tag per selected skill     |

For a local check, select released baselines explicitly. Use the latest toolkit release for the
aggregate snapshot and the latest published revision for each independently released skill. A first
release has no published baseline to check. The manual release workflow resolves published baselines
from GitHub Releases and their tags.
[Release planning](releases.md#release-identities-and-baselines)

```sh
# Toolkit snapshot and skills against the versions bundled in that release.
task version:check -- --toolkit-base v0.1.0

# One or more independently published skills.
task version:check -- --skill-base review-code=review-code/v0.1.1

# Combined check with the newer independent skill baseline.
task version:check -- --toolkit-base v0.1.0 --skill-base review-code=review-code/v0.1.1
```

The toolkit check rejects a version regression and rejects changes to the catalog category and skill
snapshot or package contents at the same published toolkit version. It also checks each retained
skill against the version bundled in that release. Each `--skill-base ID=REV` checks only the named
skill at that source revision, so unrelated development versions in an independent release commit do
not become their baselines. For either mode, a retained skill may keep its version if its package
contents match, and version-only changes remain distinct. A released-baseline check needs version
metadata. The command cannot decide which local revisions were published or whether a proposed
increment matches the semantic impact of a change.

This repository owns source packages, validation, versioning, and release artifacts. Native
installation and distribution are planned for
[ih0r-d/marketplace](https://github.com/ih0r-d/marketplace). Packaging verifies artifacts against
the selected source revision and catalog. [Repository architecture](architecture.md)
