# Task Decomposition Checklist

| Concern      | Check                                                   |
| ------------ | ------------------------------------------------------- |
| Slice        | One coherent outcome with a clear boundary.             |
| Acceptance   | Observable completion and relevant failure conditions.  |
| Dependencies | Explicit prerequisites and integration points.          |
| Risk         | Isolate uncertainty into discovery work when necessary. |
| Coverage     | Trace all items back to the approved objective.         |

## Gotchas

- Separate frontend and backend tasks may hide an untested integration boundary.
- Do not treat uncertain estimates as commitments.
- Parallel work can still conflict on shared contracts or migrations.
- Avoid duplicating acceptance criteria without identifying the integration owner.

## Local ticket files

- Reuse the selected workspace after checking its parent task and existing tickets. Qualify raw
  issue IDs with stable tracker-instance and project aliases when needed to prevent collisions.
  Resolve each destination within the authorized root, including symlinks. Reject traversal, unsafe
  names, and unrelated existing files.
- Use `tickets/001-<task-slug>.md` or the project's naming convention. Allocate new IDs without
  renumbering existing work. Preserve authoritative specifications by reference.
- Compare prerequisite IDs between ticket files and the plan or graph. Verify each gate belongs to
  the outcome it protects, each ID resolves, and the resulting order is acyclic. Identify parallel
  work only when scopes and verification boundaries are independent.
- Record a ticket as `verified` only when observed evidence meets its acceptance criteria. Preserve
  existing status unless authorized to update it. Avoid storing secrets or deleting artifacts.
