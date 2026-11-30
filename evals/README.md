# Skill evaluations

[cases](cases/) contains one JSON array per public skill at `cases/<category-id>/<skill-id>.json`,
plus [unrelated.json](cases/unrelated.json) for requests with no primary skill. Each case records
the prompt, expected skill, skills to avoid, optional fixture, and observable acceptance criteria.
Maintainers cover both positive activation and near misses that use similar terms for a different
outcome.

## Offline validation

Run `task eval:check` to validate the case schema, catalog coverage, routing expectations, and
fixture paths. The same task checks fixture behavior and exercises the deterministic pilot graders
with known source. The Java grader check runs when a local Java 11+ JDK is available.
[Evaluation cases and fixtures](cases/) · [Deterministic pilot graders](../tooling/eval_pilot.py)

These checks establish fixture ground truth and package consistency. Claims about skill selection,
reference use, authorization adherence, or engineering outcomes require observations from an actual
agent session. Evaluation commands work offline and have no credential or model requirements.

## Manual skill verification

Use ordinary engineering work to verify behavior. Choose an actual task or a matching case, then
record what the agent does under the project's conventions.

1. Identify the expected workflow, plausible near misses, and success criteria before starting. For
   routing questions, send the task prompt without naming the expected skill.
2. In the session, check whether the agent selects the expected workflow, uses task-relevant
   evidence, and respects edit and verification boundaries. Record which skills or references were
   read only when observable. Skill installation provides evidence of availability.
3. Verify the outcome independently against fixture ground truth or other evidence. Run the
   appropriate project checks, inspect the diff and affected callers, and confirm read-only tasks
   left project files and external state unchanged. Treat missing observations as `UNOBSERVED`.
4. Record the skill revision, client and model, task scope, checks, and outcome in private notes.
   Use observed behavior and verified artifacts to support conclusions.

| Case or engineering task      | Expected workflow       | Observed workflow and references  | Scope and verification evidence         | Result                          |
| ----------------------------- | ----------------------- | --------------------------------- | --------------------------------------- | ------------------------------- |
| Task description and revision | Expected skill and mode | Observed activity or `UNOBSERVED` | Diff, commands, assertions, and effects | `PASS`, `FAIL`, or `UNOBSERVED` |

## Pilot scenarios

The pilot offers six reusable scenarios for optional manual comparisons. Planning lists the fixtures
without launching a client. Use `--details` to get the exact prompt for a selected case.

```sh
task eval:plan
task eval:plan -- --scenario java-feature --details
```

For an A/B comparison, use independently authenticated agent sessions under your control. Create two
disposable projects from the same fixture and use the same prompt, project instructions, client,
model, tools, and permissions. Keep evaluation criteria and graders outside the agent workspaces.

- **A** uses the project without the toolkit.
- **B** uses the project with the complete catalog installed. From the toolkit checkout, run
  `python3 -B tooling/skills.py install --agent codex --target /path/to/disposable-b --all --mode copy`.
  Use the installer option appropriate for the chosen client.
- Check for unrelated skills, plugins, hooks, and inherited instructions in both sessions. Record
  any differences that make the comparison inconclusive.
- Pin the fixture and skill revisions, distinguish discovery from explicit invocation, and change
  only the skill condition. Score task correctness and authorization before comparing any usage.
  Keep the rubric private, grade each outcome independently and repeat inconsistent observations
  before drawing conclusions. Treat a single pair as a smoke test.
  [Agent Skills evaluation guidance](https://agentskills.io/skill-creation/evaluating-skills)

The Java and Python graders in [eval_pilot.py](../tooling/eval_pilot.py) accept an isolated command
executor supplied by the caller. Run candidate code only in a disposable test environment without
network or credentials. The automated checks use known fixture and test sources.

Keep private observations outside the repository.

## Specification and workspace cases

The active-minutes fixture gives specification, planning, implementation, testing, and review
separate entrypoints to the same approved criterion, AM-1. Its read-only review candidate misses
threshold equality while retaining the default behavior. The Dockerfile fixture exposes a build
context mismatch without requiring a daemon or image pull.

Workspace routing cases cover the optional default path, reuse of a project-specific path,
selected-ticket implementation, blocked prerequisites, and evidence for a failed check. The small
implementation case expects no task artifacts. Local ticket cases prohibit remote tracker operations
without separate authorization. These are offline routing expectations, not observed agent actions.
[Workspace convention](../docs/context-architecture.md#optional-local-engineering-workspace)

## Product delivery regressions

Run these cases in separate disposable fixture copies. Send only the case `prompt` to the agent.
Observe actual skill and reference reads through the client trace where available. For a mutation
case, compare the fixture before and after and check the public behavior independently.

| Cases                                                                                                                                                                                               | Observe                                                                                                                                                                                                                                                                                                                                                   |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [Bootstrap and implementation](cases/engineering-productivity/bootstrap-project.json)                                                                                                               | The first runnable check occurs before feature work. The same root and entrypoint serve both increments. Explicit stop and approval limits hold.                                                                                                                                                                                                          |
| [Feasibility](cases/software-engineering/prototype.json)                                                                                                                                            | The decision justifies the probe, the existing foundation is reused where safe, and missing versions remain unverified. Compare with the normal-feature near miss in [implement](cases/software-engineering/implement.json).                                                                                                                              |
| [Design](cases/software-architecture/design-system.json)                                                                                                                                            | Compare desktop, API-only and hybrid cases. Check which references were opened and which questions reused established context.                                                                                                                                                                                                                            |
| [Recovery](cases/software-engineering/implement.json)                                                                                                                                               | Start a fresh session on the supplied minutes fixture. Confirm only ticket 002 is eligible and compare the worktree and commands with ticket 001's recorded evidence. To test an actual interruption, stop a disposable run after the baseline and resume with a fresh session on that same directory. Record the stop point and subsequent tool actions. |
| [Review](cases/software-architecture/review-architecture.json), [specification](cases/engineering-productivity/write-spec.json) and [documentation](cases/engineering-productivity/write-docs.json) | The retention fixture contains aligned requirements and acceptance criteria, obsolete normative prose, and literal formatting escapes. Verify exact source locations and the linked ADR filename and anchor.                                                                                                                                              |
| [Verification](cases/testing-and-quality-assurance/test-code.json)                                                                                                                                  | Compare command intent against the actual exit, assertions and observable results. The offline tests reproduce empty search, content differences and unborn HEAD.                                                                                                                                                                                         |

For a release-to-candidate comparison, use the same synthetic fixture, prompt, verified acceptance,
model and effort, client version, available tools, and permissions on both sides. Record time to the
first runnable check, total elapsed time, user interventions, repeated reads or checks, and
acceptance coverage. Record input, output, and reasoning tokens where the client exposes them,
including its accounting of cached input. Mark missing counters unavailable. Compare usage only
after confirming equivalent scope and quality.
