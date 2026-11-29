# Choosing a minimal Java fix

- Compare the reason two fragments change together. If two invoice paths calculate the same legally
  mandated rounding rule and have drifted, capture that rule in one existing domain location and add
  parity coverage. If two independent input boundaries each reject blank strings, keep explicit
  checks unless their ownership and future changes genuinely coincide. CPD detects similar tokens
  and cannot establish shared policy.
- Preserve useful cohesion. A sequential parser with a clear outcome can remain a single method.
  Extract when the resulting boundary names an independently testable rule, establishes resource
  ownership or removes demonstrated duplication. Avoid a public helper for one package-private
  caller.
- Prefer the smallest effective fix for unused assignments, misleading names and excessive
  visibility. Preserve required initialization effects, reflective usages and public consumers. Ask
  what new tests gain from a proposed interface, factory or wrapper before introducing it.
