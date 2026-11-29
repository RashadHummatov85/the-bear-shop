from datetime import date, timedelta

from .errors import ShopError
from .money import margin_percent, to_cents
from .repos import PriceRepo, ProductRepo

TARGET_MARGIN = 35.0   # percent the owner wants to keep on each sale


class PriceService:
    def __init__(self, con, clock):
        self.con = con
        self.clock = clock
        self.prices = PriceRepo(con)
        self.products = ProductRepo(con)

    def current(self, product_id, day=None):
        day = (day or self.clock.today()).isoformat()
        return self.prices.current(product_id, day)

    def sell_price(self, product_id):
        price = self.current(product_id)
        if price is None:
            raise ShopError("This item has no selling price yet.")
        return price["sell_cents"]

    def history(self, product_id):
        rows = [dict(r) for r in self.prices.history(product_id)]
        today = self.clock.today().isoformat()
        current = self.current(product_id)
        for r in rows:
            r["margin"] = margin_percent(r["sell_cents"], r["cost_cents"])
            r["is_current"] = current is not None and r["id"] == current["id"]
            r["is_future"] = r["valid_from"] > today
        return rows

    def change(self, product_id, sell, cost, valid_from, user_id, note=None):
        """Add a new price from a given day. Old prices stay in the history.
        Orders that already exist keep the price they were made with."""
        self.products.get(product_id)
        sell_cents = to_cents(sell, "Selling price")
        cost_cents = to_cents(cost, "Buying price")
        if sell_cents <= 0 or cost_cents <= 0:
            raise ShopError("Prices must be above 0.")
        if sell_cents < cost_cents:
            raise ShopError("Selling price is lower than the buying price.")
        start = _parse_day(valid_from) if valid_from else self.clock.today()
        if start < self.clock.today():
            raise ShopError("A new price cannot start in the past.")
        old = self.prices.on_day(product_id, start.isoformat())
        with self.con:
            if old:
                self.prices.replace(old["id"], sell_cents, cost_cents, user_id, note)
            else:
                self.prices.add(product_id, sell_cents, cost_cents, start.isoformat(), user_id, note)
        return start

    def recent_changes(self, days=7):
        today = self.clock.today()
        rows = []
        for r in self.prices.changed_between((today - timedelta(days=days)).isoformat(),
                                             (today + timedelta(days=30)).isoformat()):
            item = dict(r)
            before = self.prices.current(r["product_id"], (_parse_day(r["valid_from"]) - timedelta(days=1)).isoformat())
            item["old_sell"] = before["sell_cents"] if before else None
            item["old_cost"] = before["cost_cents"] if before else None
            item["is_future"] = r["valid_from"] > today.isoformat()
            rows.append(item)
        return rows

    def cost_change(self, product_id, days=14):
        """How much the buying price went up or down in the last days (in cents)."""
        today = self.clock.today()
        now = self.current(product_id, today)
        before = self.current(product_id, today - timedelta(days=days))
        if before is None:
            # item is newer than the window: compare with its first price
            history = self.prices.history(product_id)
            before = history[0] if history else None
        if now is None or before is None:
            return 0
        return now["cost_cents"] - before["cost_cents"]


def _parse_day(text):
    if isinstance(text, date):
        return text
    try:
        return date.fromisoformat(str(text))
    except ValueError:
        raise ShopError("Date must look like 2026-12-01.")
