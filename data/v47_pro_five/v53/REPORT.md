# V53: production against the alternatives, at the live lock

Generated 2026-12-19T23:37:15.588841+00:00. 2690 settled league games over 23 Sydney days (2026-11-27 to 2026-12-19), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 2690 | 2.9488 | 0.93074 | 1289 (1301.0) | -0.00077 (-0.00280 to +0.00120) |
| V51 full evidence | 2690 | 2.94979 | 0.93082 | 1294 (1318.2) | -0.00215 (-0.00381 to -0.00072) |
| V52 (production) | 2690 | 2.94762 | 0.93076 | 1295 (1306.4) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 2690 | 2.94803 | 0.93081 | 1297 (1308.8) | -0.00057 (-0.00122 to +0.00001) |
| Independent Poisson | 2690 | 2.94863 | 0.93114 | 1294 (1294.3) | -0.00079 (-0.00393 to +0.00210) |
| Dixon-Coles | 2690 | 2.94701 | 0.93091 | 1285 (1280.5) | +0.00077 (-0.00176 to +0.00337) |
| Bivariate Poisson | 2690 | 2.95167 | 0.93124 | 1295 (1312.9) | -0.00351 (-0.00855 to +0.00124) |
| Negative binomial | 2690 | 2.95421 | 0.93147 | 1288 (1263.4) | -0.00683 (-0.01388 to -0.00102) |
| Model average | 2690 | 2.94718 | 0.93091 | 1295 (1288.3) | +0.00045 (-0.00248 to +0.00297) |
| Score families (H) | 2520 | 2.94464 | 0.93045 | 1222 (1212.1) | -0.00084 (-0.00213 to +0.00060) |
| Strength-conditioned families (V52.5) | 2520 | 2.9463 | 0.93061 | 1229 (1214.7) | -0.00092 (-0.00517 to +0.00325) |

## Which two matches

Best pair of the day on the 19 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0757 | 0 of 19 |
| Every league | 0.1074 | 3 of 19 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 23 | 0.1081 | 0.1739 |
| Top 10 | 23 | 0.1008 | 0.087 |
| Top 100 | 23 | 0.0874 | 0.0843 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 10671 | 0.0601 | 0.0659 |
| up to 3 hours apart | 33857 | 0.0624 | 0.0721 |
| 3 to 12 hours apart | 20928 | 0.0638 | 0.0651 |
| over 12 hours apart | 24382 | 0.0649 | 0.0684 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 321 | 0.412 | 0.4112 |
| 321 | 0.4502 | 0.4673 |
| 321 | 0.4751 | 0.4548 |
| 320 | 0.5047 | 0.5344 |
| 320 | 0.5584 | 0.5625 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 175.7 | 192 | 1.28 | no |
| 1-0 | 240.8 | 261 | 1.37 | no |
| 0-1 | 199.6 | 179 | -1.53 | no |
| 1-1 | 302.2 | 317 | 0.91 | no |
| 2-0 | 194.5 | 171 | -1.76 | no |
| 0-2 | 137.5 | 128 | -0.84 | no |
| 2-1 | 222.8 | 211 | -0.83 | no |
| 1-2 | 187.4 | 156 | -2.39 | no |
| 2-2 | 133.8 | 159 | 2.24 | no |
| 3-0 | 109.6 | 111 | 0.14 | no |
| 0-3 | 66.6 | 73 | 0.8 | no |
| 3-1 | 118.4 | 112 | -0.61 | no |
| 1-3 | 84.9 | 81 | -0.44 | no |
| 3-2 | 68.9 | 82 | 1.6 | no |
| 2-3 | 58.4 | 52 | -0.84 | no |
| 4-0 | 50.3 | 61 | 1.55 | no |
| 0-4 | 26.8 | 30 | 0.63 | no |
| 4-1 | 51.2 | 50 | -0.17 | no |
| 1-4 | 31.7 | 28 | -0.67 | no |
| 5-0 | 20.2 | 17 | -0.73 | no |
| 5-1 | 19.3 | 20 | 0.16 | no |
| any other score | 189.4 | 199 | 0.73 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0373, "concentration": 0.0835, "disagreement": -0.0287}. Walk-forward gain per day +0.00139 (-0.00107 to +0.00380); best daily pair hit 1 of 16 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
