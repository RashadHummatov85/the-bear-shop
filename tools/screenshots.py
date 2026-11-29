"""Take screenshots of the main pages for the report (docs/screenshots/*.png).

Starts the app on a fresh demo database in a temp folder, logs in through a helper
query parameter that exists only in this script, and lets Edge headless capture each page.
Usage: python tools/screenshots.py
"""
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from flask import g, request, session

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from thebear.web import create_app  # noqa: E402

OUT = ROOT / "docs" / "screenshots"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = 5091

PAGES = [
    ("01_login", "/login", None, 900),
    ("02_today", "/", "owner", 1250),
    ("03_stock", "/stock", "owner", 1000),
    ("04_count", "/count?cat=Honey", "assistant", 820),
    ("05_new_order", "/orders/new", "assistant", 900),
    ("06_order", "/orders/{ready}", "owner", 820),
    ("07_restock", "/restock?supplier={decaf_sup}&item={decaf}", "owner", 860),
    ("08_delivery", "/restock/orders/2", "owner", 820),
    ("09_prices", "/prices", "owner", 1000),
    ("10_price_edit", "/prices/{chestnut}", "owner", 900),
]


def main():
    tmp = Path(tempfile.mkdtemp())
    app = create_app(tmp / "shots.db")
    users = {"owner": app.shop.auth.users.by_email("aysel@thebear.test")["id"],
             "assistant": app.shop.auth.users.by_email("nigar@thebear.test")["id"]}

    @app.before_request
    def as_user():
        who = request.args.get("as")
        if who:
            session["user_id"] = users[who]
            g.user = app.shop.auth.get(users[who])   # the app already loaded the user for this request
        elif request.args.get("logout"):
            session.clear()

    levels = {i["sku"]: i for i in app.shop.stock.levels()}
    ids = {"decaf": levels["COF-DC"]["id"], "decaf_sup": levels["COF-DC"]["supplier_id"],
           "chestnut": levels["HON-CH"]["id"], "ready": app.shop.orders.list("Ready")[0]["id"]}

    threading.Thread(target=lambda: app.run(port=PORT, threaded=False), daemon=True).start()
    time.sleep(1.5)
    OUT.mkdir(exist_ok=True)
    for name, url, who, height in PAGES:
        url = url.format(**ids)
        sep = "&" if "?" in url else "?"
        full = "http://127.0.0.1:%d%s%s%s" % (PORT, url, sep, ("as=" + who) if who else "logout=1")
        out = OUT / (name + ".png")
        subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--user-data-dir=" + str(tmp / "edge"), "--window-size=1440,%d" % height,
                        "--virtual-time-budget=4000", "--screenshot=" + str(out), full],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
        print(name, out.stat().st_size)


if __name__ == "__main__":
    main()
