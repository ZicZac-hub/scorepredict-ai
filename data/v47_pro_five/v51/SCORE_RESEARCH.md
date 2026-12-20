# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3562 (2026-11-19 to 2026-12-20). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3562 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 230.55 | 245 | 1.063 | 0.99 |
| 0-1 | 261.01 | 257 | 0.985 | -0.26 |
| 0-2 | 177.55 | 164 | 0.924 | -1.05 |
| 0-3 | 86.22 | 89 | 1.032 | 0.31 |
| 0-4 | 34.83 | 35 | 1.005 | 0.03 |
| 1-0 | 315.02 | 353 | 1.121 | 2.25 |
| 1-1 | 402.04 | 413 | 1.027 | 0.58 |
| 1-2 | 245.96 | 218 | 0.886 | -1.85 |
| 1-3 | 111.81 | 109 | 0.975 | -0.27 |
| 1-4 | 42.05 | 38 | 0.904 | -0.63 |
| 2-0 | 252.28 | 226 | 0.896 | -1.73 |
| 2-1 | 293.67 | 283 | 0.964 | -0.65 |
| 2-2 | 183.27 | 204 | 1.113 | 1.57 |
| 2-3 | 78.38 | 74 | 0.944 | -0.5 |
| 2-4 | 27.84 | 29 | 1.042 | 0.22 |
| 3-0 | 143.27 | 147 | 1.026 | 0.32 |
| 3-1 | 157.03 | 141 | 0.898 | -1.31 |
| 3-2 | 92.96 | 119 | 1.28 | 2.74 |
| 3-3 | 39.95 | 50 | 1.252 | 1.6 |
| 3-4 | 13.79 | 9 | 0.653 | -1.29 |
| 4-0 | 66.46 | 75 | 1.128 | 1.07 |
| 4-1 | 68.68 | 62 | 0.903 | -0.82 |
| 4-2 | 38.42 | 41 | 1.067 | 0.42 |
| 4-3 | 16.02 | 11 | 0.687 | -1.26 |
| 4-4 | 6.35 | 4 | 0.63 | -0.93 |
| other | 176.6 | 166 | 0.94 | -0.83 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 230.55 | 245 | 0.98 |
| 1 | 576.03 | 610 | 1.55 |
| 2 | 831.87 | 803 | -1.14 |
| 3 | 769.12 | 737 | -1.31 |
| 4 | 553.4 | 564 | 0.49 |
| 5 | 322.1 | 328 | 0.34 |
| 6+ | 278.92 | 275 | -0.24 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 632.59 | 658 | 1.11 |
| draw 2-2+ | 229.95 | 258 | 1.91 |
| home by 1 | 719.07 | 767 | 2.0 |
| home by 2 | 452.81 | 409 | -2.2 |
| home by 3 | 227.57 | 218 | -0.66 |
| home by 4+ | 159.55 | 156 | -0.29 |
| away by 1 | 600.34 | 561 | -1.76 |
| away by 2 | 320.89 | 307 | -0.81 |
| away by 3 | 138.35 | 136 | -0.2 |
| away by 4+ | 80.87 | 92 | 1.25 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 229 | 0.2785 | 0.214 | -2.18 |
| 0.3–0.4 | 2251 | 0.3494 | 0.3372 | -1.21 |
| 0.4–0.5 | 728 | 0.4384 | 0.4203 | -0.98 |
| 0.5–1.0 | 354 | 0.5953 | 0.5763 | -0.74 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.122 expected, 0.1244 observed
* top 3: 0.3208 expected, 0.3234 observed
* top 5: 0.4815 expected, 0.4795 observed
* top 7: 0.6098 expected, 0.6044 observed
* top 10: 0.7503 expected, 0.7591 observed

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
| subset_v51_base | 2232 | 2.93747 | 0.19871 | 0.4901 / 0.4833 | 0.07234 / 0.06478 | 185348 |
| v51_pooled_bugfix | 2232 | 2.93839 | 0.19858 | 0.4919 / 0.4895 | 0.07224 / 0.0665 | 185348 |
| history_poisson_only | 1252 | 2.99597 | 0.21026 | 0.4601 / 0.489 | 0.06548 / 0.06479 | 71408 |
| elo_only | 1252 | 3.0007 | 0.21451 | 0.4609 / 0.469 | 0.05963 / 0.06052 | 71408 |
| venue_only | 1252 | 3.02002 | 0.21107 | 0.4736 / 0.5014 | 0.05849 / 0.06942 | 71408 |
| form_only | 1252 | 3.06824 | 0.21818 | 0.4441 / 0.5032 | 0.06008 / 0.06987 | 71408 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0635 (-0.1125 to -0.0213), 17 days; Bet 1 +0.15 (-0.00 to +0.30), 17 days
* v47_calibrated: log loss -0.0646 (-0.1139 to -0.0225), 17 days; Bet 1 +0.16 (+0.00 to +0.34), 17 days
* dixon_coles: log loss +0.0022 (-0.0014 to +0.0054), 17 days; Bet 1 -0.11 (-0.31 to +0.04), 17 days
* bivariate_poisson: log loss -0.0023 (-0.0070 to +0.0022), 17 days; Bet 1 -0.23 (-0.51 to +0.01), 17 days
* neg_binomial_dc: log loss +0.0024 (-0.0011 to +0.0056), 17 days; Bet 1 -0.15 (-0.42 to +0.10), 17 days
* cell_recalibration: log loss -0.0024 (-0.0089 to +0.0038), 17 days; Bet 1 -0.17 (-0.51 to +0.22), 17 days
* cell_recalibration_by_total_ml: log loss -0.0049 (-0.0104 to +0.0006), 17 days; Bet 1 -0.06 (-0.38 to +0.23), 17 days
* league_total_hierarchical: log loss -0.0058 (-0.0143 to +0.0022), 17 days; Bet 1 -0.12 (-0.55 to +0.33), 17 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0020 (-0.0060 to +0.0012), 17 days; Bet 1 +0.12 (-0.09 to +0.36), 17 days
* history_poisson_only (games with V51 evidence only): log loss -0.0813 (-0.1218 to -0.0429), 17 days; Bet 1 -0.73 (-0.73 to -0.73), 1 days
* elo_only (games with V51 evidence only): log loss -0.0841 (-0.1257 to -0.0462), 17 days; Bet 1 -1.47 (-1.47 to -1.47), 1 days
* venue_only (games with V51 evidence only): log loss -0.1036 (-0.1512 to -0.0612), 17 days; Bet 1 -1.51 (-1.51 to -1.51), 1 days
* form_only (games with V51 evidence only): log loss -0.1762 (-0.2328 to -0.1231), 17 days; Bet 1 -0.54 (-0.54 to -0.54), 1 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 781 | 3.12657 | 0.20723 | 0.4289 / 0.494 | 0.05398 / 0.06669 | 59320 |
| v47_calibrated | 781 | 3.12672 | 0.20711 | 0.4289 / 0.4877 | 0.05405 / 0.06481 | 59320 |
| v49_smoothed_v51_base | 781 | 3.00427 | 0.20702 | 0.4277 / 0.4812 | 0.05492 / 0.06228 | 59320 |
| dixon_coles | 781 | 3.00296 | 0.20696 | 0.4277 / 0.4751 | 0.05475 / 0.05989 | 59320 |
| bivariate_poisson | 781 | 3.00504 | 0.207 | 0.4225 / 0.4819 | 0.0547 / 0.06073 | 59320 |
| neg_binomial_dc | 781 | 3.00319 | 0.20693 | 0.4264 / 0.4752 | 0.05388 / 0.06036 | 59320 |
| cell_recalibration | 781 | 3.00478 | 0.20723 | 0.4341 / 0.4858 | 0.05469 / 0.06496 | 59320 |
| cell_recalibration_by_total_ml | 781 | 3.00509 | 0.20711 | 0.4379 / 0.4858 | 0.05244 / 0.06607 | 59320 |
| league_total_hierarchical | 781 | 3.02609 | 0.20753 | 0.4302 / 0.4897 | 0.05288 / 0.06416 | 59320 |
| subset_v51_base | 779 | 3.00457 | 0.20696 | 0.4275 / 0.4812 | 0.05516 / 0.06218 | 58988 |
| v51_pooled_bugfix | 779 | 3.00616 | 0.20697 | 0.4326 / 0.4856 | 0.05396 / 0.06512 | 58988 |
| history_poisson_only | 760 | 3.05247 | 0.21304 | 0.4197 / 0.4898 | 0.04503 / 0.0641 | 58208 |
| elo_only | 760 | 3.05556 | 0.21623 | 0.4237 / 0.4751 | 0.04901 / 0.06047 | 58208 |
| venue_only | 759 | 3.09077 | 0.21516 | 0.4308 / 0.5015 | 0.04403 / 0.06854 | 58208 |
| form_only | 760 | 3.12496 | 0.22209 | 0.4118 / 0.4977 | 0.03735 / 0.06775 | 58208 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.1085 (-0.1964 to -0.0314), 7 days; Bet 1 -0.02 (-0.11 to +0.09), 7 days
* v47_calibrated: log loss -0.1090 (-0.1973 to -0.0311), 7 days; Bet 1 -0.03 (-0.16 to +0.09), 7 days
* dixon_coles: log loss +0.0007 (-0.0032 to +0.0049), 7 days; Bet 1 +0.11 (-0.03 to +0.24), 7 days
* bivariate_poisson: log loss -0.0030 (-0.0101 to +0.0045), 7 days; Bet 1 +0.14 (-0.09 to +0.36), 7 days
* neg_binomial_dc: log loss +0.0006 (-0.0035 to +0.0052), 7 days; Bet 1 +0.12 (-0.10 to +0.33), 7 days
* cell_recalibration: log loss -0.0007 (-0.0038 to +0.0016), 7 days; Bet 1 +0.32 (-0.06 to +0.74), 7 days
* cell_recalibration_by_total_ml: log loss -0.0025 (-0.0078 to +0.0018), 7 days; Bet 1 -0.40 (-1.25 to +0.18), 7 days
* league_total_hierarchical: log loss -0.0282 (-0.0483 to -0.0132), 7 days; Bet 1 -0.18 (-0.79 to +0.42), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0009 (-0.0034 to +0.0015), 7 days; Bet 1 +0.09 (-0.10 to +0.29), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0446 (-0.0949 to -0.0007), 7 days; Bet 1 -1.29 (-1.29 to -1.29), 1 days
* elo_only (games with V51 evidence only): log loss -0.0495 (-0.0965 to -0.0084), 7 days; Bet 1 -0.82 (-0.82 to -0.82), 1 days
* venue_only (games with V51 evidence only): log loss -0.0803 (-0.1361 to -0.0317), 7 days; Bet 1 -1.35 (-1.35 to -1.35), 1 days
* form_only (games with V51 evidence only): log loss -0.1222 (-0.1767 to -0.0713), 7 days; Bet 1 -1.93 (-1.93 to -1.93), 1 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3028 | 3.03282 | 0.20091 | 0.4799 / 0.4978 | 0.06868 / 0.0697 | 246141 |
| v47_calibrated | 3028 | 3.03371 | 0.20092 | 0.4799 / 0.4909 | 0.06886 / 0.06728 | 246141 |
| v49_smoothed_v51_base | 3028 | 2.95314 | 0.20098 | 0.4749 / 0.4828 | 0.06827 / 0.06417 | 246141 |
| dixon_coles | 3028 | 2.95101 | 0.20107 | 0.4736 / 0.4754 | 0.06752 / 0.06134 | 246141 |
| bivariate_poisson | 3028 | 2.95457 | 0.20086 | 0.4736 / 0.4826 | 0.06603 / 0.06247 | 246141 |
| neg_binomial_dc | 3028 | 2.9512 | 0.20106 | 0.4716 / 0.4746 | 0.06799 / 0.06158 | 246141 |
| cell_recalibration | 3028 | 2.95584 | 0.20106 | 0.4732 / 0.4912 | 0.06496 / 0.06632 | 246141 |
| cell_recalibration_by_total_ml | 3028 | 2.95722 | 0.20113 | 0.4772 / 0.4907 | 0.06443 / 0.06792 | 246141 |
| league_total_hierarchical | 3028 | 2.96254 | 0.20107 | 0.4756 / 0.4978 | 0.06522 / 0.06821 | 246141 |
| subset_v51_base | 3011 | 2.95483 | 0.20085 | 0.4739 / 0.4828 | 0.0682 / 0.06415 | 244336 |
| v51_pooled_bugfix | 3011 | 2.95592 | 0.20075 | 0.4766 / 0.4885 | 0.06783 / 0.06617 | 244336 |
| history_poisson_only | 2012 | 3.01731 | 0.21131 | 0.4448 / 0.4893 | 0.0563 / 0.06448 | 129616 |
| elo_only | 2012 | 3.02142 | 0.21516 | 0.4468 / 0.4713 | 0.05486 / 0.0605 | 129616 |
| venue_only | 2011 | 3.04672 | 0.21261 | 0.4575 / 0.5015 | 0.052 / 0.06903 | 129616 |
| form_only | 2012 | 3.08967 | 0.21966 | 0.4319 / 0.5011 | 0.04987 / 0.06892 | 129616 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0766 (-0.1199 to -0.0369), 24 days; Bet 1 +0.10 (-0.01 to +0.22), 24 days
* v47_calibrated: log loss -0.0776 (-0.1206 to -0.0375), 24 days; Bet 1 +0.11 (-0.02 to +0.24), 24 days
* dixon_coles: log loss +0.0018 (-0.0010 to +0.0044), 24 days; Bet 1 -0.05 (-0.20 to +0.07), 24 days
* bivariate_poisson: log loss -0.0025 (-0.0063 to +0.0012), 24 days; Bet 1 -0.12 (-0.35 to +0.07), 24 days
* neg_binomial_dc: log loss +0.0019 (-0.0009 to +0.0045), 24 days; Bet 1 -0.07 (-0.28 to +0.13), 24 days
* cell_recalibration: log loss -0.0019 (-0.0066 to +0.0027), 24 days; Bet 1 -0.02 (-0.32 to +0.28), 24 days
* cell_recalibration_by_total_ml: log loss -0.0042 (-0.0083 to +0.0001), 24 days; Bet 1 -0.16 (-0.50 to +0.14), 24 days
* league_total_hierarchical: log loss -0.0124 (-0.0217 to -0.0039), 24 days; Bet 1 -0.13 (-0.49 to +0.22), 24 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0017 (-0.0045 to +0.0007), 24 days; Bet 1 +0.11 (-0.05 to +0.29), 24 days
* history_poisson_only (games with V51 evidence only): log loss -0.0706 (-0.1027 to -0.0414), 24 days; Bet 1 -1.01 (-1.29 to -0.73), 2 days
* elo_only (games with V51 evidence only): log loss -0.0740 (-0.1072 to -0.0453), 24 days; Bet 1 -1.15 (-1.47 to -0.82), 2 days
* venue_only (games with V51 evidence only): log loss -0.0968 (-0.1341 to -0.0654), 24 days; Bet 1 -1.43 (-1.51 to -1.35), 2 days
* form_only (games with V51 evidence only): log loss -0.1604 (-0.2069 to -0.1199), 24 days; Bet 1 -1.23 (-1.93 to -0.54), 2 days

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
| top5_joint (live) | final | 11710 | 663 | 0.05662 | 0.06447 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 11710 | 659 | 0.05628 | 0.06442 | -0.05 (-0.16 to +0.05), 7 days |
| uncertainty_adjusted | final | 11710 | 658 | 0.05619 | 0.06414 | -0.00 (-0.37 to +0.39), 7 days |
| diversified (cap 2) | final | 11710 | 631 | 0.05389 | 0.06049 | -0.11 (-0.59 to +0.38), 7 days |
| diversified (cap 3) | final | 11710 | 667 | 0.05696 | 0.06413 | +0.05 (-0.15 to +0.26), 7 days |
| winning_margin_first | final | 11710 | 669 | 0.05713 | 0.06211 | +0.28 (-0.24 to +0.74), 7 days |
| model_consensus | final | 11710 | 664 | 0.0567 | 0.06433 | +0.07 (-0.08 to +0.21), 7 days |
| robust_max_min | final | 11710 | 664 | 0.0567 | 0.06363 | +0.06 (-0.46 to +0.57), 7 days |
| top5_joint (live) | all | 59909 | 3940 | 0.06577 | 0.06373 | +0.00 (+0.00 to +0.00), 32 days |
| calibrated_ranking (V47 grid) | all | 59909 | 3964 | 0.06617 | 0.06365 | +0.00 (-0.13 to +0.14), 32 days |
| uncertainty_adjusted | all | 59909 | 3910 | 0.06527 | 0.06332 | -0.05 (-0.26 to +0.16), 32 days |
| diversified (cap 2) | all | 59909 | 3719 | 0.06208 | 0.0597 | -0.43 (-0.80 to -0.09), 32 days |
| diversified (cap 3) | all | 59909 | 3956 | 0.06603 | 0.06333 | -0.04 (-0.19 to +0.10), 32 days |
| winning_margin_first | all | 59909 | 3797 | 0.06338 | 0.06139 | -0.18 (-0.49 to +0.14), 32 days |
| model_consensus | all | 59909 | 3905 | 0.06518 | 0.06356 | -0.08 (-0.23 to +0.05), 32 days |
| robust_max_min | all | 59909 | 3846 | 0.0642 | 0.06279 | -0.13 (-0.41 to +0.14), 32 days |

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
| world_reliability | all | 32 | 0 | 3 / 3.483 | 7 / 6.237 | 0.1088 | +0.040 (-0.080 to +0.200), 25 days |
| world_reliability | final | 7 | 0 | 0 / 0.798 | 0 / 1.426 | 0.114 | +0.000 (+0.000 to +0.000), 5 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 32 | 0.125 | 0.1114 | +1.36 (-8.31 to +13.81), 32 days |
| ranks 2-10 | 288 | 0.125 | 0.10246 | +2.25 (-2.58 to +7.52), 32 days |
| ranks 11-100 | 2846 | 0.09417 | 0.08851 | +0.52 (-1.66 to +2.73), 32 days |
| rank 101+ | 216300 | 0.06909 | 0.06324 | +0.61 (-0.45 to +1.73), 31 days |

