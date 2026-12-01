# Настольный мануал разработчика (Playbook)

> **Быстрая шпаргалка в терминале**: забыл команду -- запусти `make guide` (или `make guide TOPIC=release`) прямо в консоли.
> **English Canonical Edition**: [DEVELOPER_MANUAL.md](DEVELOPER_MANUAL.md).

---

## 0. Карта проекта (Что где лежит)

| Путь | Назначение |
| :--- | :--- |
| `GEMINI.md` / `CLAUDE.md` / `.cursorrules` | Правила для AI-агентов (Gemini CLI, Antigravity, Claude Code, Cursor, Windsurf) |
| `.github/copilot-instructions.md` | Инструкции для GitHub Copilot |
| `standards/*.md` | Модульные стандарты (`GLOBAL`, `PYTHON`, `TYPESCRIPT`, `DOCKER`, `N8N`, `SUPABASE`, `GIT`, `VERSIONING`) |
| `config/project-profile.json` | Активные профили стека, список 7 языков и текущая `version` |
| `config/i18n-policy.json` | Политика локализации (7 языков, обязательный дефолт `en`) |
| `locales/` | Словари переводов (`en`, `de`, `fr`, `fi`, `ru`, `ka`, `el`) |
| `scripts/` | Генератор проектов, валидаторы, сканер безопасности, синхронизатор i18n, SemVer-скрипты |
| `templates/` | Шаблоны проектов (`telegram-rag-bot`, `ai-agent`, `fullstack`, `automation`) |
| `VERSION` и `CHANGELOG.md` | Источник истины текущей версии SemVer `X.Y.Z` и история релизов |
| `Makefile` | Единая точка запуска всех проверок, тестов, гайда и релизов |

```mermaid
flowchart LR
    A["1. Старт или анализ<br/>create_new_project.sh / /plan"] --> B["2. Код на английском<br/>standards/*"]
    B --> C["3. Синхронизация 7 языков<br/>make sync-i18n"]
    C --> D["4. Проверка гейтов<br/>make validate & make test"]
    D --> E["5. Conventional Commit<br/>commit-msg хук"]
    E --> F["6. SemVer Релиз<br/>bump_version.py --auto"]
```

---

## 1. Сценарий 1: Создание нового проекта с нуля

Для развертывания нового репозитория со всеми стандартами, Git-хуками, 7 языками, SemVer `0.1.0` и адаптерами агентов используется `scripts/create_new_project.sh`.

### Вариант А: Чистый каркас под выбранный стек
```bash
./scripts/create_new_project.sh \
  --name my_service \
  --target /path/to/my_service \
  --profiles python,docker \
  --venv
```

### Вариант Б: Боевой эталон Telegram RAG Bot
```bash
./scripts/create_new_project.sh \
  --name clinic_bot \
  --target /path/to/clinic_bot \
  --template telegram-rag-bot \
  --venv
```

### Что делать сразу после генерации
```bash
cd /path/to/clinic_bot
source .venv/bin/activate
make validate
make test
```

> **Важно про папку `docs/` в RAG-боте**: внутри `telegram-rag-bot` папка `docs/` зарезервирована под клиентскую Wiki-базу знаний (ChromaDB). Мануал разработчика при генерации кладется в корень проекта (`DEVELOPER_MANUAL_RU.md`), чтобы бот не индексировал служебные команды в ответы пользователям.

---

## 2. Сценарий 2: Ежедневный цикл разработки задачи

1. **Анализ (Analyze)**: проверь `config/project-profile.json` и профильные файлы `standards/*.md`. Убедись, что `make test` зеленый до начала правок.
2. **План (Plan)**: для задач сложнее 1-2 файлов вызови `/plan` -- согласуй архитектуру, риски и тесты до написания кода.
3. **Реализация (Implement)**:
   - Весь код, идентификаторы, комментарии, коммиты и техническая документация -- **строго на английском**.
   - Секреты только через `.env` / переменные окружения, строки UI -- только через `t("...")`.
   - Для внешних мутаций соблюдай Two-Phase Intent (`IN_FLIGHT` -> `COMMITTED`) и Read-Before-Write.
