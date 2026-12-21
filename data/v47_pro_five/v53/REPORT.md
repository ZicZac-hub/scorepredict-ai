# V53: production against the alternatives, at the live lock

Generated 2026-12-21T22:20:39.209167+00:00. 3313 settled league games over 25 Sydney days (2026-11-27 to 2026-12-21), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3313 | 2.94264 | 0.93043 | 1590 (1606.7) | -0.00139 (-0.00297 to +0.00017) |
| V51 full evidence | 3313 | 2.94305 | 0.93051 | 1594 (1616.6) | -0.00215 (-0.00371 to -0.00087) |
| V52 (production) | 3313 | 2.94071 | 0.93046 | 1593 (1604.9) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3313 | 2.9412 | 0.93048 | 1592 (1607.8) | -0.00062 (-0.00121 to -0.00011) |
| Independent Poisson | 3313 | 2.94109 | 0.93069 | 1599 (1590.8) | -0.00040 (-0.00364 to +0.00236) |
| Dixon-Coles | 3313 | 2.94013 | 0.93057 | 1589 (1582.2) | +0.00055 (-0.00213 to +0.00310) |
| Bivariate Poisson | 3313 | 2.94486 | 0.93084 | 1588 (1621.1) | -0.00415 (-0.00900 to +0.00035) |
| Negative binomial | 3313 | 2.94804 | 0.93114 | 1589 (1553.2) | -0.00690 (-0.01331 to -0.00136) |
| Model average | 3313 | 2.9403 | 0.93057 | 1600 (1587.3) | +0.00032 (-0.00238 to +0.00276) |
| Score families (H) | 3143 | 2.9376 | 0.93014 | 1526 (1513.1) | -0.00044 (-0.00157 to +0.00082) |
| Strength-conditioned families (V52.5) | 3143 | 2.93905 | 0.93026 | 1533 (1514.9) | -0.00043 (-0.00430 to +0.00327) |

## Which two matches

Best pair of the day on the 21 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0743 | 0 of 21 |
| Every league | 0.1086 | 2 of 21 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 25 | 0.1092 | 0.08 |
| Top 10 | 25 | 0.1022 | 0.076 |
| Top 100 | 25 | 0.0888 | 0.0792 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 19972 | 0.0599 | 0.0544 |
| up to 3 hours apart | 58181 | 0.0631 | 0.0639 |
| 3 to 12 hours apart | 30168 | 0.0642 | 0.065 |
| over 12 hours apart | 44403 | 0.0644 | 0.0582 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 413 | 0.4101 | 0.4334 |
| 413 | 0.449 | 0.4358 |
| 412 | 0.4749 | 0.4417 |
| 412 | 0.5058 | 0.5316 |
| 412 | 0.5594 | 0.5752 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 222.8 | 233 | 0.71 | no |
| 1-0 | 295.4 | 318 | 1.38 | no |
| 0-1 | 244.3 | 239 | -0.36 | no |
| 1-1 | 376.9 | 384 | 0.39 | no |
| 2-0 | 238.5 | 218 | -1.39 | no |
| 0-2 | 167.7 | 153 | -1.18 | no |
| 2-1 | 272.3 | 268 | -0.27 | no |
| 1-2 | 228.1 | 193 | -2.42 | no |
| 2-2 | 166.8 | 203 | 2.88 | no |
| 3-0 | 134.4 | 133 | -0.12 | no |
| 0-3 | 80.8 | 84 | 0.36 | no |
| 3-1 | 145.2 | 131 | -1.21 | no |
| 1-3 | 103.2 | 102 | -0.12 | no |
| 3-2 | 84.8 | 105 | 2.22 | no |
| 2-3 | 71.5 | 68 | -0.42 | no |
| 4-0 | 61.8 | 68 | 0.81 | no |
| 0-4 | 32.4 | 35 | 0.47 | no |
| 4-1 | 63.1 | 61 | -0.27 | no |
| 1-4 | 38.5 | 34 | -0.74 | no |
| 5-0 | 25.0 | 21 | -0.81 | no |
| 5-1 | 24.0 | 23 | -0.2 | no |
| any other score | 235.6 | 239 | 0.24 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0231, "concentration": 0.0803, "disagreement": -0.0277}. Walk-forward gain per day +0.00099 (-0.00147 to +0.00346); best daily pair hit 1 of 18 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
