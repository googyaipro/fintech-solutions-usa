# Standard: Strict Semantic Versioning (SemVer 2.0.0)

## 1. Versioning Specification
This framework and all repositories scaffolded from it adhere strictly to **Semantic Versioning 2.0.0** (`MAJOR.MINOR.PATCH`).

### Authoritative Sources of Truth
1. `VERSION` (root plain-text file containing `X.Y.Z`)
2. `config/project-profile.json` (`"version": "X.Y.Z"`)
3. `CHANGELOG.md` (must include a matching `## [X.Y.Z]` release entry)
4. Annotated Git tags prefixed with `v` (e.g., `v1.2.0`)

`scripts/validate_project.py` enforces strict parity between `VERSION`, `config/project-profile.json`, and `CHANGELOG.md`.

---

## 2. Increment Classification Matrix

| Level | Pattern | Triggering Changes | Commit Types |
| :--- | :--- | :--- | :--- |
| **PATCH** | `x.y.Z` (e.g. `v1.1.1`) | Bug fixes in validation/automation scripts, security patches without breaking contracts, typos in docs or i18n dictionaries, CI/test updates. | `fix:`, `security:`, `docs:`, `i18n:`, `refactor:`, `test:`, `chore:` |
| **MINOR** | `x.Y.0` (e.g. `v1.2.0`) | New template blueprint in `templates/`, new technology profile in `standards/`, new interface locale in `locales/`, additive non-breaking CLI flags or optional config fields. | `feat:` |
| **MAJOR** | `X.0.0` (e.g. `v2.0.0`) | Breaking architectural redesign, incompatible schema changes in `config/project-profile.json` or `config/i18n-policy.json`, removal/renaming of CLI flags or contracts in `scripts/create_new_project.sh`. | `<type>!:` or `BREAKING CHANGE:` footer |

### Blueprint & Downstream Tracking
- Projects generated via `scripts/create_new_project.sh` initialize at `0.1.0` (`VERSION` and `config/project-profile.json`) and record `"frameworkVersion"` to identify the exact blueprint baseline used during scaffolding.

---

## 3. Automated Commit & Release Workflow

1. **Commit Enforcement**:
   Every commit message is validated locally by the `commit-msg` hook (`scripts/check_commit_msg.py`) against Conventional Commits.
2. **Release Preview**:
   ```bash
   make release-check
   # Runs: python3 scripts/bump_version.py --auto --dry-run
   ```
3. **Executing a Release Bump**:
   ```bash
   # Preview or apply a bump locally:
   python3 scripts/bump_version.py --auto

   # Apply bump, run validation gate, create release commit and annotated Git tag:
   python3 scripts/bump_version.py --auto --commit --tag
   ```
4. **Publishing**:
   Pushing a `vX.Y.Z` tag triggers `.github/workflows/release.yml`, which verifies tag-to-`VERSION` parity, executes all tests and quality gates, and publishes the GitHub Release from `CHANGELOG.md`.
