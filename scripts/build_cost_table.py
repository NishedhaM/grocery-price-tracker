"""Build the cost table used by the optimisation model.

    python scripts/build_cost_table.py --db C:\\grocery-data\\grocery_prices.db --out data/cost_table.csv

One row per (date, store, basket item): the product chosen by the matching
rules (src/basket.py pick_best, cheapest equivalent) and its price scaled to
the basket pack size. Candidates are the item's own search results plus the
store's catalogue rows of the same day ('promotion' rows are left out).

Columns: scrape_date, store, basket_id, item, category, pack_size, monthly_qty,
product, pack_size_ratio, price_per_basket_pack, item_median, flag
flag = 'outlier' when the price is more than 3x above or below the item's
median over all stores and days (these are usually scrape glitches such as a
price per 100 g read as a price per pack, and should be excluded or checked).

A second file, <out>_days.csv, lists for every date how many of the 70 items
have a price at all three stores ('complete days' for the model).
"""
import argparse
import collections
import csv
import re
import sqlite3
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import basket  # noqa: E402

STORES = ("keells", "cargills", "arpico")
OUTLIER_FACTOR = 3.0


def num(v):
    """Prices are sometimes stored as text ('1,200.00', 'Rs 450.00')."""
    if v in (None, ""):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r"\d[\d,]*(?:\.\d+)?", str(v))
    return float(m.group(0).replace(",", "")) if m else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", required=True)
    ap.add_argument("--out", default=str(ROOT / "data" / "cost_table.csv"))
    ap.add_argument("--basket", default=str(basket.BASKET_PATH))
    args = ap.parse_args()

    items = basket.load_basket(Path(args.basket))
    conn = sqlite3.connect(f"file:{args.db}?mode=ro", uri=True)
    own = collections.defaultdict(list)
    pool = collections.defaultdict(list)
    for d, s, cat, name, price, unit, uom, stream in conn.execute(
            "SELECT scrape_date, store, category, item_name, price, unit, uom, source_stream "
            "FROM price_snapshots WHERE source_stream IN ('basket','catalog') AND price IS NOT NULL"):
        p = num(price)
        if not p or s not in STORES:
            continue
        row = dict(item_name=name, price=p, unit=unit, uom=uom)
        (own[(d, s, cat)] if stream == "basket" else pool[(d, s)]).append(row)

    picks = []
    for d, s in sorted({(d, s) for d, s, _ in own} | set(pool)):
        for it in items:
            cands = own.get((d, s, it["basket_id"]), []) + pool.get((d, s), [])
            best = basket.pick_best(cands, it) if cands else None
            if best:
                picks.append((d, s, it, best))

    med = {}
    by_item = collections.defaultdict(list)
    for d, s, it, b in picks:
        by_item[it["basket_id"]].append(b["scaled_price"])
    for k, v in by_item.items():
        med[k] = statistics.median(v)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cols = ["scrape_date", "store", "basket_id", "item", "category", "pack_size", "monthly_qty",
            "product", "pack_size_ratio", "price_per_basket_pack", "item_median", "flag"]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for d, s, it, b in picks:
            m = med[it["basket_id"]]
            flag = "outlier" if (b["scaled_price"] > m * OUTLIER_FACTOR or b["scaled_price"] < m / OUTLIER_FACTOR) else ""
            w.writerow([d, s, it["basket_id"], it["item"], it["category"], it["pack_size"], it["monthly_qty"],
                        b["item_name"], b["size_ratio"], b["scaled_price"], round(m, 2), flag])

    # complete-days summary: items priced at all three stores that day
    have = collections.defaultdict(set)
    for d, s, it, b in picks:
        have[(d, it["basket_id"])].add(s)
    days = sorted({d for d, _ in have})
    days_path = out.with_name(out.stem + "_days.csv")
    with open(days_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["scrape_date", "items_at_all_3_stores", "of_total", "keells_items", "cargills_items", "arpico_items"])
        for d in days:
            full = sum(1 for it in items if len(have.get((d, it["basket_id"]), ())) == 3)
            per = {s: sum(1 for it in items if s in have.get((d, it["basket_id"]), ())) for s in STORES}
            w.writerow([d, full, len(items), per["keells"], per["cargills"], per["arpico"]])
    flagged = sum(1 for d, s, it, b in picks
                  if b["scaled_price"] > med[it["basket_id"]] * OUTLIER_FACTOR or b["scaled_price"] < med[it["basket_id"]] / OUTLIER_FACTOR)
    print(f"cost table: {len(picks)} rows, {flagged} flagged outliers -> {out}")
    print(f"days summary -> {days_path}")
    best = sorted(days, key=lambda d: -sum(1 for it in items if len(have.get((d, it['basket_id']), ())) == 3))[:5]
    print("days with most items priced at all 3 stores:",
          ", ".join(f"{d} ({sum(1 for it in items if len(have.get((d, it['basket_id']), ())) == 3)})" for d in best))


if __name__ == "__main__":
    main()
