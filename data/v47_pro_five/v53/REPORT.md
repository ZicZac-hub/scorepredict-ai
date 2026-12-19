# V53: production against the alternatives, at the live lock

Generated 2026-12-19T08:39:51.321964+00:00. 2546 settled league games over 22 Sydney days (2026-11-27 to 2026-12-18), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 2546 | 2.93707 | 0.92998 | 1228 (1232.9) | -0.00106 (-0.00307 to +0.00102) |
| V51 full evidence | 2546 | 2.93794 | 0.93007 | 1233 (1249.1) | -0.00227 (-0.00395 to -0.00085) |
| V52 (production) | 2546 | 2.93554 | 0.93001 | 1236 (1238.3) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 2546 | 2.93597 | 0.93005 | 1234 (1240.4) | -0.00056 (-0.00120 to +0.00000) |
| Independent Poisson | 2546 | 2.93619 | 0.93039 | 1238 (1226.2) | -0.00042 (-0.00360 to +0.00256) |
| Dixon-Coles | 2546 | 2.93462 | 0.93017 | 1225 (1213.2) | +0.00100 (-0.00167 to +0.00369) |
| Bivariate Poisson | 2546 | 2.93808 | 0.93043 | 1235 (1242.6) | -0.00216 (-0.00657 to +0.00181) |
| Negative binomial | 2546 | 2.9428 | 0.93074 | 1230 (1197.0) | -0.00731 (-0.01442 to -0.00121) |
| Model average | 2546 | 2.93498 | 0.93016 | 1240 (1220.5) | +0.00059 (-0.00243 to +0.00321) |
| Score families (H) | 2376 | 2.93141 | 0.92962 | 1163 (1144.6) | -0.00080 (-0.00217 to +0.00069) |
| Strength-conditioned families (V52.5) | 2376 | 2.93233 | 0.92967 | 1173 (1147.3) | -0.00011 (-0.00439 to +0.00396) |

## Which two matches

Best pair of the day on the 18 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0766 | 0 of 18 |
| Every league | 0.1057 | 3 of 18 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 22 | 0.1067 | 0.1818 |
| Top 10 | 22 | 0.0998 | 0.0955 |
| Top 100 | 22 | 0.0867 | 0.0877 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 10120 | 0.0601 | 0.0678 |
| up to 3 hours apart | 31588 | 0.0625 | 0.0734 |
| 3 to 12 hours apart | 18403 | 0.0638 | 0.068 |
| over 12 hours apart | 20547 | 0.0654 | 0.073 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 294 | 0.4135 | 0.4116 |
| 294 | 0.4515 | 0.483 |
| 293 | 0.4766 | 0.4608 |
| 293 | 0.5056 | 0.5358 |
| 293 | 0.5585 | 0.5768 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 166.1 | 185 | 1.53 | no |
| 1-0 | 228.6 | 246 | 1.21 | no |
| 0-1 | 189.5 | 174 | -1.18 | no |
| 1-1 | 285.5 | 299 | 0.85 | no |
| 2-0 | 184.4 | 160 | -1.88 | no |
| 0-2 | 130.3 | 122 | -0.75 | no |
| 2-1 | 211.0 | 200 | -0.79 | no |
| 1-2 | 177.3 | 148 | -2.29 | no |
| 2-2 | 126.1 | 151 | 2.28 | no |
| 3-0 | 104.0 | 109 | 0.51 | no |
| 0-3 | 63.1 | 67 | 0.5 | no |
| 3-1 | 112.1 | 107 | -0.5 | no |
| 1-3 | 80.2 | 77 | -0.36 | no |
| 3-2 | 65.1 | 76 | 1.38 | no |
| 2-3 | 55.0 | 50 | -0.68 | no |
| 4-0 | 47.8 | 58 | 1.51 | no |
| 0-4 | 25.4 | 25 | -0.08 | no |
| 4-1 | 48.5 | 46 | -0.36 | no |
| 1-4 | 29.9 | 25 | -0.91 | no |
| 5-0 | 19.3 | 17 | -0.52 | no |
| 5-1 | 18.3 | 18 | -0.07 | no |
| any other score | 178.7 | 186 | 0.57 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0316, "concentration": 0.0927, "disagreement": -0.0082}. Walk-forward gain per day +0.00181 (-0.00068 to +0.00425); best daily pair hit 1 of 15 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
