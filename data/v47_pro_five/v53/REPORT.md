# V53: production against the alternatives, at the live lock

Generated 2026-12-24T09:29:02.335601+00:00. 3396 settled league games over 27 Sydney days (2026-11-27 to 2026-12-23), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3396 | 2.94126 | 0.93024 | 1637 (1671.1) | -0.00127 (-0.00272 to +0.00027) |
| V51 full evidence | 3396 | 2.9416 | 0.9303 | 1644 (1674.3) | -0.00165 (-0.00314 to -0.00011) |
| V52 (production) | 3396 | 2.93962 | 0.93027 | 1644 (1661.5) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3396 | 2.93998 | 0.93028 | 1643 (1666.6) | -0.00040 (-0.00108 to +0.00026) |
| Independent Poisson | 3396 | 2.94023 | 0.9305 | 1641 (1647.5) | -0.00066 (-0.00358 to +0.00187) |
| Dixon-Coles | 3396 | 2.93906 | 0.93035 | 1636 (1643.9) | +0.00053 (-0.00180 to +0.00279) |
| Bivariate Poisson | 3396 | 2.94402 | 0.93071 | 1630 (1679.0) | -0.00428 (-0.00862 to -0.00045) |
| Negative binomial | 3396 | 2.94711 | 0.93098 | 1628 (1609.5) | -0.00702 (-0.01298 to -0.00197) |
| Model average | 3396 | 2.93937 | 0.93039 | 1643 (1645.5) | +0.00028 (-0.00209 to +0.00243) |
| Score families (H) | 3226 | 2.93622 | 0.92995 | 1571 (1565.3) | -0.00026 (-0.00148 to +0.00104) |
| Strength-conditioned families (V52.5) | 3226 | 2.9375 | 0.93006 | 1579 (1565.2) | -0.00011 (-0.00402 to +0.00357) |

## Which two matches

Best pair of the day on the 22 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0754 | 0 of 22 |
| Every league | 0.1182 | 2 of 22 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 27 | 0.1193 | 0.0741 |
| Top 10 | 27 | 0.1106 | 0.063 |
| Top 100 | 27 | 0.0942 | 0.0811 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 20063 | 0.0604 | 0.0542 |
| up to 3 hours apart | 58571 | 0.064 | 0.0634 |
| 3 to 12 hours apart | 30631 | 0.0649 | 0.0645 |
| over 12 hours apart | 45203 | 0.0653 | 0.059 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 428 | 0.4089 | 0.4299 |
| 427 | 0.4482 | 0.4426 |
| 427 | 0.4757 | 0.4496 |
| 427 | 0.51 | 0.5246 |
| 427 | 0.5733 | 0.5808 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 234.8 | 241 | 0.42 | no |
| 1-0 | 307.3 | 329 | 1.31 | no |
| 0-1 | 253.8 | 245 | -0.58 | no |
| 1-1 | 387.8 | 397 | 0.5 | no |
| 2-0 | 245.6 | 222 | -1.58 | no |
| 0-2 | 172.7 | 156 | -1.31 | no |
| 2-1 | 277.3 | 274 | -0.21 | no |
| 1-2 | 232.2 | 196 | -2.47 | no |
| 2-2 | 168.4 | 206 | 2.97 | no |
| 3-0 | 137.4 | 134 | -0.3 | no |
| 0-3 | 82.9 | 85 | 0.24 | no |
| 3-1 | 147.0 | 135 | -1.02 | no |
| 1-3 | 104.6 | 102 | -0.26 | no |
| 3-2 | 85.3 | 108 | 2.49 | no |
| 2-3 | 71.9 | 70 | -0.23 | no |
| 4-0 | 63.0 | 69 | 0.77 | no |
| 0-4 | 33.3 | 37 | 0.66 | no |
| 4-1 | 63.8 | 63 | -0.1 | no |
| 1-4 | 39.1 | 35 | -0.66 | no |
| 5-0 | 25.5 | 21 | -0.9 | no |
| 5-1 | 24.2 | 23 | -0.25 | no |
| any other score | 238.1 | 248 | 0.68 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0265, "concentration": 0.0566, "disagreement": -0.0788}. Walk-forward gain per day +0.00072 (-0.00086 to +0.00222); best daily pair hit 1 of 20 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
