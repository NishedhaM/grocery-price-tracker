"""Monthly grocery basket optimiser (integer linear programme, PuLP + CBC).

Decision problem
----------------
Given the 70-item monthly basket, a price for every item at every store, and the
bank-card offers the shopper can use, decide
  * which store each item is bought from,
  * on which day each store is visited (once per store per month),
  * which single card offer is used on each store visit,
so that   total cost = bills - card discounts (+ optional cost per store visit)
is as small as possible.

Rules for card offers (as in data/card_offers.csv)
  * an offer belongs to one store and one bank; it only counts if the shopper
    holds that bank's card,
  * it is valid only on certain days (weekday list, only_dates, excluded_dates,
    valid_from / valid_to),
  * discount = discount_pct x (spend on ELIGIBLE items at that store), capped
    by max_discount_lkr, and only when the WHOLE bill at that store is at least
    min_bill_lkr,
  * only one offer can be used on one store visit (a bill is paid with one card).
Not modelled: the per-item quantity limit (max_qty_per_item).

Prices are per basket pack (the product's price scaled to the pack size in
data/basket.csv), so cost of an item = price x monthly_qty.
"""
import csv
import datetime as dt
import itertools
import re
import statistics
import time
from collections import defaultdict

import pulp

STORES = ("keells", "cargills", "arpico")
WEEKDAYS = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}


# --------------------------------------------------------------------------
# loading
# --------------------------------------------------------------------------
def norm_bank(name):
    """"People's Bank" -> "peoples", "HNB" -> "hnb"."""
    s = re.sub(r"[^a-z]", "", str(name).lower())
    return s[:-4] if s.endswith("bank") and len(s) > 4 else s


def _num(v, default=None):
    v = (v or "").strip()
    if not v:
        return default
    return float(v.replace(",", ""))


def _dates(v):
    return {dt.date.fromisoformat(x.strip()) for x in (v or "").split(";") if x.strip()}


def load_offers(path):
    offers = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            wd = {WEEKDAYS[x.strip().lower()[:3]] for x in (r.get("weekdays") or "").split(";") if x.strip()}
            offers.append(dict(
                offer_id=r["offer_id"], bank=norm_bank(r["bank"]), bank_name=r["bank"],
                store=r["store"].strip().lower(),
                pct=float(r["discount_pct"]) / 100.0,
                applies_to={x.strip().lower() for x in r["applies_to"].split(";") if x.strip()},
                min_bill=_num(r.get("min_bill_lkr"), 0.0),
                max_disc=_num(r.get("max_discount_lkr")),          # None = no cap
                weekdays=wd,
                only_dates=_dates(r.get("only_dates")),
                excluded=_dates(r.get("excluded_dates")),
                valid_from=dt.date.fromisoformat(r["valid_from"]) if r.get("valid_from") else None,
                valid_to=dt.date.fromisoformat(r["valid_to"]) if r.get("valid_to") else None,
                verified=(r.get("verified") or "").strip().lower() == "yes",
            ))
    return offers


def offer_valid_on(o, day):
    if o["valid_from"] and day < o["valid_from"]:
        return False
    if o["valid_to"] and day > o["valid_to"]:
        return False
    if day in o["excluded"]:
        return False
    if o["only_dates"] and day not in o["only_dates"]:
        return False
    if o["weekdays"] and day.weekday() not in o["weekdays"]:
        return False
    return True


def offer_covers(o, item):
    a = o["applies_to"]
    return "all" in a or item["category"].lower() in a or item["id"].lower() in a


def month_days(month):
    y, m = map(int, month.split("-"))
    d = dt.date(y, m, 1)
    out = []
    while d.month == m:
        out.append(d)
        d += dt.timedelta(days=1)
    return out


