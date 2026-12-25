# V53: production against the alternatives, at the live lock

Generated 2026-12-25T00:49:53.903713+00:00. 3447 settled league games over 28 Sydney days (2026-11-27 to 2026-12-24), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3447 | 2.94287 | 0.93001 | 1667 (1699.3) | -0.00116 (-0.00259 to +0.00027) |
| V51 full evidence | 3447 | 2.94303 | 0.93007 | 1671 (1702.0) | -0.00128 (-0.00266 to +0.00009) |
| V52 (production) | 3447 | 2.94125 | 0.93005 | 1672 (1689.4) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3447 | 2.94154 | 0.93006 | 1669 (1694.4) | -0.00025 (-0.00083 to +0.00034) |
| Independent Poisson | 3447 | 2.94157 | 0.93022 | 1670 (1674.8) | -0.00011 (-0.00290 to +0.00221) |
| Dixon-Coles | 3447 | 2.94081 | 0.93013 | 1665 (1671.7) | +0.00029 (-0.00190 to +0.00244) |
| Bivariate Poisson | 3447 | 2.94762 | 0.93045 | 1657 (1707.1) | -0.00921 (-0.02181 to -0.00105) |
| Negative binomial | 3447 | 2.94841 | 0.93078 | 1658 (1636.4) | -0.00635 (-0.01200 to -0.00138) |
| Model average | 3447 | 2.941 | 0.93017 | 1673 (1673.2) | +0.00020 (-0.00204 to +0.00225) |
| Score families (H) | 3277 | 2.938 | 0.92971 | 1602 (1593.1) | -0.00028 (-0.00145 to +0.00102) |
| Strength-conditioned families (V52.5) | 3277 | 2.93922 | 0.92981 | 1606 (1592.9) | -0.00009 (-0.00395 to +0.00348) |

## Which two matches

Best pair of the day on the 22 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0754 | 0 of 22 |
| Every league | 0.1184 | 2 of 22 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 28 | 0.1207 | 0.0714 |
| Top 10 | 28 | 0.1119 | 0.0714 |
| Top 100 | 28 | 0.0953 | 0.0889 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 20109 | 0.0605 | 0.0548 |
| up to 3 hours apart | 58891 | 0.0642 | 0.0638 |
| 3 to 12 hours apart | 30943 | 0.0652 | 0.0654 |
| over 12 hours apart | 45542 | 0.0655 | 0.0596 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 437 | 0.4093 | 0.4302 |
| 437 | 0.4488 | 0.4439 |
| 437 | 0.4769 | 0.4462 |
| 436 | 0.5117 | 0.5344 |
| 436 | 0.5773 | 0.5894 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 239.7 | 244 | 0.29 | no |
| 1-0 | 312.7 | 338 | 1.51 | no |
| 0-1 | 258.5 | 253 | -0.36 | no |
| 1-1 | 394.0 | 402 | 0.43 | no |
| 2-0 | 249.4 | 226 | -1.55 | no |
| 0-2 | 175.5 | 157 | -1.44 | no |
| 2-1 | 280.9 | 275 | -0.37 | no |
| 1-2 | 235.4 | 197 | -2.6 | no |
| 2-2 | 170.6 | 208 | 2.94 | no |
| 3-0 | 139.4 | 135 | -0.38 | no |
| 0-3 | 84.1 | 87 | 0.32 | no |
| 3-1 | 148.8 | 136 | -1.08 | no |
| 1-3 | 106.0 | 103 | -0.29 | no |
| 3-2 | 86.3 | 109 | 2.48 | no |
| 2-3 | 72.7 | 71 | -0.21 | no |
| 4-0 | 63.9 | 71 | 0.91 | no |
| 0-4 | 33.7 | 38 | 0.74 | no |
| 4-1 | 64.5 | 63 | -0.19 | no |
| 1-4 | 39.6 | 36 | -0.57 | no |
| 5-0 | 25.8 | 22 | -0.76 | no |
| 5-1 | 24.5 | 23 | -0.31 | no |
| any other score | 241.0 | 253 | 0.81 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0312, "concentration": 0.0574, "disagreement": -0.0857}. Walk-forward gain per day +0.00095 (-0.00064 to +0.00243); best daily pair hit 1 of 21 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
