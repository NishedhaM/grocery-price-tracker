"""Simulation evaluation (proposal 8.1 A): four baselines x weekly prices x household baskets x card portfolios.

    python scripts/run_simulation.py
    python scripts/run_simulation.py --from 2026-11-09 --sizes 2,3,4,5,6

Writes data/simulation_results.csv (one row per week/basket/portfolio), data/simulation_summary.csv and
data/simulation_summary.md (tables for the thesis).
"""
import argparse
import csv
import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import optimizer as O  # noqa: E402
from src import simulation as S  # noqa: E402


def md_table(rows, cols, heads):
    out = ["| " + " | ".join(heads) + " |", "|" + "|".join("---" for _ in heads) + "|"]
    for r in rows:
        cells = []
        for c in cols:
            v = r[c]
            cells.append(f"{v:,.1f}" if isinstance(v, float) else str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cost-table", default=str(ROOT / "data" / "cost_table.csv"))
    ap.add_argument("--offers", default=str(ROOT / "data" / "card_offers.csv"))
    ap.add_argument("--from", dest="first", default="2026-11-09", help="first day to simulate (card offers start 2026-11-08)")
    ap.add_argument("--to", dest="last", default=None, help="last day (default: newest price in the cost table)")
    ap.add_argument("--sizes", default="2,3,4,5,6", help="household sizes (quantities scale with size/4)")
    ap.add_argument("--min-stores", type=int, default=3, help="skip weeks priced at fewer stores")
    ap.add_argument("--min-coverage", type=float, default=0.75,
                    help="skip weeks where a store priced under this share of its best week's items (0 = keep all)")
    ap.add_argument("--exclude-offers", default="", help="comma list of offer ids to leave out, e.g. O07")
    ap.add_argument("--tag", default="", help="suffix for the output file names, e.g. _no_O07")
    ap.add_argument("--out-dir", default=str(ROOT / "data"))
    a = ap.parse_args()

    offers = O.load_offers(a.offers)
    left_out = {x.strip().upper() for x in a.exclude_offers.split(",") if x.strip()}
    if left_out:
        offers = [o for o in offers if o["offer_id"].upper() not in left_out]
        print(f"Leaving out offers: {sorted(left_out)}")
    last = dt.date.fromisoformat(a.last) if a.last else None
    if last is None:
        with open(a.cost_table, newline="", encoding="utf-8") as f:
            last = max(dt.date.fromisoformat(r["scrape_date"]) for r in csv.DictReader(f))
    first = dt.date.fromisoformat(a.first)
    sizes = [int(x) for x in a.sizes.split(",")]
    print(f"Simulating {first} .. {last}, household sizes {sizes}, assuming basket.csv = household of {S.REFERENCE_SIZE}")
    skipped = []
    thin = S.incomplete_weeks(a.cost_table, first, last, a.min_coverage) if a.min_coverage > 0 else {}
    for w, c in thin.items():
        print(f"  week of {w} SKIPPED: incomplete store data {c}")
    rows = S.run(a.cost_table, offers, O.load_prices, sizes, first, last,
                 progress=lambda w: print(f"  week of {w} done", flush=True), skipped=skipped, skip_weeks=thin)
    for w, newest in skipped:
        print(f"  week of {w} SKIPPED: no prices scraped that week (newest used {newest})")
    rows = [r for r in rows if r["stores_priced"] >= a.min_stores]
    if not rows:
        sys.exit("No weeks to report - check the dates and the cost table.")

    out = Path(a.out_dir)
    with open(out / f"simulation_results{a.tag}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=S.COLS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})

    all_cards = [r for r in rows if r["n_cards"] == 3]
    t1 = S.summarise(all_cards, ["household_size"])
    t2 = S.summarise([r for r in rows if r["household_size"] == 4], ["n_cards", "portfolio"])
    t3 = S.summarise(rows, ["n_cards"])
    t4 = S.summarise(all_cards, ["week_start"])
    with open(out / f"simulation_summary{a.tag}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        for title, t in (("by household size (all 3 cards)", t1), ("by portfolio (household of 4)", t2),
                         ("by number of cards (all sizes)", t3), ("by week (all 3 cards, all sizes)", t4)):
            w.writerow([title])
            w.writerow(list(t[0].keys()))
            for r in t:
                w.writerow([round(v, 2) if isinstance(v, float) else v for v in r.values()])
            w.writerow([])

    cols = ["n", "b1_mean", "b2_mean", "b3_mean", "b4_mean", "saving_pct_mean", "saving_pct_min", "saving_pct_max", "card_value_pct_mean"]
    heads = ["n", "1 single cash", "2 single + card", "3 optimised cash", "4 full model", "saving vs 1 (%)", "min %", "max %", "card value 3->4 (%)"]
    note = ("Baseline 1 = single cheapest store in cash. Baseline 2 = single cheapest store with the best card. "
            "Baseline 3 = ILP without card offers. Baseline 4 = ILP with card offers. ")
    if left_out:
        note += "Offers left out: " + ", ".join(sorted(left_out)) + ". "
    note += "All offers in the file are unverified; treat the card figures as provisional."
    skip_note = ("Weeks skipped for missing data: " + ", ".join(w for w, _ in skipped)) if skipped else ""
    if thin:
        skip_note += ("\n" if skip_note else "") + "Weeks skipped because one store had too few prices: " + "; ".join(
            f"{w} (" + ", ".join(f"{k} {v}" for k, v in c.items()) + " items)" for w, c in thin.items())
    md = [f"# Simulation results ({first} to {last})", "",
          f"Weeks x baskets x portfolios = {len(rows)} runs. Costs are mean Rs per month-sized basket.", "",
          "## By household size, all three cards", "", md_table(t1, ["household_size"] + cols, ["size"] + heads), "",
          "## By card portfolio, household of 4", "", md_table(t2, ["n_cards", "portfolio"] + cols, ["cards", "portfolio"] + heads), "",
          "## By number of cards, all sizes", "", md_table(t3, ["n_cards"] + cols, ["cards"] + heads), "",
          "## By week, all three cards, all sizes", "", md_table(t4, ["week_start"] + cols, ["week"] + heads), "",
          note, skip_note, ""]
    (out / f"simulation_summary{a.tag}.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md[:12]))
    print(f"\nWrote simulation_results{a.tag}.csv, simulation_summary{a.tag}.csv and .md in {out}")


if __name__ == "__main__":
    main()
