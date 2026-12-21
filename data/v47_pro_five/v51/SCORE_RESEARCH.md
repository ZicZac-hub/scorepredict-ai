# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3593 (2026-11-19 to 2026-12-20). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3593 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 232.58 | 249 | 1.071 | 1.12 |
| 0-1 | 263.32 | 260 | 0.987 | -0.21 |
| 0-2 | 179.12 | 167 | 0.932 | -0.94 |
| 0-3 | 86.97 | 90 | 1.035 | 0.33 |
| 0-4 | 35.12 | 35 | 0.997 | -0.02 |
| 1-0 | 317.75 | 353 | 1.111 | 2.08 |
| 1-1 | 405.59 | 415 | 1.023 | 0.5 |
| 1-2 | 248.11 | 220 | 0.887 | -1.86 |
| 1-3 | 112.77 | 111 | 0.984 | -0.17 |
| 1-4 | 42.4 | 39 | 0.92 | -0.53 |
| 2-0 | 254.47 | 229 | 0.9 | -1.67 |
| 2-1 | 296.26 | 285 | 0.962 | -0.68 |
| 2-2 | 184.87 | 204 | 1.103 | 1.45 |
| 2-3 | 79.04 | 75 | 0.949 | -0.46 |
| 2-4 | 28.07 | 29 | 1.033 | 0.18 |
| 3-0 | 144.51 | 149 | 1.031 | 0.39 |
| 3-1 | 158.42 | 142 | 0.896 | -1.34 |
| 3-2 | 93.78 | 122 | 1.301 | 2.96 |
| 3-3 | 40.29 | 50 | 1.241 | 1.54 |
| 3-4 | 13.9 | 9 | 0.647 | -1.32 |
| 4-0 | 67.02 | 76 | 1.134 | 1.12 |
| 4-1 | 69.28 | 62 | 0.895 | -0.89 |
| 4-2 | 38.76 | 41 | 1.058 | 0.36 |
| 4-3 | 16.16 | 11 | 0.681 | -1.29 |
| 4-4 | 6.4 | 4 | 0.625 | -0.95 |
| other | 178.04 | 166 | 0.932 | -0.94 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 232.58 | 249 | 1.11 |
| 1 | 581.06 | 613 | 1.45 |
| 2 | 839.19 | 811 | -1.11 |
| 3 | 775.84 | 744 | -1.29 |
| 4 | 558.2 | 568 | 0.45 |
| 5 | 324.87 | 333 | 0.47 |
| 6+ | 281.26 | 275 | -0.39 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 638.17 | 664 | 1.13 |
| draw 2-2+ | 231.95 | 258 | 1.77 |
| home by 1 | 725.35 | 772 | 1.94 |
| home by 2 | 456.78 | 413 | -2.19 |
| home by 3 | 229.56 | 220 | -0.65 |
| home by 4+ | 160.87 | 157 | -0.31 |
| away by 1 | 605.58 | 567 | -1.72 |
| away by 2 | 323.69 | 312 | -0.68 |
| away by 3 | 139.54 | 138 | -0.13 |
| away by 4+ | 81.53 | 92 | 1.17 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 230 | 0.2785 | 0.2174 | -2.07 |
| 0.3–0.4 | 2270 | 0.3494 | 0.3379 | -1.15 |
| 0.4–0.5 | 738 | 0.4384 | 0.4201 | -1.01 |
| 0.5–1.0 | 355 | 0.5952 | 0.5775 | -0.69 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.122 expected, 0.1239 observed
* top 3: 0.3208 expected, 0.3228 observed
* top 5: 0.4815 expected, 0.4793 observed
* top 7: 0.6098 expected, 0.6045 observed
* top 10: 0.7503 expected, 0.7595 observed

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
| market_plain | 812 | 3.11666 | 0.20705 | 0.4298 / 0.4939 | 0.05235 / 0.06671 | 68365 |
| v47_calibrated | 812 | 3.11684 | 0.20694 | 0.4298 / 0.4876 | 0.0524 / 0.06488 | 68365 |
| v49_smoothed_v51_base | 812 | 2.99865 | 0.20685 | 0.4286 / 0.4812 | 0.05317 / 0.06234 | 68365 |
| dixon_coles | 812 | 2.99702 | 0.2068 | 0.4286 / 0.4751 | 0.05326 / 0.05995 | 68365 |
| bivariate_poisson | 812 | 2.99916 | 0.20683 | 0.4236 / 0.4819 | 0.05305 / 0.0608 | 68365 |
| neg_binomial_dc | 812 | 2.9972 | 0.20677 | 0.4273 / 0.4751 | 0.05242 / 0.06042 | 68365 |
| cell_recalibration | 812 | 2.99919 | 0.20714 | 0.4335 / 0.4857 | 0.05288 / 0.06499 | 68365 |
| cell_recalibration_by_total_ml | 812 | 2.99961 | 0.20696 | 0.4409 / 0.4858 | 0.05089 / 0.06613 | 68365 |
| league_total_hierarchical | 812 | 3.01984 | 0.20732 | 0.4323 / 0.4893 | 0.05222 / 0.06403 | 68365 |
| subset_v51_base | 791 | 3.00009 | 0.20798 | 0.426 / 0.4811 | 0.05305 / 0.06219 | 67223 |
| v51_pooled_bugfix | 791 | 3.00094 | 0.20795 | 0.4324 / 0.4858 | 0.05282 / 0.06544 | 67223 |
| history_poisson_only | 791 | 3.04599 | 0.21336 | 0.421 / 0.4898 | 0.04479 / 0.0643 | 67223 |
| elo_only | 791 | 3.04702 | 0.21601 | 0.4286 / 0.4752 | 0.04626 / 0.06061 | 67223 |
| venue_only | 790 | 3.08453 | 0.21555 | 0.4304 / 0.5017 | 0.04519 / 0.06886 | 67223 |
| form_only | 791 | 3.1151 | 0.22186 | 0.4134 / 0.4971 | 0.03862 / 0.06765 | 67223 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.1071 (-0.1955 to -0.0300), 7 days; Bet 1 -0.02 (-0.09 to +0.09), 7 days
* v47_calibrated: log loss -0.1076 (-0.1973 to -0.0311), 7 days; Bet 1 -0.03 (-0.15 to +0.09), 7 days
* dixon_coles: log loss +0.0008 (-0.0031 to +0.0050), 7 days; Bet 1 +0.12 (-0.02 to +0.24), 7 days
* bivariate_poisson: log loss -0.0030 (-0.0101 to +0.0045), 7 days; Bet 1 +0.14 (-0.09 to +0.36), 7 days
* neg_binomial_dc: log loss +0.0007 (-0.0034 to +0.0053), 7 days; Bet 1 +0.13 (-0.09 to +0.33), 7 days
* cell_recalibration: log loss -0.0007 (-0.0038 to +0.0016), 7 days; Bet 1 +0.32 (-0.05 to +0.74), 7 days
* cell_recalibration_by_total_ml: log loss -0.0026 (-0.0079 to +0.0016), 7 days; Bet 1 -0.39 (-1.24 to +0.18), 7 days
* league_total_hierarchical: log loss -0.0281 (-0.0481 to -0.0130), 7 days; Bet 1 -0.15 (-0.77 to +0.44), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0015 (-0.0042 to +0.0011), 7 days; Bet 1 +0.11 (-0.04 to +0.25), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0446 (-0.0947 to -0.0007), 7 days; Bet 1 +0.12 (-1.16 to +1.71), 7 days
* elo_only (games with V51 evidence only): log loss -0.0487 (-0.0962 to -0.0074), 7 days; Bet 1 +0.70 (-0.70 to +2.35), 7 days
* venue_only (games with V51 evidence only): log loss -0.0801 (-0.1359 to -0.0315), 7 days; Bet 1 -0.05 (-1.57 to +1.55), 7 days
* form_only (games with V51 evidence only): log loss -0.1212 (-0.1762 to -0.0699), 7 days; Bet 1 -0.71 (-2.47 to +1.65), 7 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3059 | 3.03114 | 0.20092 | 0.4796 / 0.4977 | 0.06772 / 0.0696 | 255186 |
| v47_calibrated | 3059 | 3.03203 | 0.20094 | 0.4796 / 0.4909 | 0.0679 / 0.06721 | 255186 |
| v49_smoothed_v51_base | 3059 | 2.95217 | 0.201 | 0.4747 / 0.4828 | 0.06732 / 0.06412 | 255186 |
| dixon_coles | 3059 | 2.94996 | 0.20109 | 0.4734 / 0.4753 | 0.06667 / 0.06131 | 255186 |
| bivariate_poisson | 3059 | 2.95353 | 0.20088 | 0.4734 / 0.4826 | 0.06519 / 0.06243 | 255186 |
| neg_binomial_dc | 3059 | 2.95014 | 0.20107 | 0.4714 / 0.4746 | 0.0671 / 0.06155 | 255186 |
| cell_recalibration | 3059 | 2.95485 | 0.2011 | 0.4727 / 0.4911 | 0.06411 / 0.06628 | 255186 |
| cell_recalibration_by_total_ml | 3059 | 2.95625 | 0.20115 | 0.4776 / 0.4906 | 0.06358 / 0.06787 | 255186 |
| league_total_hierarchical | 3059 | 2.96153 | 0.20108 | 0.4756 / 0.4976 | 0.06461 / 0.06803 | 255186 |
| subset_v51_base | 2114 | 2.96193 | 0.20241 | 0.4716 / 0.4798 | 0.06345 / 0.06247 | 142797 |
| v51_pooled_bugfix | 2114 | 2.96208 | 0.20232 | 0.4735 / 0.4825 | 0.06319 / 0.06406 | 142797 |
| history_poisson_only | 2043 | 3.01525 | 0.21146 | 0.4449 / 0.4893 | 0.05545 / 0.06455 | 138631 |
| elo_only | 2043 | 3.01864 | 0.21509 | 0.4479 / 0.4714 | 0.05315 / 0.06056 | 138631 |
| venue_only | 2042 | 3.04492 | 0.21279 | 0.4574 / 0.5015 | 0.05206 / 0.06915 | 138631 |
| form_only | 2043 | 3.08601 | 0.21959 | 0.4327 / 0.5008 | 0.04969 / 0.06878 | 138631 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0762 (-0.1193 to -0.0365), 24 days; Bet 1 +0.10 (-0.01 to +0.22), 24 days
* v47_calibrated: log loss -0.0772 (-0.1202 to -0.0373), 24 days; Bet 1 +0.11 (-0.01 to +0.24), 24 days
* dixon_coles: log loss +0.0018 (-0.0010 to +0.0044), 24 days; Bet 1 -0.05 (-0.20 to +0.08), 24 days
* bivariate_poisson: log loss -0.0025 (-0.0063 to +0.0012), 24 days; Bet 1 -0.12 (-0.34 to +0.07), 24 days
* neg_binomial_dc: log loss +0.0019 (-0.0009 to +0.0046), 24 days; Bet 1 -0.07 (-0.28 to +0.13), 24 days
* cell_recalibration: log loss -0.0019 (-0.0066 to +0.0026), 24 days; Bet 1 -0.02 (-0.32 to +0.28), 24 days
* cell_recalibration_by_total_ml: log loss -0.0042 (-0.0084 to +0.0000), 24 days; Bet 1 -0.16 (-0.50 to +0.14), 24 days
* league_total_hierarchical: log loss -0.0123 (-0.0217 to -0.0039), 24 days; Bet 1 -0.13 (-0.48 to +0.22), 24 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0017 (-0.0053 to +0.0014), 24 days; Bet 1 +0.13 (-0.10 to +0.39), 24 days
* history_poisson_only (games with V51 evidence only): log loss -0.0705 (-0.1026 to -0.0412), 24 days; Bet 1 +0.72 (-0.44 to +2.06), 12 days
* elo_only (games with V51 evidence only): log loss -0.0738 (-0.1071 to -0.0451), 24 days; Bet 1 +0.48 (-0.79 to +1.94), 12 days
* venue_only (games with V51 evidence only): log loss -0.0967 (-0.1339 to -0.0653), 24 days; Bet 1 +0.37 (-0.80 to +1.63), 12 days
* form_only (games with V51 evidence only): log loss -0.1597 (-0.2063 to -0.1189), 24 days; Bet 1 -0.61 (-1.87 to +0.95), 12 days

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
| top5_joint (live) | final | 11710 | 639 | 0.05457 | 0.06454 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 11710 | 632 | 0.05397 | 0.06449 | -0.06 (-0.19 to +0.05), 7 days |
| uncertainty_adjusted | final | 11710 | 631 | 0.05389 | 0.06421 | -0.02 (-0.38 to +0.37), 7 days |
| diversified (cap 2) | final | 11710 | 615 | 0.05252 | 0.06056 | -0.06 (-0.57 to +0.43), 7 days |
| diversified (cap 3) | final | 11710 | 648 | 0.05534 | 0.06419 | +0.08 (-0.13 to +0.28), 7 days |
| winning_margin_first | final | 11710 | 639 | 0.05457 | 0.06215 | +0.25 (-0.28 to +0.72), 7 days |
| model_consensus | final | 11710 | 641 | 0.05474 | 0.0644 | +0.08 (-0.08 to +0.21), 7 days |
| robust_max_min | final | 11710 | 630 | 0.0538 | 0.0637 | +0.00 (-0.49 to +0.53), 7 days |
| top5_joint (live) | all | 59909 | 3916 | 0.06537 | 0.06375 | +0.00 (+0.00 to +0.00), 32 days |
| calibrated_ranking (V47 grid) | all | 59909 | 3937 | 0.06572 | 0.06367 | -0.00 (-0.14 to +0.14), 32 days |
| uncertainty_adjusted | all | 59909 | 3883 | 0.06481 | 0.06333 | -0.05 (-0.26 to +0.16), 32 days |
| diversified (cap 2) | all | 59909 | 3703 | 0.06181 | 0.05972 | -0.42 (-0.79 to -0.07), 32 days |
| diversified (cap 3) | all | 59909 | 3937 | 0.06572 | 0.06334 | -0.04 (-0.18 to +0.10), 32 days |
| winning_margin_first | all | 59909 | 3767 | 0.06288 | 0.0614 | -0.19 (-0.50 to +0.13), 32 days |
| model_consensus | all | 59909 | 3882 | 0.0648 | 0.06358 | -0.08 (-0.23 to +0.05), 32 days |
| robust_max_min | all | 59909 | 3812 | 0.06363 | 0.0628 | -0.14 (-0.42 to +0.13), 32 days |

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
| ranks 11-100 | 2846 | 0.09382 | 0.08857 | +0.48 (-1.71 to +2.69), 32 days |
| rank 101+ | 223645 | 0.06798 | 0.06325 | +0.60 (-0.47 to +1.72), 31 days |

