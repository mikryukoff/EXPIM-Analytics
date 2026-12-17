import asyncio
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from backend.app.main import create_app

SALE = dict(
    kind="sale",
    product_id=1,
    marketplace="Ozon",
    date="2026-12-08",
    qty=1,
    price_kop=150000,
    external_id="new-sale",
)
RECEIPT = dict(
    kind="receipt",
    product_id=1,
    date="2026-12-01",
    qty=1,
    price_kop=40001,
    external_id="new-receipt",
)


@pytest.fixture
async def client(tmp_path: Path) -> AsyncIterator[AsyncClient]:
    app = create_app(tmp_path / "test.sqlite")
    async with (
        app.router.lifespan_context(app),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://127.0.0.1") as c,
    ):
        yield c


async def dashboard(client: AsyncClient, **params: str) -> dict:
    response = await client.get("/api/dashboard", params=params)
    assert response.status_code == 200, response.text
    return response.json()


async def test_shared_fifo(client: AsyncClient) -> None:
    data = await dashboard(client)
    first, second, _ = data["sales"]
    assert [a["cost_kop"] for a in first["allocations"]] == [80000, 100000]
    assert (first["cogs_kop"], second["cogs_kop"]) == (180000, 100000)
    assert (first["expenses_kop"], first["profit_kop"]) == (55000, 65000)
    assert [r["remaining"] for r in data["stock"]] == [0, 1, 3]


async def test_financial_totals(client: AsyncClient) -> None:
    data = await dashboard(client)
    assert data["totals"] == dict(
        revenue_kop=690000,
        cogs_kop=400000,
        expenses_kop=129000,
        profit_kop=161000,
        margin="23.33",
        stock_qty=4,
        stock_kop=280000,
    )
    assert data["expenses"] == dict(commission=69000, logistics=27000, ads=33000)

    def numbers(row: dict) -> tuple[int, ...]:
        return tuple(
            row[k] for k in ("revenue_kop", "cogs_kop", "expenses_kop", "profit_kop")
        )

    assert {r["marketplace"]: numbers(r) for r in data["markets"]} == {
        "Ozon": (540000, 300000, 99000, 141000),
        "Wildberries": (150000, 100000, 30000, 20000),
    }
    assert [
        (*numbers(r), r["stock_qty"], r["stock_kop"]) for r in data["products"]
    ] == [
        (450000, 280000, 85000, 85000, 1, 100000),
        (240000, 120000, 44000, 76000, 3, 180000),
    ]


@pytest.mark.parametrize(
    ("day", "qty"),
    [("2026-11-30", 1), ("2026-12-02", 2), ("2026-12-04", 2), ("2026-12-08", 2)],
)
async def test_shortage_rolls_back_history(
    client: AsyncClient, day: str, qty: int
) -> None:
    before = await dashboard(client)
    res = await client.post(
        "/api/operations", json={**SALE, "date": day, "qty": qty, "ads": 100}
    )
    assert res.status_code == 409
    assert "Недостаточно" in res.json()["message"]
    assert await dashboard(client) == before


async def test_period(client: AsyncClient) -> None:
    data = await dashboard(client, start="2026-12-06", end="2026-12-06")
    assert not data["receipts"]
    assert len(data["sales"]) == 1
    assert data["totals"]["cogs_kop"] == 100000
    assert data["totals"]["stock_kop"] == 400000
    assert (await dashboard(client, end="2026-12-04"))["totals"]["margin"] is None


async def test_backdate_and_idempotency(client: AsyncClient) -> None:
    for op in (RECEIPT, SALE):
        result = await client.post("/api/operations", json=op)
        assert result.is_success
        assert (await client.post("/api/operations", json=op)).json()[
            "id"
        ] == result.json()["id"]
        assert (
            await client.post("/api/operations", json={**op, "qty": 2})
        ).status_code == 409
    data = await dashboard(client)
    assert len(data["sales"]) == len(data["receipts"]) == 4
    assert data["sales"][0]["cogs_kop"] == 120001
    assert data["totals"]["stock_kop"] == 280000


async def test_concurrent_last_unit(client: AsyncClient) -> None:
    responses = await asyncio.gather(
        *(
            client.post("/api/operations", json={**SALE, "external_id": key})
            for key in ("key1", "key2")
        )
    )
    assert sorted(r.status_code for r in responses) == [200, 409]
    assert (await dashboard(client))["products"][0]["stock_qty"] == 0


