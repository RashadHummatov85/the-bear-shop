"""CR-01: orders that are ready but not picked up after 3 days."""
import pytest

from conftest import login


def ready_order(shop):
    oid = shop.orders.create("Kamila", None, [(shop.honey, 2)], shop.helper)
    shop.orders.move(oid, "Confirmed", shop.helper)
    shop.orders.move(oid, "Ready", shop.helper)
    return oid


@pytest.mark.tc("TC-80", "FR-34", "BVA")
@pytest.mark.parametrize("hours, flagged", [(72, False), (73, True), (96, True)])
def test_flag_after_three_days(shop, clock, hours, flagged):
    oid = ready_order(shop)
    clock.move(hours=hours)
    assert ([o["id"] for o in shop.orders.not_picked_up()] == [oid]) == flagged
    assert [o["not_picked_up"] for o in shop.orders.list("Ready")] == [flagged]


@pytest.mark.tc("TC-81", "FR-34 FR-22", "ST")
@pytest.mark.parametrize("step", ["Completed", "Cancelled"])
def test_flag_goes_away(shop, clock, step):
    oid = ready_order(shop)
    clock.move(days=4)
    assert shop.orders.not_picked_up()
    shop.orders.move(oid, step, shop.helper)
    assert shop.orders.not_picked_up() == []
    if step == "Cancelled":
        assert shop.stock.item(shop.honey)["available"] == 12


@pytest.mark.tc("TC-82", "FR-34 FR-05", "UC")
def test_today_shows_pickup_alert(client):
    login(client, "assistant")
    page = client.get("/").get_data(as_text=True)
    assert "not picked up" in page and "call the customer or cancel" in page
    assert "Not picked up" in client.get("/orders?status=Ready").get_data(as_text=True)
