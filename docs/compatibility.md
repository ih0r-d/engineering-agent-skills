# Agent and installer compatibility

The repository's deterministic tests verify installer behavior against the two supported destination
layouts. The agent discovery and invocation details below come from client documentation. Routing
and invocation depend on the client version, settings, and session.
[Manual skill verification](../evals/README.md#manual-skill-verification)

| Agent          | Installer support                                        | Documented locations                                                                                                                                                           | Verification boundary                                                                                                                                                                                                                                                              |
| -------------- | -------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Codex          | Yes; project and user scope.                             | `.agents/skills/`, `~/.agents/skills/`                                                                                                                                         | Installer destination behavior is tested. The client documents discovery and `$skill-name`; live routing is version/configuration dependent. [Codex skills](https://developers.openai.com/codex/skills)                                                                            |
| Claude Code    | Yes; project and user scope.                             | `.claude/skills/`, `~/.claude/skills/`                                                                                                                                         | Installer destination behavior is tested. The client documents discovery and `/skill-name`; live routing is version/configuration dependent. [Claude Code skills](https://code.claude.com/docs/en/skills)                                                                          |
| GitHub Copilot | No. The built-in CLI accepts only Codex and Claude Code. | Surface-specific project locations include `.github/skills/`, `.claude/skills/`, or `.agents/skills/`; personal locations include `~/.copilot/skills/` or `~/.agents/skills/`. | Copilot documents Agent Skills support and locations. Use its current surface instructions for manual installation; this repository does not test Copilot discovery or invocation. [Copilot Agent Skills](https://docs.github.com/en/copilot/concepts/customizations/agent-skills) |

Agent Skills is an open format, not a guarantee that every client implements the same discovery,
resource-loading, or invocation behavior. Specification-compatible clients may use packages through
their own documented paths, but they are not managed by this installer unless listed above.

Check discovery, interactive completion, and successful invocation separately. For Codex, open a
fresh session from the installed project's root and compare its `$` selector with the skills
available in its prompt context. Where supported by the installed client, `codex debug prompt-input`
can help check what the model sees. For Claude Code, compare project skill discovery with the `/`
selector or an explicit `/skill-name`. Record the client version and working directory when these
signals differ. [Manual verification](../evals/README.md#manual-skill-verification)

## Python installer

The bundled installer requires Python 3.10+ and uses only the standard library. Run it from the
consuming project with an existing toolkit checkout or extracted archive. For offline use, skip the
clone step and substitute the path to your local copy.

```bash
git clone https://github.com/ih0r-d/skills.git /tmp/skills
python3 /tmp/skills/tooling/skills.py list
python3 /tmp/skills/tooling/skills.py install \
  --agent codex --target "$PWD" --skill review-code --mode copy --dry-run
```

Review the preview, then repeat the install without `--dry-run`. Use `--agent claude` for Claude
Code or `--agent all` for both clients. Select multiple skills with `--skill review-code,test-code`
or the whole catalog with `--all`. The installer places each package flat under its skill ID in the
chosen client's skills directory.

| Mode              | Use when                                                                                                                        |
| ----------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| Symlink (default) | Changes in the source checkout should appear immediately. Keep the checkout at the same relative location to preserve the link. |
| `--mode copy`     | You need an independent snapshot with bundled resources and executable permissions preserved.                                   |

Use `--scope user` and omit `--target` for a user installation. Preview removal with
`uninstall --dry-run`. The installer checks ownership and protects unmanaged or locally modified
packages. To refresh a copied skill or change its mode, uninstall it and reinstall it using the same
installer.

```bash
python3 /tmp/skills/tooling/skills.py install \
  --agent codex --scope user --skill review-code --dry-run
python3 /tmp/skills/tooling/skills.py uninstall \
  --agent codex --target "$PWD" --skill review-code --dry-run
```

### Pin the toolkit as a Git submodule

From the consuming Git repository, add the source checkout and preview a relative-symlink
installation.

```bash
git submodule add https://github.com/ih0r-d/skills.git .tooling/skills
python3 .tooling/skills/tooling/skills.py install \
  --agent all --target "$PWD" --skill review-code,write-docs --dry-run
```

After reviewing the preview, rerun the install without `--dry-run`. Keep the project and submodule
together if relocating the checkout. Initialize the pinned revision in a fresh clone with
`git submodule update --init --recursive`. Adding or updating a submodule edits Git metadata. The
Python installer itself manages only skill directories.

Use `tooling/skills.py` for new integrations. The `skills.py`, `install.sh`, `uninstall.sh`, and
`validate.sh` entrypoints under `scripts/` and `.scripts/` continue to forward to the same CLI.

Update an existing checkout's Git remote or submodule URL to `https://github.com/ih0r-d/skills.git`
in place so installed relative symlinks still resolve. Existing copied packages are self-contained.
GitHub redirects existing clone URLs after a rename. References to an action hosted in a renamed
repository require the current repository name.
[GitHub repository rename guidance](https://docs.github.com/en/repositories/creating-and-managing-repositories/renaming-a-repository)

## Migrating to v2

1. With the installed revision still at the original toolkit path, identify the IDs you are
   replacing. Use the migration map and the approved catalog to choose their successors.
   [V2 migration map](#v2-migration-map)
2. Preview uninstall for those IDs with the original installer, agent, and scope. Re-run without
   `--dry-run` after checking the selected paths. For example, for a Codex project with
   `java-quality` and `code-review` installed, run the command below from that project.
3. Update the toolkit revision, install the selected v2 IDs, and update explicit skill invocations.
   Reinstall copied skills with retained IDs when you want to refresh their contents.

```bash
python3 /path/to/current-toolkit/.scripts/skills.py uninstall \
  --agent codex --target "$PWD" --skill java-quality,code-review --dry-run
```

If the checkout was already upgraded and a retired symlink is now dangling, use the earlier revision
at the original toolkit path so the installer can verify its target. Preserve local edits and
inspect ownership conflicts before retrying removal.

## V2 migration map

This historical map records the destinations of the 35 pre-v2 identifiers. Former language skills
contributed workflow-specific references to several destinations. The [catalog](../catalog.json)
lists the current public packages.

| V2 destination                   | Pre-v2 source                                                                                                                                                |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `implement`                      | Shared implementation guidance from `java-quality`, `python-quality`, and `shell-quality`.                                                                   |
| `review-code`                    | `code-review` and review guidance from the former language skills.                                                                                           |
| `refactor-code`                  | `refactoring` and minimal-change guidance from `java-quality`.                                                                                               |
| `design-system`                  | `system-design`, `api-design`, `architecture-decision`, and Java design guidance from `java-quality`.                                                        |
| `review-architecture`            | `architecture-review`.                                                                                                                                       |
| `debug`                          | `bug-investigation`, `root-cause-analysis`, `bug-fixing`, and diagnostic and correction guidance from `java-quality`, `python-quality`, and `shell-quality`. |
| `analyze-performance`            | `performance-analysis`.                                                                                                                                      |
| `analyze-incident`               | `incident-analysis`.                                                                                                                                         |
| `test-code`                      | `test-strategy`, `unit-testing`, `integration-testing`, and shell verification guidance from `shell-quality`.                                                |
| `review-security`                | `security-review`.                                                                                                                                           |
| `maintain-build`                 | `build-automation-quality`, `dependency-management`, and packaging guidance from `python-quality`.                                                           |
| `maintain-containers`            | `container-quality`.                                                                                                                                         |
| `manage-ci-cd`                   | `ci-cd`.                                                                                                                                                     |
| `manage-git`                     | `git-workflow`.                                                                                                                                              |
| `release-software`               | `release-engineering`.                                                                                                                                       |
| `deploy`                         | `deployment`.                                                                                                                                                |
| `clarify-requirements`           | `requirements-analysis` for elicitation and clarification.                                                                                                   |
| `write-spec`                     | Requirements and acceptance-criteria guidance from `requirements-analysis`.                                                                                  |
| `plan-work`                      | `implementation-planning`, `task-decomposition`.                                                                                                             |
| `write-docs`                     | `documentation-quality`.                                                                                                                                     |
| `handoff`                        | `engineering-handoff`.                                                                                                                                       |
| `author-skills` (retired)        | `skill-authoring`.                                                                                                                                           |
| `evaluate-skills` (retired)      | `skill-evaluation`.                                                                                                                                          |
| `manage-agent-context` (retired) | `context-engineering`, `prompt-engineering`, `token-optimization`.                                                                                           |

## Retired AI Engineering packages

`author-skills`, `evaluate-skills` and `manage-agent-context` are historical IDs. Installing or
uninstalling `--all` affects the current catalog. Existing installations of retired packages stay in
place until explicitly removed. Preview removal using the agent and scope of the original
installation.

```bash
python3 /tmp/skills/tooling/skills.py uninstall \
  --agent codex --target "$PWD" \
  --skill author-skills,evaluate-skills,manage-agent-context --dry-run
```

The current installer accepts a matching relative link to the original packaged path, even when the
link is dangling, or a copy with a valid digest-based ownership marker. Preserve local edits and
unmanaged copies. For a legacy copy whose marker needs its source, use the original installer and
source revision at the original checkout path. The previously tagged 24-skill candidate remains
packageable from commit `81b7c5b72d93f9fc8c0b1875266228eaafb98aa1`.

Toolkit maintenance guidance remains available in [Skill Authoring](skill-authoring.md) and the
[evaluation guide](../evals/README.md). Use the public
[handoff skill](../skills/engineering-productivity/handoff/SKILL.md) to transfer engineering
context.

## Recovering from a partial operation

Install and uninstall check known ownership conflicts for the full selection before they begin
applying changes. A later failure can leave earlier destinations installed or removed. Review the
reported paths, fix the underlying error, and preview the same selection and mode with `--dry-run`
before retrying. An install skips verified destinations already installed in the requested mode, and
an uninstall skips absent destinations.

A process interruption can leave a copy without a complete ownership marker. A copied skill with
local changes or unverifiable ownership requires manual inspection. Preserve any local changes
before deciding how to recover that path. [Updating and uninstalling](#python-installer)
