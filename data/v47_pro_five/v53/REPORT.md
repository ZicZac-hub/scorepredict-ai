# V53: production against the alternatives, at the live lock

Generated 2026-12-25T09:35:25.574432+00:00. 3449 settled league games over 28 Sydney days (2026-11-27 to 2026-12-24), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3449 | 2.94263 | 0.93 | 1668 (1700.4) | -0.00114 (-0.00260 to +0.00029) |
| V51 full evidence | 3449 | 2.94282 | 0.93007 | 1673 (1703.2) | -0.00140 (-0.00278 to -0.00003) |
| V52 (production) | 3449 | 2.94102 | 0.93005 | 1673 (1690.4) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3449 | 2.94132 | 0.93005 | 1671 (1695.5) | -0.00032 (-0.00092 to +0.00028) |
| Independent Poisson | 3449 | 2.94139 | 0.93021 | 1671 (1675.9) | -0.00030 (-0.00306 to +0.00203) |
| Dixon-Coles | 3449 | 2.94058 | 0.93012 | 1666 (1672.9) | +0.00029 (-0.00191 to +0.00246) |
| Bivariate Poisson | 3449 | 2.94734 | 0.93043 | 1657 (1708.3) | -0.00892 (-0.02118 to -0.00091) |
| Negative binomial | 3449 | 2.9483 | 0.93078 | 1658 (1637.5) | -0.00668 (-0.01227 to -0.00175) |
| Model average | 3449 | 2.94079 | 0.93016 | 1675 (1674.3) | +0.00015 (-0.00213 to +0.00225) |
| Score families (H) | 3279 | 2.93775 | 0.9297 | 1603 (1594.1) | -0.00026 (-0.00143 to +0.00103) |
| Strength-conditioned families (V52.5) | 3279 | 2.93886 | 0.92978 | 1609 (1593.9) | +0.00012 (-0.00381 to +0.00372) |

## Which two matches

Best pair of the day on the 22 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0754 | 0 of 22 |
| Every league | 0.1182 | 2 of 22 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 28 | 0.1205 | 0.0714 |
| Top 10 | 28 | 0.1118 | 0.0714 |
| Top 100 | 28 | 0.0953 | 0.0875 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 20134 | 0.0605 | 0.0548 |
| up to 3 hours apart | 58878 | 0.0641 | 0.0637 |
| 3 to 12 hours apart | 30970 | 0.0652 | 0.0655 |
| over 12 hours apart | 45662 | 0.0655 | 0.0597 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 437 | 0.4092 | 0.4302 |
| 437 | 0.4488 | 0.4416 |
| 437 | 0.4768 | 0.4508 |
| 437 | 0.5116 | 0.5286 |
| 437 | 0.5773 | 0.5927 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 239.8 | 244 | 0.28 | no |
| 1-0 | 312.7 | 338 | 1.51 | no |
| 0-1 | 258.5 | 253 | -0.36 | no |
| 1-1 | 394.1 | 402 | 0.43 | no |
| 2-0 | 249.5 | 226 | -1.56 | no |
| 0-2 | 175.6 | 157 | -1.45 | no |
| 2-1 | 281.0 | 275 | -0.37 | no |
| 1-2 | 235.5 | 198 | -2.54 | no |
| 2-2 | 170.6 | 208 | 2.94 | no |
| 3-0 | 139.6 | 135 | -0.4 | no |
| 0-3 | 84.2 | 87 | 0.31 | no |
| 3-1 | 148.9 | 136 | -1.09 | no |
| 1-3 | 106.0 | 103 | -0.3 | no |
| 3-2 | 86.3 | 109 | 2.48 | no |
| 2-3 | 72.8 | 71 | -0.21 | no |
| 4-0 | 64.0 | 71 | 0.89 | no |
| 0-4 | 33.8 | 38 | 0.74 | no |
| 4-1 | 64.6 | 63 | -0.2 | no |
| 1-4 | 39.6 | 36 | -0.58 | no |
| 5-0 | 26.0 | 22 | -0.79 | no |
| 5-1 | 24.6 | 23 | -0.32 | no |
| any other score | 241.3 | 254 | 0.86 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0314, "concentration": 0.0573, "disagreement": -0.0768}. Walk-forward gain per day +0.00095 (-0.00065 to +0.00241); best daily pair hit 1 of 21 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
