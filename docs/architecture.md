# Repository architecture

`catalog.json` is the canonical catalog of toolkit and skill versions, stable skill IDs, and
category assignments. Source packages live at `skills/<category-id>/<skill-id>/`. The category
organizes the source tree and the installer places each package flat under its stable skill ID.
Package boundaries are the owning skill directory, including its `SKILL.md` and any nested
references, scripts, and assets. [Toolkit scope](../SCOPE.md) ·
[Skill Authoring Standard](skill-authoring.md)

| Path                         | Responsibility                                                                   |
| ---------------------------- | -------------------------------------------------------------------------------- |
| `catalog.json` and `skills/` | Toolkit and skill versions, category membership, and portable packages           |
| `tooling/`                   | Repository installer and maintainer utilities                                    |
| `scripts/` and `.scripts/`   | Compatibility entrypoints for existing installer callers                         |
| `tests/`                     | Offline regression and specification tests                                       |
| `evals/`                     | Routing cases, fixtures, and manual behavior verification                        |
| `docs/` and `templates/`     | Maintainer guidance and opt-in authoring examples                                |
| `Taskfile.yml`               | Local commands for validation, versioning, and packaging                         |
| `.github/workflows/`         | Hosted validation on Linux and macOS and manually dispatched release preparation |

## Tooling ownership

| Tool                                                      | Responsibility                                                                                       |
| --------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| `tooling/skills.py`                                       | Standard-library installer and offline catalog, layout, and resource validation                      |
| `tooling/versioning.py`                                   | Explicit version increments and offline Git comparisons for aggregate and independent releases       |
| `tooling/package_skills.py`                               | Deterministic ZIP batches and verification against committed Git content                             |
| `tooling/release.py` and `tooling/github_release.py`      | Release planning, verified artifact transfer, and gated GitHub publication                           |
| `tooling/validate_yaml.py` and `tooling/spec/`            | Repository YAML and skill frontmatter checks using the pinned upstream validator and dependency lock |
| `tooling/generate_readme.py`                              | Generate or check the README catalog and inventory from repository metadata                          |
| `tooling/evaluation_cases.py` and `tooling/eval_pilot.py` | Load and validate offline evaluation cases, plan manual comparisons, and grade pilot fixtures        |
| `tooling/check.sh`                                        | Shared specification, syntax, static analysis, and documentation commands for Task and CI            |

Tools resolve repository inputs from the checkout containing the entrypoint. The installer resolves
the consuming project from `--target` or the caller's working directory. Copy mode produces an
independent snapshot. Relative symlinks continue to work when the project and source checkout move
together with their relative layout intact.
[Installer compatibility and migration](compatibility.md)

Keep consumer instructions, project policy, and verification commands with the consuming project.
The installer manages skill directories. The project instruction templates are opt-in examples.
[Context engineering architecture](context-architecture.md)

Task is the local developer interface. GitHub Actions provisions the pinned tools and calls the
shared scripts and offline tests directly. The manually dispatched release workflow reuses the
validation workflow for its selected commit and the same offline packager for artifact preparation.
[Contribution checks](../CONTRIBUTING.md#verify-changes) · [Release workflow](releases.md)

## Extension points for releases

This repository is the canonical source for skill packages, validation, versioning, and release
artifacts. At cutover, the configuration-only marketplace must refer to the six public categories at
the explicitly approved upstream commit. Preserve the categorized source layout and verify native
discovery against that pinned content. [Marketplace](https://github.com/ih0r-d/marketplace) ·
[Toolkit and skill versioning](versioning.md)

- Use the source revision and `catalog.json` to identify a toolkit release and the exact skill
  versions it includes. Individual versions belong to stable skill IDs, so category moves can
  preserve package identity.
- Detect changes by comparing catalog membership and the complete skill package trees between
  revisions. Include additions, removals, moves, nested resources, and executable bit changes.
- Build ZIPs from self-contained skill directories at a selected Git revision. The batch manifest
  records source, versions, artifact names, and content digests. Verify the batch and exercise
  installation from staged artifacts before publication. [Artifact verification](packaging.md)
- Keep publication gated behind manual authorization and environment approval. Resolve
  redistribution licensing before enabling the repository publication gate.
  [Current licensing status](../README.md#license) ·
  [Release approval](releases.md#approval-and-repository-settings)
