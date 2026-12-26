# V53: production against the alternatives, at the live lock

Generated 2026-12-26T00:42:49.122220+00:00. 3495 settled league games over 29 Sydney days (2026-11-27 to 2026-12-25), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3495 | 2.94035 | 0.92995 | 1691 (1724.8) | -0.00103 (-0.00244 to +0.00032) |
| V51 full evidence | 3495 | 2.94069 | 0.93003 | 1698 (1727.9) | -0.00164 (-0.00295 to -0.00023) |
| V52 (production) | 3495 | 2.93879 | 0.93 | 1697 (1714.8) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3495 | 2.93915 | 0.93001 | 1695 (1720.0) | -0.00044 (-0.00106 to +0.00019) |
| Independent Poisson | 3495 | 2.93914 | 0.93016 | 1696 (1700.3) | -0.00020 (-0.00285 to +0.00205) |
| Dixon-Coles | 3495 | 2.93838 | 0.93007 | 1689 (1697.0) | +0.00025 (-0.00182 to +0.00228) |
| Bivariate Poisson | 3495 | 2.94546 | 0.93045 | 1685 (1733.7) | -0.00947 (-0.02147 to -0.00143) |
| Negative binomial | 3495 | 2.94639 | 0.93077 | 1679 (1661.7) | -0.00755 (-0.01333 to -0.00259) |
| Model average | 3495 | 2.93871 | 0.93014 | 1695 (1698.7) | -0.00018 (-0.00238 to +0.00191) |
| Score families (H) | 3325 | 2.93538 | 0.92965 | 1628 (1618.3) | -0.00006 (-0.00131 to +0.00124) |
| Strength-conditioned families (V52.5) | 3325 | 2.93654 | 0.92974 | 1634 (1618.4) | +0.00019 (-0.00356 to +0.00376) |

## Which two matches

Best pair of the day on the 22 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0754 | 0 of 22 |
| Every league | 0.1183 | 2 of 22 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 29 | 0.1213 | 0.069 |
| Top 10 | 29 | 0.1125 | 0.069 |
| Top 100 | 29 | 0.0958 | 0.0841 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 20176 | 0.0606 | 0.0547 |
| up to 3 hours apart | 59194 | 0.0642 | 0.0638 |
| 3 to 12 hours apart | 31055 | 0.0653 | 0.0655 |
| over 12 hours apart | 46122 | 0.0657 | 0.0601 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 446 | 0.4097 | 0.4305 |
| 446 | 0.4491 | 0.4439 |
| 446 | 0.4774 | 0.4484 |
| 445 | 0.5125 | 0.5348 |
| 445 | 0.5792 | 0.591 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 244.1 | 245 | 0.06 | no |
| 1-0 | 317.0 | 342 | 1.48 | no |
| 0-1 | 263.1 | 258 | -0.33 | no |
| 1-1 | 399.9 | 408 | 0.43 | no |
| 2-0 | 252.3 | 230 | -1.47 | no |
| 0-2 | 178.8 | 160 | -1.45 | no |
| 2-1 | 284.2 | 277 | -0.45 | no |
| 1-2 | 238.9 | 204 | -2.35 | no |
| 2-2 | 172.7 | 211 | 2.99 | no |
| 3-0 | 140.8 | 138 | -0.25 | no |
| 0-3 | 85.8 | 88 | 0.24 | no |
| 3-1 | 150.3 | 137 | -1.11 | no |
| 1-3 | 107.6 | 103 | -0.45 | no |
| 3-2 | 87.1 | 110 | 2.49 | no |
| 2-3 | 73.7 | 74 | 0.04 | no |
| 4-0 | 64.5 | 71 | 0.83 | no |
| 0-4 | 34.4 | 38 | 0.62 | no |
| 4-1 | 65.1 | 63 | -0.26 | no |
| 1-4 | 40.2 | 37 | -0.51 | no |
| 5-0 | 26.1 | 22 | -0.82 | no |
| 5-1 | 24.7 | 23 | -0.35 | no |
| any other score | 243.7 | 256 | 0.83 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0291, "concentration": 0.0523, "disagreement": -0.066}. Walk-forward gain per day +0.00036 (-0.00154 to +0.00207); best daily pair hit 1 of 22 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
