# Standard: Version Control & Git Discipline

## 1. Branching Strategy
- **Protected Trunk**: The default branch (`main`) is protected. Direct commits are restricted.
- **Branch Naming**:
  - `feat/<scope>-<description>` (e.g. `feat/auth-session-refresh`)
  - `fix/<scope>-<description>` (e.g. `fix/i18n-georgian-locale-key`)
  - `refactor/<scope>-<description>`
  - `sec/<scope>-<description>`
  - `docs/<scope>-<description>`

## 2. Commit Message Standard
Commit messages MUST follow the Conventional Commits specification in English and are enforced by the `commit-msg` hook (`scripts/check_commit_msg.py`):
```text
<type>(<scope>)[!]: <short imperative description>

[optional body explaining context, why this change was made]

[optional footer(s) e.g. BREAKING CHANGE: <migration notes>, Closes #123]
```

### Allowed Types & SemVer Mapping
- `feat`: A new user-facing feature, blueprint, profile, or locale (`MINOR` bump).
- `fix`: A bug fix (`PATCH` bump).
- `refactor`: Code change that neither fixes a bug nor adds a feature (`PATCH` bump).
- `security`: Security patches, permission hardening, vulnerability remediation (`PATCH` bump).
- `docs`: Documentation updates only (`PATCH` bump).
- `test`: Adding or modifying tests (`PATCH` bump).
- `chore`: Build tooling, dependency bumps, configuration updates, releases (`PATCH` bump).
- `i18n`: Translation dictionaries or localization framework adjustments (`PATCH` bump).
- `build` / `ci`: Build system or CI/CD pipeline changes (`PATCH` bump).

Add `!` before `:` (e.g. `feat(generator)!: ...`) or a `BREAKING CHANGE:` footer to trigger a `MAJOR` version bump. See `standards/VERSIONING.md` for full SemVer rules.

## 3. Strict Pre-Commit Gate Policy
- All commits and commit messages are verified locally by `.pre-commit-config.yaml` (`pre-commit` and `commit-msg` stages).
- The flag `--no-verify` is strictly banned in all agent operations.
- If a pre-commit check fails, inspect the diagnostic output, fix the underlying defect, and re-run.

## 4. Pull Request Checklist
Before opening or merging a PR:
1. All local pre-commit hooks passed.
2. Translation files across all 7 locales are consistent (English `en` as default).
3. Tests executed and passed.
4. Clean diff without leftover debug logs, credentials, or temporary files.
