import pytest

from thebear.errors import ShopError
from conftest import on_hand


def comb_low(shop):
    # sell 2 combs -> 1 left, minimum is 2 -> low
    oid = shop.orders.create("A", None, [(shop.comb, 2)], shop.helper)
    for step in ("Confirmed", "Ready", "Completed"):
        shop.orders.move(oid, step, shop.helper)


@pytest.mark.tc("TC-30", "FR-11", "UC")
def test_shopping_list_groups_low_items_by_supplier(shop):
    assert shop.purchasing.shopping_list() == []
    comb_low(shop)
    tickets = shop.purchasing.shopping_list()
    assert len(tickets) == 1 and tickets[0]["supplier_name"] == "Bee Farm"
    line = tickets[0]["lines"][0]
    assert line["name"] == "Comb" and line["to_buy"] == 5        # target 6 - 1
    assert tickets[0]["total"] == 5 * 750


@pytest.mark.tc("TC-31", "FR-12", "UC")
def test_send_order(shop, clock):
    po = shop.purchasing.send(shop.sup, [(shop.comb, 5), (shop.honey, "")], shop.owner, "back door")
    detail, lines, _ = shop.purchasing.detail(po)
    assert detail["status"] == "Sent"
    assert detail["expected_date"] == "2026-11-22"               # 2 delivery days
    assert [(l["product_name"], l["qty_ordered"], l["unit_cost_cents"]) for l in lines] == [("Comb", 5, 750)]


@pytest.mark.tc("TC-32", "FR-11 FR-12", "UC")
def test_on_order_stops_double_buying(shop):
    comb_low(shop)
    shop.purchasing.send(shop.sup, [(shop.comb, 5)], shop.owner)
    item = shop.stock.item(shop.comb)
    assert item["on_order"] == 5 and item["to_buy"] == 0
    assert shop.purchasing.shopping_list() == []


@pytest.mark.tc("TC-33", "FR-18 FR-11", "DT")
def test_order_more_even_when_some_on_the_way(shop):
    comb_low(shop)                                          # 1 free, target 6
    shop.purchasing.send(shop.sup, [(shop.comb, 1)], shop.owner)
    plain = {i["id"]: i for i in shop.purchasing.supplier_items(shop.sup)}
    assert plain[shop.comb]["suggest"] == 4                 # 1 + 1 = min, so 6 - 1 - 1
    shop.purchasing.send(shop.sup, [(shop.comb, 4)], shop.owner)
    plain = {i["id"]: i for i in shop.purchasing.supplier_items(shop.sup)}
    assert plain[shop.comb]["suggest"] == 0                 # enough is coming
    picked = {i["id"]: i for i in shop.purchasing.supplier_items(shop.sup, chosen=shop.comb)}
    assert picked[shop.comb]["chosen"] and picked[shop.comb]["suggest"] == 5   # owner asked: fill to target
    assert picked[shop.honey]["suggest"] == 0


@pytest.mark.tc("TC-34", "FR-15 FR-18", "BVA")
def test_late_items(shop, clock):
    po = shop.purchasing.send(shop.sup, [(shop.comb, 2), (shop.honey, 3)], shop.owner)
    shop.purchasing.receive(po, {lines_of(shop, po)[shop.honey]: (3, 0)}, shop.helper)
    assert shop.purchasing.late_items() == set()
    clock.move(days=3)
    assert shop.purchasing.late_items() == {shop.comb}      # honey already arrived


@pytest.mark.tc("TC-35", "FR-12", "EP")
def test_send_rules(shop):
    with pytest.raises(ShopError):
        shop.purchasing.send(shop.sup, [(shop.comb, 0)], shop.owner)
    with pytest.raises(ShopError, match="not sold by"):
        shop.purchasing.send(shop.sup, [(shop.tea, 3)], shop.owner)
    with pytest.raises(ShopError):
        shop.purchasing.send(shop.sup, [(shop.comb, -2)], shop.owner)


def lines_of(shop, po):
    return {l["product_id"]: l["id"] for l in shop.purchasing.orders.lines(po)}


