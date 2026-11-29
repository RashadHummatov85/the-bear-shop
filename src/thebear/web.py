import os
from datetime import date, datetime, timedelta
from functools import wraps
from pathlib import Path

from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   session, url_for)

from . import db
from .errors import NotFound, ShopError
from .money import euro, margin_percent
from .orders import ACTIONS, RETURN_DAYS
from .prices import TARGET_MARGIN
from .seed import seed
from .shop import Shop


def create_app(db_path=None, clock=None, seed_demo=True):
    app = Flask(__name__)
    # set THEBEAR_SECRET outside of local demos; the default is only for running on one laptop
    app.config["SECRET_KEY"] = os.environ.get("THEBEAR_SECRET", "the-bear-local-dev-key")

    if db_path is None:
        folder = Path(__file__).resolve().parents[2] / "instance"
        folder.mkdir(exist_ok=True)
        db_path = folder / "thebear.db"
    con = db.connect(db_path)
    if db.is_empty(con):
        db.create_tables(con)
        if seed_demo:
            seed(con, (clock.today() if clock else None))
    app.shop = Shop(con, clock)

    register_filters(app)
    register_routes(app)
    return app


# ---------- helpers ----------

STATUS_WORDS = {"ok": "OK", "low": "Low", "out": "Out"}


def register_filters(app):
    app.jinja_env.filters["euro"] = euro

    @app.template_filter("day")
    def day_filter(value):
        if not value:
            return "–"
        d = value if isinstance(value, date) else datetime.fromisoformat(str(value)[:10]).date()
        today = app.shop.clock.today()
        if d == today:
            return "Today"
        if d == today - timedelta(days=1):
            return "Yesterday"
        if d == today + timedelta(days=1):
            return "Tomorrow"
        return d.strftime("%a %d %b")

    # item photos live in static/img/items/<SKU>.jpg, shelf photos in static/img/shelves/<Category>.jpg
    img = Path(app.static_folder) / "img"

    @app.template_global()
    def photo(sku):
        if sku and (img / "items" / (sku + ".jpg")).exists():
            return url_for("static", filename="img/items/%s.jpg" % sku)
        return None

    @app.template_global()
    def shelf(category):
        if category and (img / "shelves" / (category + ".jpg")).exists():
            return url_for("static", filename="img/shelves/%s.jpg" % category)
        return None

    @app.template_filter("time")
    def time_filter(value):
        return str(value)[11:16] if value and len(str(value)) > 11 else ""

    @app.template_filter("css")
    def css_filter(text):
        return str(text).lower().replace(" ", "-")

    @app.context_processor
    def globals_():
        return {"user": g.get("user"), "today": app.shop.clock.today(), "STATUS_WORDS": STATUS_WORDS,
                "margin_percent": margin_percent, "TARGET_MARGIN": TARGET_MARGIN}


