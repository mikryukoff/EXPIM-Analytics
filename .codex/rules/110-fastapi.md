---
paths:
  - "backend/app/main.py"
  - "backend/app/api/**"
  - "backend/app/application/health.py"
---

# FastAPI и локальный доступ

- Роутеры в `api/routers/` валидируют запрос, вызывают application и
  возвращают Pydantic-схемы из `api/schemas/` с `response_model`.
- `DatabasePath` в `api/dependencies.py` получает путь к SQLite из
  `request.app.state`. SQL и транзакции в роутерах запрещены.
- Для синхронного учёта сохраняй `run_in_threadpool` на HTTP-границе.
- Входные схемы запрещают неизвестные поля. Проверяй даты, целое
  положительное количество, верхние пределы сумм, существование товара
  и карточки площадки. Итоги клиенту рассчитывает backend.
- Сохраняй контракт `GET /api/dashboard` и `POST /api/operations`
  (дискриминатор `kind` со значениями `receipt` и `sale`).
- Повтор с тем же `external_id` и данными возвращает прежний ID,
  изменённые данные с тем же ключом приводят к 409.
- Используй `register_exception_handlers` и `ErrorResponse`. Ошибку
  доступности БД преобразуй в 503, конфликт остатков — в 409.

## Защита приложения

- MVP работает без авторизации на loopback. Сохраняй проверку допустимого
  Host, Origin при его наличии, JSON для изменяющих запросов, Content-Length,
  ограничение 8 КиБ и запрет Transfer-Encoding в `middleware/local.py`.
- Сохраняй CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy,
  Cache-Control. Не ослабляй CORS и не изменяй данные через GET.
- Монтируй через StaticFiles только `frontend/` после регистрации API.
  Не публикуй БД, логи и конфигурацию.
- `/health` проверяет liveness, `/ready` доступность SQLite, `/version`
  метаданные. OpenAPI доступен по `/openapi.json`.
- Для тестов используй `create_app(database_path=...)` с временной БД.
