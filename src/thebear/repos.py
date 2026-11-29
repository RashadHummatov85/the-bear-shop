"""All SQL lives here. Services call these classes and never write SQL themselves."""

from .errors import NotFound

OPEN_ORDER = ("Confirmed", "Ready")          # stock is kept aside for these
OPEN_PO = ("Sent", "Partly received")        # still waiting for goods


def _one(row, what):
    if row is None:
        raise NotFound(what + " not found")
    return row


class ProductRepo:
    def __init__(self, con):
        self.con = con

    # one query that gives everything the stock pages need
    LEVELS_SQL = """
        SELECT p.*, s.name AS supplier_name,
          COALESCE((SELECT SUM(l.qty) FROM order_lines l
                    JOIN customer_orders o ON o.id = l.order_id
                    WHERE l.product_id = p.id AND o.status IN ('Confirmed', 'Ready')), 0) AS reserved,
          COALESCE((SELECT SUM(pl.qty_ordered - pl.qty_received) FROM po_lines pl
                    JOIN purchase_orders po ON po.id = pl.po_id
                    WHERE pl.product_id = p.id AND po.status IN ('Sent', 'Partly received')), 0) AS on_order
        FROM products p JOIN suppliers s ON s.id = p.supplier_id
    """

    def all_levels(self):
        return self.con.execute(self.LEVELS_SQL + " ORDER BY p.category, p.name").fetchall()

    def level(self, product_id):
        row = self.con.execute(self.LEVELS_SQL + " WHERE p.id = ?", (product_id,)).fetchone()
        return _one(row, "Product")

    def get(self, product_id):
        row = self.con.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        return _one(row, "Product")

    def categories(self):
        rows = self.con.execute("SELECT DISTINCT category FROM products ORDER BY category")
        return [r[0] for r in rows]

    def add(self, sku, name, category, unit, min_level, target_level, supplier_id):
        cur = self.con.execute(
            "INSERT INTO products (sku, name, category, unit, on_hand, min_level, target_level, supplier_id)"
            " VALUES (?, ?, ?, ?, 0, ?, ?, ?)",
            (sku, name, category, unit, min_level, target_level, supplier_id))
        return cur.lastrowid

    def sku_exists(self, sku):
        return self.con.execute("SELECT 1 FROM products WHERE sku = ?", (sku,)).fetchone() is not None

    def set_levels(self, product_id, min_level, target_level):
        self.con.execute("UPDATE products SET min_level = ?, target_level = ? WHERE id = ?",
                         (min_level, target_level, product_id))

    def change_on_hand(self, product_id, change):
        self.con.execute("UPDATE products SET on_hand = on_hand + ? WHERE id = ?", (change, product_id))


class MovementRepo:
    def __init__(self, con):
        self.con = con

    def add(self, product_id, change, reason, ref, at, user_id):
        self.con.execute(
            "INSERT INTO stock_movements (product_id, change, reason, ref, at, user_id) VALUES (?, ?, ?, ?, ?, ?)",
            (product_id, change, reason, ref, at, user_id))

    def for_product(self, product_id, limit=30):
        return self.con.execute(
            "SELECT m.*, u.name AS user_name FROM stock_movements m LEFT JOIN users u ON u.id = m.user_id"
            " WHERE m.product_id = ? ORDER BY m.at DESC, m.id DESC LIMIT ?", (product_id, limit)).fetchall()

    def last_count(self, product_id):
        return self.con.execute(
            "SELECT * FROM stock_movements WHERE product_id = ? AND reason = 'count'"
            " ORDER BY at DESC, id DESC LIMIT 1", (product_id,)).fetchone()


