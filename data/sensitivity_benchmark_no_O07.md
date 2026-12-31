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
| Seylan | rate | 2.7% | 4.4% | 6.2% | 8.3% | 10.6% |
| Seylan | cap | 6.2% | 6.2% | 6.2% | 6.2% | 6.2% |
| Seylan | min_bill | 6.2% | 6.2% | 6.2% | 6.2% | 6.2% |
| all cards | rate | 5.1% | 7.9% | 10.9% | 13.9% | 17.1% |
| all cards | cap | 10.5% | 10.7% | 10.9% | 10.9% | 11.0% |
| all cards | min_bill | 10.9% | 10.9% | 10.9% | 10.9% | 10.9% |

## Solve time (mean s, max in brackets), 31-day window, 5 repeats per cell

| items | 1 option (cash) | 2 options | 3 options | 4 options |
|---|---|---|---|---|
| 20 | 0.01 s (max 0.01) | 0.02 s (max 0.02) | 0.06 s (max 0.18) | 0.09 s (max 0.22) |
| 40 | 0.01 s (max 0.01) | 0.02 s (max 0.03) | 0.05 s (max 0.05) | 0.09 s (max 0.20) |
| 60 | 0.01 s (max 0.01) | 0.04 s (max 0.11) | 0.05 s (max 0.05) | 0.09 s (max 0.10) |
| 70 | 0.01 s (max 0.01) | 0.02 s (max 0.04) | 0.05 s (max 0.06) | 0.12 s (max 0.12) |

Slowest single solve: 0.22 s (target <= 5 s). Runs not solved to optimality: 0 of 80.

Offers left out: O07.
