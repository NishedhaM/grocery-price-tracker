"""Give a list of items, get the cheapest way to buy them and the best bank card to use.

    python scripts/run_optimizer.py --month 2026-12                      (a month's plan)
    python scripts/run_optimizer.py --day 2026-12-29 --items my_items.csv  (what to buy on one day)

Without --items the whole 70-item basket (data/basket.csv) is used. --items takes a CSV with the
column basket_id (for example B001) or item (for example Samba rice) and an optional qty column.

The output has three parts: (1) which card / bank gives the lowest cost, (2) the shopping plan
for the best single card (or the cards given with --cards), (3) comparison with four baselines.

Options
  --day YYYY-MM-DD            plan a single shopping day: uses the newest prices (last 7 days) and only the
                              offers valid on that day. Use this for "I want to buy these today".
  --cards "peoples,hnb"       show the plan for these cards instead of the best single card
  --visit-cost 0              Rs cost you put on each store visit (travel / time)
  --max-stores 3              most stores you are willing to visit
Writes data/optimal_plan_<month>.csv (item -> store).
"""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import optimizer as O  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--month", default=None, help="YYYY-MM: prices = median of this month's data; "
                                                  "shopping days = the days of this month")
    ap.add_argument("--day", default=None, help="YYYY-MM-DD: shop on this one day, newest prices")
    ap.add_argument("--items", default=None, help="CSV of the items you want (default: whole basket)")
    ap.add_argument("--cards", default=None)
    ap.add_argument("--visit-cost", type=float, default=0.0)
    ap.add_argument("--max-stores", type=int, default=None)
    ap.add_argument("--cost-table", default=str(ROOT / "data" / "cost_table.csv"))
    ap.add_argument("--offers", default=str(ROOT / "data" / "card_offers.csv"))
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    if bool(a.month) == bool(a.day):
        sys.exit("Give exactly one of --month or --day")
    offers = O.load_offers(a.offers)
    if a.day:
        day = O.dt.date.fromisoformat(a.day)
        items, price, dropped, newest = O.load_prices(a.cost_table, as_of=day)
        days, label = [day], f"{day:%A %d %b %Y}"
        if newest is None:
            sys.exit(f"No prices in the 7 days before {a.day}. Rebuild the cost table first.")
        if (day - O.dt.date.fromisoformat(newest)).days > 1:
            print(f"WARNING: newest prices are from {newest}, {(day - O.dt.date.fromisoformat(newest)).days} days before "
                  f"{a.day}. Rebuild the cost table (build_cost_table.py) for fresher prices.")
    else:
        items, price, dropped, newest = O.load_prices(a.cost_table, a.month)
        days, label = O.month_days(a.month), a.month
        if not items:
            sys.exit(f"No prices found for {a.month} in {a.cost_table}")
    if a.items:
        items, missing = O.select_items(items, O.load_wanted(a.items))
        if missing:
            print(f"WARNING: not found or no price this month: {', '.join(missing)}")
        if not items:
            sys.exit("None of your items have a price")
    print(f"{label}: planning {len(items)} items"
          + (f" (no price at any store: {', '.join(dropped)})" if dropped and not a.items else ""))

    # (1) which card is best
    ranking = O.recommend_cards(items, price, offers, days, a.visit_cost, a.max_stores)
    print("\n1) Which bank card gives the lowest cost?")
    print(f"   {'Card(s)':36s}{'Cost (Rs)':>11s}{'Saves (Rs)':>12s}{'Saves':>8s}")
    for r in ranking:
        print(f"   {(' + '.join(r['cards']) or 'No card'):36s}{r['total']:11,.0f}{r['saving']:12,.0f}{r['saving_pct']:7.1f}%")
    singles = [r for r in ranking if len(r["keys"]) == 1]
    best_single = min(singles, key=lambda r: r["total"]) if singles else ranking[0]
    print(f"   -> Best single card: {best_single['cards'][0] if singles else 'none'}"
          f"   |   best overall: {' + '.join(ranking[0]['cards']) or 'No card'}")

    # (2) the plan
    if a.cards:
        cards = [c.strip() for c in a.cards.split(",") if c.strip()]
        plan = O.solve(items, price, offers, days, cards, a.visit_cost, a.max_stores)
        label = ", ".join(cards)
    else:
        cards, plan, label = best_single["keys"], best_single["plan"], best_single["cards"][0] if singles else "no card"
    held = {O.norm_bank(c) for c in cards}
    unver = [o["offer_id"] for o in offers if not o["verified"] and o["bank"] in held]
    print(f"\n2) Shopping plan using: {label}   (solved in {plan['seconds']:.2f} s)")
    for s, d in plan["stores"].items():
        offer = f"{d['bank']} card, offer {d['offer']}, saves Rs {d['discount']:,.0f}" if d["offer"] else "no offer used"
        print(f"   {s:9s} {d['day']:%a %d %b}  {d['n_items']:2d} items  bill Rs {d['spend']:>9,.0f}  {offer}")
    print(f"   TOTAL Rs {plan['total']:,.0f}")
    if unver:
        print(f"   NOTE: offers used here are not yet verified on the bank pages: {', '.join(unver)}")

    # (3) baselines
    base = O.baselines(items, price, offers, days, cards, a.visit_cost)
    print(f"\n3) Compared with simple methods (same card: {label})")
    print(f"   {'Method':24s}{'Cost (Rs)':>12s}{'Plan saves':>12s}")
    for name, c in base.items():
        print(f"   {name:24s}{c:12,.0f}{(c - plan['total']) / c * 100:11.1f}%")
    print(f"   {'ILP (optimal)':24s}{plan['total']:12,.0f}")

    out = Path(a.out or ROOT / "data" / f"optimal_plan_{a.day or a.month}.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["basket_id", "item", "category", "store", "monthly_qty", "price_per_pack", "line_cost"])
        for it in items:
            s = plan["assign"][it["id"]]
            p = price[(s, it["id"])]
            w.writerow([it["id"], it["name"], it["category"], s, it["qty"], p, round(p * it["qty"], 2)])
    print(f"\nItem-by-item plan -> {out}")


if __name__ == "__main__":
    main()
