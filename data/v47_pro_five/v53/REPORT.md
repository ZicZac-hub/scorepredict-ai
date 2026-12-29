# V53: production against the alternatives, at the live lock

Generated 2026-12-29T00:11:05.679194+00:00. 3842 settled league games over 32 Sydney days (2026-11-27 to 2026-12-28), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3842 | 2.93066 | 0.92917 | 1878 (1900.2) | -0.00109 (-0.00248 to +0.00038) |
| V51 full evidence | 3842 | 2.93101 | 0.92925 | 1879 (1903.1) | -0.00159 (-0.00302 to -0.00013) |
| V52 (production) | 3842 | 2.92897 | 0.92921 | 1885 (1887.3) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3842 | 2.92934 | 0.92922 | 1880 (1894.1) | -0.00031 (-0.00095 to +0.00033) |
| Independent Poisson | 3842 | 2.92945 | 0.92942 | 1885 (1873.4) | -0.00015 (-0.00260 to +0.00203) |
| Dixon-Coles | 3842 | 2.92847 | 0.92927 | 1876 (1869.9) | +0.00039 (-0.00150 to +0.00220) |
| Bivariate Poisson | 3842 | 2.93561 | 0.92965 | 1865 (1908.9) | -0.00870 (-0.01957 to -0.00147) |
| Negative binomial | 3842 | 2.93683 | 0.93 | 1858 (1830.8) | -0.00773 (-0.01293 to -0.00319) |
| Model average | 3842 | 2.92907 | 0.92935 | 1881 (1870.9) | -0.00020 (-0.00221 to +0.00168) |
| Score families (H) | 3672 | 2.92563 | 0.92889 | 1814 (1790.5) | -0.00019 (-0.00137 to +0.00097) |
| Strength-conditioned families (V52.5) | 3672 | 2.92683 | 0.929 | 1821 (1789.4) | -0.00016 (-0.00353 to +0.00293) |

## Which two matches

Best pair of the day on the 24 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0747 | 0 of 24 |
| Every league | 0.1205 | 2 of 24 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 32 | 0.1237 | 0.0625 |
| Top 10 | 32 | 0.1152 | 0.075 |
| Top 100 | 32 | 0.0987 | 0.0919 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 27619 | 0.0608 | 0.0538 |
| up to 3 hours apart | 67095 | 0.0647 | 0.0646 |
| 3 to 12 hours apart | 33480 | 0.0659 | 0.0659 |
| over 12 hours apart | 52243 | 0.0658 | 0.0621 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 511 | 0.4099 | 0.4227 |
| 511 | 0.449 | 0.4442 |
| 510 | 0.4773 | 0.4686 |
| 510 | 0.5133 | 0.5353 |
| 510 | 0.5864 | 0.6059 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 269.8 | 276 | 0.4 | no |
| 1-0 | 349.2 | 372 | 1.29 | no |
| 0-1 | 289.2 | 280 | -0.57 | no |
| 1-1 | 438.9 | 451 | 0.62 | no |
| 2-0 | 278.1 | 255 | -1.45 | no |
| 0-2 | 196.6 | 180 | -1.23 | no |
| 2-1 | 311.8 | 308 | -0.22 | no |
| 1-2 | 261.9 | 227 | -2.25 | no |
| 2-2 | 189.0 | 229 | 2.99 | no |
| 3-0 | 155.2 | 154 | -0.1 | no |
| 0-3 | 94.5 | 99 | 0.47 | no |
| 3-1 | 165.0 | 149 | -1.28 | no |
| 1-3 | 118.2 | 114 | -0.39 | no |
| 3-2 | 95.5 | 115 | 2.03 | no |
| 2-3 | 80.8 | 81 | 0.03 | no |
| 4-0 | 71.0 | 74 | 0.36 | no |
| 0-4 | 38.0 | 41 | 0.49 | no |
| 4-1 | 71.5 | 68 | -0.42 | no |
| 1-4 | 44.3 | 42 | -0.35 | no |
| 5-0 | 28.7 | 27 | -0.31 | no |
| 5-1 | 27.1 | 26 | -0.22 | no |
| any other score | 267.7 | 274 | 0.4 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0222, "concentration": 0.0518, "disagreement": -0.0269}. Walk-forward gain per day +0.00049 (-0.00133 to +0.00229); best daily pair hit 1 of 25 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
