---
name: prototype
description: Run a bounded technical feasibility experiment when an unresolved capability could materially change a product or architecture decision. Use for a targeted spike, proof of concept, or platform compatibility probe with a measurable stopping condition.
---

# Prototype

1. Identify the decision, the material uncertainty, and the consequence of getting it wrong. Read
   the relevant product constraints, accepted decisions, and existing evidence. If current evidence
   or an ordinary feature check can answer the question, use it and proceed with the approved work.
2. State a testable hypothesis, success and failure thresholds, required environment and inputs, and
   when to stop or revisit the decision. Use the cheapest credible evidence, such as an
   authoritative platform guarantee, a focused compatibility probe, or a representative measurement.
3. Prefer a scoped check in the intended product foundation when it already exists and the check can
   run safely. Isolate the experiment when uncertain dependencies, platform permissions, or side
   effects warrant it. Use the smallest test harness and synthetic data. Reuse existing interfaces,
   fixtures and configuration where safe.
4. Run only authorized experiments. Check declared prerequisites and available runtimes. Bound
   environment discovery to locations relevant to the experiment. Record the platform, dependency
   versions, source revision and local changes, reproduction commands, actual exit codes,
   observations, and limitations. Stop once the threshold is met or the bounded attempt is
   exhausted.
5. State what the evidence supports, what would trigger reassessment, and what remains unverified.
   Report unavailable environments and checks by platform. Keep feasibility evidence separate from
   product acceptance and endurance validation, which require their own criteria and evidence.

## Boundaries

Feasibility advice or experiment planning can stay read-only. The user must authorize experiment
edits and any consequential side effects. Keep experiment code out of shipped paths. Record reusable
configuration, fixtures, or code for review. Integrating experimental code into production requires
explicit approval and the applicable production checks.

Architecture design owns the decision, planning owns delivery order, product bootstrapping
establishes the runnable foundation, implementation delivers the feature, and testing verifies
product behavior. A feasibility result feeds the relevant decision or authorized increment directly.
A new prototype is warranted only by a material unknown the existing evidence cannot resolve.
