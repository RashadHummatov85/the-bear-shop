"""Tests for the non-functional requirements and a few system-level checks."""
import time

import pytest

from thebear.errors import ShopError
from conftest import login, on_hand

PAGES = ["/", "/stock", "/stock/1", "/count", "/orders", "/orders/new", "/orders/1", "/restock",
         "/restock/orders", "/restock/orders/1", "/suppliers", "/prices", "/prices/1"]


@pytest.mark.tc("TC-69", "NFR-01", "BVA")
@pytest.mark.parametrize("url", PAGES)
def test_pages_are_fast(client, url):
    login(client, "owner")
    start = time.perf_counter()
    r = client.get(url)
    took = time.perf_counter() - start
    assert r.status_code == 200
    assert took < 1.0, "%s took %.2f s" % (url, took)


@pytest.mark.tc("TC-70", "NFR-03", "EP")
def test_password_is_hashed(app):
    user = app.shop.auth.users.by_email("aysel@thebear.test")
    assert user["password_hash"] != "bear2026"
    assert "bear2026" not in user["password_hash"]
    assert user["password_hash"].split(":")[0] in ("scrypt", "pbkdf2")


@pytest.mark.tc("TC-71", "NFR-04 FR-21 FR-13", "UC")
def test_failed_actions_save_nothing(shop):
    oid = shop.orders.create("A", None, [(shop.honey, 2), (shop.comb, 9)], shop.helper)
    with pytest.raises(ShopError):
        shop.orders.move(oid, "Confirmed", shop.helper)
    assert shop.stock.item(shop.honey)["reserved"] == 0
    assert len(shop.orders.orders.events(oid)) == 1

    po = shop.purchasing.send(shop.sup, [(shop.honey, 5), (shop.comb, 2)], shop.owner)
    lines = {l["product_id"]: l["id"] for l in shop.purchasing.orders.lines(po)}
    with pytest.raises(ShopError):
        shop.purchasing.receive(po, {lines[shop.honey]: (5, 0), lines[shop.comb]: (3, 0)}, shop.helper)
    assert on_hand(shop, shop.honey) == 12
    assert shop.purchasing.orders.get(po)["status"] == "Sent"
    assert shop.purchasing.orders.deliveries(po) == []


@pytest.mark.tc("TC-72", "FR-24", "UC")
def test_order_history(shop):
    oid = shop.orders.create("A", None, [(shop.honey, 1)], shop.helper)
    shop.orders.move(oid, "Confirmed", shop.owner)
    shop.orders.move(oid, "Cancelled", shop.helper, "changed mind")
    events = shop.orders.orders.events(oid)
    assert [e["to_status"] for e in events] == ["New", "Confirmed", "Cancelled"]
    assert [e["user_name"] for e in events] == ["Helper", "Owner", "Helper"]
    assert events[-1]["note"] == "changed mind"


@pytest.mark.tc("TC-73", "FR-07", "UC")
def test_stock_history_reasons(shop, clock):
    po = shop.purchasing.send(shop.sup, [(shop.comb, 2)], shop.owner)
    clock.move(hours=1)
    line = shop.purchasing.orders.lines(po)[0]
    shop.purchasing.receive(po, {line["id"]: (2, 0)}, shop.helper)
    clock.move(hours=1)
    oid = shop.orders.create("A", None, [(shop.comb, 1)], shop.helper)
    for step in ("Confirmed", "Ready", "Completed"):
        shop.orders.move(oid, step, shop.helper)
    clock.move(hours=1)
    shop.orders.return_item(oid, shop.orders.orders.lines(oid)[0]["id"], 1, "x", True, shop.helper)
    reasons = [m["reason"] for m in shop.stock.history(shop.comb)]
    assert reasons == ["return", "sale", "delivery", "start"]


@pytest.mark.tc("TC-74", "NFR-05", "EP")
def test_cent_totals_are_exact(shop):
    pid = shop.catalog.add_product("C1", "Candy", "Pantry", "piece", 1, 5, shop.sup, "0.10", "0.05", 20, shop.owner)
    pid2 = shop.catalog.add_product("C2", "Gum", "Pantry", "piece", 1, 5, shop.sup, "0.20", "0.05", 20, shop.owner)
    oid = shop.orders.create("A", None, [(pid, 10), (pid2, 1)], shop.helper)
    assert shop.orders.detail(oid)[0]["total"] == 120
    total = 0.0
    for _ in range(10):
        total += 0.1
    assert total != 1.0                # adding floats goes wrong, this is why cents are used


@pytest.mark.tc("TC-75", "FR-05", "UC")
def test_today_shows_alerts(client):
    login(client, "owner")
    page = client.get("/").get_data(as_text=True)
    assert "is out of stock" in page
    assert "is late" in page
    assert "Running low" in page


@pytest.mark.tc("TC-76", "NFR-08", "EP")
def test_customer_data_is_minimal(shop):
    cols = [r[1] for r in shop.con.execute("PRAGMA table_info(customers)")]
    assert cols == ["id", "name", "phone"]


@pytest.mark.tc("TC-77", "FR-18 FR-15", "UC")
def test_order_more_page_warns(client, app):
    login(client, "owner")
    dc = next(i for i in app.shop.stock.levels() if i["sku"] == "COF-DC")
    page = client.get("/restock?supplier=%d&item=%d" % (dc["supplier_id"], dc["id"])).get_data(as_text=True)
    assert 'id="chosen"' in page
    assert "already on the way" in page and "late" in page


@pytest.mark.tc("TC-78", "FR-31", "UC")
def test_prices_page_shows_margin(client):
    login(client, "assistant")
    page = client.get("/prices").get_data(as_text=True)
    assert "Margin vs target" in page and "35%" in page
