# V53: production against the alternatives, at the live lock

Generated 2026-12-30T21:03:18.412180+00:00. 4022 settled league games over 34 Sydney days (2026-11-27 to 2026-12-30), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 4022 | 2.93316 | 0.92926 | 1967 (1992.1) | -0.00130 (-0.00254 to -0.00000) |
| V51 full evidence | 4022 | 2.93369 | 0.92934 | 1967 (1994.6) | -0.00184 (-0.00317 to -0.00053) |
| V52 (production) | 4022 | 2.93137 | 0.92929 | 1968 (1977.9) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 4022 | 2.93178 | 0.9293 | 1969 (1985.3) | -0.00030 (-0.00090 to +0.00027) |
| Independent Poisson | 4022 | 2.93175 | 0.92948 | 1969 (1963.6) | +0.00012 (-0.00215 to +0.00221) |
| Dixon-Coles | 4022 | 2.93064 | 0.92935 | 1964 (1960.6) | +0.00068 (-0.00112 to +0.00249) |
| Bivariate Poisson | 4022 | 2.93769 | 0.92972 | 1949 (2000.3) | -0.00762 (-0.01624 to -0.00136) |
| Negative binomial | 4022 | 2.93872 | 0.93005 | 1950 (1918.9) | -0.00698 (-0.01206 to -0.00231) |
| Model average | 4022 | 2.93131 | 0.92942 | 1969 (1961.0) | +0.00008 (-0.00186 to +0.00190) |
| Score families (H) | 3852 | 2.92834 | 0.929 | 1903 (1881.0) | -0.00023 (-0.00135 to +0.00091) |
| Strength-conditioned families (V52.5) | 3852 | 2.92955 | 0.92912 | 1909 (1880.2) | -0.00032 (-0.00369 to +0.00290) |

## Which two matches

Best pair of the day on the 25 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0746 | 0 of 25 |
| Every league | 0.1222 | 2 of 25 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 34 | 0.1246 | 0.0588 |
| Top 10 | 34 | 0.1161 | 0.0706 |
| Top 100 | 34 | 0.0995 | 0.0929 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 29622 | 0.0608 | 0.055 |
| up to 3 hours apart | 68783 | 0.0649 | 0.0648 |
| 3 to 12 hours apart | 35203 | 0.0663 | 0.067 |
| over 12 hours apart | 54003 | 0.0662 | 0.0625 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 545 | 0.4101 | 0.4275 |
| 544 | 0.4491 | 0.4393 |
| 544 | 0.4776 | 0.4669 |
| 544 | 0.5142 | 0.5368 |
| 544 | 0.5888 | 0.5993 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 283.3 | 291 | 0.48 | no |
| 1-0 | 366.9 | 387 | 1.11 | no |
| 0-1 | 303.0 | 299 | -0.24 | no |
| 1-1 | 459.5 | 471 | 0.57 | no |
| 2-0 | 292.0 | 267 | -1.53 | no |
| 0-2 | 205.6 | 186 | -1.41 | no |
| 2-1 | 326.4 | 325 | -0.08 | no |
| 1-2 | 273.8 | 236 | -2.38 | no |
| 2-2 | 197.6 | 235 | 2.73 | no |
| 3-0 | 162.8 | 161 | -0.14 | no |
| 0-3 | 98.6 | 108 | 0.96 | no |
| 3-1 | 172.7 | 158 | -1.15 | no |
| 1-3 | 123.4 | 119 | -0.41 | no |
| 3-2 | 99.8 | 121 | 2.15 | no |
| 2-3 | 84.3 | 86 | 0.18 | no |
| 4-0 | 74.3 | 77 | 0.32 | no |
| 0-4 | 39.6 | 41 | 0.22 | no |
| 4-1 | 74.8 | 71 | -0.44 | no |
| 1-4 | 46.2 | 42 | -0.63 | no |
| 5-0 | 29.9 | 28 | -0.35 | no |
| 5-1 | 28.3 | 26 | -0.44 | no |
| any other score | 279.0 | 287 | 0.5 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0278, "concentration": 0.043, "disagreement": 0.0577}. Walk-forward gain per day +0.00015 (-0.00159 to +0.00181); best daily pair hit 1 of 27 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
