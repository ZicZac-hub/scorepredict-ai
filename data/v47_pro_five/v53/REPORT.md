# V53: production against the alternatives, at the live lock

Generated 2026-12-26T09:10:08.893824+00:00. 3498 settled league games over 29 Sydney days (2026-11-27 to 2026-12-25), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3498 | 2.93959 | 0.92985 | 1694 (1726.4) | -0.00097 (-0.00241 to +0.00040) |
| V51 full evidence | 3498 | 2.93997 | 0.92995 | 1701 (1729.4) | -0.00165 (-0.00297 to -0.00023) |
| V52 (production) | 3498 | 2.93806 | 0.92991 | 1700 (1716.3) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3498 | 2.93842 | 0.92992 | 1698 (1721.6) | -0.00044 (-0.00106 to +0.00019) |
| Independent Poisson | 3498 | 2.93844 | 0.93008 | 1699 (1701.8) | -0.00031 (-0.00292 to +0.00192) |
| Dixon-Coles | 3498 | 2.93764 | 0.92998 | 1692 (1698.5) | +0.00026 (-0.00179 to +0.00229) |
| Bivariate Poisson | 3498 | 2.94475 | 0.93037 | 1688 (1735.2) | -0.00952 (-0.02152 to -0.00148) |
| Negative binomial | 3498 | 2.94569 | 0.93069 | 1682 (1663.2) | -0.00758 (-0.01337 to -0.00259) |
| Model average | 3498 | 2.938 | 0.93005 | 1698 (1700.2) | -0.00020 (-0.00240 to +0.00189) |
| Score families (H) | 3328 | 2.93463 | 0.92956 | 1631 (1619.9) | -0.00010 (-0.00132 to +0.00119) |
| Strength-conditioned families (V52.5) | 3328 | 2.9358 | 0.92965 | 1637 (1619.9) | +0.00012 (-0.00359 to +0.00370) |

## Which two matches

Best pair of the day on the 22 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0754 | 0 of 22 |
| Every league | 0.1183 | 2 of 22 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 29 | 0.1213 | 0.069 |
| Top 10 | 29 | 0.1125 | 0.069 |
| Top 100 | 29 | 0.0959 | 0.0845 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 20181 | 0.0606 | 0.0547 |
| up to 3 hours apart | 59235 | 0.0642 | 0.0639 |
| 3 to 12 hours apart | 31056 | 0.0653 | 0.0655 |
| over 12 hours apart | 46162 | 0.0657 | 0.0602 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 446 | 0.4097 | 0.4305 |
| 446 | 0.4491 | 0.4439 |
| 446 | 0.4774 | 0.4484 |
| 446 | 0.5125 | 0.5359 |
| 446 | 0.5792 | 0.5919 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 244.2 | 245 | 0.05 | no |
| 1-0 | 317.2 | 343 | 1.53 | no |
| 0-1 | 263.2 | 258 | -0.34 | no |
| 1-1 | 400.1 | 409 | 0.47 | no |
| 2-0 | 252.5 | 230 | -1.48 | no |
| 0-2 | 179.0 | 160 | -1.47 | no |
| 2-1 | 284.4 | 277 | -0.46 | no |
| 1-2 | 239.1 | 204 | -2.36 | no |
| 2-2 | 172.8 | 211 | 2.99 | no |
| 3-0 | 141.0 | 138 | -0.26 | no |
| 0-3 | 85.9 | 89 | 0.34 | no |
| 3-1 | 150.4 | 137 | -1.12 | no |
| 1-3 | 107.7 | 103 | -0.47 | no |
| 3-2 | 87.2 | 110 | 2.48 | no |
| 2-3 | 73.7 | 74 | 0.03 | no |
| 4-0 | 64.6 | 71 | 0.81 | no |
| 0-4 | 34.5 | 38 | 0.6 | no |
| 4-1 | 65.1 | 63 | -0.27 | no |
| 1-4 | 40.3 | 37 | -0.52 | no |
| 5-0 | 26.2 | 22 | -0.82 | no |
| 5-1 | 24.8 | 23 | -0.36 | no |
| any other score | 244.1 | 256 | 0.8 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0287, "concentration": 0.0523, "disagreement": -0.0609}. Walk-forward gain per day +0.00037 (-0.00152 to +0.00207); best daily pair hit 1 of 22 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