@pytest.mark.tc("TC-36", "FR-13", "ST")
def test_partial_then_full_delivery(shop):
    po = shop.purchasing.send(shop.sup, [(shop.comb, 5), (shop.honey, 10)], shop.owner)
    ids = lines_of(shop, po)
    shop.purchasing.receive(po, {ids[shop.comb]: (5, 0), ids[shop.honey]: (4, 0)}, shop.helper)
    assert shop.purchasing.orders.get(po)["status"] == "Partly received"
    assert on_hand(shop, shop.comb) == 8 and on_hand(shop, shop.honey) == 16
    assert shop.stock.item(shop.honey)["on_order"] == 6
    shop.purchasing.receive(po, {ids[shop.honey]: (6, 0)}, shop.helper)
    assert shop.purchasing.orders.get(po)["status"] == "Received"
    assert len(shop.purchasing.orders.deliveries(po)) == 2


@pytest.mark.tc("TC-37", "FR-14", "UC")
def test_damaged_items_still_expected(shop):
    po = shop.purchasing.send(shop.sup, [(shop.honey, 10)], shop.owner)
    ids = lines_of(shop, po)
    shop.purchasing.receive(po, {ids[shop.honey]: (8, 2)}, shop.helper)
    _, lines, _ = shop.purchasing.detail(po)
    assert lines[0]["qty_received"] == 8 and lines[0]["qty_rejected"] == 2 and lines[0]["still_owed"] == 2
    assert on_hand(shop, shop.honey) == 20


@pytest.mark.parametrize("good, bad, ok", [
    (10, 0, True), (9, 1, True), (11, 0, False), (6, 5, False), (0, 0, False), (-1, 0, False),
])
@pytest.mark.tc("TC-38", "FR-13 FR-14", "BVA")
def test_receive_amount_limits(shop, good, bad, ok):
    po = shop.purchasing.send(shop.sup, [(shop.honey, 10)], shop.owner)
    ids = lines_of(shop, po)
    if ok:
        shop.purchasing.receive(po, {ids[shop.honey]: (good, bad)}, shop.helper)
    else:
        with pytest.raises(ShopError):
            shop.purchasing.receive(po, {ids[shop.honey]: (good, bad)}, shop.helper)


@pytest.mark.tc("TC-39", "FR-16", "ST")
def test_close_rest_and_cancel(shop):
    po = shop.purchasing.send(shop.sup, [(shop.honey, 10)], shop.owner)
    with pytest.raises(ShopError):
        shop.purchasing.close_rest(po)                 # nothing arrived yet
    shop.purchasing.receive(po, {lines_of(shop, po)[shop.honey]: (4, 0)}, shop.helper)
    with pytest.raises(ShopError):
        shop.purchasing.cancel(po)                     # part already arrived
    shop.purchasing.close_rest(po)
    assert shop.purchasing.orders.get(po)["status"] == "Closed"
    assert shop.stock.item(shop.honey)["on_order"] == 0
    with pytest.raises(ShopError):
        shop.purchasing.receive(po, {lines_of(shop, po)[shop.honey]: (1, 0)}, shop.helper)

    po2 = shop.purchasing.send(shop.sup, [(shop.comb, 2)], shop.owner)
    shop.purchasing.cancel(po2)
    assert shop.purchasing.orders.get(po2)["status"] == "Cancelled"


@pytest.mark.tc("TC-40", "FR-15", "BVA")
def test_late_delivery(shop, clock):
    po = shop.purchasing.send(shop.sup, [(shop.honey, 10)], shop.owner)
    clock.move(days=2)
    assert not shop.purchasing.waiting()[0]["late"]
    clock.move(days=1)
    assert shop.purchasing.waiting()[0]["late"]


@pytest.mark.tc("TC-41", "FR-17", "EP")
def test_add_supplier_rules(shop):
    with pytest.raises(ShopError):
        shop.purchasing.add_supplier("bee farm", None, None, 1)
    with pytest.raises(ShopError):
        shop.purchasing.add_supplier("", None, None, 1)
    with pytest.raises(ShopError):
        shop.purchasing.add_supplier("New", None, None, -1)
    assert shop.purchasing.add_supplier("New", None, None, 0)
