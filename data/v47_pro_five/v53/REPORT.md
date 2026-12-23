# V53: production against the alternatives, at the live lock

Generated 2026-12-23T00:51:52.693347+00:00. 3362 settled league games over 26 Sydney days (2026-11-27 to 2026-12-22), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3362 | 2.94328 | 0.93045 | 1617 (1652.8) | -0.00107 (-0.00255 to +0.00040) |
| V51 full evidence | 3362 | 2.94381 | 0.93053 | 1623 (1656.2) | -0.00214 (-0.00351 to -0.00098) |
| V52 (production) | 3362 | 2.94169 | 0.93048 | 1623 (1643.5) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3362 | 2.94211 | 0.9305 | 1622 (1648.5) | -0.00061 (-0.00124 to -0.00007) |
| Independent Poisson | 3362 | 2.94231 | 0.9307 | 1622 (1629.6) | -0.00062 (-0.00349 to +0.00193) |
| Dixon-Coles | 3362 | 2.94108 | 0.93056 | 1617 (1625.9) | +0.00075 (-0.00166 to +0.00312) |
| Bivariate Poisson | 3362 | 2.94614 | 0.9309 | 1609 (1660.4) | -0.00423 (-0.00885 to -0.00019) |
| Negative binomial | 3362 | 2.94915 | 0.93118 | 1612 (1591.9) | -0.00681 (-0.01316 to -0.00162) |
| Model average | 3362 | 2.94145 | 0.9306 | 1623 (1627.5) | +0.00032 (-0.00212 to +0.00255) |
| Score families (H) | 3192 | 2.93838 | 0.93016 | 1550 (1547.7) | -0.00024 (-0.00149 to +0.00107) |
| Strength-conditioned families (V52.5) | 3192 | 2.93963 | 0.93025 | 1559 (1547.7) | +0.00026 (-0.00380 to +0.00401) |

## Which two matches

Best pair of the day on the 22 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0754 | 0 of 22 |
| Every league | 0.1182 | 2 of 22 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 26 | 0.1188 | 0.0769 |
| Top 10 | 26 | 0.1102 | 0.0654 |
| Top 100 | 26 | 0.0938 | 0.0835 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 20032 | 0.0603 | 0.0543 |
| up to 3 hours apart | 58423 | 0.064 | 0.0634 |
| 3 to 12 hours apart | 30512 | 0.0649 | 0.0643 |
| over 12 hours apart | 44940 | 0.0653 | 0.0587 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 421 | 0.4086 | 0.4252 |
| 421 | 0.4479 | 0.4418 |
| 421 | 0.4753 | 0.4489 |
| 420 | 0.5095 | 0.5238 |
| 420 | 0.5716 | 0.5762 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 231.8 | 237 | 0.35 | no |
| 1-0 | 304.0 | 326 | 1.33 | no |
| 0-1 | 250.8 | 243 | -0.52 | no |
| 1-1 | 383.7 | 390 | 0.34 | no |
| 2-0 | 243.1 | 219 | -1.62 | no |
| 0-2 | 170.7 | 155 | -1.24 | no |
| 2-1 | 274.8 | 271 | -0.24 | no |
| 1-2 | 230.0 | 195 | -2.4 | no |
| 2-2 | 167.0 | 204 | 2.94 | no |
| 3-0 | 136.1 | 133 | -0.27 | no |
| 0-3 | 82.0 | 85 | 0.34 | no |
| 3-1 | 145.8 | 134 | -1.0 | no |
| 1-3 | 103.6 | 102 | -0.16 | no |
| 3-2 | 84.7 | 106 | 2.35 | no |
| 2-3 | 71.3 | 69 | -0.28 | no |
| 4-0 | 62.3 | 68 | 0.73 | no |
| 0-4 | 32.9 | 36 | 0.55 | no |
| 4-1 | 63.2 | 63 | -0.03 | no |
| 1-4 | 38.7 | 35 | -0.6 | no |
| 5-0 | 25.2 | 21 | -0.85 | no |
| 5-1 | 24.0 | 23 | -0.21 | no |
| any other score | 236.2 | 247 | 0.74 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0277, "concentration": 0.0567, "disagreement": -0.0751}. Walk-forward gain per day +0.00073 (-0.00097 to +0.00228); best daily pair hit 1 of 19 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
