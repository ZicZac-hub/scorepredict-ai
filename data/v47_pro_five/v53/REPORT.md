# V53: production against the alternatives, at the live lock

Generated 2026-12-26T19:16:39.178494+00:00. 3566 settled league games over 30 Sydney days (2026-11-27 to 2026-12-26), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3566 | 2.93492 | 0.92931 | 1736 (1762.3) | -0.00109 (-0.00244 to +0.00025) |
| V51 full evidence | 3566 | 2.93526 | 0.92941 | 1743 (1765.3) | -0.00172 (-0.00297 to -0.00031) |
| V52 (production) | 3566 | 2.93332 | 0.92939 | 1743 (1751.8) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3566 | 2.93367 | 0.92939 | 1741 (1757.3) | -0.00041 (-0.00101 to +0.00021) |
| Independent Poisson | 3566 | 2.93361 | 0.92956 | 1742 (1737.3) | -0.00014 (-0.00270 to +0.00202) |
| Dixon-Coles | 3566 | 2.93283 | 0.92945 | 1735 (1733.9) | +0.00040 (-0.00156 to +0.00244) |
| Bivariate Poisson | 3566 | 2.93975 | 0.92983 | 1729 (1771.1) | -0.00898 (-0.02036 to -0.00111) |
| Negative binomial | 3566 | 2.94094 | 0.93016 | 1724 (1697.9) | -0.00756 (-0.01297 to -0.00282) |
| Model average | 3566 | 2.93321 | 0.92952 | 1742 (1735.6) | -0.00010 (-0.00224 to +0.00188) |
| Score families (H) | 3396 | 2.92963 | 0.929 | 1673 (1655.3) | +0.00007 (-0.00108 to +0.00132) |
| Strength-conditioned families (V52.5) | 3396 | 2.93072 | 0.92909 | 1679 (1655.3) | +0.00038 (-0.00306 to +0.00372) |

## Which two matches

Best pair of the day on the 22 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0754 | 0 of 22 |
| Every league | 0.1183 | 2 of 22 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 30 | 0.1223 | 0.0667 |
| Top 10 | 30 | 0.1136 | 0.0767 |
| Top 100 | 30 | 0.0968 | 0.09 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 20410 | 0.0609 | 0.0551 |
| up to 3 hours apart | 59874 | 0.0643 | 0.0644 |
| 3 to 12 hours apart | 31269 | 0.0653 | 0.0654 |
| over 12 hours apart | 47226 | 0.066 | 0.0614 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 460 | 0.4099 | 0.4283 |
| 459 | 0.4495 | 0.4379 |
| 459 | 0.478 | 0.4597 |
| 459 | 0.5133 | 0.5425 |
| 459 | 0.582 | 0.6013 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 249.9 | 252 | 0.14 | no |
| 1-0 | 324.3 | 351 | 1.57 | no |
| 0-1 | 268.5 | 264 | -0.29 | no |
| 1-1 | 407.9 | 415 | 0.37 | no |
| 2-0 | 258.1 | 237 | -1.37 | no |
| 0-2 | 182.3 | 162 | -1.56 | no |
| 2-1 | 289.8 | 283 | -0.42 | no |
| 1-2 | 243.4 | 210 | -2.22 | no |
| 2-2 | 175.8 | 215 | 3.04 | no |
| 3-0 | 144.0 | 140 | -0.35 | no |
| 0-3 | 87.5 | 91 | 0.39 | no |
| 3-1 | 153.2 | 139 | -1.18 | no |
| 1-3 | 109.6 | 104 | -0.55 | no |
| 3-2 | 88.6 | 110 | 2.3 | no |
| 2-3 | 74.9 | 74 | -0.11 | no |
| 4-0 | 66.0 | 72 | 0.76 | no |
| 0-4 | 35.1 | 38 | 0.49 | no |
| 4-1 | 66.3 | 65 | -0.16 | no |
| 1-4 | 41.0 | 37 | -0.63 | no |
| 5-0 | 26.7 | 23 | -0.73 | no |
| 5-1 | 25.2 | 23 | -0.44 | no |
| any other score | 248.1 | 261 | 0.86 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0294, "concentration": 0.0588, "disagreement": -0.044}. Walk-forward gain per day +0.00076 (-0.00117 to +0.00257); best daily pair hit 1 of 23 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
