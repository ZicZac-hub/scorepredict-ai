# V53: production against the alternatives, at the live lock

Generated 2027-01-02T09:50:28.671387+00:00. 4117 settled league games over 36 Sydney days (2026-11-27 to 2027-01-01), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 4117 | 2.92866 | 0.92896 | 2021 (2040.4) | -0.00100 (-0.00226 to +0.00032) |
| V51 full evidence | 4117 | 2.9293 | 0.92904 | 2019 (2042.9) | -0.00184 (-0.00319 to -0.00052) |
| V52 (production) | 4117 | 2.92701 | 0.929 | 2022 (2025.3) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 4117 | 2.92739 | 0.92901 | 2022 (2033.3) | -0.00024 (-0.00083 to +0.00036) |
| Independent Poisson | 4117 | 2.92749 | 0.92919 | 2024 (2011.2) | -0.00013 (-0.00232 to +0.00200) |
| Dixon-Coles | 4117 | 2.92628 | 0.92906 | 2019 (2008.2) | +0.00071 (-0.00104 to +0.00248) |
| Bivariate Poisson | 4117 | 2.93349 | 0.92942 | 2007 (2048.5) | -0.00806 (-0.01728 to -0.00146) |
| Negative binomial | 4117 | 2.9349 | 0.9298 | 1998 (1965.5) | -0.00813 (-0.01314 to -0.00338) |
| Model average | 4117 | 2.92712 | 0.92914 | 2028 (2008.4) | -0.00030 (-0.00218 to +0.00153) |
| Score families (H) | 3947 | 2.92385 | 0.92871 | 1954 (1928.5) | -0.00019 (-0.00122 to +0.00090) |
| Strength-conditioned families (V52.5) | 3947 | 2.92489 | 0.9288 | 1968 (1927.3) | +0.00011 (-0.00305 to +0.00325) |

## Which two matches

Best pair of the day on the 26 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0745 | 0 of 26 |
| Every league | 0.122 | 2 of 26 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 36 | 0.1237 | 0.0556 |
| Top 10 | 36 | 0.1155 | 0.0667 |
| Top 100 | 36 | 0.0991 | 0.0894 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 29703 | 0.0608 | 0.0552 |
| up to 3 hours apart | 69382 | 0.0649 | 0.0649 |
| 3 to 12 hours apart | 35778 | 0.0664 | 0.0686 |
| over 12 hours apart | 54706 | 0.0662 | 0.0621 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 562 | 0.4104 | 0.4253 |
| 562 | 0.4494 | 0.4395 |
| 562 | 0.4779 | 0.4698 |
| 562 | 0.5148 | 0.5427 |
| 561 | 0.5896 | 0.6043 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 290.3 | 297 | 0.41 | no |
| 1-0 | 375.3 | 399 | 1.29 | no |
| 0-1 | 310.6 | 305 | -0.33 | no |
| 1-1 | 470.4 | 488 | 0.86 | no |
| 2-0 | 298.6 | 274 | -1.49 | no |
| 0-2 | 211.0 | 188 | -1.64 | no |
| 2-1 | 333.7 | 330 | -0.21 | no |
| 1-2 | 280.5 | 244 | -2.27 | no |
| 2-2 | 202.1 | 241 | 2.81 | no |
| 3-0 | 166.4 | 163 | -0.27 | no |
| 0-3 | 101.3 | 111 | 0.99 | no |
| 3-1 | 176.5 | 161 | -1.2 | no |
| 1-3 | 126.5 | 122 | -0.41 | no |
| 3-2 | 102.0 | 123 | 2.11 | no |
| 2-3 | 86.3 | 87 | 0.07 | no |
| 4-0 | 76.0 | 79 | 0.35 | no |
| 0-4 | 40.7 | 42 | 0.21 | no |
| 4-1 | 76.3 | 74 | -0.27 | no |
| 1-4 | 47.4 | 43 | -0.64 | no |
| 5-0 | 30.7 | 29 | -0.31 | no |
| 5-1 | 28.9 | 26 | -0.55 | no |
| any other score | 285.3 | 291 | 0.35 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.025, "concentration": 0.0441, "disagreement": 0.0711}. Walk-forward gain per day +0.00022 (-0.00141 to +0.00185); best daily pair hit 1 of 29 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