class PriceRepo:
    def __init__(self, con):
        self.con = con

    def current(self, product_id, day):
        return self.con.execute(
            "SELECT * FROM prices WHERE product_id = ? AND valid_from <= ?"
            " ORDER BY valid_from DESC, id DESC LIMIT 1", (product_id, day)).fetchone()

    def history(self, product_id):
        return self.con.execute(
            "SELECT pr.*, u.name AS user_name FROM prices pr LEFT JOIN users u ON u.id = pr.changed_by"
            " WHERE pr.product_id = ? ORDER BY pr.valid_from, pr.id", (product_id,)).fetchall()

    def on_day(self, product_id, day):
        return self.con.execute("SELECT * FROM prices WHERE product_id = ? AND valid_from = ?",
                                (product_id, day)).fetchone()

    def add(self, product_id, sell, cost, valid_from, user_id, note):
        self.con.execute(
            "INSERT INTO prices (product_id, sell_cents, cost_cents, valid_from, changed_by, note)"
            " VALUES (?, ?, ?, ?, ?, ?)", (product_id, sell, cost, valid_from, user_id, note))

    def replace(self, price_id, sell, cost, user_id, note):
        self.con.execute("UPDATE prices SET sell_cents = ?, cost_cents = ?, changed_by = ?, note = ? WHERE id = ?",
                         (sell, cost, user_id, note, price_id))

    def changed_between(self, start, end):
        # price rows that start inside the window and have an older row before them
        return self.con.execute(
            "SELECT pr.*, p.name AS product_name FROM prices pr JOIN products p ON p.id = pr.product_id"
            " WHERE pr.valid_from > ? AND pr.valid_from <= ?"
            " AND EXISTS (SELECT 1 FROM prices o WHERE o.product_id = pr.product_id AND o.valid_from < pr.valid_from)"
            " ORDER BY pr.valid_from DESC", (start, end)).fetchall()


class CustomerRepo:
    def __init__(self, con):
        self.con = con

    def find_or_add(self, name, phone):
        row = None
        if phone:
            row = self.con.execute("SELECT * FROM customers WHERE phone = ?", (phone,)).fetchone()
        if row is None:
            row = self.con.execute("SELECT * FROM customers WHERE name = ? AND phone IS ?",
                                   (name, phone or None)).fetchone()
        if row:
            return row["id"]
        return self.con.execute("INSERT INTO customers (name, phone) VALUES (?, ?)",
                                (name, phone or None)).lastrowid


