import sqlite3
from datetime import date
from pathlib import Path

import pytest

from backend.app.application.exceptions import ConflictError, ValidationError
from backend.app.application.services import analytics
from backend.app.domain.accounting import Operation
from backend.app.infrastructure.db.database import transaction
from backend.app.infrastructure.repositories import ledger


def snapshot(path: Path) -> list[str]:
    with transaction(path) as db:
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        return list(db.iterdump())


def test_initialization_and_rejected_sale_preserve_storage(tmp_path: Path) -> None:
    path = tmp_path / "учёт + #1.sqlite3"
    analytics.initialize(path)
    analytics.record(
        path, Operation("receipt", 1, date(2026, 12, 10), 1, 10000, "receipt1")
    )
    before = snapshot(path)
    analytics.initialize(path)
    assert snapshot(path) == before
    with pytest.raises(ConflictError):
        analytics.record(
            path,
            Operation("sale", 1, date(2026, 12, 9), 2, 20000, "sale1", "Ozon", 1, 2, 3),
        )
    assert snapshot(path) == before


def test_limit_rolls_back(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "test.sqlite"
    analytics.initialize(path)
    before = snapshot(path)
    monkeypatch.setattr(ledger, "turnover", lambda db: 2**53)
    with pytest.raises(ValidationError):
        analytics.record(path, Operation("receipt", 1, date(2026, 12, 10), 1, 1, "r"))
    assert snapshot(path) == before


def test_read_cannot_create_or_write_db(tmp_path: Path) -> None:
    path = tmp_path / "test.sqlite"
    with pytest.raises(sqlite3.OperationalError):
        analytics.dashboard(path, None, None)
    assert not path.exists()
    analytics.initialize(path)
    with transaction(path) as db, pytest.raises(sqlite3.OperationalError):
        db.execute("INSERT INTO products(sku,name) VALUES(?,?)", ("C", "Товар В"))
