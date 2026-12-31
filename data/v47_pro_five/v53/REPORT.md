# V53: production against the alternatives, at the live lock

Generated 2026-12-31T21:17:48.536456+00:00. 4078 settled league games over 35 Sydney days (2026-11-27 to 2026-12-31), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 4078 | 2.92937 | 0.92892 | 2002 (2021.4) | -0.00117 (-0.00260 to +0.00028) |
| V51 full evidence | 4078 | 2.92974 | 0.929 | 2002 (2024.0) | -0.00163 (-0.00295 to -0.00028) |
| V52 (production) | 4078 | 2.9276 | 0.92896 | 2008 (2006.7) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 4078 | 2.92797 | 0.92897 | 2003 (2014.5) | -0.00026 (-0.00085 to +0.00035) |
| Independent Poisson | 4078 | 2.92799 | 0.92916 | 2007 (1992.9) | -0.00003 (-0.00232 to +0.00220) |
| Dixon-Coles | 4078 | 2.92699 | 0.92902 | 2000 (1989.5) | +0.00051 (-0.00122 to +0.00236) |
| Bivariate Poisson | 4078 | 2.93391 | 0.92938 | 1986 (2029.9) | -0.00781 (-0.01799 to -0.00113) |
| Negative binomial | 4078 | 2.93529 | 0.92976 | 1981 (1947.7) | -0.00784 (-0.01313 to -0.00297) |
| Model average | 4078 | 2.92761 | 0.9291 | 2003 (1989.9) | -0.00012 (-0.00201 to +0.00181) |
| Score families (H) | 3908 | 2.92443 | 0.92866 | 1934 (1909.7) | -0.00018 (-0.00121 to +0.00095) |
| Strength-conditioned families (V52.5) | 3908 | 2.9256 | 0.92877 | 1944 (1908.1) | -0.00012 (-0.00320 to +0.00280) |

## Which two matches

Best pair of the day on the 26 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0745 | 0 of 26 |
| Every league | 0.1222 | 2 of 26 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 35 | 0.1246 | 0.0571 |
| Top 10 | 35 | 0.1162 | 0.0686 |
| Top 100 | 35 | 0.0997 | 0.0926 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 29685 | 0.0608 | 0.0551 |
| up to 3 hours apart | 69203 | 0.065 | 0.065 |
| 3 to 12 hours apart | 35639 | 0.0665 | 0.0687 |
| over 12 hours apart | 54376 | 0.0662 | 0.0622 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 555 | 0.4102 | 0.427 |
| 555 | 0.4494 | 0.4414 |
| 554 | 0.4781 | 0.4675 |
| 554 | 0.5151 | 0.5451 |
| 554 | 0.5899 | 0.6083 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 287.9 | 295 | 0.43 | no |
| 1-0 | 372.0 | 394 | 1.2 | no |
| 0-1 | 307.9 | 302 | -0.35 | no |
| 1-1 | 466.1 | 483 | 0.84 | no |
| 2-0 | 295.8 | 269 | -1.63 | no |
| 0-2 | 209.0 | 187 | -1.58 | no |
| 2-1 | 330.6 | 329 | -0.09 | no |
| 1-2 | 277.9 | 241 | -2.3 | no |
| 2-2 | 200.1 | 238 | 2.75 | no |
| 3-0 | 164.7 | 163 | -0.14 | no |
| 0-3 | 100.3 | 109 | 0.89 | no |
| 3-1 | 174.7 | 160 | -1.14 | no |
| 1-3 | 125.3 | 120 | -0.48 | no |
| 3-2 | 101.0 | 122 | 2.12 | no |
| 2-3 | 85.5 | 87 | 0.17 | no |
| 4-0 | 75.2 | 78 | 0.33 | no |
| 0-4 | 40.3 | 42 | 0.28 | no |
| 4-1 | 75.5 | 73 | -0.3 | no |
| 1-4 | 46.9 | 42 | -0.73 | no |
| 5-0 | 30.3 | 28 | -0.42 | no |
| 5-1 | 28.6 | 26 | -0.49 | no |
| any other score | 282.4 | 290 | 0.47 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0239, "concentration": 0.0458, "disagreement": 0.0213}. Walk-forward gain per day +0.00029 (-0.00142 to +0.00196); best daily pair hit 1 of 28 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
