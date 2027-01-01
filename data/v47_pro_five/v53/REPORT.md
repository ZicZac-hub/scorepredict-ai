# V53: production against the alternatives, at the live lock

Generated 2027-01-01T10:22:50.975026+00:00. 4078 settled league games over 35 Sydney days (2026-11-27 to 2026-12-31), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 4078 | 2.92937 | 0.92892 | 2002 (2021.4) | -0.00107 (-0.00251 to +0.00039) |
| V51 full evidence | 4078 | 2.92998 | 0.92901 | 2001 (2023.3) | -0.00177 (-0.00322 to -0.00031) |
| V52 (production) | 4078 | 2.92768 | 0.92896 | 2007 (2006.2) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 4078 | 2.9281 | 0.92897 | 2002 (2014.0) | -0.00030 (-0.00094 to +0.00036) |
| Independent Poisson | 4078 | 2.92825 | 0.92917 | 2008 (1992.3) | -0.00019 (-0.00247 to +0.00203) |
| Dixon-Coles | 4078 | 2.92699 | 0.92902 | 2000 (1989.5) | +0.00061 (-0.00114 to +0.00245) |
| Bivariate Poisson | 4078 | 2.93412 | 0.92938 | 1985 (2029.4) | -0.00794 (-0.01813 to -0.00121) |
| Negative binomial | 4078 | 2.93556 | 0.92978 | 1979 (1947.1) | -0.00803 (-0.01322 to -0.00317) |
| Model average | 4078 | 2.92775 | 0.9291 | 2002 (1989.5) | -0.00017 (-0.00205 to +0.00177) |
| Score families (H) | 3908 | 2.92451 | 0.92867 | 1934 (1909.2) | -0.00018 (-0.00121 to +0.00095) |
| Strength-conditioned families (V52.5) | 3908 | 2.92564 | 0.92877 | 1946 (1907.8) | -0.00001 (-0.00317 to +0.00298) |

## Which two matches

Best pair of the day on the 26 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0743 | 0 of 26 |
| Every league | 0.1221 | 2 of 26 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 35 | 0.1245 | 0.0571 |
| Top 10 | 35 | 0.116 | 0.0657 |
| Top 100 | 35 | 0.0996 | 0.0934 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 29685 | 0.0607 | 0.0549 |
| up to 3 hours apart | 69203 | 0.0649 | 0.065 |
| 3 to 12 hours apart | 35639 | 0.0664 | 0.0688 |
| over 12 hours apart | 54376 | 0.0662 | 0.0622 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 555 | 0.4102 | 0.4234 |
| 555 | 0.4493 | 0.4468 |
| 554 | 0.4779 | 0.4657 |
| 554 | 0.5149 | 0.5415 |
| 554 | 0.5896 | 0.6101 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 287.9 | 295 | 0.44 | no |
| 1-0 | 371.8 | 394 | 1.21 | no |
| 0-1 | 307.8 | 302 | -0.34 | no |
| 1-1 | 466.0 | 483 | 0.84 | no |
| 2-0 | 295.8 | 269 | -1.63 | no |
| 0-2 | 209.1 | 187 | -1.58 | no |
| 2-1 | 330.5 | 329 | -0.09 | no |
| 1-2 | 277.9 | 241 | -2.3 | no |
| 2-2 | 200.1 | 238 | 2.75 | no |
| 3-0 | 164.8 | 163 | -0.14 | no |
| 0-3 | 100.3 | 109 | 0.89 | no |
| 3-1 | 174.7 | 160 | -1.14 | no |
| 1-3 | 125.3 | 120 | -0.49 | no |
| 3-2 | 101.0 | 122 | 2.12 | no |
| 2-3 | 85.5 | 87 | 0.16 | no |
| 4-0 | 75.2 | 78 | 0.33 | no |
| 0-4 | 40.3 | 42 | 0.28 | no |
| 4-1 | 75.6 | 73 | -0.3 | no |
| 1-4 | 46.9 | 42 | -0.73 | no |
| 5-0 | 30.3 | 28 | -0.42 | no |
| 5-1 | 28.6 | 26 | -0.49 | no |
| any other score | 282.6 | 290 | 0.46 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0241, "concentration": 0.0459, "disagreement": 0.0279}. Walk-forward gain per day +0.00028 (-0.00144 to +0.00196); best daily pair hit 1 of 28 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
