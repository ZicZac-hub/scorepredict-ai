# V53: production against the alternatives, at the live lock

Generated 2026-12-22T09:37:13.499637+00:00. 3319 settled league games over 25 Sydney days (2026-11-27 to 2026-12-21), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3319 | 2.94111 | 0.93034 | 1599 (1631.4) | -0.00120 (-0.00273 to +0.00030) |
| V51 full evidence | 3319 | 2.94155 | 0.93042 | 1605 (1634.8) | -0.00201 (-0.00338 to -0.00085) |
| V52 (production) | 3319 | 2.93947 | 0.93037 | 1605 (1622.3) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3319 | 2.93987 | 0.93039 | 1604 (1627.2) | -0.00053 (-0.00114 to -0.00002) |
| Independent Poisson | 3319 | 2.94002 | 0.93059 | 1602 (1608.4) | -0.00041 (-0.00349 to +0.00224) |
| Dixon-Coles | 3319 | 2.93883 | 0.93045 | 1599 (1604.8) | +0.00083 (-0.00164 to +0.00313) |
| Bivariate Poisson | 3319 | 2.94398 | 0.9308 | 1590 (1639.0) | -0.00441 (-0.00905 to -0.00019) |
| Negative binomial | 3319 | 2.947 | 0.93109 | 1593 (1571.2) | -0.00700 (-0.01319 to -0.00159) |
| Model average | 3319 | 2.93925 | 0.9305 | 1604 (1606.4) | +0.00027 (-0.00220 to +0.00257) |
| Score families (H) | 3149 | 2.93604 | 0.93004 | 1532 (1526.6) | -0.00038 (-0.00163 to +0.00101) |
| Strength-conditioned families (V52.5) | 3149 | 2.93747 | 0.93016 | 1542 (1526.6) | -0.00037 (-0.00423 to +0.00340) |

## Which two matches

Best pair of the day on the 21 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0766 | 0 of 21 |
| Every league | 0.1184 | 2 of 21 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 25 | 0.119 | 0.08 |
| Top 10 | 25 | 0.1103 | 0.068 |
| Top 100 | 25 | 0.0941 | 0.0836 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 19982 | 0.0603 | 0.0541 |
| up to 3 hours apart | 58250 | 0.0639 | 0.0634 |
| 3 to 12 hours apart | 30354 | 0.0649 | 0.0641 |
| over 12 hours apart | 44618 | 0.0652 | 0.0586 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 413 | 0.4086 | 0.4262 |
| 413 | 0.4477 | 0.4431 |
| 413 | 0.4748 | 0.4528 |
| 413 | 0.5091 | 0.523 |
| 413 | 0.5715 | 0.5738 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 228.9 | 235 | 0.42 | no |
| 1-0 | 300.3 | 319 | 1.14 | no |
| 0-1 | 247.8 | 240 | -0.52 | no |
| 1-1 | 379.2 | 385 | 0.32 | no |
| 2-0 | 240.1 | 218 | -1.49 | no |
| 0-2 | 168.3 | 153 | -1.22 | no |
| 2-1 | 271.5 | 268 | -0.22 | no |
| 1-2 | 227.1 | 193 | -2.35 | no |
| 2-2 | 165.0 | 203 | 3.04 | no |
| 3-0 | 134.4 | 133 | -0.12 | no |
| 0-3 | 80.5 | 84 | 0.4 | no |
| 3-1 | 144.1 | 131 | -1.12 | no |
| 1-3 | 102.2 | 102 | -0.02 | no |
| 3-2 | 83.7 | 105 | 2.36 | no |
| 2-3 | 70.5 | 68 | -0.3 | no |
| 4-0 | 61.6 | 68 | 0.83 | no |
| 0-4 | 32.1 | 35 | 0.51 | no |
| 4-1 | 62.5 | 61 | -0.19 | no |
| 1-4 | 38.0 | 34 | -0.66 | no |
| 5-0 | 24.9 | 21 | -0.8 | no |
| 5-1 | 23.7 | 23 | -0.15 | no |
| any other score | 232.6 | 240 | 0.51 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0261, "concentration": 0.0555, "disagreement": -0.0479}. Walk-forward gain per day +0.00048 (-0.00123 to +0.00213); best daily pair hit 1 of 18 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
