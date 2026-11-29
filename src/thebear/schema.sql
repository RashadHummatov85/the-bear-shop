-- THE BEAR shop database (SQLite)
-- money is stored in cents, dates as ISO text

CREATE TABLE users (
    id            INTEGER PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE,
    name          TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('owner', 'assistant')),
    password_hash TEXT NOT NULL
);

CREATE TABLE suppliers (
    id        INTEGER PRIMARY KEY,
    name      TEXT NOT NULL UNIQUE,
    contact   TEXT,
    phone     TEXT,
    lead_days INTEGER NOT NULL DEFAULT 2 CHECK (lead_days >= 0)
);

CREATE TABLE products (
    id           INTEGER PRIMARY KEY,
    sku          TEXT NOT NULL UNIQUE,
    name         TEXT NOT NULL,
    category     TEXT NOT NULL,
    unit         TEXT NOT NULL,
    on_hand      INTEGER NOT NULL DEFAULT 0 CHECK (on_hand >= 0),
    min_level    INTEGER NOT NULL CHECK (min_level >= 0),
    target_level INTEGER NOT NULL,
    supplier_id  INTEGER NOT NULL REFERENCES suppliers(id),
    CHECK (target_level > min_level)
);

-- every price change is a new row, so old prices stay visible
CREATE TABLE prices (
    id         INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id),
    sell_cents INTEGER NOT NULL CHECK (sell_cents > 0),
    cost_cents INTEGER NOT NULL CHECK (cost_cents > 0),
    valid_from TEXT NOT NULL,
    changed_by INTEGER REFERENCES users(id),
    note       TEXT
);

CREATE TABLE customers (
    id    INTEGER PRIMARY KEY,
    name  TEXT NOT NULL,
    phone TEXT
);

CREATE TABLE customer_orders (
    id          INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    status      TEXT NOT NULL CHECK (status IN ('New', 'Confirmed', 'Ready', 'Completed', 'Cancelled', 'Returned')),
    created_at  TEXT NOT NULL,
    pickup_date TEXT,
    note        TEXT,
    created_by  INTEGER REFERENCES users(id)
);

-- unit price is copied from the price list when the line is added,
-- so later price changes do not change old orders
CREATE TABLE order_lines (
    id               INTEGER PRIMARY KEY,
    order_id         INTEGER NOT NULL REFERENCES customer_orders(id),
    product_id       INTEGER NOT NULL REFERENCES products(id),
    qty              INTEGER NOT NULL CHECK (qty > 0),
    unit_price_cents INTEGER NOT NULL CHECK (unit_price_cents > 0),
    UNIQUE (order_id, product_id)
);

CREATE TABLE order_events (
    id          INTEGER PRIMARY KEY,
    order_id    INTEGER NOT NULL REFERENCES customer_orders(id),
    from_status TEXT,
    to_status   TEXT NOT NULL,
    at          TEXT NOT NULL,
    user_id     INTEGER REFERENCES users(id),
    note        TEXT
);

CREATE TABLE returns (
    id            INTEGER PRIMARY KEY,
    order_line_id INTEGER NOT NULL REFERENCES order_lines(id),
    qty           INTEGER NOT NULL CHECK (qty > 0),
    reason        TEXT NOT NULL,
    back_to_shelf INTEGER NOT NULL CHECK (back_to_shelf IN (0, 1)),
    refund_cents  INTEGER NOT NULL,
    at            TEXT NOT NULL,
    user_id       INTEGER REFERENCES users(id)
);

CREATE TABLE purchase_orders (
    id            INTEGER PRIMARY KEY,
    supplier_id   INTEGER NOT NULL REFERENCES suppliers(id),
    status        TEXT NOT NULL CHECK (status IN ('Sent', 'Partly received', 'Received', 'Closed', 'Cancelled')),
    sent_at       TEXT NOT NULL,
    expected_date TEXT NOT NULL,
    note          TEXT,
    created_by    INTEGER REFERENCES users(id)
);

CREATE TABLE po_lines (
    id              INTEGER PRIMARY KEY,
    po_id           INTEGER NOT NULL REFERENCES purchase_orders(id),
    product_id      INTEGER NOT NULL REFERENCES products(id),
    qty_ordered     INTEGER NOT NULL CHECK (qty_ordered > 0),
    qty_received    INTEGER NOT NULL DEFAULT 0 CHECK (qty_received >= 0),
    qty_rejected    INTEGER NOT NULL DEFAULT 0 CHECK (qty_rejected >= 0),
    unit_cost_cents INTEGER NOT NULL CHECK (unit_cost_cents > 0),
    UNIQUE (po_id, product_id),
    CHECK (qty_received <= qty_ordered)
);

-- one row per delivery that arrives (an order can come in several parts)
CREATE TABLE deliveries (
    id          INTEGER PRIMARY KEY,
    po_id       INTEGER NOT NULL REFERENCES purchase_orders(id),
    received_at TEXT NOT NULL,
    user_id     INTEGER REFERENCES users(id),
    note        TEXT
);

CREATE TABLE delivery_lines (
    id           INTEGER PRIMARY KEY,
    delivery_id  INTEGER NOT NULL REFERENCES deliveries(id),
    po_line_id   INTEGER NOT NULL REFERENCES po_lines(id),
    qty_received INTEGER NOT NULL CHECK (qty_received >= 0),
    qty_rejected INTEGER NOT NULL DEFAULT 0 CHECK (qty_rejected >= 0)
);

-- history of every stock change (sale, delivery, return, count)
CREATE TABLE stock_movements (
    id         INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id),
    change     INTEGER NOT NULL,
    reason     TEXT NOT NULL CHECK (reason IN ('sale', 'delivery', 'return', 'count', 'start')),
    ref        TEXT,
    at         TEXT NOT NULL,
    user_id    INTEGER REFERENCES users(id)
);

CREATE INDEX idx_prices_product ON prices (product_id, valid_from);
CREATE INDEX idx_lines_order ON order_lines (order_id);
CREATE INDEX idx_po_lines_po ON po_lines (po_id);
CREATE INDEX idx_moves_product ON stock_movements (product_id, at);
