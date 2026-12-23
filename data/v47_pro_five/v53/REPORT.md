# V53: production against the alternatives, at the live lock

Generated 2026-12-23T09:10:19.978506+00:00. 3361 settled league games over 26 Sydney days (2026-11-27 to 2026-12-22), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3361 | 2.94315 | 0.93043 | 1617 (1652.3) | -0.00106 (-0.00252 to +0.00039) |
| V51 full evidence | 3361 | 2.94362 | 0.9305 | 1623 (1655.7) | -0.00200 (-0.00337 to -0.00083) |
| V52 (production) | 3361 | 2.94155 | 0.93046 | 1623 (1643.1) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3361 | 2.94195 | 0.93048 | 1622 (1648.0) | -0.00053 (-0.00117 to -0.00001) |
| Independent Poisson | 3361 | 2.94213 | 0.93067 | 1622 (1629.1) | -0.00048 (-0.00335 to +0.00203) |
| Dixon-Coles | 3361 | 2.94095 | 0.93053 | 1617 (1625.4) | +0.00075 (-0.00163 to +0.00309) |
| Bivariate Poisson | 3361 | 2.94593 | 0.93087 | 1609 (1659.9) | -0.00399 (-0.00866 to +0.00010) |
| Negative binomial | 3361 | 2.94897 | 0.93115 | 1612 (1591.4) | -0.00666 (-0.01300 to -0.00149) |
| Model average | 3361 | 2.94129 | 0.93057 | 1624 (1627.0) | +0.00041 (-0.00202 to +0.00263) |
| Score families (H) | 3191 | 2.93824 | 0.93013 | 1550 (1547.3) | -0.00025 (-0.00150 to +0.00106) |
| Strength-conditioned families (V52.5) | 3191 | 2.93943 | 0.93022 | 1557 (1547.3) | +0.00028 (-0.00382 to +0.00406) |

## Which two matches

Best pair of the day on the 22 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0754 | 0 of 22 |
| Every league | 0.1184 | 2 of 22 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 26 | 0.119 | 0.0769 |
| Top 10 | 26 | 0.1102 | 0.0692 |
| Top 100 | 26 | 0.0939 | 0.085 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 20008 | 0.0603 | 0.0543 |
| up to 3 hours apart | 58448 | 0.064 | 0.0634 |
| 3 to 12 hours apart | 30525 | 0.0649 | 0.0642 |
| over 12 hours apart | 44862 | 0.0653 | 0.0587 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 421 | 0.4086 | 0.4252 |
| 421 | 0.4479 | 0.4418 |
| 420 | 0.4753 | 0.45 |
| 420 | 0.5094 | 0.5238 |
| 420 | 0.5717 | 0.5762 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 231.8 | 237 | 0.36 | no |
| 1-0 | 303.9 | 326 | 1.33 | no |
| 0-1 | 250.9 | 243 | -0.52 | no |
| 1-1 | 383.7 | 390 | 0.34 | no |
| 2-0 | 243.0 | 219 | -1.61 | no |
| 0-2 | 170.7 | 155 | -1.24 | no |
| 2-1 | 274.7 | 271 | -0.23 | no |
| 1-2 | 229.9 | 194 | -2.46 | no |
| 2-2 | 167.0 | 204 | 2.94 | no |
| 3-0 | 135.9 | 133 | -0.26 | no |
| 0-3 | 82.0 | 85 | 0.34 | no |
| 3-1 | 145.7 | 134 | -0.99 | no |
| 1-3 | 103.6 | 102 | -0.16 | no |
| 3-2 | 84.6 | 106 | 2.35 | no |
| 2-3 | 71.3 | 69 | -0.28 | no |
| 4-0 | 62.3 | 68 | 0.74 | no |
| 0-4 | 32.9 | 36 | 0.55 | no |
| 4-1 | 63.1 | 63 | -0.02 | no |
| 1-4 | 38.7 | 35 | -0.6 | no |
| 5-0 | 25.2 | 21 | -0.84 | no |
| 5-1 | 24.0 | 23 | -0.2 | no |
| any other score | 236.1 | 247 | 0.74 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0277, "concentration": 0.0567, "disagreement": -0.0748}. Walk-forward gain per day +0.00070 (-0.00100 to +0.00225); best daily pair hit 1 of 19 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
