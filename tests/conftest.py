import sys
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from thebear.clock import FixedClock  # noqa: E402
from thebear.db import connect, create_tables  # noqa: E402
from thebear.shop import Shop  # noqa: E402
from thebear.web import create_app  # noqa: E402

START = datetime(2026, 11, 20, 10, 0)


@pytest.fixture
def clock():
    return FixedClock(START)


@pytest.fixture
def shop(clock):
    """A small shop: one owner, one supplier, two items with prices and stock."""
    con = connect(":memory:")
    create_tables(con)
    s = Shop(con, clock)
    s.owner = s.auth.add_user("owner@test", "Owner", "owner", "pw")
    s.helper = s.auth.add_user("helper@test", "Helper", "assistant", "pw")
    s.sup = s.purchasing.add_supplier("Bee Farm", "Ana", "123", 2)
    s.sup2 = s.purchasing.add_supplier("Tea House", None, None, 3)
    # honey: min 5, target 20, 12 in stock, sells 8.00, costs 5.00
    s.honey = s.catalog.add_product("H1", "Honey", "Honey", "jar", 5, 20, s.sup, "8.00", "5.00", 12, s.owner)
    # comb: min 2, target 6, 3 in stock
    s.comb = s.catalog.add_product("H2", "Comb", "Honey", "box", 2, 6, s.sup, "12.00", "7.50", 3, s.owner)
    s.tea = s.catalog.add_product("T1", "Tea", "Tea", "pack", 3, 10, s.sup2, "5.00", "2.50", 10, s.owner)
    return s


def on_hand(shop, pid):
    return shop.stock.products.get(pid)["on_hand"]


@pytest.fixture
def app(clock):
    return create_app(":memory:", clock=clock)


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, who="owner"):
    return client.get("/demo/" + who)
