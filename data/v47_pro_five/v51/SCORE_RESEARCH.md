# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3224 (2026-11-19 to 2026-12-19). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3224 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 208.23 | 231 | 1.109 | 1.64 |
| 0-1 | 236.29 | 230 | 0.973 | -0.43 |
| 0-2 | 161.07 | 149 | 0.925 | -0.98 |
| 0-3 | 78.52 | 82 | 1.044 | 0.4 |
| 0-4 | 31.86 | 32 | 1.005 | 0.03 |
| 1-0 | 285.08 | 318 | 1.115 | 2.05 |
| 1-1 | 363.37 | 374 | 1.029 | 0.59 |
| 1-2 | 222.64 | 195 | 0.876 | -1.93 |
| 1-3 | 101.44 | 95 | 0.937 | -0.65 |
| 1-4 | 38.26 | 35 | 0.915 | -0.53 |
| 2-0 | 228.57 | 203 | 0.888 | -1.77 |
| 2-1 | 265.43 | 260 | 0.98 | -0.35 |
| 2-2 | 165.52 | 178 | 1.075 | 1.0 |
| 2-3 | 70.83 | 63 | 0.889 | -0.94 |
| 2-4 | 25.18 | 28 | 1.112 | 0.56 |
| 3-0 | 130.05 | 135 | 1.038 | 0.45 |
| 3-1 | 142.02 | 129 | 0.908 | -1.12 |
| 3-2 | 83.85 | 105 | 1.252 | 2.34 |
| 3-3 | 35.95 | 41 | 1.141 | 0.85 |
| 3-4 | 12.41 | 8 | 0.645 | -1.26 |
| 4-0 | 60.44 | 72 | 1.191 | 1.52 |
| 4-1 | 62.13 | 57 | 0.917 | -0.66 |
| 4-2 | 34.6 | 40 | 1.156 | 0.93 |
| 4-3 | 14.38 | 10 | 0.695 | -1.16 |
| 4-4 | 5.71 | 4 | 0.701 | -0.72 |
| other | 160.16 | 150 | 0.937 | -0.84 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 208.23 | 231 | 1.63 |
| 1 | 521.36 | 548 | 1.27 |
| 2 | 753.02 | 726 | -1.12 |
| 3 | 696.65 | 672 | -1.05 |
| 4 | 501.29 | 506 | 0.23 |
| 5 | 291.55 | 290 | -0.1 |
| 6+ | 251.91 | 251 | -0.06 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 571.6 | 605 | 1.54 |
| draw 2-2+ | 207.53 | 223 | 1.11 |
| home by 1 | 650.01 | 694 | 1.93 |
| home by 2 | 409.73 | 373 | -1.94 |
| home by 3 | 206.23 | 200 | -0.45 |
| home by 4+ | 144.79 | 147 | 0.19 |
| away by 1 | 543.27 | 499 | -2.08 |
| away by 2 | 291.02 | 276 | -0.92 |
| away by 3 | 125.92 | 123 | -0.27 |
| away by 4+ | 73.9 | 84 | 1.19 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 202 | 0.2785 | 0.203 | -2.4 |
| 0.3–0.4 | 2034 | 0.3491 | 0.3397 | -0.89 |
| 0.4–0.5 | 654 | 0.4389 | 0.4251 | -0.71 |
| 0.5–1.0 | 334 | 0.5935 | 0.5778 | -0.59 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1221 expected, 0.1253 observed
* top 3: 0.3212 expected, 0.3257 observed
* top 5: 0.4821 expected, 0.4836 observed
* top 7: 0.6104 expected, 0.6067 observed
* top 10: 0.7509 expected, 0.7612 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 1939 | 2.99838 | 0.19841 | 0.4946 / 0.4999 | 0.0738 / 0.07153 | 152891 |
| v47_calibrated | 1939 | 2.99942 | 0.19848 | 0.4946 / 0.4928 | 0.07406 / 0.06879 | 152891 |
| v49_smoothed_v51_base | 1939 | 2.94237 | 0.19858 | 0.4894 / 0.4838 | 0.07303 / 0.06532 | 152891 |
| dixon_coles | 1939 | 2.94006 | 0.19872 | 0.4889 / 0.4756 | 0.07203 / 0.06222 | 152891 |
| bivariate_poisson | 1939 | 2.94386 | 0.19844 | 0.4889 / 0.483 | 0.07018 / 0.0635 | 152891 |
| neg_binomial_dc | 1939 | 2.93978 | 0.19869 | 0.4858 / 0.475 | 0.07294 / 0.06275 | 152891 |
| cell_recalibration | 1939 | 2.94599 | 0.19862 | 0.4843 / 0.4938 | 0.068 / 0.06686 | 152891 |
| cell_recalibration_by_total_ml | 1939 | 2.94691 | 0.1987 | 0.4874 / 0.4929 | 0.06859 / 0.06852 | 152891 |
| league_total_hierarchical | 1939 | 2.94644 | 0.19853 | 0.4884 / 0.5017 | 0.07106 / 0.0703 | 152891 |
| subset_v51_base | 1924 | 2.94486 | 0.19839 | 0.488 / 0.4837 | 0.07284 / 0.06533 | 151418 |
| v51_pooled_bugfix | 1924 | 2.94474 | 0.19828 | 0.4927 / 0.4852 | 0.07246 / 0.06548 | 151418 |
| history_poisson_only | 968 | 3.00504 | 0.20991 | 0.4607 / 0.4916 | 0.06816 / 0.06707 | 39188 |
| elo_only | 968 | 3.00938 | 0.21436 | 0.4638 / 0.4663 | 0.06525 / 0.06002 | 39188 |
| venue_only | 968 | 3.0171 | 0.20978 | 0.4659 / 0.5001 | 0.06522 / 0.0701 | 39188 |
| form_only | 968 | 3.07811 | 0.21787 | 0.436 / 0.5045 | 0.05925 / 0.07246 | 39188 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0599 (-0.1137 to -0.0153), 16 days; Bet 1 +0.15 (-0.01 to +0.31), 16 days
* v47_calibrated: log loss -0.0610 (-0.1146 to -0.0163), 16 days; Bet 1 +0.17 (-0.01 to +0.35), 16 days
* dixon_coles: log loss +0.0022 (-0.0017 to +0.0056), 16 days; Bet 1 -0.12 (-0.33 to +0.04), 16 days
* bivariate_poisson: log loss -0.0022 (-0.0072 to +0.0024), 16 days; Bet 1 -0.22 (-0.52 to +0.03), 16 days
* neg_binomial_dc: log loss +0.0025 (-0.0012 to +0.0060), 16 days; Bet 1 -0.16 (-0.45 to +0.12), 16 days
* cell_recalibration: log loss -0.0024 (-0.0093 to +0.0041), 16 days; Bet 1 -0.17 (-0.53 to +0.24), 16 days
* cell_recalibration_by_total_ml: log loss -0.0046 (-0.0103 to +0.0010), 16 days; Bet 1 -0.04 (-0.39 to +0.27), 16 days
* league_total_hierarchical: log loss -0.0055 (-0.0146 to +0.0032), 16 days; Bet 1 -0.06 (-0.53 to +0.39), 16 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0002 (-0.0031 to +0.0022), 16 days; Bet 1 +0.15 (-0.09 to +0.42), 16 days
* history_poisson_only (games with V51 evidence only): log loss -0.0801 (-0.1203 to -0.0416), 16 days; Bet 1 –
* elo_only (games with V51 evidence only): log loss -0.0850 (-0.1290 to -0.0477), 16 days; Bet 1 –
* venue_only (games with V51 evidence only): log loss -0.0960 (-0.1457 to -0.0548), 16 days; Bet 1 –
* form_only (games with V51 evidence only): log loss -0.1705 (-0.2246 to -0.1210), 16 days; Bet 1 –

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 751 | 3.09073 | 0.20229 | 0.4554 / 0.4963 | 0.06544 / 0.0672 | 51236 |
| v47_calibrated | 751 | 3.09131 | 0.20222 | 0.4554 / 0.4897 | 0.06546 / 0.06525 | 51236 |
| v49_smoothed_v51_base | 751 | 2.9654 | 0.20222 | 0.4527 / 0.4832 | 0.06413 / 0.06274 | 51236 |
| dixon_coles | 751 | 2.96494 | 0.20225 | 0.4487 / 0.4771 | 0.06376 / 0.06039 | 51236 |
| bivariate_poisson | 751 | 2.96998 | 0.20211 | 0.4567 / 0.484 | 0.06222 / 0.06136 | 51236 |
| neg_binomial_dc | 751 | 2.96613 | 0.20229 | 0.4514 / 0.4754 | 0.06421 / 0.05951 | 51236 |
| cell_recalibration | 751 | 2.96776 | 0.20211 | 0.4554 / 0.4891 | 0.06482 / 0.06629 | 51236 |
| cell_recalibration_by_total_ml | 751 | 2.97183 | 0.20212 | 0.4621 / 0.4896 | 0.06177 / 0.06819 | 51236 |
| league_total_hierarchical | 751 | 2.98447 | 0.20266 | 0.4594 / 0.4943 | 0.0574 / 0.06611 | 51236 |
| subset_v51_base | 748 | 2.95719 | 0.20247 | 0.4532 / 0.4834 | 0.06426 / 0.06274 | 51139 |
| v51_pooled_bugfix | 748 | 2.95901 | 0.20252 | 0.4545 / 0.4878 | 0.06557 / 0.06412 | 51139 |
| history_poisson_only | 734 | 3.01612 | 0.20848 | 0.4496 / 0.4937 | 0.05744 / 0.06459 | 50693 |
| elo_only | 734 | 3.0184 | 0.21175 | 0.4428 / 0.4774 | 0.05336 / 0.06114 | 50693 |
| venue_only | 733 | 3.04288 | 0.20919 | 0.4529 / 0.503 | 0.05093 / 0.06836 | 50693 |
| form_only | 734 | 3.07384 | 0.21706 | 0.4373 / 0.4946 | 0.05703 / 0.06584 | 50693 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.1105 (-0.1978 to -0.0344), 7 days; Bet 1 +0.03 (-0.05 to +0.15), 7 days
* v47_calibrated: log loss -0.1111 (-0.1979 to -0.0355), 7 days; Bet 1 +0.02 (-0.12 to +0.15), 7 days
* dixon_coles: log loss +0.0001 (-0.0044 to +0.0048), 7 days; Bet 1 +0.10 (-0.03 to +0.23), 7 days
* bivariate_poisson: log loss -0.0046 (-0.0115 to +0.0029), 7 days; Bet 1 +0.10 (-0.16 to +0.35), 7 days
* neg_binomial_dc: log loss -0.0003 (-0.0050 to +0.0046), 7 days; Bet 1 +0.14 (-0.07 to +0.33), 7 days
* cell_recalibration: log loss -0.0016 (-0.0046 to +0.0009), 7 days; Bet 1 +0.36 (-0.02 to +0.76), 7 days
* cell_recalibration_by_total_ml: log loss -0.0046 (-0.0093 to -0.0002), 7 days; Bet 1 -0.37 (-1.23 to +0.24), 7 days
* league_total_hierarchical: log loss -0.0271 (-0.0479 to -0.0119), 7 days; Bet 1 -0.27 (-0.91 to +0.38), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0021 (-0.0059 to +0.0016), 7 days; Bet 1 +0.28 (+0.04 to +0.52), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0503 (-0.0976 to -0.0077), 7 days; Bet 1 -0.73 (-1.25 to -0.04), 3 days
* elo_only (games with V51 evidence only): log loss -0.0512 (-0.0972 to -0.0108), 7 days; Bet 1 -1.26 (-1.80 to -0.50), 3 days
* venue_only (games with V51 evidence only): log loss -0.0806 (-0.1359 to -0.0331), 7 days; Bet 1 -1.81 (-3.92 to +0.28), 3 days
* form_only (games with V51 evidence only): log loss -0.1156 (-0.1675 to -0.0664), 7 days; Bet 1 -1.09 (-1.88 to -0.51), 3 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2690 | 3.02416 | 0.1995 | 0.4836 / 0.4989 | 0.0717 / 0.07044 | 204127 |
| v47_calibrated | 2690 | 3.02507 | 0.19953 | 0.4836 / 0.4919 | 0.0719 / 0.0679 | 204127 |
| v49_smoothed_v51_base | 2690 | 2.9488 | 0.1996 | 0.4792 / 0.4836 | 0.07079 / 0.06467 | 204127 |
| dixon_coles | 2690 | 2.94701 | 0.19971 | 0.4777 / 0.476 | 0.06995 / 0.06176 | 204127 |
| bivariate_poisson | 2690 | 2.95115 | 0.19946 | 0.4799 / 0.4833 | 0.06818 / 0.06296 | 204127 |
| neg_binomial_dc | 2690 | 2.94714 | 0.19969 | 0.4762 / 0.4751 | 0.07075 / 0.06194 | 204127 |
| cell_recalibration | 2690 | 2.95206 | 0.19959 | 0.4762 / 0.4925 | 0.0672 / 0.06672 | 204127 |
| cell_recalibration_by_total_ml | 2690 | 2.95387 | 0.19965 | 0.4803 / 0.492 | 0.06688 / 0.06843 | 204127 |
| league_total_hierarchical | 2690 | 2.95706 | 0.19969 | 0.4803 / 0.4996 | 0.06763 / 0.06925 | 204127 |
| subset_v51_base | 2672 | 2.94831 | 0.19953 | 0.4783 / 0.4836 | 0.07067 / 0.06468 | 202557 |
| v51_pooled_bugfix | 2672 | 2.94873 | 0.19947 | 0.482 / 0.4859 | 0.07072 / 0.06514 | 202557 |
| history_poisson_only | 1702 | 3.00982 | 0.20929 | 0.4559 / 0.4925 | 0.06212 / 0.06567 | 89881 |
| elo_only | 1702 | 3.01327 | 0.21323 | 0.4548 / 0.4711 | 0.05854 / 0.06065 | 89881 |
| venue_only | 1701 | 3.02821 | 0.20953 | 0.4603 / 0.5013 | 0.05716 / 0.06912 | 89881 |
| form_only | 1702 | 3.07627 | 0.21752 | 0.4365 / 0.5002 | 0.058 / 0.06873 | 89881 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0753 (-0.1204 to -0.0334), 23 days; Bet 1 +0.11 (-0.00 to +0.23), 23 days
* v47_calibrated: log loss -0.0763 (-0.1214 to -0.0343), 23 days; Bet 1 +0.12 (-0.00 to +0.26), 23 days
* dixon_coles: log loss +0.0015 (-0.0016 to +0.0043), 23 days; Bet 1 -0.05 (-0.21 to +0.07), 23 days
* bivariate_poisson: log loss -0.0029 (-0.0070 to +0.0010), 23 days; Bet 1 -0.12 (-0.36 to +0.07), 23 days
* neg_binomial_dc: log loss +0.0017 (-0.0015 to +0.0045), 23 days; Bet 1 -0.07 (-0.29 to +0.14), 23 days
* cell_recalibration: log loss -0.0022 (-0.0072 to +0.0026), 23 days; Bet 1 -0.01 (-0.31 to +0.31), 23 days
* cell_recalibration_by_total_ml: log loss -0.0046 (-0.0090 to -0.0004), 23 days; Bet 1 -0.14 (-0.48 to +0.17), 23 days
* league_total_hierarchical: log loss -0.0121 (-0.0223 to -0.0035), 23 days; Bet 1 -0.13 (-0.50 to +0.24), 23 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0008 (-0.0031 to +0.0014), 23 days; Bet 1 +0.19 (+0.01 to +0.39), 23 days
* history_poisson_only (games with V51 evidence only): log loss -0.0710 (-0.1031 to -0.0414), 23 days; Bet 1 -0.73 (-1.25 to -0.04), 3 days
* elo_only (games with V51 evidence only): log loss -0.0747 (-0.1097 to -0.0452), 23 days; Bet 1 -1.26 (-1.80 to -0.50), 3 days
* venue_only (games with V51 evidence only): log loss -0.0913 (-0.1281 to -0.0584), 23 days; Bet 1 -1.81 (-3.92 to +0.28), 3 days
* form_only (games with V51 evidence only): log loss -0.1538 (-0.1956 to -0.1149), 23 days; Bet 1 -1.09 (-1.88 to -0.51), 3 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 45699 | 3095 | 0.06773 | 0.06363 | +0.00 (+0.00 to +0.00), 24 days |
| calibrated_ranking (V47 grid) | development | 45699 | 3123 | 0.06834 | 0.06354 | +0.02 (-0.16 to +0.19), 24 days |
| uncertainty_adjusted | development | 45699 | 3083 | 0.06746 | 0.06319 | -0.04 (-0.29 to +0.21), 24 days |
| diversified (cap 2) | development | 45699 | 2926 | 0.06403 | 0.05959 | -0.50 (-0.96 to -0.08), 24 days |
| diversified (cap 3) | development | 45699 | 3109 | 0.06803 | 0.06321 | -0.07 (-0.25 to +0.10), 24 days |
| winning_margin_first | development | 45699 | 2952 | 0.0646 | 0.06127 | -0.31 (-0.70 to +0.08), 24 days |
| model_consensus | development | 45699 | 3064 | 0.06705 | 0.06345 | -0.12 (-0.32 to +0.05), 24 days |
| robust_max_min | development | 45699 | 3017 | 0.06602 | 0.06266 | -0.16 (-0.50 to +0.16), 24 days |
| top5_joint (live) | final | 11710 | 713 | 0.06089 | 0.06444 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 11710 | 721 | 0.06157 | 0.06438 | +0.02 (-0.13 to +0.20), 7 days |
| uncertainty_adjusted | final | 11710 | 697 | 0.05952 | 0.06408 | -0.07 (-0.45 to +0.37), 7 days |
| diversified (cap 2) | final | 11710 | 661 | 0.05645 | 0.06045 | -0.22 (-0.71 to +0.31), 7 days |
| diversified (cap 3) | final | 11710 | 717 | 0.06123 | 0.06409 | +0.05 (-0.16 to +0.26), 7 days |
| winning_margin_first | final | 11710 | 719 | 0.0614 | 0.06203 | +0.28 (-0.16 to +0.71), 7 days |
| model_consensus | final | 11710 | 714 | 0.06097 | 0.06428 | +0.07 (-0.11 to +0.23), 7 days |
| robust_max_min | final | 11710 | 692 | 0.05909 | 0.06356 | -0.07 (-0.58 to +0.49), 7 days |
| top5_joint (live) | all | 57409 | 3808 | 0.06633 | 0.06379 | +0.00 (+0.00 to +0.00), 31 days |
| calibrated_ranking (V47 grid) | all | 57409 | 3844 | 0.06696 | 0.06371 | +0.02 (-0.12 to +0.16), 31 days |
| uncertainty_adjusted | all | 57409 | 3780 | 0.06584 | 0.06337 | -0.05 (-0.26 to +0.17), 31 days |
| diversified (cap 2) | all | 57409 | 3587 | 0.06248 | 0.05976 | -0.44 (-0.83 to -0.10), 31 days |
| diversified (cap 3) | all | 57409 | 3826 | 0.06664 | 0.06339 | -0.04 (-0.19 to +0.10), 31 days |
| winning_margin_first | all | 57409 | 3671 | 0.06394 | 0.06142 | -0.18 (-0.51 to +0.15), 31 days |
| model_consensus | all | 57409 | 3778 | 0.06581 | 0.06362 | -0.08 (-0.23 to +0.06), 31 days |
| robust_max_min | all | 57409 | 3709 | 0.06461 | 0.06284 | -0.14 (-0.42 to +0.14), 31 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 24 | 7 | 1 / 1.685 | 4 / 3.033 | 0.0702 | +0.000 (+0.000 to +0.000), 24 days |
| big_v49_rule | final | 5 | 2 | 0 / 0.348 | 0 / 0.627 | 0.0696 | +0.000 (+0.000 to +0.000), 5 days |
| big_no_20_rule | all | 24 | 7 | 0 / 1.749 | 4 / 3.145 | 0.0729 | -0.042 (-0.125 to +0.000), 24 days |
| big_no_20_rule | final | 5 | 2 | 0 / 0.38 | 0 / 0.678 | 0.0759 | +0.000 (+0.000 to +0.000), 5 days |
| world_v49_rule | all | 31 | 0 | 4 / 3.446 | 9 / 6.182 | 0.1112 | +0.083 (-0.083 to +0.250), 24 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.816 | 2 / 1.452 | 0.1166 | +0.000 (+0.000 to +0.000), 5 days |
| world_no_20_rule | all | 31 | 0 | 4 / 3.474 | 8 / 6.22 | 0.1121 | +0.083 (-0.083 to +0.250), 24 days |
| world_no_20_rule | final | 7 | 0 | 1 / 0.829 | 2 / 1.462 | 0.1184 | +0.200 (+0.000 to +0.600), 5 days |
| world_8_books | all | 28 | 3 | 2 / 2.532 | 4 / 4.548 | 0.0904 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 5 | 2 | 0 / 0.47 | 1 / 0.832 | 0.0941 | +0.000 (+0.000 to +0.000), 3 days |
| world_reliability | all | 31 | 0 | 3 / 3.365 | 7 / 6.029 | 0.1086 | +0.042 (-0.083 to +0.208), 24 days |
| world_reliability | final | 7 | 0 | 0 / 0.787 | 0 / 1.403 | 0.1124 | +0.000 (+0.000 to +0.000), 5 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 31 | 0.12903 | 0.11117 | +1.79 (-8.21 to +14.62), 31 days |
| ranks 2-10 | 279 | 0.12186 | 0.10204 | +1.98 (-3.07 to +7.26), 31 days |
| ranks 11-100 | 2756 | 0.09434 | 0.08804 | +0.58 (-1.72 to +2.85), 31 days |
| rank 101+ | 179332 | 0.07216 | 0.06362 | +0.66 (-0.43 to +1.83), 30 days |

