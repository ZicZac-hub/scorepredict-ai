# V53: production against the alternatives, at the live lock

Generated 2026-12-24T20:21:51.240742+00:00. 3447 settled league games over 28 Sydney days (2026-11-27 to 2026-12-24), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3447 | 2.94287 | 0.93001 | 1667 (1699.3) | -0.00120 (-0.00265 to +0.00023) |
| V51 full evidence | 3447 | 2.94304 | 0.93008 | 1672 (1701.9) | -0.00134 (-0.00271 to +0.00002) |
| V52 (production) | 3447 | 2.94124 | 0.93005 | 1673 (1689.3) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3447 | 2.94155 | 0.93006 | 1669 (1694.3) | -0.00030 (-0.00090 to +0.00030) |
| Independent Poisson | 3447 | 2.94158 | 0.93022 | 1670 (1674.7) | -0.00017 (-0.00292 to +0.00213) |
| Dixon-Coles | 3447 | 2.94081 | 0.93013 | 1665 (1671.7) | +0.00025 (-0.00194 to +0.00242) |
| Bivariate Poisson | 3447 | 2.94768 | 0.93046 | 1657 (1707.1) | -0.00934 (-0.02191 to -0.00116) |
| Negative binomial | 3447 | 2.94842 | 0.93078 | 1658 (1636.4) | -0.00641 (-0.01206 to -0.00141) |
| Model average | 3447 | 2.94102 | 0.93017 | 1672 (1673.1) | +0.00015 (-0.00210 to +0.00222) |
| Score families (H) | 3277 | 2.93799 | 0.92971 | 1602 (1593.0) | -0.00027 (-0.00144 to +0.00102) |
| Strength-conditioned families (V52.5) | 3277 | 2.9392 | 0.92981 | 1607 (1592.8) | -0.00007 (-0.00394 to +0.00353) |

## Which two matches

Best pair of the day on the 22 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0754 | 0 of 22 |
| Every league | 0.1182 | 2 of 22 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 28 | 0.1205 | 0.0714 |
| Top 10 | 28 | 0.1118 | 0.0679 |
| Top 100 | 28 | 0.0953 | 0.0875 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 20133 | 0.0605 | 0.0547 |
| up to 3 hours apart | 58866 | 0.0641 | 0.0637 |
| 3 to 12 hours apart | 30930 | 0.0652 | 0.0654 |
| over 12 hours apart | 45620 | 0.0655 | 0.0598 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 437 | 0.4092 | 0.4325 |
| 437 | 0.4487 | 0.4416 |
| 437 | 0.4768 | 0.4462 |
| 436 | 0.5116 | 0.5344 |
| 436 | 0.5772 | 0.5894 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 239.7 | 244 | 0.29 | no |
| 1-0 | 312.6 | 338 | 1.51 | no |
| 0-1 | 258.4 | 253 | -0.35 | no |
| 1-1 | 393.9 | 402 | 0.43 | no |
| 2-0 | 249.4 | 226 | -1.55 | no |
| 0-2 | 175.5 | 157 | -1.44 | no |
| 2-1 | 280.9 | 275 | -0.37 | no |
| 1-2 | 235.4 | 197 | -2.6 | no |
| 2-2 | 170.6 | 208 | 2.94 | no |
| 3-0 | 139.4 | 135 | -0.39 | no |
| 0-3 | 84.2 | 87 | 0.32 | no |
| 3-1 | 148.8 | 136 | -1.08 | no |
| 1-3 | 106.0 | 103 | -0.3 | no |
| 3-2 | 86.3 | 109 | 2.48 | no |
| 2-3 | 72.7 | 71 | -0.21 | no |
| 4-0 | 63.9 | 71 | 0.91 | no |
| 0-4 | 33.7 | 38 | 0.74 | no |
| 4-1 | 64.5 | 63 | -0.19 | no |
| 1-4 | 39.6 | 36 | -0.57 | no |
| 5-0 | 25.9 | 22 | -0.77 | no |
| 5-1 | 24.5 | 23 | -0.31 | no |
| any other score | 241.0 | 253 | 0.81 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0315, "concentration": 0.0574, "disagreement": -0.0763}. Walk-forward gain per day +0.00095 (-0.00064 to +0.00242); best daily pair hit 1 of 21 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
