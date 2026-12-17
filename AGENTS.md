# AGENTS.md

**EXPIM Analytics** — локальный однопользовательский MVP управленческой
аналитики продаж на Ozon и Wildberries. Основа — профиль minimal шаблона Common.

Документация: [README.md](README.md), [архитектура](docs/architecture.md),
[план развития](docs/development.md).

## Стек и границы MVP

- Python 3.13, uv, FastAPI, Pydantic, Uvicorn.
- SQLite через стандартный `sqlite3`; доменная логика FIFO на чистом Python.
- HTML, CSS, Vanilla JavaScript и SVG, статику обслуживает FastAPI.
- pytest, Ruff, mypy; Docker Compose с одним контейнером приложения.

Реализованы ручной учёт поступлений и продаж, общий склад, FIFO, финансовая
аналитика и детализация. Возвраты, импорт, редактирование операций,
авторизация и планирование закупок предусмотрены для следующих этапов.
Не расширяй границы MVP без задачи пользователя.

## Команды

Из корня проекта:

```bash
uv sync --locked --group dev
uv lock --check
uv run uvicorn backend.app.main:app --host 127.0.0.1 --port 8010
uv run pytest -q --cov=backend.app
uv run ruff check backend
uv run ruff format --check backend
uv run mypy
docker compose config --quiet
docker compose up --build
```

После изменения зависимостей обновляй `uv.lock` командой `uv lock`.

- UI и API: `http://127.0.0.1:8010`, OpenAPI — `/openapi.json`.
- `/health` проверяет процесс, `/ready` проверяет SQLite, `/version` возвращает версию.
- Docker слушает порт 8000 внутри контейнера и публикует 8010 на loopback.
- БД создаётся при старте. Локальный файл — `data/expim.sqlite3`,
  каталог можно задать через `DATA_BASE_PATH`. В Docker используется том `app_data`.
- Для проверок используй отдельную БД и свободный порт. Не сбрасывай рабочие данные.

## Структура и зависимости

| Путь | Назначение |
|---|---|
| `backend/app/main.py` | Фабрика приложения, lifespan, middleware, статика |
| `backend/app/api/` | Роутеры, входные и выходные схемы, DI, HTTP-ошибки |
| `backend/app/application/` | Сценарии учёта, транзакции, сборка отчёта |
| `backend/app/domain/accounting.py` | Чистая логика FIFO и финансовых расчётов |
| `backend/app/infrastructure/db/` | Подключения, транзакции, schema.sql, report.sql |
| `backend/app/infrastructure/repositories/` | SQL-запросы, чтение и запись операций |
| `backend/app/config/` | Настройки окружения |
| `backend/app/shared/` | Общие ошибки, структурированное логирование, утилиты |
| `frontend/` | Интерфейс без сборщика |
| `backend/tests/` | Изолированные тесты и проверки границ слоёв |
| `docs/` | Архитектура и материалы задания |

Импорты из корня — `backend.app.*`. Направление зависимостей:
`api → application → domain ← infrastructure`. Application также может
вызывать infrastructure. SQL остаётся в infrastructure, бизнес-правила
в domain, управление транзакцией в application. Shared не зависит от
FastAPI и внешних слоёв.

Роутеры асинхронны; синхронные операции SQLite выполняются через
`run_in_threadpool` или `asyncio.to_thread` целиком. Соединение открывается
и закрывается внутри сценария в одном потоке.

Прикладные ошибки наследуют `ApplicationError` и возвращаются через
`register_exception_handlers` в формате `ErrorResponse`. Чистые доменные
исключения преобразуются в прикладные на уровне application.

## Правила для агентов

Перед изменениями прочитай применимые файлы в [каталоге правил](.codex/rules/README.md).

- [000-core.md](.codex/rules/000-core.md) — общие соглашения и Git.
- [100-python.md](.codex/rules/100-python.md) — любой Python-код.
- [110-fastapi.md](.codex/rules/110-fastapi.md) — HTTP, схемы, локальная безопасность.
- [120-domain.md](.codex/rules/120-domain.md) — FIFO и денежные расчёты.
- [130-frontend.md](.codex/rules/130-frontend.md) — интерфейс.
- [200-tests.md](.codex/rules/200-tests.md) — тесты и проверка результата.
- [210-migrations.md](.codex/rules/210-migrations.md) — SQLite, SQL и транзакции.
- [300-docker.md](.codex/rules/300-docker.md) — сборка и запуск.

Тематические файлы читаются по этому указателю. Отдельных зеркал правил
для других редакторов проект не требует. При изменении расчётов, API
или структуры БД проверяй соответствие README и архитектуре.

## Навигация по коду

Если Sema MCP доступен, применяй
[sema-code-navigation](.agents/skills/sema-code-navigation/SKILL.md).
Начинай с `search_code`, затем проверяй релевантные символы через `get_code`.
Перед добавлением функций проверяй повторное использование, перед
изменением символов — влияние на вызывающий код. Используй `repo_map`
для обзора структуры. Точные совпадения и отрицательные проверки выполняй
через `rg` и чтение файлов. При недоступном, устаревшем индексе или тайм-ауте
используй прямое чтение и укажи ограничение проверки; при необходимости
обнови индекс командой `sema index .`.
