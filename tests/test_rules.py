"""Unit tests for small rules: low-stock rule, money parsing, order lifecycle table."""
import pytest

from thebear.errors import ShopError
from thebear.money import euro, margin_percent, to_cents
from thebear.orders import can_move
from thebear.stock import MinTargetRule

rule = MinTargetRule()


# boundary values around the minimum (min = 5)
@pytest.mark.parametrize("available, expected", [
    (-1, "out"), (0, "out"), (1, "low"), (4, "low"), (5, "low"), (6, "ok"), (20, "ok"),
])
@pytest.mark.tc("TC-01", "FR-04", "BVA")
def test_status_boundaries(available, expected):
    assert rule.status(available, 5) == expected


# decision table: is it low (counting what is on the way)? -> how much to buy
@pytest.mark.parametrize("available, on_order, expected", [
    (3, 0, 17),    # low, nothing coming -> fill to target 20
    (3, 1, 16),    # low, some coming but still at/below min -> buy the rest
    (3, 2, 15),    # 3 + 2 = 5 = min -> still buy
    (3, 3, 0),     # 3 + 3 = 6 > min -> enough is coming
    (6, 0, 0),     # above minimum -> nothing
    (0, 0, 20),    # empty -> full target
])
@pytest.mark.tc("TC-02", "FR-11", "DT")
def test_to_buy_decision_table(available, on_order, expected):
    assert rule.to_buy(available, on_order, 5, 20) == expected


@pytest.mark.parametrize("text, cents", [
    ("4.50", 450), ("4,5", 450), ("4", 400), ("0.01", 1), ("€7.90", 790), (" 12.00 ", 1200),
])
@pytest.mark.tc("TC-03", "FR-29 NFR-05", "EP")
def test_to_cents_valid(text, cents):
    assert to_cents(text) == cents


@pytest.mark.parametrize("text", ["abc", "", "4.505", "1.2.3"])
@pytest.mark.tc("TC-04", "FR-29 NFR-05", "EP")
def test_to_cents_invalid(text):
    with pytest.raises(ShopError):
        to_cents(text)


@pytest.mark.tc("TC-06", "NFR-05", "EP")
def test_euro_format():
    assert euro(123456) == "€1,234.56"
    assert euro(5) == "€0.05"
    assert euro(-250) == "-€2.50"
    assert euro(None) == "–"


@pytest.mark.tc("TC-07", "FR-31", "EP")
def test_margin():
    assert margin_percent(800, 500) == 37.5
    assert margin_percent(0, 500) == 0.0


# state transition table of a customer order
ALL = ["New", "Confirmed", "Ready", "Completed", "Cancelled", "Returned"]
ALLOWED = {
    ("New", "Confirmed"), ("New", "Cancelled"),
    ("Confirmed", "Ready"), ("Confirmed", "Cancelled"),
    ("Ready", "Completed"), ("Ready", "Cancelled"),
    ("Completed", "Returned"),
}


@pytest.mark.parametrize("old", ALL)
@pytest.mark.parametrize("new", ALL)
@pytest.mark.tc("TC-05", "FR-20", "ST")
def test_order_transition_table(old, new):
    assert can_move(old, new) == ((old, new) in ALLOWED)
