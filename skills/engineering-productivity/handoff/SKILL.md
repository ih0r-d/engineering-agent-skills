---
name: handoff
description: Prepare or review engineering handoffs using verified repository state, completed work, decisions, checks, risks, and next actions. Use for transferring ownership or resuming interrupted technical work.
---

# Handoff

## Workflow

1. Identify the recipient, purpose, and handoff scope. Verify the exact repository revision and
   working-tree state when available.
2. Summarize completed work and decisions with evidence. Point to the current governing
   requirements, constraints and affected contracts.
3. Record the command and actual outcome for each executed check. Distinguish passed, failed,
   skipped and unexecuted checks. Load the reference for incomplete or risky work.
4. Identify unfinished work, blockers, prerequisites, and a safe next action. Preserve unrelated
   changes and highlight partial operations.
5. Check that the recipient can locate evidence and resume without relying on unstated context.

For work with local tickets, record completed and blocked ticket IDs, verification evidence and the
next actionable owner or step. Read an existing workspace first and update its handoff artifact only
when authorized.

## Reference Selection

| Reference                                            | Load when                                            |
| ---------------------------------------------------- | ---------------------------------------------------- |
| [Detailed guidance](references/handoff-checklist.md) | Task-specific decisions require additional guidance. |

When transferring ownership or resuming interrupted work, use
[the compact handoff template](assets/handoff-template.md) and include only relevant evidence.

## Constraints

- Do not invent completion, test outcomes, approvals, or commit hashes.
- Do not disclose credentials, private logs, or sensitive data.
- Do not commit, push, deploy, or modify implementation merely to prepare a handoff.
- Avoid copying full logs or unrelated history; cite relevant evidence and summarize.

## Expected Output

Return current state, completed changes, decisions, verification, remaining risks, blockers, and
next actions.
