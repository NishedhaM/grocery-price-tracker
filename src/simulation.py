"""Simulation evaluation (proposal Section 8.1 A) - no participants needed.

For every week of collected data and every standard household basket, the optimiser's plan is
compared with the four baselines of the proposal:

  1  single_cash     all items at the single cheapest store, paid in cash
  2  single_card     all items at the single cheapest store, paid with the best card held
  3  optimised_cash  cross-store optimisation WITHOUT card offers (ILP, offers off)
  4  full_model      cross-store optimisation WITH store prices and card offers (ILP)

Baseline 3 -> 4 isolates the value of card optimisation (RQ3); baseline 1 -> 4 is the headline saving.
Card portfolios of 1, 2 and 3 cards are tested.

"Single store" note: no store stocks every basket item, so the items a store lacks are bought at the
cheapest other store in cash (card offers only ever apply at the main store in baseline 2).
"""
import csv
import datetime as dt
import itertools
import statistics
from collections import defaultdict

from . import optimizer as O

REFERENCE_SIZE = 4        # assumption: the quantities in data/basket.csv describe a household of 4


def week_ranges(first_day, last_day):
    """Monday-start weeks that overlap [first_day, last_day]: list of (monday, sunday)."""
    d = first_day - dt.timedelta(days=first_day.weekday())
    out = []
    while d <= last_day:
        out.append((d, d + dt.timedelta(days=6)))
        d += dt.timedelta(days=7)
    return out


def store_coverage(cost_table, first_day, last_day):
    """{monday: {store: number of basket items with a usable price scraped in that week itself}}."""
    seen = defaultdict(lambda: defaultdict(set))
    with open(cost_table, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            d = dt.date.fromisoformat(r["scrape_date"])
            if r["flag"] or not first_day <= d <= last_day:
                continue
            seen[d - dt.timedelta(days=d.weekday())][r["store"]].add(r["basket_id"])
    return {w: {s: len(v.get(s, ())) for s in O.STORES} for w, v in sorted(seen.items())}


def incomplete_weeks(cost_table, first_day, last_day, min_share=0.75):
    """Weeks in which some store priced fewer than min_share of the items it covers in its best week.

    Such weeks must be left out: with most of one store's prices missing (Cargills had only vegetables and
    fruits from 30 Nov to 22 Dec 2026) the plan and the baselines are really a two-store comparison.
    Returns {monday: {store: items}} for the incomplete weeks only."""
    cov = store_coverage(cost_table, first_day, last_day)
    best = {s: max((c[s] for c in cov.values()), default=0) for s in O.STORES}
    return {w: c for w, c in cov.items() if any(c[s] < min_share * best[s] for s in O.STORES)}


def household_basket(items, size, ref=REFERENCE_SIZE):
    """Scale every quantity by size/ref (fractions of a pack are allowed - cost is linear)."""
    k = size / ref
    return [dict(it, qty=it["qty"] * k) for it in items]


def portfolios(banks, sizes=(1, 2, 3)):
    """All card portfolios of the given sizes, as tuples of normalised bank keys."""
    banks = sorted(banks)
    return [c for n in sizes for c in itertools.combinations(banks, n) if n <= len(banks)]


def single_store_best_card(items, price, offers, shop_days, cards):
    """Baseline 2: cheapest of {main store s} with the best offer of the held cards at s."""
    stores = [s for s in O.STORES if any((s, it["id"]) in price for it in items)]
    held = {O.norm_bank(c) for c in cards}
    offers = [o for o in offers if o["bank"] in held]
    best = None
    for s in stores:
        main, rest = [], 0.0
        for it in items:
            if (s, it["id"]) in price:
                main.append(it)
            else:
                rest += min(price[(t, it["id"])] for t in stores if (t, it["id"]) in price) * it["qty"]
        spend = sum(price[(s, it["id"])] * it["qty"] for it in main)
        disc = O.visit_discount(s, main, price, offers, shop_days)[0] if main else 0.0
        c = spend - disc + rest
        best = c if best is None else min(best, c)
    return best


def cash_baselines(items, price, shop_days):
    """Baselines 1 and 3 do not depend on the cards held, so they are computed once per basket."""
    b = O.baselines(items, price, [], shop_days)
    return b["B2 best_single_store"], b["B3 greedy_item"]


def evaluate_week(items, price, offers, shop_days, cards, cash1, opt_cash):
    """One row of results for one basket, one week and one card portfolio."""
    full = O.solve(items, price, offers, shop_days, cards=list(cards))
    if full["status"] != "Optimal":
        raise RuntimeError(f"ILP not optimal: {full['status']}")
    single_card = single_store_best_card(items, price, offers, shop_days, cards)
    return dict(
        baseline1_single_cash=cash1,
        baseline2_single_card=single_card,
        baseline3_optimised_cash=opt_cash,
        baseline4_full_model=full["total"],
        saving_vs_b1=cash1 - full["total"],
        saving_vs_b1_pct=(cash1 - full["total"]) / cash1 * 100,
        card_value=opt_cash - full["total"],
        card_value_pct=(opt_cash - full["total"]) / opt_cash * 100,
        stores_used=len(full["stores"]),
        offers_used=";".join(sorted(d["offer"] for d in full["stores"].values() if d["offer"])),
        solve_seconds=full["seconds"],
    )


def run(cost_table, offers, base_items_fn, sizes, first_day, last_day, card_sizes=(1, 2, 3), progress=None,
        skipped=None, skip_weeks=()):
    """Full simulation. `base_items_fn(path, as_of)` is O.load_prices (injected so tests can fake it).
    A week is skipped (and added to `skipped`, if given) when no price was scraped during that week itself,
    because the 7-day look-back would then silently reuse last week's prices. Mondays in `skip_weeks`
    (see incomplete_weeks) are left out too.
    Returns a list of row dicts."""
    banks = sorted({o["bank"] for o in offers})
    pfs = portfolios(banks, card_sizes)
    name = {o["bank"]: o["bank_name"] for o in offers}
    rows = []
    for monday, sunday in week_ranges(first_day, last_day):
        if monday in skip_weeks:
            continue
        as_of = min(sunday, last_day)
        items, price, dropped, newest = base_items_fn(cost_table, as_of=as_of)
        if not items or newest is None or newest < monday.isoformat():
            if skipped is not None:
                skipped.append((monday.isoformat(), newest))
            continue
        stores_priced = sorted({s for (s, _) in price})
        shop_days = [monday + dt.timedelta(days=i) for i in range(7)]
        for size in sizes:
            basket = household_basket(items, size)
            cash1, opt_cash = cash_baselines(basket, price, shop_days)
            for pf in pfs:
                row = evaluate_week(basket, price, offers, shop_days, pf, cash1, opt_cash)
                row.update(week_start=monday.isoformat(), household_size=size, n_items=len(basket),
                           n_dropped=len(dropped), stores_priced=len(stores_priced),
                           portfolio="+".join(name[b] for b in pf), n_cards=len(pf), price_date=newest)
                rows.append(row)
        if progress:
            progress(monday)
    return rows


COLS = ["week_start", "household_size", "n_cards", "portfolio", "n_items", "n_dropped", "stores_priced",
        "price_date", "baseline1_single_cash", "baseline2_single_card", "baseline3_optimised_cash",
        "baseline4_full_model", "saving_vs_b1", "saving_vs_b1_pct", "card_value", "card_value_pct",
        "stores_used", "offers_used", "solve_seconds"]


def summarise(rows, by):
    """Mean / sd / min / max of the headline percentages, grouped by the given keys."""
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(r[k] for k in by)].append(r)
    out = []
    for key, rs in sorted(groups.items()):
        def stat(field):
            v = [r[field] for r in rs]
            return statistics.mean(v), (statistics.stdev(v) if len(v) > 1 else 0.0), min(v), max(v)
        s, c = stat("saving_vs_b1_pct"), stat("card_value_pct")
        out.append(dict(zip(by, key), n=len(rs),
                        saving_pct_mean=s[0], saving_pct_sd=s[1], saving_pct_min=s[2], saving_pct_max=s[3],
                        card_value_pct_mean=c[0], card_value_pct_sd=c[1],
                        b1_mean=statistics.mean(r["baseline1_single_cash"] for r in rs),
                        b2_mean=statistics.mean(r["baseline2_single_card"] for r in rs),
                        b3_mean=statistics.mean(r["baseline3_optimised_cash"] for r in rs),
                        b4_mean=statistics.mean(r["baseline4_full_model"] for r in rs),
                        saving_rs_mean=statistics.mean(r["saving_vs_b1"] for r in rs)))
    return out


