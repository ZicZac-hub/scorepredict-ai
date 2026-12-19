# V53: production against the alternatives, at the live lock

Generated 2026-12-19T18:52:58.904740+00:00. 2690 settled league games over 23 Sydney days (2026-11-27 to 2026-12-19), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 2690 | 2.9488 | 0.93074 | 1289 (1301.0) | -0.00070 (-0.00272 to +0.00129) |
| V51 full evidence | 2690 | 2.94978 | 0.93082 | 1294 (1318.2) | -0.00207 (-0.00373 to -0.00064) |
| V52 (production) | 2690 | 2.94765 | 0.93076 | 1295 (1306.5) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 2690 | 2.94803 | 0.9308 | 1298 (1308.9) | -0.00049 (-0.00112 to +0.00007) |
| Independent Poisson | 2690 | 2.94863 | 0.93114 | 1294 (1294.2) | -0.00071 (-0.00386 to +0.00220) |
| Dixon-Coles | 2690 | 2.94701 | 0.93091 | 1285 (1280.5) | +0.00084 (-0.00167 to +0.00344) |
| Bivariate Poisson | 2690 | 2.95171 | 0.93124 | 1294 (1312.9) | -0.00347 (-0.00859 to +0.00131) |
| Negative binomial | 2690 | 2.95424 | 0.93148 | 1288 (1263.4) | -0.00678 (-0.01376 to -0.00100) |
| Model average | 2690 | 2.9472 | 0.93091 | 1295 (1288.4) | +0.00050 (-0.00241 to +0.00298) |
| Score families (H) | 2520 | 2.94467 | 0.93046 | 1222 (1212.1) | -0.00085 (-0.00213 to +0.00059) |
| Strength-conditioned families (V52.5) | 2520 | 2.94634 | 0.93062 | 1229 (1214.8) | -0.00095 (-0.00520 to +0.00320) |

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
| Top 100 | 23 | 0.0874 | 0.0848 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 10647 | 0.0601 | 0.066 |
| up to 3 hours apart | 33870 | 0.0624 | 0.0723 |
| 3 to 12 hours apart | 20939 | 0.0638 | 0.0652 |
| over 12 hours apart | 24310 | 0.065 | 0.0682 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 321 | 0.4121 | 0.4112 |
| 321 | 0.4502 | 0.4673 |
| 321 | 0.4752 | 0.4548 |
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
| 3-0 | 109.5 | 111 | 0.14 | no |
| 0-3 | 66.6 | 73 | 0.8 | no |
| 3-1 | 118.4 | 112 | -0.61 | no |
| 1-3 | 84.9 | 81 | -0.44 | no |
| 3-2 | 68.9 | 82 | 1.6 | no |
| 2-3 | 58.4 | 52 | -0.84 | no |
| 4-0 | 50.2 | 61 | 1.55 | no |
| 0-4 | 26.8 | 30 | 0.63 | no |
| 4-1 | 51.2 | 50 | -0.16 | no |
| 1-4 | 31.7 | 28 | -0.67 | no |
| 5-0 | 20.2 | 17 | -0.73 | no |
| 5-1 | 19.3 | 20 | 0.16 | no |
| any other score | 189.4 | 199 | 0.73 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0372, "concentration": 0.0835, "disagreement": -0.0321}. Walk-forward gain per day +0.00138 (-0.00107 to +0.00379); best daily pair hit 1 of 16 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
