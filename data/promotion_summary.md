# RQ1: promotions at the three chains (2026-11-08 to 2026-12-28)

Based on 20 days with full basket data at all three chains and 32,886 comparable product-days.

| measure | Keells | Cargills | Arpico |
|---|---|---|---|
| Basket items covered | 68 | 65 | 53 |
| Comparable products | 724 | 703 | 479 |
| Share of products on promotion (mean over items) | 7.9% | 8.7% | 5.2% |
| Items with a promotion at least once | 60% | 51% | 49% |
| Mean discount when on promotion | 12.7% | 16.4% | 16.7% |
| Median discount when on promotion | 13.0% | 15.0% | 15.0% |
| Promoted products discounted on EVERY day seen | 2% | 12% | 2% |
| Basket cost cut by promotions, mean (min-max) | 0.5% (0.1-1.2) | 2.3% (1.4-3.5) | 1.4% (0.0-3.8) |

## Test

Friedman test on the promotion share of the 49 items sold at all three chains: chi2(2) = 11.77, p = 0.003, Kendall's W = 0.12.

| pair | mean difference (percentage points) | Holm-adjusted p (Wilcoxon) |
|---|---|---|
| keells vs cargills | -0.1 | p = 0.940 |
| keells vs arpico | +3.1 | p = 0.030 |
| cargills vs arpico | +3.3 | p = 0.030 |

Robustness: the same tests when an item must be seen on a different minimum share of the days.

| minimum share of days | items | Friedman | Keells-Cargills | Keells-Arpico | Cargills-Arpico |
|---|---|---|---|---|---|
| 0% | 53 | p = 0.021 | p = 0.637 | p = 0.190 | p = 0.223 |
| 25% | 52 | p = 0.009 | p = 0.647 | p = 0.081 | p = 0.097 |
| 50% | 49 | p = 0.003 | p = 0.940 | p = 0.030 | p = 0.030 |
| 75% | 49 | p = 0.003 | p = 0.940 | p = 0.030 | p = 0.030 |
| 100% | 43 | p = 0.041 | p = 0.829 | p = 0.180 | p = 0.180 |

## Promotion share by category (%)

| category | Keells | Cargills | Arpico |
|---|---|---|---|
| beverages | 18 | 17 | 3 |
| biscuits snacks | 11 | 13 | 4 |
| canned preserved | 0 | 0 | 0 |
| dairy | 7 | 12 | 7 |
| flour baking | 1 | 2 | 0 |
| fruits | 0 | - | 0 |
| household cleaning | 8 | 8 | 9 |
| meat fish packaged | 17 | 4 | 0 |
| oils condiments | 12 | 15 | 8 |
| personal care | 19 | 20 | 9 |
| pulses | 4 | 6 | 1 |
| rice cereals | 5 | 8 | 0 |
| vegetables | 4 | 1 | 5 |

## Bundle offers visible in product names (distinct products, all scraped rows)

| type | Keells | Cargills | Arpico |
|---|---|---|---|
| buy N get M free | 1 | 0 | 2 |
| free gift / extra pack | 5 | 1 | 0 |
| multi-buy saving | 1 | 0 | 1 |

Limits: buy-one-get-one, multi-buy and loyalty-member prices have no field on the websites, so bundles are counted only when the product name shows them and loyalty prices are not measured. The Cargills product list came from its search until 29 November and from department lists from 23 December.

Days used: 2026-11-08, 2026-11-10, 2026-11-11, 2026-11-12, 2026-11-13, 2026-11-14, 2026-11-15, 2026-11-17, 2026-11-18, 2026-11-19, 2026-11-20, 2026-11-21, 2026-11-24, 2026-11-29, 2026-12-23, 2026-12-24, 2026-12-25, 2026-12-26, 2026-12-27, 2026-12-28
