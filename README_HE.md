# 🇺🇸 FinTech Solutions USA: פלטפורמה אוטונומית לניתוח פיננסי וביקורת AI CFO (חוקי המס של ארה״ב)

**שפה:** [English (ברירת מחדל)](README.md) | [Русский](README_RU.md) | **עברית**

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-REST_%26_SPA-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React 19 + TS](https://img.shields.io/badge/React_19-TypeScript_%2B_Vite-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev)
[![Google Gemini](https://img.shields.io/badge/Google_Gemini-4_Neon-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev)
[![Security: Zero-Trust](https://img.shields.io/badge/Security-Zero--Trust_Hardened-success?style=for-the-badge)](https://github.com/googyaipro)

פלטפורמה עצמאית ברמת ארגון (Enterprise) לחשבונאות ניהולית לפי **US GAAP (`P&L`)**, אופטימיזציית ישויות מס בארה״ב (**LLC Schedule C** מול **S-Corp Form 1120-S** מול **C-Corp Form 1120** במדינות `DE`, `WY`, `TX`, `CA`, `NY`), ניטור סף **South Dakota v. Wayfair** (`$100,000/שנה` Sales Tax), רדאר ציות **IRS Form 1099-NEC / FinCEN CTR** וביקורת US CPA/CFO מבוססת **Google Gemini 4 Neon**.

המערכת כוללת ממשק תלת-לשוני מלא **EN / RU / HE (כולל RTL מלא)**, לוגו מותאם אישית, וארכיטקטורת אבטחה **Zero-Trust** ו-**Defense-in-Depth** העומדת בדרישות **US CCPA/CPRA**, **GLBA** ו-**GDPR**, מוכנה להרצה ב-Docker או מאחורי **Cloudflare Tunnel** (`https://your-domain.example.com`).

---

## 1. 💼 יכולות ליבה (חקיקת ארה״ב)

* ⚖️ **סימולטור ישויות מס בארה״ב (`IRC § 11`, `§ 199A`, `§ 164(f)`, `§ 1401`)**: חישוב מדויק ב-`decimal.Decimal` (`ROUND_HALF_UP`) ל-5 מדינות (`DE`, `WY`, `TX`, `CA`, `NY`):
  * **Single-Member LLC (Schedule C)**: מס עצמאים 15.3% (עד תקרת Social Security), ניכוי 50% SE (`IRC § 164(f)`), ניכוי 20% QBI (`IRC § 199A`), ומס פדרלי ומדינתי.
  * **S-Corp (Form 1120-S)**: מחוון אינטראקטיבי לחלוקת **שכר W-2 סביר (25%–70%)** מול משיכות דיבידנד פטורות מ-FICA + ניכוי 20% QBI (`IRC § 199A`).
  * **C-Corp (Form 1120)**: מס חברות פדרלי קבוע של **21% (`IRC § 11`)** + מס חברות מדינתי (`DE 8.7%`, `CA 8.84%`, `NY 6.5%`, `TX 0%`, `WY 0%`).
* 🛡️ **ניטור Wayfair Economic Nexus (`$100,000/שנה`)**: חיזוי מחזור שנתי מול סף החובה לרישום Sales Tax במדינות (`SAFE` / `WARNING` / `CRITICAL`) ואומדן מס מכירה של 7.25%.
* 🏦 **קליטת דפי בנק אמריקאיים (`OFX / QFX / QBO / CSV / JSON`)**: מנתח מקורי לפורמטים `OFX 1.x SGML` ו-`2.x XML` (QuickBooks `.qbo`, Quicken `.qfx`), יצוא CSV של Mercury/Chase/Stripe ואצוות JSON עם **אידמפוטנטיות דו-שלבית** ותור הסגר **DLQ**.
* 💱 **שערי חליפין חיים ל-USD וריבית הפד**: סנכרון חי מול Frankfurter/ECB (`https://api.frankfurter.dev/v1/latest`) (`EUR`, `GBP`, `CAD`, `CNY`, `MXN`, `USDT`) עם מטמון SQLite ומדיניות Zero-Stub.
* 🌐 **ממשק תלת-לשוני (EN / RU / HE RTL) וייצוא מנהלים**: מעבר מיידי לאנגלית, רוסית או עברית (`dir="rtl"`), ייצוא PDF A4 (`pdfmake`), קבצי Excel מוגנים (`.xlsx`) ודוחות גרפיים לטלגרם.

---

## 2. 🛡️ ערך הפרויקט מנקודת מבט של אבטחת מידע וסייבר (InfoSec / AppSec)

מערכות פיננסיות מטפלות ביומנים חשבונאיים רגישים, מידע מזהה אישי (PII) וממשקי בנקאות. **FinTech Solutions USA** בנויה בגישת **Security-by-Design** ו-**Zero-Trust** בכל שכבות המערכת:

* 🔐 **אימות Zero-Trust והגנה מפני ניסיונות פריצה**: אימות מפתחות API בזמן קבוע (`hmac.compare_digest` בכותרת `X-FinTech-API-Key`), עוגיות סשן חתומות HMAC-SHA256 (`HttpOnly`, `SameSite=Lax`, `Secure` מעל HTTPS), והגבלת קצב התחברויות (`429`) מבודדת לפי כתובת הלקוח (`CF-Connecting-IP` / `X-Forwarded-For`).
* 🧱 **הקשחת קליטת קבצים, בטיחות Decimal ושלמות נתונים**: הגבלת זרם קליטה ל-`5 MB` (`HTTP 413`), תקרת אצווה של `10,000` רשומות, רשימת היתר קשיחה (`.ofx/.qfx/.qbo/.csv/.json`), חסימת תווי NUL (`HTTP 400`), הגנה מפני Path Traversal (`sanitize_filename`), סינון מפתחות Prototype Pollution (`__proto__`, `constructor`, `prototype`), ובידוד ערכי `NaN`/`Infinity` לתור **DLQ** יחד עם **אידמפוטנטיות דו-שלבית** אטומית.
* 🧠 **הגנה מפני Prompt Injection, XSS ו-Formula Injection**: תיאורי תנועות חיצוניים עוברים נטרול (`defang_prompt_injection`) ומבודדים בתגיות `<untrusted_financial_telemetry>` לפני שליחה ל-Gemini 4 Neon; רינדור Markdown בדפדפן עובר דרך Sanitizer API / `DOMPurify` תחת **CSP** מחמיר (`script-src 'self'`, `object-src 'none'`, `frame-ancestors 'none'`); וייצוא ל-Excel מנטרל תווים מובילים (`=`, `+`, `-`, `@`, `\t`, `\r`) למניעת **DDE / Formula Injection**.
* 🚨 **רדאר ציות פיננסי ו-AML (FinCEN BSA/CTR ו-IRS)**: זיהוי אוטומטי של משיכות/הפקדות מזומן באזור סף **FinCEN CTR / מניעת פיצול** (`$9,000–$10,000+`), תשלומים לקבלנים החייבים בטופס **IRS 1099-NEC / W-9** (`>= $600`), חיובים כפולים והעברות Wire חריגות (`> $50,000`).
* 🛡️ **פרטיות רב-לאומית והקשחת Docker**: כיבוד אוטומטי של אות **Global Privacy Control (`Sec-GPC: 1`)** תחת **US CCPA/CPRA**, **GLBA** ו-**GDPR**, כפתורי ייצוא ומחיקת מידע (DSAR), הסתרת PII ביומני המערכת (`PIIRedactingFilter`), והרצת הקונטיינר כמשתמש לא-מועדף (`USER appuser`) ללא סודות בתמונת ה-Docker.

---

## 3. 🛠 הפעלה מהירה ובדיקות איכות

### אפשרות א׳: הרצה ממוכנת מ-Docker Hub (`igninum/fintech-solutions-usa`)

אין צורך בהתקנת Python, Node.js או כלי בנייה על השרת.

#### 1. הפעלה ישירה עם `docker run`
צור מפתחות hex בני 64 תווים עבור `FINTECH_API_KEY` ו-`AUTH_SESSION_SECRET` (`openssl rand -hex 32` או `python3 -c "import secrets; print(secrets.token_hex(32))"`), ולאחר מכן הרץ:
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

#### 2. הפעלה עם `docker-compose.prod.yml`
```bash
cp .env.example .env
# עדכן את GEMINI_API_KEY, FINTECH_API_KEY, AUTH_SESSION_SECRET ו-ALLOWED_ORIGINS בקובץ .env

docker compose -f docker-compose.prod.yml pull
docker compose -f docker-compose.prod.yml up -d
docker compose -f docker-compose.prod.yml ps
```
> **טעינה מחדש של `.env`:** הפקודה `docker compose restart` אינה טוענת מחדש משתנים; הרץ `docker compose -f docker-compose.prod.yml up -d --force-recreate`.
> **כניסת הדגמה:** פתח `http://127.0.0.1:8000` (או `https://your-domain.example.com`) והתחבר עם `demo` / `demo`.
> **הרשאות אחסון:** ה-named volume `fintech_usa_storage` שומר אוטומטית על בעלות `UID 1000` (`appuser`) עבור SQLite בכל שרת. אם תעדיף bind mount מקומי (`./storage`), הרץ קודם `mkdir -p storage && sudo chown -R 1000:1000 storage`.

### אפשרות ב׳: הרצה מקומית מקוד המקור
```bash
cp .env.example .env
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn api.app:app --reload
```

הרצת כל בדיקות האיכות והאבטחה:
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
