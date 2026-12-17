import sqlite3
from collections.abc import Iterator
from datetime import date
from pathlib import Path

from backend.app.domain.accounting import CATEGORIES, Movement, Operation
from backend.app.infrastructure.db.database import transaction


def check_storage(path: Path) -> None:
    with transaction(path) as db:
        db.execute("SELECT 1 FROM products LIMIT 1").fetchone()


def seed(db: sqlite3.Connection) -> list[int]:
    if db.execute("SELECT 1 FROM products LIMIT 1").fetchone():
        return []
    db.executemany(
        "INSERT INTO products(id,sku,name) VALUES(?,?,?)",
        [(1, "A", "Товар А"), (2, "B", "Товар Б")],
    )
    db.executemany(
        "INSERT INTO listings(product_id,marketplace,external_sku) VALUES(?,?,?)",
        [
            (pid, mp, sku)
            for pid, sku in [(1, "A"), (2, "B")]
            for mp in ("Ozon", "Wildberries")
        ],
    )
    for day, pid, qty, price in [(1, 1, 1, 80000), (3, 1, 3, 100000), (4, 2, 5, 60000)]:
        insert(
            db,
            Operation("receipt", pid, date(2026, 12, day), qty, price, str(day)),
            "demo",
        )
    for day, pid, mp, qty, price, fee, delivery, ads in [
        (5, 1, "Ozon", 2, 150000, 30000, 10000, 15000),
        (6, 1, "Wildberries", 1, 150000, 15000, 5000, 10000),
        (7, 2, "Ozon", 2, 120000, 24000, 12000, 8000),
    ]:
        insert(
            db,
            Operation(
                "sale",
                pid,
                date(2026, 12, day),
                qty,
                price,
                str(day),
                mp,
                fee,
                delivery,
                ads,
            ),
            "demo",
        )
    return [1, 2]


def previous(db: sqlite3.Connection, key: str) -> tuple[int, Operation] | None:
    row = db.execute(
        """
        SELECT id, 'receipt', product_id, received_at, qty, unit_cost_kop, NULL
        FROM receipts WHERE source='local' AND external_id=?
        UNION ALL
        SELECT s.id, 'sale', l.product_id, sold_at, qty, unit_price_kop, l.marketplace
        FROM sales s JOIN listings l ON s.listing_id=l.id
        WHERE s.source='local' AND s.external_id=?""",
        (key, key),
    ).fetchone()
    if row is None:
        return None
    id_, kind, pid, ts, qty, price, mp = row
    amounts = (
        dict(
            db.execute(
                "SELECT category,amount_kop FROM expenses WHERE sale_id=?", (id_,)
            )
        )
        if kind == "sale"
        else {}
    )
    return id_, Operation(
        kind, pid, date.fromisoformat(ts[:10]), qty, price, key, mp, **amounts
    )


def insert(db: sqlite3.Connection, op: Operation, source: str = "local") -> int:
    values = (op.timestamp, op.qty, op.price_kop, source, op.external_id)
    if op.kind == "receipt":
        if not db.execute(
            "SELECT 1 FROM products WHERE id=?", (op.product_id,)
        ).fetchone():
            raise LookupError("Товар не найден.")
        cur = db.execute(
            """INSERT INTO receipts
            (product_id,received_at,qty,unit_cost_kop,source,external_id)
            VALUES(?,?,?,?,?,?)""",
            (op.product_id, *values),
        )
    else:
        listing = db.execute(
            "SELECT id FROM listings WHERE product_id=? AND marketplace=?",
            (op.product_id, op.marketplace),
        ).fetchone()
        if not listing:
            raise LookupError("Карточка товара на площадке не найдена.")
        cur = db.execute(
            """INSERT INTO sales
            (listing_id,sold_at,qty,unit_price_kop,source,external_id)
            VALUES(?,?,?,?,?,?)""",
            (listing[0], *values),
        )
        db.executemany(
            """INSERT INTO expenses
            (sale_id,occurred_at,category,amount_kop,source,external_id)
            VALUES(?,?,?,?,?,?)""",
            [
                (
                    cur.lastrowid,
                    op.timestamp,
                    category,
                    getattr(op, category),
                    source,
                    f"{op.external_id}:{category}",
                )
                for category in CATEGORIES
            ],
        )
    assert cur.lastrowid is not None
    return cur.lastrowid


def history(db: sqlite3.Connection, pid: int) -> Iterator[Movement]:
    records = db.execute(
        """
        SELECT received_at AS ts, 1 AS receipt, id, qty FROM receipts
        WHERE product_id=?
        UNION ALL
        SELECT sold_at, 0, s.id, s.qty FROM sales s
        JOIN listings l ON l.id=s.listing_id WHERE product_id=?
        ORDER BY ts, receipt DESC, id""",
        (pid, pid),
    )
    for ts, receipt, id_, qty in records:
        yield Movement(ts, bool(receipt), id_, qty)


def replace(db: sqlite3.Connection, pid: int, rows: list[tuple[int, int, int]]) -> None:
    db.execute(
        """DELETE FROM sale_allocations WHERE sale_id IN
        (SELECT s.id FROM sales s JOIN listings l ON l.id=s.listing_id
         WHERE l.product_id=?)""",
        (pid,),
    )
    db.executemany(
        "INSERT INTO sale_allocations(sale_id,receipt_id,qty) VALUES(?,?,?)", rows
    )


def turnover(db: sqlite3.Connection) -> int:
    # Верхняя граница любой суммы в отчёте, включая стоимость запасов.
    return db.execute("""SELECT
        COALESCE((SELECT SUM(qty*unit_cost_kop) FROM receipts),0) +
        COALESCE((SELECT SUM(qty*unit_price_kop) FROM sales),0) +
        COALESCE((SELECT SUM(ABS(amount_kop)) FROM expenses),0)""").fetchone()[0]
