# V53: production against the alternatives, at the live lock

Generated 2026-12-31T10:06:06.794386+00:00. 4022 settled league games over 34 Sydney days (2026-11-27 to 2026-12-30), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 4022 | 2.93316 | 0.92926 | 1967 (1992.1) | -0.00140 (-0.00280 to +0.00005) |
| V51 full evidence | 4022 | 2.9335 | 0.92934 | 1967 (1994.8) | -0.00183 (-0.00317 to -0.00048) |
| V52 (production) | 4022 | 2.93127 | 0.92929 | 1972 (1977.8) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 4022 | 2.93168 | 0.92931 | 1968 (1985.4) | -0.00035 (-0.00098 to +0.00027) |
| Independent Poisson | 4022 | 2.93158 | 0.92949 | 1972 (1964.1) | +0.00011 (-0.00226 to +0.00232) |
| Dixon-Coles | 4022 | 2.93064 | 0.92935 | 1964 (1960.6) | +0.00058 (-0.00119 to +0.00236) |
| Bivariate Poisson | 4022 | 2.93777 | 0.92972 | 1952 (2000.7) | -0.00834 (-0.01815 to -0.00164) |
| Negative binomial | 4022 | 2.93852 | 0.93005 | 1946 (1919.4) | -0.00694 (-0.01195 to -0.00228) |
| Model average | 4022 | 2.93118 | 0.92942 | 1969 (1961.2) | +0.00007 (-0.00186 to +0.00189) |
| Score families (H) | 3852 | 2.92823 | 0.929 | 1899 (1880.9) | -0.00023 (-0.00134 to +0.00092) |
| Strength-conditioned families (V52.5) | 3852 | 2.92948 | 0.92913 | 1907 (1879.4) | -0.00036 (-0.00357 to +0.00263) |

## Which two matches

Best pair of the day on the 25 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0745 | 0 of 25 |
| Every league | 0.1224 | 2 of 25 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 34 | 0.1248 | 0.0588 |
| Top 10 | 34 | 0.1162 | 0.0706 |
| Top 100 | 34 | 0.0995 | 0.0921 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 29638 | 0.0608 | 0.0548 |
| up to 3 hours apart | 68743 | 0.0649 | 0.0646 |
| 3 to 12 hours apart | 35166 | 0.0663 | 0.0668 |
| over 12 hours apart | 54128 | 0.0662 | 0.0626 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 545 | 0.41 | 0.4275 |
| 544 | 0.449 | 0.4412 |
| 544 | 0.4775 | 0.4688 |
| 544 | 0.5142 | 0.5349 |
| 544 | 0.5889 | 0.6029 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 283.5 | 291 | 0.47 | no |
| 1-0 | 366.9 | 387 | 1.11 | no |
| 0-1 | 302.9 | 299 | -0.24 | no |
| 1-1 | 459.6 | 471 | 0.57 | no |
| 2-0 | 292.0 | 267 | -1.53 | no |
| 0-2 | 205.6 | 186 | -1.41 | no |
| 2-1 | 326.5 | 325 | -0.09 | no |
| 1-2 | 273.9 | 236 | -2.38 | no |
| 2-2 | 197.6 | 235 | 2.73 | no |
| 3-0 | 162.7 | 161 | -0.14 | no |
| 0-3 | 98.6 | 108 | 0.97 | no |
| 3-1 | 172.7 | 158 | -1.15 | no |
| 1-3 | 123.4 | 119 | -0.4 | no |
| 3-2 | 99.9 | 121 | 2.15 | no |
| 2-3 | 84.4 | 86 | 0.18 | no |
| 4-0 | 74.3 | 77 | 0.32 | no |
| 0-4 | 39.6 | 41 | 0.23 | no |
| 4-1 | 74.7 | 71 | -0.44 | no |
| 1-4 | 46.2 | 42 | -0.62 | no |
| 5-0 | 29.9 | 28 | -0.35 | no |
| 5-1 | 28.3 | 26 | -0.44 | no |
| any other score | 278.8 | 287 | 0.51 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0245, "concentration": 0.0434, "disagreement": 0.001}. Walk-forward gain per day +0.00014 (-0.00166 to +0.00186); best daily pair hit 1 of 27 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
