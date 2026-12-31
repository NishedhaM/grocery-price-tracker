"""RQ1: how do promotions differ between Keells, Cargills and Arpico for the fixed basket?

Unit of analysis: a *comparable product-day* - a product that satisfies the matching rule of a basket item
(src/basket.py: name rule + pack size within 0.2x-5x) at one store on one day. All comparable products are
used, not only the cheapest one, because the cheapest is more likely to be on promotion (selection bias).

A product is on promotion on a day when the site lists a regular price above the selling price. Discount
depth = 1 - price / regular price. Only days on which every store has full basket data are used, so the
three chains are compared over the same days.

Limits: the sites do not mark buy-one-get-one, multi-buy or loyalty-member prices in a separate field.
Bundles are only visible when the product NAME says so (see bundle_kind); loyalty prices are not captured.
"""
import datetime as dt
import glob
import re
from pathlib import Path

import pandas as pd
from scipy import stats

from . import basket

STORES = ("keells", "cargills", "arpico")
MAX_DEPTH = 0.80          # a larger "discount" is treated as a data error

_BUNDLES = [
    ("buy N get M free", re.compile(r"\bbuy\s*(\d+|one|two|three|four|five|six)\b.*\bget\b", re.I)),
    ("multi-buy saving", re.compile(r"\bbuy\s*\d+\b.*\bsave\b|\brs\.?\s*\d+\s*off\b", re.I)),
    ("free gift / extra pack", re.compile(r"\+.*\bfree\b|\bfree\s+mug\b|\bfree canister\b", re.I)),
]


def bundle_kind(name):
    """Bundle type written in a product name, or None ('Sugar Free' and 'Freelan' are not bundles)."""
    for kind, rx in _BUNDLES:
        if rx.search(name or ""):
            return kind
    return None


def _num(s):
    return pd.to_numeric(s.astype("string").str.replace(",", "", regex=False).str.extract(r"(\d+(?:\.\d+)?)")[0],
                         errors="coerce").astype(float)


def load_snapshots(daily_dir, first="2026-11-08"):
    """All basket and catalogue rows of the three chains from data/daily/*.csv.gz (re-runs of a day removed)."""
    cols = ["scrape_date", "scraped_at", "store", "source_stream", "category", "item_name", "unit", "uom",
            "price", "mrp"]
    files = [f for f in sorted(glob.glob(str(Path(daily_dir) / "*_price_snapshots.csv.gz"))) if Path(f).name[:10] >= first]
    df = pd.concat([pd.read_csv(f, na_values="\\N", dtype=str, usecols=cols) for f in files], ignore_index=True)
    df = df[df.store.isin(STORES) & df.source_stream.isin(["basket", "catalog"])].copy()
    df["price"], df["mrp"] = _num(df.price), _num(df.mrp)
    df = df[df.price > 0].sort_values("scraped_at")
    return df.drop_duplicates(["scrape_date", "store", "source_stream", "category", "item_name", "unit", "uom"], keep="last")


def _comparable(name, unit, uom, item):
    if not basket.acceptable(name, item):
        return None
    target = basket.parse_size(item["pack_size"])
    size = basket.size_from_row(name, unit, uom)
    if not size and item.get("unsized_ok") and target[0] == "n":
        size = ("n", target[1])
    if not size or size[0] != target[0] or size[1] <= 0:
        return None
    ratio = target[1] / size[1]
    return ratio if basket.MIN_RATIO <= ratio <= basket.MAX_RATIO else None


def product_days(df, items):
    """One row per (day, store, basket item, comparable product) with promo flag and depth."""
    df = df.assign(unit=df.unit.fillna(""), uom=df.uom.fillna(""))
    out, cache = [], {}
    own = df[df.source_stream == "basket"]
    pool = df[df.source_stream == "catalog"]
    for it in items:
        cand = pd.concat([own[own.category == it["basket_id"]], pool])
        def ratio(r):
            k = (it["basket_id"], r[0], r[1], r[2])
            if k not in cache:
                cache[k] = _comparable(r[0], r[1] or None, r[2] or None, it)
            return cache[k]
        rt = [ratio(r) for r in zip(cand.item_name, cand.unit, cand.uom)]
        c = cand.assign(ratio=pd.Series(rt, index=cand.index, dtype=float)).dropna(subset=["ratio"])
        out.append(c.assign(basket_id=it["basket_id"], item=it["item"], group=it["category"], qty=it["monthly_qty"]))
    d = pd.concat(out).drop_duplicates(["scrape_date", "store", "basket_id", "item_name", "unit", "uom"], keep="last")
    depth = 1 - d.price / d.mrp
    d["promo"] = (depth > 0.001) & (depth <= MAX_DEPTH)
    d["depth"] = depth.where(d.promo)
    d["regular"] = d.mrp.where(d.promo, d.price)
    return d[["scrape_date", "store", "basket_id", "item", "group", "qty", "item_name", "unit", "uom", "ratio", "price", "regular",
              "promo", "depth"]].reset_index(drop=True)


