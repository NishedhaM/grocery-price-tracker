# Simulation results (2026-11-09 to 2026-12-30)

Weeks x baskets x portfolios = 175 runs. Costs are mean Rs per month-sized basket.

## By household size, all three cards

| size | n | 1 single cash | 2 single + card | 3 optimised cash | 4 full model | saving vs 1 (%) | min % | max % | card value 3->4 (%) |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 5 | 32,201.5 | 29,569.8 | 29,632.9 | 26,713.1 | 17.1 | 14.1 | 18.8 | 9.9 |
| 3 | 5 | 48,302.2 | 44,354.7 | 44,449.4 | 40,075.7 | 17.0 | 14.1 | 18.7 | 9.9 |
| 4 | 5 | 64,403.0 | 59,139.6 | 59,265.9 | 53,454.4 | 17.0 | 14.1 | 18.6 | 9.8 |
| 5 | 5 | 80,503.7 | 73,924.5 | 74,082.4 | 66,888.9 | 16.9 | 14.1 | 18.5 | 9.7 |
| 6 | 5 | 96,604.5 | 88,709.4 | 88,898.8 | 80,348.8 | 16.8 | 14.1 | 18.5 | 9.6 |

## By card portfolio, household of 4

| cards | portfolio | n | 1 single cash | 2 single + card | 3 optimised cash | 4 full model | saving vs 1 (%) | min % | max % | card value 3->4 (%) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | HNB | 5 | 64,403.0 | 60,832.7 | 59,265.9 | 55,848.5 | 13.3 | 12.5 | 14.1 | 5.8 |
| 1 | People's Bank | 5 | 64,403.0 | 63,253.0 | 59,265.9 | 57,204.3 | 11.2 | 10.7 | 12.0 | 3.5 |
| 1 | Seylan | 5 | 64,403.0 | 59,696.7 | 59,265.9 | 56,490.6 | 12.3 | 8.4 | 13.6 | 4.7 |
| 2 | HNB+People's Bank | 5 | 64,403.0 | 60,832.7 | 59,265.9 | 55,485.0 | 13.8 | 13.2 | 14.3 | 6.4 |
| 2 | HNB+Seylan | 5 | 64,403.0 | 59,139.6 | 59,265.9 | 54,006.4 | 16.1 | 14.1 | 17.6 | 8.9 |
| 2 | People's Bank+Seylan | 5 | 64,403.0 | 59,496.7 | 59,265.9 | 55,360.0 | 14.1 | 11.4 | 15.0 | 6.6 |
| 3 | HNB+People's Bank+Seylan | 5 | 64,403.0 | 59,139.6 | 59,265.9 | 53,454.4 | 17.0 | 14.1 | 18.6 | 9.8 |

## By number of cards, all sizes

| cards | n | 1 single cash | 2 single + card | 3 optimised cash | 4 full model | saving vs 1 (%) | min % | max % | card value 3->4 (%) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 75 | 64,403.0 | 61,260.8 | 59,265.9 | 56,543.9 | 12.3 | 8.4 | 14.1 | 4.7 |
| 2 | 75 | 64,403.0 | 59,823.0 | 59,265.9 | 54,969.8 | 14.7 | 10.5 | 17.6 | 7.3 |
| 3 | 25 | 64,403.0 | 59,139.6 | 59,265.9 | 53,496.1 | 17.0 | 14.1 | 18.8 | 9.8 |

## By week, all three cards, all sizes

| week | n | 1 single cash | 2 single + card | 3 optimised cash | 4 full model | saving vs 1 (%) | min % | max % | card value 3->4 (%) |
|---|---|---|---|---|---|---|---|---|---|
| 2026-11-09 | 5 | 63,305.4 | 57,012.4 | 58,789.8 | 53,038.8 | 16.3 | 16.1 | 16.4 | 9.8 |
| 2026-11-16 | 5 | 63,680.4 | 57,349.9 | 58,954.6 | 52,404.8 | 17.7 | 17.6 | 17.8 | 11.1 |
| 2026-11-23 | 5 | 63,575.4 | 57,255.4 | 58,161.3 | 52,074.7 | 18.1 | 17.9 | 18.2 | 10.5 |
| 2026-12-21 | 5 | 65,681.8 | 61,093.9 | 60,202.9 | 53,479.8 | 18.6 | 18.5 | 18.8 | 11.2 |
| 2026-12-28 | 5 | 65,771.9 | 62,986.7 | 60,220.9 | 56,482.6 | 14.1 | 14.1 | 14.1 | 6.2 |

Baseline 1 = single cheapest store in cash. Baseline 2 = single cheapest store with the best card. Baseline 3 = ILP without card offers. Baseline 4 = ILP with card offers. Offers left out: O07. All offers in the file are unverified; treat the card figures as provisional.
Weeks skipped for missing data: 2026-12-07
Weeks skipped because one store had too few prices: 2026-11-30 (keells 68, cargills 15, arpico 55 items); 2026-12-14 (keells 68, cargills 15, arpico 55 items)
