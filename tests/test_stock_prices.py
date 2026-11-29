import pytest

from thebear.errors import ShopError
from conftest import on_hand


# ---- counting ----

@pytest.mark.tc("TC-42", "FR-06 FR-07", "UC")
def test_count_writes_difference(shop):
    assert shop.stock.count(shop.honey, "10", shop.helper) == -2
    assert on_hand(shop, shop.honey) == 10
    move = shop.stock.history(shop.honey)[0]
    assert move["reason"] == "count" and move["change"] == -2


@pytest.mark.tc("TC-43", "FR-06", "BVA")
def test_count_same_number_is_zero_change(shop):
    assert shop.stock.count(shop.honey, 12, shop.helper) == 0


@pytest.mark.parametrize("value", [-1, "2.5", "abc", None])
@pytest.mark.tc("TC-44", "FR-06", "EP")
def test_count_bad_values(shop, value):
    with pytest.raises(ShopError):
        shop.stock.count(shop.honey, value, shop.helper)


@pytest.mark.tc("TC-45", "FR-06 FR-04", "BVA")
def test_count_zero_allowed(shop):
    shop.stock.count(shop.honey, 0, shop.helper)
    assert shop.stock.item(shop.honey)["status"] == "out"


@pytest.mark.tc("TC-46", "FR-08", "BVA")
def test_set_levels(shop):
    shop.stock.set_levels(shop.honey, 2, 3)
    with pytest.raises(ShopError):
        shop.stock.set_levels(shop.honey, 5, 5)
    with pytest.raises(ShopError):
        shop.stock.set_levels(shop.honey, -1, 5)


@pytest.mark.tc("TC-47", "FR-10 FR-05", "EP")
def test_filters_and_low_list(shop):
    assert [i["name"] for i in shop.stock.levels(category="Tea")] == ["Tea"]
    assert [i["name"] for i in shop.stock.levels(search="com")] == ["Comb"]
    shop.stock.count(shop.tea, 0, shop.helper)
    shop.stock.count(shop.comb, 1, shop.helper)
    assert [i["name"] for i in shop.stock.low_items()] == ["Tea", "Comb"]   # out first
    assert [i["name"] for i in shop.stock.levels(only_low=True)] == ["Comb", "Tea"]


@pytest.mark.tc("TC-48", "FR-33", "UC")
def test_stock_value(shop):
    assert shop.stock.stock_value() == 12 * 500 + 3 * 750 + 10 * 250


# ---- prices over time ----

@pytest.mark.tc("TC-49", "FR-28", "UC")
def test_new_price_today(shop, clock):
    clock.move(days=1)
    shop.prices.change(shop.honey, "9.00", "5.50", None, shop.owner)
    assert shop.prices.current(shop.honey)["sell_cents"] == 900
    assert len(shop.prices.history(shop.honey)) == 2


@pytest.mark.tc("TC-50", "FR-28", "BVA")
def test_planned_price_starts_later(shop, clock):
    shop.prices.change(shop.honey, "9.00", "5.50", "2026-11-23", shop.owner)
    assert shop.prices.current(shop.honey)["sell_cents"] == 800
    clock.move(days=3)
    assert shop.prices.current(shop.honey)["sell_cents"] == 900


@pytest.mark.tc("TC-51", "FR-29", "EP")
def test_price_rules(shop):
    with pytest.raises(ShopError, match="past"):
        shop.prices.change(shop.honey, "9.00", "5.00", "2026-11-19", shop.owner)
    with pytest.raises(ShopError, match="lower"):
        shop.prices.change(shop.honey, "4.00", "5.00", None, shop.owner)
    with pytest.raises(ShopError):
        shop.prices.change(shop.honey, "0", "0", None, shop.owner)
    with pytest.raises(ShopError):
        shop.prices.change(shop.honey, "9.00", "5.00", "not a day", shop.owner)
    shop.prices.change(shop.honey, "5.00", "5.00", None, shop.owner)     # equal is allowed


@pytest.mark.tc("TC-52", "FR-28", "EP")
def test_two_changes_same_day_replace(shop, clock):
    clock.move(days=1)
    shop.prices.change(shop.honey, "9.00", "5.00", None, shop.owner)
    shop.prices.change(shop.honey, "9.50", "5.00", None, shop.owner)
    assert [h["sell_cents"] for h in shop.prices.history(shop.honey)] == [800, 950]


@pytest.mark.tc("TC-53", "FR-32 FR-05", "UC")
def test_cost_change_and_recent(shop, clock):
    clock.move(days=1)
    shop.prices.change(shop.honey, "8.00", "5.60", None, shop.owner)
    assert shop.prices.cost_change(shop.honey) == 60
    recent = shop.prices.recent_changes()
    assert recent[0]["old_cost"] == 500 and recent[0]["cost_cents"] == 560


@pytest.mark.tc("TC-54", "FR-32", "BVA")
def test_cost_change_with_old_history(shop, clock):
    clock.move(days=20)
    shop.prices.change(shop.honey, "8.00", "5.20", None, shop.owner)
    clock.move(days=15)
    shop.prices.change(shop.honey, "8.00", "5.50", None, shop.owner)
    assert shop.prices.cost_change(shop.honey) == 30      # 14 days ago it was 5.20, not 5.00


# ---- new items ----

@pytest.mark.tc("TC-55", "FR-09", "EP")
def test_add_product_rules(shop):
    args = dict(sku="x1", name="X", category="Tea", unit="pack", min_level=1, target_level=4,
                supplier_id=shop.sup, sell="3", cost="1", start_qty=2, user_id=shop.owner)
    pid = shop.catalog.add_product(**args)
    assert shop.stock.item(pid)["sku"] == "X1" and on_hand(shop, pid) == 2
    with pytest.raises(ShopError, match="already"):
        shop.catalog.add_product(**args)
    for change in ({"sku": "x2", "target_level": 1}, {"sku": "x3", "sell": "0.5"},
                   {"sku": "x4", "name": ""}, {"sku": "x5", "start_qty": -1}):
        with pytest.raises(ShopError):
            shop.catalog.add_product(**dict(args, **change))


@pytest.mark.tc("TC-56", "FR-01", "EP")
def test_login(shop):
    assert shop.auth.login("OWNER@test", "pw")["role"] == "owner"
    with pytest.raises(ShopError):
        shop.auth.login("owner@test", "wrong")
    with pytest.raises(ShopError):
        shop.auth.login("nobody@test", "pw")