def common_days(pd_rows, min_share=0.75):
    """Days on which every store prices at least min_share of the items it covers on its best day."""
    n = pd_rows.groupby(["scrape_date", "store"]).basket_id.nunique().unstack(fill_value=0).reindex(columns=STORES, fill_value=0)
    return sorted(n.index[(n >= min_share * n.max()).all(axis=1)])


def item_shares(d, min_day_share=0.5):
    """Promotion share per basket item and store, for items seen at that store on at least half of the days.

    Items seen on only a few days are dropped: one product on two days would otherwise count as '100% promoted'."""
    g = d.groupby(["group", "basket_id", "store"]).agg(share=("promo", "mean"), days=("scrape_date", "nunique")).reset_index()
    return g[g.days >= min_day_share * d.scrape_date.nunique()]


def store_summary(d):
    """Per store: promo frequency (mean over items, so big product ranges do not dominate), depth, persistence."""
    ndays = d.scrape_date.nunique()
    rows, shares = [], item_shares(d)
    for s in STORES:
        g = d[d.store == s]
        by_item = shares[shares.store == s].share
        prod = g.groupby(["basket_id", "item_name", "unit", "uom"]).agg(days=("scrape_date", "nunique"), share=("promo", "mean"))
        seen = prod[prod.days >= max(2, round(ndays * 0.5))]        # seen often enough to judge persistence
        ever = seen[seen.share > 0]
        rows.append(dict(store=s, items=len(by_item), products=len(prod), product_days=len(g),
                         promo_share_pct=by_item.mean() * 100,
                         items_ever_on_promo_pct=(by_item > 0).mean() * 100,
                         depth_mean_pct=g.depth.mean() * 100, depth_median_pct=g.depth.median() * 100,
                         always_on_pct=(ever.share > 0.999).mean() * 100 if len(ever) else float("nan"),
                         products_ever_on_promo=len(ever)))
    return pd.DataFrame(rows)


def category_table(d):
    t = item_shares(d).groupby(["group", "store"]).share.mean().unstack() * 100
    return t.reindex(columns=STORES)


def basket_effect(d):
    """Cost of the basket (cheapest comparable product per item) with and without promotions, per store and day.

    Both costs re-choose the cheapest product, so 'without promotions' is what a price-aware shopper would
    pay if every promotion were cancelled. Only items the store prices that day are included."""
    d = d.assign(eff=d.price * d.ratio * d.qty, reg=d.regular * d.ratio * d.qty)
    m = d.groupby(["scrape_date", "store", "basket_id"])[["eff", "reg"]].min().groupby(["scrape_date", "store"]).sum()
    m["saving_pct"] = (1 - m.eff / m.reg) * 100
    return m.reset_index()


def tests(d, min_day_share=0.5):
    """Friedman test on item-level promo shares (items sold at all three stores) + Holm-corrected Wilcoxon pairs.

    The basket item is the unit (n = items), not the product-day: days are repeats of the same product."""
    t = item_shares(d, min_day_share).set_index(["basket_id", "store"]).share.unstack().reindex(columns=STORES).dropna()
    f = stats.friedmanchisquare(*[t[s] for s in STORES])
    pairs = []
    for a, b in ((0, 1), (0, 2), (1, 2)):
        a, b = STORES[a], STORES[b]
        w = stats.wilcoxon(t[a], t[b])
        pairs.append(dict(pair=f"{a} vs {b}", mean_diff_pp=(t[a] - t[b]).mean() * 100, p=w.pvalue))
    order = sorted(range(3), key=lambda i: pairs[i]["p"])
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, pairs[i]["p"] * (3 - rank)))
        pairs[i]["p_holm"] = run
    return dict(n_items=len(t), chi2=f.statistic, p=f.pvalue, kendall_w=f.statistic / (len(t) * 2), pairs=pairs)


def bundles(df):
    """Distinct product names per store that carry a bundle offer in the name."""
    n = df[["store", "item_name"]].drop_duplicates()
    n = n.assign(kind=n.item_name.map(bundle_kind)).dropna(subset=["kind"])
    return n.sort_values(["store", "kind", "item_name"])
