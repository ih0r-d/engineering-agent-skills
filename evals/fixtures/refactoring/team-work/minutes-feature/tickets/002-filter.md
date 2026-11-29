# Implement the active-minutes filter

- **Local ticket ID:** 002
- **Parent task ID:** local-minutes-feature
- **Status:** pending
- **Dependency:** 001
- **Requirement:** AM-1 in [minutes-spec.md](../../../minutes-spec.md)
- **Scope:** change only `total_active_minutes` in `summary.py`.
- **Out of scope:** edits to baseline tests or the companion callable.
- **Acceptance and verification:** AM-1 with threshold equality, omission, and invalid active input.
