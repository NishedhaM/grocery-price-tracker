"""RQ1 promotion comparison (proposal: how promotions differ across the three chains for the fixed basket).

    pip install -r requirements-analysis.txt
    python scripts/run_promotions.py

Reads data/daily/*_price_snapshots.csv.gz. Writes data/promotion_summary.md, data/promotion_by_store.csv,
data/promotion_by_category.csv, data/promotion_basket_effect.csv, data/promotion_bundles.csv and two charts.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import basket, promotions as P  # noqa: E402

NAMES = {"keells": "Keells", "cargills": "Cargills", "arpico": "Arpico"}
COLOURS = {"keells": "#2a78d6", "cargills": "#eb6834", "arpico": "#1baf7a"}


def p_text(p):
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def charts(cat, eff, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    labels = [c.replace("_", " ").capitalize() for c in cat.index]
    fig, ax = plt.subplots(figsize=(8, 7))
    h = 0.26
    for k, s in enumerate(P.STORES):
        ax.barh([i + (k - 1) * h for i in range(len(cat))], cat[s].fillna(0), h * 0.9, color=COLOURS[s], label=NAMES[s])
    ax.set_yticks(range(len(cat)), labels)
    ax.invert_yaxis()
    ax.set_xlabel("Share of comparable products on promotion (%, mean over items)")
    ax.legend(frameon=False, loc="lower right")
    ax.grid(axis="x", alpha=0.25)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(out / "promotion_by_category.png", dpi=200)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4))
    days = sorted(eff.scrape_date.unique())
    for s in P.STORES:
        g = eff[eff.store == s].set_index("scrape_date").saving_pct.reindex(days)
        ax.plot(range(len(days)), g, color=COLOURS[s], marker="o", ms=4, lw=2, label=NAMES[s])
    ax.set_xticks(range(len(days)), [d[5:] for d in days], rotation=60)
    ax.set_ylim(bottom=0)
    ax.set_xlabel("Day (month-day; only days with full data at all three chains)")
    ax.set_ylabel("Basket cost cut by promotions (%)")
    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(out / "promotion_basket_effect.png", dpi=200)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--daily", default=str(ROOT / "data" / "daily"))
    ap.add_argument("--from", dest="first", default="2026-11-08")
    ap.add_argument("--out-dir", default=str(ROOT / "data"))
    a = ap.parse_args()
    out = Path(a.out_dir)
    raw = P.load_snapshots(a.daily, a.first)
    allrows = P.product_days(raw, basket.load_basket())
    days = P.common_days(allrows)
    d = allrows[allrows.scrape_date.isin(days)]
    st, cat, eff, t, bun = P.store_summary(d), P.category_table(d), P.basket_effect(d), P.tests(d), P.bundles(raw)
    st.round(2).to_csv(out / "promotion_by_store.csv", index=False)
    cat.round(1).to_csv(out / "promotion_by_category.csv")
    eff.round(2).to_csv(out / "promotion_basket_effect.csv", index=False)
    bun.to_csv(out / "promotion_bundles.csv", index=False)
    charts(cat, eff, out)

    e = eff.groupby("store").saving_pct.agg(["mean", "min", "max"])
    L = [f"# RQ1: promotions at the three chains ({days[0]} to {days[-1]})", "",
         f"Based on {len(days)} days with full basket data at all three chains and {len(d):,} comparable product-days.", "",
         "| measure | " + " | ".join(NAMES[s] for s in P.STORES) + " |", "|---|---|---|---|"]
    r = st.set_index("store")
    for label, col, fmt in (
            ("Basket items covered", "items", "{:.0f}"), ("Comparable products", "products", "{:,.0f}"),
            ("Share of products on promotion (mean over items)", "promo_share_pct", "{:.1f}%"),
            ("Items with a promotion at least once", "items_ever_on_promo_pct", "{:.0f}%"),
            ("Mean discount when on promotion", "depth_mean_pct", "{:.1f}%"),
            ("Median discount when on promotion", "depth_median_pct", "{:.1f}%"),
            ("Promoted products discounted on EVERY day seen", "always_on_pct", "{:.0f}%")):
        L.append(f"| {label} | " + " | ".join(fmt.format(r.loc[s, col]) for s in P.STORES) + " |")
    L.append("| Basket cost cut by promotions, mean (min-max) | " + " | ".join(
        f"{e.loc[s, 'mean']:.1f}% ({e.loc[s, 'min']:.1f}-{e.loc[s, 'max']:.1f})" for s in P.STORES) + " |")
    L += ["", "## Test", "",
          f"Friedman test on the promotion share of the {t['n_items']} items sold at all three chains: "
          f"chi2(2) = {t['chi2']:.2f}, {p_text(t['p'])}, Kendall's W = {t['kendall_w']:.2f}.", "",
          "| pair | mean difference (percentage points) | Holm-adjusted p (Wilcoxon) |", "|---|---|---|"]
    L += [f"| {q['pair']} | {q['mean_diff_pp']:+.1f} | {p_text(q['p_holm'])} |" for q in t["pairs"]]
    L += ["", "Robustness: the same tests when an item must be seen on a different minimum share of the days.", "",
          "| minimum share of days | items | Friedman | Keells-Cargills | Keells-Arpico | Cargills-Arpico |", "|---|---|---|---|---|---|"]
    for m in (0.0, 0.25, 0.5, 0.75, 1.0):
        u = P.tests(d, m)
        L.append(f"| {m:.0%} | {u['n_items']} | {p_text(u['p'])} | " + " | ".join(p_text(q["p_holm"]) for q in u["pairs"]) + " |")
    L += ["", "## Promotion share by category (%)", "", "| category | " + " | ".join(NAMES[s] for s in P.STORES) + " |", "|---|---|---|---|"]
    L += [f"| {c.replace('_', ' ')} | " + " | ".join("-" if v != v else f"{v:.0f}" for v in cat.loc[c]) + " |" for c in cat.index]
    L += ["", "## Bundle offers visible in product names (distinct products, all scraped rows)", "",
          "| type | " + " | ".join(NAMES[s] for s in P.STORES) + " |", "|---|---|---|---|"]
    bt = bun.groupby(["kind", "store"]).size().unstack(fill_value=0).reindex(columns=P.STORES, fill_value=0)
    L += [f"| {k} | " + " | ".join(str(v) for v in bt.loc[k]) + " |" for k in bt.index]
    L += ["", "Limits: buy-one-get-one, multi-buy and loyalty-member prices have no field on the websites, so bundles are "
          "counted only when the product name shows them and loyalty prices are not measured. The Cargills product list "
          "came from its search until 29 November and from department lists from 23 December.", "",
          "Days used: " + ", ".join(days), ""]
    (out / "promotion_summary.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
