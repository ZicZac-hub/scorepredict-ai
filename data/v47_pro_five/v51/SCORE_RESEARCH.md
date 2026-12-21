# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3610 (2026-11-19 to 2026-12-20). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3610 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 233.97 | 250 | 1.069 | 1.09 |
| 0-1 | 264.55 | 262 | 0.99 | -0.16 |
| 0-2 | 179.78 | 167 | 0.929 | -0.99 |
| 0-3 | 87.22 | 90 | 1.032 | 0.3 |
| 0-4 | 35.19 | 35 | 0.995 | -0.03 |
| 1-0 | 319.53 | 353 | 1.105 | 1.97 |
| 1-1 | 407.51 | 418 | 1.026 | 0.55 |
| 1-2 | 249.03 | 221 | 0.887 | -1.85 |
| 1-3 | 113.1 | 111 | 0.981 | -0.2 |
| 1-4 | 42.5 | 39 | 0.918 | -0.54 |
| 2-0 | 255.9 | 230 | 0.899 | -1.69 |
| 2-1 | 297.65 | 291 | 0.978 | -0.4 |
| 2-2 | 185.59 | 205 | 1.105 | 1.47 |
| 2-3 | 79.29 | 75 | 0.946 | -0.49 |
| 2-4 | 28.14 | 29 | 1.031 | 0.16 |
| 3-0 | 145.36 | 149 | 1.025 | 0.31 |
| 3-1 | 159.21 | 142 | 0.892 | -1.4 |
| 3-2 | 94.17 | 122 | 1.296 | 2.91 |
| 3-3 | 40.43 | 50 | 1.237 | 1.51 |
| 3-4 | 13.94 | 10 | 0.717 | -1.06 |
| 4-0 | 67.48 | 76 | 1.126 | 1.06 |
| 4-1 | 69.68 | 62 | 0.89 | -0.93 |
| 4-2 | 38.94 | 41 | 1.053 | 0.33 |
| 4-3 | 16.22 | 11 | 0.678 | -1.3 |
| 4-4 | 6.43 | 4 | 0.622 | -0.96 |
| other | 179.16 | 167 | 0.932 | -0.95 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 233.97 | 250 | 1.08 |
| 1 | 584.07 | 615 | 1.4 |
| 2 | 843.2 | 815 | -1.11 |
| 3 | 779.26 | 751 | -1.14 |
| 4 | 560.58 | 569 | 0.39 |
| 5 | 326.27 | 333 | 0.39 |
| 6+ | 282.65 | 277 | -0.35 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 641.48 | 668 | 1.15 |
| draw 2-2+ | 232.83 | 259 | 1.77 |
| home by 1 | 728.98 | 778 | 2.03 |
| home by 2 | 459.2 | 414 | -2.26 |
| home by 3 | 230.9 | 220 | -0.74 |
| home by 4+ | 162.2 | 158 | -0.34 |
| away by 1 | 608.03 | 571 | -1.65 |
| away by 2 | 324.76 | 312 | -0.74 |
| away by 3 | 139.91 | 138 | -0.16 |
| away by 4+ | 81.7 | 92 | 1.15 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 234 | 0.2784 | 0.2137 | -2.21 |
| 0.3–0.4 | 2278 | 0.3493 | 0.3367 | -1.27 |
| 0.4–0.5 | 741 | 0.4385 | 0.4197 | -1.03 |
| 0.5–1.0 | 357 | 0.5961 | 0.577 | -0.74 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.122 expected, 0.1238 observed
* top 3: 0.3209 expected, 0.323 observed
* top 5: 0.4817 expected, 0.4792 observed
* top 7: 0.6099 expected, 0.6053 observed
* top 10: 0.7504 expected, 0.7601 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2247 | 3.00023 | 0.19871 | 0.4976 / 0.4991 | 0.07335 / 0.07065 | 186821 |
| v47_calibrated | 2247 | 3.00138 | 0.19877 | 0.4976 / 0.492 | 0.07357 / 0.06806 | 186821 |
| v49_smoothed_v51_base | 2247 | 2.93537 | 0.19888 | 0.4913 / 0.4834 | 0.0725 / 0.06477 | 186821 |
| dixon_coles | 2247 | 2.93296 | 0.19902 | 0.4895 / 0.4754 | 0.07158 / 0.0618 | 186821 |
| bivariate_poisson | 2247 | 2.93704 | 0.19873 | 0.4913 / 0.4828 | 0.06963 / 0.06302 | 186821 |
| neg_binomial_dc | 2247 | 2.93313 | 0.19901 | 0.4873 / 0.4744 | 0.07247 / 0.06197 | 186821 |
| cell_recalibration | 2247 | 2.93883 | 0.19892 | 0.4869 / 0.4931 | 0.06822 / 0.06676 | 186821 |
| cell_recalibration_by_total_ml | 2247 | 2.94058 | 0.19905 | 0.4909 / 0.4924 | 0.06823 / 0.06851 | 186821 |
| league_total_hierarchical | 2247 | 2.94046 | 0.19883 | 0.4913 / 0.5007 | 0.06914 / 0.06949 | 186821 |
| subset_v51_base | 1323 | 2.93911 | 0.19908 | 0.4989 / 0.4791 | 0.07271 / 0.06271 | 75574 |
| v51_pooled_bugfix | 1323 | 2.93885 | 0.19896 | 0.4981 / 0.4805 | 0.07242 / 0.06283 | 75574 |
| history_poisson_only | 1252 | 2.99583 | 0.21026 | 0.4601 / 0.4889 | 0.06548 / 0.06478 | 71408 |
| elo_only | 1252 | 3.0007 | 0.21451 | 0.4601 / 0.469 | 0.05963 / 0.06052 | 71408 |
| venue_only | 1252 | 3.01992 | 0.21105 | 0.4744 / 0.5014 | 0.05852 / 0.06942 | 71408 |
| form_only | 1252 | 3.06764 | 0.21815 | 0.4449 / 0.503 | 0.06012 / 0.06984 | 71408 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0635 (-0.1125 to -0.0213), 17 days; Bet 1 +0.15 (-0.00 to +0.30), 17 days
* v47_calibrated: log loss -0.0646 (-0.1139 to -0.0225), 17 days; Bet 1 +0.16 (+0.00 to +0.34), 17 days
* dixon_coles: log loss +0.0022 (-0.0014 to +0.0054), 17 days; Bet 1 -0.11 (-0.31 to +0.04), 17 days
* bivariate_poisson: log loss -0.0023 (-0.0070 to +0.0022), 17 days; Bet 1 -0.23 (-0.51 to +0.01), 17 days
* neg_binomial_dc: log loss +0.0024 (-0.0011 to +0.0056), 17 days; Bet 1 -0.15 (-0.42 to +0.10), 17 days
* cell_recalibration: log loss -0.0024 (-0.0089 to +0.0038), 17 days; Bet 1 -0.17 (-0.51 to +0.22), 17 days
* cell_recalibration_by_total_ml: log loss -0.0049 (-0.0104 to +0.0006), 17 days; Bet 1 -0.06 (-0.38 to +0.23), 17 days
* league_total_hierarchical: log loss -0.0058 (-0.0143 to +0.0022), 17 days; Bet 1 -0.12 (-0.55 to +0.33), 17 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0018 (-0.0067 to +0.0026), 17 days; Bet 1 +0.14 (-0.17 to +0.49), 17 days
* history_poisson_only (games with V51 evidence only): log loss -0.0811 (-0.1218 to -0.0427), 17 days; Bet 1 +1.56 (-0.28 to +3.39), 5 days
* elo_only (games with V51 evidence only): log loss -0.0841 (-0.1257 to -0.0462), 17 days; Bet 1 +0.17 (-1.77 to +2.74), 5 days
* venue_only (games with V51 evidence only): log loss -0.1035 (-0.1512 to -0.0609), 17 days; Bet 1 +0.96 (-0.73 to +2.79), 5 days
* form_only (games with V51 evidence only): log loss -0.1756 (-0.2328 to -0.1221), 17 days; Bet 1 -0.46 (-1.89 to +1.00), 5 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 829 | 3.13715 | 0.20724 | 0.4306 / 0.4946 | 0.05171 / 0.06695 | 70282 |
| v47_calibrated | 829 | 3.13752 | 0.20714 | 0.4306 / 0.4883 | 0.05176 / 0.06508 | 70282 |
| v49_smoothed_v51_base | 829 | 2.99872 | 0.20705 | 0.4294 / 0.4819 | 0.05269 / 0.06253 | 70282 |
| dixon_coles | 829 | 2.99627 | 0.20698 | 0.4294 / 0.4757 | 0.05272 / 0.06013 | 70282 |
| bivariate_poisson | 829 | 2.99817 | 0.20706 | 0.4246 / 0.4826 | 0.05255 / 0.06099 | 70282 |
| neg_binomial_dc | 829 | 2.9965 | 0.20695 | 0.4282 / 0.4758 | 0.05205 / 0.06061 | 70282 |
| cell_recalibration | 829 | 2.99957 | 0.20731 | 0.4343 / 0.4864 | 0.05242 / 0.06522 | 70282 |
| cell_recalibration_by_total_ml | 829 | 2.99994 | 0.20711 | 0.4427 / 0.4865 | 0.05024 / 0.06638 | 70282 |
| league_total_hierarchical | 829 | 3.02042 | 0.20752 | 0.4355 / 0.49 | 0.05192 / 0.06408 | 70282 |
| subset_v51_base | 807 | 3.0013 | 0.20832 | 0.4263 / 0.4818 | 0.05256 / 0.06239 | 69134 |
| v51_pooled_bugfix | 807 | 3.00208 | 0.20826 | 0.4325 / 0.4864 | 0.05235 / 0.06564 | 69134 |
| history_poisson_only | 807 | 3.04474 | 0.21338 | 0.4238 / 0.4906 | 0.04506 / 0.06435 | 69134 |
| elo_only | 807 | 3.04563 | 0.2159 | 0.43 / 0.4759 | 0.0464 / 0.06079 | 69134 |
| venue_only | 805 | 3.0854 | 0.21553 | 0.4323 / 0.5023 | 0.04579 / 0.06875 | 68813 |
| form_only | 807 | 3.11553 | 0.22204 | 0.4164 / 0.4981 | 0.03881 / 0.06759 | 69134 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.1137 (-0.2004 to -0.0314), 7 days; Bet 1 -0.02 (-0.10 to +0.09), 7 days
* v47_calibrated: log loss -0.1143 (-0.2015 to -0.0311), 7 days; Bet 1 -0.03 (-0.15 to +0.09), 7 days
* dixon_coles: log loss +0.0010 (-0.0030 to +0.0053), 7 days; Bet 1 +0.12 (-0.02 to +0.24), 7 days
* bivariate_poisson: log loss -0.0027 (-0.0100 to +0.0049), 7 days; Bet 1 +0.14 (-0.09 to +0.36), 7 days
* neg_binomial_dc: log loss +0.0010 (-0.0034 to +0.0055), 7 days; Bet 1 +0.13 (-0.09 to +0.33), 7 days
* cell_recalibration: log loss -0.0008 (-0.0039 to +0.0015), 7 days; Bet 1 +0.33 (-0.05 to +0.74), 7 days
* cell_recalibration_by_total_ml: log loss -0.0027 (-0.0080 to +0.0014), 7 days; Bet 1 -0.40 (-1.25 to +0.18), 7 days
* league_total_hierarchical: log loss -0.0282 (-0.0483 to -0.0132), 7 days; Bet 1 -0.15 (-0.77 to +0.44), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0015 (-0.0041 to +0.0011), 7 days; Bet 1 +0.11 (-0.04 to +0.25), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0439 (-0.0945 to +0.0005), 7 days; Bet 1 +0.13 (-1.15 to +1.72), 7 days
* elo_only (games with V51 evidence only): log loss -0.0480 (-0.0959 to -0.0065), 7 days; Bet 1 +0.71 (-0.68 to +2.35), 7 days
* venue_only (games with V51 evidence only): log loss -0.0799 (-0.1359 to -0.0313), 7 days; Bet 1 +0.09 (-1.68 to +1.90), 6 days
* form_only (games with V51 evidence only): log loss -0.1212 (-0.1762 to -0.0699), 7 days; Bet 1 -0.70 (-2.45 to +1.67), 7 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3076 | 3.03713 | 0.20101 | 0.4795 / 0.4979 | 0.06743 / 0.06964 | 257103 |
| v47_calibrated | 3076 | 3.03807 | 0.20102 | 0.4795 / 0.491 | 0.06761 / 0.06725 | 257103 |
| v49_smoothed_v51_base | 3076 | 2.95244 | 0.20108 | 0.4746 / 0.483 | 0.06709 / 0.06416 | 257103 |
| dixon_coles | 3076 | 2.95002 | 0.20117 | 0.4733 / 0.4755 | 0.06642 / 0.06135 | 257103 |
| bivariate_poisson | 3076 | 2.95351 | 0.20098 | 0.4733 / 0.4828 | 0.06496 / 0.06247 | 257103 |
| neg_binomial_dc | 3076 | 2.95021 | 0.20115 | 0.4714 / 0.4748 | 0.06689 / 0.0616 | 257103 |
| cell_recalibration | 3076 | 2.9552 | 0.20118 | 0.4727 / 0.4913 | 0.0639 / 0.06634 | 257103 |
| cell_recalibration_by_total_ml | 3076 | 2.95658 | 0.20122 | 0.4779 / 0.4908 | 0.06331 / 0.06793 | 257103 |
| league_total_hierarchical | 3076 | 2.96201 | 0.20117 | 0.4763 / 0.4978 | 0.06443 / 0.06801 | 257103 |
| subset_v51_base | 2130 | 2.96267 | 0.20258 | 0.4714 / 0.4801 | 0.06309 / 0.06256 | 144708 |
| v51_pooled_bugfix | 2130 | 2.9628 | 0.20248 | 0.4732 / 0.4828 | 0.06283 / 0.06417 | 144708 |
| history_poisson_only | 2059 | 3.015 | 0.21148 | 0.4458 / 0.4896 | 0.05544 / 0.06457 | 140542 |
| elo_only | 2059 | 3.01831 | 0.21506 | 0.4483 / 0.4717 | 0.05312 / 0.06065 | 140542 |
| venue_only | 2057 | 3.04555 | 0.21281 | 0.4579 / 0.5017 | 0.05227 / 0.06909 | 140221 |
| form_only | 2059 | 3.08641 | 0.21968 | 0.4337 / 0.5011 | 0.04964 / 0.06873 | 140542 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0782 (-0.1221 to -0.0377), 24 days; Bet 1 +0.10 (-0.01 to +0.22), 24 days
* v47_calibrated: log loss -0.0791 (-0.1228 to -0.0387), 24 days; Bet 1 +0.11 (-0.01 to +0.24), 24 days
* dixon_coles: log loss +0.0019 (-0.0009 to +0.0045), 24 days; Bet 1 -0.05 (-0.20 to +0.08), 24 days
* bivariate_poisson: log loss -0.0024 (-0.0063 to +0.0013), 24 days; Bet 1 -0.12 (-0.34 to +0.07), 24 days
* neg_binomial_dc: log loss +0.0020 (-0.0008 to +0.0046), 24 days; Bet 1 -0.07 (-0.28 to +0.13), 24 days
* cell_recalibration: log loss -0.0020 (-0.0067 to +0.0026), 24 days; Bet 1 -0.02 (-0.32 to +0.28), 24 days
* cell_recalibration_by_total_ml: log loss -0.0043 (-0.0084 to -0.0000), 24 days; Bet 1 -0.16 (-0.50 to +0.14), 24 days
* league_total_hierarchical: log loss -0.0124 (-0.0217 to -0.0039), 24 days; Bet 1 -0.13 (-0.48 to +0.22), 24 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0017 (-0.0053 to +0.0014), 24 days; Bet 1 +0.13 (-0.10 to +0.39), 24 days
* history_poisson_only (games with V51 evidence only): log loss -0.0703 (-0.1025 to -0.0410), 24 days; Bet 1 +0.73 (-0.42 to +2.06), 12 days
* elo_only (games with V51 evidence only): log loss -0.0735 (-0.1069 to -0.0448), 24 days; Bet 1 +0.49 (-0.78 to +1.94), 12 days
* venue_only (games with V51 evidence only): log loss -0.0966 (-0.1338 to -0.0652), 24 days; Bet 1 +0.49 (-0.81 to +1.78), 11 days
* form_only (games with V51 evidence only): log loss -0.1597 (-0.2063 to -0.1188), 24 days; Bet 1 -0.60 (-1.86 to +0.95), 12 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 48199 | 3277 | 0.06799 | 0.06355 | +0.00 (+0.00 to +0.00), 25 days |
| calibrated_ranking (V47 grid) | development | 48199 | 3305 | 0.06857 | 0.06347 | +0.02 (-0.15 to +0.18), 25 days |
| uncertainty_adjusted | development | 48199 | 3252 | 0.06747 | 0.06312 | -0.06 (-0.32 to +0.19), 25 days |
| diversified (cap 2) | development | 48199 | 3088 | 0.06407 | 0.05951 | -0.52 (-0.97 to -0.12), 25 days |
| diversified (cap 3) | development | 48199 | 3289 | 0.06824 | 0.06313 | -0.07 (-0.24 to +0.09), 25 days |
| winning_margin_first | development | 48199 | 3128 | 0.0649 | 0.06122 | -0.31 (-0.68 to +0.06), 25 days |
| model_consensus | development | 48199 | 3241 | 0.06724 | 0.06338 | -0.12 (-0.32 to +0.04), 25 days |
| robust_max_min | development | 48199 | 3182 | 0.06602 | 0.06259 | -0.18 (-0.51 to +0.13), 25 days |
| top5_joint (live) | final | 11710 | 657 | 0.05611 | 0.06455 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 11710 | 650 | 0.05551 | 0.0645 | -0.06 (-0.19 to +0.05), 7 days |
| uncertainty_adjusted | final | 11710 | 641 | 0.05474 | 0.06422 | -0.07 (-0.42 to +0.34), 7 days |
| diversified (cap 2) | final | 11710 | 625 | 0.05337 | 0.06057 | -0.11 (-0.59 to +0.38), 7 days |
| diversified (cap 3) | final | 11710 | 659 | 0.05628 | 0.0642 | +0.04 (-0.16 to +0.26), 7 days |
| winning_margin_first | final | 11710 | 654 | 0.05585 | 0.06216 | +0.23 (-0.30 to +0.70), 7 days |
| model_consensus | final | 11710 | 651 | 0.05559 | 0.06441 | +0.03 (-0.15 to +0.20), 7 days |
| robust_max_min | final | 11710 | 647 | 0.05525 | 0.06372 | -0.00 (-0.50 to +0.53), 7 days |
| top5_joint (live) | all | 59909 | 3934 | 0.06567 | 0.06375 | +0.00 (+0.00 to +0.00), 32 days |
| calibrated_ranking (V47 grid) | all | 59909 | 3955 | 0.06602 | 0.06367 | -0.00 (-0.14 to +0.14), 32 days |
| uncertainty_adjusted | all | 59909 | 3893 | 0.06498 | 0.06333 | -0.06 (-0.27 to +0.15), 32 days |
| diversified (cap 2) | all | 59909 | 3713 | 0.06198 | 0.05972 | -0.43 (-0.80 to -0.09), 32 days |
| diversified (cap 3) | all | 59909 | 3948 | 0.0659 | 0.06334 | -0.04 (-0.19 to +0.09), 32 days |
| winning_margin_first | all | 59909 | 3782 | 0.06313 | 0.0614 | -0.19 (-0.50 to +0.13), 32 days |
| model_consensus | all | 59909 | 3892 | 0.06497 | 0.06358 | -0.09 (-0.24 to +0.04), 32 days |
| robust_max_min | all | 59909 | 3829 | 0.06391 | 0.06281 | -0.14 (-0.42 to +0.12), 32 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 25 | 7 | 1 / 1.759 | 4 / 3.165 | 0.0704 | +0.000 (+0.000 to +0.000), 25 days |
| big_v49_rule | final | 5 | 2 | 0 / 0.351 | 0 / 0.633 | 0.0701 | +0.000 (+0.000 to +0.000), 5 days |
| big_no_20_rule | all | 25 | 7 | 0 / 1.823 | 4 / 3.277 | 0.0729 | -0.040 (-0.120 to +0.000), 25 days |
| big_no_20_rule | final | 5 | 2 | 0 / 0.383 | 0 / 0.684 | 0.0765 | +0.000 (+0.000 to +0.000), 5 days |
| world_v49_rule | all | 32 | 0 | 4 / 3.565 | 9 / 6.392 | 0.1114 | +0.080 (-0.080 to +0.240), 25 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.828 | 2 / 1.479 | 0.1183 | +0.000 (+0.000 to +0.000), 5 days |
| world_no_20_rule | all | 32 | 0 | 4 / 3.592 | 8 / 6.43 | 0.1123 | +0.080 (-0.080 to +0.240), 25 days |
| world_no_20_rule | final | 7 | 0 | 1 / 0.841 | 2 / 1.488 | 0.1201 | +0.200 (+0.000 to +0.600), 5 days |
| world_8_books | all | 28 | 4 | 2 / 2.532 | 4 / 4.548 | 0.0904 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 4 | 3 | 0 / 0.374 | 1 / 0.664 | 0.0935 | +0.000 (+0.000 to +0.000), 2 days |
| world_reliability | all | 32 | 0 | 3 / 3.483 | 7 / 6.241 | 0.1089 | +0.040 (-0.080 to +0.200), 25 days |
| world_reliability | final | 7 | 0 | 0 / 0.799 | 0 / 1.43 | 0.1141 | +0.000 (+0.000 to +0.000), 5 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 32 | 0.125 | 0.1114 | +1.36 (-8.31 to +13.81), 32 days |
| ranks 2-10 | 288 | 0.12153 | 0.10251 | +1.90 (-2.89 to +7.22), 32 days |
| ranks 11-100 | 2846 | 0.09382 | 0.08858 | +0.48 (-1.71 to +2.69), 32 days |
| rank 101+ | 225436 | 0.06774 | 0.06329 | +0.60 (-0.47 to +1.72), 31 days |

