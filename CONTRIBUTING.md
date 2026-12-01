# Contributing to Universal AI Development Framework

Thank you for contributing to the Universal AI Development Framework!

## Contribution Guidelines

1. **Language Policy**:
   - All code, commit messages, and documentation must be written in English.
2. **Quality Gates**:
   - All contributions must pass pre-commit hooks and CI workflows.
   - Run `python3 scripts/validate_project.py` prior to creating a Pull Request.
3. **Adding New Profiles**:
   - Add new technology standards under `standards/<TECH>.md`.
   - Update `config/project-profile.json` and `scripts/validate_project.py` to support the new profile.
4. **Localization Consistency**:
   - If user-facing strings are added or modified, update all 7 dictionaries (`en`, `de`, `fr`, `fi`, `ru`, `ka`, `el`) with `en` as default.
   - Run `python3 scripts/validate_i18n.py` (or `make sync-i18n`) to verify key parity.
5. **Semantic Versioning (SemVer 2.0.0)**:
   - Follow Conventional Commits (`fix:` -> PATCH, `feat:` -> MINOR, `BREAKING CHANGE:` / `!:` -> MAJOR) as defined in `standards/VERSIONING.md`.
   - Use `make release-check` or `python3 scripts/bump_version.py` when cutting releases.
