# Changelog

<!-- release-preparation-v1 {"baselines":{"analyze-incident/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","analyze-performance/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","clarify-requirements/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","debug/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","deploy/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","design-system/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","handoff/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","implement/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","maintain-build/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","maintain-containers/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","manage-ci-cd/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","manage-git/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","plan-work/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","refactor-code/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","release-software/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","review-architecture/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","review-code/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","review-security/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","test-code/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","write-docs/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f","write-spec/v0.1.0":"d0862b67c150ace89687ff1d1cde65f0defcdf0f"},"source":"ffee91594bcf84cb1c1b5a0767f162e16120f2d8","versions":{"toolkit":"0.1.1"}} -->

## v0.1.1

### Documentation

- simplify project badges (`17c242c6b3`)

### Features

- introduce incremental workflows and improve developer experience (`b8248f5502`)
- record workflow outcomes and efficiency (`58030c3c7c`)

### Fixes

- reuse CI results for the exact source revision (`adb4ece3cd`)
- accept verified legacy preparation branches (`ffee91594b`)

### Refactoring

- unify versioning and simplify publication (`1f265213cd`)

## v0.1.0

Prepared candidate. Verify publication on GitHub.

Initial release for this target.

### CI

- validate skills and installation workflows (`c9e4046436`)
- strengthen skill validation and engineering standards (`a6acbf5685`)
- add Task checks and move scripts to .scripts (`4e117ae423`)
- align local and hosted validation coverage (`066e32e160`)
- integrate Gitleaks secret scanning (`4140703f96`)

### Documentation

- align Codex and Claude instructions (`a19a2379ac`)
- update README.md (`d5dee68f20`)
- fix broken README section links (`abc8b2da61`)
- update script paths and local CI instructions (`b9bca830c0`)
- document repository architecture and contribution standards (`936ad8788e`)
- establish skill authoring conventions (`98e920f4d7`)
- establish context engineering architecture (`0184e4bc01`)
- establish skill authoring standard v2 (`0f32205ed2`)
- record technical and lifecycle coverage (`e20520ba58`)
- document portable skill resources and hook boundaries (`6a87a7bcca`)
- redesign README and generate skill catalog (`e5de30a25e`)
- clarify repository ownership and upgrade guidance (`14ddaeaa62`)
- simplify the product landing page and installer guide (`861f3ca1da`)
- document toolkit and independent skill releases (`0846212d61`)
- document artifact checks and local CI boundaries (`941aba31d9`)
- document release approvals and artifact provenance (`21a07f2fee`)
- assess originality and initial release readiness (`c0fa39e71a`)
- preserve sources and explain evaluation fixtures (`c14aa0c559`)
- record pre-release remediation (`6dd35e64b7`)

### Features

