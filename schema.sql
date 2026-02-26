-- ============================================================
-- Business Intelligence Dashboard — SQLite Schema
-- ============================================================

CREATE TABLE IF NOT EXISTS customers (
    customer_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL,
    email         TEXT,
    region        TEXT    NOT NULL,   -- North, South, East, West
    segment       TEXT    NOT NULL,   -- Consumer, Corporate, SMB
    signup_date   DATE    NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    product_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL,
    category      TEXT    NOT NULL,   -- Electronics, Furniture, Office Supplies, Clothing, Food
    unit_price    REAL    NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    order_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id   INTEGER NOT NULL REFERENCES customers(customer_id),
    order_date    DATE    NOT NULL,
    region        TEXT    NOT NULL,
    status        TEXT    NOT NULL DEFAULT 'Completed'  -- Completed, Returned, Pending
);

CREATE TABLE IF NOT EXISTS order_items (
    item_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id      INTEGER NOT NULL REFERENCES orders(order_id),
    product_id    INTEGER NOT NULL REFERENCES products(product_id),
    quantity      INTEGER NOT NULL,
    discount      REAL    NOT NULL DEFAULT 0.0   -- fraction, e.g. 0.10 = 10%
);

-- Indexes for query performance
CREATE INDEX IF NOT EXISTS idx_orders_date      ON orders(order_date);
CREATE INDEX IF NOT EXISTS idx_orders_region    ON orders(region);
CREATE INDEX IF NOT EXISTS idx_items_order      ON order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_items_product    ON order_items(product_id);
