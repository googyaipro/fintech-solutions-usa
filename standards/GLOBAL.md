# Standard: Global Engineering Philosophy & Quality Gates

## 1. Core Principles
- **One Technical Language**: English is the sole language for identifiers, code comments, docstrings, technical documentation, commits, issues, and PRs.
- **Multilingual User Experience**: Seven supported interface languages (`en`, `de`, `fr`, `fi`, `ru`, `ka`, `el`). Mandatory default and fallback is English (`en`). Georgian uses directory `ka` and UI label `GE`; Greek uses directory `el` and UI label `EL`.
- **Security & Privacy by Default**: Zero secret leaks, mandatory TLS, Row-Level Security, defense-in-depth, PII sanitization, and multi-jurisdiction privacy compliance (`standards/PRIVACY.md` / `config/privacy-policy.json`).
- **Automated Verification**: If a standard can be checked by code, it MUST be enforced via automated linters, scripts, and pre-commit hooks.
- **Resilience & Idempotency**: Workflows and state mutations adhere to Two-Phase Intent (`IN_FLIGHT` -> `COMMITTED`) and Pre-Flight Reconciliation.

## 2. Agent Autonomy Boundaries
The AI agent operates autonomously within approved task boundaries:
- **Autonomous Scope**: Writing modular code, refactoring within existing patterns, adding tests, updating translations across all 7 locales, formatting, resolving lint errors.
- **Human Approval Required**:
  - Dropping tables, altering production schemas without migration files.
  - Adding new unvetted third-party production dependencies.
  - Modifying security policies or disabling verification checks.
  - Bypassing Git pre-commit hooks (`--no-verify` is strictly prohibited).

## 3. Definition of Done (DoD)
A task is considered complete only when:
1. All changes conform to active profile standards in `standards/` (including `standards/VERSIONING.md`).
2. New user-facing strings are fully synchronized across all 7 locales in `locales/` (with `en` as default).
3. Automated validations (`validate_project.py`, `validate_i18n.py`, `security_check.py`) pass without warnings or errors, including `VERSION` and `config/project-profile.json` SemVer parity.
4. Relevant unit and integration tests are executed and pass.
5. All staged changes and commit messages pass Git `pre-commit` and `commit-msg` hooks cleanly.
6. A concise report in the conversational language is presented to the user.

## 4. Blueprint Evolution & Continuous Improvement
The framework and its blueprints are designed as **Living Standards** - production-hardened baselines that continuously evolve and absorb real-world engineering feedback without compromising reliability:
- **Living Standard Principle**: A blueprint represents the verified best practice at a given milestone. It is open to iterative enhancement, modernization of dependencies, improved models, and architectural optimizations.
- **Backward Compatibility**: Existing templates and generator pipelines (`scripts/create_new_project.sh`) must maintain predictable behavior. Breaking modifications require `MAJOR` version increments per `standards/VERSIONING.md`.
- **Regression Protection**: Any refinement to blueprints must pass the full verification matrix (validation scripts, test suites across active profiles, and pre-commit hooks).
- **Strict SemVer Anchoring**: Milestones are strictly versioned via `VERSION`, `CHANGELOG.md`, `config/project-profile.json`, and semantic Git tags (`vX.Y.Z`), governed by `standards/VERSIONING.md`.
