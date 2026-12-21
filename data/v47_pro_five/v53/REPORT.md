# V53: production against the alternatives, at the live lock

Generated 2026-12-21T09:47:23.903879+00:00. 3076 settled league games over 24 Sydney days (2026-11-27 to 2026-12-20), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3076 | 2.95244 | 0.93117 | 1460 (1485.6) | -0.00117 (-0.00278 to +0.00044) |
| V51 full evidence | 3076 | 2.95294 | 0.93125 | 1463 (1493.4) | -0.00208 (-0.00356 to -0.00074) |
| V52 (production) | 3076 | 2.95074 | 0.9312 | 1464 (1483.2) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3076 | 2.95113 | 0.93122 | 1461 (1485.9) | -0.00055 (-0.00115 to -0.00000) |
| Independent Poisson | 3076 | 2.95121 | 0.93146 | 1469 (1469.8) | -0.00047 (-0.00373 to +0.00244) |
| Dixon-Coles | 3076 | 2.95002 | 0.93129 | 1456 (1462.7) | +0.00069 (-0.00197 to +0.00331) |
| Bivariate Poisson | 3076 | 2.95535 | 0.93164 | 1461 (1495.0) | -0.00443 (-0.00924 to +0.00002) |
| Negative binomial | 3076 | 2.95756 | 0.93186 | 1460 (1433.6) | -0.00663 (-0.01325 to -0.00111) |
| Model average | 3076 | 2.95039 | 0.93132 | 1471 (1465.9) | +0.00028 (-0.00243 to +0.00273) |
| Score families (H) | 2906 | 2.94828 | 0.93093 | 1398 (1392.3) | -0.00064 (-0.00177 to +0.00057) |
| Strength-conditioned families (V52.5) | 2906 | 2.94998 | 0.9311 | 1406 (1393.5) | -0.00058 (-0.00462 to +0.00328) |

## Which two matches

Best pair of the day on the 20 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.074 | 0 of 20 |
| Every league | 0.1079 | 2 of 20 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 24 | 0.1086 | 0.125 |
| Top 10 | 24 | 0.1014 | 0.0792 |
| Top 100 | 24 | 0.088 | 0.08 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 19095 | 0.0591 | 0.0562 |
| up to 3 hours apart | 51797 | 0.0622 | 0.0643 |
| 3 to 12 hours apart | 26836 | 0.0633 | 0.0645 |
| over 12 hours apart | 42450 | 0.0639 | 0.0598 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 382 | 0.409 | 0.4162 |
| 382 | 0.4471 | 0.4529 |
| 382 | 0.4722 | 0.4424 |
| 381 | 0.502 | 0.5302 |
| 381 | 0.5571 | 0.5512 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 203.0 | 211 | 0.59 | no |
| 1-0 | 271.9 | 296 | 1.54 | no |
| 0-1 | 225.4 | 211 | -1.0 | no |
| 1-1 | 347.7 | 361 | 0.76 | no |
| 2-0 | 220.4 | 198 | -1.57 | no |
| 0-2 | 155.7 | 146 | -0.8 | no |
| 2-1 | 253.2 | 242 | -0.74 | no |
| 1-2 | 212.6 | 182 | -2.18 | no |
| 2-2 | 155.6 | 186 | 2.5 | no |
| 3-0 | 124.7 | 125 | 0.03 | no |
| 0-3 | 75.5 | 81 | 0.65 | no |
| 3-1 | 135.6 | 125 | -0.93 | no |
| 1-3 | 96.8 | 97 | 0.03 | no |
| 3-2 | 79.6 | 99 | 2.21 | no |
| 2-3 | 67.2 | 64 | -0.39 | no |
| 4-0 | 57.6 | 65 | 1.0 | no |
| 0-4 | 30.3 | 33 | 0.49 | no |
| 4-1 | 59.1 | 55 | -0.54 | no |
| 1-4 | 36.3 | 32 | -0.71 | no |
| 5-0 | 23.4 | 18 | -1.12 | no |
| 5-1 | 22.5 | 22 | -0.11 | no |
| any other score | 222.2 | 227 | 0.34 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.025, "concentration": 0.0809, "disagreement": -0.0437}. Walk-forward gain per day +0.00098 (-0.00170 to +0.00375); best daily pair hit 1 of 17 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
