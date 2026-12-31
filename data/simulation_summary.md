# Simulation results (2026-11-09 to 2026-12-26)

Weeks x baskets x portfolios = 210 runs. Costs are mean Rs per month-sized basket.

## By household size, all three cards

| size | n | 1 single cash | 2 single + card | 3 optimised cash | 4 full model | saving vs 1 (%) | min % | max % | card value 3->4 (%) |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 6 | 31,769.6 | 27,755.2 | 29,680.3 | 25,430.0 | 19.9 | 12.8 | 22.2 | 14.3 |
| 3 | 6 | 47,654.3 | 41,632.8 | 44,520.5 | 38,140.0 | 19.9 | 12.8 | 22.2 | 14.3 |
| 4 | 6 | 63,539.1 | 55,510.4 | 59,360.7 | 50,853.3 | 19.9 | 12.8 | 22.2 | 14.3 |
| 5 | 6 | 79,423.9 | 69,388.1 | 74,200.8 | 63,566.6 | 19.9 | 12.8 | 22.2 | 14.3 |
| 6 | 6 | 95,308.7 | 83,265.7 | 89,041.0 | 76,279.9 | 19.9 | 12.8 | 22.2 | 14.3 |

## By card portfolio, household of 4

| cards | portfolio | n | 1 single cash | 2 single + card | 3 optimised cash | 4 full model | saving vs 1 (%) | min % | max % | card value 3->4 (%) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | HNB | 6 | 63,539.1 | 59,918.0 | 59,360.7 | 55,965.3 | 11.9 | 6.4 | 13.5 | 5.7 |
| 1 | People's Bank | 6 | 63,539.1 | 62,539.1 | 59,360.7 | 57,366.0 | 9.7 | 2.5 | 12.0 | 3.4 |
| 1 | Seylan | 6 | 63,539.1 | 55,510.4 | 59,360.7 | 52,644.1 | 17.1 | 9.3 | 19.2 | 11.3 |
| 2 | HNB+People's Bank | 6 | 63,539.1 | 59,918.0 | 59,360.7 | 55,612.7 | 12.4 | 6.4 | 14.3 | 6.3 |
| 2 | HNB+Seylan | 6 | 63,539.1 | 55,510.4 | 59,360.7 | 50,853.3 | 19.9 | 12.8 | 22.2 | 14.3 |
| 2 | People's Bank+Seylan | 6 | 63,539.1 | 55,510.4 | 59,360.7 | 52,626.1 | 17.1 | 9.3 | 19.3 | 11.4 |
| 3 | HNB+People's Bank+Seylan | 6 | 63,539.1 | 55,510.4 | 59,360.7 | 50,853.3 | 19.9 | 12.8 | 22.2 | 14.3 |

## By number of cards, all sizes

| cards | n | 1 single cash | 2 single + card | 3 optimised cash | 4 full model | saving vs 1 (%) | min % | max % | card value 3->4 (%) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 90 | 63,539.1 | 59,322.4 | 59,360.7 | 55,356.5 | 13.0 | 1.9 | 19.2 | 6.9 |
| 2 | 90 | 63,539.1 | 56,979.6 | 59,360.7 | 53,017.6 | 16.6 | 6.4 | 22.2 | 10.7 |
| 3 | 30 | 63,539.1 | 55,510.4 | 59,360.7 | 50,854.0 | 19.9 | 12.8 | 22.2 | 14.3 |

## By week, all three cards, all sizes

| week | n | 1 single cash | 2 single + card | 3 optimised cash | 4 full model | saving vs 1 (%) | min % | max % | card value 3->4 (%) |
|---|---|---|---|---|---|---|---|---|---|
| 2026-11-09 | 5 | 63,305.4 | 54,815.4 | 58,789.8 | 50,590.6 | 20.1 | 20.0 | 20.1 | 13.9 |
| 2026-11-16 | 5 | 63,680.4 | 55,343.9 | 58,954.6 | 50,169.5 | 21.2 | 21.2 | 21.2 | 14.9 |
| 2026-11-23 | 5 | 63,575.4 | 54,344.6 | 58,161.3 | 49,444.8 | 22.2 | 22.2 | 22.2 | 15.0 |
| 2026-11-30 | 5 | 62,419.9 | 53,919.1 | 57,778.4 | 49,083.5 | 21.4 | 21.4 | 21.4 | 15.0 |
| 2026-12-14 | 5 | 61,872.1 | 57,947.9 | 61,501.3 | 53,940.4 | 12.8 | 12.8 | 12.8 | 12.3 |
| 2026-12-21 | 5 | 66,381.5 | 56,691.8 | 60,978.6 | 51,894.9 | 21.8 | 21.8 | 21.8 | 14.9 |

Baseline 1 = single cheapest store in cash. Baseline 2 = single cheapest store with the best card. Baseline 3 = ILP without card offers. Baseline 4 = ILP with card offers. All offers in the file are unverified; treat the card figures as provisional.
Weeks skipped for missing data: 2026-12-07
