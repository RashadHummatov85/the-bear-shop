from werkzeug.security import check_password_hash, generate_password_hash

from .errors import ShopError
from .money import to_cents
from .repos import MovementRepo, PriceRepo, ProductRepo, SupplierRepo, UserRepo
from .stock import _whole_number


class CatalogService:
    """Adding new items to the shop."""

    def __init__(self, con, clock):
        self.con = con
        self.clock = clock
        self.products = ProductRepo(con)
        self.prices = PriceRepo(con)
        self.moves = MovementRepo(con)
        self.suppliers = SupplierRepo(con)

    def add_product(self, sku, name, category, unit, min_level, target_level, supplier_id,
                    sell, cost, start_qty, user_id):
        sku = (sku or "").strip().upper()
        name = (name or "").strip()
        if not sku or not name or not (category or "").strip() or not (unit or "").strip():
            raise ShopError("Code, name, category and unit are all needed.")
        if self.products.sku_exists(sku):
            raise ShopError("Item code %s is already used." % sku)
        min_level = _whole_number(min_level, "Minimum")
        target_level = _whole_number(target_level, "Target")
        start_qty = _whole_number(start_qty or 0, "Starting stock")
        if min_level < 0 or start_qty < 0:
            raise ShopError("Numbers cannot be below 0.")
        if target_level <= min_level:
            raise ShopError("Target must be higher than the minimum.")
        self.suppliers.get(int(supplier_id))
        sell_cents, cost_cents = to_cents(sell, "Selling price"), to_cents(cost, "Buying price")
        if sell_cents <= 0 or cost_cents <= 0:
            raise ShopError("Prices must be above 0.")
        if sell_cents < cost_cents:
            raise ShopError("Selling price is lower than the buying price.")
        now = self.clock.now().isoformat(sep=" ")
        with self.con:
            pid = self.products.add(sku, name, category.strip(), unit.strip(), min_level, target_level,
                                    int(supplier_id))
            self.prices.add(pid, sell_cents, cost_cents, self.clock.today().isoformat(), user_id, "first price")
            if start_qty:
                self.products.change_on_hand(pid, start_qty)
                self.moves.add(pid, start_qty, "start", "starting stock", now, user_id)
        return pid


class AuthService:
    def __init__(self, con):
        self.con = con
        self.users = UserRepo(con)

    def add_user(self, email, name, role, password):
        with self.con:
            return self.users.add(email, name, role, generate_password_hash(password))

    def login(self, email, password):
        user = self.users.by_email((email or "").strip())
        if user is None or not check_password_hash(user["password_hash"], password or ""):
            raise ShopError("Wrong email or password.")
        return user

    def get(self, user_id):
        return self.users.get(user_id)
