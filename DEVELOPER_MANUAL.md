# Developer Playbook & Operational Manual

> **Quick Terminal Recall**: Forgot a command? Run `make guide` (or `make guide TOPIC=release`) anywhere in this repository.
> **Russian Edition**: See [DEVELOPER_MANUAL_RU.md](DEVELOPER_MANUAL_RU.md).

---

## 0. Orientation Map (What Lives Where)

| Path | Role |
| :--- | :--- |
| `GEMINI.md` / `CLAUDE.md` / `.cursorrules` | Master rules for Gemini CLI, Antigravity, Claude Code, Cursor, and Windsurf |
| `.github/copilot-instructions.md` | Workspace directives for GitHub Copilot |
| `standards/*.md` | Modular technology rules (`GLOBAL`, `PYTHON`, `TYPESCRIPT`, `DOCKER`, `N8N`, `SUPABASE`, `GIT`, `VERSIONING`) |
| `config/project-profile.json` | Active technology profiles, supported locales, and project `version` |
| `config/i18n-policy.json` | Localization contract (7 locales, default/fallback `en`) |
| `locales/` | Framework translation dictionaries (`en`, `de`, `fr`, `fi`, `ru`, `ka`, `el`) |
| `scripts/` | CLI generators, validators, security scanner, i18n sync, SemVer tools |
| `templates/` | Project blueprints (`telegram-rag-bot`, `ai-agent`, `fullstack`, `automation`) |
| `VERSION` & `CHANGELOG.md` | Authoritative SemVer `X.Y.Z` baseline and Keep-a-Changelog history |
| `Makefile` | Single-command developer orchestrator (`make help`, `make guide`) |

```mermaid
flowchart LR
    A["1. Scaffold or Analyze<br/>create_new_project.sh / /plan"] --> B["2. Code in English<br/>standards/*"]
    B --> C["3. Sync 7 Locales<br/>make sync-i18n"]
    C --> D["4. Run Quality Gates<br/>make validate & make test"]
    D --> E["5. Conventional Commit<br/>commit-msg hook"]
    E --> F["6. SemVer Release<br/>bump_version.py --auto"]
```

---

## 1. Scenario: Starting a New Project

Use `scripts/create_new_project.sh` to scaffold a clean repository with Git hooks, SemVer baseline (`0.1.0`), cross-agent adapters, and 7-locale support.

### Option A: Blank Project (Custom Profiles)
```bash
./scripts/create_new_project.sh \
  --name my_service \
  --target /path/to/my_service \
  --profiles python,docker \
  --venv
```

### Option B: Production Telegram RAG Bot Blueprint
```bash
./scripts/create_new_project.sh \
  --name clinic_bot \
  --target /path/to/clinic_bot \
  --template telegram-rag-bot \
  --venv
```

### Immediately After Scaffolding
```bash
cd /path/to/clinic_bot
source .venv/bin/activate
make validate
make test
```

> **Note on `docs/` in RAG Bot Projects**: Inside `telegram-rag-bot`, the `docs/` folder is strictly reserved for customer-facing Wiki articles indexed by ChromaDB. Developer manuals are placed in the project root (`DEVELOPER_MANUAL.md`) so the bot never leaks developer commands to end users.

---

## 2. Scenario: Daily Development Cycle (7 Phases)

1. **Analyze**: Inspect `config/project-profile.json` and relevant `standards/*.md`. Run `make test` before editing.
2. **Plan**: For non-trivial changes, run `/plan` to align architecture, edge cases, and tests before touching code.
3. **Implement**:
   - Technical language is strictly **English** (code, identifiers, comments, docstrings, commits, technical docs).
   - Never hardcode secrets or user-facing UI strings.
   - Follow Two-Phase Intent (`IN_FLIGHT` -> `COMMITTED`) and Pre-Flight Reconciliation for external mutations.
