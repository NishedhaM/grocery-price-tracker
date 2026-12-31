"""One-off clean-up of a copy of db/grocery_prices.db. The original is never changed.

    python scripts/clean_db.py db/grocery_prices.db db/grocery_prices_clean.db

What it does (every step prints how many rows it touched):
  1. price, mrp, promo_price saved as text ("1,200.00") -> numbers.
  2. Seylan offers whose description swallowed the website's cookie banner:
     everything from "We use cookies" onward is cut off, repeated lines removed.
  3. Builds the table basket_picks: for every day, store and basket item the
     product chosen by src.basket.pick_best, its price scaled to the basket pack
     size, and a flag when that price is far from the item's usual price
     (probably a matching or pack-size error). Raw rows are not modified; the
     ILP and the analysis should read basket_picks and skip flagged rows.
"""
import re
import shutil
import sqlite3
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import basket  # noqa: E402

OUTLIER_FACTOR = 3.0   # flag if scaled price is > 3x or < 1/3 of the item's median


def to_number(value):
    """'1,200.00', 'Rs 450.00' and '\u20a8\xa0212.50' -> a number; None if no number in it."""
    match = re.search(r"\d[\d,]*(?:\.\d+)?", str(value))
    return float(match.group().replace(",", "")) if match else None


def fix_text_prices(conn):
    for col in ("price", "mrp", "promo_price"):
        rows = conn.execute(f"SELECT id, {col} FROM price_snapshots WHERE typeof({col}) = 'text'").fetchall()
        fixed = bad = 0
        for rid, val in rows:
            num = to_number(val)
            if num is None:
                bad += 1
            else:
                fixed += 1
            conn.execute(f"UPDATE price_snapshots SET {col} = ? WHERE id = ?", (num, rid))
        print(f"  {col}: {fixed} text values converted, {bad} unreadable set to NULL")


def clean_offer_text(conn):
    rows = conn.execute("SELECT id, description FROM credit_card_promos "
                        "WHERE description LIKE '%We use cookies%'").fetchall()
    for rid, text in rows:
        text = text.split("We use cookies", 1)[0]
        seen, lines = set(), []
        for line in text.splitlines():
            key = line.strip().replace("\xa0", " ")
            if key and key not in seen:
                seen.add(key)
                lines.append(key)
        conn.execute("UPDATE credit_card_promos SET description = ? WHERE id = ?", ("\n".join(lines), rid))
    print(f"  {len(rows)} offer descriptions cleaned")


def build_basket_picks(conn):
    items = {i["basket_id"]: i for i in basket.load_basket()}
    conn.execute("DROP TABLE IF EXISTS basket_picks")
    conn.execute("""CREATE TABLE basket_picks (
        scrape_date TEXT, store TEXT, basket_id TEXT, snapshot_id INTEGER, item_name TEXT,
        pack_size_ratio REAL, scaled_price REAL, item_median REAL, flag TEXT,
        PRIMARY KEY (scrape_date, store, basket_id))""")
    # Candidates for a basket item = the search results stored for that item
    # PLUS the store's catalogue rows (Keells departments, Cargills vegetables
    # and fruits) of the same day: a product that another item's search
    # returned can still be the right one. 'promotion' rows are left out
    # (they only list the products on offer that day, which would make the
    # chosen product jump around).
    own = defaultdict(list)      # (date, store, basket_id) -> rows from that item's own search
    pool = defaultdict(list)     # (date, store) -> catalogue rows
    for r in conn.execute("SELECT id, scrape_date, store, category, item_name, price, unit, uom, source_stream "
                          "FROM price_snapshots WHERE source_stream IN ('basket', 'catalog')"):
        row = dict(id=r[0], item_name=r[4], price=r[5], unit=r[6], uom=r[7])
        if r[8] == "basket":
            own[(r[1], r[2], r[3])].append(row)
        else:
            pool[(r[1], r[2])].append(row)
    picks = []
    for (date, store) in sorted({(d, s) for d, s, _ in own} | set(pool)):
        for bid, item in items.items():
            cands = own.get((date, store, bid), []) + pool.get((date, store), [])
            best = basket.pick_best(cands, item) if cands else None
            if best:
                picks.append([date, store, bid, best["id"], best["item_name"], best["size_ratio"], best["scaled_price"]])
    by_item = defaultdict(list)
    for p in picks:
        by_item[p[2]].append(p[6])
    medians = {k: statistics.median(v) for k, v in by_item.items()}
    flagged = 0
    for p in picks:
        med = medians[p[2]]
        flag = "outlier" if (p[6] > med * OUTLIER_FACTOR or p[6] < med / OUTLIER_FACTOR) else None
        flagged += flag is not None
        conn.execute("INSERT INTO basket_picks VALUES (?,?,?,?,?,?,?,?,?)", (*p, med, flag))
    print(f"  basket_picks: {len(picks)} picks, {flagged} flagged as outliers")
    never = [(s, bid) for s in ("keells", "cargills", "arpico") for bid in items
             if not any(p[1] == s and p[2] == bid for p in picks)]
    print(f"  basket items never matched at a store: {len(never)}")
    for s, bid in never:
        print(f"     {s}: {bid} {items[bid]['item']}")


def main(src_db, out_db):
    if Path(out_db).exists():
        sys.exit(f"{out_db} already exists; choose another name")
    shutil.copyfile(src_db, out_db)
    conn = sqlite3.connect(out_db)
    print("1. text prices"); fix_text_prices(conn)
    print("2. offer text"); clean_offer_text(conn)
    print("3. basket picks"); build_basket_picks(conn)
    conn.commit()
    ok = conn.execute("PRAGMA integrity_check").fetchone()[0]
    print("integrity_check:", ok)
    conn.close()
    print("Done. Cleaned copy:", out_db)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: python scripts/clean_db.py <source.db> <cleaned_copy.db>")
    main(sys.argv[1], sys.argv[2])
