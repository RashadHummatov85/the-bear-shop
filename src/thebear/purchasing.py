from datetime import date, timedelta

from .errors import ShopError
from .prices import PriceService
from .repos import MovementRepo, ProductRepo, PurchaseRepo, SupplierRepo
from .stock import StockService, _whole_number

OPEN = ("Sent", "Partly received")


class PurchaseService:
    def __init__(self, con, clock):
        self.con = con
        self.clock = clock
        self.orders = PurchaseRepo(con)
        self.suppliers = SupplierRepo(con)
        self.products = ProductRepo(con)
        self.moves = MovementRepo(con)
        self.stock = StockService(con, clock)
        self.prices = PriceService(con, clock)

    def _now(self):
        return self.clock.now().isoformat(sep=" ")

    # ---- what to buy ----

    def shopping_list(self):
        """Low items grouped by supplier, with the amount that fills them back to target."""
        tickets = {}
        for item in self.stock.levels():
            if item["to_buy"] <= 0:
                continue
            t = tickets.setdefault(item["supplier_id"], {
                "supplier_id": item["supplier_id"], "supplier_name": item["supplier_name"],
                "lines": [], "total": 0})
            item["line_total"] = item["to_buy"] * (item["cost_cents"] or 0)
            item["cost_change"] = self.prices.cost_change(item["id"])
            t["lines"].append(item)
            t["total"] += item["line_total"]
        for t in tickets.values():
            s = self.suppliers.get(t["supplier_id"])
            t["lead_days"] = s["lead_days"]
            t["arrives"] = self.clock.today() + timedelta(days=s["lead_days"])
        return sorted(tickets.values(), key=lambda t: -len(t["lines"]))

    def supplier_items(self, supplier_id, chosen=None):
        """All items of a supplier with an amount to put in the order form.
        Low items get the shopping-list amount. An item the owner picked on purpose
        ('Order more') gets enough to reach the target even if some is still on the way,
        for example when that delivery is late."""
        items = [i for i in self.stock.levels() if i["supplier_id"] == supplier_id]
        for i in items:
            i["chosen"] = i["id"] == chosen
            i["suggest"] = i["to_buy"]
            if i["chosen"] and not i["to_buy"]:
                i["suggest"] = max(i["target_level"] - i["available"], 1)
        return items

    # ---- sending ----

    def send(self, supplier_id, items, user_id, note=None):
        """items: list of (product_id, qty). Sends the order at once (status Sent)."""
        supplier = self.suppliers.get(supplier_id)
        clean = []
        for product_id, qty in items:
            if str(qty).strip() in ("", "0"):
                continue
            qty = _whole_number(qty, "Amount")
            if qty < 0:
                raise ShopError("Amount cannot be below 0.")
            product = self.products.get(int(product_id))
            if product["supplier_id"] != supplier_id:
                raise ShopError("%s is not sold by %s." % (product["name"], supplier["name"]))
            clean.append((product["id"], qty))
        if not clean:
            raise ShopError("Put an amount on at least one item.")
        expected = self.clock.today() + timedelta(days=supplier["lead_days"])
        with self.con:
            po_id = self.orders.add(supplier_id, self._now(), expected.isoformat(), note or None, user_id)
            for product_id, qty in clean:
                price = self.prices.current(product_id)
                if price is None:
                    raise ShopError("An item has no buying price yet.")
                self.orders.add_line(po_id, product_id, qty, price["cost_cents"])
        return po_id

    # ---- deliveries ----

    def receive(self, po_id, amounts, user_id, note=None):
        """amounts: {line_id: (good, damaged)}. Good items go on the shelf,
        damaged ones go back to the supplier and are still owed."""
        po = self.orders.get(po_id)
        if po["status"] not in OPEN:
            raise ShopError("This order is %s, nothing more can be received." % po["status"])
        lines = {l["id"]: l for l in self.orders.lines(po_id)}
        clean = {}
        for line_id, (good, damaged) in amounts.items():
            line = lines.get(int(line_id))
            if line is None:
                raise ShopError("A line does not belong to this order.")
            good = _whole_number(good or 0, "Received amount")
            damaged = _whole_number(damaged or 0, "Damaged amount")
            if good < 0 or damaged < 0:
                raise ShopError("Amounts cannot be below 0.")
            still_owed = line["qty_ordered"] - line["qty_received"]
            if good + damaged > still_owed:
                raise ShopError("%s: only %d still expected, you entered %d." % (
                    line["product_name"], still_owed, good + damaged))
            if good or damaged:
                clean[line["id"]] = (good, damaged)
        if not clean:
            raise ShopError("Enter how many arrived for at least one item.")
        with self.con:
            delivery_id = self.orders.add_delivery(po_id, self._now(), user_id, note or None)
            for line_id, (good, damaged) in clean.items():
                self.orders.add_delivery_line(delivery_id, line_id, good, damaged)
                if good:
                    product_id = lines[line_id]["product_id"]
                    self.products.change_on_hand(product_id, good)
                    self.moves.add(product_id, good, "delivery", "supplier order #%d" % po_id, self._now(), user_id)
            done = all(l["qty_received"] == l["qty_ordered"] for l in self.orders.lines(po_id))
            self.orders.set_status(po_id, "Received" if done else "Partly received")
        return delivery_id

    def close_rest(self, po_id):
        """The supplier will not bring the rest: stop waiting for it."""
        po = self.orders.get(po_id)
        if po["status"] != "Partly received":
            raise ShopError("Only a partly received order can be closed.")
        with self.con:
            self.orders.set_status(po_id, "Closed")

    def cancel(self, po_id):
        po = self.orders.get(po_id)
        if po["status"] != "Sent":
            raise ShopError("Only an order where nothing has arrived yet can be cancelled.")
        with self.con:
            self.orders.set_status(po_id, "Cancelled")

    # ---- reading ----

    def detail(self, po_id):
        po = dict(self.orders.get(po_id))
        lines = [dict(l) for l in self.orders.lines(po_id)]
        for l in lines:
            l["still_owed"] = l["qty_ordered"] - l["qty_received"]
            l["total"] = l["qty_ordered"] * l["unit_cost_cents"]
        po["total"] = sum(l["total"] for l in lines)
        po["late"] = self.is_late(po)
        return po, lines, self.orders.deliveries(po_id)

    def is_late(self, po):
        return po["status"] in OPEN and po["expected_date"] < self.clock.today().isoformat()

    def waiting(self):
        rows = []
        for r in self.orders.all(OPEN):
            item = dict(r)
            item["late"] = self.is_late(item)
            rows.append(item)
        return rows

    def late_items(self):
        """Ids of items that are still owed on a late supplier order."""
        ids = set()
        for po in self.waiting():
            if po["late"]:
                ids.update(l["product_id"] for l in self.orders.lines(po["id"])
                           if l["qty_ordered"] > l["qty_received"])
        return ids

    def history(self):
        return [r for r in self.orders.all() if r["status"] not in OPEN]

    def add_supplier(self, name, contact, phone, lead_days):
        name = (name or "").strip()
        if not name:
            raise ShopError("Supplier name is needed.")
        if self.suppliers.name_exists(name):
            raise ShopError("A supplier with this name already exists.")
        lead = _whole_number(lead_days or 0, "Delivery days")
        if lead < 0:
            raise ShopError("Delivery days cannot be below 0.")
        with self.con:
            return self.suppliers.add(name, contact or None, phone or None, lead)
