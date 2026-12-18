# V53: production against the alternatives, at the live lock

Generated 2026-12-18T12:02:14.426457+00:00. 2483 settled league games over 21 Sydney days (2026-11-27 to 2026-12-17), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 2483 | 2.93993 | 0.93024 | 1198 (1202.1) | -0.00108 (-0.00220 to +0.00001) |
| V51 full evidence | 2483 | 2.94056 | 0.93033 | 1191 (1204.7) | -0.00154 (-0.00241 to -0.00070) |
| V52 (production) | 2483 | 2.93866 | 0.93032 | 1198 (1199.7) | +0.00000 (+0.00000 to +0.00000) |
| Independent Poisson | 2483 | 2.93864 | 0.93066 | 1198 (1186.5) | +0.00067 (-0.00270 to +0.00351) |
| Dixon-Coles | 2483 | 2.93732 | 0.93044 | 1195 (1182.8) | +0.00126 (-0.00116 to +0.00349) |
| Bivariate Poisson | 2483 | 2.94139 | 0.93073 | 1199 (1201.5) | -0.00254 (-0.00671 to +0.00143) |
| Negative binomial | 2483 | 2.94552 | 0.93097 | 1187 (1157.1) | -0.00670 (-0.01423 to -0.00064) |
| Model average | 2483 | 2.93814 | 0.93046 | 1204 (1183.4) | +0.00056 (-0.00266 to +0.00324) |
| Score families (H) | 2313 | 2.93483 | 0.92994 | 1127 (1111.9) | -0.00065 (-0.00190 to +0.00070) |
| Strength-conditioned families (V52.5) | 2313 | 2.93594 | 0.93002 | 1134 (1116.0) | -0.00019 (-0.00460 to +0.00423) |

## Which two matches

Best pair of the day on the 17 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0748 | 0 of 17 |
| Every league | 0.1027 | 2 of 17 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 21 | 0.104 | 0.0952 |
| Top 10 | 21 | 0.0974 | 0.081 |
| Top 100 | 21 | 0.0851 | 0.079 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 9968 | 0.0597 | 0.0684 |
| up to 3 hours apart | 31689 | 0.0621 | 0.073 |
| 3 to 12 hours apart | 18451 | 0.0634 | 0.0675 |
| over 12 hours apart | 20068 | 0.0647 | 0.0701 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 286 | 0.413 | 0.4196 |
| 286 | 0.4511 | 0.4406 |
| 285 | 0.475 | 0.4596 |
| 285 | 0.5038 | 0.5404 |
| 285 | 0.554 | 0.5684 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 161.8 | 180 | 1.49 | no |
| 1-0 | 222.3 | 238 | 1.11 | no |
| 0-1 | 185.4 | 170 | -1.18 | no |
| 1-1 | 277.0 | 290 | 0.83 | no |
| 2-0 | 178.1 | 154 | -1.89 | no |
| 0-2 | 127.1 | 120 | -0.65 | no |
| 2-1 | 204.6 | 192 | -0.92 | no |
| 1-2 | 172.7 | 147 | -2.03 | no |
| 2-2 | 123.8 | 147 | 2.14 | no |
| 3-0 | 100.4 | 109 | 0.88 | no |
| 0-3 | 61.9 | 63 | 0.15 | no |
| 3-1 | 109.0 | 106 | -0.29 | no |
| 1-3 | 78.6 | 76 | -0.3 | no |
| 3-2 | 63.9 | 75 | 1.41 | no |
| 2-3 | 54.2 | 50 | -0.58 | no |
| 4-0 | 46.1 | 56 | 1.49 | no |
| 0-4 | 25.0 | 24 | -0.21 | no |
| 4-1 | 47.2 | 45 | -0.33 | no |
| 1-4 | 29.6 | 25 | -0.85 | no |
| 5-0 | 18.6 | 17 | -0.37 | no |
| 5-1 | 17.9 | 17 | -0.21 | no |
| any other score | 178.0 | 182 | 0.32 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0316, "concentration": 0.1005, "disagreement": 0.1455}. Walk-forward gain per day +0.00141 (-0.00150 to +0.00429); best daily pair hit 0 of 14 days against 0 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
