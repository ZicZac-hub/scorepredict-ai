# V53: production against the alternatives, at the live lock

Generated 2026-12-19T02:43:21.876627+00:00. 2538 settled league games over 22 Sydney days (2026-11-27 to 2026-12-18), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 2538 | 2.93507 | 0.92987 | 1226 (1229.0) | -0.00095 (-0.00273 to +0.00108) |
| V51 full evidence | 2538 | 2.93599 | 0.92997 | 1218 (1232.7) | -0.00195 (-0.00330 to -0.00082) |
| V52 (production) | 2538 | 2.93371 | 0.92991 | 1228 (1225.2) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 2538 | 2.93416 | 0.92995 | 1225 (1227.2) | -0.00056 (-0.00119 to -0.00006) |
| Independent Poisson | 2538 | 2.93444 | 0.93029 | 1225 (1213.8) | -0.00051 (-0.00374 to +0.00249) |
| Dixon-Coles | 2538 | 2.93294 | 0.93006 | 1223 (1209.4) | +0.00040 (-0.00198 to +0.00269) |
| Bivariate Poisson | 2538 | 2.93735 | 0.93036 | 1228 (1229.2) | -0.00404 (-0.00838 to +0.00006) |
| Negative binomial | 2538 | 2.9414 | 0.93061 | 1218 (1183.7) | -0.00807 (-0.01542 to -0.00174) |
| Model average | 2538 | 2.93374 | 0.93008 | 1233 (1209.9) | -0.00031 (-0.00339 to +0.00251) |
| Score families (H) | 2368 | 2.92968 | 0.92952 | 1156 (1137.3) | -0.00078 (-0.00202 to +0.00052) |
| Strength-conditioned families (V52.5) | 2368 | 2.93068 | 0.92958 | 1168 (1141.2) | -0.00018 (-0.00448 to +0.00398) |

## Which two matches

Best pair of the day on the 18 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0756 | 0 of 18 |
| Every league | 0.1039 | 3 of 18 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 22 | 0.1052 | 0.1364 |
| Top 10 | 22 | 0.0985 | 0.0909 |
| Top 100 | 22 | 0.0857 | 0.0864 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 10184 | 0.0594 | 0.0671 |
| up to 3 hours apart | 31915 | 0.0619 | 0.0727 |
| 3 to 12 hours apart | 18639 | 0.0631 | 0.0676 |
| over 12 hours apart | 20760 | 0.0645 | 0.0717 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 296 | 0.4121 | 0.4223 |
| 296 | 0.4496 | 0.4696 |
| 296 | 0.4738 | 0.4459 |
| 295 | 0.5029 | 0.5424 |
| 295 | 0.5553 | 0.5661 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 165.3 | 182 | 1.35 | no |
| 1-0 | 226.2 | 246 | 1.39 | no |
| 0-1 | 187.8 | 174 | -1.05 | no |
| 1-1 | 282.5 | 298 | 0.98 | no |
| 2-0 | 182.7 | 160 | -1.76 | no |
| 0-2 | 129.4 | 122 | -0.68 | no |
| 2-1 | 208.9 | 200 | -0.65 | no |
| 1-2 | 175.8 | 148 | -2.18 | no |
| 2-2 | 126.2 | 149 | 2.09 | no |
| 3-0 | 103.6 | 109 | 0.54 | no |
| 0-3 | 63.1 | 66 | 0.37 | no |
| 3-1 | 111.8 | 107 | -0.46 | no |
| 1-3 | 80.2 | 77 | -0.36 | no |
| 3-2 | 65.3 | 76 | 1.34 | no |
| 2-3 | 55.3 | 50 | -0.72 | no |
| 4-0 | 48.0 | 58 | 1.47 | no |
| 0-4 | 25.6 | 25 | -0.12 | no |
| 4-1 | 48.7 | 46 | -0.4 | no |
| 1-4 | 30.2 | 25 | -0.96 | no |
| 5-0 | 19.5 | 17 | -0.58 | no |
| 5-1 | 18.6 | 18 | -0.14 | no |
| any other score | 183.2 | 185 | 0.14 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0252, "concentration": 0.1006, "disagreement": 0.1464}. Walk-forward gain per day +0.00187 (-0.00111 to +0.00487); best daily pair hit 1 of 15 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
