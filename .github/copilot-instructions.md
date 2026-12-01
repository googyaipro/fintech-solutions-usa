# GitHub Copilot Instructions · Universal AI Development Standard

When assisting in this repository or projects scaffolded from it:

## 1. Language Policies
- **Technical Development**: Write code, type definitions, inline comments, docstrings, commit messages, and documentation exclusively in **English**.
- **User Interface Localization**: Support 7 synchronized interface languages: English (`en` - Default), German (`de`), French (`fr`), Finnish (`fi`), Russian (`ru`), Georgian (`ka`), and Greek (`el`).
- Never embed hardcoded user-visible text; always reference centralized i18n keys via `t("...")`.

## 2. Security Invariants
- Do NOT output or hardcode credentials, private keys, or API tokens.
- Never commit actual `.env` files; only `.env.example` templates.
- Ensure Dockerfiles specify a non-root `USER` directive in the final runtime stage.
- Enforce `ENABLE ROW LEVEL SECURITY` on all database tables in SQL migrations.

## 3. Quality & Verification
- Verify changes with project validation tools:
  - `python3 scripts/validate_project.py`
  - `python3 scripts/validate_i18n.py`
  - `python3 scripts/sync_i18n.py`
  - `python3 scripts/security_check.py`
