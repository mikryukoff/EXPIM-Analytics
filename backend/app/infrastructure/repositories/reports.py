import sqlite3
from typing import Any

from backend.app.infrastructure.db.database import SQL_DIR

type Row = dict[str, Any]
type Bounds = dict[str, str]


def groups(db: sqlite3.Connection, bounds: Bounds) -> list[Row]:
    sql = (SQL_DIR / "report.sql").read_text(encoding="utf8")
    return [dict(r) for r in db.execute(sql, bounds)]


def catalog(db: sqlite3.Connection) -> list[Row]:
    return [dict(r) for r in db.execute("SELECT id,name FROM products ORDER BY id")]


def listings(db: sqlite3.Connection) -> list[Row]:
    return [
        dict(r)
        for r in db.execute("SELECT product_id,marketplace FROM listings ORDER BY id")
    ]


def stock(db: sqlite3.Connection, bounds: Bounds) -> list[Row]:
    return [
        dict(r)
        for r in db.execute(
            """
        WITH used AS (
            SELECT receipt_id, SUM(a.qty) AS qty
            FROM sale_allocations a JOIN sales s ON s.id=a.sale_id
            WHERE s.sold_at<:end GROUP BY receipt_id
        )
        SELECT r.id, r.product_id, substr(r.received_at,1,10) AS date,
               r.qty, r.unit_cost_kop AS price_kop, r.qty*r.unit_cost_kop AS cost_kop,
               r.qty-COALESCE(u.qty,0) AS remaining,
               (r.qty-COALESCE(u.qty,0))*r.unit_cost_kop AS stock_kop
        FROM receipts r LEFT JOIN used u ON u.receipt_id=r.id
        WHERE r.received_at<:end ORDER BY r.received_at,r.id""",
            bounds,
        )
    ]


def sales(db: sqlite3.Connection, bounds: Bounds) -> list[Row]:
    rows: dict[int, Row] = {
        r["id"]: dict(r, allocations=[], commission=0, logistics=0, ads=0)
        for r in db.execute(
            """
        SELECT s.id,l.product_id,l.marketplace,substr(s.sold_at,1,10) AS date,
               s.qty, s.unit_price_kop AS price_kop
        FROM sales s JOIN listings l ON l.id=s.listing_id
        WHERE s.sold_at>=:start AND s.sold_at<:end ORDER BY s.sold_at,s.id""",
            bounds,
        )
    }
    for r in db.execute(
        """
        SELECT a.sale_id,r.id AS receipt_id,substr(r.received_at,1,10) AS date,
               a.qty,r.unit_cost_kop AS price_kop,a.qty*r.unit_cost_kop AS cost_kop
        FROM sale_allocations a JOIN sales s ON s.id=a.sale_id
        JOIN receipts r ON r.id=a.receipt_id
        WHERE s.sold_at>=:start AND s.sold_at<:end ORDER BY r.received_at,r.id""",
        bounds,
    ):
        rows[r["sale_id"]]["allocations"].append(dict(r))
    for sale_id, category, amount in db.execute(
        """
        SELECT sale_id,category,SUM(amount_kop) FROM expenses
        WHERE occurred_at>=:start AND occurred_at<:end GROUP BY sale_id,category""",
        bounds,
    ):
        rows[sale_id][category] = amount
    return list(rows.values())
