from .catalog import AuthService, CatalogService
from .clock import Clock
from .orders import OrderService
from .prices import PriceService
from .purchasing import PurchaseService
from .stock import StockService


class Shop:
    """One place that holds all services (facade for the web layer)."""

    def __init__(self, con, clock=None):
        self.con = con
        self.clock = clock or Clock()
        self.stock = StockService(con, self.clock)
        self.prices = PriceService(con, self.clock)
        self.orders = OrderService(con, self.clock)
        self.purchasing = PurchaseService(con, self.clock)
        self.catalog = CatalogService(con, self.clock)
        self.auth = AuthService(con)
