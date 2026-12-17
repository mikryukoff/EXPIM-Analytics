-- SQLite. Включать foreign_keys при каждом подключении.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    sku TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL
) STRICT;

CREATE TABLE IF NOT EXISTS listings (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id),
    marketplace TEXT NOT NULL,
    external_sku TEXT NOT NULL,
    UNIQUE (marketplace, external_sku)
) STRICT;

-- Одна строка поступления образует одну партию.
CREATE TABLE IF NOT EXISTS receipts (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id),
    received_at TEXT NOT NULL,
    qty INTEGER NOT NULL CHECK (qty > 0),
    unit_cost_kop INTEGER NOT NULL CHECK (unit_cost_kop >= 0),
    source TEXT NOT NULL,
    external_id TEXT NOT NULL,
    UNIQUE (source, external_id)
) STRICT;

CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY,
    listing_id INTEGER NOT NULL REFERENCES listings(id),
    sold_at TEXT NOT NULL,
    qty INTEGER NOT NULL CHECK (qty > 0),
    unit_price_kop INTEGER NOT NULL CHECK (unit_price_kop >= 0),
    source TEXT NOT NULL,
    external_id TEXT NOT NULL,
    UNIQUE (source, external_id)
) STRICT;

CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY,
    sale_id INTEGER NOT NULL REFERENCES sales(id),
    occurred_at TEXT NOT NULL,
    category TEXT NOT NULL,
    amount_kop INTEGER NOT NULL, -- отрицательная сумма сторнирует расход
    source TEXT NOT NULL,
    external_id TEXT NOT NULL,
    UNIQUE (source, external_id)
) STRICT;

-- Резерв для будущей реализации возвратов. В MVP записи не создаются.
CREATE TABLE IF NOT EXISTS sale_returns (
    id INTEGER PRIMARY KEY,
    sale_id INTEGER NOT NULL REFERENCES sales(id),
    returned_at TEXT NOT NULL,
    qty INTEGER NOT NULL CHECK (qty > 0),
    refund_kop INTEGER NOT NULL CHECK (refund_kop >= 0),
    source TEXT NOT NULL,
    external_id TEXT NOT NULL,
    UNIQUE (source, external_id)
) STRICT;

-- Производные данные. Стоимость единицы берётся из receipts.
CREATE TABLE IF NOT EXISTS sale_allocations (
    sale_id INTEGER NOT NULL REFERENCES sales(id),
    receipt_id INTEGER NOT NULL REFERENCES receipts(id),
    qty INTEGER NOT NULL CHECK (qty > 0),
    PRIMARY KEY (sale_id, receipt_id)
) STRICT;

-- Резерв для восстановления партий при возвратах.
CREATE TABLE IF NOT EXISTS return_allocations (
    return_id INTEGER NOT NULL REFERENCES sale_returns(id),
    receipt_id INTEGER NOT NULL REFERENCES receipts(id),
    qty INTEGER NOT NULL CHECK (qty > 0),
    PRIMARY KEY (return_id, receipt_id)
) STRICT;

CREATE INDEX IF NOT EXISTS receipts_fifo ON receipts(product_id, received_at, id);
CREATE INDEX IF NOT EXISTS listings_product ON listings(product_id);
CREATE INDEX IF NOT EXISTS sales_time ON sales(listing_id, sold_at, id);
CREATE INDEX IF NOT EXISTS expenses_sale ON expenses(sale_id, occurred_at);
CREATE INDEX IF NOT EXISTS returns_sale ON sale_returns(sale_id, returned_at);
