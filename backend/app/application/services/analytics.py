import sqlite3
from datetime import date, timedelta
from pathlib import Path

from backend.app.application.exceptions import ConflictError, ValidationError
from backend.app.domain.accounting import (
    CATEGORIES,
    Operation,
    Shortage,
    allocate,
    financials,
)
from backend.app.infrastructure.db.database import transaction
from backend.app.infrastructure.repositories import ledger, reports
from backend.app.infrastructure.repositories.reports import Row


def _rebuild(db: sqlite3.Connection, pid: int) -> None:
    try:
        allocations = allocate(ledger.history(db, pid))
    except Shortage as exc:
        raise ConflictError(str(exc)) from exc
    ledger.replace(db, pid, allocations)


def initialize(path: Path) -> None:
    with transaction(path, init=True) as db:
        for pid in ledger.seed(db):
            _rebuild(db, pid)


def record(path: Path, op: Operation) -> int:
    with transaction(path, write=True) as db:
        existing = ledger.previous(db, op.external_id)
        if existing:
            if existing[1] != op:
                raise ConflictError(
                    "Этот номер операции уже использован с другими данными."
                )
            return existing[0]
        try:
            id_ = ledger.insert(db, op)
        except LookupError as exc:
            raise ValidationError(str(exc)) from exc
        # До следующей записи остаёмся в диапазоне точных целых JS и SQLite.
        if ledger.turnover(db) > 2**53 - 1:
            raise ValidationError("Превышен лимит сумм локального отчёта.")
        _rebuild(db, op.product_id)
        return id_


def _summary(rows: list[Row]) -> Row:
    return financials(
        sum(r["revenue_kop"] for r in rows),
        sum(r["cogs_kop"] for r in rows),
        sum(r["expenses_kop"] for r in rows),
    )


def _balance(lots: list[Row]) -> Row:
    return dict(
        stock_qty=sum(r["remaining"] for r in lots),
        stock_kop=sum(r["stock_kop"] for r in lots),
    )


def dashboard(path: Path, start: date | None, end: date | None) -> Row:
    start_day = (start or date.min).isoformat()
    stop = (end + timedelta(days=1) if end else date.max).isoformat()
    bounds = {"start": start_day + "T00:00:00Z", "end": stop + "T00:00:00Z"}
    with transaction(path) as db:
        groups = reports.groups(db, bounds)
        products = reports.catalog(db)
        listings = reports.listings(db)
        stock = reports.stock(db, bounds)
        sales = reports.sales(db, bounds)

    for sale in sales:
        sale.update(
            financials(
                sale["qty"] * sale["price_kop"],
                sum(a["cost_kop"] for a in sale["allocations"]),
                sum(sale[k] for k in CATEGORIES),
            )
        )
    for product in products:
        pid = product["id"]
        product.update(_summary([r for r in groups if r["product_id"] == pid]))
        product.update(_balance([r for r in stock if r["product_id"] == pid]))
    markets = [
        dict(marketplace=mp, **_summary([r for r in groups if r["marketplace"] == mp]))
        for mp in sorted({r["marketplace"] for r in listings})
    ]
    return dict(
        totals={**_summary(groups), **_balance(stock)},
        expenses={k: sum(s[k] for s in sales) for k in CATEGORIES},
        products=products,
        markets=markets,
        listings=listings,
        stock=stock,
        receipts=[r for r in stock if r["date"] >= start_day],
        sales=sales,
    )
