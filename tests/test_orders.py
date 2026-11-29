import pytest

from thebear.errors import ShopError
from conftest import on_hand


def make(shop, items=None, name="Leyla"):
    items = items if items is not None else [(shop.honey, 2)]
    return shop.orders.create(name, "+994 50 000", items, shop.helper)


def status(shop, oid):
    return shop.orders.orders.get(oid)["status"]


def test_new_order_starts_new_with_price_copied(shop):
    oid = make(shop, [(shop.honey, 2), (shop.comb, 1)])
    order, lines, events, _ = shop.orders.detail(oid)
    assert order["status"] == "New"
    assert order["total"] == 2 * 800 + 1200
    assert [e["to_status"] for e in events] == ["New"]


def test_order_needs_name_and_items(shop):
    with pytest.raises(ShopError):
        shop.orders.create("", None, [(shop.honey, 1)], shop.helper)
    with pytest.raises(ShopError):
        shop.orders.create("Ali", None, [(shop.honey, 0)], shop.helper)
    with pytest.raises(ShopError):
        shop.orders.create("Ali", None, [(shop.honey, "1.5")], shop.helper)


def test_pickup_day_in_past_rejected(shop):
    with pytest.raises(ShopError):
        shop.orders.create("Ali", None, [(shop.honey, 1)], shop.helper, pickup_date="2026-11-19")
    oid = shop.orders.create("Ali", None, [(shop.honey, 1)], shop.helper, pickup_date="2026-11-20")
    assert shop.orders.orders.get(oid)["pickup_date"] == "2026-11-20"


def test_same_customer_reused_by_phone(shop):
    a = make(shop, name="Leyla")
    b = make(shop, name="Leyla H.")
    assert shop.orders.orders.get(a)["customer_id"] == shop.orders.orders.get(b)["customer_id"]


def test_confirm_keeps_items_aside(shop):
    oid = make(shop, [(shop.honey, 5)])
    shop.orders.move(oid, "Confirmed", shop.helper)
    item = shop.stock.item(shop.honey)
    assert item["on_hand"] == 12 and item["reserved"] == 5 and item["available"] == 7


def test_confirm_fails_when_not_enough_free(shop):
    first = make(shop, [(shop.comb, 2)])
    shop.orders.move(first, "Confirmed", shop.helper)
    second = make(shop, [(shop.comb, 2)])          # only 1 free now
    with pytest.raises(ShopError, match="Not enough"):
        shop.orders.move(second, "Confirmed", shop.helper)
    assert status(shop, second) == "New"


def test_confirm_exact_free_amount_works(shop):
    oid = make(shop, [(shop.comb, 3)])             # boundary: all 3 in stock
    shop.orders.move(oid, "Confirmed", shop.helper)
    assert shop.stock.item(shop.comb)["status"] == "out"


def test_full_lifecycle_takes_stock_on_pickup(shop):
    oid = make(shop, [(shop.honey, 4)])
    for step in ("Confirmed", "Ready"):
        shop.orders.move(oid, step, shop.helper)
    assert on_hand(shop, shop.honey) == 12
    shop.orders.move(oid, "Completed", shop.helper)
    assert on_hand(shop, shop.honey) == 8
    assert shop.stock.item(shop.honey)["reserved"] == 0
    assert shop.stock.history(shop.honey)[0]["reason"] == "sale"


def test_cancel_gives_items_back(shop):
    oid = make(shop, [(shop.honey, 4)])
    shop.orders.move(oid, "Confirmed", shop.helper)
    shop.orders.move(oid, "Cancelled", shop.helper, "changed mind")
    assert shop.stock.item(shop.honey)["available"] == 12
    assert status(shop, oid) == "Cancelled"


@pytest.mark.parametrize("path, bad", [
    ([], "Ready"),                                  # New -> Ready skips confirm
    ([], "Completed"),
    (["Confirmed", "Ready", "Completed"], "Cancelled"),
    (["Cancelled"], "Confirmed"),
    ([], "Returned"),
])
def test_wrong_steps_rejected(shop, path, bad):
    oid = make(shop)
    for step in path:
        shop.orders.move(oid, step, shop.helper)
    with pytest.raises(ShopError):
        shop.orders.move(oid, bad, shop.helper)


