# 🇺🇸 FinTech Solutions USA — Автономная платформа финансовой аналитики и AI-аудита (Законодательство США)

**Язык:** [English (по умолчанию)](README.md) | **Русский** | [עברית](README_HE.md)

<p align="center">
  <a href="https://orcid.org/0009-0008-0186-4421"><img src="https://img.shields.io/badge/ORCID-0009--0008--0186--4421-A6CE39?style=for-the-badge&logo=orcid&logoColor=white" alt="ORCID" /></a>
  <a href="https://github.com/googyaipro"><img src="https://img.shields.io/badge/GitHub-Production-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub Production" /></a>
  <a href="https://github.com/Mux0moR"><img src="https://img.shields.io/badge/GitHub-Engineering-24292F?style=for-the-badge&logo=github&logoColor=white" alt="GitHub Engineering" /></a>
  <a href="https://www.upwork.com/freelancers/~01dbf198fe30cb068d"><img src="https://img.shields.io/badge/Upwork-Profile-14A800?style=for-the-badge&logo=upwork&logoColor=white" alt="Upwork" /></a>
  <a href="https://zenodo.org/doi/10.5281/zenodo.24833726"><img src="https://img.shields.io/badge/Zenodo_DOI-Universal_AI_Framework-024DAD?style=for-the-badge&logo=zenodo&logoColor=white" alt="Zenodo DOI" /></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12+" />
  <img src="https://img.shields.io/badge/FastAPI-REST_%26_SPA-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/React_19-TypeScript_%2B_Vite-61DAFB?style=for-the-badge&logo=react&logoColor=black" alt="React 19 + TS" />
  <img src="https://img.shields.io/badge/Google_Gemini-4_Neon-4285F4?style=for-the-badge&logo=googlegemini&logoColor=white" alt="Google Gemini 4 Neon" />
  <img src="https://img.shields.io/badge/SQLite-WAL_%2B_DLQ-003B57?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite WAL + DLQ" />
  <img src="https://img.shields.io/badge/Telegram-aiogram_3.x-26A5E4?style=for-the-badge&logo=telegram&logoColor=white" alt="Telegram aiogram 3.x" />
</p>

<p align="center">
  <a href="https://hub.docker.com/r/igninum/fintech-solutions-usa"><img src="https://img.shields.io/badge/Docker_Hub-igninum%2Ffintech--solutions--usa-2496ED?style=flat-square&logo=docker&logoColor=white" alt="Docker Hub" /></a>
  <img src="https://img.shields.io/badge/Cloudflare-Tunnel-F38020?style=flat-square&logo=cloudflare&logoColor=white" alt="Cloudflare Tunnel" />
  <img src="https://img.shields.io/badge/Backend_Tests-43%2F43_PASSED-16A34A?style=flat-square&logo=pytest&logoColor=white" alt="Backend Tests 43/43" />
  <img src="https://img.shields.io/badge/Frontend_Tests-4%2F4_PASSED-16A34A?style=flat-square&logo=vitest&logoColor=white" alt="Frontend Tests 4/4" />
  <img src="https://img.shields.io/badge/GitHub_Actions-4%2F4_GREEN-16A34A?style=flat-square&logo=githubactions&logoColor=white" alt="GitHub Actions 4/4" />
  <img src="https://img.shields.io/badge/Zero--Trust-CCPA_%2F_GLBA_%2F_GDPR-0F766E?style=flat-square&logo=letsencrypt&logoColor=white" alt="Zero-Trust CCPA/GLBA/GDPR" />
  <img src="https://img.shields.io/badge/US_Tax-LLC_%2F_S--Corp_%2F_C--Corp-0EA5E9?style=flat-square" alt="US Tax Engine" />
  <img src="https://img.shields.io/badge/i18n-EN_%2F_RU_%2F_HE_RTL-8B5CF6?style=flat-square" alt="i18n EN/RU/HE RTL" />
</p>

