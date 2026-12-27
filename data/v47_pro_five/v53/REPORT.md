# V53: production against the alternatives, at the live lock

Generated 2026-12-27T09:33:02.046582+00:00. 3568 settled league games over 30 Sydney days (2026-11-27 to 2026-12-26), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3568 | 2.93461 | 0.92927 | 1738 (1763.0) | -0.00109 (-0.00243 to +0.00024) |
| V51 full evidence | 3568 | 2.93488 | 0.92936 | 1745 (1766.0) | -0.00150 (-0.00281 to -0.00010) |
| V52 (production) | 3568 | 2.93302 | 0.92934 | 1746 (1752.6) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3568 | 2.93333 | 0.92934 | 1743 (1757.9) | -0.00032 (-0.00091 to +0.00029) |
| Independent Poisson | 3568 | 2.93326 | 0.92951 | 1744 (1737.9) | +0.00000 (-0.00259 to +0.00215) |
| Dixon-Coles | 3568 | 2.93254 | 0.92942 | 1737 (1734.6) | +0.00036 (-0.00164 to +0.00243) |
| Bivariate Poisson | 3568 | 2.93928 | 0.92977 | 1731 (1771.9) | -0.00857 (-0.01983 to -0.00079) |
| Negative binomial | 3568 | 2.94062 | 0.93011 | 1726 (1698.6) | -0.00746 (-0.01293 to -0.00269) |
| Model average | 3568 | 2.93287 | 0.92947 | 1744 (1736.2) | -0.00001 (-0.00212 to +0.00194) |
| Score families (H) | 3398 | 2.92931 | 0.92895 | 1675 (1655.9) | +0.00007 (-0.00109 to +0.00133) |
| Strength-conditioned families (V52.5) | 3398 | 2.9305 | 0.92905 | 1681 (1656.0) | +0.00020 (-0.00324 to +0.00354) |

## Which two matches

Best pair of the day on the 22 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0754 | 0 of 22 |
| Every league | 0.118 | 2 of 22 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 30 | 0.122 | 0.0667 |
| Top 10 | 30 | 0.1134 | 0.0767 |
| Top 100 | 30 | 0.0967 | 0.0923 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 20399 | 0.0609 | 0.0549 |
| up to 3 hours apart | 59896 | 0.0643 | 0.0644 |
| 3 to 12 hours apart | 31233 | 0.0653 | 0.0655 |
| over 12 hours apart | 47113 | 0.0659 | 0.0614 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 460 | 0.41 | 0.4283 |
| 459 | 0.4494 | 0.4401 |
| 459 | 0.478 | 0.4553 |
| 459 | 0.5133 | 0.5447 |
| 459 | 0.5816 | 0.6035 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 250.0 | 252 | 0.14 | no |
| 1-0 | 324.3 | 351 | 1.56 | no |
| 0-1 | 268.6 | 265 | -0.23 | no |
| 1-1 | 408.1 | 415 | 0.36 | no |
| 2-0 | 258.0 | 237 | -1.37 | no |
| 0-2 | 182.5 | 162 | -1.57 | no |
| 2-1 | 289.8 | 283 | -0.42 | no |
| 1-2 | 243.5 | 210 | -2.24 | no |
| 2-2 | 175.9 | 215 | 3.03 | no |
| 3-0 | 144.0 | 140 | -0.34 | no |
| 0-3 | 87.6 | 91 | 0.37 | no |
| 3-1 | 153.2 | 139 | -1.18 | no |
| 1-3 | 109.7 | 104 | -0.56 | no |
| 3-2 | 88.7 | 110 | 2.3 | no |
| 2-3 | 75.0 | 74 | -0.12 | no |
| 4-0 | 65.9 | 72 | 0.76 | no |
| 0-4 | 35.2 | 38 | 0.47 | no |
| 4-1 | 66.3 | 65 | -0.16 | no |
| 1-4 | 41.1 | 38 | -0.48 | no |
| 5-0 | 26.7 | 23 | -0.72 | no |
| 5-1 | 25.2 | 23 | -0.44 | no |
| any other score | 248.6 | 261 | 0.83 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0293, "concentration": 0.0589, "disagreement": -0.0365}. Walk-forward gain per day +0.00069 (-0.00121 to +0.00245); best daily pair hit 1 of 23 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
