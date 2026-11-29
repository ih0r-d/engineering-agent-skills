# Maintaining Engineering Agent Skills

These instructions govern toolkit maintenance, including in submodule checkouts. Installed skills
follow the consuming project's instructions. [Repository architecture](docs/architecture.md)

## Develop Skills

- Write skills, code, comments, documentation, and commit messages in English.
- Use `skills/<category-id>/<skill-id>/SKILL.md` and register stable IDs in `catalog.json`. Keep
  each skill self-contained and pass the specification gate.
  [Skill Authoring Standard](docs/skill-authoring.md) · [Skill template](templates/SKILL.md)
- State review, edit, and verification boundaries. Load only relevant references, verify tool
  signals against behavior, and prefer the smallest supported change.
- Keep toolkit and skill versions in `catalog.json`. Apply only explicit increments and use
  explicitly selected baselines for released-version checks. [Versioning policy](docs/versioning.md)

## Maintain installation and verification

- Keep the installer offline and standard-library-only. Require explicit skill selection. Preserve
  both agents' project and user paths, relative symlinks, copy mode, dry runs, and ownership checks.
  Use disposable targets and synthetic data for integration checks.
- Run `python3 -B tooling/skills.py validate` and `task test` before changing installer behavior and
  after relevant changes. Run `task ci` before completing a change. Add focused coverage for changed
  behavior and positive and near-miss cases when routing changes.
  [Contribution checks](CONTRIBUTING.md#verify-changes) · [Evaluation guide](evals/README.md)
- Inspect Git status before editing and review the final diff and check results. Preserve unrelated
  work. Require explicit authorization for consumer project changes, dependency or build changes,
  staging, commits, tags, pushes and other remote actions.
