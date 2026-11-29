# Contributing

Read the repository instructions before editing. In the change description, state the problem, explain the evidence behind the change, and report checks and limits. [AGENTS.md](AGENTS.md)

## Project Values

This project is proudly developed in Ukraine.

We stand for Ukrainian sovereignty, territorial integrity, freedom, and human rights.

**Stand with Ukraine. 🇺🇦**

## Change a skill

Follow the canonical authoring guidance for activation, portable resources, and verification. Register skill IDs in the catalog and regenerate the README when catalog membership, inventory, or the toolkit version changes. Match routing cases to the changed skill's actual responsibilities. [Skill Authoring Standard](docs/skill-authoring.md) · [Repository architecture](docs/architecture.md)

Review package changes with `task version:diff -- --base REV`. Choose version increments explicitly. When preparing a release, check the applicable toolkit and skill release baselines. [Versioning policy and commands](docs/versioning.md)

## Verify changes

Run `task ci` from the root with Python 3.11+, Task, uv, Bash, ShellCheck, actionlint, zizmor, and Lychee available. Add a focused regression test for changed behavior. For installer changes, exercise copy and symlink installation and removal on disposable targets. Verify discovery and activation manually in affected clients when those behaviors change. [Manual skill verification](evals/README.md#manual-skill-verification)

Use the focused tasks during development.

```sh
task validate
task test
task eval:check
task version:check
task syntax:check
task quality
task docs:generate
task docs:check
```

`task docs:generate` updates the marked README catalog and inventory. `task docs:check` verifies the generated section and local Markdown links and anchors.

`task validate:spec` uses the official validator pinned to an upstream commit and the checked-in dependency lock. The first setup needs GitHub and PyPI access or locally available locked dependencies. With the maintainer tools and dependencies available, `UV_OFFLINE=1 task ci` runs the complete suite offline. Hosted CI runs installer regressions on Linux and macOS and verifies analyzer downloads by checksum. [Validator configuration](tooling/spec/pyproject.toml) · [CI workflow](.github/workflows/validate.yml)

The Taskfile is the local interface for checks and explicit packaging commands. GitHub Actions runs the shared checks and offline tests directly, including the packaging regression suite. Use `task package:*` to build or verify a particular committed revision locally. [Packaging guide](docs/packaging.md)
