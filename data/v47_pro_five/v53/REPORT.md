# V53: production against the alternatives, at the live lock

Generated 2026-12-20T08:49:28.477992+00:00. 2710 settled league games over 23 Sydney days (2026-11-27 to 2026-12-19), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 2710 | 2.94977 | 0.93088 | 1295 (1310.8) | -0.00021 (-0.00278 to +0.00280) |
| V51 full evidence | 2710 | 2.95144 | 0.93103 | 1301 (1333.5) | -0.00242 (-0.00427 to -0.00082) |
| V52 (production) | 2710 | 2.94892 | 0.93096 | 1303 (1318.5) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 2710 | 2.94933 | 0.931 | 1302 (1321.0) | -0.00052 (-0.00116 to +0.00004) |
| Independent Poisson | 2710 | 2.95021 | 0.93134 | 1304 (1308.0) | -0.00089 (-0.00392 to +0.00196) |
| Dixon-Coles | 2710 | 2.94789 | 0.93104 | 1291 (1290.2) | +0.00146 (-0.00155 to +0.00514) |
| Bivariate Poisson | 2710 | 2.9539 | 0.93147 | 1298 (1327.0) | -0.00380 (-0.00901 to +0.00109) |
| Negative binomial | 2710 | 2.95548 | 0.93165 | 1299 (1277.0) | -0.00670 (-0.01381 to -0.00084) |
| Model average | 2710 | 2.94847 | 0.93108 | 1307 (1300.6) | +0.00071 (-0.00226 to +0.00341) |
| Score families (H) | 2540 | 2.94562 | 0.93061 | 1229 (1219.8) | -0.00100 (-0.00248 to +0.00063) |
| Strength-conditioned families (V52.5) | 2540 | 2.9473 | 0.93079 | 1244 (1220.4) | -0.00101 (-0.00540 to +0.00308) |

## Which two matches

Best pair of the day on the 19 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0768 | 0 of 19 |
| Every league | 0.1081 | 3 of 19 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 23 | 0.1087 | 0.1304 |
| Top 10 | 23 | 0.1013 | 0.0826 |
| Top 100 | 23 | 0.0881 | 0.0778 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 10437 | 0.0603 | 0.065 |
| up to 3 hours apart | 33355 | 0.0625 | 0.0705 |
| 3 to 12 hours apart | 20756 | 0.0638 | 0.0639 |
| over 12 hours apart | 24308 | 0.0649 | 0.0657 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 318 | 0.4126 | 0.4245 |
| 318 | 0.4512 | 0.4748 |
| 318 | 0.4764 | 0.4403 |
| 317 | 0.5064 | 0.5205 |
| 317 | 0.5601 | 0.5647 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 177.7 | 195 | 1.35 | no |
| 1-0 | 242.9 | 262 | 1.29 | no |
| 0-1 | 201.4 | 179 | -1.65 | no |
| 1-1 | 305.4 | 319 | 0.83 | no |
| 2-0 | 196.3 | 173 | -1.74 | no |
| 0-2 | 138.9 | 128 | -0.96 | no |
| 2-1 | 224.4 | 212 | -0.86 | no |
| 1-2 | 188.7 | 157 | -2.4 | no |
| 2-2 | 134.7 | 159 | 2.15 | no |
| 3-0 | 110.5 | 112 | 0.14 | no |
| 0-3 | 67.3 | 74 | 0.84 | no |
| 3-1 | 119.1 | 113 | -0.58 | no |
| 1-3 | 85.4 | 82 | -0.38 | no |
| 3-2 | 69.1 | 85 | 1.94 | no |
| 2-3 | 58.5 | 52 | -0.86 | no |
| 4-0 | 50.7 | 61 | 1.48 | no |
| 0-4 | 27.0 | 31 | 0.79 | no |
| 4-1 | 51.4 | 50 | -0.2 | no |
| 1-4 | 31.8 | 28 | -0.69 | no |
| 5-0 | 20.4 | 17 | -0.77 | no |
| 5-1 | 19.4 | 20 | 0.15 | no |
| any other score | 188.9 | 201 | 0.92 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0331, "concentration": 0.0847, "disagreement": -0.1307}. Walk-forward gain per day +0.00139 (-0.00113 to +0.00396); best daily pair hit 1 of 16 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
