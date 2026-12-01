# Claude Development Guide · Universal AI Development Framework

This repository adheres to the **Universal AI Development Standard** defined in [GEMINI.md](GEMINI.md) and governed by [config/project-profile.json](config/project-profile.json).

## Core Principles (Mandatory)
1. **Technical Language**: Exclusively English for code, comments, docstrings, commits, branches, and technical documentation.
2. **Multilingual Policy (7 Locales)**: User-facing text must be localized in `locales/` (`en`, `de`, `fr`, `fi`, `ru`, `ka`, `el`). English (`en`) is the mandatory default and fallback locale.
3. **Security & Privacy Standards**:
   - Zero committed secrets (never commit `.env`, only `.env.example`).
   - Containers run as unprivileged `USER` (never `root`).
   - Mandatory Row Level Security (RLS) on Postgres/Supabase tables.
   - Strict multi-jurisdiction privacy compliance (`standards/PRIVACY.md` & `config/privacy-policy.json`: Opt-In consent, `Sec-GPC: 1`, JSON DSAR export & erasure, PII log redaction, bounded TTLs).
   - Strict input sanitization and path traversal prevention.
4. **Idempotency & Resilience**: Two-Phase Intent (`IN_FLIGHT` -> `COMMITTED`) and Pre-Flight Reconciliation.

## Common Developer Commands
- Show interactive cheatsheet: `make guide` (or `python3 scripts/dev_guide.py`)
- Run project validation: `make validate` (or `python3 scripts/validate_project.py`)
- Run i18n validator: `make validate-i18n` (or `python3 scripts/validate_i18n.py`)
- Synchronize missing locale keys: `make sync-i18n` (or `python3 scripts/sync_i18n.py`)
- Run security scanner: `make security` (or `python3 scripts/security_check.py`)
- Run test suite: `make test` (or `pytest templates/telegram-rag-bot/tests`)
- Pre-commit check: `pre-commit run --all-files`

Refer to [standards/GLOBAL.md](standards/GLOBAL.md) for full architecture boundaries and Definition of Done, and [docs/DEVELOPER_MANUAL.md](docs/DEVELOPER_MANUAL.md) for operational recipes.
