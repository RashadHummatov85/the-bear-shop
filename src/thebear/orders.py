from datetime import datetime, timedelta

from .errors import ShopError
from .prices import PriceService, _parse_day
from .repos import CustomerRepo, MovementRepo, OrderRepo, ProductRepo
from .stock import StockService, _whole_number

RETURN_DAYS = 14
PICKUP_DAYS = 3     # CR-01: after this many days a Ready order counts as not picked up

# which status can follow which (the order lifecycle)
NEXT = {
    "New": ("Confirmed", "Cancelled"),
    "Confirmed": ("Ready", "Cancelled"),
    "Ready": ("Completed", "Cancelled"),
    "Completed": ("Returned",),
    "Cancelled": (),
    "Returned": (),
}

# button text for each step
ACTIONS = {
    "Confirmed": "Confirm order",
    "Ready": "Packed, ready for pickup",
    "Completed": "Picked up and paid",
    "Cancelled": "Cancel order",
}


def can_move(current, new):
    return new in NEXT.get(current, ())


class OrderService:
    def __init__(self, con, clock):
        self.con = con
        self.clock = clock
        self.orders = OrderRepo(con)
        self.customers = CustomerRepo(con)
        self.products = ProductRepo(con)
        self.moves = MovementRepo(con)
        self.prices = PriceService(con, clock)
        self.stock = StockService(con, clock)

    def _now(self):
        return self.clock.now().isoformat(sep=" ")

    # ---- making and editing orders ----

    def create(self, customer_name, phone, items, user_id, pickup_date=None, note=None):
        """items: list of (product_id, qty). The order starts as New."""
        name = (customer_name or "").strip()
        if not name:
            raise ShopError("Customer name is needed.")
        items = [(int(p), _whole_number(q, "Amount")) for p, q in items if str(q).strip() not in ("", "0")]
        if not items:
            raise ShopError("Add at least one item to the order.")
        if pickup_date:
            if _parse_day(pickup_date) < self.clock.today():
                raise ShopError("Pickup day cannot be in the past.")
        with self.con:
            customer_id = self.customers.find_or_add(name, (phone or "").strip())
            order_id = self.orders.add(customer_id, self._now(), pickup_date or None, note or None, user_id)
            self.orders.add_event(order_id, None, "New", self._now(), user_id)
            for product_id, qty in items:
                self._add_line(order_id, product_id, qty)
        return order_id

    def _add_line(self, order_id, product_id, qty):
        if qty <= 0:
            raise ShopError("Amount must be at least 1.")
        self.products.get(product_id)
        old = self.orders.find_line(order_id, product_id)
        if old:
            self.orders.set_line_qty(old["id"], old["qty"] + qty)
        else:
            self.orders.add_line(order_id, product_id, qty, self.prices.sell_price(product_id))

    def add_item(self, order_id, product_id, qty):
        order = self.orders.get(order_id)
        if order["status"] != "New":
            raise ShopError("Items can only be changed while the order is New.")
        with self.con:
            self._add_line(order_id, int(product_id), _whole_number(qty, "Amount"))

    def remove_item(self, order_id, line_id):
        order = self.orders.get(order_id)
        if order["status"] != "New":
            raise ShopError("Items can only be changed while the order is New.")
        line = self.orders.line(line_id)
        if line["order_id"] != order_id:
            raise ShopError("This line is not part of the order.")
        if len(self.orders.lines(order_id)) == 1:
            raise ShopError("An order needs at least one item. Cancel the order instead.")
        with self.con:
            self.orders.remove_line(line_id)

    # ---- lifecycle ----

    def move(self, order_id, new_status, user_id, note=None):
        order = self.orders.get(order_id)
        old = order["status"]
        if new_status == "Returned" or not can_move(old, new_status):
            raise ShopError("An order that is %s cannot become %s." % (old, new_status))
        lines = self.orders.lines(order_id)
        with self.con:
            if new_status == "Confirmed":
                self._check_enough_stock(lines)
            if new_status == "Completed":
                self._take_from_shelf(order_id, lines, user_id)
            self.orders.set_status(order_id, new_status)
            self.orders.add_event(order_id, old, new_status, self._now(), user_id, note)

    def _check_enough_stock(self, lines):
        short = []
        for line in lines:
            item = self.stock.item(line["product_id"])
            if line["qty"] > item["available"]:
                short.append("%s (wanted %d, free %d)" % (item["name"], line["qty"], item["available"]))
        if short:
            raise ShopError("Not enough in stock: " + ", ".join(short) + ".")

    def _take_from_shelf(self, order_id, lines, user_id):
        for line in lines:
            product = self.products.get(line["product_id"])
            if product["on_hand"] < line["qty"]:
                raise ShopError("Stock count for %s is lower than this order. Count it again first." % product["name"])
            self.products.change_on_hand(line["product_id"], -line["qty"])
            self.moves.add(line["product_id"], -line["qty"], "sale", "order #%d" % order_id, self._now(), user_id)

    # ---- returns ----

    def return_item(self, order_id, line_id, qty, reason, back_to_shelf, user_id):
        order = self.orders.get(order_id)
        if order["status"] != "Completed":
            raise ShopError("Only picked-up orders can have returns.")
        done_at = datetime.fromisoformat(self.orders.completed_at(order_id))
        if self.clock.now() - done_at > timedelta(days=RETURN_DAYS):
            raise ShopError("Returns are only possible within %d days after pickup." % RETURN_DAYS)
        line = self.orders.line(line_id)
        if line["order_id"] != order_id:
            raise ShopError("This line is not part of the order.")
        qty = _whole_number(qty, "Amount")
        left = line["qty"] - line["returned"]
        if qty < 1:
            raise ShopError("Return at least 1.")
        if qty > left:
            raise ShopError("Only %d can still be returned for this item." % left)
        reason = (reason or "").strip()
        if not reason:
            raise ShopError("Write why the item came back.")
        refund = qty * line["unit_price_cents"]
        with self.con:
            self.orders.add_return(line_id, qty, reason, back_to_shelf, refund, self._now(), user_id)
            if back_to_shelf:
                self.products.change_on_hand(line["product_id"], qty)
                self.moves.add(line["product_id"], qty, "return", "order #%d" % order_id, self._now(), user_id)
            if all(l["qty"] == l["returned"] for l in self.orders.lines(order_id)):
                self.orders.set_status(order_id, "Returned")
                self.orders.add_event(order_id, "Completed", "Returned", self._now(), user_id, "everything returned")
        return refund

    def can_return(self, order_id):
        order = self.orders.get(order_id)
        if order["status"] != "Completed":
            return False
        done_at = datetime.fromisoformat(self.orders.completed_at(order_id))
        return self.clock.now() - done_at <= timedelta(days=RETURN_DAYS)

    # ---- reading ----

    def detail(self, order_id):
        order = dict(self.orders.get(order_id))
        lines = [dict(l) for l in self.orders.lines(order_id)]
        for l in lines:
            l["total"] = l["qty"] * l["unit_price_cents"]
            l["left_to_return"] = l["qty"] - l["returned"]
        returns = self.orders.returns(order_id)
        order["total"] = sum(l["total"] for l in lines)
        order["refunded"] = sum(r["refund_cents"] for r in returns)
        order["next"] = [s for s in NEXT[order["status"]] if s != "Returned"]
        order["can_return"] = self.can_return(order_id)
        return order, lines, self.orders.events(order_id), returns

    def list(self, status=None):
        late = {o["id"] for o in self.not_picked_up()}
        rows = []
        for r in self.orders.all(status):
            item = dict(r)
            item["not_picked_up"] = item["id"] in late
            rows.append(item)
        return rows

    def not_picked_up(self, days=PICKUP_DAYS):
        """Ready orders that are waiting longer than `days` (CR-01).
        The shop calls the customer or cancels the order to free the units."""
        late = []
        for r in self.orders.all("Ready"):
            ready_at = datetime.fromisoformat(self.orders.step_at(r["id"], "Ready"))
            waiting = self.clock.now() - ready_at
            if waiting > timedelta(days=days):
                item = dict(r)
                item["days_waiting"] = waiting.days
                late.append(item)
        return late

    def open_count(self):
        counts = self.orders.count_by_status()
        return sum(counts.get(s, 0) for s in ("New", "Confirmed", "Ready")), counts

    def sales_last_days(self, days=7):
        end = self.clock.now() + timedelta(seconds=1)
        start = self.clock.now() - timedelta(days=days)
        return self.orders.sales_between(start.isoformat(sep=" "), end.isoformat(sep=" "))