4. **Локализация (Localize)**: добавь ключи в `en/common.json` и запусти `make sync-i18n`.
5. **Валидация (Validate)**: запусти `make validate && make test && pre-commit run --all-files`.
6. **Коммит (Commit)**: проверь `git diff` и коммить строго в формате Conventional Commits (`feat:`, `fix:`, `security:`, `docs:`, `i18n:`, `refactor:`, `test:`, `chore:`).
7. **Передача клиенту (B2B Handover)**: при сдаче коммерческого проекта формируются 4 контура (Юридический, Технический, Пользовательский с инструкциями/видео, Гарантийный SLA).

---

## 3. Сценарий 3: Работа с переводами (7 языков, дефолт `en`)

Поддерживаемые локали: `en` (**обязательный язык по умолчанию и fallback**), `de`, `fr`, `fi`, `ru`, `ka` (`GE`), `el` (`EL`).

### Порядок действий:
1. Добавь новые ключи в английский эталон:
   - Для корня фреймворка: `locales/en/common.json`
   - Для бота: `templates/telegram-rag-bot/locales/en/common.json`
2. Автоматически раскидай недостающие ключи по всем остальным 6 языкам:
   ```bash
   make sync-i18n
   # Или предпросмотр без записи файлов:
   python3 scripts/sync_i18n.py --dry-run
   ```
3. Найди маркеры `[UNTRANSLATED]` в словарях и замени на качественный перевод, сохраняя плейсхолдеры (`{name}`, `{chunks}`, `{file}` и т.д.).
4. Проверь паритет ключей:
   ```bash
   make validate-i18n
   ```

---

## 4. Сценарий 4: Безопасность и Pre-Commit гейты

При каждом коммите срабатывает `.pre-commit-config.yaml`. Флаг `--no-verify` **строго запрещен**.

### Что блокирует `make security` (`scripts/security_check.py`):
- Приватные ключи и сигнатуры токенов (GitHub, Slack, AWS, Google, OpenAI).
- Попытку закоммитить реальный `.env`, `.env.local`, `.env.prod` (разрешены только `.env.example`, `.env.template`, `.env.sample`, `.env.dist`).
- Отключенный TLS (`verify=False`, `NODE_TLS_REJECT_UNAUTHORIZED=0`, `--insecure`).
- Ключ `service_role` во фронтенд-коде и SQL-таблицы в миграциях без `ENABLE ROW LEVEL SECURITY`.
- `Dockerfile` без непривилегированного `USER` в финальном стейдже (или с `USER root`).

### Ручной запуск проверок:
```bash
make validate    # Главная проверка (SemVer + i18n + security + privacy + Python syntax + n8n + SQL RLS)
make security    # Только сканер безопасности и Dockerfile
make privacy     # Проверка соответствия GDPR, UK GDPR, ePrivacy, CCPA/CPRA и 152-ФЗ
make test        # Запуск всех unit-тестов (корень + telegram-rag-bot)
pre-commit run --all-files
```

### Встроенная защита ПД в `telegram-rag-bot`:
- `PII_REDACT_LOGS=true` автоматически маскирует email, телефоны, карты, IP и токены в логах и алертах админу (`src/utils/pii_sanitizer.py`).
- `/export_data` выгружает данные пользователя в JSON (`my_data_<user_id>.json`), `/forget` удаляет историю, `/privacy` выводит политику и сроки хранения.

### Платежный контур (`templates/payments/` и `standards/PAYMENTS.md`):
- Для приема оплаты (Telegram Stars `XTR`, Stripe/Paddle MoR, ЮKassa 54-ФЗ) используй `Money.amount_minor` (целые копейки/центы без `float`), двухфазный `PaymentLedger` и `verify_hmac_sha256_signature` по сырым байтам вебхука.

### Фронтенд и Modern Web UI (`standards/TYPESCRIPT.md`):
- Перед написанием HTML/CSS/клиентского JS запрашивай актуальные нативные браузерные паттерны через `npx -y modern-web-guidance@latest search "<query>"` (Popover, `<dialog>`, Anchor Positioning, Container Queries, `oklch()`).
- Для аудита легаси-паттернов во фронтенде запускай `make web-audit`.

---

## 5. Сценарий 5: Версионирование и выпуск релизов (SemVer)

