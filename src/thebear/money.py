from decimal import Decimal, InvalidOperation

from .errors import ShopError


def to_cents(text, label="Price"):
    """'4.50' or '4,50' -> 450. Money is kept in whole cents to avoid float errors."""
    try:
        value = Decimal(str(text).strip().replace(",", ".").replace("€", ""))
    except InvalidOperation:
        raise ShopError("%s must be a number like 4.50." % label)
    if value != value.quantize(Decimal("0.01")):
        raise ShopError("%s can have at most 2 decimals." % label)
    return int(value * 100)


def euro(cents):
    if cents is None:
        return "–"
    sign = "-" if cents < 0 else ""
    cents = abs(int(cents))
    return "%s€%s.%02d" % (sign, "{:,}".format(cents // 100), cents % 100)


def margin_percent(sell_cents, cost_cents):
    if not sell_cents:
        return 0.0
    return round((sell_cents - cost_cents) * 100.0 / sell_cents, 1)
