# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3272 (2026-11-19 to 2026-12-14). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3272 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 214.41 | 237 | 1.105 | 1.6 |
| 0-1 | 241.17 | 250 | 1.037 | 0.59 |
| 0-2 | 162.83 | 144 | 0.884 | -1.53 |
| 0-3 | 78.74 | 78 | 0.991 | -0.09 |
| 0-4 | 31.81 | 25 | 0.786 | -1.22 |
| 1-0 | 292.6 | 318 | 1.087 | 1.56 |
| 1-1 | 369.86 | 391 | 1.057 | 1.17 |
| 1-2 | 224.78 | 203 | 0.903 | -1.51 |
| 1-3 | 101.61 | 99 | 0.974 | -0.26 |
| 1-4 | 38.08 | 33 | 0.866 | -0.83 |
| 2-0 | 233.44 | 199 | 0.852 | -2.36 |
| 2-1 | 269.29 | 270 | 1.003 | 0.05 |
| 2-2 | 167.02 | 178 | 1.066 | 0.87 |
| 2-3 | 71.01 | 59 | 0.831 | -1.44 |
| 2-4 | 25.11 | 27 | 1.075 | 0.38 |
| 3-0 | 132.13 | 136 | 1.029 | 0.35 |
| 3-1 | 143.74 | 135 | 0.939 | -0.75 |
| 3-2 | 84.56 | 105 | 1.242 | 2.26 |
| 3-3 | 36.05 | 43 | 1.193 | 1.17 |
| 3-4 | 12.44 | 7 | 0.562 | -1.55 |
| 4-0 | 61.07 | 69 | 1.13 | 1.03 |
| 4-1 | 62.67 | 58 | 0.926 | -0.6 |
| 4-2 | 34.82 | 41 | 1.178 | 1.06 |
| 4-3 | 14.47 | 10 | 0.691 | -1.18 |
| 4-4 | 5.78 | 4 | 0.692 | -0.74 |
| other | 162.53 | 153 | 0.941 | -0.78 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 214.41 | 237 | 1.6 |
| 1 | 533.76 | 568 | 1.62 |
| 2 | 766.13 | 734 | -1.33 |
| 3 | 704.94 | 687 | -0.76 |
| 4 | 505.24 | 506 | 0.04 |
| 5 | 292.93 | 288 | -0.3 |
| 6+ | 254.58 | 252 | -0.17 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 584.27 | 628 | 2.0 |
| draw 2-2+ | 209.24 | 225 | 1.13 |
| home by 1 | 662.28 | 704 | 1.82 |
| home by 2 | 416.62 | 378 | -2.03 |
| home by 3 | 209.07 | 201 | -0.58 |
| home by 4+ | 146.25 | 151 | 0.4 |
| away by 1 | 550.59 | 522 | -1.34 |
| away by 2 | 292.93 | 274 | -1.16 |
| away by 3 | 126.05 | 119 | -0.64 |
| away by 4+ | 74.69 | 70 | -0.55 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 231 | 0.2783 | 0.2035 | -2.54 |
| 0.3–0.4 | 2051 | 0.3491 | 0.3281 | -2.0 |
| 0.4–0.5 | 661 | 0.4383 | 0.4236 | -0.76 |
| 0.5–1.0 | 329 | 0.5942 | 0.5866 | -0.29 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1225 expected, 0.1262 observed
* top 3: 0.3225 expected, 0.334 observed
* top 5: 0.4838 expected, 0.4976 observed
* top 7: 0.6122 expected, 0.614 observed
* top 10: 0.7524 expected, 0.7693 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 1822 | 2.98972 | 0.19916 | 0.5038 / 0.5044 | 0.07413 / 0.0728 | 201737 |
| v47_calibrated | 1822 | 2.99101 | 0.19922 | 0.5038 / 0.4963 | 0.07438 / 0.06968 | 201737 |
| v49_smoothed_v51_base | 1822 | 2.92913 | 0.1993 | 0.4967 / 0.4863 | 0.07329 / 0.06602 | 201737 |
| dixon_coles | 1822 | 2.92606 | 0.19942 | 0.4918 / 0.4773 | 0.0716 / 0.06278 | 201737 |
| bivariate_poisson | 1822 | 2.92857 | 0.19924 | 0.4962 / 0.4849 | 0.07075 / 0.06413 | 201737 |
| neg_binomial_dc | 1822 | 2.92568 | 0.19934 | 0.4929 / 0.4772 | 0.0726 / 0.0635 | 201737 |
| cell_recalibration | 1822 | 2.93349 | 0.19942 | 0.4912 / 0.4967 | 0.06859 / 0.06784 | 201737 |
| cell_recalibration_by_total_ml | 1822 | 2.93441 | 0.1995 | 0.4907 / 0.4966 | 0.06854 / 0.06975 | 201737 |
| league_total_hierarchical | 1822 | 2.93148 | 0.19933 | 0.4918 / 0.503 | 0.0728 / 0.07051 | 201737 |
| subset_v51_base | 1117 | 2.92086 | 0.19888 | 0.513 / 0.4869 | 0.07961 / 0.06697 | 101626 |
| v51_pooled_bugfix | 1117 | 2.91953 | 0.19869 | 0.5148 / 0.4869 | 0.0792 / 0.06693 | 101626 |
| history_poisson_only | 753 | 2.98793 | 0.21162 | 0.4714 / 0.4834 | 0.07102 / 0.06435 | 35371 |
| elo_only | 753 | 2.98081 | 0.21363 | 0.4622 / 0.466 | 0.06259 / 0.06012 | 35371 |
| venue_only | 751 | 3.0246 | 0.21463 | 0.4727 / 0.5045 | 0.06442 / 0.07258 | 35080 |
| form_only | 753 | 3.04836 | 0.22055 | 0.4542 / 0.4998 | 0.06081 / 0.07158 | 35371 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0507 (-0.1133 to -0.0081), 11 days; Bet 1 +0.14 (+0.02 to +0.29), 11 days
* v47_calibrated: log loss -0.0519 (-0.1142 to -0.0098), 11 days; Bet 1 +0.15 (-0.00 to +0.32), 11 days
* dixon_coles: log loss +0.0026 (-0.0016 to +0.0065), 11 days; Bet 1 -0.15 (-0.35 to +0.02), 11 days
* bivariate_poisson: log loss -0.0021 (-0.0077 to +0.0039), 11 days; Bet 1 -0.31 (-0.64 to +0.01), 11 days
* neg_binomial_dc: log loss +0.0030 (-0.0011 to +0.0073), 11 days; Bet 1 -0.17 (-0.47 to +0.10), 11 days
* cell_recalibration: log loss -0.0064 (-0.0136 to -0.0010), 11 days; Bet 1 -0.41 (-0.73 to -0.06), 11 days
* cell_recalibration_by_total_ml: log loss -0.0075 (-0.0137 to -0.0017), 11 days; Bet 1 -0.33 (-0.85 to +0.14), 11 days
* league_total_hierarchical: log loss -0.0034 (-0.0106 to +0.0038), 11 days; Bet 1 -0.11 (-0.60 to +0.40), 11 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0011 (-0.0062 to +0.0035), 11 days; Bet 1 +0.44 (-0.16 to +1.13), 11 days
* history_poisson_only (games with V51 evidence only): log loss -0.0711 (-0.1081 to -0.0383), 11 days; Bet 1 -1.24 (-2.28 to -0.14), 9 days
* elo_only (games with V51 evidence only): log loss -0.0634 (-0.0997 to -0.0329), 11 days; Bet 1 -1.57 (-3.66 to +0.03), 9 days
* venue_only (games with V51 evidence only): log loss -0.1039 (-0.1306 to -0.0757), 11 days; Bet 1 -2.08 (-3.78 to -0.53), 9 days
* form_only (games with V51 evidence only): log loss -0.1312 (-0.1596 to -0.1028), 11 days; Bet 1 -3.15 (-5.31 to -1.45), 9 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 914 | 3.03243 | 0.19334 | 0.4956 / 0.4985 | 0.07569 / 0.06842 | 71026 |
| v47_calibrated | 914 | 3.03339 | 0.19346 | 0.4956 / 0.4916 | 0.07569 / 0.06625 | 71026 |
| v49_smoothed_v51_base | 914 | 2.93205 | 0.19364 | 0.4945 / 0.4847 | 0.07473 / 0.06358 | 71026 |
| dixon_coles | 914 | 2.93061 | 0.19385 | 0.4945 / 0.4782 | 0.07524 / 0.06109 | 71026 |
| bivariate_poisson | 914 | 2.93491 | 0.19333 | 0.4912 / 0.4851 | 0.07214 / 0.06218 | 71026 |
| neg_binomial_dc | 914 | 2.9321 | 0.1939 | 0.4989 / 0.4752 | 0.07555 / 0.05989 | 71026 |
| cell_recalibration | 914 | 2.93293 | 0.19352 | 0.4934 / 0.4927 | 0.07289 / 0.06768 | 71026 |
| cell_recalibration_by_total_ml | 914 | 2.93672 | 0.19382 | 0.4989 / 0.4933 | 0.07189 / 0.0697 | 71026 |
| league_total_hierarchical | 914 | 2.94927 | 0.19362 | 0.4967 / 0.4965 | 0.06744 / 0.06717 | 71026 |
| subset_v51_base | 914 | 2.93205 | 0.19364 | 0.4945 / 0.4847 | 0.07473 / 0.06358 | 71026 |
| v51_pooled_bugfix | 914 | 2.93148 | 0.19403 | 0.4967 / 0.4891 | 0.0733 / 0.065 | 71026 |
| history_poisson_only | 792 | 3.00793 | 0.20616 | 0.4545 / 0.4875 | 0.06457 / 0.06413 | 63049 |
| elo_only | 792 | 3.00237 | 0.20799 | 0.4672 / 0.4751 | 0.06279 / 0.0615 | 63049 |
| venue_only | 790 | 3.0672 | 0.20993 | 0.462 / 0.5078 | 0.04972 / 0.07182 | 62776 |
| form_only | 792 | 3.07842 | 0.21297 | 0.4432 / 0.5031 | 0.05818 / 0.07029 | 63049 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.1108 (-0.1877 to -0.0330), 7 days; Bet 1 +0.04 (-0.12 to +0.17), 7 days
* v47_calibrated: log loss -0.1108 (-0.1878 to -0.0318), 7 days; Bet 1 +0.09 (-0.06 to +0.21), 7 days
* dixon_coles: log loss +0.0024 (-0.0020 to +0.0069), 7 days; Bet 1 -0.00 (-0.09 to +0.08), 7 days
* bivariate_poisson: log loss -0.0018 (-0.0082 to +0.0040), 7 days; Bet 1 -0.04 (-0.26 to +0.21), 7 days
* neg_binomial_dc: log loss +0.0016 (-0.0031 to +0.0064), 7 days; Bet 1 +0.07 (-0.12 to +0.28), 7 days
* cell_recalibration: log loss -0.0006 (-0.0091 to +0.0087), 7 days; Bet 1 +0.03 (-0.28 to +0.48), 7 days
* cell_recalibration_by_total_ml: log loss -0.0040 (-0.0115 to +0.0035), 7 days; Bet 1 -0.24 (-0.76 to +0.22), 7 days
* league_total_hierarchical: log loss -0.0180 (-0.0291 to -0.0059), 7 days; Bet 1 -0.18 (-0.67 to +0.40), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0012 (-0.0073 to +0.0044), 7 days; Bet 1 -0.24 (-0.46 to -0.01), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0974 (-0.1759 to -0.0346), 7 days; Bet 1 -1.14 (-1.14 to -1.14), 1 days
* elo_only (games with V51 evidence only): log loss -0.0878 (-0.1525 to -0.0320), 7 days; Bet 1 -0.83 (-0.83 to -0.83), 1 days
* venue_only (games with V51 evidence only): log loss -0.1533 (-0.2479 to -0.0781), 7 days; Bet 1 -1.45 (-1.45 to -1.45), 1 days
* form_only (games with V51 evidence only): log loss -0.1911 (-0.2763 to -0.1193), 7 days; Bet 1 -2.35 (-2.35 to -2.35), 1 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2736 | 3.00399 | 0.19722 | 0.5011 / 0.5024 | 0.07454 / 0.07166 | 272763 |
| v47_calibrated | 2736 | 3.00516 | 0.1973 | 0.5011 / 0.4947 | 0.07472 / 0.06879 | 272763 |
| v49_smoothed_v51_base | 2736 | 2.9301 | 0.19741 | 0.496 / 0.4858 | 0.07366 / 0.06539 | 272763 |
| dixon_coles | 2736 | 2.92758 | 0.19756 | 0.4927 / 0.4776 | 0.07255 / 0.06234 | 272763 |
| bivariate_poisson | 2736 | 2.93069 | 0.19726 | 0.4945 / 0.485 | 0.07111 / 0.06362 | 272763 |
| neg_binomial_dc | 2736 | 2.92783 | 0.19752 | 0.4949 / 0.4765 | 0.07337 / 0.06256 | 272763 |
| cell_recalibration | 2736 | 2.9333 | 0.19745 | 0.492 / 0.4953 | 0.06971 / 0.0678 | 272763 |
| cell_recalibration_by_total_ml | 2736 | 2.93518 | 0.1976 | 0.4934 / 0.4955 | 0.06941 / 0.06974 | 272763 |
| league_total_hierarchical | 2736 | 2.93743 | 0.19742 | 0.4934 / 0.5008 | 0.07141 / 0.06964 | 272763 |
| subset_v51_base | 2031 | 2.9259 | 0.19652 | 0.5047 / 0.4859 | 0.0776 / 0.06558 | 172652 |
| v51_pooled_bugfix | 2031 | 2.92491 | 0.19659 | 0.5066 / 0.4879 | 0.07677 / 0.06614 | 172652 |
| history_poisson_only | 1545 | 2.99818 | 0.20882 | 0.4628 / 0.4855 | 0.06689 / 0.06421 | 98420 |
| elo_only | 1545 | 2.99186 | 0.21074 | 0.4647 / 0.4707 | 0.06272 / 0.061 | 98420 |
| venue_only | 1541 | 3.04644 | 0.21222 | 0.4672 / 0.5062 | 0.05499 / 0.07209 | 97856 |
| form_only | 1545 | 3.06377 | 0.21666 | 0.4485 / 0.5015 | 0.05912 / 0.07076 | 98420 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0741 (-0.1226 to -0.0301), 18 days; Bet 1 +0.10 (+0.00 to +0.21), 18 days
* v47_calibrated: log loss -0.0748 (-0.1231 to -0.0311), 18 days; Bet 1 +0.12 (+0.02 to +0.24), 18 days
* dixon_coles: log loss +0.0025 (-0.0006 to +0.0056), 18 days; Bet 1 -0.09 (-0.23 to +0.02), 18 days
* bivariate_poisson: log loss -0.0020 (-0.0063 to +0.0024), 18 days; Bet 1 -0.20 (-0.44 to +0.01), 18 days
* neg_binomial_dc: log loss +0.0025 (-0.0007 to +0.0056), 18 days; Bet 1 -0.08 (-0.28 to +0.10), 18 days
* cell_recalibration: log loss -0.0042 (-0.0098 to +0.0009), 18 days; Bet 1 -0.24 (-0.50 to +0.04), 18 days
* cell_recalibration_by_total_ml: log loss -0.0062 (-0.0108 to -0.0016), 18 days; Bet 1 -0.30 (-0.66 to +0.06), 18 days
* league_total_hierarchical: log loss -0.0091 (-0.0162 to -0.0021), 18 days; Bet 1 -0.13 (-0.50 to +0.25), 18 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0011 (-0.0050 to +0.0027), 18 days; Bet 1 +0.18 (-0.21 to +0.65), 18 days
* history_poisson_only (games with V51 evidence only): log loss -0.0814 (-0.1187 to -0.0476), 18 days; Bet 1 -1.23 (-2.18 to -0.18), 10 days
* elo_only (games with V51 evidence only): log loss -0.0729 (-0.1070 to -0.0418), 18 days; Bet 1 -1.49 (-3.35 to -0.07), 10 days
* venue_only (games with V51 evidence only): log loss -0.1231 (-0.1647 to -0.0872), 18 days; Bet 1 -2.02 (-3.51 to -0.66), 10 days
* form_only (games with V51 evidence only): log loss -0.1545 (-0.1938 to -0.1185), 18 days; Bet 1 -3.07 (-5.03 to -1.50), 10 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 37036 | 2489 | 0.0672 | 0.06382 | +0.00 (+0.00 to +0.00), 19 days |
| calibrated_ranking (V47 grid) | development | 37036 | 2491 | 0.06726 | 0.06372 | -0.07 (-0.25 to +0.10), 19 days |
| uncertainty_adjusted | development | 37036 | 2456 | 0.06631 | 0.06337 | -0.09 (-0.36 to +0.21), 19 days |
| diversified (cap 2) | development | 37036 | 2402 | 0.06486 | 0.05978 | -0.43 (-1.03 to +0.09), 19 days |
| diversified (cap 3) | development | 37036 | 2476 | 0.06685 | 0.0634 | -0.14 (-0.41 to +0.10), 19 days |
| winning_margin_first | development | 37036 | 2405 | 0.06494 | 0.06149 | -0.25 (-0.64 to +0.14), 19 days |
| model_consensus | development | 37036 | 2452 | 0.06621 | 0.06364 | -0.16 (-0.36 to +0.03), 19 days |
| robust_max_min | development | 37036 | 2419 | 0.06531 | 0.06285 | -0.16 (-0.51 to +0.20), 19 days |
| top5_joint (live) | final | 16426 | 1098 | 0.06685 | 0.0647 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 16426 | 1101 | 0.06703 | 0.06463 | +0.03 (-0.11 to +0.17), 7 days |
| uncertainty_adjusted | final | 16426 | 1077 | 0.06557 | 0.0643 | -0.11 (-0.45 to +0.23), 7 days |
| diversified (cap 2) | final | 16426 | 951 | 0.0579 | 0.0607 | -0.91 (-1.41 to -0.51), 7 days |
| diversified (cap 3) | final | 16426 | 1081 | 0.06581 | 0.0643 | -0.06 (-0.31 to +0.24), 7 days |
| winning_margin_first | final | 16426 | 1083 | 0.06593 | 0.06238 | -0.10 (-0.72 to +0.48), 7 days |
| model_consensus | final | 16426 | 1091 | 0.06642 | 0.06454 | -0.02 (-0.27 to +0.23), 7 days |
| robust_max_min | final | 16426 | 1075 | 0.06545 | 0.06376 | -0.12 (-0.55 to +0.30), 7 days |
| top5_joint (live) | all | 53462 | 3587 | 0.06709 | 0.06409 | +0.00 (+0.00 to +0.00), 26 days |
| calibrated_ranking (V47 grid) | all | 53462 | 3592 | 0.06719 | 0.064 | -0.04 (-0.18 to +0.08), 26 days |
| uncertainty_adjusted | all | 53462 | 3533 | 0.06608 | 0.06366 | -0.09 (-0.32 to +0.14), 26 days |
| diversified (cap 2) | all | 53462 | 3353 | 0.06272 | 0.06006 | -0.56 (-1.04 to -0.17), 26 days |
| diversified (cap 3) | all | 53462 | 3557 | 0.06653 | 0.06368 | -0.12 (-0.34 to +0.07), 26 days |
| winning_margin_first | all | 53462 | 3488 | 0.06524 | 0.06176 | -0.21 (-0.54 to +0.11), 26 days |
| model_consensus | all | 53462 | 3543 | 0.06627 | 0.06392 | -0.12 (-0.29 to +0.04), 26 days |
| robust_max_min | all | 53462 | 3494 | 0.06535 | 0.06313 | -0.15 (-0.44 to +0.13), 26 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 21 | 5 | 1 / 1.491 | 4 / 2.684 | 0.071 | +0.000 (+0.000 to +0.000), 21 days |
| big_v49_rule | final | 7 | 0 | 0 / 0.486 | 0 / 0.879 | 0.0695 | +0.000 (+0.000 to +0.000), 7 days |
| big_no_20_rule | all | 21 | 5 | 0 / 1.523 | 4 / 2.741 | 0.0725 | -0.048 (-0.143 to +0.000), 21 days |
| big_no_20_rule | final | 7 | 0 | 0 / 0.5 | 0 / 0.896 | 0.0715 | +0.000 (+0.000 to +0.000), 7 days |
| world_v49_rule | all | 26 | 0 | 4 / 2.946 | 9 / 5.281 | 0.1133 | +0.095 (-0.095 to +0.286), 21 days |
| world_v49_rule | final | 7 | 0 | 1 / 0.84 | 3 / 1.479 | 0.1201 | +0.143 (+0.000 to +0.429), 7 days |
| world_no_20_rule | all | 26 | 0 | 1 / 2.969 | 6 / 5.313 | 0.1142 | +0.000 (-0.143 to +0.143), 21 days |
| world_no_20_rule | final | 7 | 0 | 0 / 0.851 | 2 / 1.485 | 0.1216 | +0.000 (+0.000 to +0.000), 7 days |
| world_8_books | all | 25 | 1 | 2 / 2.305 | 3 / 4.138 | 0.0922 | +0.048 (-0.095 to +0.190), 21 days |
| world_8_books | final | 7 | 0 | 1 / 0.678 | 1 / 1.215 | 0.0968 | +0.143 (+0.000 to +0.429), 7 days |
| world_reliability | all | 26 | 0 | 5 / 2.894 | 9 / 5.18 | 0.1113 | +0.143 (-0.048 to +0.333), 21 days |
| world_reliability | final | 7 | 0 | 1 / 0.815 | 3 / 1.444 | 0.1165 | +0.143 (+0.000 to +0.429), 7 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 26 | 0.15385 | 0.11329 | +4.06 (-7.85 to +19.26), 26 days |
| ranks 2-10 | 234 | 0.15385 | 0.10469 | +4.92 (-1.22 to +11.54), 26 days |
| ranks 11-100 | 2306 | 0.10451 | 0.09059 | +1.33 (-1.02 to +3.69), 26 days |
| rank 101+ | 236212 | 0.0752 | 0.06466 | +1.05 (-0.05 to +2.31), 25 days |