@pytest.mark.parametrize(
    "changes",
    [
        {"qty": 0},
        {"qty": -1},
        {"qty": 1.2},
        {"qty": True},
        {"qty": "2"},
        {"qty": 10001},
        {"price_kop": -1},
        {"price_kop": 100000001},
        {"commission": -1},
        {"ads": 1.5},
        {"date": "2026-02-29"},
        {"date": 20261201},
        {"date": "2101-01-01"},
        {"product_id": 2**70},
        {"product_id": 999},
        {"marketplace": "WB"},
        {"external_id": ""},
        {"source": "demo"},
        {"profit_kop": 50000},
        {"kind": "receipt"},
        {"logistics": "control-secret"},
    ],
)
async def test_invalid_operation(client: AsyncClient, changes: dict) -> None:
    res = await client.post("/api/operations", json={**SALE, **changes})
    assert res.status_code == 422
    assert "control-secret" not in res.text
    assert (await dashboard(client))["totals"]["profit_kop"] == 161000


async def test_period_validation(client: AsyncClient) -> None:
    for query in ["start=2026-12-01&end=2026-11-30", "start=2026-13-01", "sort=price"]:
        assert (await client.get("/api/dashboard?" + query)).status_code == 422


async def test_local_access(client: AsyncClient) -> None:
    page = await client.get("/")
    assert "EXPIM Analytics" in page.text
    assert "default-src 'self'" in page.headers["Content-Security-Policy"]
    assert page.headers["X-Content-Type-Options"] == "nosniff"
    assert (
        await client.get("/api/dashboard", headers={"Host": "example.org"})
    ).status_code == 400
    for path in (
        "/data/expim.sqlite3",
        "/.env",
        "/backend/app/main.py",
        "/pyproject.toml",
        "/api/operations",
    ):
        assert (await client.get(path)).status_code == 404
    url = "/api/operations"
    assert (await client.post(url, content="{}")).status_code == 415
    assert (await client.post(url, json={"padding": "x" * 8200})).status_code == 413
    res = await client.post(url, json=SALE, headers={"Origin": "http://127.0.0.1:8900"})
    assert res.status_code == 403
    assert "access-control-allow-origin" not in res.headers
    assert len((await dashboard(client))["sales"]) == 3


async def test_zero_price_loss(client: AsyncClient) -> None:
    res = await client.post(
        "/api/operations", json={**SALE, "price_kop": 0, "commission": 17}
    )
    assert res.is_success
    data = await dashboard(client, start=SALE["date"])
    assert data["totals"]["profit_kop"] == -100017
    assert data["totals"]["margin"] is None
    assert data["sales"][0]["margin"] is None


async def test_same_day_and_retry(client: AsyncClient) -> None:
    receipt = {**RECEIPT, "date": SALE["date"]}
    assert (await client.post("/api/operations", json=receipt)).is_success
    op = {**SALE, "qty": 2, "commission": 99, "logistics": 50, "ads": 1}
    a, b = await asyncio.gather(
        *(client.post("/api/operations", json=op) for _ in range(2))
    )
    assert a.is_success and b.is_success and a.json() == b.json()
    data = await dashboard(client)
    assert len(data["sales"]) == 4
    sale = data["sales"][-1]
    assert [r["cost_kop"] for r in sale["allocations"]] == [100000, 40001]
    assert sale["expenses_kop"] == 150
    assert sale["profit_kop"] == 159849
    conflict = await client.post("/api/operations", json={**op, "ads": 2})
    assert conflict.status_code == 409
    assert await dashboard(client) == data


async def test_missing_product(client: AsyncClient) -> None:
    res = await client.post("/api/operations", json={**RECEIPT, "product_id": 42})
    assert res.status_code == 422
    assert len((await dashboard(client))["receipts"]) == 3


async def test_failed_backdate_does_not_consume_key(client: AsyncClient) -> None:
    op = {**SALE, "date": "2026-12-04", "qty": 2}
    failed = await client.post("/api/operations", json=op)
    assert failed.status_code == 409
    assert "06.12.2026" in failed.json()["message"]
    assert (await client.post("/api/operations", json=RECEIPT)).is_success
    assert (await client.post("/api/operations", json=op)).is_success
    data = await dashboard(client)
    assert data["products"][0]["stock_qty"] == 0
    assert [s["cogs_kop"] for s in data["sales"]] == [120001, 200000, 100000, 120000]


async def test_readiness(client: AsyncClient, tmp_path: Path) -> None:
    assert (await client.get("/ready")).status_code == 200
    assert (await client.get("/version")).status_code == 200
    (tmp_path / "test.sqlite").rename(tmp_path / "moved.sqlite")
    res = await client.get("/ready")
    assert res.status_code == 503
    assert res.json()["error"] == "storage_unavailable"
    assert not (tmp_path / "test.sqlite").exists()