# --------------------------------------------------------------------------
# sensitivity (proposal 6, Phase 2 validation point 4) and solve-time benchmark (point 3)
# --------------------------------------------------------------------------
def scale_offers(offers, rate=1.0, cap=1.0, min_bill=1.0):
    """Copy of the offers with discount rate, maximum discount and minimum bill multiplied by the factors.
    A missing cap (None) stays missing."""
    out = []
    for o in offers:
        n = dict(o)
        n["pct"] = o["pct"] * rate
        n["max_disc"] = None if o["max_disc"] is None else o["max_disc"] * cap
        n["min_bill"] = o["min_bill"] * min_bill
        out.append(n)
    return out


SENS_PARAMS = ("rate", "cap", "min_bill")
SENS_FACTORS = (0.5, 0.75, 1.0, 1.25, 1.5)


def sensitivity(items, price, offers, shop_days, cards, factors=SENS_FACTORS):
    """Vary one parameter at a time (all offers together) and re-solve.
    Returns rows: parameter, factor, total cost, saving vs the no-offer optimum, offers used."""
    base = O.solve(items, price, [], shop_days, cards=list(cards))["total"]
    rows = []
    for p in SENS_PARAMS:
        for f in factors:
            r = O.solve(items, price, scale_offers(offers, **{p: f}), shop_days, cards=list(cards))
            rows.append(dict(parameter=p, factor=f, total=r["total"], card_value=base - r["total"],
                             card_value_pct=(base - r["total"]) / base * 100,
                             offers_used=";".join(sorted(d["offer"] for d in r["stores"].values() if d["offer"]))))
    return rows


def benchmark(items, price, offers, shop_days, item_counts=(20, 40, 60, 70), payment_options=(1, 2, 3, 4),
              reps=5, seed=1):
    """Solve-time benchmark. 'Payment options' = cash plus (n-1) cards. Random item subsets / card choices."""
    import random
    rng = random.Random(seed)
    banks = sorted({o["bank"] for o in offers})
    rows = []
    for n in item_counts:
        n = min(n, len(items))
        for k in payment_options:
            for rep in range(reps):
                subset = rng.sample(items, n) if n < len(items) else list(items)
                cards = rng.sample(banks, min(k - 1, len(banks)))
                r = O.solve(subset, price, offers, shop_days, cards=cards)
                rows.append(dict(items=n, payment_options=k, rep=rep, cards="+".join(cards) or "cash only",
                                 seconds=r["seconds"], status=r["status"], total=r["total"]))
    return rows
