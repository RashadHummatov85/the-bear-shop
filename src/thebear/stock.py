from .errors import ShopError
from .repos import MovementRepo, PriceRepo, ProductRepo


class ReorderRule:
    """Strategy: decides when an item is low and how much to buy.
    The shop could swap this for another rule later (for example by sales speed)."""

    def status(self, available, min_level):
        raise NotImplementedError

    def to_buy(self, available, on_order, min_level, target_level):
        raise NotImplementedError


class MinTargetRule(ReorderRule):
    """Low when what is free to sell drops to the minimum.
    Then buy enough to get back up to the target, minus what is already on the way."""

    def status(self, available, min_level):
        if available <= 0:
            return "out"
        if available <= min_level:
            return "low"
        return "ok"

    def to_buy(self, available, on_order, min_level, target_level):
        if available + on_order > min_level:
            return 0
        return max(target_level - available - on_order, 0)


class StockService:
    def __init__(self, con, clock, rule=None):
        self.con = con
        self.clock = clock
        self.rule = rule or MinTargetRule()
        self.products = ProductRepo(con)
        self.moves = MovementRepo(con)
        self.prices = PriceRepo(con)

    def _with_numbers(self, row):
        item = dict(row)
        item["available"] = max(item["on_hand"] - item["reserved"], 0)
        item["status"] = self.rule.status(item["available"], item["min_level"])
        item["to_buy"] = self.rule.to_buy(item["available"], item["on_order"],
                                          item["min_level"], item["target_level"])
        price = self.prices.current(item["id"], self.clock.today().isoformat())
        item["sell_cents"] = price["sell_cents"] if price else None
        item["cost_cents"] = price["cost_cents"] if price else None
        return item

    def levels(self, category=None, search=None, only_low=False):
        items = [self._with_numbers(r) for r in self.products.all_levels()]
        if category:
            items = [i for i in items if i["category"] == category]
        if search:
            s = search.lower().strip()
            items = [i for i in items if s in i["name"].lower() or s in i["sku"].lower()]
        if only_low:
            items = [i for i in items if i["status"] != "ok"]
        return items

    def item(self, product_id):
        return self._with_numbers(self.products.level(product_id))

    def low_items(self):
        order = {"out": 0, "low": 1}
        items = [i for i in self.levels() if i["status"] != "ok"]
        return sorted(items, key=lambda i: (order[i["status"]], i["available"] - i["min_level"]))

    def stock_value(self):
        return sum(i["on_hand"] * (i["cost_cents"] or 0) for i in self.levels())

    def count(self, product_id, counted, user_id):
        """Write the counted number. The difference goes into the history."""
        counted = _whole_number(counted, "Counted amount")
        if counted < 0:
            raise ShopError("Counted amount cannot be below 0.")
        item = self.products.get(product_id)
        diff = counted - item["on_hand"]
        with self.con:
            self.products.change_on_hand(product_id, diff)
            self.moves.add(product_id, diff, "count", "counted %d" % counted,
                           self.clock.now().isoformat(sep=" "), user_id)
        return diff

    def set_levels(self, product_id, min_level, target_level):
        min_level = _whole_number(min_level, "Minimum")
        target_level = _whole_number(target_level, "Target")
        if min_level < 0:
            raise ShopError("Minimum cannot be below 0.")
        if target_level <= min_level:
            raise ShopError("Target must be higher than the minimum.")
        self.products.get(product_id)
        with self.con:
            self.products.set_levels(product_id, min_level, target_level)

    def history(self, product_id):
        return self.moves.for_product(product_id)


def _whole_number(value, label):
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ShopError("%s must be a number." % label)
    if number != int(number):
        raise ShopError("%s must be a whole number." % label)
    return int(number)
