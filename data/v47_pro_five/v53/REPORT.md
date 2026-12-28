# V53: production against the alternatives, at the live lock

Generated 2026-12-28T10:30:01.954674+00:00. 3779 settled league games over 31 Sydney days (2026-11-27 to 2026-12-27), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3779 | 2.93474 | 0.92942 | 1839 (1866.3) | -0.00119 (-0.00252 to +0.00017) |
| V51 full evidence | 3779 | 2.93521 | 0.92951 | 1843 (1869.1) | -0.00181 (-0.00317 to -0.00042) |
| V52 (production) | 3779 | 2.93302 | 0.92946 | 1844 (1854.3) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3779 | 2.93349 | 0.92948 | 1842 (1860.6) | -0.00047 (-0.00108 to +0.00015) |
| Independent Poisson | 3779 | 2.93362 | 0.92967 | 1844 (1840.0) | -0.00031 (-0.00277 to +0.00195) |
| Dixon-Coles | 3779 | 2.93248 | 0.92952 | 1837 (1836.5) | +0.00039 (-0.00163 to +0.00240) |
| Bivariate Poisson | 3779 | 2.93989 | 0.92993 | 1828 (1875.0) | -0.00909 (-0.02029 to -0.00155) |
| Negative binomial | 3779 | 2.94088 | 0.93024 | 1822 (1797.9) | -0.00769 (-0.01303 to -0.00293) |
| Model average | 3779 | 2.93315 | 0.9296 | 1843 (1837.7) | -0.00025 (-0.00233 to +0.00180) |
| Score families (H) | 3609 | 2.92976 | 0.92913 | 1774 (1757.6) | -0.00006 (-0.00125 to +0.00113) |
| Strength-conditioned families (V52.5) | 3609 | 2.931 | 0.92927 | 1781 (1757.2) | +0.00000 (-0.00358 to +0.00332) |

## Which two matches

Best pair of the day on the 23 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0753 | 0 of 23 |
| Every league | 0.1191 | 2 of 23 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 31 | 0.1228 | 0.0645 |
| Top 10 | 31 | 0.1143 | 0.071 |
| Top 100 | 31 | 0.0978 | 0.0923 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 27523 | 0.0608 | 0.0541 |
| up to 3 hours apart | 66550 | 0.0647 | 0.0646 |
| 3 to 12 hours apart | 33024 | 0.0657 | 0.0656 |
| over 12 hours apart | 51909 | 0.0658 | 0.0616 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 500 | 0.4101 | 0.428 |
| 500 | 0.4489 | 0.442 |
| 500 | 0.4767 | 0.448 |
| 499 | 0.5123 | 0.5391 |
| 499 | 0.5836 | 0.6012 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 264.3 | 272 | 0.5 | no |
| 1-0 | 342.9 | 362 | 1.09 | no |
| 0-1 | 284.1 | 275 | -0.56 | no |
| 1-1 | 431.7 | 438 | 0.32 | no |
| 2-0 | 273.3 | 250 | -1.47 | no |
| 0-2 | 193.2 | 179 | -1.05 | no |
| 2-1 | 307.1 | 301 | -0.36 | no |
| 1-2 | 257.9 | 225 | -2.13 | no |
| 2-2 | 186.4 | 227 | 3.05 | no |
| 3-0 | 152.7 | 153 | 0.03 | no |
| 0-3 | 92.8 | 97 | 0.45 | no |
| 3-1 | 162.6 | 148 | -1.18 | no |
| 1-3 | 116.3 | 111 | -0.5 | no |
| 3-2 | 94.2 | 115 | 2.17 | no |
| 2-3 | 79.6 | 80 | 0.04 | no |
| 4-0 | 69.9 | 73 | 0.37 | no |
| 0-4 | 37.3 | 40 | 0.46 | no |
| 4-1 | 70.5 | 68 | -0.3 | no |
| 1-4 | 43.5 | 40 | -0.54 | no |
| 5-0 | 28.3 | 27 | -0.24 | no |
| 5-1 | 26.8 | 25 | -0.35 | no |
| any other score | 263.6 | 273 | 0.61 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0264, "concentration": 0.0531, "disagreement": -0.0137}. Walk-forward gain per day +0.00058 (-0.00124 to +0.00232); best daily pair hit 1 of 24 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