4. **Localize**: Update `locales/en/common.json`, run `make sync-i18n`, translate placeholders across all 7 languages.
5. **Validate**: Run `make validate && make test && pre-commit run --all-files`.
6. **Review & Commit**: Inspect `git diff`, then commit using English Conventional Commits (`feat:`, `fix:`, `security:`, `docs:`, `i18n:`, `refactor:`, `test:`, `chore:`).
7. **Handover (B2B)**: Ensure all 4 contours (Legal, Technical, User/Admin, Warranty/SLA) are updated when delivering to clients.

---

## 3. Scenario: Working With Translations (7 Locales)

Supported locales: `en` (**mandatory default & fallback**), `de`, `fr`, `fi`, `ru`, `ka` (`GE`), `el` (`EL`).

### Step-by-step Workflow
1. Add or edit keys in the English source of truth:
   - Framework: `locales/en/common.json`
   - RAG Bot blueprint: `templates/telegram-rag-bot/locales/en/common.json`
2. Automatically propagate missing keys to the other 6 dictionaries:
   ```bash
   make sync-i18n
   # Or preview first without writing files:
   python3 scripts/sync_i18n.py --dry-run
   ```
3. Search for `[UNTRANSLATED]` markers and replace them with natural, professional translations preserving placeholders (`{name}`, `{chunks}`, etc.).
4. Verify 100% key parity:
   ```bash
   make validate-i18n
   ```

---

## 4. Scenario: Security & Pre-Commit Quality Gates

Before every commit, `.pre-commit-config.yaml` automatically blocks unsafe changes. Never use `--no-verify`.

### What `make security` (`scripts/security_check.py`) Checks
- **Secret leaks**: Private keys (`BEGIN ... PRIVATE KEY`), GitHub/Slack/AWS/Google/OpenAI token signatures.
- **Forbidden `.env` files**: Blocks committing `.env`, `.env.local`, `.env.prod` (only `.env.example`, `.env.sample`, `.env.template`, `.env.dist` are allowed).
- **Disabled TLS**: Flags `verify=False`, `NODE_TLS_REJECT_UNAUTHORIZED=0`, `--insecure`.
- **Supabase RLS & Keys**: Blocks `service_role` in client files and requires `ENABLE ROW LEVEL SECURITY` in SQL migrations.
- **Docker Hardening**: Verifies the final stage of every `Dockerfile` specifies a non-root `USER` (never `root`).

### Manual Validation Commands
```bash
make validate    # Master gate (SemVer + i18n + security + privacy + Python syntax + n8n + SQL RLS)
make security    # Security & Dockerfile scanner only
make privacy     # Multi-jurisdiction privacy compliance check (GDPR, UK GDPR, ePrivacy, CCPA, 152-FZ)
make test        # Run all pytest suites (root + telegram-rag-bot)
pre-commit run --all-files
```

### Runtime Privacy Primitives (`telegram-rag-bot`)
- `PII_REDACT_LOGS=true` masks emails, phones, cards, IPs, and tokens in logs and admin crash alerts (`src/utils/pii_sanitizer.py`).
- `/export_data` exports user turns in portable JSON (`my_data_<user_id>.json`); `/forget` erases history; `/privacy` shows localized retention & rights.

### Payment Integration (`templates/payments/` & `standards/PAYMENTS.md`)
- Use integer minor units (`Money.amount_minor`), Two-Phase `PaymentLedger`, and raw-body `verify_hmac_sha256_signature` for Stripe, Paddle MoR, YooKassa, or Telegram Stars (`XTR`).

### Frontend & Modern Web UI (`standards/TYPESCRIPT.md`)
- Before writing HTML/CSS/client JS, query `npx -y modern-web-guidance@latest search "<query>"` so agents use native Baseline APIs (`<dialog>`, Popover, Anchor Positioning, Container Queries, `oklch()`).
- Run `make web-audit` to scan frontend code for legacy patterns.

---

## 5. Scenario: Semantic Versioning & Releases (SemVer 2.0.0)