def load_prices(cost_table_path, month=None, as_of=None, lookback_days=7):
    """Price per (store, basket_id), outliers excluded.

    month="2026-12"  -> median over that month (a monthly plan)
    as_of=date       -> the most recent price seen in the `lookback_days` days up to that date
                        (use this to decide what to buy on a particular day)
    Returns items (list of dicts), price {(store, id): price}, dropped (ids with no price),
    newest (the latest scrape date used, or None).
    """
    obs = defaultdict(list)
    meta = {}
    newest = None
    start = (as_of - dt.timedelta(days=lookback_days)).isoformat() if as_of else None
    with open(cost_table_path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            meta[r["basket_id"]] = dict(id=r["basket_id"], name=r["item"], category=r["category"],
                                        qty=float(r["monthly_qty"]))
            d = r["scrape_date"]
            if r["flag"]:
                continue
            if as_of:
                if not (start <= d <= as_of.isoformat()):
                    continue
            elif not d.startswith(month):
                continue
            obs[(r["store"], r["basket_id"])].append((d, float(r["price_per_basket_pack"])))
            newest = d if newest is None or d > newest else newest
    if as_of:
        price = {k: max(v)[1] for k, v in obs.items()}               # latest date wins
    else:
        price = {k: statistics.median(p for _, p in v) for k, v in obs.items()}
    items = [meta[i] for i in sorted(meta) if any((s, i) in price for s in STORES)]
    dropped = [i for i in sorted(meta) if not any((s, i) in price for s in STORES)]
    return items, price, dropped, newest


# --------------------------------------------------------------------------
# cost helpers shared by the model, the baselines and the tests
# --------------------------------------------------------------------------
def visit_discount(store, assigned, price, offers, shop_days):
    """Best (discount, offer, day) for one visit to `store` buying `assigned` (list of items).
    Tries every shopping day and every valid offer, one offer per visit."""
    spend = sum(price[(store, it["id"])] * it["qty"] for it in assigned)
    best = (0.0, None, shop_days[0] if shop_days else None)
    for o in offers:
        if o["store"] != store or spend < o["min_bill"]:
            continue
        elig = sum(price[(store, it["id"])] * it["qty"] for it in assigned if offer_covers(o, it))
        d = o["pct"] * elig
        if o["max_disc"] is not None:
            d = min(d, o["max_disc"])
        if d <= best[0] + 1e-9:
            continue
        day = next((x for x in shop_days if offer_valid_on(o, x)), None)
        if day is not None:
            best = (d, o, day)
    return best


def plan_cost(assign, price, items, offers, shop_days, visit_cost=0.0, use_offers=True):
    """Cost of a given item->store assignment, with the best day/offer chosen for each store."""
    by_store = defaultdict(list)
    for it in items:
        by_store[assign[it["id"]]].append(it)
    total, detail = 0.0, {}
    for s, lst in by_store.items():
        spend = sum(price[(s, it["id"])] * it["qty"] for it in lst)
        disc, o, day = visit_discount(s, lst, price, offers, shop_days) if use_offers else (0.0, None, None)
        detail[s] = dict(spend=spend, discount=disc, offer=o["offer_id"] if o else "", day=day, n_items=len(lst))
        total += spend - disc + visit_cost
    return total, detail


# --------------------------------------------------------------------------
# the ILP
# --------------------------------------------------------------------------
def solve(items, price, offers, shop_days, cards=None, visit_cost=0.0, max_stores=None,
          use_offers=True, time_limit=60):
    """Returns dict(total, assign{id: store}, stores{store: detail}, status, seconds)."""
    t0 = time.perf_counter()
    stores = [s for s in STORES if any((s, it["id"]) in price for it in items)]
    if cards is not None:
        held = {norm_bank(c) for c in cards}
        offers = [o for o in offers if o["bank"] in held]
    if not use_offers:
        offers = []
    offers = [o for o in offers if o["store"] in stores]
    avail = {it["id"]: [s for s in stores if (s, it["id"]) in price] for it in items}

    m = pulp.LpProblem("basket", pulp.LpMinimize)
    x = {(s, it["id"]): pulp.LpVariable(f"x_{s}_{it['id']}", cat="Binary")
         for it in items for s in avail[it["id"]]}
    y = {s: pulp.LpVariable(f"y_{s}", cat="Binary") for s in stores}
    z = {(s, d): pulp.LpVariable(f"z_{s}_{d:%Y%m%d}", cat="Binary") for s in stores for d in shop_days}

    for it in items:
        m += pulp.lpSum(x[(s, it["id"])] for s in avail[it["id"]]) == 1
        for s in avail[it["id"]]:
            m += x[(s, it["id"])] <= y[s]
    for s in stores:
        m += pulp.lpSum(z[(s, d)] for d in shop_days) == y[s]          # one visit day per store
    if max_stores:
        m += pulp.lpSum(y.values()) <= max_stores

    spend = {s: pulp.lpSum(price[(s, it["id"])] * it["qty"] * x[(s, it["id"])]
                           for it in items if (s, it["id"]) in price) for s in stores}
    disc, use = {}, {}
    for o in offers:
        s = o["store"]
        days = [d for d in shop_days if offer_valid_on(o, d)]
        if not days:
            continue
        oid = o["offer_id"]
        u = {d: pulp.LpVariable(f"u_{oid}_{d:%Y%m%d}", cat="Binary") for d in days}
        v = pulp.lpSum(u.values())                                     # 1 if the offer is used
        for d in days:
            m += u[d] <= z[(s, d)]                                      # only on the visit day
        m += spend[s] >= o["min_bill"] * v                              # whole bill must reach the minimum
        elig = pulp.lpSum(price[(s, it["id"])] * it["qty"] * x[(s, it["id"])]
                          for it in items if (s, it["id"]) in price and offer_covers(o, it))
        big = o["pct"] * sum(max(price[(t, it["id"])] for t in avail[it["id"]]) * it["qty"]
                             for it in items if offer_covers(o, it))
        if o["max_disc"] is not None:
            big = min(big, o["max_disc"])
        dv = pulp.LpVariable(f"d_{oid}", lowBound=0)
        m += dv <= o["pct"] * elig
        m += dv <= big * v
        disc[oid], use[oid] = dv, (o, u)
    for s in stores:                                                    # one offer per store visit
        here = [use[o["offer_id"]][1] for o in offers if o["store"] == s and o["offer_id"] in use]
        if here:
            m += pulp.lpSum(sum(u.values()) for u in here) <= 1

    m += (pulp.lpSum(spend.values()) - pulp.lpSum(disc.values()) + visit_cost * pulp.lpSum(y.values()))
    m.solve(pulp.PULP_CBC_CMD(msg=0, timeLimit=time_limit))
    status = pulp.LpStatus[m.status]
    secs = time.perf_counter() - t0
    if status != "Optimal":
        return dict(status=status, seconds=secs, total=None, assign={}, stores={})

    assign = {it["id"]: next(s for s in avail[it["id"]] if x[(s, it["id"])].value() > 0.5) for it in items}
    detail = {}
    for s in stores:
        if y[s].value() < 0.5 or not any(assign[it["id"]] == s for it in items):
            continue                                                    # not visited (or nothing bought there)
        day = next(d for d in shop_days if z[(s, d)].value() > 0.5)
        oid, dval, bank = "", 0.0, ""
        for o in offers:
            if o["store"] == s and o["offer_id"] in use and any(u.value() > 0.5 for u in use[o["offer_id"]][1].values()):
                oid, dval, bank = o["offer_id"], disc[o["offer_id"]].value(), o["bank_name"]
        detail[s] = dict(day=day, offer=oid, bank=bank, discount=dval,
                         spend=sum(price[(s, it["id"])] * it["qty"] for it in items if assign[it["id"]] == s),
                         n_items=sum(1 for it in items if assign[it["id"]] == s))
    total = sum(d["spend"] - d["discount"] + visit_cost for d in detail.values())
    return dict(status=status, seconds=secs, total=total, assign=assign, stores=detail)


# --------------------------------------------------------------------------
# baselines
# --------------------------------------------------------------------------
def baselines(items, price, offers, shop_days, cards=None, visit_cost=0.0):
    """Four comparison methods; returns {name: total cost}.

    B1 average_store   : every item bought at a randomly chosen store (expected cost), no cards
    B2 best_single     : do the whole shop at the one cheapest store (what it lacks is bought at the
                         cheapest other store), no cards
    B3 greedy_item     : each item at its cheapest store, ignoring cards
    B4 greedy_plus_card: B3's split, then the best card offer applied afterwards
    """
    stores = [s for s in STORES if any((s, it["id"]) in price for it in items)]
    if cards is not None:
        held = {norm_bank(c) for c in cards}
        offers = [o for o in offers if o["bank"] in held]
    avail = {it["id"]: [s for s in stores if (s, it["id"]) in price] for it in items}

    # B1: expected cost; expected number of stores visited = sum_s P(s is used at least once)
    cost = sum(statistics.mean(price[(s, it["id"])] for s in avail[it["id"]]) * it["qty"] for it in items)
    exp_visits = 0.0
    for s in stores:
        p_none = 1.0
        for it in items:
            if s in avail[it["id"]]:
                p_none *= 1 - 1 / len(avail[it["id"]])
        exp_visits += 1 - p_none
    res = {"B1 average_store": cost + visit_cost * exp_visits}

    # B2: best single store
    best = None
    for s in stores:
        assign = {it["id"]: (s if s in avail[it["id"]] else min(avail[it["id"]], key=lambda t: price[(t, it["id"])]))
                  for it in items}
        c, _ = plan_cost(assign, price, items, offers, shop_days, visit_cost, use_offers=False)
        best = c if best is None else min(best, c)
    res["B2 best_single_store"] = best

    # B3 / B4: item-wise cheapest store
    greedy = {it["id"]: min(avail[it["id"]], key=lambda t: price[(t, it["id"])]) for it in items}
    res["B3 greedy_item"], _ = plan_cost(greedy, price, items, offers, shop_days, visit_cost, use_offers=False)
    res["B4 greedy_plus_card"], _ = plan_cost(greedy, price, items, offers, shop_days, visit_cost, use_offers=True)
    return res


# --------------------------------------------------------------------------
# which card / bank is best for a given list of items
# --------------------------------------------------------------------------
def banks_in(offers):
    """{normalised bank: display name} for every bank that has an offer."""
    return {o["bank"]: o["bank_name"] for o in offers}


def recommend_cards(items, price, offers, shop_days, visit_cost=0.0, max_stores=None):
    """Solve the basket once for every card scenario and rank them by total cost.

    Scenarios: no card, each bank on its own, every pair of banks, all banks.
    Returns a list (cheapest first) of dicts: cards (display names), total, saving (Rs) and
    saving_pct against paying with no card, plus the full plan.
    """
    banks = banks_in(offers)
    keys = sorted(banks)
    scenarios = [()] + [(k,) for k in keys]
    scenarios += list(itertools.combinations(keys, 2)) if len(keys) > 2 else []
    if len(keys) > 1:
        scenarios.append(tuple(keys))
    seen, out = set(), []
    for sc in scenarios:
        if sc in seen:
            continue
        seen.add(sc)
        plan = solve(items, price, offers, shop_days, cards=list(sc), visit_cost=visit_cost, max_stores=max_stores)
        if plan["status"] == "Optimal":
            out.append(dict(cards=[banks[k] for k in sc], keys=list(sc), total=plan["total"], plan=plan))
    base = next(r["total"] for r in out if not r["keys"])
    for r in out:
        r["saving"] = base - r["total"]
        r["saving_pct"] = r["saving"] / base * 100 if base else 0.0
    # a card combination is redundant if a smaller set of the same cards gives the same cost
    out = [r for r in out if not any(set(o["keys"]) < set(r["keys"]) and abs(o["total"] - r["total"]) < 0.5 for o in out)]
    out.sort(key=lambda r: (r["total"], len(r["keys"])))
    return out


def select_items(all_items, wanted):
    """Pick a sub-list of the basket. `wanted` = {basket_id or item name (lower case): qty or None}."""
    by_id = {it["id"].lower(): it for it in all_items}
    by_name = {it["name"].lower(): it for it in all_items}
    chosen, missing = [], []
    for key, qty in wanted.items():
        it = by_id.get(key) or by_name.get(key)
        if it is None:
            missing.append(key)
            continue
        it = dict(it)
        if qty is not None:
            it["qty"] = qty
        chosen.append(it)
    return chosen, missing


def load_wanted(path):
    """CSV with a column basket_id (or item) and an optional qty column."""
    wanted = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            r = {k.strip().lower(): (v or "").strip() for k, v in r.items() if k}
            key = (r.get("basket_id") or r.get("item") or "").lower()
            if key:
                wanted[key] = float(r["qty"]) if r.get("qty") else None
    return wanted
