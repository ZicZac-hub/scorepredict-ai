# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 2659 (2026-11-19 to 2026-12-11). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

2659 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 174.31 | 198 | 1.136 | 1.87 |
| 0-1 | 195.51 | 208 | 1.064 | 0.93 |
| 0-2 | 131.69 | 123 | 0.934 | -0.78 |
| 0-3 | 63.44 | 62 | 0.977 | -0.19 |
| 0-4 | 25.47 | 19 | 0.746 | -1.3 |
| 1-0 | 238.01 | 263 | 1.105 | 1.71 |
| 1-1 | 300.65 | 310 | 1.031 | 0.57 |
| 1-2 | 182.35 | 160 | 0.877 | -1.72 |
| 1-3 | 82.31 | 79 | 0.96 | -0.37 |
| 1-4 | 30.79 | 25 | 0.812 | -1.05 |
| 2-0 | 190.11 | 161 | 0.847 | -2.21 |
| 2-1 | 219.06 | 217 | 0.991 | -0.15 |
| 2-2 | 135.65 | 142 | 1.047 | 0.56 |
| 2-3 | 57.6 | 50 | 0.868 | -1.01 |
| 2-4 | 20.36 | 23 | 1.13 | 0.59 |
| 3-0 | 107.82 | 109 | 1.011 | 0.12 |
| 3-1 | 117.0 | 113 | 0.966 | -0.38 |
| 3-2 | 68.68 | 90 | 1.31 | 2.61 |
| 3-3 | 29.23 | 31 | 1.061 | 0.33 |
| 3-4 | 10.08 | 6 | 0.595 | -1.29 |
| 4-0 | 50.02 | 55 | 1.1 | 0.72 |
| 4-1 | 51.09 | 46 | 0.9 | -0.72 |
| 4-2 | 28.27 | 31 | 1.097 | 0.52 |
| 4-3 | 11.73 | 6 | 0.512 | -1.68 |
| 4-4 | 4.69 | 4 | 0.854 | -0.32 |
| other | 133.08 | 128 | 0.962 | -0.46 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 174.31 | 198 | 1.86 |
| 1 | 433.52 | 471 | 1.97 |
| 2 | 622.46 | 594 | -1.3 |
| 3 | 572.67 | 548 | -1.16 |
| 4 | 410.45 | 408 | -0.13 |
| 5 | 237.96 | 238 | 0.0 |
| 6+ | 207.62 | 202 | -0.41 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 474.97 | 508 | 1.67 |
| draw 2-2+ | 169.9 | 177 | 0.56 |
| home by 1 | 538.61 | 576 | 1.8 |
| home by 2 | 339.16 | 306 | -1.93 |
| home by 3 | 170.53 | 162 | -0.68 |
| home by 4+ | 120.41 | 124 | 0.33 |
| away by 1 | 446.54 | 427 | -1.01 |
| away by 2 | 237.15 | 229 | -0.55 |
| away by 3 | 101.75 | 93 | -0.88 |
| away by 4+ | 59.98 | 57 | -0.39 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 194 | 0.2774 | 0.2165 | -1.9 |
| 0.3–0.4 | 1661 | 0.3495 | 0.3281 | -1.83 |
| 0.4–0.5 | 529 | 0.4382 | 0.4197 | -0.86 |
| 0.5–1.0 | 275 | 0.5923 | 0.5891 | -0.11 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1225 expected, 0.1252 observed
* top 3: 0.3226 expected, 0.3332 observed
* top 5: 0.4839 expected, 0.4964 observed
* top 7: 0.6122 expected, 0.6123 observed
* top 10: 0.7523 expected, 0.7691 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 654 | 2.97794 | 0.19622 | 0.5061 / 0.496 | 0.06849 / 0.06894 | 23800 |
| v47_calibrated | 654 | 2.97885 | 0.19637 | 0.5061 / 0.4898 | 0.06853 / 0.06687 | 23800 |
| v49_smoothed_v51_base | 654 | 2.92407 | 0.19646 | 0.4985 / 0.4814 | 0.06685 / 0.06385 | 23800 |
| dixon_coles | 654 | 2.92161 | 0.19659 | 0.4924 / 0.4739 | 0.06546 / 0.06115 | 23800 |
| bivariate_poisson | 654 | 2.92799 | 0.19628 | 0.4985 / 0.4805 | 0.06357 / 0.06239 | 23800 |
| neg_binomial_dc | 654 | 2.92156 | 0.19645 | 0.5 / 0.4728 | 0.06534 / 0.0611 | 23800 |
| cell_recalibration | 654 | 2.93178 | 0.19656 | 0.4969 / 0.4915 | 0.06269 / 0.06561 | 23800 |
| cell_recalibration_by_total_ml | 654 | 2.93322 | 0.19657 | 0.4939 / 0.4924 | 0.06366 / 0.06752 | 23800 |
| league_total_hierarchical | 654 | 2.92747 | 0.1963 | 0.4893 / 0.4986 | 0.06748 / 0.06899 | 23800 |
| subset_v51_base | 423 | 2.95161 | 0.1935 | 0.5201 / 0.4779 | 0.05511 / 0.06253 | 11576 |
| v51_pooled_bugfix | 423 | 2.95219 | 0.19407 | 0.5154 / 0.4802 | 0.05822 / 0.06063 | 11576 |
| history_poisson_only | 423 | 3.01294 | 0.20992 | 0.4799 / 0.4835 | 0.04414 / 0.06382 | 11576 |
| elo_only | 423 | 3.00921 | 0.20953 | 0.4728 / 0.4663 | 0.04734 / 0.05964 | 11576 |
| venue_only | 423 | 3.05863 | 0.214 | 0.4752 / 0.5041 | 0.05062 / 0.07165 | 11576 |
| form_only | 423 | 3.07972 | 0.21869 | 0.4657 / 0.5005 | 0.03982 / 0.07117 | 11576 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0405 (-0.1163 to +0.0003), 8 days; Bet 1 +0.17 (+0.01 to +0.37), 8 days
* v47_calibrated: log loss -0.0418 (-0.1175 to -0.0016), 8 days; Bet 1 +0.18 (-0.02 to +0.40), 8 days
* dixon_coles: log loss +0.0021 (-0.0028 to +0.0062), 8 days; Bet 1 -0.16 (-0.43 to +0.06), 8 days
* bivariate_poisson: log loss -0.0047 (-0.0103 to +0.0002), 8 days; Bet 1 -0.40 (-0.78 to -0.06), 8 days
* neg_binomial_dc: log loss +0.0023 (-0.0019 to +0.0064), 8 days; Bet 1 -0.25 (-0.63 to +0.12), 8 days
* cell_recalibration: log loss -0.0080 (-0.0171 to -0.0009), 8 days; Bet 1 -0.43 (-0.79 to -0.03), 8 days
* cell_recalibration_by_total_ml: log loss -0.0094 (-0.0166 to -0.0022), 8 days; Bet 1 -0.33 (-1.01 to +0.26), 8 days
* league_total_hierarchical: log loss -0.0038 (-0.0135 to +0.0060), 8 days; Bet 1 -0.11 (-0.79 to +0.55), 8 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0018 (-0.0077 to +0.0044), 8 days; Bet 1 +0.70 (-0.06 to +1.55), 8 days
* history_poisson_only (games with V51 evidence only): log loss -0.0642 (-0.0980 to -0.0262), 8 days; Bet 1 -1.42 (-3.23 to +0.11), 8 days
* elo_only (games with V51 evidence only): log loss -0.0690 (-0.0987 to -0.0361), 8 days; Bet 1 -1.28 (-2.55 to -0.31), 8 days
* venue_only (games with V51 evidence only): log loss -0.1086 (-0.1458 to -0.0663), 8 days; Bet 1 -1.07 (-3.23 to +0.96), 8 days
* form_only (games with V51 evidence only): log loss -0.1213 (-0.1688 to -0.0669), 8 days; Bet 1 -2.20 (-4.28 to -0.35), 8 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 1469 | 3.01584 | 0.19892 | 0.4963 / 0.5075 | 0.0747 / 0.07318 | 188191 |
| v47_calibrated | 1469 | 3.0171 | 0.19898 | 0.4963 / 0.4986 | 0.07499 / 0.06995 | 188191 |
| v49_smoothed_v51_base | 1469 | 2.93925 | 0.19909 | 0.4922 / 0.4887 | 0.07396 / 0.06627 | 188191 |
| dixon_coles | 1469 | 2.93614 | 0.19924 | 0.4901 / 0.4796 | 0.07233 / 0.063 | 188191 |
| bivariate_poisson | 1469 | 2.93744 | 0.19898 | 0.4894 / 0.4875 | 0.0717 / 0.06437 | 188191 |
| neg_binomial_dc | 1469 | 2.93602 | 0.1992 | 0.4867 / 0.4794 | 0.07345 / 0.06375 | 188191 |
| cell_recalibration | 1469 | 2.9416 | 0.1992 | 0.484 / 0.4987 | 0.06948 / 0.06817 | 188191 |
| cell_recalibration_by_total_ml | 1469 | 2.94246 | 0.19932 | 0.4874 / 0.4982 | 0.06911 / 0.07007 | 188191 |
| league_total_hierarchical | 1469 | 2.94469 | 0.19916 | 0.4901 / 0.5041 | 0.07338 / 0.07064 | 188191 |
| subset_v51_base | 817 | 2.96515 | 0.19906 | 0.4761 / 0.4822 | 0.07437 / 0.06381 | 57950 |
| v51_pooled_bugfix | 817 | 2.96572 | 0.19915 | 0.4688 / 0.4856 | 0.07527 / 0.06448 | 57950 |
| history_poisson_only | 751 | 3.03054 | 0.20906 | 0.4527 / 0.4845 | 0.07446 / 0.06388 | 54794 |
| elo_only | 751 | 3.01221 | 0.21025 | 0.4474 / 0.4719 | 0.06877 / 0.06092 | 54794 |
| venue_only | 746 | 3.05867 | 0.209 | 0.441 / 0.5044 | 0.0706 / 0.0713 | 54092 |
| form_only | 751 | 3.09679 | 0.21625 | 0.4381 / 0.4982 | 0.06837 / 0.06963 | 54794 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0984 (-0.1705 to -0.0320), 7 days; Bet 1 +0.06 (-0.09 to +0.18), 7 days
* v47_calibrated: log loss -0.0989 (-0.1711 to -0.0329), 7 days; Bet 1 +0.10 (-0.05 to +0.21), 7 days
* dixon_coles: log loss +0.0029 (-0.0016 to +0.0074), 7 days; Bet 1 -0.04 (-0.14 to +0.05), 7 days
* bivariate_poisson: log loss +0.0002 (-0.0076 to +0.0085), 7 days; Bet 1 +0.06 (-0.23 to +0.36), 7 days
* neg_binomial_dc: log loss +0.0026 (-0.0026 to +0.0082), 7 days; Bet 1 +0.01 (-0.22 to +0.25), 7 days
* cell_recalibration: log loss -0.0017 (-0.0101 to +0.0074), 7 days; Bet 1 -0.06 (-0.52 to +0.45), 7 days
* cell_recalibration_by_total_ml: log loss -0.0037 (-0.0109 to +0.0021), 7 days; Bet 1 -0.39 (-0.88 to +0.04), 7 days
* league_total_hierarchical: log loss -0.0114 (-0.0236 to -0.0002), 7 days; Bet 1 -0.01 (-0.47 to +0.50), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0033 (-0.0146 to +0.0060), 7 days; Bet 1 -0.13 (-0.50 to +0.25), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0825 (-0.1609 to -0.0263), 7 days; Bet 1 -0.84 (-1.83 to +0.91), 3 days
* elo_only (games with V51 evidence only): log loss -0.0652 (-0.1340 to -0.0189), 7 days; Bet 1 -0.93 (-1.33 to -0.16), 3 days
* venue_only (games with V51 evidence only): log loss -0.1146 (-0.2118 to -0.0480), 7 days; Bet 1 –
* form_only (games with V51 evidence only): log loss -0.1534 (-0.2531 to -0.0837), 7 days; Bet 1 -1.60 (-3.12 to +0.65), 3 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2123 | 3.00417 | 0.19809 | 0.4993 / 0.5039 | 0.074 / 0.0727 | 211991 |
| v47_calibrated | 2123 | 3.00532 | 0.19818 | 0.4993 / 0.4959 | 0.07426 / 0.06961 | 211991 |
| v49_smoothed_v51_base | 2123 | 2.93457 | 0.19828 | 0.4941 / 0.4864 | 0.07316 / 0.066 | 211991 |
| dixon_coles | 2123 | 2.93166 | 0.19842 | 0.4908 / 0.4779 | 0.07155 / 0.0628 | 211991 |
| bivariate_poisson | 2123 | 2.93453 | 0.19815 | 0.4922 / 0.4853 | 0.07079 / 0.06415 | 211991 |
| neg_binomial_dc | 2123 | 2.93157 | 0.19836 | 0.4908 / 0.4773 | 0.07254 / 0.06345 | 211991 |
| cell_recalibration | 2123 | 2.93857 | 0.19839 | 0.488 / 0.4965 | 0.06872 / 0.06789 | 211991 |
| cell_recalibration_by_total_ml | 2123 | 2.93962 | 0.19847 | 0.4894 / 0.4964 | 0.0685 / 0.06978 | 211991 |
| league_total_hierarchical | 2123 | 2.93938 | 0.19828 | 0.4899 / 0.5024 | 0.07272 / 0.07046 | 211991 |
| subset_v51_base | 1240 | 2.96053 | 0.19716 | 0.4911 / 0.4807 | 0.07117 / 0.0636 | 69526 |
| v51_pooled_bugfix | 1240 | 2.96111 | 0.19742 | 0.4847 / 0.4837 | 0.07243 / 0.06384 | 69526 |
| history_poisson_only | 1174 | 3.0242 | 0.20937 | 0.4625 / 0.4841 | 0.06917 / 0.06387 | 66370 |
| elo_only | 1174 | 3.01113 | 0.20999 | 0.4566 / 0.4699 | 0.06503 / 0.06069 | 66370 |
| venue_only | 1169 | 3.05866 | 0.21081 | 0.4534 / 0.5043 | 0.06708 / 0.07136 | 65668 |
| form_only | 1174 | 3.09064 | 0.21713 | 0.448 / 0.4991 | 0.06339 / 0.06989 | 66370 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0675 (-0.1220 to -0.0224), 15 days; Bet 1 +0.12 (-0.00 to +0.25), 15 days
* v47_calibrated: log loss -0.0684 (-0.1228 to -0.0230), 15 days; Bet 1 +0.14 (+0.01 to +0.28), 15 days
* dixon_coles: log loss +0.0025 (-0.0008 to +0.0056), 15 days; Bet 1 -0.10 (-0.26 to +0.03), 15 days
* bivariate_poisson: log loss -0.0024 (-0.0072 to +0.0026), 15 days; Bet 1 -0.18 (-0.46 to +0.07), 15 days
* neg_binomial_dc: log loss +0.0024 (-0.0009 to +0.0059), 15 days; Bet 1 -0.12 (-0.36 to +0.10), 15 days
* cell_recalibration: log loss -0.0051 (-0.0115 to +0.0012), 15 days; Bet 1 -0.25 (-0.56 to +0.08), 15 days
* cell_recalibration_by_total_ml: log loss -0.0067 (-0.0122 to -0.0018), 15 days; Bet 1 -0.36 (-0.80 to +0.03), 15 days
* league_total_hierarchical: log loss -0.0073 (-0.0150 to +0.0004), 15 days; Bet 1 -0.07 (-0.50 to +0.38), 15 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0025 (-0.0087 to +0.0029), 15 days; Bet 1 +0.31 (-0.17 to +0.86), 15 days
* history_poisson_only (games with V51 evidence only): log loss -0.0727 (-0.1148 to -0.0393), 15 days; Bet 1 -1.26 (-2.68 to -0.07), 11 days
* elo_only (games with V51 evidence only): log loss -0.0672 (-0.1029 to -0.0390), 15 days; Bet 1 -1.18 (-2.15 to -0.45), 11 days
* venue_only (games with V51 evidence only): log loss -0.1114 (-0.1623 to -0.0708), 15 days; Bet 1 -1.07 (-3.23 to +0.96), 8 days
* form_only (games with V51 evidence only): log loss -0.1363 (-0.1895 to -0.0909), 15 days; Bet 1 -2.04 (-3.69 to -0.54), 11 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 29536 | 1975 | 0.06687 | 0.06302 | +0.00 (+0.00 to +0.00), 16 days |
| calibrated_ranking (V47 grid) | development | 29536 | 1987 | 0.06727 | 0.06293 | -0.06 (-0.27 to +0.14), 16 days |
| uncertainty_adjusted | development | 29536 | 1949 | 0.06599 | 0.06256 | -0.08 (-0.42 to +0.27), 16 days |
| diversified (cap 2) | development | 29536 | 1946 | 0.06589 | 0.05904 | -0.37 (-1.09 to +0.21), 16 days |
| diversified (cap 3) | development | 29536 | 1978 | 0.06697 | 0.0626 | -0.13 (-0.44 to +0.15), 16 days |
| winning_margin_first | development | 29536 | 1923 | 0.06511 | 0.06066 | -0.22 (-0.66 to +0.24), 16 days |
| model_consensus | development | 29536 | 1944 | 0.06582 | 0.06284 | -0.17 (-0.41 to +0.06), 16 days |
| robust_max_min | development | 29536 | 1925 | 0.06517 | 0.06201 | -0.14 (-0.55 to +0.29), 16 days |
| top5_joint (live) | final | 16426 | 1157 | 0.07044 | 0.06635 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 16426 | 1155 | 0.07032 | 0.06625 | -0.00 (-0.15 to +0.15), 7 days |
| uncertainty_adjusted | final | 16426 | 1174 | 0.07147 | 0.06595 | +0.11 (-0.11 to +0.30), 7 days |
| diversified (cap 2) | final | 16426 | 1004 | 0.06112 | 0.06216 | -0.95 (-1.50 to -0.47), 7 days |
| diversified (cap 3) | final | 16426 | 1138 | 0.06928 | 0.06594 | -0.07 (-0.32 to +0.22), 7 days |
| winning_margin_first | final | 16426 | 1087 | 0.06618 | 0.06396 | -0.42 (-0.92 to +0.06), 7 days |
| model_consensus | final | 16426 | 1171 | 0.07129 | 0.06619 | +0.10 (-0.05 to +0.25), 7 days |
| robust_max_min | final | 16426 | 1166 | 0.07099 | 0.06549 | +0.06 (-0.23 to +0.35), 7 days |
| top5_joint (live) | all | 45962 | 3132 | 0.06814 | 0.06421 | +0.00 (+0.00 to +0.00), 23 days |
| calibrated_ranking (V47 grid) | all | 45962 | 3142 | 0.06836 | 0.06411 | -0.04 (-0.20 to +0.10), 23 days |
| uncertainty_adjusted | all | 45962 | 3123 | 0.06795 | 0.06377 | -0.03 (-0.27 to +0.23), 23 days |
| diversified (cap 2) | all | 45962 | 2950 | 0.06418 | 0.06016 | -0.54 (-1.05 to -0.08), 23 days |
| diversified (cap 3) | all | 45962 | 3116 | 0.0678 | 0.0638 | -0.11 (-0.35 to +0.11), 23 days |
| winning_margin_first | all | 45962 | 3010 | 0.06549 | 0.06184 | -0.28 (-0.62 to +0.09), 23 days |
| model_consensus | all | 45962 | 3115 | 0.06777 | 0.06403 | -0.09 (-0.28 to +0.08), 23 days |
| robust_max_min | all | 45962 | 3091 | 0.06725 | 0.06326 | -0.08 (-0.38 to +0.23), 23 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 18 | 5 | 1 / 1.265 | 4 / 2.275 | 0.0703 | +0.000 (+0.000 to +0.000), 18 days |
| big_v49_rule | final | 7 | 0 | 0 / 0.502 | 0 / 0.912 | 0.0717 | +0.000 (+0.000 to +0.000), 7 days |
| big_no_20_rule | all | 18 | 5 | 0 / 1.297 | 4 / 2.337 | 0.0721 | -0.056 (-0.167 to +0.000), 18 days |
| big_no_20_rule | final | 7 | 0 | 0 / 0.515 | 0 / 0.936 | 0.0736 | +0.000 (+0.000 to +0.000), 7 days |
| world_v49_rule | all | 23 | 0 | 4 / 2.596 | 7 / 4.674 | 0.1129 | +0.111 (-0.111 to +0.333), 18 days |
| world_v49_rule | final | 7 | 0 | 1 / 0.883 | 2 / 1.578 | 0.1262 | +0.143 (+0.000 to +0.429), 7 days |
| world_no_20_rule | all | 23 | 0 | 1 / 2.619 | 4 / 4.706 | 0.1139 | +0.000 (-0.167 to +0.167), 18 days |
| world_no_20_rule | final | 7 | 0 | 0 / 0.894 | 1 / 1.583 | 0.1277 | +0.000 (+0.000 to +0.000), 7 days |
| world_8_books | all | 22 | 1 | 2 / 2.0 | 3 / 3.612 | 0.0909 | +0.056 (-0.111 to +0.222), 18 days |
| world_8_books | final | 7 | 0 | 1 / 0.706 | 1 / 1.286 | 0.1009 | +0.143 (+0.000 to +0.429), 7 days |
| world_reliability | all | 23 | 0 | 5 / 2.562 | 7 / 4.599 | 0.1114 | +0.167 (-0.056 to +0.389), 18 days |
| world_reliability | final | 7 | 0 | 2 / 0.862 | 2 / 1.534 | 0.1232 | +0.286 (+0.000 to +0.571), 7 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 23 | 0.17391 | 0.11286 | +6.11 (-7.20 to +23.38), 23 days |
| ranks 2-10 | 207 | 0.15942 | 0.10413 | +5.53 (-0.96 to +12.43), 23 days |
| ranks 11-100 | 2036 | 0.1002 | 0.08982 | +0.97 (-1.42 to +3.28), 23 days |
| rank 101+ | 186343 | 0.07429 | 0.06517 | +1.16 (-0.05 to +2.51), 22 days |