class OrderRepo:
    def __init__(self, con):
        self.con = con

    def add(self, customer_id, created_at, pickup_date, note, user_id):
        return self.con.execute(
            "INSERT INTO customer_orders (customer_id, status, created_at, pickup_date, note, created_by)"
            " VALUES (?, 'New', ?, ?, ?, ?)", (customer_id, created_at, pickup_date, note, user_id)).lastrowid

    def get(self, order_id):
        row = self.con.execute(
            "SELECT o.*, c.name AS customer_name, c.phone AS customer_phone FROM customer_orders o"
            " JOIN customers c ON c.id = o.customer_id WHERE o.id = ?", (order_id,)).fetchone()
        return _one(row, "Order")

    def all(self, status=None):
        sql = ("SELECT o.*, c.name AS customer_name,"
               " (SELECT COALESCE(SUM(qty * unit_price_cents), 0) FROM order_lines WHERE order_id = o.id) AS total,"
               " (SELECT COUNT(*) FROM order_lines WHERE order_id = o.id) AS line_count"
               " FROM customer_orders o JOIN customers c ON c.id = o.customer_id")
        if status:
            return self.con.execute(sql + " WHERE o.status = ? ORDER BY o.created_at DESC", (status,)).fetchall()
        return self.con.execute(sql + " ORDER BY o.created_at DESC").fetchall()

    def count_by_status(self):
        rows = self.con.execute("SELECT status, COUNT(*) FROM customer_orders GROUP BY status")
        return {r[0]: r[1] for r in rows}

    def lines(self, order_id):
        return self.con.execute(
            "SELECT l.*, p.name AS product_name, p.sku, p.unit, p.category,"
            " COALESCE((SELECT SUM(r.qty) FROM returns r WHERE r.order_line_id = l.id), 0) AS returned"
            " FROM order_lines l JOIN products p ON p.id = l.product_id WHERE l.order_id = ? ORDER BY l.id",
            (order_id,)).fetchall()

    def line(self, line_id):
        row = self.con.execute(
            "SELECT l.*, COALESCE((SELECT SUM(r.qty) FROM returns r WHERE r.order_line_id = l.id), 0) AS returned"
            " FROM order_lines l WHERE l.id = ?", (line_id,)).fetchone()
        return _one(row, "Order line")

    def find_line(self, order_id, product_id):
        return self.con.execute("SELECT * FROM order_lines WHERE order_id = ? AND product_id = ?",
                                (order_id, product_id)).fetchone()

    def add_line(self, order_id, product_id, qty, unit_price):
        self.con.execute("INSERT INTO order_lines (order_id, product_id, qty, unit_price_cents) VALUES (?, ?, ?, ?)",
                         (order_id, product_id, qty, unit_price))

    def set_line_qty(self, line_id, qty):
        self.con.execute("UPDATE order_lines SET qty = ? WHERE id = ?", (qty, line_id))

    def remove_line(self, line_id):
        self.con.execute("DELETE FROM order_lines WHERE id = ?", (line_id,))

    def set_status(self, order_id, status):
        self.con.execute("UPDATE customer_orders SET status = ? WHERE id = ?", (status, order_id))

    def add_event(self, order_id, from_status, to_status, at, user_id, note=None):
        self.con.execute(
            "INSERT INTO order_events (order_id, from_status, to_status, at, user_id, note) VALUES (?, ?, ?, ?, ?, ?)",
            (order_id, from_status, to_status, at, user_id, note))

    def events(self, order_id):
        return self.con.execute(
            "SELECT e.*, u.name AS user_name FROM order_events e LEFT JOIN users u ON u.id = e.user_id"
            " WHERE e.order_id = ? ORDER BY e.at, e.id", (order_id,)).fetchall()

    def step_at(self, order_id, status):
        """When the order last moved to this status (None if never)."""
        row = self.con.execute("SELECT at FROM order_events WHERE order_id = ? AND to_status = ?"
                               " ORDER BY at DESC LIMIT 1", (order_id, status)).fetchone()
        return row["at"] if row else None

    def completed_at(self, order_id):
        return self.step_at(order_id, "Completed")

    def add_return(self, line_id, qty, reason, back_to_shelf, refund, at, user_id):
        self.con.execute(
            "INSERT INTO returns (order_line_id, qty, reason, back_to_shelf, refund_cents, at, user_id)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)", (line_id, qty, reason, int(back_to_shelf), refund, at, user_id))

    def returns(self, order_id):
        return self.con.execute(
            "SELECT r.*, p.name AS product_name, u.name AS user_name FROM returns r"
            " JOIN order_lines l ON l.id = r.order_line_id JOIN products p ON p.id = l.product_id"
            " LEFT JOIN users u ON u.id = r.user_id WHERE l.order_id = ? ORDER BY r.at", (order_id,)).fetchall()

    def sales_between(self, start, end):
        row = self.con.execute(
            "SELECT COALESCE(SUM(l.qty * l.unit_price_cents), 0) FROM order_lines l"
            " JOIN order_events e ON e.order_id = l.order_id AND e.to_status = 'Completed'"
            " WHERE e.at >= ? AND e.at < ?", (start, end)).fetchone()
        refunds = self.con.execute("SELECT COALESCE(SUM(refund_cents), 0) FROM returns WHERE at >= ? AND at < ?",
                                   (start, end)).fetchone()
        return row[0] - refunds[0]


