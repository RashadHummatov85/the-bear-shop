"""Demo data for THE BEAR. Everything is made through the services, starting
30 days ago, so the history (sales, deliveries, price changes) looks real."""

from datetime import datetime, time, timedelta

from .clock import FixedClock
from .shop import Shop

PASSWORD = "bear2026"

USERS = [
    ("aysel@thebear.test", "Aysel Mammadova", "owner"),
    ("nigar@thebear.test", "Nigar Karimova", "assistant"),
    ("elvin@thebear.test", "Elvin Huseynov", "assistant"),
]

SUPPLIERS = [
    ("Hilltop Apiary", "Sevda Huseynova", "+994 50 210 44 10", 2),
    ("Leaf & Kettle Tea", "Lala Rahimova", "+994 55 731 20 08", 3),
    ("Roast Lane Coffee", "Kamran Aliyev", "+994 70 402 19 33", 1),
    ("Mill Street Pantry", "Gunel Mammadli", "+994 51 877 61 02", 2),
]

# sku, name, category, unit, min, target, supplier, sell, cost, starting stock
PRODUCTS = [
    ("HON-WF", "Wildflower honey 500 g", "Honey", "jar", 6, 20, 0, "8.50", "5.20", 22),
    ("HON-CH", "Chestnut honey 250 g", "Honey", "jar", 4, 12, 0, "9.90", "6.10", 10),
    ("HON-CB", "Honeycomb box 200 g", "Honey", "box", 3, 8, 0, "12.00", "7.80", 6),
    ("HON-MN", "Mountain honey 1 kg", "Honey", "jar", 3, 10, 0, "15.50", "10.20", 8),
    ("TEA-EB", "English breakfast tea 100 g", "Tea", "pack", 5, 15, 1, "5.40", "2.90", 18),
    ("TEA-GS", "Green sencha 100 g", "Tea", "pack", 4, 12, 1, "6.80", "3.70", 7),
    ("TEA-TH", "Mountain thyme tea 50 g", "Tea", "pack", 4, 12, 1, "4.90", "2.40", 6),
    ("TEA-EG", "Earl grey 100 g", "Tea", "pack", 4, 12, 1, "5.90", "3.10", 14),
    ("COF-HB", "House blend beans 250 g", "Coffee", "bag", 8, 24, 2, "7.90", "4.60", 30),
    ("COF-ES", "Espresso roast 250 g", "Coffee", "bag", 6, 18, 2, "8.40", "4.90", 20),
    ("COF-DC", "Decaf beans 250 g", "Coffee", "bag", 2, 6, 2, "8.90", "5.30", 4),
    ("PAN-OA", "Rolled oats 1 kg", "Pantry", "bag", 5, 15, 3, "3.20", "1.60", 16),
    ("PAN-JS", "Strawberry jam 340 g", "Pantry", "jar", 4, 12, 3, "4.60", "2.50", 11),
    ("PAN-WN", "Walnuts 200 g", "Pantry", "pack", 4, 12, 3, "6.20", "3.90", 10),
    ("PAN-HZ", "Hazelnut spread 350 g", "Pantry", "jar", 3, 10, 3, "6.90", "4.10", 7),
    ("PAN-OL", "Olive oil 500 ml", "Pantry", "bottle", 3, 9, 3, "9.50", "6.40", 7),
]


