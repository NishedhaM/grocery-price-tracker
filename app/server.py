r"""Grocery Saver - web app for the optimisation model.

Start it from the project folder:

    pip install flask
    python app\server.py

then open  http://localhost:5000  in your browser. To open it on your phone (same Wi-Fi as the PC), find the
PC's IPv4 address with  ipconfig  and open  http://<that address>:5000  on the phone.

The server only runs the model in src/optimizer.py; all prices come from data/cost_table.csv and all card
offers from data/card_offers.csv. The "Refresh prices" button rebuilds the cost table from the live database
(GROCERY_DB_PATH, default C:\\grocery-data\\grocery_prices.db).
"""
import csv
import datetime as dt
import os
import subprocess
import sys
import threading
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import optimizer as O  # noqa: E402

DATA = ROOT / "data"
COST_TABLE = DATA / "cost_table.csv"
OFFERS = DATA / "card_offers.csv"
BASKET = DATA / "basket.csv"
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

app = Flask(__name__, static_folder=str(Path(__file__).resolve().parent / "static"), static_url_path="/static")
_lock = threading.Lock()
_cache = {}


# ----------------------------------------------------------------------------- data helpers
def _cached(path, loader):
    """Reload a file only when it changed on disk (cache is per file AND per loader)."""
    key = (path, loader.__name__)
    m = path.stat().st_mtime
    hit = _cache.get(key)
    if not hit or hit[0] != m:
        _cache[key] = (m, loader(path))
    return _cache[key][1]