def test_items_only_change_while_new(shop):
    oid = make(shop, [(shop.honey, 1)])
    shop.orders.add_item(oid, shop.honey, 2)
    shop.orders.add_item(oid, shop.comb, 1)
    lines = shop.orders.orders.lines(oid)
    assert [(l["product_id"], l["qty"]) for l in lines] == [(shop.honey, 3), (shop.comb, 1)]
    shop.orders.remove_item(oid, lines[1]["id"])
    with pytest.raises(ShopError):                  # last line cannot go
        shop.orders.remove_item(oid, lines[0]["id"])
    shop.orders.move(oid, "Confirmed", shop.helper)
    with pytest.raises(ShopError):
        shop.orders.add_item(oid, shop.comb, 1)


def test_price_change_does_not_change_old_order(shop):
    oid = make(shop, [(shop.honey, 1)])
    shop.prices.change(shop.honey, "9.50", "5.00", None, shop.owner)
    assert shop.orders.detail(oid)[0]["total"] == 800
    new = make(shop, [(shop.honey, 1)])
    assert shop.orders.detail(new)[0]["total"] == 950


# ---- returns ----

def picked_up(shop, items):
    oid = make(shop, items)
    for step in ("Confirmed", "Ready", "Completed"):
        shop.orders.move(oid, step, shop.helper)
    return oid


def test_return_back_on_shelf(shop):
    oid = picked_up(shop, [(shop.honey, 3)])
    line = shop.orders.orders.lines(oid)[0]
    refund = shop.orders.return_item(oid, line["id"], 1, "wrong size", True, shop.helper)
    assert refund == 800
    assert on_hand(shop, shop.honey) == 10
    assert status(shop, oid) == "Completed"


def test_damaged_return_not_on_shelf(shop):
    oid = picked_up(shop, [(shop.honey, 3)])
    line = shop.orders.orders.lines(oid)[0]
    shop.orders.return_item(oid, line["id"], 2, "broken", False, shop.helper)
    assert on_hand(shop, shop.honey) == 9


def test_return_everything_makes_order_returned(shop):
    oid = picked_up(shop, [(shop.honey, 2)])
    line = shop.orders.orders.lines(oid)[0]
    shop.orders.return_item(oid, line["id"], 1, "x", True, shop.helper)
    shop.orders.return_item(oid, line["id"], 1, "x", True, shop.helper)
    assert status(shop, oid) == "Returned"


def test_cannot_return_more_than_bought(shop):
    oid = picked_up(shop, [(shop.honey, 2)])
    line = shop.orders.orders.lines(oid)[0]
    with pytest.raises(ShopError, match="Only 2"):
        shop.orders.return_item(oid, line["id"], 3, "x", True, shop.helper)
    with pytest.raises(ShopError):
        shop.orders.return_item(oid, line["id"], 0, "x", True, shop.helper)


def test_return_needs_reason(shop):
    oid = picked_up(shop, [(shop.honey, 2)])
    line = shop.orders.orders.lines(oid)[0]
    with pytest.raises(ShopError):
        shop.orders.return_item(oid, line["id"], 1, "  ", True, shop.helper)


@pytest.mark.parametrize("days, ok", [(13, True), (14, True), (15, False)])
def test_return_window_14_days(shop, clock, days, ok):
    oid = picked_up(shop, [(shop.honey, 2)])
    line = shop.orders.orders.lines(oid)[0]
    clock.move(days=days)
    if ok:
        shop.orders.return_item(oid, line["id"], 1, "x", True, shop.helper)
    else:
        with pytest.raises(ShopError, match="14 days"):
            shop.orders.return_item(oid, line["id"], 1, "x", True, shop.helper)
    assert shop.orders.can_return(oid) == ok


def test_no_return_before_pickup(shop):
    oid = make(shop)
    line = shop.orders.orders.lines(oid)[0]
    with pytest.raises(ShopError):
        shop.orders.return_item(oid, line["id"], 1, "x", True, shop.helper)


def test_sales_minus_refunds(shop, clock):
    oid = picked_up(shop, [(shop.honey, 2)])
    line = shop.orders.orders.lines(oid)[0]
    shop.orders.return_item(oid, line["id"], 1, "x", True, shop.helper)
    assert shop.orders.sales_last_days(7) == 800
    clock.move(days=8)
    assert shop.orders.sales_last_days(7) == 0
