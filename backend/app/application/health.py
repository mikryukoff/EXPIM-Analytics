import asyncio
import sqlite3
from pathlib import Path

from backend.app.application.exceptions import ApplicationError
from backend.app.infrastructure.repositories.ledger import check_storage


class StorageError(ApplicationError):
    status_code = 503
    error_code = "storage_unavailable"


async def check_ready(path: Path) -> None:
    try:
        await asyncio.to_thread(check_storage, path)
    except sqlite3.Error as exc:
        raise StorageError("База данных недоступна.") from exc
