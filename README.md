# Engineering Agent Skills

**Portable engineering workflows and technical expertise for AI coding agents.** Use focused skills to review, design, implement, test, debug, release, deploy, and maintain software within the conventions of the project you are working in.

[![CI](https://github.com/ih0r-d/engineering-agent-skills/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/ih0r-d/engineering-agent-skills/actions/workflows/validate.yml) [![Agent Skills specification](https://img.shields.io/badge/format-Agent%20Skills-57534e)](https://agentskills.io/specification)

Compatible agents use these self-contained packages to select an engineering workflow and load the technical guidance relevant to the task.

**Made in Ukraine 🇺🇦**

[Quick Start](#quick-start) · [Agent support](#agent-support) · [Skill catalog](#skill-catalog) · [Architecture](#how-the-toolkit-works) · [Contributing](CONTRIBUTING.md)

## Quick Start

### Prerequisites

- Git and Python 3.10 or later.
- A Codex or Claude Code project directory where you can add skill files.
- The local installer makes no network requests; cloning this repository does require network access. For restricted environments, provide a checkout or archive through your existing process.

### Install one skill

From a terminal in the project where you want to use a skill:

```bash
git clone https://github.com/ih0r-d/engineering-agent-skills.git /tmp/engineering-agent-skills
python3 /tmp/engineering-agent-skills/tooling/skills.py list
python3 /tmp/engineering-agent-skills/tooling/skills.py install \
  --agent codex \
  --target "$PWD" \
  --skill review-code \
  --mode copy \
  --dry-run
```

Review the preview, then repeat the install command without `--dry-run`. For example, install more than one skill with `--skill review-code,test-code`, select both installer-supported clients with `--agent all`, or select the whole catalog with `--all`.

Project installation paths are `.agents/skills/<skill-id>/` for Codex and `.claude/skills/<skill-id>/` for Claude Code. The installed package is flat even though source skills are grouped by category. Open or reload the project in the agent, then ask a task-specific question such as:

> Review the changed Java code for concurrency and public API compatibility. Show evidence and verification steps; do not modify files.

You can also explicitly invoke a skill using the client’s supported syntax, such as `$review-code` in Codex or `/review-code` in Claude Code. Invocation and automatic skill selection depend on the client and its configuration.

## Agent support

The built-in installer supports project and user scope for Codex and Claude Code. Each client controls discovery and invocation.

| Client | Installer support | Locations |
| --- | --- | --- |
| Codex | Project and user | `.agents/skills/`, `~/.agents/skills/` |
| Claude Code | Project and user | `.claude/skills/`, `~/.claude/skills/` |
| GitHub Copilot | Manual setup | Use the instructions for your Copilot surface |

Other Agent Skills clients may discover the portable packages through their own setup. [Client compatibility and verification boundaries](docs/compatibility.md)

## Installation modes

The built-in installer is Python 3.10+ and standard-library only. It supports project scope (selected with `--target`) and user scope (selected with `--scope user`; omit `--target`). It manages only verified installations and protects unmanaged or locally modified resources.

| Mode | Behavior | Use when |
| --- | --- | --- |
| **Symlink** (default) | Installs a relative link to the selected source package. Changes in that checkout are immediately reflected in the installed skill. | The source checkout will remain available at its current relative location. |
| **Copy** (`--mode copy`) | Installs a self-contained snapshot and preserves bundled executable permissions. | You need independent files, cannot use symlinks, or want to keep the source checkout elsewhere. |

To update an installation, use the same installer that created it. A symlink follows its source checkout; refresh a copied installation by uninstalling and reinstalling. Use `--dry-run` to preview removal or installation. The installer does not modify project instructions, build files, the Git index, or user-level agent configuration.

```bash
# Install for a user account (omit --target for user scope)
python3 /tmp/engineering-agent-skills/tooling/skills.py install \
  --agent codex --scope user --skill review-code --dry-run

# Remove a project installation after reviewing the preview
python3 /tmp/engineering-agent-skills/tooling/skills.py uninstall \
  --agent codex --target "$PWD" --skill review-code --dry-run
```

When upgrading from a revision with replaced skill IDs, uninstall them before updating the toolkit checkout. Then install the v2 IDs and update explicit invocations. [Upgrade steps and recovery](docs/compatibility.md#migrating-to-v2)

### Pin a checkout with a Git submodule

For a repository-pinned toolkit revision, add it as a submodule in the consuming repository and install from that checkout:

```bash
git submodule add \
  https://github.com/ih0r-d/engineering-agent-skills.git \
  .tooling/engineering-agent-skills
python3 .tooling/engineering-agent-skills/tooling/skills.py install \
  --agent all \
  --target "$PWD" \
  --skill review-code,write-docs \
  --dry-run
```

Review the preview, then rerun without `--dry-run`. The installer creates relative symlinks by default; the submodule and project should move together. Initialize the pinned checkout after cloning with `git submodule update --init --recursive`. Adding or updating the submodule changes consumer-repository Git metadata; the skill installer itself does not run Git commands.

## Skill catalog

The catalog below is generated from `catalog.json` and each skill’s YAML frontmatter. To refresh it, run `task docs:generate`; `task docs:check` and CI verify that it is current.

<!-- BEGIN GENERATED SKILL CATALOG -->

**Inventory:** 24 skills · 7 categories · 83 references · 7 assets · 1 script · 148 evaluation cases.

### Software Engineering

| Skill | Purpose |
| --- | --- |
| [`implement`](skills/software-engineering/implement/SKILL.md) | Implement an approved feature or intentional change to software behavior. Use for scoped source changes against requirements, acceptance criteria, and existing caller contracts. |
| [`review-code`](skills/software-engineering/review-code/SKILL.md) | Review a pull request, patch, or scoped code change for actionable defects, regressions, and missing verification. Use for a findings-first review of proposed or existing changes. |
| [`refactor-code`](skills/software-engineering/refactor-code/SKILL.md) | Improve existing code structure while preserving observable behavior. Use for scoped simplification, consolidation, or separation of responsibilities with a behavior baseline. |

### Software Architecture

| Skill | Purpose |
| --- | --- |
| [`design-system`](skills/software-architecture/design-system/SKILL.md) | Design software architecture, define API contracts, or evaluate and record an architecture decision. Use for proposed component boundaries, data ownership, system trade-offs, consumer compatibility, and ADRs. |
| [`review-architecture`](skills/software-architecture/review-architecture/SKILL.md) | Assess existing software architecture against requirements, quality attributes, and operational constraints. Use for architecture audits, component boundaries, coupling, data ownership, scalability, reliability, and architectural risk assessment. |

### Bug Fixing and Reliability

| Skill | Purpose |
| --- | --- |
| [`debug`](skills/bug-fixing-and-reliability/debug/SKILL.md) | Diagnose software failures, analyze recurring causes, or apply an authorized defect fix. Use for intermittent failures, runtime diagnostics, environment differences, and verified corrections that restore expected behavior. |
| [`analyze-performance`](skills/bug-fixing-and-reliability/analyze-performance/SKILL.md) | Analyze software performance using measurements, profiling, workload characteristics, and resource usage. Use for latency, throughput, CPU, memory, I/O, contention, and scalability bottlenecks. |
| [`analyze-incident`](skills/bug-fixing-and-reliability/analyze-incident/SKILL.md) | Analyze an operational incident and prepare an evidence-based incident report or blameless postmortem. Use for impact, incident timelines, response effectiveness, recovery, and follow-up actions. |

### Testing and Quality Assurance

| Skill | Purpose |
| --- | --- |
| [`test-code`](skills/testing-and-quality-assurance/test-code/SKILL.md) | Plan risk-based verification or write, review, and run unit, integration, and contract tests. Use for coverage decisions, test isolation, regression checks, and cross-component behavior. |
| [`review-security`](skills/testing-and-quality-assurance/review-security/SKILL.md) | Review software changes, architecture boundaries, and configuration for security vulnerabilities and exposure risks. Use for authorized defensive assessments, access control, sensitive data handling, and evidence-based remediation advice. |

### Software Delivery

| Skill | Purpose |
| --- | --- |
| [`maintain-build`](skills/software-delivery/maintain-build/SKILL.md) | Review, repair, or verify build automation and dependency resolution. Use for build graphs, task runners, reproducibility, package manifests, lockfiles, and scoped dependency upgrades. |
| [`maintain-containers`](skills/software-delivery/maintain-containers/SKILL.md) | Review or fix container image builds, runtime settings, and local service orchestration. Use to diagnose image reproducibility, secret handling, startup, health, shutdown, or local development behavior. |
| [`manage-ci-cd`](skills/software-delivery/manage-ci-cd/SKILL.md) | Design, review, or repair continuous integration and delivery pipelines. Use for workflow triggers, job dependencies, quality gates, caching, permissions, and pipeline reliability. |
| [`manage-git`](skills/software-delivery/manage-git/SKILL.md) | Plan or perform scoped Git workflows, atomic commits, Conventional Commits, task identifiers, branches, pull requests, and conflict resolution. Use for repository history and change organization. |
| [`release-software`](skills/software-delivery/release-software/SKILL.md) | Audit release readiness or prepare versions, changelogs, release notes, and artifact and CI validation. Use for compatibility, publishing checks, provenance, or rollback planning before a release. |
| [`deploy`](skills/software-delivery/deploy/SKILL.md) | Plan, review, or verify software deployment and rollout procedures. Use for environment promotion, rollout strategies, runtime readiness, migrations, rollback, and deployment verification. |

### Engineering Productivity

| Skill | Purpose |
| --- | --- |
| [`clarify-requirements`](skills/engineering-productivity/clarify-requirements/SKILL.md) | Clarify stakeholder needs, business rules, constraints, and acceptance criteria. Use for ambiguous scope, conflicting requirements, and decisions that block agreement on expected behavior. |
| [`write-spec`](skills/engineering-productivity/write-spec/SKILL.md) | Draft, review, or update a software specification. Use for durable requirements documents, observable acceptance criteria, traceability, and specification changes with recorded decision status. |
| [`plan-work`](skills/engineering-productivity/plan-work/SKILL.md) | Plan implementation or decompose an approved engineering objective into verifiable work items. Use for sequencing a scoped change, delivery slices, backlog dependencies, migration, and verification planning. |
| [`write-docs`](skills/engineering-productivity/write-docs/SKILL.md) | Write, review, or verify READMEs, quick starts, consumer guides, architecture and contributor docs, API reference, JavaDoc, Python docstrings, and examples. Use to investigate documentation drift or broken instructions. |
| [`handoff`](skills/engineering-productivity/handoff/SKILL.md) | Prepare or review engineering handoffs using verified repository state, completed work, decisions, checks, risks, and next actions. Use for transferring ownership or resuming interrupted technical work. |

### AI Engineering

| Skill | Purpose |
| --- | --- |
| [`author-skills`](skills/ai-engineering/author-skills/SKILL.md) | Create, review, or refactor portable Agent Skills. Use when defining skill scope, activation conditions, workflows, references, scripts, or specification compliance; combine with domain skills when their expertise is relevant. |
| [`evaluate-skills`](skills/ai-engineering/evaluate-skills/SKILL.md) | Design or run behavioral evaluations of agent skills. Use for routing, instruction following, task correctness, baseline comparisons, regression analysis, and evaluation rubrics. |
| [`manage-agent-context`](skills/ai-engineering/manage-agent-context/SKILL.md) | Select and preserve task context, design or refine agent prompts, or measure token efficiency. Use for instruction placement, retrieval scope, output contracts, handoff summaries, and reducing redundant context or tool output. |

<!-- END GENERATED SKILL CATALOG -->

## Software development lifecycle

Start with the requested outcome. `implement` changes behavior against acceptance criteria. `refactor-code` improves structure while preserving caller behavior. `review-code` returns read-only findings. `debug` diagnoses failures and can apply a scoped fix when authorized. Combine workflows as the task requires. The diagram shows common handoffs.

```mermaid
flowchart LR
    R["Requirements<br/>clarify-requirements · write-spec"] --> A["Architecture<br/>design-system · review-architecture"]
    A --> P["Planning<br/>plan-work"]
    P --> I["Implementation<br/>implement · refactor-code"]
    I --> T["Testing<br/>test-code"]
    T --> C["Review<br/>review-code · review-security"]
    C --> CI["CI<br/>manage-ci-cd · maintain-build"]
    CI --> Rel["Release<br/>release-software"]
    Rel --> D["Deployment<br/>deploy"]
    D --> M["Maintenance<br/>analyze-incident · analyze-performance · debug"]
    M --> R
```

## How the toolkit works

Clients differ in how they locate and load instructions. This is a conceptual model, not a guaranteed universal loading order or precedence rule.

```mermaid
flowchart LR
    U[User task] --> Agent[Compatible coding agent]
    Agent --> Policy[Project instructions]
    Agent --> Docs[Project documentation]
    Agent --> Code[Code and tests]
    Agent --> Skill[Relevant skill metadata and SKILL.md]
    Skill --> Result[Engineering result and verification]
    Skill -. only when needed .-> Ref[Focused technical reference]
    Skill -. only when needed .-> Script[Deterministic script]
    Skill -. only when needed .-> Asset[Reusable deliverable template]
    Docs --> Result
    Code --> Result
    Ref --> Result
    Script --> Result
    Asset --> Result
```

Project instructions supply local policy, and project documentation, code, and tests supply evidence. Skills provide the workflow and select focused references based on the task and relevant technology, framework, and version. Explicit user requirements take precedence. For example, a Java review can use Java API compatibility guidance, and a shell diagnosis can use a reference for the actual interpreter. When specialized guidance is unavailable, use the generic workflow and project conventions. [Toolkit scope](SCOPE.md) · [Context architecture](docs/context-architecture.md)

Implementation, refactoring, debugging, and code review can use native subagents for independent tasks when available and authorized. The primary agent verifies combined results and follows the same workflow sequentially when delegation does not apply.

### Skill package anatomy

```text
skill-id/
├── SKILL.md       # purpose, activation, workflow, constraints, verification
├── references/    # optional, selectively loaded technical guidance by topic or technology
├── scripts/       # optional, tested deterministic operations
└── assets/        # optional, reusable templates and data
```

The source repository groups self-contained packages under `skills/<category-id>/<skill-id>/`. The installer places each package flat under its skill ID. [Repository architecture](docs/architecture.md)

## Quality assurance and evaluation

Run `task ci` for the full maintainer checks. `task eval:check` validates routing expectations and deterministic fixtures offline. Verify actual skill selection and task outcomes manually during ordinary engineering work. [Evaluation guide](evals/README.md)

See the maintainer prerequisites, focused checks, and authoring guidance before submitting changes. [Contributing](CONTRIBUTING.md) · [Skill Authoring Standard](docs/skill-authoring.md)

## License

There is no `LICENSE` file in this repository. The source is publicly visible, but a license has not been selected; consult the maintainers before assuming reuse or redistribution permissions.
