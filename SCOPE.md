# Engineering Agent Skills scope

Engineering Agent Skills provides portable workflows for specification-driven software delivery and
evidence-based maintenance. Every capability needs a demonstrated engineering use and belongs with
the workflow that uses it. Toolkit authoring and evaluation are maintainer responsibilities.
[Skill catalog](catalog.json) · [Authoring standard](docs/skill-authoring.md)

| Addition                                     | Where it belongs                                                                |
| -------------------------------------------- | ------------------------------------------------------------------------------- |
| Engineering workflow                         | A skill with a distinct objective, activation boundary, and observable outcome. |
| Language, framework, build tool, or platform | Usually a focused reference in an existing workflow.                            |
| Repeatable automation                        | A script when deterministic execution materially helps the workflow.            |
| Reusable deliverable                         | An asset when a template or data file improves a recurring outcome.             |

Every skill is independently installable and carries its own resources. The workflow honors explicit
technology requirements, uses project evidence to identify relevant technologies, and selects only
the references the task needs. When specialized guidance is unavailable, the workflow uses the
project's conventions. [Skill Authoring Standard](docs/skill-authoring.md)

The client controls skill discovery, permissions, and resource access. The consuming project owns
its instructions, engineering policy, and operational approvals.
[Context architecture](docs/context-architecture.md)
