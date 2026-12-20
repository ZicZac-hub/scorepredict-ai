# V53: production against the alternatives, at the live lock

Generated 2026-12-20T18:56:34.569912+00:00. 3059 settled league games over 24 Sydney days (2026-11-27 to 2026-12-20), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3059 | 2.95217 | 0.93127 | 1452 (1476.9) | -0.00029 (-0.00263 to +0.00264) |
| V51 full evidence | 3059 | 2.9537 | 0.93144 | 1458 (1500.8) | -0.00247 (-0.00420 to -0.00096) |
| V52 (production) | 3059 | 2.95115 | 0.93137 | 1461 (1483.8) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3059 | 2.95146 | 0.93139 | 1458 (1486.9) | -0.00049 (-0.00110 to +0.00005) |
| Independent Poisson | 3059 | 2.95216 | 0.93167 | 1456 (1472.8) | -0.00087 (-0.00382 to +0.00186) |
| Dixon-Coles | 3059 | 2.94996 | 0.93139 | 1448 (1454.1) | +0.00151 (-0.00142 to +0.00507) |
| Bivariate Poisson | 3059 | 2.95606 | 0.93186 | 1450 (1497.3) | -0.00385 (-0.00881 to +0.00060) |
| Negative binomial | 3059 | 2.95856 | 0.93209 | 1449 (1438.0) | -0.00709 (-0.01376 to -0.00160) |
| Model average | 3059 | 2.95078 | 0.93148 | 1459 (1465.3) | +0.00064 (-0.00211 to +0.00319) |
| Score families (H) | 2889 | 2.94808 | 0.93106 | 1387 (1383.2) | -0.00084 (-0.00228 to +0.00075) |
| Strength-conditioned families (V52.5) | 2889 | 2.94967 | 0.93121 | 1400 (1383.5) | -0.00080 (-0.00502 to +0.00321) |

## Which two matches

Best pair of the day on the 20 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0767 | 0 of 20 |
| Every league | 0.1086 | 3 of 20 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 24 | 0.1091 | 0.125 |
| Top 10 | 24 | 0.102 | 0.0792 |
| Top 100 | 24 | 0.0888 | 0.0771 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 19034 | 0.0593 | 0.0561 |
| up to 3 hours apart | 51594 | 0.0624 | 0.0643 |
| 3 to 12 hours apart | 26517 | 0.0635 | 0.0644 |
| over 12 hours apart | 41443 | 0.0638 | 0.0594 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 381 | 0.4101 | 0.4252 |
| 381 | 0.4487 | 0.4488 |
| 381 | 0.4741 | 0.4383 |
| 380 | 0.5044 | 0.5211 |
| 380 | 0.5587 | 0.5605 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 201.5 | 210 | 0.62 | no |
| 1-0 | 272.9 | 296 | 1.47 | no |
| 0-1 | 226.3 | 209 | -1.21 | no |
| 1-1 | 346.1 | 358 | 0.68 | no |
| 2-0 | 220.9 | 197 | -1.68 | no |
| 0-2 | 156.2 | 146 | -0.84 | no |
| 2-1 | 253.4 | 236 | -1.14 | no |
| 1-2 | 212.9 | 181 | -2.27 | no |
| 2-2 | 153.2 | 185 | 2.64 | no |
| 3-0 | 124.3 | 125 | 0.06 | no |
| 0-3 | 75.3 | 81 | 0.67 | no |
| 3-1 | 134.8 | 125 | -0.87 | no |
| 1-3 | 96.3 | 97 | 0.07 | no |
| 3-2 | 78.6 | 99 | 2.34 | no |
| 2-3 | 66.4 | 64 | -0.29 | no |
| 4-0 | 56.9 | 65 | 1.09 | no |
| 0-4 | 30.0 | 33 | 0.55 | no |
| 4-1 | 58.2 | 55 | -0.43 | no |
| 1-4 | 35.8 | 32 | -0.64 | no |
| 5-0 | 22.8 | 18 | -1.03 | no |
| 5-1 | 21.9 | 22 | 0.02 | no |
| any other score | 214.3 | 225 | 0.77 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0244, "concentration": 0.0716, "disagreement": -0.1412}. Walk-forward gain per day +0.00117 (-0.00111 to +0.00369); best daily pair hit 1 of 17 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
