# Sensitivity and solve-time results

## Sensitivity: value of card optimisation (% below the no-card optimum), mean of 5 weeks

Each row changes one offer parameter, for all offers together, by the stated amount.

| cards held | parameter | -50% | -25% | base | +25% | +50% |
|---|---|---|---|---|---|---|
| HNB | rate | 2.5% | 4.1% | 5.8% | 7.6% | 9.4% |
| HNB | cap | 5.8% | 5.8% | 5.8% | 5.8% | 5.8% |
| HNB | min_bill | 5.8% | 5.8% | 5.8% | 5.8% | 5.8% |
| People's Bank | rate | 2.3% | 3.1% | 3.5% | 3.6% | 3.7% |
| People's Bank | cap | 1.8% | 2.7% | 3.5% | 4.1% | 4.7% |
| People's Bank | min_bill | 3.5% | 3.5% | 3.5% | 3.5% | 3.5% |
| Seylan | rate | 5.5% | 8.4% | 11.4% | 14.6% | 17.9% |
| Seylan | cap | 11.4% | 11.4% | 11.4% | 11.4% | 11.4% |
| Seylan | min_bill | 11.4% | 11.4% | 11.4% | 11.4% | 11.4% |
| all cards | rate | 6.7% | 10.4% | 14.2% | 18.2% | 22.3% |
| all cards | cap | 14.2% | 14.2% | 14.2% | 14.2% | 14.2% |
| all cards | min_bill | 14.2% | 14.2% | 14.2% | 14.2% | 14.2% |

## Solve time (mean s, max in brackets), 31-day window, 5 repeats per cell

| items | 1 option (cash) | 2 options | 3 options | 4 options |
|---|---|---|---|---|
| 20 | 0.00 s (max 0.01) | 0.01 s (max 0.02) | 0.03 s (max 0.04) | 0.22 s (max 0.56) |
| 40 | 0.01 s (max 0.01) | 0.02 s (max 0.03) | 0.07 s (max 0.19) | 0.13 s (max 0.34) |
| 60 | 0.01 s (max 0.01) | 0.03 s (max 0.07) | 0.04 s (max 0.05) | 0.31 s (max 0.51) |
| 70 | 0.01 s (max 0.01) | 0.02 s (max 0.03) | 0.05 s (max 0.05) | 0.13 s (max 0.14) |

Slowest single solve: 0.56 s (target <= 5 s). Runs not solved to optimality: 0 of 80.
