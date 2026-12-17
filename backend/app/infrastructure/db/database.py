import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path

SQL_DIR = Path(__file__).parent


@contextmanager
def transaction(
    path: Path, *, write: bool = False, init: bool = False
) -> Iterator[sqlite3.Connection]:
    """Один снимок на отчёт. Блокируем запись до проверки остатка и ключа."""
    if init:
        path.parent.mkdir(parents=True, exist_ok=True)
    mode = "rwc" if init else "rw" if write else "ro"
    uri = path.resolve().as_uri() + "?mode=" + mode
    with (
        closing(sqlite3.connect(uri, uri=True, timeout=10, isolation_level=None)) as db,
        db,
    ):
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        if init:
            # executescript завершает предыдущую транзакцию, поэтому BEGIN внутри.
            schema = (SQL_DIR / "schema.sql").read_text(encoding="utf8")
            db.executescript("BEGIN IMMEDIATE;\n" + schema)
        else:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield db
