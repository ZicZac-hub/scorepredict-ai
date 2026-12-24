# V53: production against the alternatives, at the live lock

Generated 2026-12-24T00:53:31.130246+00:00. 3397 settled league games over 27 Sydney days (2026-11-27 to 2026-12-23), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3397 | 2.94101 | 0.93021 | 1638 (1671.6) | -0.00127 (-0.00270 to +0.00026) |
| V51 full evidence | 3397 | 2.94129 | 0.93026 | 1645 (1674.8) | -0.00150 (-0.00300 to -0.00002) |
| V52 (production) | 3397 | 2.93936 | 0.93023 | 1645 (1662.1) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3397 | 2.93971 | 0.93025 | 1644 (1667.1) | -0.00033 (-0.00102 to +0.00032) |
| Independent Poisson | 3397 | 2.93995 | 0.93046 | 1642 (1647.9) | -0.00052 (-0.00343 to +0.00199) |
| Dixon-Coles | 3397 | 2.93882 | 0.93032 | 1637 (1644.4) | +0.00053 (-0.00179 to +0.00278) |
| Bivariate Poisson | 3397 | 2.94375 | 0.93067 | 1630 (1679.5) | -0.00405 (-0.00841 to -0.00022) |
| Negative binomial | 3397 | 2.94683 | 0.93094 | 1629 (1610.0) | -0.00689 (-0.01280 to -0.00183) |
| Model average | 3397 | 2.93911 | 0.93036 | 1645 (1646.0) | +0.00036 (-0.00203 to +0.00248) |
| Score families (H) | 3227 | 2.93598 | 0.92991 | 1572 (1566.2) | -0.00026 (-0.00147 to +0.00102) |
| Strength-conditioned families (V52.5) | 3227 | 2.93724 | 0.93002 | 1578 (1566.1) | -0.00010 (-0.00402 to +0.00362) |

## Which two matches

Best pair of the day on the 22 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0754 | 0 of 22 |
| Every league | 0.1184 | 2 of 22 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 27 | 0.1194 | 0.0741 |
| Top 10 | 27 | 0.1107 | 0.0667 |
| Top 100 | 27 | 0.0942 | 0.0826 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 20039 | 0.0604 | 0.0542 |
| up to 3 hours apart | 58596 | 0.064 | 0.0633 |
| 3 to 12 hours apart | 30644 | 0.065 | 0.0644 |
| over 12 hours apart | 45125 | 0.0653 | 0.059 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 428 | 0.4089 | 0.4276 |
| 427 | 0.4482 | 0.4426 |
| 427 | 0.4757 | 0.452 |
| 427 | 0.5101 | 0.5222 |
| 427 | 0.5734 | 0.5831 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 234.9 | 241 | 0.41 | no |
| 1-0 | 307.5 | 329 | 1.29 | no |
| 0-1 | 253.9 | 245 | -0.59 | no |
| 1-1 | 388.0 | 398 | 0.54 | no |
| 2-0 | 245.7 | 222 | -1.58 | no |
| 0-2 | 172.7 | 156 | -1.31 | no |
| 2-1 | 277.4 | 274 | -0.21 | no |
| 1-2 | 232.3 | 196 | -2.48 | no |
| 2-2 | 168.5 | 206 | 2.97 | no |
| 3-0 | 137.5 | 134 | -0.3 | no |
| 0-3 | 82.9 | 85 | 0.24 | no |
| 3-1 | 147.1 | 135 | -1.02 | no |
| 1-3 | 104.6 | 102 | -0.26 | no |
| 3-2 | 85.4 | 108 | 2.49 | no |
| 2-3 | 71.9 | 70 | -0.23 | no |
| 4-0 | 63.0 | 69 | 0.77 | no |
| 0-4 | 33.3 | 37 | 0.66 | no |
| 4-1 | 63.8 | 63 | -0.1 | no |
| 1-4 | 39.1 | 35 | -0.66 | no |
| 5-0 | 25.5 | 21 | -0.89 | no |
| 5-1 | 24.2 | 23 | -0.25 | no |
| any other score | 238.1 | 248 | 0.68 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0266, "concentration": 0.0565, "disagreement": -0.0757}. Walk-forward gain per day +0.00068 (-0.00090 to +0.00219); best daily pair hit 1 of 20 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
