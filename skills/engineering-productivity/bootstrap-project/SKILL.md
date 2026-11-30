---
name: bootstrap-project
description: Initialize a runnable foundation for a new product in its intended repository or module. Use for an approved stack, initial entrypoint, build or startup command, smoke test, and minimal local development setup.
---

# Bootstrap Project

1. Locate the intended product root and inspect existing instructions, manifests, source, and
   accepted design decisions. Reuse a working foundation or parent conventions where they apply.
   Resolve only consequential unknowns about the location, stack, or dependencies. Continue any
   independent, authorized work that does not depend on those decisions.
2. Establish the smallest runnable product structure in its intended location. Use the approved
   framework and dependencies with only the modules, configuration, and entrypoint needed to start
   or consume it. Prefer the stack's supported defaults where they fit project conventions.
3. Provide a reproducible local build or startup command and a minimal smoke test through the normal
   entrypoint. Add a short README or update the existing one. Add ignore rules, editor
   configuration, formatting or lint configuration only when applicable to the stack and scope.
4. Exercise setup, build, run or import, and smoke tests as applicable. Confirm commands work from
   the documented location. Review generated files and the diff, including local links and rendered
   Markdown when documentation changes. Report each result with its command and environment, and
   identify prerequisites for blocked or unexecuted checks.

## Boundaries

Keep planning and assessment read-only. For an authorized scaffold, keep business behavior for
product increments. Preserve existing artifacts, unrelated files and project conventions. Adding
unapproved dependencies or infrastructure, creating Git history, configuring CI, or making remote
changes requires applicable authorization.

Maintain an existing build through the build workflow, and use the documentation or delivery
workflows for larger changes in those areas. A feasibility experiment is optional and investigates a
specific material unknown. When the request already authorizes the next feature and its
prerequisites are satisfied, continue in the same product foundation. Use `implement` when available
and reuse the recorded checks.