> **Автор проекта:** **Ingvar O. Kraemer** *(Игорь Олегович Крамаренко)* — [ORCID 0009-0008-0186-4421](https://orcid.org/0009-0008-0186-4421)<br/>
> **Профиль и сертификация:** *AI Systems Architect, Python Backend Developer & Certified Cybersecurity Specialist (660 ч., Skillbox SKB0331655)*<br/>
> **Роль в проекте:** End-to-End проектирование архитектуры, движок оптимизации налоговых режимов США (`IRC §11 / §199A / §164(f) / §1401`, Wayfair Nexus, IRS 1099-NEC, FinCEN CTR), AI-аудит CPA/CFO на базе Gemini 4 Neon, трёхъязычный интерфейс EN/RU/HE (RTL) на React 19, Zero-Trust / DevSecOps-укрепление, упаковка на Docker Hub, CI/CD и документация.
>
> **Ключевые навыки и компетенции:**
> - **US FinTech & Tax Engineering:** расчёты в `decimal.Decimal` (`ROUND_HALF_UP`), моделирование LLC Schedule C / S-Corp Form 1120-S / C-Corp Form 1120 (`DE`, `WY`, `TX`, `CA`, `NY`), контроль порога South Dakota v. Wayfair (`$100K/год`), парсер выписок `OFX / QFX / QBO / CSV` с двухфазной идемпотентностью и карантином DLQ.
> - **Cybersecurity & DevSecOps:** сертифицированный специалист по ИБ (660 ч.), **Zero-Trust** HMAC-SHA256 `HttpOnly` сессии, проверка API-ключей в постоянном времени, защита от Path Traversal / NUL-байтов / Prototype Pollution / Formula Injection, изоляция LLM от Prompt Injection (`defang_prompt_injection`), CSP + `DOMPurify`, приватность **US CCPA/CPRA / GLBA / GDPR** и непривилегированный Docker-рантайм.
> - **Python Backend, React 19 & Infrastructure:** Python 3.12+ (`FastAPI`, `aiosqlite`, `httpx`, `mypy`, `ruff`, `pytest`), React 19 + TypeScript + Vite (`Vitest`), Telegram (`aiogram 3.x`), живые курсы USD с SWR-кэшем, публикация на Docker Hub, Cloudflare Tunnel и GitHub Actions CI/CD.
> - **AI-Native Engineering Standards:** автор воспроизводимых стандартов AI-разработки — [Universal AI Development Framework (Zenodo DOI)](https://zenodo.org/doi/10.5281/zenodo.24833726).

Автономная enterprise-платформа для управленческого учёта **US GAAP (`P&L`)**, оптимизации налоговых режимов США (**LLC Schedule C** vs **S-Corp Form 1120-S** vs **C-Corp Form 1120** в штатах `DE`, `WY`, `TX`, `CA`, `NY`), контроля порога **South Dakota v. Wayfair** (`$100,000/год` Sales Tax), комплаенс-радара **IRS 1099-NEC / FinCEN CTR** и аудита US CPA/CFO на базе **Google Gemini 4 Neon**.

Платформа оснащена трёхъязычным интерфейсом **EN (по умолчанию) / RU / HE (с полным RTL)** и фирменным логотипом, построена по принципам **Zero-Trust**, **Defense-in-Depth**, **US CCPA/CPRA**, **GLBA** и **GDPR**, и развёрнута в Docker за **Cloudflare Tunnel** (`https://your-domain.example.com`).

---

## 1. 💼 Ключевые возможности (Законодательство США)

* ⚖️ **Симулятор налоговых режимов США (`IRC § 11`, `§ 199A`, `§ 164(f)`, `§ 1401`)**:
  * **LLC / Sole Prop (Schedule C)**: 15.3% Self-Employment Tax, вычет 50% SE (`IRC § 164(f)`), 20% QBI (`IRC § 199A`), федеральный и штатный налог.
  * **S-Corp (Form 1120-S)**: интерактивный слайдер разумной зарплаты **W-2 (25%–70%)** с FICA + дивиденды без FICA + 20% QBI (`IRC § 199A`).
  * **C-Corp (Form 1120)**: федеральная ставка **21% (`IRC § 11`)** + корпоративный налог выбранного штата (`DE 8.7%`, `CA 8.84%`, `NY 6.5%`, `TX 0%`, `WY 0%`).
* 🛡️ **Монитор Wayfair Economic Nexus (`$100,000/год`)**: прогнозирование годовой выручки относительно порога обязательной регистрации Sales Tax в штатах США.
* 🏦 **Импорт выписок США (`OFX / QFX / QBO / CSV / JSON`)**: поддержка OFX 1.x SGML и 2.x XML (QuickBooks/Quicken), CSV-выписок Mercury/Chase/Stripe и JSON-батчей с карантином **DLQ** и **Two-Phase Intent Idempotency**.
* 💱 **Живые курсы к USD и ставка ФРС**: синхронизация через Frankfurter/ECB (`https://api.frankfurter.dev/v1/latest`) с SQLite SWR-кэшем и политикой Zero-Stub.
* 🌐 **Трёхъязычный интерфейс (EN / RU / HE RTL) и экспорт**: мгновенное переключение языков (включая RTL-режим для иврита), PDF A4 (`pdfmake`), защищённый Excel (`.xlsx`) и инфографика в Telegram.

---

## 2. 🛡️ Ценность проекта с точки зрения информационной безопасности (ИБ / AppSec)

Финтех-системы работают с конфиденциальными платёжными реестрами и персональными данными, поэтому **FinTech Solutions USA** спроектирован по принципу **Security-by-Design** и **Zero-Trust**:

* 🔐 **Zero-Trust аутентификация и защита от перебора**: проверка API-ключей (`X-FinTech-API-Key`) в постоянном времени (`hmac.compare_digest`), подписанные HMAC-SHA256 сессионные cookie (`HttpOnly`, `SameSite=Lax`, `Secure` по HTTPS) и ограничение скорости входа (`429 Too Many Requests`) с изоляцией по IP клиента (`CF-Connecting-IP` / `X-Forwarded-For`).
* 🧱 **Защита конвейера загрузки и целостность расчётов**: потоковый лимит загрузок `5 МБ` (`HTTP 413`), ограничение батча до `10 000` записей, строгий белый список расширений (`.ofx/.qfx/.qbo/.csv/.json`), отклонение NUL-байтов, очистка имён файлов от Path Traversal (`sanitize_filename`), фильтрация ключей Prototype Pollution (`__proto__`, `constructor`, `prototype`), а также изоляция `NaN`/`Infinity` в **Dead-Letter Queue (DLQ)** и атомарная двухфазная идемпотентность (`IN_FLIGHT` -> `COMMITTED`).
* 🧠 **Защита от Prompt Injection, XSS и Formula Injection**: ненадёжные назначения платежей санитизируются (`defang_prompt_injection`) и изолируются тегами `<untrusted_financial_telemetry>` перед передачей в Gemini 4 Neon; рендеринг Markdown в браузере защищён Sanitizer API / `DOMPurify` и жёсткой политикой **CSP** (`script-src 'self'`, `object-src 'none'`, `frame-ancestors 'none'`); экспорт в Excel нейтрализует формулы (`=`, `+`, `-`, `@`, `\t`, `\r`) от **DDE-атак**.
* 🚨 **AML / Финансовый комплаенс (FinCEN BSA/CTR и IRS)**: автоматическое выявление наличных операций в зоне риска **FinCEN CTR / структурирования** (`$9,000–$10,000+`), выплат подрядчикам без **IRS Form 1099-NEC / W-9** (`>= $600`), дублирующих списаний и крупных wire-транзакций (`> $50,000`).
* 🛡️ **Приватность (US CCPA/CPRA, GLBA, GDPR) и изоляция контейнера**: автоматический учёт сигнала **`Sec-GPC: 1`**, эндпоинты прав субъекта данных (DSAR-экспорт JSON и полное удаление записей), маскирование PII в логах (`PIIRedactingFilter`) и запуск Docker-контейнера от непривилегированного пользователя (`USER appuser`) без секретов в слоях образа.

---

## 3. 🛠 Быстрый старт и запуск

### Вариант А: Готовый образ с Docker Hub (`igninum/fintech-solutions-usa`)

На сервере не требуются Python, Node.js и инструменты сборки.

#### 1. Прямой запуск через `docker run`
Сгенерируйте 64-символьные hex-ключи для `FINTECH_API_KEY` и `AUTH_SESSION_SECRET` (`openssl rand -hex 32` или `python3 -c "import secrets; print(secrets.token_hex(32))"`), затем выполните:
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
  -e FINTECH_API_KEY="<сгенерируйте-64-hex-ключ>" \
  -e AUTH_SESSION_SECRET="<сгенерируйте-64-hex-секрет>" \
  -e AUTH_USERNAME=demo \
  -e AUTH_PASSWORD=demo \
  -e ALLOWED_ORIGINS=https://your-domain.example.com \
  -e TELEGRAM_WEBHOOK_BASE_URL=https://your-domain.example.com \
  -e GEMINI_API_KEY="<ваш-ключ-gemini>" \
  igninum/fintech-solutions-usa:0.1.0
```

#### 2. Запуск через `docker-compose.prod.yml`
```bash
cp .env.example .env
# Заполните GEMINI_API_KEY, FINTECH_API_KEY, AUTH_SESSION_SECRET и ALLOWED_ORIGINS в .env

docker compose -f docker-compose.prod.yml pull
docker compose -f docker-compose.prod.yml up -d
docker compose -f docker-compose.prod.yml ps
```
> **Применение изменений из `.env`:** `docker compose restart` не перечитывает `.env`; используйте `docker compose -f docker-compose.prod.yml up -d --force-recreate`.
> **Демо-вход:** откройте `http://127.0.0.1:8000` (или `https://your-domain.example.com`) и войдите с `demo` / `demo` (настраивается в `AUTH_USERNAME` / `AUTH_PASSWORD`).
> **Права доступа к хранилищу:** Named volume `fintech_usa_storage` автоматически сохраняет владельца `UID 1000` (`appuser`) для SQLite на любом сервере. Если нужен bind mount (`./storage`) на хосте, предварительно выполните `mkdir -p storage && sudo chown -R 1000:1000 storage`.

### Вариант Б: Локальный запуск из исходников
```bash
cp .env.example .env
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn api.app:app --reload
```

Проверка качества и тестов:
```bash
.venv/bin/ruff check src/ tests/
.venv/bin/ruff format --check src/ tests/
.venv/bin/mypy src/
.venv/bin/pytest -v tests/
.venv/bin/python scripts/validate_i18n.py
.venv/bin/python scripts/security_check.py src/ frontend/ tests/ locales/ .env.example
cd frontend && npm run lint && npm run type-check && npm test && npm run build
```
