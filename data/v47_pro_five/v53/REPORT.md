# V53: production against the alternatives, at the live lock

Generated 2026-12-18T13:21:32.036404+00:00. 2526 settled league games over 22 Sydney days (2026-11-27 to 2026-12-18), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 2526 | 2.93684 | 0.93 | 1219 (1222.6) | -0.00013 (-0.00192 to +0.00224) |
| V51 full evidence | 2526 | 2.9378 | 0.93011 | 1211 (1226.3) | -0.00137 (-0.00234 to -0.00048) |
| V52 (production) | 2526 | 2.93595 | 0.93009 | 1218 (1220.8) | +0.00000 (+0.00000 to +0.00000) |
| Independent Poisson | 2526 | 2.93627 | 0.93043 | 1217 (1207.5) | -0.00022 (-0.00377 to +0.00296) |
| Dixon-Coles | 2526 | 2.93472 | 0.93019 | 1216 (1203.1) | +0.00092 (-0.00147 to +0.00325) |
| Bivariate Poisson | 2526 | 2.93907 | 0.9305 | 1221 (1222.8) | -0.00355 (-0.00797 to +0.00056) |
| Negative binomial | 2526 | 2.94305 | 0.93073 | 1210 (1177.5) | -0.00735 (-0.01454 to -0.00113) |
| Model average | 2526 | 2.93556 | 0.93022 | 1225 (1204.1) | +0.00017 (-0.00294 to +0.00291) |
| Score families (H) | 2356 | 2.93205 | 0.92971 | 1146 (1132.8) | -0.00076 (-0.00201 to +0.00055) |
| Strength-conditioned families (V52.5) | 2356 | 2.93319 | 0.92978 | 1157 (1136.9) | -0.00049 (-0.00478 to +0.00379) |

## Which two matches

Best pair of the day on the 18 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0758 | 0 of 18 |
| Every league | 0.1029 | 2 of 18 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 22 | 0.1042 | 0.0909 |
| Top 10 | 22 | 0.0974 | 0.0818 |
| Top 100 | 22 | 0.0851 | 0.0827 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 10167 | 0.0598 | 0.0683 |
| up to 3 hours apart | 31789 | 0.0623 | 0.0731 |
| 3 to 12 hours apart | 18572 | 0.0635 | 0.0681 |
| over 12 hours apart | 20436 | 0.0648 | 0.0716 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 294 | 0.4134 | 0.415 |
| 293 | 0.4512 | 0.4573 |
| 293 | 0.4753 | 0.4505 |
| 293 | 0.5039 | 0.5461 |
| 293 | 0.5542 | 0.5631 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 164.1 | 182 | 1.45 | no |
| 1-0 | 225.9 | 244 | 1.27 | no |
| 0-1 | 187.9 | 173 | -1.14 | no |
| 1-1 | 281.4 | 296 | 0.93 | no |
| 2-0 | 181.6 | 158 | -1.83 | no |
| 0-2 | 129.0 | 122 | -0.63 | no |
| 2-1 | 208.1 | 198 | -0.73 | no |
| 1-2 | 175.3 | 148 | -2.14 | no |
| 2-2 | 125.8 | 149 | 2.13 | no |
| 3-0 | 102.8 | 109 | 0.63 | no |
| 0-3 | 62.8 | 65 | 0.28 | no |
| 3-1 | 111.1 | 107 | -0.4 | no |
| 1-3 | 79.8 | 76 | -0.44 | no |
| 3-2 | 64.9 | 75 | 1.27 | no |
| 2-3 | 55.0 | 50 | -0.68 | no |
| 4-0 | 47.5 | 58 | 1.55 | no |
| 0-4 | 25.5 | 25 | -0.09 | no |
| 4-1 | 48.3 | 46 | -0.34 | no |
| 1-4 | 30.0 | 25 | -0.93 | no |
| 5-0 | 19.3 | 17 | -0.53 | no |
| 5-1 | 18.4 | 18 | -0.09 | no |
| any other score | 181.6 | 185 | 0.26 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0285, "concentration": 0.0997, "disagreement": 0.1411}. Walk-forward gain per day +0.00144 (-0.00120 to +0.00415); best daily pair hit 0 of 15 days against 0 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