| Bump Type | Example | When to Use | Commit Prefix |
| :--- | :--- | :--- | :--- |
| **PATCH** | `v1.2.1` | Bug fixes in scripts/bot, security patches without breaking contracts, doc/i18n typos | `fix:`, `security:`, `docs:`, `i18n:`, `refactor:`, `test:`, `chore:` |
| **MINOR** | `v1.3.0` | New blueprint in `templates/`, new standard in `standards/`, new locale, additive CLI flags | `feat:` |
| **MAJOR** | `v2.0.0` | Breaking architecture shifts, incompatible `project-profile.json` schema, breaking generator CLI changes | `<type>!:` or `BREAKING CHANGE:` footer |

### Release Commands
```bash
# 1. Check current VERSION and latest Git tag
make version

# 2. Preview automatic version bump & CHANGELOG entry from commits since last tag
make release-check

# 3. Apply automatic bump, run validate_project.py, commit & tag locally
python3 scripts/bump_version.py --auto --commit --tag

# 4. Push branch and tag (triggers .github/workflows/release.yml -> GitHub Release)
git push origin main --tags
```

Manual bump helpers are also available (`make bump-patch`, `make bump-minor`, `make bump-major`).

---

## 6. Scenario: Running & Deploying `telegram-rag-bot`

Run these commands inside `templates/telegram-rag-bot/` (or inside a scaffolded bot project):

```bash
cp .env.example .env
# Fill in BOT_TOKEN, GEMINI_API_KEY, ADMIN_CHAT_ID, ADMIN_USER_IDS

# Local run in Docker (Long Polling)
make run

# Production run behind Cloudflare Zero-Trust Tunnel (Webhook without open ports)
make up-tunnel

# Operations & Maintenance
make status    # Check container health
make logs      # Stream live logs
make lint      # Security, i18n, and project gates
make test      # Run bot unit tests
make backup    # Archive docs/, storage/, and .env
make update    # Pull updates, fix permissions, rebuild & restart on VPS
```

For full server setup, see `deploy/VPS_DEPLOYMENT_GUIDE.md` and `handover/` contours.

---

## 7. Scenario: Quick Troubleshooting

| Symptom | Root Cause | Exact Fix |
| :--- | :--- | :--- |
| Commit blocked by `conventional-commit-msg` | Commit subject missing `<type>(scope):` or contains non-ASCII text | Rewrite in English: `git commit -m "fix(scripts): handle empty file"` |
| `validate_project.py` fails on SemVer parity | `VERSION`, `config/project-profile.json["version"]`, or `CHANGELOG.md` out of sync | Align all three or use `python3 scripts/bump_version.py` |
| `validate_i18n.py` fails with missing keys | Added key to `en/common.json` without updating the other 6 locales | Run `make sync-i18n`, translate `[UNTRANSLATED]` values, re-run `make validate-i18n` |
| `security_check.py` blocks commit | Staged `.env`, secret pattern, or `Dockerfile` missing non-root `USER` | Unstage `.env` (`git reset HEAD .env`), add `USER appuser` in `Dockerfile` |
| Git hooks missing in a cloned repo | Hooks are local to `.git/hooks/` | Run `make setup` (executes `./scripts/install_hooks.sh`) |
| `pytest` fails with `ModuleNotFoundError` | Missing virtual environment or blueprint dependencies | Activate `.venv` and run `pip install -r templates/telegram-rag-bot/requirements.txt` |

---

## 8. AI Assistant & Slash Command Cheatsheet

- `/plan` -- Create a technical plan before coding any multi-file or architectural task.
- `/grill-me` -- Interactive design interview to resolve ambiguities before planning.
- `/compact` -- Summarize and free up conversation context when a session grows long.
- `/goal` -- Deep autonomous execution mode for thorough end-to-end delivery.
- `/learn` -- Persist corrected setup or workflow behavior for future sessions.