class PurchaseRepo:
    def __init__(self, con):
        self.con = con

    def add(self, supplier_id, sent_at, expected_date, note, user_id):
        return self.con.execute(
            "INSERT INTO purchase_orders (supplier_id, status, sent_at, expected_date, note, created_by)"
            " VALUES (?, 'Sent', ?, ?, ?, ?)", (supplier_id, sent_at, expected_date, note, user_id)).lastrowid

    def add_line(self, po_id, product_id, qty, unit_cost):
        self.con.execute("INSERT INTO po_lines (po_id, product_id, qty_ordered, unit_cost_cents) VALUES (?, ?, ?, ?)",
                         (po_id, product_id, qty, unit_cost))

    def get(self, po_id):
        row = self.con.execute(
            "SELECT po.*, s.name AS supplier_name, s.phone AS supplier_phone FROM purchase_orders po"
            " JOIN suppliers s ON s.id = po.supplier_id WHERE po.id = ?", (po_id,)).fetchone()
        return _one(row, "Supplier order")

    def all(self, statuses=None):
        sql = ("SELECT po.*, s.name AS supplier_name,"
               " (SELECT SUM(qty_ordered * unit_cost_cents) FROM po_lines WHERE po_id = po.id) AS total,"
               " (SELECT SUM(qty_ordered) FROM po_lines WHERE po_id = po.id) AS qty_ordered,"
               " (SELECT SUM(qty_received) FROM po_lines WHERE po_id = po.id) AS qty_received"
               " FROM purchase_orders po JOIN suppliers s ON s.id = po.supplier_id")
        if statuses:
            marks = ",".join("?" * len(statuses))
            return self.con.execute(sql + " WHERE po.status IN (%s) ORDER BY po.expected_date" % marks,
                                    tuple(statuses)).fetchall()
        return self.con.execute(sql + " ORDER BY po.sent_at DESC").fetchall()

    def lines(self, po_id):
        return self.con.execute(
            "SELECT pl.*, p.name AS product_name, p.sku, p.unit, p.category FROM po_lines pl"
            " JOIN products p ON p.id = pl.product_id WHERE pl.po_id = ? ORDER BY pl.id", (po_id,)).fetchall()

    def set_status(self, po_id, status):
        self.con.execute("UPDATE purchase_orders SET status = ? WHERE id = ?", (status, po_id))

    def add_delivery(self, po_id, at, user_id, note):
        return self.con.execute("INSERT INTO deliveries (po_id, received_at, user_id, note) VALUES (?, ?, ?, ?)",
                                (po_id, at, user_id, note)).lastrowid

    def add_delivery_line(self, delivery_id, line_id, received, rejected):
        self.con.execute(
            "INSERT INTO delivery_lines (delivery_id, po_line_id, qty_received, qty_rejected) VALUES (?, ?, ?, ?)",
            (delivery_id, line_id, received, rejected))
        self.con.execute("UPDATE po_lines SET qty_received = qty_received + ?, qty_rejected = qty_rejected + ?"
                         " WHERE id = ?", (received, rejected, line_id))

    def deliveries(self, po_id):
        return self.con.execute(
            "SELECT d.*, u.name AS user_name,"
            " (SELECT SUM(qty_received) FROM delivery_lines WHERE delivery_id = d.id) AS received,"
            " (SELECT SUM(qty_rejected) FROM delivery_lines WHERE delivery_id = d.id) AS rejected"
            " FROM deliveries d LEFT JOIN users u ON u.id = d.user_id WHERE d.po_id = ? ORDER BY d.received_at",
            (po_id,)).fetchall()


class SupplierRepo:
    def __init__(self, con):
        self.con = con

    def all(self):
        return self.con.execute(
            "SELECT s.*, (SELECT COUNT(*) FROM products WHERE supplier_id = s.id) AS product_count"
            " FROM suppliers s ORDER BY s.name").fetchall()

    def get(self, supplier_id):
        row = self.con.execute("SELECT * FROM suppliers WHERE id = ?", (supplier_id,)).fetchone()
        return _one(row, "Supplier")

    def add(self, name, contact, phone, lead_days):
        return self.con.execute("INSERT INTO suppliers (name, contact, phone, lead_days) VALUES (?, ?, ?, ?)",
                                (name, contact, phone, lead_days)).lastrowid

    def name_exists(self, name):
        return self.con.execute("SELECT 1 FROM suppliers WHERE lower(name) = lower(?)",
                                (name,)).fetchone() is not None


class UserRepo:
    def __init__(self, con):
        self.con = con

    def by_email(self, email):
        return self.con.execute("SELECT * FROM users WHERE lower(email) = lower(?)", (email,)).fetchone()

    def get(self, user_id):
        return self.con.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

    def add(self, email, name, role, password_hash):
        return self.con.execute("INSERT INTO users (email, name, role, password_hash) VALUES (?, ?, ?, ?)",
                                (email, name, role, password_hash)).lastrowid
