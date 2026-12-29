# V53: production against the alternatives, at the live lock

Generated 2026-12-29T21:39:29.432862+00:00. 3921 settled league games over 33 Sydney days (2026-11-27 to 2026-12-29), each scored by numbers fitted on earlier, already public results. Historical replay: research only, not a record of issued picks.

## Score models

Gain is the daily mean log score against production on the same games; a method is better only if its whole range is above zero.

| Method | Games | Log loss | Brier | Top five hits (expected) | Gain per day (95%) |
| --- | --- | --- | --- | --- | --- |
| Market, smoothed | 3921 | 2.93088 | 0.92922 | 1921 (1938.5) | -0.00130 (-0.00274 to +0.00015) |
| V51 full evidence | 3921 | 2.93109 | 0.92929 | 1920 (1941.1) | -0.00160 (-0.00290 to -0.00023) |
| V52 (production) | 3921 | 2.92906 | 0.92924 | 1926 (1924.9) | +0.00000 (+0.00000 to +0.00000) |
| V52 without goal lines | 3921 | 2.92939 | 0.92926 | 1921 (1932.1) | -0.00026 (-0.00089 to +0.00038) |
| Independent Poisson | 3921 | 2.92932 | 0.92943 | 1924 (1911.1) | +0.00017 (-0.00230 to +0.00232) |
| Dixon-Coles | 3921 | 2.92849 | 0.92931 | 1918 (1907.7) | +0.00049 (-0.00141 to +0.00236) |
| Bivariate Poisson | 3921 | 2.93546 | 0.92969 | 1905 (1947.0) | -0.00828 (-0.01887 to -0.00150) |
| Negative binomial | 3921 | 2.93669 | 0.93001 | 1901 (1867.4) | -0.00738 (-0.01242 to -0.00269) |
| Model average | 3921 | 2.92906 | 0.92938 | 1922 (1908.4) | -0.00005 (-0.00200 to +0.00175) |
| Score families (H) | 3751 | 2.92583 | 0.92894 | 1853 (1828.1) | -0.00023 (-0.00137 to +0.00092) |
| Strength-conditioned families (V52.5) | 3751 | 2.92709 | 0.92906 | 1861 (1826.8) | -0.00033 (-0.00363 to +0.00274) |

## Which two matches

Best pair of the day on the 24 days both pools had one.

| Pool | Mean estimated chance | Hits |
| --- | --- | --- |
| Major leagues only (official rule) | 0.0747 | 0 of 24 |
| Every league | 0.1205 | 2 of 24 |

| Pairs per day, by rank | Days | Predicted | Observed |
| --- | --- | --- | --- |
| Top 1 | 33 | 0.1235 | 0.0606 |
| Top 10 | 33 | 0.115 | 0.0727 |
| Top 100 | 33 | 0.0985 | 0.0924 |

| Kickoff gap | Pairs | Predicted | Observed |
| --- | --- | --- | --- |
| same kickoff | 28710 | 0.0606 | 0.0537 |
| up to 3 hours apart | 67554 | 0.0648 | 0.0644 |
| 3 to 12 hours apart | 33968 | 0.0658 | 0.0664 |
| over 12 hours apart | 52690 | 0.0658 | 0.0617 |

Pairs of one day share matches, so these rows are far from independent.

## Are concentrated matches overconfident?

| Games | Predicted top five | Observed |
| --- | --- | --- |
| 525 | 0.4094 | 0.4305 |
| 525 | 0.4485 | 0.44 |
| 525 | 0.4766 | 0.461 |
| 524 | 0.5128 | 0.5458 |
| 524 | 0.5861 | 0.6069 |

## Single scores

| Score | Expected | Observed | z | Off after correction |
| --- | --- | --- | --- | --- |
| 0-0 | 275.0 | 280 | 0.31 | no |
| 1-0 | 356.2 | 375 | 1.05 | no |
| 0-1 | 294.8 | 291 | -0.23 | no |
| 1-1 | 447.8 | 460 | 0.61 | no |
| 2-0 | 283.8 | 262 | -1.36 | no |
| 0-2 | 200.5 | 183 | -1.28 | no |
| 2-1 | 318.3 | 317 | -0.08 | no |
| 1-2 | 267.4 | 233 | -2.19 | no |
| 2-2 | 193.1 | 231 | 2.8 | no |
| 3-0 | 158.4 | 158 | -0.03 | no |
| 0-3 | 96.3 | 103 | 0.69 | no |
| 3-1 | 168.5 | 152 | -1.31 | no |
| 1-3 | 120.7 | 117 | -0.34 | no |
| 3-2 | 97.6 | 116 | 1.89 | no |
| 2-3 | 82.6 | 84 | 0.16 | no |
| 4-0 | 72.4 | 76 | 0.43 | no |
| 0-4 | 38.8 | 41 | 0.37 | no |
| 4-1 | 73.0 | 69 | -0.47 | no |
| 1-4 | 45.2 | 42 | -0.49 | no |
| 5-0 | 29.2 | 27 | -0.41 | no |
| 5-1 | 27.7 | 26 | -0.32 | no |
| any other score | 273.4 | 278 | 0.29 | no |

## Reliability model (shadow arm M)

Weights {"constant": -0.0214, "concentration": 0.051, "disagreement": -0.0208}. Walk-forward gain per day +0.00046 (-0.00133 to +0.00213); best daily pair hit 1 of 26 days against 1 for production. Shadow only.

## Combining the bookmakers

3017 games.

| Method | Log loss | Gain per day (95%) |
| --- | --- | --- |
| freshness weighted | 2.95624 | -0.01860 (-0.02533 to -0.01161) |
| listed median | 2.94589 | -0.00367 (-0.00717 to +0.00077) |
| margin weighted | 2.94032 | -0.00290 (-0.00618 to +0.00073) |
| median zero fill | 2.94041 | +0.00000 (+0.00000 to +0.00000) |
| tail model | 2.94046 | -0.00004 (-0.00173 to +0.00175) |
