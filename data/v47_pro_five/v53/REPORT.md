# V53: production against the alternatives, at the live lock

Generated 2026-12-19T14:42:48.472200+00:00. 2688 settled league games over 23 Sydney days (2026-11-27 to 2026-12-19), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 2688 | 2.94821 | 0.93068 | 1289 (1300.1) | -0.00076 (-0.00279 to +0.00123) |
| V51 full evidence | 2688 | 2.94917 | 0.93076 | 1294 (1317.4) | -0.00212 (-0.00380 to -0.00069) |
| V52 (production) | 2688 | 2.94704 | 0.9307 | 1295 (1305.6) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 2688 | 2.94743 | 0.93074 | 1297 (1308.0) | -0.00056 (-0.00121 to +0.00002) |
| Independent Poisson | 2688 | 2.94804 | 0.93108 | 1294 (1293.4) | -0.00078 (-0.00393 to +0.00210) |
| Dixon-Coles | 2688 | 2.94643 | 0.93085 | 1285 (1279.7) | +0.00076 (-0.00178 to +0.00337) |
| Bivariate Poisson | 2688 | 2.95089 | 0.93117 | 1295 (1312.0) | -0.00337 (-0.00825 to +0.00127) |
| Negative binomial | 2688 | 2.95365 | 0.93142 | 1288 (1262.6) | -0.00684 (-0.01389 to -0.00104) |
| Model average | 2688 | 2.94656 | 0.93085 | 1295 (1287.5) | +0.00048 (-0.00247 to +0.00300) |
| Score families (H) | 2518 | 2.94401 | 0.93039 | 1222 (1211.2) | -0.00085 (-0.00213 to +0.00060) |
| Strength-conditioned families (V52.5) | 2518 | 2.94566 | 0.93055 | 1229 (1213.9) | -0.00092 (-0.00517 to +0.00325) |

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
| same kickoff | 10670 | 0.0601 | 0.0659 |
| up to 3 hours apart | 33777 | 0.0624 | 0.0722 |
| 3 to 12 hours apart | 20894 | 0.0638 | 0.0652 |
| over 12 hours apart | 24228 | 0.065 | 0.0688 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 321 | 0.4121 | 0.4143 |
| 320 | 0.4503 | 0.4656 |
| 320 | 0.4752 | 0.4562 |
| 320 | 0.5047 | 0.5344 |
| 320 | 0.5584 | 0.5625 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 175.6 | 192 | 1.29 | no |
| 1-0 | 240.7 | 261 | 1.38 | no |
| 0-1 | 199.5 | 179 | -1.52 | no |
| 1-1 | 301.9 | 317 | 0.92 | no |
| 2-0 | 194.3 | 171 | -1.75 | no |
| 0-2 | 137.4 | 128 | -0.83 | no |
| 2-1 | 222.6 | 211 | -0.82 | no |
| 1-2 | 187.2 | 156 | -2.38 | no |
| 2-2 | 133.6 | 159 | 2.25 | no |
| 3-0 | 109.5 | 111 | 0.15 | no |
| 0-3 | 66.6 | 72 | 0.68 | no |
| 3-1 | 118.3 | 112 | -0.6 | no |
| 1-3 | 84.9 | 81 | -0.43 | no |
| 3-2 | 68.9 | 82 | 1.61 | no |
| 2-3 | 58.3 | 52 | -0.84 | no |
| 4-0 | 50.2 | 61 | 1.55 | no |
| 0-4 | 26.8 | 30 | 0.63 | no |
| 4-1 | 51.1 | 49 | -0.3 | no |
| 1-4 | 31.7 | 28 | -0.66 | no |
| 5-0 | 20.2 | 17 | -0.73 | no |
| 5-1 | 19.3 | 20 | 0.16 | no |
| any other score | 189.3 | 199 | 0.74 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0365, "concentration": 0.0828, "disagreement": -0.0291}. Walk-forward gain per day +0.00136 (-0.00112 to +0.00378); best daily pair hit 1 of 16 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
