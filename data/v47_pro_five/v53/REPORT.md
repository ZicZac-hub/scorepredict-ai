# V53: production against the alternatives, at the live lock

Generated 2026-12-27T00:08:46.125134+00:00. 3567 settled league games over 30 Sydney days (2026-11-27 to 2026-12-26), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3567 | 2.93469 | 0.92929 | 1737 (1762.8) | -0.00107 (-0.00242 to +0.00026) |
| V51 full evidence | 3567 | 2.93503 | 0.92939 | 1744 (1765.8) | -0.00169 (-0.00294 to -0.00030) |
| V52 (production) | 3567 | 2.93311 | 0.92936 | 1744 (1752.4) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3567 | 2.93345 | 0.92937 | 1742 (1757.8) | -0.00041 (-0.00101 to +0.00022) |
| Independent Poisson | 3567 | 2.93339 | 0.92954 | 1743 (1737.8) | -0.00014 (-0.00270 to +0.00202) |
| Dixon-Coles | 3567 | 2.93263 | 0.92943 | 1736 (1734.4) | +0.00038 (-0.00158 to +0.00241) |
| Bivariate Poisson | 3567 | 2.93953 | 0.92981 | 1730 (1771.7) | -0.00897 (-0.02034 to -0.00110) |
| Negative binomial | 3567 | 2.94073 | 0.93014 | 1725 (1698.5) | -0.00757 (-0.01297 to -0.00282) |
| Model average | 3567 | 2.933 | 0.9295 | 1743 (1736.1) | -0.00011 (-0.00224 to +0.00187) |
| Score families (H) | 3397 | 2.9294 | 0.92898 | 1674 (1655.8) | +0.00008 (-0.00108 to +0.00134) |
| Strength-conditioned families (V52.5) | 3397 | 2.93049 | 0.92907 | 1680 (1655.8) | +0.00039 (-0.00305 to +0.00375) |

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
| same kickoff | 20423 | 0.0609 | 0.0551 |
| up to 3 hours apart | 59894 | 0.0643 | 0.0644 |
| 3 to 12 hours apart | 31274 | 0.0653 | 0.0654 |
| over 12 hours apart | 47254 | 0.066 | 0.0616 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 460 | 0.4099 | 0.4283 |
| 460 | 0.4495 | 0.437 |
| 459 | 0.4781 | 0.4597 |
| 459 | 0.5134 | 0.5447 |
| 459 | 0.582 | 0.6013 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 250.0 | 252 | 0.13 | no |
| 1-0 | 324.4 | 351 | 1.56 | no |
| 0-1 | 268.6 | 265 | -0.23 | no |
| 1-1 | 408.1 | 415 | 0.37 | no |
| 2-0 | 258.1 | 237 | -1.37 | no |
| 0-2 | 182.4 | 162 | -1.56 | no |
| 2-1 | 289.8 | 283 | -0.42 | no |
| 1-2 | 243.4 | 210 | -2.23 | no |
| 2-2 | 175.8 | 215 | 3.04 | no |
| 3-0 | 144.1 | 140 | -0.35 | no |
| 0-3 | 87.5 | 91 | 0.38 | no |
| 3-1 | 153.2 | 139 | -1.18 | no |
| 1-3 | 109.6 | 104 | -0.55 | no |
| 3-2 | 88.7 | 110 | 2.3 | no |
| 2-3 | 75.0 | 74 | -0.11 | no |
| 4-0 | 66.0 | 72 | 0.76 | no |
| 0-4 | 35.1 | 38 | 0.49 | no |
| 4-1 | 66.3 | 65 | -0.16 | no |
| 1-4 | 41.0 | 37 | -0.63 | no |
| 5-0 | 26.7 | 23 | -0.73 | no |
| 5-1 | 25.2 | 23 | -0.44 | no |
| any other score | 248.1 | 261 | 0.86 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0296, "concentration": 0.0589, "disagreement": -0.0381}. Walk-forward gain per day +0.00076 (-0.00118 to +0.00256); best daily pair hit 1 of 23 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
