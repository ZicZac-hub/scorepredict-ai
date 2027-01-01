# V53: production against the alternatives, at the live lock

Generated 2027-01-01T21:44:17.125725+00:00. 4116 settled league games over 36 Sydney days (2026-11-27 to 2027-01-01), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 4116 | 2.92874 | 0.92896 | 2020 (2039.9) | -0.00098 (-0.00222 to +0.00032) |
| V51 full evidence | 4116 | 2.92942 | 0.92904 | 2017 (2042.4) | -0.00192 (-0.00329 to -0.00057) |
| V52 (production) | 4116 | 2.9271 | 0.929 | 2021 (2024.8) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 4116 | 2.92749 | 0.92901 | 2019 (2032.8) | -0.00026 (-0.00086 to +0.00032) |
| Independent Poisson | 4116 | 2.92759 | 0.92919 | 2022 (2010.8) | -0.00015 (-0.00232 to +0.00191) |
| Dixon-Coles | 4116 | 2.92635 | 0.92906 | 2018 (2007.7) | +0.00076 (-0.00098 to +0.00253) |
| Bivariate Poisson | 4116 | 2.93354 | 0.92943 | 2002 (2048.0) | -0.00804 (-0.01726 to -0.00151) |
| Negative binomial | 4116 | 2.93497 | 0.9298 | 1997 (1965.1) | -0.00809 (-0.01320 to -0.00334) |
| Model average | 4116 | 2.92719 | 0.92914 | 2023 (2007.9) | -0.00027 (-0.00214 to +0.00154) |
| Score families (H) | 3946 | 2.92394 | 0.92871 | 1954 (1927.9) | -0.00019 (-0.00121 to +0.00090) |
| Strength-conditioned families (V52.5) | 3946 | 2.925 | 0.9288 | 1967 (1926.7) | +0.00008 (-0.00310 to +0.00320) |

## Which two matches

Best pair of the day on the 26 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0746 | 0 of 26 |
| Every league | 0.1219 | 2 of 26 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 36 | 0.1237 | 0.0556 |
| Top 10 | 36 | 0.1154 | 0.0667 |
| Top 100 | 36 | 0.099 | 0.0906 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 29703 | 0.0608 | 0.0553 |
| up to 3 hours apart | 69382 | 0.0649 | 0.0649 |
| 3 to 12 hours apart | 35778 | 0.0664 | 0.0685 |
| over 12 hours apart | 54706 | 0.0662 | 0.0621 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 562 | 0.4104 | 0.4253 |
| 562 | 0.4494 | 0.4413 |
| 562 | 0.4779 | 0.4698 |
| 562 | 0.5149 | 0.5409 |
| 561 | 0.5894 | 0.6043 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 290.3 | 297 | 0.41 | no |
| 1-0 | 375.2 | 399 | 1.3 | no |
| 0-1 | 310.6 | 305 | -0.33 | no |
| 1-1 | 470.4 | 488 | 0.87 | no |
| 2-0 | 298.5 | 274 | -1.48 | no |
| 0-2 | 211.0 | 188 | -1.64 | no |
| 2-1 | 333.7 | 330 | -0.21 | no |
| 1-2 | 280.5 | 244 | -2.27 | no |
| 2-2 | 202.1 | 241 | 2.81 | no |
| 3-0 | 166.3 | 163 | -0.26 | no |
| 0-3 | 101.3 | 111 | 0.99 | no |
| 3-1 | 176.4 | 161 | -1.19 | no |
| 1-3 | 126.5 | 122 | -0.41 | no |
| 3-2 | 102.0 | 123 | 2.11 | no |
| 2-3 | 86.3 | 87 | 0.07 | no |
| 4-0 | 75.9 | 79 | 0.36 | no |
| 0-4 | 40.6 | 42 | 0.22 | no |
| 4-1 | 76.3 | 74 | -0.26 | no |
| 1-4 | 47.4 | 43 | -0.64 | no |
| 5-0 | 30.6 | 28 | -0.48 | no |
| 5-1 | 28.9 | 26 | -0.54 | no |
| any other score | 285.1 | 291 | 0.36 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0253, "concentration": 0.0441, "disagreement": 0.0731}. Walk-forward gain per day +0.00021 (-0.00143 to +0.00184); best daily pair hit 1 of 29 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