- improve engineering quality workflows (`fba3a2ab17`)
- index skills by engineering category (`cd9221d840`)
- add code-review skill (`1a216f673a`)
- add refactoring skill (`00602151b8`)
- add system-design skill (`df0ad3b00a`)
- add architecture-review skill (`041d39b3c8`)
- add api-design skill (`32311fd570`)
- add architecture-decision skill (`b62a446e99`)
- add bug-investigation skill (`a4b1067885`)
- add bug-fixing skill (`6be1de9840`)
- add root-cause-analysis skill (`836e7b3fc2`)
- add performance-analysis skill (`471ef86a82`)
- add incident-analysis skill (`37da9f5ae6`)
- add test-strategy skill (`878bff67cd`)
- add unit-testing skill (`9c3f94e8b7`)
- add integration-testing skill (`c3cb453712`)
- add security-review skill (`2245f57bed`)
- add ci-cd skill (`8a7745dfdf`)
- add git-workflow skill (`f2bb7e973f`)
- add deployment skill (`f122d90c86`)
- add dependency-management skill (`8aeae5f568`)
- add requirements-analysis skill (`097763ad3f`)
- add implementation-planning skill (`a7009b7099`)
- add task-decomposition skill (`8a4d014d32`)
- add engineering-handoff skill (`fc2b1ae7d3`)
- add skill-authoring skill (`86a1aaf63d`)
- add skill-evaluation skill (`81074953a9`)
- add prompt-engineering skill (`a153bc832c`)
- add context-engineering skill (`b7bbf11f0f`)
- add token-optimization skill (`a4d404c100`)
- strengthen release and deployment workflows (`f305a2605a`)
- expand core language and build references (`d273fbf6c1`)
- expand testing framework guidance (`a345c3219c`)
- strengthen reliability architecture and security (`0de94d9869`)
- add portable commit message validation (`8c30027845`)
- add reusable engineering templates (`dcaba4d677`)
- **BREAKING:** consolidate v2 engineering workflows (`4519424c5a`) — Retired skill IDs move to workflow packages. Uninstall replaced IDs before upgrading and use the migration map in SCOPE.md.
- add native Codex behavioral pilot (`d5dcaef925`)
- support isolated ChatGPT sign-in (`dee541dee0`)
- report the newest completed local batch (`e5b553f53a`)
- introduce independent skill version metadata (`90244b089f`)
- add deterministic version and release checks (`3d2915ef0f`)
- build and verify committed skill artifacts (`2027223829`)
- prepare and gate verified GitHub releases (`ff15bb78f1`)
- automate release tag preparation (`d4abef9dcd`)
- integrate git-cliff changelog generation (`0e43e906b6`)
- add safe tag inspection and deletion (`e1e1d32bac`)
- strengthen specification-driven verification (`8d890426ba`)
- support local engineering workspaces and ticket decomposition (`3b5f34cf59`)
- automate release preparation and publication workflow (`5b437242f5`)

### Fixes

- harden multi-agent skill installation (`910c8df421`)
- correct zizmor collection argument (`21403f285f`)
- enforce Dependabot update cooldown (`76c05da40f`)
- restore legacy script entrypoints (`663eaa8345`)
- align with agent skills specification (`48a8d2ab56`)
- ensure standalone resource portability (`caed3580fe`)
- check YAML moves before staging (`75be6b85a6`)
- keep legacy symlink previews read-only (`ad56ed3090`)
- **BREAKING:** align v2 with the approved catalog (`64c785c118`) — Skill identifiers and workflow ownership now follow the approved v2 catalog. Use the migration map to replace retired installations.
- make draft publication recoverable (`d496d62c6d`)
- handle incomplete HTTP responses safely (`6f3ac0ac0d`)
- correct version-sensitive technical guidance (`0c7a54896e`)
- guard every local tag against symbolic refs (`d259281381`)
- align CI cache and commit message tests (`c7545c088b`)
- isolate release preparation from CI environment (`518aa302c9`)

### Maintenance

- initial skills (`dd458c5581`)
- ignore Python cache artifacts (`73889b17bd`)
- update repository references after rename (`81b7c5b72d`)
- format Markdown with Prettier (`7461c968a3`)

### Refactoring

- improve software engineering skill structure (`82e59b7f34`)
- improve software delivery skill structure (`d068560416`)
- improve documentation skill structure (`9ff4eea6ef`)
- align skill template with authoring standard (`37ae788e0a`)
- improve skill-authoring workflow (`a5e3de02e0`)
- modularize evaluation cases by skill (`74bb1c9ba7`)
- expand language diagnostics references (`dd1a9f51d5`)
- improve build and container references (`ec0c714cf5`)
- expand Java framework and thread guidance (`328c87ff06`)
- organize skills and evals by category (`412a56b271`)
- deepen Java persistence and type guidance (`82368f9f07`)
- document GraalVM native image boundaries (`26a98cc51b`)
- keep evaluation tooling offline (`ac6522de66`)
- consolidate repository maintenance commands (`ddd2d33008`)
- focus catalog on software engineering workflows (`8740c4ae34`)
- consolidate redundant engineering references (`69a5fd8c41`)
- decouple tag management from GitHub API (`8541a767da`)

### Tests

- cover language-specific failure boundaries (`1eb41d02c6`)
- cover release and deployment failure scenarios (`e88dedb842`)
- cover framework and shell boundaries (`91f5fa029a`)
- cover testing framework failure modes (`e1ea52e405`)
- cover reliability and security decisions (`e245b9f865`)
- cover lifecycle recovery scenarios (`f48e84e004`)