def seed(con, today=None):
    today = today or datetime.now().date()
    start = datetime.combine(today - timedelta(days=30), time(9, 30))
    clock = FixedClock(start)
    shop = Shop(con, clock)

    users = {}
    for email, name, role in USERS:
        users[role if role == "owner" else name.split()[0]] = shop.auth.add_user(email, name, role, PASSWORD)
    owner, nigar, elvin = users["owner"], users["Nigar"], users["Elvin"]

    suppliers = [shop.purchasing.add_supplier(*s) for s in SUPPLIERS]
    pid = {}
    for sku, name, cat, unit, mn, tg, sup, sell, cost, qty in PRODUCTS:
        pid[sku] = shop.catalog.add_product(sku, name, cat, unit, mn, tg, suppliers[sup], sell, cost, qty, owner)

    def day(n, hour=10):
        # n days before today, at a given hour
        clock.when = datetime.combine(today - timedelta(days=n), time(hour, 0))

    def sale(n, who, phone, items, user, end="Completed"):
        day(n, 10)
        oid = shop.orders.create(who, phone, [(pid[s], q) for s, q in items], user)
        steps = ["Confirmed", "Ready", "Completed"]
        if end == "New":
            return oid
        for step in steps:
            clock.move(hours=2)
            shop.orders.move(oid, step, user)
            if step == end:
                break
        return oid

    # ---- older sales ----
    sale(27, "Farid Aliyev", "+994 50 111 22 33", [("HON-WF", 2), ("TEA-EB", 1)], nigar)
    sale(25, "Leyla Hasanova", "+994 55 222 33 44", [("COF-HB", 3), ("PAN-OA", 2)], elvin)
    sale(23, "Sabina Guliyeva", "+994 70 333 44 55", [("HON-MN", 2), ("PAN-WN", 2)], nigar)
    sale(21, "Murad Ismayilov", "+994 51 444 55 66", [("COF-ES", 4), ("PAN-HZ", 2)], nigar)

    day(20, 9)
    shop.prices.change(pid["HON-WF"], "8.90", "5.60", None, owner, "Hilltop raised prices")

    sale(18, "Zahra Mammadova", "+994 50 555 66 77", [("HON-CB", 2), ("TEA-GS", 2)], elvin)
    sale(16, "Kamila Rzayeva", "+994 55 666 77 88", [("HON-WF", 3), ("PAN-JS", 2)], nigar)
    sale(14, "Tural Qasimov", "+994 70 777 88 99", [("COF-HB", 5), ("COF-DC", 2)], elvin)

    # first supplier order arrives in full
    day(12, 11)
    po1 = shop.purchasing.send(suppliers[0], [(pid["HON-WF"], 12), (pid["HON-CH"], 6)], owner, "Usual monthly order")
    day(10, 9)
    lines = {l["product_id"]: l["id"] for l in shop.purchasing.orders.lines(po1)}
    shop.purchasing.receive(po1, {lines[pid["HON-WF"]]: (12, 0), lines[pid["HON-CH"]]: (6, 0)}, nigar)
    day(10, 9)
    shop.prices.change(pid["COF-ES"], "8.90", "5.40", None, owner, "new coffee harvest")

    sale(9, "Leyla Hasanova", "+994 55 222 33 44", [("HON-MN", 3), ("TEA-TH", 2)], nigar)
    sale(8, "Farid Aliyev", "+994 50 111 22 33", [("PAN-WN", 5), ("PAN-OL", 2)], elvin)
    sale(7, "Aynur Babayeva", "+994 51 888 99 00", [("COF-ES", 6), ("HON-CB", 2)], nigar)
    sale(6, "Sabina Guliyeva", "+994 70 333 44 55", [("TEA-GS", 3), ("PAN-HZ", 2), ("COF-DC", 2)], elvin)

    day(5, 9)
    shop.prices.change(pid["TEA-GS"], "7.20", "3.70", None, owner)

    # a return: one jar of jam came back broken
    jam = sale(5, "Nurlan Abbasov", "+994 50 909 10 20", [("PAN-JS", 3), ("PAN-OA", 2)], nigar)
    day(4, 15)
    jam_line = [l for l in shop.orders.orders.lines(jam) if l["product_id"] == pid["PAN-JS"]][0]
    shop.orders.return_item(jam, jam_line["id"], 1, "Lid was broken", False, nigar)

    # tea order: only part of it arrived, one pack was damaged
    day(4, 12)
    po2 = shop.purchasing.send(suppliers[1], [(pid["TEA-GS"], 10), (pid["TEA-TH"], 8), (pid["TEA-EG"], 6)], owner)
    day(3, 9)
    shop.prices.change(pid["PAN-WN"], "6.20", "4.40", None, owner, "Mill Street raised walnut price")
    day(1, 10)
    lines = {l["product_id"]: l["id"] for l in shop.purchasing.orders.lines(po2)}
    shop.purchasing.receive(po2, {lines[pid["TEA-GS"]]: (6, 0), lines[pid["TEA-TH"]]: (7, 1)}, elvin,
                            "Earl grey will come next week")

    # coffee order that is late
    day(3, 16)
    shop.purchasing.send(suppliers[2], [(pid["COF-DC"], 6), (pid["COF-HB"], 12)], owner)

    sale(2, "Gulnar Sadigova", "+994 55 121 34 56", [("HON-WF", 4), ("TEA-EB", 3), ("COF-HB", 4)], nigar)

    # ---- open orders right now ----
    sale(5, "Kamila Rzayeva", "+994 55 666 77 88", [("PAN-OL", 3), ("HON-CB", 1)], nigar, end="Ready")
    sale(1, "Murad Ismayilov", "+994 51 444 55 66", [("HON-MN", 2), ("COF-ES", 2)], elvin, end="Confirmed")
    sale(1, "Aytan Karimli", "+994 70 565 43 21", [("PAN-HZ", 2), ("PAN-OA", 2)], nigar, end="Confirmed")
    sale(0, "Rashid Mehdiyev", "+994 50 787 65 43", [("TEA-EG", 2), ("HON-CH", 1)], nigar, end="New")
    sale(0, "Ulviyya Hasanli", "", [("HON-WF", 2), ("PAN-WN", 1)], elvin, end="New")

    cancelled = sale(3, "Elchin Najafov", "+994 51 343 21 09", [("TEA-EB", 2)], nigar, end="Confirmed")
    day(2, 12)
    shop.orders.move(cancelled, "Cancelled", nigar, "Customer changed mind")

    # chestnut honey gets more expensive in 3 days (planned price change)
    day(0, 8)
    shop.prices.change(pid["HON-CH"], "10.50", "6.40",
                       (today + timedelta(days=3)).isoformat(), owner, "new season price")
    return users
