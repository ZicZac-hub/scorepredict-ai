# V53: production against the alternatives, at the live lock

Generated 2026-12-30T10:01:04.552242+00:00. 3921 settled league games over 33 Sydney days (2026-11-27 to 2026-12-29), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3921 | 2.93088 | 0.92922 | 1921 (1938.5) | -0.00130 (-0.00274 to +0.00016) |
| V51 full evidence | 3921 | 2.93104 | 0.92928 | 1920 (1941.3) | -0.00146 (-0.00276 to -0.00009) |
| V52 (production) | 3921 | 2.92905 | 0.92924 | 1926 (1925.2) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3921 | 2.92937 | 0.92925 | 1921 (1932.2) | -0.00019 (-0.00080 to +0.00044) |
| Independent Poisson | 3921 | 2.92927 | 0.92942 | 1923 (1911.2) | +0.00033 (-0.00213 to +0.00249) |
| Dixon-Coles | 3921 | 2.92849 | 0.92931 | 1918 (1907.7) | +0.00049 (-0.00139 to +0.00235) |
| Bivariate Poisson | 3921 | 2.93539 | 0.92968 | 1904 (1947.2) | -0.00806 (-0.01895 to -0.00120) |
| Negative binomial | 3921 | 2.93663 | 0.93 | 1903 (1867.6) | -0.00722 (-0.01222 to -0.00254) |
| Model average | 3921 | 2.92903 | 0.92938 | 1922 (1908.5) | +0.00004 (-0.00192 to +0.00187) |
| Score families (H) | 3751 | 2.92583 | 0.92894 | 1853 (1828.3) | -0.00024 (-0.00137 to +0.00092) |
| Strength-conditioned families (V52.5) | 3751 | 2.9271 | 0.92906 | 1860 (1827.0) | -0.00030 (-0.00364 to +0.00280) |

## Which two matches

Best pair of the day on the 24 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0747 | 0 of 24 |
| Every league | 0.1207 | 2 of 24 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 33 | 0.1236 | 0.0606 |
| Top 10 | 33 | 0.1151 | 0.0727 |
| Top 100 | 33 | 0.0986 | 0.0933 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 28694 | 0.0606 | 0.0536 |
| up to 3 hours apart | 67594 | 0.0648 | 0.0645 |
| 3 to 12 hours apart | 34005 | 0.0659 | 0.0666 |
| over 12 hours apart | 52565 | 0.0658 | 0.0614 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 525 | 0.4095 | 0.4324 |
| 525 | 0.4486 | 0.4381 |
| 525 | 0.4767 | 0.461 |
| 524 | 0.5128 | 0.5458 |
| 524 | 0.5861 | 0.6069 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 275.1 | 280 | 0.31 | no |
| 1-0 | 356.4 | 375 | 1.04 | no |
| 0-1 | 294.9 | 291 | -0.24 | no |
| 1-1 | 447.9 | 460 | 0.61 | no |
| 2-0 | 283.8 | 262 | -1.36 | no |
| 0-2 | 200.5 | 183 | -1.28 | no |
| 2-1 | 318.3 | 317 | -0.08 | no |
| 1-2 | 267.4 | 233 | -2.19 | no |
| 2-2 | 193.1 | 231 | 2.8 | no |
| 3-0 | 158.4 | 158 | -0.03 | no |
| 0-3 | 96.3 | 103 | 0.7 | no |
| 3-1 | 168.5 | 152 | -1.31 | no |
| 1-3 | 120.7 | 117 | -0.34 | no |
| 3-2 | 97.6 | 116 | 1.89 | no |
| 2-3 | 82.5 | 84 | 0.16 | no |
| 4-0 | 72.4 | 76 | 0.43 | no |
| 0-4 | 38.7 | 41 | 0.37 | no |
| 4-1 | 73.0 | 69 | -0.47 | no |
| 1-4 | 45.2 | 42 | -0.48 | no |
| 5-0 | 29.2 | 27 | -0.41 | no |
| 5-1 | 27.7 | 26 | -0.32 | no |
| any other score | 273.3 | 278 | 0.3 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0218, "concentration": 0.051, "disagreement": -0.0187}. Walk-forward gain per day +0.00044 (-0.00133 to +0.00211); best daily pair hit 1 of 26 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