def basket_items():
    def load(p):
        out = []
        with open(p, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                out.append(dict(id=r["basket_id"], name=r["item"], category=r["category"], pack=r["pack_size"],
                                qty=float(r["monthly_qty"] or 1)))
        return out
    return _cached(BASKET, load)


def _load_offers(p):
    return O.load_offers(p)


def offers_all():
    return _cached(OFFERS, _load_offers)


def offer_texts():
    def load(p):
        with open(p, newline="", encoding="utf-8") as f:
            return {r["offer_id"]: r for r in csv.DictReader(f)}
    return _cached(OFFERS, load)


def newest_price_date():
    def load(p):
        newest = ""
        with open(p, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["scrape_date"] > newest:
                    newest = r["scrape_date"]
        return newest
    return _cached(COST_TABLE, load) if COST_TABLE.exists() else None


def describe_offer(oid):
    r = offer_texts().get(oid)
    if not r:
        return ""
    days = r["weekdays"].replace(";", ", ") or "selected days"
    what = r["applies_to"].replace(";", ", ").replace("ALL", "everything")
    bits = [f"{r['discount_pct']}% off {what} at {r['store']}", f"on {days}"]
    if r["min_bill_lkr"] and r["min_bill_lkr"] != "0":
        bits.append(f"bill over Rs {int(float(r['min_bill_lkr'])):,}")
    if r["max_discount_lkr"]:
        bits.append(f"max Rs {int(float(r['max_discount_lkr'])):,}")
    if r["valid_to"]:
        bits.append(f"until {r['valid_to']}")
    return ", ".join(bits)


def pretty_day(d):
    return f"{DAY_NAMES[d.weekday()]} {d.day} {d:%b}"


# ----------------------------------------------------------------------------- API
@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/info")
def info():
    banks = O.banks_in(offers_all())
    return jsonify(
        newest_price_date=newest_price_date(),
        today=dt.date.today().isoformat(),
        banks=[dict(key=k, name=v) for k, v in sorted(banks.items(), key=lambda kv: kv[1])],
        offers=[dict(id=o["offer_id"], bank=o["bank_name"], verified=o["verified"], text=describe_offer(o["offer_id"]))
                for o in offers_all()],
    )


@app.get("/api/items")
def items():
    return jsonify(items=basket_items())


def _parse_request(body):
    wanted = {}
    for row in body.get("items") or []:
        try:
            q = float(row.get("qty", 1))
        except (TypeError, ValueError):
            raise ValueError(f"Quantity for {row.get('id')} is not a number")
        if q <= 0:
            raise ValueError("Quantities must be above zero")
        wanted[str(row.get("id", "")).lower()] = q
    if not wanted:
        raise ValueError("Choose at least one item")
    return wanted


@app.post("/api/optimize")
def optimize():
    body = request.get_json(silent=True) or {}
    try:
        wanted = _parse_request(body)
        if not COST_TABLE.exists():
            raise ValueError("No price table yet. Press 'Refresh prices' first.")
        newest = newest_price_date()
        warnings = []
        mode = body.get("mode", "day")
        if mode == "month":
            month = str(body.get("month") or "")
            days = O.month_days(month)                                 # raises ValueError if malformed
            all_items, price, dropped, _ = O.load_prices(COST_TABLE, month)
            label = f"Whole month {dt.date(days[0].year, days[0].month, 1):%B %Y} (median prices of the month)"
        else:
            day = dt.date.fromisoformat(str(body.get("day") or dt.date.today().isoformat()))
            as_of = min(day, dt.date.fromisoformat(newest))
            all_items, price, dropped, used = O.load_prices(COST_TABLE, as_of=as_of)
            days, label = [day], pretty_day(day) + f" {day.year}"
            if used is None:
                raise ValueError("There are no recent prices. Press 'Refresh prices'.")
            gap = (day - dt.date.fromisoformat(used)).days
            if gap > 1:
                warnings.append(f"The newest prices are from {dt.date.fromisoformat(used):%d %b}, {gap} days before this day. "
                                "Press 'Refresh prices' for fresher ones.")
        items_, missing = O.select_items(all_items, wanted)
        not_priced = [n for n in missing]
        if not items_:
            raise ValueError("None of the chosen items has a price for this period.")
        offers = offers_all()
        visit_cost = float(body.get("visit_cost") or 0)
        max_stores = int(body["max_stores"]) if body.get("max_stores") else None

        with _lock:
            ranking = O.recommend_cards(items_, price, offers, days, visit_cost, max_stores)
            singles = [r for r in ranking if len(r["keys"]) == 1]
            none_r = next(r for r in ranking if not r["keys"])
            best_single = min(singles, key=lambda r: r["total"]) if singles else none_r
            overall = ranking[0]
            pc = body.get("plan_cards", "best")
            if pc == "best":
                chosen = best_single
            elif pc == "overall":
                chosen = overall
            elif pc == "none":
                chosen = none_r
            else:
                keys = [k for k in (pc if isinstance(pc, list) else [pc])]
                plan = O.solve(items_, price, offers, days, keys, visit_cost, max_stores)
                names = O.banks_in(offers)
                chosen = dict(keys=keys, cards=[names.get(k, k) for k in keys], total=plan["total"], plan=plan)
            plan = chosen["plan"]
            base = O.baselines(items_, price, offers, days, chosen["keys"], visit_cost)

        txt = offer_texts()
        stores = []
        for s, d in plan["stores"].items():
            lines = []
            for it in sorted((i for i in items_ if plan["assign"][i["id"]] == s), key=lambda i: (i["category"], i["name"])):
                p = price[(s, it["id"])]
                lines.append(dict(id=it["id"], name=it["name"], pack=next((b["pack"] for b in basket_items() if b["id"] == it["id"]), ""),
                                  qty=it["qty"], price=p, line=round(p * it["qty"], 2)))
            stores.append(dict(store=s, day=d["day"].isoformat(), day_label=pretty_day(d["day"]), bank=d["bank"], offer_id=d["offer"],
                               offer_text=describe_offer(d["offer"]) if d["offer"] else "", discount=round(d["discount"], 2),
                               spend=round(d["spend"], 2), pay=round(d["spend"] - d["discount"], 2), items=lines,
                               verified=bool(d["offer"]) and txt.get(d["offer"], {}).get("verified", "").lower() == "yes"))
        stores.sort(key=lambda x: x["day"])
        used_unverified = [s["offer_id"] for s in stores if s["offer_id"] and not s["verified"]]
        if used_unverified:
            warnings.append("The offer used (" + ", ".join(used_unverified) + ") has not been checked on the bank's page yet, "
                            "so confirm it before you rely on the saving.")
        saving_none = none_r["total"] - chosen["total"]
        return jsonify(
            ok=True, label=label, mode=mode, newest_price_date=newest, warnings=warnings,
            not_priced=not_priced + [i for i in dropped if i.lower() in wanted],
            ranking=[dict(cards=r["cards"], keys=r["keys"], total=round(r["total"], 2), saving=round(r["saving"], 2),
                          saving_pct=round(r["saving_pct"], 1)) for r in ranking],
            best_single=dict(cards=best_single["cards"], keys=best_single["keys"]) if singles and best_single["keys"] else None,
            selected=dict(cards=chosen["cards"], keys=chosen["keys"], total=round(chosen["total"], 2),
                          saving=round(saving_none, 2), saving_pct=round(saving_none / none_r["total"] * 100, 1) if none_r["total"] else 0,
                          seconds=round(plan["seconds"], 2), stores=stores),
            baselines=[dict(name=k, cost=round(v, 2), plan_saves_pct=round((v - chosen["total"]) / v * 100, 1) if v else 0)
                       for k, v in base.items()],
        )
    except ValueError as e:
        return jsonify(ok=False, error=str(e)), 400


@app.post("/api/refresh")
def refresh():
    db = os.environ.get("GROCERY_DB_PATH") or r"C:\grocery-data\grocery_prices.db"
    if not Path(db).exists():
        return jsonify(ok=False, error=f"Database not found: {db}"), 400
    cmd = [sys.executable, str(ROOT / "scripts" / "build_cost_table.py"), "--db", db, "--out", str(COST_TABLE)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180, cwd=str(ROOT))
    except subprocess.TimeoutExpired:
        return jsonify(ok=False, error="Rebuilding the price table took too long"), 500
    if r.returncode != 0:
        return jsonify(ok=False, error=(r.stderr or r.stdout)[-400:]), 500
    return jsonify(ok=True, newest_price_date=newest_price_date(), log=r.stdout.strip().splitlines()[:3])


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    print(f"Grocery Saver is running.  On this PC open http://localhost:{port}")
    print("On your phone (same Wi-Fi) open http://<this PC's IPv4 address>:%d  (run 'ipconfig' to see it)" % port)
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
