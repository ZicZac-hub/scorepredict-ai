# V53: production against the alternatives, at the live lock

Generated 2026-12-18T19:21:22.384144+00:00. 2538 settled league games over 22 Sydney days (2026-11-27 to 2026-12-18), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 2538 | 2.93507 | 0.92987 | 1226 (1229.0) | -0.00039 (-0.00193 to +0.00146) |
| V51 full evidence | 2538 | 2.93599 | 0.92997 | 1218 (1232.7) | -0.00139 (-0.00235 to -0.00051) |
| V52 (production) | 2538 | 2.93416 | 0.92995 | 1225 (1227.2) | +0.00000 (+0.00000 to +0.00000) |
| Independent Poisson | 2538 | 2.93444 | 0.93029 | 1225 (1213.8) | +0.00006 (-0.00324 to +0.00301) |
| Dixon-Coles | 2538 | 2.93294 | 0.93006 | 1223 (1209.4) | +0.00096 (-0.00141 to +0.00326) |
| Bivariate Poisson | 2538 | 2.93735 | 0.93036 | 1228 (1229.2) | -0.00348 (-0.00782 to +0.00056) |
| Negative binomial | 2538 | 2.9414 | 0.93061 | 1218 (1183.7) | -0.00751 (-0.01477 to -0.00124) |
| Model average | 2538 | 2.93383 | 0.93009 | 1233 (1210.4) | +0.00013 (-0.00296 to +0.00287) |
| Score families (H) | 2368 | 2.93017 | 0.92957 | 1154 (1139.2) | -0.00079 (-0.00205 to +0.00052) |
| Strength-conditioned families (V52.5) | 2368 | 2.93123 | 0.92963 | 1165 (1143.2) | -0.00031 (-0.00460 to +0.00385) |

## Which two matches

Best pair of the day on the 18 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0758 | 0 of 18 |
| Every league | 0.1035 | 3 of 18 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 22 | 0.1047 | 0.1364 |
| Top 10 | 22 | 0.0981 | 0.0909 |
| Top 100 | 22 | 0.0856 | 0.0841 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 10184 | 0.0599 | 0.0682 |
| up to 3 hours apart | 31915 | 0.0623 | 0.073 |
| 3 to 12 hours apart | 18639 | 0.0636 | 0.0682 |
| over 12 hours apart | 20760 | 0.0649 | 0.072 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 296 | 0.4135 | 0.4155 |
| 296 | 0.4514 | 0.4561 |
| 296 | 0.4756 | 0.4493 |
| 295 | 0.5043 | 0.5525 |
| 295 | 0.5554 | 0.5627 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 165.2 | 182 | 1.36 | no |
| 1-0 | 227.3 | 246 | 1.31 | no |
| 0-1 | 188.8 | 174 | -1.13 | no |
| 1-1 | 282.8 | 298 | 0.96 | no |
| 2-0 | 182.7 | 160 | -1.76 | no |
| 0-2 | 129.4 | 122 | -0.67 | no |
| 2-1 | 209.2 | 200 | -0.66 | no |
| 1-2 | 175.9 | 148 | -2.19 | no |
| 2-2 | 126.3 | 149 | 2.08 | no |
| 3-0 | 103.4 | 109 | 0.57 | no |
| 0-3 | 63.0 | 66 | 0.39 | no |
| 3-1 | 111.6 | 107 | -0.45 | no |
| 1-3 | 80.1 | 77 | -0.35 | no |
| 3-2 | 65.2 | 76 | 1.36 | no |
| 2-3 | 55.2 | 50 | -0.71 | no |
| 4-0 | 47.8 | 58 | 1.51 | no |
| 0-4 | 25.5 | 25 | -0.1 | no |
| 4-1 | 48.5 | 46 | -0.37 | no |
| 1-4 | 30.1 | 25 | -0.94 | no |
| 5-0 | 19.4 | 17 | -0.55 | no |
| 5-1 | 18.5 | 18 | -0.11 | no |
| any other score | 182.2 | 185 | 0.22 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0285, "concentration": 0.1035, "disagreement": 0.1398}. Walk-forward gain per day +0.00193 (-0.00099 to +0.00487); best daily pair hit 1 of 15 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
