import pytest
"""System tests through the web pages (Flask test client, demo data)."""
from conftest import login


@pytest.mark.tc("TC-60", "NFR-03", "UC")
def test_pages_need_login(client):
    r = client.get("/stock")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


@pytest.mark.tc("TC-61", "FR-01", "UC")
def test_login_form(client):
    r = client.post("/login", data={"email": "aysel@thebear.test", "password": "nope"})
    assert b"Wrong email or password" in r.data
    r = client.post("/login", data={"email": "aysel@thebear.test", "password": "bear2026"})
    assert r.status_code == 302


@pytest.mark.tc("TC-62", "FR-02 FR-03", "UC")
def test_all_pages_open_for_owner(client):
    login(client, "owner")
    for url in ["/", "/stock", "/stock?show=low", "/stock/1", "/count", "/stock/new", "/orders",
                "/orders/new", "/orders/1", "/restock", "/restock/orders", "/restock/orders/1",
                "/suppliers", "/prices", "/prices/1"]:
        assert client.get(url).status_code == 200, url


@pytest.mark.tc("TC-63", "FR-02 NFR-03", "EP")
def test_assistant_cannot_open_owner_pages(client):
    login(client, "assistant")
    for url in ["/restock", "/restock/orders", "/suppliers", "/stock/new"]:
        assert client.get(url).status_code == 403, url
    r = client.post("/prices/1", data={"sell": "99", "cost": "1"})
    assert r.status_code == 403
    assert client.get("/restock/orders/1").status_code == 200   # but can receive deliveries


@pytest.mark.tc("TC-64", "FR-19 FR-20 FR-22 NFR-02", "UC")
def test_order_flow_through_pages(client, app):
    shop = app.shop
    login(client, "assistant")
    wf = next(i for i in shop.stock.levels() if i["sku"] == "HON-WF")
    r = client.post("/orders/new", data={"customer": "Test Person", "qty_%d" % wf["id"]: "2", "confirm": "1"})
    assert r.status_code == 302
    oid = int(r.headers["Location"].rsplit("/", 1)[1])
    assert shop.orders.orders.get(oid)["status"] == "Confirmed"
    client.post("/orders/%d/move" % oid, data={"to": "Ready"})
    client.post("/orders/%d/move" % oid, data={"to": "Completed"})
    assert shop.stock.item(wf["id"])["on_hand"] == wf["on_hand"] - 2
    page = client.get("/orders/%d" % oid).data
    assert b"Customer brings something back" in page


@pytest.mark.tc("TC-65", "FR-21", "UC")
def test_confirm_too_much_shows_message(client, app):
    login(client, "assistant")
    dc = next(i for i in app.shop.stock.levels() if i["sku"] == "COF-DC")   # out of stock in demo data
    r = client.post("/orders/new", data={"customer": "X", "qty_%d" % dc["id"]: "1", "confirm": "1"},
                    follow_redirects=True)
    assert b"not confirmed" in r.data


@pytest.mark.tc("TC-66", "FR-12 FR-13", "UC")
def test_send_and_receive_supplier_order(client, app):
    shop = app.shop
    login(client, "owner")
    sup = shop.purchasing.shopping_list()[0]
    data = {"supplier_id": sup["supplier_id"]}
    data.update({"qty_%d" % l["id"]: l["to_buy"] for l in sup["lines"]})
    r = client.post("/restock/send", data=data)
    po = int(r.headers["Location"].rsplit("/", 1)[1])
    _, lines, _ = shop.purchasing.detail(po)
    form = {"good_%d" % lines[0]["id"]: lines[0]["qty_ordered"]}
    client.post("/restock/orders/%d/receive" % po, data=form)
    status = shop.purchasing.orders.get(po)["status"]
    assert status == ("Received" if len(lines) == 1 else "Partly received")


@pytest.mark.tc("TC-67", "FR-28", "UC")
def test_owner_changes_price(client, app):
    login(client, "owner")
    r = client.post("/prices/1", data={"sell": "20.00", "cost": "10.00", "valid_from": ""}, follow_redirects=True)
    assert b"New price saved" in r.data
    assert app.shop.prices.current(1)["sell_cents"] == 2000


@pytest.mark.tc("TC-68", "FR-06", "UC")
def test_count_page_saves(client, app):
    login(client, "assistant")
    client.post("/count/1", data={"counted": "3", "cat": "Coffee"})
    assert app.shop.stock.products.get(1)["on_hand"] == 3
    r = client.post("/count/1", data={"counted": "-4", "cat": "Coffee"}, follow_redirects=True)
    assert b"below 0" in r.data


@pytest.mark.tc("TC-79", "FR-12 FR-25", "EP")
def test_broken_forms_give_a_message(client):
    login(client, "owner")
    r = client.post("/restock/send", data={"qty_1": "3"}, follow_redirects=True)
    assert r.status_code == 200 and b"Choose a supplier first" in r.data
    r = client.post("/orders/1/return", data={"qty": "1", "reason": "x"}, follow_redirects=True)
    assert r.status_code == 200 and b"Choose the item" in r.data
