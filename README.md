# 🇺🇸 FinTech Solutions USA: Autonomous US Financial Analytics & AI CFO Audit Platform

**Language:** **English (Default)** | [Русский](README_RU.md) | [עברית](README_HE.md)

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-REST_%26_SPA-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React 19 + TS](https://img.shields.io/badge/React_19-TypeScript_%2B_Vite-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev)
[![Google Gemini](https://img.shields.io/badge/Google_Gemini-4_Neon-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev)
[![Telegram Bot](https://img.shields.io/badge/Telegram-aiogram_3.x-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://telegram.org)
[![Security: Zero-Trust](https://img.shields.io/badge/Security-Zero--Trust_Hardened-success?style=for-the-badge)](https://github.com/googyaipro)

An autonomous, standalone enterprise platform for **US GAAP** management accounting (`P&L`), **US Federal & State tax entity optimization** (**LLC Schedule C** vs **S-Corp Form 1120-S** vs **C-Corp Form 1120** across `DE`, `WY`, `TX`, `CA`, `NY`), **South Dakota v. Wayfair** Economic Nexus sales-tax monitoring, **IRS Form 1099-NEC / FinCEN CTR** risk detection, and executive CPA/CFO auditing powered by **Google Gemini 4 Neon** (`google-genai >= 3.6.0`).

Featuring a trilingual **EN (default) / RU / HE (full RTL)** React 19 interface with a custom brand emblem, engineered under **Zero-Trust**, **Defense-in-Depth**, **US CCPA/CPRA**, **GLBA**, and **GDPR** principles, and packaged for Docker or **Cloudflare Tunnel** (`https://your-domain.example.com`).

---

## 1. 💼 Core Capabilities (US Legislation)

* ⚖️ **US Entity Tax Simulator (`IRC § 11`, `§ 199A`, `§ 164(f)`, `§ 1401`)**: Exact `decimal.Decimal` (`ROUND_HALF_UP`) comparison across 5 US states (`DE`, `WY`, `TX`, `CA`, `NY`):
  * **Single-Member LLC (Schedule C)**: 15.3% Self-Employment Tax (capped at Social Security wage base), 50% SE deduction (`IRC § 164(f)`), 20% QBI deduction (`IRC § 199A`), plus Federal & State personal income tax.
  * **S-Corp (Form 1120-S)**: Interactive **W-2 Reasonable Salary (25%–70%)** split vs FICA-free distributions + 20% QBI (`IRC § 199A`).
  * **C-Corp (Form 1120)**: Flat **21%** Federal corporate rate (`IRC § 11`) + State corporate tax (`DE 8.7%`, `CA 8.84%`, `NY 6.5%`, `TX 0%`, `WY 0%`).
* 🛡️ **Wayfair Economic Nexus Monitor (`$100,000/yr`)**: Predictive annualized gross sales monitoring against the `$100K` state sales-tax registration threshold (`SAFE` / `WARNING` / `CRITICAL`) with 7.25% benchmark sales tax estimation.
* 🏦 **OFX / QFX / QBO & US Bank CSV Ingestion**: Native parser for Open Financial Exchange (`OFX 1.x SGML` & `2.x XML`, QuickBooks `.qbo`, Quicken `.qfx`), Mercury/Chase/Stripe CSV exports, and JSON batches with **Two-Phase Intent Idempotency** and **Dead-Letter Queue (DLQ)**.
* 💱 **Live USD FX & Fed Funds Rate**: Real-time USD FX sync via Frankfurter/ECB (`https://api.frankfurter.dev/v1/latest`) (`EUR`, `GBP`, `CAD`, `CNY`, `MXN`, `USDT`) with SQLite Stale-While-Revalidate cache and Zero-Stub outage reporting.
* 🌐 **Trilingual Dashboard (EN / RU / HE RTL) & Exports**: Instant switching between English, Russian, and Hebrew (`dir="rtl"`), A4 PDF (`pdfmake`), formula-safe `.xlsx`, and Telegram PNG P&L briefings.

---

## 2. 🛡️ Value from an Information Security (InfoSec / AppSec) Perspective

FinTech platforms process high-value financial ledgers, PII, and banking credentials. **FinTech Solutions USA** is architected with **Security-by-Design** and **Zero-Trust** controls across every tier:

* 🔐 **Zero-Trust Authentication & Brute-Force Protection**: Constant-time (`hmac.compare_digest`) API key verification (`X-FinTech-API-Key`) for M2M webhooks, HMAC-SHA256 signed `HttpOnly`, `SameSite=Lax`, `Secure` (over HTTPS) session cookies for the UI, and per-client-IP (`CF-Connecting-IP` / `X-Forwarded-For`) `429` rate limiting.
* 🧱 **Ingestion Hardening, Decimal Safety & Financial Integrity**: Enforces a `5 MB` chunked stream cap (`HTTP 413`), `10,000`-record batch ceiling, strict `.ofx/.qfx/.qbo/.csv/.json` extension allowlisting, NUL-byte rejection (`HTTP 400`), `sanitize_filename` path-traversal defense, prototype-pollution key filtering (`__proto__`, `constructor`, `prototype`), and bounded finite `Decimal` parsing that quarantines `NaN`/`Infinity`/exponent-bombs into a SQLite **Dead-Letter Queue (DLQ)** alongside atomic **Two-Phase Intent Idempotency** (`IN_FLIGHT` -> `COMMITTED`).
* 🧠 **AI Prompt Injection & Client-Side Anti-Injection Defenses**: Untrusted bank memos are wrapped in `<untrusted_financial_telemetry>` delimiters and stripped via `defang_prompt_injection` before reaching Gemini 4 Neon. Browser Markdown renders exclusively through Sanitizer API / `DOMPurify` under strict `Content-Security-Policy` (`script-src 'self'`, `object-src 'none'`, `frame-ancestors 'none'`, `Reporting-Endpoints`), and Excel `.xlsx` exports sanitize leading `=`, `+`, `-`, `@`, `\t`, `\r` cells against **DDE / Formula Injection**.
* 🚨 **FinCEN BSA/CTR & IRS AML/Tax Risk Radar**: Automated detection of **FinCEN BSA / CTR** cash/ATM structuring patterns (`$9,000–$10,000+`), **IRS Form 1099-NEC / W-9** contractor compliance (`>= $600`), suspicious duplicate charges, and large wire anomalies (`> $50,000`).
* 🛡️ **Multi-Jurisdiction Privacy & Unprivileged Container Hardening**: Automatically honors **Global Privacy Control (`Sec-GPC: 1`)** under **US CCPA/CPRA**, **GLBA**, and **GDPR** with one-click DSAR JSON export (`/api/v1/privacy/export`), hard erasure (`/api/v1/privacy/me`), automatic `PIIRedactingFilter` log masking, and a minimal non-root (`USER appuser`) multi-stage Docker runtime with zero baked secrets.

---

## 3. 🛠 Quick Start

### Option A: Run Prebuilt Container from Docker Hub (`igninum/fintech-solutions-usa`)

No local Python, Node.js, or build tools are required.

#### 1. Direct `docker run`
Generate 64-character hex secrets for `FINTECH_API_KEY` and `AUTH_SESSION_SECRET` (`openssl rand -hex 32` or `python3 -c "import secrets; print(secrets.token_hex(32))"`), then run:
```bash
docker pull igninum/fintech-solutions-usa:0.1.0

docker run -d --name fintech_solutions_usa_py \
  --restart unless-stopped \
  -p 127.0.0.1:8000:8000 \
  -v fintech_usa_storage:/app/storage \
  -e APP_ENV=production \
  -e DEFAULT_LOCALE=en \
  -e DEFAULT_US_STATE=DE \
  -e FED_FUNDS_RATE=4.50 \
  -e FINTECH_API_KEY="<generate-64-hex-key>" \
  -e AUTH_SESSION_SECRET="<generate-64-hex-secret>" \
  -e AUTH_USERNAME=demo \
  -e AUTH_PASSWORD=demo \
  -e ALLOWED_ORIGINS=https://your-domain.example.com \
  -e TELEGRAM_WEBHOOK_BASE_URL=https://your-domain.example.com \
  -e GEMINI_API_KEY="<your-gemini-key>" \
  igninum/fintech-solutions-usa:0.1.0
```

#### 2. Via `docker-compose.prod.yml`
```bash
cp .env.example .env
# Edit .env with your GEMINI_API_KEY, FINTECH_API_KEY, AUTH_SESSION_SECRET, and ALLOWED_ORIGINS

docker compose -f docker-compose.prod.yml pull
docker compose -f docker-compose.prod.yml up -d
docker compose -f docker-compose.prod.yml ps
```
> **Reloading `.env` changes:** `docker compose restart` does not reload `.env`; run `docker compose -f docker-compose.prod.yml up -d --force-recreate` instead.
> **Demo login:** open `http://127.0.0.1:8000` (or `https://your-domain.example.com`) and sign in with `demo` / `demo` (configured via `AUTH_USERNAME` / `AUTH_PASSWORD`).
> **Storage permissions:** The named volume `fintech_usa_storage` automatically preserves `UID 1000` (`appuser`) ownership for SQLite on any host. If you prefer a host bind mount (`./storage`) instead, run `mkdir -p storage && sudo chown -R 1000:1000 storage` first.

### Option B: Local Development (Python + Vite)
```bash
cp .env.example .env
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn api.app:app --reload
```

Frontend development server:
```bash
cd frontend
npm ci
npm run dev
```

---

## 4. 🧪 Testing & Verification

```bash
.venv/bin/ruff check src/ tests/
.venv/bin/ruff format --check src/ tests/
.venv/bin/mypy src/
.venv/bin/pytest -v tests/
.venv/bin/python scripts/validate_i18n.py
.venv/bin/python scripts/security_check.py src/ frontend/ tests/ locales/ .env.example
cd frontend && npm run lint && npm run type-check && npm test && npm run build
```

---
*FinTech Solutions USA — Autonomous US Financial Analytics & AI CFO Audit Platform. All rights reserved (c) 2026.*
