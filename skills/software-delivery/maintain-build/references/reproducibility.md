# Build reproducibility and cache correctness

Load when results differ across machines, builds are unexpectedly skipped or repeated, or caching is
being introduced.

- Define the artifact and inputs first: source files, generated sources, toolchain, environment,
  dependency graph, locale/time zone, network-fetched data, and relevant system properties.
- A cache key is correct only when it represents every input that can change output. Missing inputs
  create stale results; unstable timestamps, absolute paths, or undeclared environment create misses
  or non-reproducible artifacts.
- Follow the actual producer-consumer dependencies. Check for undeclared or overlapping outputs and
  establish path independence before sharing caches across workspaces.
- Compare a clean build, unchanged rerun, and one-input-change rerun. Inspect resulting artifacts or
  public behavior, not only task selection or log messages.
- Avoid cache configuration changes that affect unrelated builds. Establish correctness with caches
  disabled or empty before measuring cache benefits.
