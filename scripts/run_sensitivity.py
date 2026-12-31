"""Sensitivity analysis and solve-time benchmark (proposal Phase 2 validation, points 3 and 4).

    python scripts/run_sensitivity.py                 # both
    python scripts/run_sensitivity.py --only benchmark
    python scripts/run_sensitivity.py --only sensitivity --exclude-offers O07

Sensitivity: card discount rate, maximum discount and minimum bill are each varied by -50%..+50%
(all offers together, one parameter at a time) for a household of 4 holding each card alone and all three, over every
week that has fresh prices. Benchmark: solve time for 20/40/60/70 items with 1-4 payment options
(cash + 0..3 cards) over a 31-day shopping window.
"""
import argparse
import csv
import datetime as dt
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import optimizer as O  # noqa: E402
from src import simulation as S  # noqa: E402


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})


def run_sensitivity(a, offers, out):
    last = dt.date.fromisoformat(a.last) if a.last else dt.date.fromisoformat(
        max(r["scrape_date"] for r in csv.DictReader(open(a.cost_table, encoding="utf-8"))))
    first = dt.date.fromisoformat(a.first)
    banks = sorted({o["bank"] for o in offers})
    name = {o["bank"]: o["bank_name"] for o in offers}
    # every single card, then all cards: with all cards the uncapped offers hide the capped ones
    portfolios = [(b,) for b in banks] + [tuple(banks)]
    rows = []
    thin = S.incomplete_weeks(a.cost_table, first, last, a.min_coverage) if a.min_coverage > 0 else {}
    for monday, sunday in S.week_ranges(first, last):
        if monday in thin:
            print(f"  week of {monday} skipped (incomplete store data {thin[monday]})")
            continue
        items, price, _, newest = O.load_prices(a.cost_table, as_of=min(sunday, last))
        if not items or newest is None or newest < monday.isoformat():
            print(f"  week of {monday} skipped (no fresh prices)")
            continue
        days = [monday + dt.timedelta(days=i) for i in range(7)]
        basket = S.household_basket(items, 4)
        for pf in portfolios:
            for r in S.sensitivity(basket, price, offers, days, pf):
                r["week_start"] = monday.isoformat()
                r["portfolio"] = "+".join(name[b] for b in pf) if len(pf) < len(banks) else "all cards"
                rows.append(r)
        print(f"  week of {monday} done", flush=True)
    write_csv(out / f"sensitivity_results{a.tag}.csv", rows)
    by = defaultdict(list)
    for r in rows:
        by[(r["portfolio"], r["parameter"], r["factor"])].append(r["card_value_pct"])
    lines = ["| cards held | parameter | -50% | -25% | base | +25% | +50% |", "|---|---|---|---|---|---|---|"]
    for pf in dict.fromkeys(r["portfolio"] for r in rows):
        for p in S.SENS_PARAMS:
            cells = [f"{statistics.mean(by[(pf, p, f)]):.1f}%" for f in S.SENS_FACTORS]
            lines.append(f"| {pf} | {p} | " + " | ".join(cells) + " |")
    return lines, len({r["week_start"] for r in rows})


def run_benchmark(a, offers, out):
    items, price, _, _ = O.load_prices(a.cost_table, month=a.bench_month)
    days = O.month_days(a.bench_month)
    rows = S.benchmark(items, price, offers, days, reps=a.reps)
    write_csv(out / f"solve_time_benchmark{a.tag}.csv", rows)
    by = defaultdict(list)
    for r in rows:
        by[(r["items"], r["payment_options"])].append(r["seconds"])
    counts = sorted({k[0] for k in by})
    lines = ["| items | 1 option (cash) | 2 options | 3 options | 4 options |", "|---|---|---|---|---|"]
    for n in counts:
        lines.append(f"| {n} | " + " | ".join(
            f"{statistics.mean(by[(n, k)]):.2f} s (max {max(by[(n, k)]):.2f})" for k in (1, 2, 3, 4)) + " |")
    bad = [r for r in rows if r["status"] != "Optimal"]
    return lines, max(r["seconds"] for r in rows), len(bad), len(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cost-table", default=str(ROOT / "data" / "cost_table.csv"))
    ap.add_argument("--offers", default=str(ROOT / "data" / "card_offers.csv"))
    ap.add_argument("--only", choices=["sensitivity", "benchmark"])
    ap.add_argument("--from", dest="first", default="2026-11-09")
    ap.add_argument("--to", dest="last", default=None)
    ap.add_argument("--bench-month", default="2026-12")
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--min-coverage", type=float, default=0.75, help="as in run_simulation.py")
    ap.add_argument("--exclude-offers", default="")
    ap.add_argument("--tag", default="")
    ap.add_argument("--out-dir", default=str(ROOT / "data"))
    a = ap.parse_args()
    out = Path(a.out_dir)
    offers = O.load_offers(a.offers)
    left = {x.strip().upper() for x in a.exclude_offers.split(",") if x.strip()}
    offers = [o for o in offers if o["offer_id"].upper() not in left]
    md = ["# Sensitivity and solve-time results", ""]
    if a.only != "benchmark":
        print("Sensitivity (household of 4, each card alone and all three)")
        lines, nweeks = run_sensitivity(a, offers, out)
        md += [f"## Sensitivity: value of card optimisation (% below the no-card optimum), mean of {nweeks} weeks", "",
               "Each row changes one offer parameter, for all offers together, by the stated amount.", ""] + lines + [""]
    if a.only != "sensitivity":
        print("Solve-time benchmark")
        lines, worst, nbad, n = run_benchmark(a, offers, out)
        md += [f"## Solve time (mean s, max in brackets), 31-day window, {a.reps} repeats per cell", ""] + lines + [
            "", f"Slowest single solve: {worst:.2f} s (target <= 5 s). Runs not solved to optimality: {nbad} of {n}.", ""]
    if left:
        md += [f"Offers left out: {', '.join(sorted(left))}.", ""]
    (out / f"sensitivity_benchmark{a.tag}.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
