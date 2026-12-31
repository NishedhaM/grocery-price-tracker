# Sensitivity and solve-time results

## Sensitivity: value of card optimisation (% below the no-card optimum), mean of 6 weeks

Each row changes one offer parameter, for all offers together, by the stated amount.

| cards held | parameter | -50% | -25% | base | +25% | +50% |
|---|---|---|---|---|---|---|
| HNB | rate | 2.6% | 4.1% | 5.7% | 7.4% | 9.1% |
| HNB | cap | 5.7% | 5.7% | 5.7% | 5.7% | 5.7% |
| HNB | min_bill | 5.7% | 5.7% | 5.7% | 5.7% | 5.7% |
| People's Bank | rate | 2.2% | 3.0% | 3.4% | 3.5% | 3.5% |
| People's Bank | cap | 1.8% | 2.6% | 3.4% | 4.0% | 4.6% |
| People's Bank | min_bill | 3.4% | 3.4% | 3.4% | 3.4% | 3.4% |
| Seylan | rate | 5.4% | 8.3% | 11.3% | 14.5% | 17.8% |
| Seylan | cap | 11.3% | 11.3% | 11.3% | 11.3% | 11.3% |
| Seylan | min_bill | 11.3% | 11.3% | 11.3% | 11.3% | 11.3% |
| all cards | rate | 6.9% | 10.6% | 14.3% | 18.2% | 22.2% |
| all cards | cap | 14.3% | 14.3% | 14.3% | 14.3% | 14.3% |
| all cards | min_bill | 14.3% | 14.3% | 14.3% | 14.3% | 14.3% |

## Solve time (mean s, max in brackets), 31-day window, 5 repeats per cell

| items | 1 option (cash) | 2 options | 3 options | 4 options |
|---|---|---|---|---|
| 20 | 0.01 s (max 0.01) | 0.02 s (max 0.02) | 0.11 s (max 0.26) | 0.28 s (max 0.61) |
| 40 | 0.01 s (max 0.01) | 0.02 s (max 0.03) | 0.06 s (max 0.08) | 0.16 s (max 0.44) |
| 60 | 0.01 s (max 0.01) | 0.04 s (max 0.11) | 0.06 s (max 0.10) | 0.23 s (max 0.52) |
| 70 | 0.01 s (max 0.01) | 0.02 s (max 0.05) | 0.07 s (max 0.12) | 0.48 s (max 0.49) |

Slowest single solve: 0.61 s (target <= 5 s). Runs not solved to optimality: 0 of 80.
