# Engineering Agent Skills

[![CI](https://img.shields.io/github/actions/workflow/status/ih0r-d/engineering-agent-skills/validate.yml?branch=main&label=CI)](https://github.com/ih0r-d/engineering-agent-skills/actions/workflows/validate.yml)
[![Agent Skills](https://img.shields.io/badge/format-Agent%20Skills-57534e)](https://agentskills.io/specification)
[![Made in Ukraine 🇺🇦](https://img.shields.io/badge/Made%20in-Ukraine-FFD700?labelColor=0057B7)](CONTRIBUTING.md#project-values)

Portable engineering workflows for coding agents. Each skill guides a task from scope through verification, with focused technical references for agents to consult as needed.

[Get started](#quick-start) · [Skill catalog](#skill-catalog) · [Contributing](CONTRIBUTING.md)

## Quick Start

Install skills for Codex or Claude Code with the bundled Python installer. It supports project and user installs, copy and relative symlink modes, and offline use from a local checkout. [Installation and client compatibility](docs/compatibility.md#python-installer)

After installing `review-code`, open your project in the client and ask it to review a change for regressions and missing verification.

## Engineering workflow

Start with the skill that matches the requested outcome. Combine workflows where the task crosses a boundary.

```mermaid
flowchart LR
    S["Scope · clarify-requirements / write-spec"] --> P["Plan · plan-work"]
    P --> I["Implement · implement"]
    I --> V["Verify · test-code / review-code"]
    V --> R["Release · release-software"]
    V -->|Defect| D["Diagnose · debug"]
    D -->|Authorized fix| V
```

## Skill catalog

<!-- BEGIN GENERATED SKILL CATALOG -->

**Development version:** `0.1.0`

**Inventory:** 24 skills · 7 categories · 83 references · 7 assets · 1 script · 148 evaluation cases.

| Category | Skills |
| --- | --- |
| Software Engineering | [`implement`](skills/software-engineering/implement/SKILL.md) · [`review-code`](skills/software-engineering/review-code/SKILL.md) · [`refactor-code`](skills/software-engineering/refactor-code/SKILL.md) |
| Software Architecture | [`design-system`](skills/software-architecture/design-system/SKILL.md) · [`review-architecture`](skills/software-architecture/review-architecture/SKILL.md) |
| Bug Fixing and Reliability | [`debug`](skills/bug-fixing-and-reliability/debug/SKILL.md) · [`analyze-performance`](skills/bug-fixing-and-reliability/analyze-performance/SKILL.md) · [`analyze-incident`](skills/bug-fixing-and-reliability/analyze-incident/SKILL.md) |
| Testing and Quality Assurance | [`test-code`](skills/testing-and-quality-assurance/test-code/SKILL.md) · [`review-security`](skills/testing-and-quality-assurance/review-security/SKILL.md) |
| Software Delivery | [`maintain-build`](skills/software-delivery/maintain-build/SKILL.md) · [`maintain-containers`](skills/software-delivery/maintain-containers/SKILL.md) · [`manage-ci-cd`](skills/software-delivery/manage-ci-cd/SKILL.md) · [`manage-git`](skills/software-delivery/manage-git/SKILL.md) · [`release-software`](skills/software-delivery/release-software/SKILL.md) · [`deploy`](skills/software-delivery/deploy/SKILL.md) |
| Engineering Productivity | [`clarify-requirements`](skills/engineering-productivity/clarify-requirements/SKILL.md) · [`write-spec`](skills/engineering-productivity/write-spec/SKILL.md) · [`plan-work`](skills/engineering-productivity/plan-work/SKILL.md) · [`write-docs`](skills/engineering-productivity/write-docs/SKILL.md) · [`handoff`](skills/engineering-productivity/handoff/SKILL.md) |
| AI Engineering | [`author-skills`](skills/ai-engineering/author-skills/SKILL.md) · [`evaluate-skills`](skills/ai-engineering/evaluate-skills/SKILL.md) · [`manage-agent-context`](skills/ai-engineering/manage-agent-context/SKILL.md) |

<!-- END GENERATED SKILL CATALOG -->

## Development and distribution

This repository is the canonical source for skills, references, validation, versioning, and future release artifacts. Native installation and distribution are planned for the separate `engineering-agent-marketplace` repository. [Versioning policy](docs/versioning.md) · [Repository architecture](docs/architecture.md)

With maintainer dependencies available, run `UV_OFFLINE=1 task ci` for offline validation and `task eval:check` for deterministic evaluation checks. Verify actual agent behavior in ordinary engineering work. [Contributing](CONTRIBUTING.md) · [Evaluation guide](evals/README.md)

## License

There is no `LICENSE` file and no license has been selected. Consult the maintainers before reusing or redistributing the source.
