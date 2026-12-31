# Simulation results (2026-11-09 to 2026-12-30)

Weeks x baskets x portfolios = 175 runs. Costs are mean Rs per month-sized basket.

## By household size, all three cards

| size | n | 1 single cash | 2 single + card | 3 optimised cash | 4 full model | saving vs 1 (%) | min % | max % | card value 3->4 (%) |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 5 | 32,201.5 | 27,678.1 | 29,632.9 | 25,416.4 | 21.1 | 19.7 | 22.2 | 14.2 |
| 3 | 5 | 48,302.2 | 41,517.1 | 44,449.4 | 38,118.6 | 21.1 | 19.7 | 22.2 | 14.2 |
| 4 | 5 | 64,403.0 | 55,356.1 | 59,265.9 | 50,824.8 | 21.1 | 19.7 | 22.2 | 14.2 |
| 5 | 5 | 80,503.7 | 69,195.2 | 74,082.4 | 63,530.9 | 21.1 | 19.7 | 22.2 | 14.2 |
| 6 | 5 | 96,604.5 | 83,034.2 | 88,898.8 | 76,237.1 | 21.1 | 19.7 | 22.2 | 14.2 |

## By card portfolio, household of 4

| cards | portfolio | n | 1 single cash | 2 single + card | 3 optimised cash | 4 full model | saving vs 1 (%) | min % | max % | card value 3->4 (%) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | HNB | 5 | 64,403.0 | 60,832.7 | 59,265.9 | 55,848.5 | 13.3 | 12.5 | 14.1 | 5.8 |
| 1 | People's Bank | 5 | 64,403.0 | 63,253.0 | 59,265.9 | 57,204.3 | 11.2 | 10.7 | 12.0 | 3.5 |
| 1 | Seylan | 5 | 64,403.0 | 55,356.1 | 59,265.9 | 52,518.8 | 18.5 | 17.7 | 19.2 | 11.4 |
| 2 | HNB+People's Bank | 5 | 64,403.0 | 60,832.7 | 59,265.9 | 55,485.0 | 13.8 | 13.2 | 14.3 | 6.4 |
| 2 | HNB+Seylan | 5 | 64,403.0 | 55,356.1 | 59,265.9 | 50,824.8 | 21.1 | 19.7 | 22.2 | 14.2 |
| 2 | People's Bank+Seylan | 5 | 64,403.0 | 55,356.1 | 59,265.9 | 52,351.2 | 18.7 | 18.1 | 19.3 | 11.7 |
| 3 | HNB+People's Bank+Seylan | 5 | 64,403.0 | 55,356.1 | 59,265.9 | 50,824.8 | 21.1 | 19.7 | 22.2 | 14.2 |

## By number of cards, all sizes

| cards | n | 1 single cash | 2 single + card | 3 optimised cash | 4 full model | saving vs 1 (%) | min % | max % | card value 3->4 (%) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 75 | 64,403.0 | 59,813.9 | 59,265.9 | 55,219.9 | 14.4 | 9.5 | 19.2 | 7.0 |
| 2 | 75 | 64,403.0 | 57,181.6 | 59,265.9 | 52,879.8 | 17.9 | 13.2 | 22.2 | 10.8 |
| 3 | 25 | 64,403.0 | 55,356.1 | 59,265.9 | 50,825.6 | 21.1 | 19.7 | 22.2 | 14.2 |

## By week, all three cards, all sizes

| week | n | 1 single cash | 2 single + card | 3 optimised cash | 4 full model | saving vs 1 (%) | min % | max % | card value 3->4 (%) |
|---|---|---|---|---|---|---|---|---|---|
| 2026-11-09 | 5 | 63,305.4 | 54,815.4 | 58,789.8 | 50,590.6 | 20.1 | 20.0 | 20.1 | 13.9 |
| 2026-11-16 | 5 | 63,680.4 | 55,343.9 | 58,954.6 | 50,169.5 | 21.2 | 21.2 | 21.2 | 14.9 |
| 2026-11-23 | 5 | 63,575.4 | 54,344.6 | 58,161.3 | 49,444.8 | 22.2 | 22.2 | 22.2 | 15.0 |
| 2026-12-21 | 5 | 65,681.8 | 56,097.1 | 60,202.9 | 51,086.7 | 22.2 | 22.2 | 22.2 | 15.1 |
| 2026-12-28 | 5 | 65,771.9 | 56,179.7 | 60,220.9 | 52,836.2 | 19.7 | 19.7 | 19.7 | 12.3 |

Baseline 1 = single cheapest store in cash. Baseline 2 = single cheapest store with the best card. Baseline 3 = ILP without card offers. Baseline 4 = ILP with card offers. All offers in the file are unverified; treat the card figures as provisional.
Weeks skipped for missing data: 2026-12-07
Weeks skipped because one store had too few prices: 2026-11-30 (keells 68, cargills 15, arpico 55 items); 2026-12-14 (keells 68, cargills 15, arpico 55 items)