| Уровень | Пример | Когда повышать | Префикс коммита |
| :--- | :--- | :--- | :--- |
| **PATCH** | `v1.2.1` | Багфиксы в скриптах/боте, патчи безопасности без ломки контрактов, опечатки в доках/переводах | `fix:`, `security:`, `docs:`, `i18n:`, `refactor:`, `test:`, `chore:` |
| **MINOR** | `v1.3.0` | Новый шаблон в `templates/`, новый стандарт в `standards/`, новый язык, обратная совместимость | `feat:` |
| **MAJOR** | `v2.0.0` | Кардинальная смена архитектуры, несовместимый формат `project-profile.json`, ломка CLI генератора | `<type>!:` или футер `BREAKING CHANGE:` |

### Пошаговый выпуск релиза:
```bash
# 1. Посмотреть текущую версию VERSION и последний Git-тег
make version

# 2. Предпросмотр: какая версия будет следующей и что попадет в CHANGELOG.md
make release-check

# 3. Автоматически обновить VERSION, project-profile.json, CHANGELOG.md, проверить гейты, закоммитить и поставить тег
python3 scripts/bump_version.py --auto --commit --tag

# 4. Отправить ветку и тег на GitHub (автоматически создастся GitHub Release через release.yml)
git push origin main --tags
```

При необходимости ручного выбора уровня есть цели `make bump-patch`, `make bump-minor`, `make bump-major`.

---

## 6. Сценарий 6: Запуск и обслуживание `telegram-rag-bot`

Команды выполняются из директории `templates/telegram-rag-bot/` (или из корня созданного проекта бота):

```bash
cp .env.example .env
# Прописать BOT_TOKEN, GEMINI_API_KEY, ADMIN_CHAT_ID, ADMIN_USER_IDS

# Запуск в Docker (Long Polling)
make run

# Прод-запуск через Cloudflare Tunnel (Webhook без открытых портов)
make up-tunnel

# Операционные команды
make status    # Статус контейнеров
make logs      # Логи в реальном времени
make lint      # Проверки безопасности, i18n и стандартов
make test      # Тесты бота
make backup    # Бэкап docs/, storage/ и .env
make update    # Обновление на VPS (pull, права UID 1000, пересборка)
```

Подробная инструкция по VPS находится в `deploy/VPS_DEPLOYMENT_GUIDE.md`, а регламенты передачи клиенту -- в папке `handover/`.

---

## 7. Сценарий 7: Что делать, если что-то упало (Troubleshooting)

| Проблема | Причина | Решение |
| :--- | :--- | :--- |
| Коммит отклонен хуком `conventional-commit-msg` | Неверный формат заголовка или кириллица в сообщении коммита | Написать на английском: `git commit -m "fix(scripts): handle empty file"` |
| `validate_project.py` ругается на SemVer parity | Расхождение между `VERSION`, `config/project-profile.json` и `CHANGELOG.md` | Синхронизировать через `python3 scripts/bump_version.py` или выровнять версию вручную |
| `validate_i18n.py` падает на нехватке ключей | Ключ добавлен в `en`, но не добавлен в остальные 6 языков | Запустить `make sync-i18n`, перевести строки `[UNTRANSLATED]` и повторить проверку |
| `security_check.py` не дает закоммитить | В стейджинге файл `.env`, токен или `Dockerfile` с `USER root` | Убрать `.env` (`git reset HEAD .env`), задать `USER appuser` в `Dockerfile` |
| После клонирования не срабатывают хуки | Хуки `.git/hooks/` не хранятся в Git | Выполнить `make setup` (`./scripts/install_hooks.sh`) |
| `pytest` выдает `ModuleNotFoundError` | Не активировано `.venv` или не поставлены зависимости бота | Активировать `.venv` и выполнить `pip install -r templates/telegram-rag-bot/requirements.txt` |

---

## 8. Шпаргалка по AI-командам

- `/plan` -- сначала продумать и согласовать план до правки кода.
- `/grill-me` -- провести интерактивное интервью и закрыть неясные решения перед стартом.
- `/compact` -- сжать длинный контекст диалога.
- `/goal` -- режим глубокого автономного выполнения до полного достижения цели.
- `/learn` -- запомнить исправление или настройку на будущие сессии.
