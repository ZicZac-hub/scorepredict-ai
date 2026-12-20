# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3244 (2026-11-19 to 2026-12-19). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3244 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 209.53 | 234 | 1.117 | 1.76 |
| 0-1 | 237.75 | 230 | 0.967 | -0.53 |
| 0-2 | 162.12 | 149 | 0.919 | -1.07 |
| 0-3 | 79.07 | 83 | 1.05 | 0.45 |
| 0-4 | 32.1 | 33 | 1.028 | 0.16 |
| 1-0 | 286.79 | 319 | 1.112 | 2.0 |
| 1-1 | 365.52 | 376 | 1.029 | 0.58 |
| 1-2 | 223.94 | 196 | 0.875 | -1.94 |
| 1-3 | 102.04 | 96 | 0.941 | -0.61 |
| 1-4 | 38.49 | 35 | 0.909 | -0.57 |
| 2-0 | 229.99 | 205 | 0.891 | -1.72 |
| 2-1 | 266.96 | 261 | 0.978 | -0.38 |
| 2-2 | 166.45 | 178 | 1.069 | 0.92 |
| 2-3 | 71.22 | 63 | 0.885 | -0.99 |
| 2-4 | 25.32 | 28 | 1.106 | 0.54 |
| 3-0 | 130.92 | 136 | 1.039 | 0.46 |
| 3-1 | 142.87 | 130 | 0.91 | -1.11 |
| 3-2 | 84.31 | 108 | 1.281 | 2.62 |
| 3-3 | 36.14 | 41 | 1.134 | 0.81 |
| 3-4 | 12.48 | 8 | 0.641 | -1.27 |
| 4-0 | 60.93 | 72 | 1.182 | 1.45 |
| 4-1 | 62.53 | 57 | 0.911 | -0.71 |
| 4-2 | 34.8 | 40 | 1.149 | 0.89 |
| 4-3 | 14.45 | 10 | 0.692 | -1.18 |
| 4-4 | 5.74 | 4 | 0.697 | -0.73 |
| other | 161.55 | 152 | 0.941 | -0.79 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 209.53 | 234 | 1.75 |
| 1 | 524.54 | 549 | 1.17 |
| 2 | 757.62 | 730 | -1.15 |
| 3 | 700.9 | 676 | -1.06 |
| 4 | 504.38 | 509 | 0.22 |
| 5 | 293.4 | 294 | 0.04 |
| 6+ | 253.64 | 252 | -0.11 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 575.04 | 610 | 1.61 |
| draw 2-2+ | 208.68 | 223 | 1.02 |
| home by 1 | 653.79 | 699 | 1.98 |
| home by 2 | 412.21 | 376 | -1.91 |
| home by 3 | 207.6 | 202 | -0.4 |
| home by 4+ | 146.18 | 147 | 0.07 |
| away by 1 | 546.49 | 500 | -2.18 |
| away by 2 | 292.81 | 277 | -0.97 |
| away by 3 | 126.74 | 124 | -0.25 |
| away by 4+ | 74.45 | 86 | 1.35 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 203 | 0.2785 | 0.202 | -2.43 |
| 0.3–0.4 | 2046 | 0.3492 | 0.3397 | -0.9 |
| 0.4–0.5 | 658 | 0.4387 | 0.4271 | -0.6 |
| 0.5–1.0 | 337 | 0.5946 | 0.5786 | -0.61 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1221 expected, 0.1248 observed
* top 3: 0.3212 expected, 0.3249 observed
* top 5: 0.4821 expected, 0.4824 observed
* top 7: 0.6104 expected, 0.6064 observed
* top 10: 0.7509 expected, 0.7605 observed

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
| v51_pooled_bugfix | 1924 | 2.94601 | 0.19821 | 0.4912 / 0.4911 | 0.07213 / 0.06759 | 151418 |
| history_poisson_only | 948 | 3.00996 | 0.2105 | 0.461 / 0.4898 | 0.06829 / 0.06652 | 37516 |
| elo_only | 948 | 3.0153 | 0.2147 | 0.461 / 0.4666 | 0.06371 / 0.06016 | 37516 |
| venue_only | 948 | 3.02958 | 0.211 | 0.4715 / 0.5026 | 0.06165 / 0.07127 | 37516 |
| form_only | 948 | 3.09141 | 0.21896 | 0.4335 / 0.5066 | 0.05611 / 0.07347 | 37516 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0599 (-0.1137 to -0.0153), 16 days; Bet 1 +0.15 (-0.01 to +0.31), 16 days
* v47_calibrated: log loss -0.0610 (-0.1146 to -0.0163), 16 days; Bet 1 +0.17 (-0.01 to +0.35), 16 days
* dixon_coles: log loss +0.0022 (-0.0017 to +0.0056), 16 days; Bet 1 -0.12 (-0.33 to +0.04), 16 days
* bivariate_poisson: log loss -0.0022 (-0.0072 to +0.0024), 16 days; Bet 1 -0.22 (-0.52 to +0.03), 16 days
* neg_binomial_dc: log loss +0.0025 (-0.0012 to +0.0060), 16 days; Bet 1 -0.16 (-0.45 to +0.12), 16 days
* cell_recalibration: log loss -0.0024 (-0.0093 to +0.0041), 16 days; Bet 1 -0.17 (-0.53 to +0.24), 16 days
* cell_recalibration_by_total_ml: log loss -0.0046 (-0.0103 to +0.0010), 16 days; Bet 1 -0.04 (-0.39 to +0.27), 16 days
* league_total_hierarchical: log loss -0.0055 (-0.0146 to +0.0032), 16 days; Bet 1 -0.06 (-0.53 to +0.39), 16 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0022 (-0.0064 to +0.0013), 16 days; Bet 1 +0.10 (-0.14 to +0.36), 16 days
* history_poisson_only (games with V51 evidence only): log loss -0.0822 (-0.1237 to -0.0432), 16 days; Bet 1 –
* elo_only (games with V51 evidence only): log loss -0.0854 (-0.1291 to -0.0475), 16 days; Bet 1 –
* venue_only (games with V51 evidence only): log loss -0.1038 (-0.1561 to -0.0597), 16 days; Bet 1 –
* form_only (games with V51 evidence only): log loss -0.1810 (-0.2382 to -0.1283), 16 days; Bet 1 –

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 771 | 3.09088 | 0.2016 | 0.4514 / 0.4963 | 0.06468 / 0.06725 | 52209 |
| v47_calibrated | 771 | 3.0914 | 0.20152 | 0.4514 / 0.4898 | 0.0647 / 0.0653 | 52209 |
| v49_smoothed_v51_base | 771 | 2.96837 | 0.20154 | 0.4488 / 0.4834 | 0.06346 / 0.06279 | 52209 |
| dixon_coles | 771 | 2.96757 | 0.20158 | 0.4449 / 0.4773 | 0.06315 / 0.06044 | 52209 |
| bivariate_poisson | 771 | 2.9729 | 0.20142 | 0.4527 / 0.4841 | 0.0616 / 0.06141 | 52209 |
| neg_binomial_dc | 771 | 2.96867 | 0.20163 | 0.4475 / 0.4757 | 0.06359 / 0.05959 | 52209 |
| cell_recalibration | 771 | 2.97004 | 0.20142 | 0.454 / 0.4892 | 0.06388 / 0.06631 | 52209 |
| cell_recalibration_by_total_ml | 771 | 2.97428 | 0.20142 | 0.4591 / 0.4897 | 0.06081 / 0.06821 | 52209 |
| league_total_hierarchical | 771 | 2.98745 | 0.20195 | 0.4565 / 0.4943 | 0.05673 / 0.06611 | 52209 |
| subset_v51_base | 770 | 2.96751 | 0.20165 | 0.4494 / 0.4835 | 0.06351 / 0.0628 | 52163 |
| v51_pooled_bugfix | 770 | 2.96902 | 0.20164 | 0.4519 / 0.4869 | 0.06361 / 0.064 | 52163 |
| history_poisson_only | 750 | 3.02251 | 0.20842 | 0.4347 / 0.4892 | 0.05757 / 0.06327 | 51383 |
| elo_only | 750 | 3.02503 | 0.21134 | 0.44 / 0.4772 | 0.05346 / 0.06107 | 51383 |
| venue_only | 749 | 3.05479 | 0.20975 | 0.4473 / 0.5014 | 0.05179 / 0.06781 | 51383 |
| form_only | 750 | 3.08688 | 0.21707 | 0.4427 / 0.4958 | 0.05521 / 0.06619 | 51383 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.1086 (-0.1967 to -0.0322), 7 days; Bet 1 +0.02 (-0.05 to +0.12), 7 days
* v47_calibrated: log loss -0.1092 (-0.1979 to -0.0330), 7 days; Bet 1 +0.01 (-0.12 to +0.12), 7 days
* dixon_coles: log loss +0.0005 (-0.0033 to +0.0049), 7 days; Bet 1 +0.11 (-0.03 to +0.23), 7 days
* bivariate_poisson: log loss -0.0043 (-0.0108 to +0.0029), 7 days; Bet 1 +0.10 (-0.15 to +0.35), 7 days
* neg_binomial_dc: log loss +0.0002 (-0.0040 to +0.0048), 7 days; Bet 1 +0.14 (-0.07 to +0.34), 7 days
* cell_recalibration: log loss -0.0011 (-0.0043 to +0.0014), 7 days; Bet 1 +0.33 (-0.04 to +0.73), 7 days
* cell_recalibration_by_total_ml: log loss -0.0043 (-0.0092 to -0.0000), 7 days; Bet 1 -0.40 (-1.25 to +0.18), 7 days
* league_total_hierarchical: log loss -0.0272 (-0.0479 to -0.0120), 7 days; Bet 1 -0.28 (-0.91 to +0.37), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0009 (-0.0035 to +0.0017), 7 days; Bet 1 +0.13 (-0.07 to +0.33), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0468 (-0.0957 to -0.0037), 7 days; Bet 1 -0.73 (-0.73 to -0.73), 1 days
* elo_only (games with V51 evidence only): log loss -0.0515 (-0.0973 to -0.0111), 7 days; Bet 1 -1.47 (-1.47 to -1.47), 1 days
* venue_only (games with V51 evidence only): log loss -0.0804 (-0.1375 to -0.0333), 7 days; Bet 1 -1.51 (-1.51 to -1.51), 1 days
* form_only (games with V51 evidence only): log loss -0.1215 (-0.1777 to -0.0699), 7 days; Bet 1 -0.54 (-0.54 to -0.54), 1 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2710 | 3.0247 | 0.19932 | 0.4823 / 0.4989 | 0.07148 / 0.07044 | 205100 |
| v47_calibrated | 2710 | 3.02559 | 0.19935 | 0.4823 / 0.4919 | 0.07168 / 0.0679 | 205100 |
| v49_smoothed_v51_base | 2710 | 2.94977 | 0.19942 | 0.4779 / 0.4837 | 0.07059 / 0.06468 | 205100 |
| dixon_coles | 2710 | 2.94789 | 0.19954 | 0.4764 / 0.4761 | 0.06977 / 0.06176 | 205100 |
| bivariate_poisson | 2710 | 2.95212 | 0.19929 | 0.4786 / 0.4833 | 0.068 / 0.06297 | 205100 |
| neg_binomial_dc | 2710 | 2.948 | 0.19952 | 0.4749 / 0.4752 | 0.07056 / 0.06195 | 205100 |
| cell_recalibration | 2710 | 2.95283 | 0.19942 | 0.4756 / 0.4925 | 0.06695 / 0.06672 | 205100 |
| cell_recalibration_by_total_ml | 2710 | 2.9547 | 0.19947 | 0.4793 / 0.492 | 0.06661 / 0.06844 | 205100 |
| league_total_hierarchical | 2710 | 2.95811 | 0.19951 | 0.4793 / 0.4996 | 0.06741 / 0.06923 | 205100 |
| subset_v51_base | 2694 | 2.95133 | 0.19932 | 0.477 / 0.4837 | 0.07045 / 0.06468 | 203581 |
| v51_pooled_bugfix | 2694 | 2.95259 | 0.19919 | 0.48 / 0.4899 | 0.06995 / 0.06667 | 203581 |
| history_poisson_only | 1698 | 3.0155 | 0.20958 | 0.4494 / 0.4895 | 0.06209 / 0.06464 | 88899 |
| elo_only | 1698 | 3.0196 | 0.21322 | 0.4517 / 0.4713 | 0.05778 / 0.06068 | 88899 |
| venue_only | 1697 | 3.0407 | 0.21045 | 0.4608 / 0.5021 | 0.05595 / 0.06927 | 88899 |
| form_only | 1698 | 3.08941 | 0.21812 | 0.4376 / 0.5018 | 0.05559 / 0.06926 | 88899 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0747 (-0.1200 to -0.0330), 23 days; Bet 1 +0.11 (-0.00 to +0.23), 23 days
* v47_calibrated: log loss -0.0757 (-0.1209 to -0.0340), 23 days; Bet 1 +0.12 (-0.00 to +0.26), 23 days
* dixon_coles: log loss +0.0017 (-0.0014 to +0.0044), 23 days; Bet 1 -0.05 (-0.21 to +0.08), 23 days
* bivariate_poisson: log loss -0.0029 (-0.0068 to +0.0011), 23 days; Bet 1 -0.12 (-0.36 to +0.07), 23 days
* neg_binomial_dc: log loss +0.0018 (-0.0013 to +0.0046), 23 days; Bet 1 -0.06 (-0.29 to +0.14), 23 days
* cell_recalibration: log loss -0.0020 (-0.0071 to +0.0028), 23 days; Bet 1 -0.02 (-0.32 to +0.30), 23 days
* cell_recalibration_by_total_ml: log loss -0.0045 (-0.0089 to -0.0002), 23 days; Bet 1 -0.15 (-0.48 to +0.16), 23 days
* league_total_hierarchical: log loss -0.0121 (-0.0224 to -0.0035), 23 days; Bet 1 -0.13 (-0.50 to +0.24), 23 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0018 (-0.0049 to +0.0008), 23 days; Bet 1 +0.11 (-0.07 to +0.30), 23 days
* history_poisson_only (games with V51 evidence only): log loss -0.0714 (-0.1044 to -0.0411), 23 days; Bet 1 -0.73 (-0.73 to -0.73), 1 days
* elo_only (games with V51 evidence only): log loss -0.0751 (-0.1100 to -0.0455), 23 days; Bet 1 -1.47 (-1.47 to -1.47), 1 days
* venue_only (games with V51 evidence only): log loss -0.0967 (-0.1356 to -0.0628), 23 days; Bet 1 -1.51 (-1.51 to -1.51), 1 days
* form_only (games with V51 evidence only): log loss -0.1629 (-0.2082 to -0.1217), 23 days; Bet 1 -0.54 (-0.54 to -0.54), 1 days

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
| top5_joint (live) | final | 11710 | 710 | 0.06063 | 0.06456 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 11710 | 710 | 0.06063 | 0.0645 | -0.02 (-0.14 to +0.07), 7 days |
| uncertainty_adjusted | final | 11710 | 688 | 0.05875 | 0.0642 | -0.10 (-0.47 to +0.30), 7 days |
| diversified (cap 2) | final | 11710 | 659 | 0.05628 | 0.06057 | -0.22 (-0.70 to +0.31), 7 days |
| diversified (cap 3) | final | 11710 | 711 | 0.06072 | 0.06421 | +0.03 (-0.17 to +0.25), 7 days |
| winning_margin_first | final | 11710 | 702 | 0.05995 | 0.06213 | +0.20 (-0.31 to +0.69), 7 days |
| model_consensus | final | 11710 | 707 | 0.06038 | 0.0644 | +0.05 (-0.12 to +0.20), 7 days |
| robust_max_min | final | 11710 | 686 | 0.05858 | 0.06367 | -0.08 (-0.59 to +0.47), 7 days |
| top5_joint (live) | all | 57409 | 3805 | 0.06628 | 0.06382 | +0.00 (+0.00 to +0.00), 31 days |
| calibrated_ranking (V47 grid) | all | 57409 | 3833 | 0.06677 | 0.06373 | +0.01 (-0.13 to +0.14), 31 days |
| uncertainty_adjusted | all | 57409 | 3771 | 0.06569 | 0.06339 | -0.05 (-0.27 to +0.16), 31 days |
| diversified (cap 2) | all | 57409 | 3585 | 0.06245 | 0.05979 | -0.44 (-0.83 to -0.10), 31 days |
| diversified (cap 3) | all | 57409 | 3820 | 0.06654 | 0.06341 | -0.04 (-0.20 to +0.09), 31 days |
| winning_margin_first | all | 57409 | 3654 | 0.06365 | 0.06144 | -0.19 (-0.53 to +0.13), 31 days |
| model_consensus | all | 57409 | 3771 | 0.06569 | 0.06364 | -0.08 (-0.23 to +0.06), 31 days |
| robust_max_min | all | 57409 | 3703 | 0.0645 | 0.06286 | -0.14 (-0.42 to +0.14), 31 days |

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
| ranks 11-100 | 2756 | 0.09398 | 0.08805 | +0.55 (-1.79 to +2.84), 31 days |
| rank 101+ | 180085 | 0.07199 | 0.06361 | +0.65 (-0.43 to +1.83), 30 days |

