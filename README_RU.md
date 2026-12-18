# 🇺🇸 FinTech Solutions USA: Автономная платформа финансовой аналитики и AI-аудита (Законодательство США)

**Язык:** [English (по умолчанию)](README.md) | **Русский** | [עברית](README_HE.md)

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