def login_needed(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if g.get("user") is None:
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapper


def owner_only(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if g.get("user") is None:
            return redirect(url_for("login", next=request.path))
        if g.user["role"] != "owner":
            abort(403)
        return view(*args, **kwargs)
    return wrapper


def back(default):
    return redirect(request.form.get("next") or request.referrer or default)


def register_routes(app):
    shop = app.shop

    @app.before_request
    def load_user():
        uid = session.get("user_id")
        g.user = shop.auth.get(uid) if uid else None

    @app.errorhandler(NotFound)
    def not_found(e):
        return render_template("message.html", title="Not found", text=str(e)), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("message.html", title="Owner only",
                               text="Only the shop owner can open this page."), 403

    # ---------- login ----------

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            try:
                user = shop.auth.login(request.form.get("email"), request.form.get("password"))
            except ShopError as e:
                flash(str(e), "error")
                return render_template("login.html", email=request.form.get("email", ""))
            session["user_id"] = user["id"]
            return redirect(request.args.get("next") or url_for("today"))
        return render_template("login.html", email="")

    @app.route("/demo/<who>")
    def demo_login(who):
        emails = {"owner": "aysel@thebear.test", "assistant": "nigar@thebear.test"}
        user = shop.auth.users.by_email(emails.get(who, ""))
        if user is None:
            abort(404)
        session["user_id"] = user["id"]
        return redirect(url_for("today"))

    @app.route("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login"))

    # ---------- today ----------

    @app.route("/")
    @login_needed
    def today():
        low = shop.stock.low_items()
        open_orders, counts = shop.orders.open_count()
        waiting = shop.purchasing.waiting()
        tickets = shop.purchasing.shopping_list()
        ready = shop.orders.list("Ready")
        late_ids = shop.purchasing.late_items()
        alerts = []
        for item in low:
            if item["status"] == "out":
                extra = " – %d on the way" % item["on_order"] if item["on_order"] else ""
                alerts.append(("out", item["name"] + " is out of stock", "Nothing free to sell" + extra,
                               url_for("product", product_id=item["id"])))
        for po in waiting:
            if po["late"]:
                alerts.append(("late", "%s is late" % po["supplier_name"],
                               "Expected %s – call %s" % (day_text(app, po["expected_date"]), "the supplier"),
                               url_for("supplier_order", po_id=po["id"])))
        for o in shop.orders.not_picked_up():
            alerts.append(("late", "#%d %s not picked up" % (o["id"], o["customer_name"]),
                           "Ready for %d days – call the customer or cancel" % o["days_waiting"],
                           url_for("order", order_id=o["id"])))
        for ch in shop.prices.recent_changes():
            if ch["old_cost"] is not None and ch["cost_cents"] != ch["old_cost"]:
                when = ("Starts " if ch["is_future"] else "Changed ") + day_text(app, ch["valid_from"])
                alerts.append(("price", "%s buying price %s" % (ch["product_name"], euro(ch["old_cost"]) + " → " + euro(ch["cost_cents"])),
                               when, url_for("price_edit", product_id=ch["product_id"])))
        shelves = []
        everything = shop.stock.levels()
        for cat in shop.stock.products.categories():
            items = [i for i in everything if i["category"] == cat]
            shelves.append({"name": cat, "count": len(items),
                            "low": sum(1 for i in items if i["status"] != "ok"),
                            "units": sum(i["on_hand"] for i in items)})
        return render_template("today.html", low=low, open_orders=open_orders, counts=counts, shelves=shelves, late_ids=late_ids,
                               waiting=waiting, tickets=tickets, ready=ready, alerts=alerts,
                               stock_value=shop.stock.stock_value(), sales=shop.orders.sales_last_days(),
                               ticket=tickets[0] if tickets else None)

    # ---------- stock ----------

    @app.route("/stock")
    @login_needed
    def stock():
        cat = request.args.get("cat") or None
        q = request.args.get("q") or None
        only_low = request.args.get("show") == "low"
        items = shop.stock.levels(cat, q, only_low)
        all_items = shop.stock.levels()
        return render_template("stock.html", items=items, cat=cat, q=q or "", only_low=only_low,
                               categories=shop.stock.products.categories(),
                               low_count=sum(1 for i in all_items if i["status"] != "ok"),
                               total=len(all_items))

    @app.route("/stock/<int:product_id>")
    @login_needed
    def product(product_id):
        item = shop.stock.item(product_id)
        return render_template("product.html", item=item, moves=shop.stock.history(product_id),
                               prices=shop.prices.history(product_id),
                               chart=price_chart(shop.prices.history(product_id), app.shop.clock.today()))

    @app.route("/stock/<int:product_id>/levels", methods=["POST"])
    @owner_only
    def set_levels(product_id):
        try:
            shop.stock.set_levels(product_id, request.form.get("min_level"), request.form.get("target_level"))
            flash("Minimum and target saved.", "ok")
        except ShopError as e:
            flash(str(e), "error")
        return redirect(url_for("product", product_id=product_id))

    @app.route("/count")
    @login_needed
    def count():
        cats = shop.stock.products.categories()
        cat = request.args.get("cat") or cats[0]
        items = shop.stock.levels(cat)
        done = set(session.get("counted", []))
        pick = request.args.get("item", type=int)
        current = next((i for i in items if i["id"] == pick), None)
        if current is None:
            current = next((i for i in items if i["id"] not in done), items[0] if items else None)
        areas = []
        for c in cats:
            c_items = shop.stock.levels(c)
            areas.append({"name": c, "total": len(c_items), "done": sum(1 for i in c_items if i["id"] in done)})
        nxt = None
        if current:
            idx = [i["id"] for i in items].index(current["id"])
            nxt = next((i for i in items[idx + 1:] + items[:idx] if i["id"] not in done), None)
        last = shop.stock.moves.last_count(current["id"]) if current else None
        return render_template("count.html", cat=cat, items=items, current=current, areas=areas,
                               done=done, nxt=nxt, last=last,
                               counted_total=len(done), total=len(shop.stock.levels()))

    @app.route("/count/<int:product_id>", methods=["POST"])
    @login_needed
    def save_count(product_id):
        cat = request.form.get("cat")
        try:
            diff = shop.stock.count(product_id, request.form.get("counted"), g.user["id"])
            counted = set(session.get("counted", []))
            counted.add(product_id)
            session["counted"] = list(counted)
            if diff:
                flash("Saved. Stock changed by %+d." % diff, "ok")
            else:
                flash("Saved. Count matches.", "ok")
            nxt = request.form.get("next_item")
            return redirect(url_for("count", cat=cat, item=nxt) if nxt else url_for("count", cat=cat))
        except ShopError as e:
            flash(str(e), "error")
            return redirect(url_for("count", cat=cat, item=product_id))

    @app.route("/count/restart", methods=["POST"])
    @login_needed
    def restart_count():
        session["counted"] = []
        return redirect(url_for("count"))

    @app.route("/stock/new", methods=["GET", "POST"])
    @owner_only
    def product_new():
        suppliers = shop.purchasing.suppliers.all()
        if request.method == "POST":
            f = request.form
            try:
                pid = shop.catalog.add_product(f.get("sku"), f.get("name"), f.get("category"), f.get("unit"),
                                               f.get("min_level"), f.get("target_level"), f.get("supplier_id"),
                                               f.get("sell"), f.get("cost"), f.get("start_qty"), g.user["id"])
                flash("Item added.", "ok")
                return redirect(url_for("product", product_id=pid))
            except ShopError as e:
                flash(str(e), "error")
        return render_template("product_new.html", suppliers=suppliers, f=request.form,
                               categories=shop.stock.products.categories())

    # ---------- customer orders ----------

    @app.route("/orders")
    @login_needed
    def orders():
        status = request.args.get("status") or None
        _, counts = shop.orders.open_count()
        return render_template("orders.html", orders=shop.orders.list(status), status=status, counts=counts)

    @app.route("/orders/new", methods=["GET", "POST"])
    @login_needed
    def order_new():
        items = shop.stock.levels()
        if request.method == "POST":
            f = request.form
            wanted = [(i["id"], f.get("qty_%d" % i["id"], "")) for i in items]
            try:
                oid = shop.orders.create(f.get("customer"), f.get("phone"), wanted, g.user["id"],
                                         f.get("pickup_date") or None, f.get("note"))
                if f.get("confirm"):
                    try:
                        shop.orders.move(oid, "Confirmed", g.user["id"])
                        flash("Order #%d saved and confirmed. Items are kept aside." % oid, "ok")
                    except ShopError as e:
                        flash("Order #%d saved as New, but not confirmed: %s" % (oid, e), "error")
                else:
                    flash("Order #%d saved as New." % oid, "ok")
                return redirect(url_for("order", order_id=oid))
            except ShopError as e:
                flash(str(e), "error")
        return render_template("order_new.html", items=items, f=request.form,
                               categories=shop.stock.products.categories())

    @app.route("/orders/<int:order_id>")
    @login_needed
    def order(order_id):
        order, lines, events, returns = shop.orders.detail(order_id)
        return render_template("order.html", order=order, lines=lines, events=events, returns=returns,
                               ACTIONS=ACTIONS, RETURN_DAYS=RETURN_DAYS, products=shop.stock.levels())

    @app.route("/orders/<int:order_id>/move", methods=["POST"])
    @login_needed
    def order_move(order_id):
        to = request.form.get("to")
        try:
            shop.orders.move(order_id, to, g.user["id"], request.form.get("note") or None)
            flash("Order is now %s." % to, "ok")
        except ShopError as e:
            flash(str(e), "error")
        return redirect(url_for("order", order_id=order_id))

    @app.route("/orders/<int:order_id>/items", methods=["POST"])
    @login_needed
    def order_add_item(order_id):
        try:
            shop.orders.add_item(order_id, request.form.get("product_id"), request.form.get("qty"))
        except (ShopError, ValueError, TypeError) as e:
            flash(str(e) if isinstance(e, ShopError) else "Choose an item and an amount.", "error")
        return redirect(url_for("order", order_id=order_id))

    @app.route("/orders/<int:order_id>/items/<int:line_id>/remove", methods=["POST"])
    @login_needed
    def order_remove_item(order_id, line_id):
        try:
            shop.orders.remove_item(order_id, line_id)
        except ShopError as e:
            flash(str(e), "error")
        return redirect(url_for("order", order_id=order_id))

    @app.route("/orders/<int:order_id>/return", methods=["POST"])
    @login_needed
    def order_return(order_id):
        f = request.form
        line_id = f.get("line_id", type=int)
        try:
            if line_id is None:
                raise ShopError("Choose the item that came back.")
            refund = shop.orders.return_item(order_id, line_id, f.get("qty"), f.get("reason"),
                                             f.get("condition") == "shelf", g.user["id"])
            flash("Return saved. Give back %s to the customer." % euro(refund), "ok")
        except ShopError as e:
            flash(str(e), "error")
        return redirect(url_for("order", order_id=order_id))

    # ---------- supplier orders ----------

    @app.route("/restock")
    @owner_only
    def restock():
        tickets = shop.purchasing.shopping_list()
        suppliers = shop.purchasing.suppliers.all()
        sid = request.args.get("supplier", type=int)
        if sid is None:
            sid = tickets[0]["supplier_id"] if tickets else (suppliers[0]["id"] if suppliers else None)
        supplier = shop.purchasing.suppliers.get(sid) if sid else None
        items = shop.purchasing.supplier_items(sid, request.args.get("item", type=int)) if sid else []
        late_ids = shop.purchasing.late_items()
        for i in items:
            i["late"] = i["id"] in late_ids
            i["cost_change"] = shop.prices.cost_change(i["id"])
        by_supplier = {t["supplier_id"]: t for t in tickets}
        return render_template("restock.html", tickets=tickets, suppliers=suppliers, supplier=supplier,
                               items=items, by_supplier=by_supplier, waiting=shop.purchasing.waiting(),
                               arrives=(shop.clock.today() + timedelta(days=supplier["lead_days"])) if supplier else None)

    @app.route("/restock/send", methods=["POST"])
    @owner_only
    def restock_send():
        f = request.form
        sid = f.get("supplier_id", type=int)
        if sid is None:
            flash("Choose a supplier first.", "error")
            return redirect(url_for("restock"))
        items = [(int(k[4:]), v) for k, v in f.items() if k.startswith("qty_") and k[4:].isdigit()]
        try:
            po_id = shop.purchasing.send(sid, items, g.user["id"], f.get("note"))
            flash("Order #%d sent to %s." % (po_id, shop.purchasing.suppliers.get(sid)["name"]), "ok")
            return redirect(url_for("supplier_order", po_id=po_id))
        except ShopError as e:
            flash(str(e), "error")
            return redirect(url_for("restock", supplier=sid))

    @app.route("/restock/orders")
    @owner_only
    def supplier_orders():
        return render_template("supplier_orders.html", waiting=shop.purchasing.waiting(),
                               history=shop.purchasing.history())

    @app.route("/restock/orders/<int:po_id>")
    @login_needed
    def supplier_order(po_id):
        po, lines, deliveries = shop.purchasing.detail(po_id)
        return render_template("supplier_order.html", po=po, lines=lines, deliveries=deliveries)

    @app.route("/restock/orders/<int:po_id>/receive", methods=["POST"])
    @login_needed
    def supplier_receive(po_id):
        f = request.form
        _, lines, _ = shop.purchasing.detail(po_id)
        amounts = {l["id"]: (f.get("good_%d" % l["id"]) or 0, f.get("bad_%d" % l["id"]) or 0) for l in lines}
        try:
            shop.purchasing.receive(po_id, amounts, g.user["id"], f.get("note"))
            flash("Delivery saved. Good items are on the shelf now.", "ok")
        except ShopError as e:
            flash(str(e), "error")
        return redirect(url_for("supplier_order", po_id=po_id))

    @app.route("/restock/orders/<int:po_id>/close", methods=["POST"])
    @owner_only
    def supplier_close(po_id):
        try:
            shop.purchasing.close_rest(po_id)
            flash("Order closed. The rest will not be waited for.", "ok")
        except ShopError as e:
            flash(str(e), "error")
        return redirect(url_for("supplier_order", po_id=po_id))

    @app.route("/restock/orders/<int:po_id>/cancel", methods=["POST"])
    @owner_only
    def supplier_cancel(po_id):
        try:
            shop.purchasing.cancel(po_id)
            flash("Order cancelled.", "ok")
        except ShopError as e:
            flash(str(e), "error")
        return redirect(url_for("supplier_order", po_id=po_id))

    @app.route("/suppliers", methods=["GET", "POST"])
    @owner_only
    def suppliers():
        if request.method == "POST":
            f = request.form
            try:
                shop.purchasing.add_supplier(f.get("name"), f.get("contact"), f.get("phone"), f.get("lead_days"))
                flash("Supplier added.", "ok")
                return redirect(url_for("suppliers"))
            except ShopError as e:
                flash(str(e), "error")
        return render_template("suppliers.html", suppliers=shop.purchasing.suppliers.all(), f=request.form)

    # ---------- prices ----------

    @app.route("/prices")
    @login_needed
    def prices():
        cats = shop.stock.products.categories()
        cat = request.args.get("cat") or None
        items = shop.stock.levels(cat)
        for i in items:
            i["margin"] = margin_percent(i["sell_cents"], i["cost_cents"])
        return render_template("prices.html", items=items, cat=cat, categories=cats,
                               changes=shop.prices.recent_changes(30))

    @app.route("/prices/<int:product_id>", methods=["GET", "POST"])
    @login_needed
    def price_edit(product_id):
        if request.method == "POST":
            if g.user["role"] != "owner":
                abort(403)
            f = request.form
            try:
                start = shop.prices.change(product_id, f.get("sell"), f.get("cost"), f.get("valid_from"),
                                           g.user["id"], f.get("note"))
                flash("New price saved from %s. Old orders keep their price." % day_text(app, start), "ok")
                return redirect(url_for("price_edit", product_id=product_id))
            except ShopError as e:
                flash(str(e), "error")
        item = shop.stock.item(product_id)
        history = shop.prices.history(product_id)
        return render_template("price_edit.html", item=item, history=history, f=request.form,
                               chart=price_chart(history, shop.clock.today()))


def day_text(app, value):
    return app.jinja_env.filters["day"](value)


def price_chart(history, today, width=560, height=160):
    """Step line of selling and buying price over time (simple SVG, no library)."""
    if not history:
        return None
    first = date.fromisoformat(history[0]["valid_from"])
    last = max(today, date.fromisoformat(history[-1]["valid_from"])) + timedelta(days=3)
    span = max((last - first).days, 1)
    top = max(h["sell_cents"] for h in history) * 1.15
    pad_l, pad_b = 44, 22

    def x(d):
        return pad_l + (date.fromisoformat(d) - first).days / span * (width - pad_l - 10)

    def y(c):
        return (height - pad_b) - c / top * (height - pad_b - 8)

    def path(key):
        pts = []
        for i, h in enumerate(history):
            px, py = x(h["valid_from"]), y(h[key])
            if i:
                pts.append("H %.1f" % px)
            pts.append(("M %.1f %.1f" if not i else "V %.1f") % ((px, py) if not i else (py,)))
        pts.append("H %.1f" % x(last.isoformat()))
        return " ".join(pts)

    steps = []
    for h in history:
        steps.append({"x": x(h["valid_from"]), "sell_y": y(h["sell_cents"]), "cost_y": y(h["cost_cents"]),
                      "sell": h["sell_cents"], "cost": h["cost_cents"], "day": h["valid_from"]})
    grid = []
    for frac in (0.25, 0.5, 0.75, 1.0):
        c = top / 1.15 * frac
        grid.append({"y": y(c), "label": euro(int(round(c / 50.0) * 50))})
    return {"w": width, "h": height, "sell": path("sell_cents"), "cost": path("cost_cents"), "steps": steps,
            "grid": grid, "today_x": x(today.isoformat()), "first": first, "last": last, "pad_l": pad_l,
            "base_y": height - pad_b}
