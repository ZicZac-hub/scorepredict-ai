# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 4313 (2026-11-19 to 2026-12-27). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

4313 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 294.98 | 311 | 1.054 | 0.97 |
| 0-1 | 325.7 | 326 | 1.001 | 0.02 |
| 0-2 | 216.92 | 200 | 0.922 | -1.19 |
| 0-3 | 103.8 | 106 | 1.021 | 0.22 |
| 0-4 | 41.69 | 42 | 1.007 | 0.05 |
| 1-0 | 394.23 | 419 | 1.063 | 1.32 |
| 1-1 | 493.49 | 495 | 1.003 | 0.07 |
| 1-2 | 295.01 | 264 | 0.895 | -1.88 |
| 1-3 | 132.02 | 125 | 0.947 | -0.62 |
| 1-4 | 49.29 | 47 | 0.954 | -0.33 |
| 2-0 | 309.32 | 282 | 0.912 | -1.62 |
| 2-1 | 352.84 | 350 | 0.992 | -0.16 |
| 2-2 | 216.14 | 246 | 1.138 | 2.09 |
| 2-3 | 91.13 | 91 | 0.999 | -0.01 |
| 2-4 | 32.09 | 32 | 0.997 | -0.02 |
| 3-0 | 172.75 | 177 | 1.025 | 0.33 |
| 3-1 | 185.72 | 165 | 0.888 | -1.56 |
| 3-2 | 108.21 | 138 | 1.275 | 2.91 |
| 3-3 | 45.94 | 54 | 1.175 | 1.2 |
| 3-4 | 15.73 | 13 | 0.826 | -0.69 |
| 4-0 | 79.23 | 84 | 1.06 | 0.55 |
| 4-1 | 80.43 | 75 | 0.932 | -0.61 |
| 4-2 | 44.36 | 50 | 1.127 | 0.85 |
| 4-3 | 18.3 | 13 | 0.71 | -1.24 |
| 4-4 | 7.19 | 7 | 0.973 | -0.07 |
| other | 206.49 | 201 | 0.973 | -0.4 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 294.98 | 311 | 0.97 |
| 1 | 719.93 | 745 | 1.02 |
| 2 | 1019.73 | 977 | -1.53 |
| 3 | 924.39 | 897 | -1.02 |
| 4 | 654.8 | 662 | 0.31 |
| 5 | 376.73 | 399 | 1.2 |
| 6+ | 322.44 | 322 | -0.03 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 788.48 | 806 | 0.69 |
| draw 2-2+ | 269.69 | 307 | 2.35 |
| home by 1 | 875.13 | 922 | 1.77 |
| home by 2 | 545.19 | 498 | -2.16 |
| home by 3 | 271.16 | 264 | -0.45 |
| home by 4+ | 188.15 | 186 | -0.16 |
| away by 1 | 728.92 | 697 | -1.3 |
| away by 2 | 385.25 | 363 | -1.19 |
| away by 3 | 164.71 | 163 | -0.14 |
| away by 4+ | 96.33 | 107 | 1.1 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 516 | 0.2737 | 0.219 | -2.79 |
| 0.3–0.4 | 2516 | 0.3496 | 0.3426 | -0.74 |
| 0.4–0.5 | 854 | 0.4389 | 0.4169 | -1.3 |
| 0.5–1.0 | 427 | 0.5974 | 0.5855 | -0.51 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.125 expected, 0.1233 observed
* top 3: 0.3288 expected, 0.3306 observed
* top 5: 0.4919 expected, 0.489 observed
* top 7: 0.6204 expected, 0.6128 observed
* top 10: 0.7591 expected, 0.7649 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3074 | 3.03742 | 0.20097 | 0.4795 / 0.4978 | 0.06717 / 0.06961 | 256571 |
| v47_calibrated | 3074 | 3.03742 | 0.20097 | 0.4795 / 0.4978 | 0.06717 / 0.06961 | 256571 |
| v49_smoothed_v51_base | 3074 | 2.95193 | 0.20101 | 0.4763 / 0.4891 | 0.06672 / 0.06608 | 256571 |
| dixon_coles | 3074 | 2.94969 | 0.2011 | 0.4756 / 0.481 | 0.06598 / 0.06283 | 256571 |
| bivariate_poisson | 3074 | 2.95323 | 0.2009 | 0.4743 / 0.4886 | 0.06419 / 0.06413 | 256571 |
| neg_binomial_dc | 3074 | 2.94987 | 0.20109 | 0.4733 / 0.4803 | 0.06643 / 0.06309 | 256571 |
| cell_recalibration | 3074 | 2.95469 | 0.20112 | 0.4746 / 0.4942 | 0.06356 / 0.06727 | 256571 |
| cell_recalibration_by_total_ml | 3074 | 2.95546 | 0.20121 | 0.4779 / 0.4938 | 0.06293 / 0.06858 | 256571 |
| league_total_hierarchical | 3074 | 2.96168 | 0.20111 | 0.4779 / 0.5002 | 0.0643 / 0.06896 | 256571 |
| subset_v51_base | 2119 | 2.96012 | 0.20239 | 0.4724 / 0.4857 | 0.06253 / 0.06408 | 144021 |
| v51_pooled_bugfix | 2119 | 2.96118 | 0.20238 | 0.4762 / 0.4858 | 0.06234 / 0.0647 | 144021 |
| history_poisson_only | 2048 | 3.01205 | 0.21089 | 0.4482 / 0.4937 | 0.05523 / 0.06592 | 139902 |
| elo_only | 2048 | 3.01535 | 0.21469 | 0.4478 / 0.4764 | 0.0531 / 0.06171 | 139902 |
| venue_only | 2046 | 3.03452 | 0.21181 | 0.455 / 0.5025 | 0.05254 / 0.06936 | 139580 |
| form_only | 2048 | 3.07472 | 0.21827 | 0.4331 / 0.5007 | 0.05041 / 0.06846 | 139902 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0793 (-0.1229 to -0.0391), 24 days; Bet 1 +0.13 (-0.00 to +0.26), 24 days
* v47_calibrated: log loss -0.0793 (-0.1229 to -0.0391), 24 days; Bet 1 +0.13 (-0.00 to +0.26), 24 days
* dixon_coles: log loss +0.0020 (-0.0008 to +0.0046), 24 days; Bet 1 -0.00 (-0.14 to +0.13), 24 days
* bivariate_poisson: log loss -0.0025 (-0.0066 to +0.0015), 24 days; Bet 1 -0.18 (-0.35 to -0.02), 24 days
* neg_binomial_dc: log loss +0.0021 (-0.0007 to +0.0047), 24 days; Bet 1 -0.03 (-0.23 to +0.14), 24 days
* cell_recalibration: log loss -0.0020 (-0.0063 to +0.0022), 24 days; Bet 1 -0.04 (-0.30 to +0.24), 24 days
* cell_recalibration_by_total_ml: log loss -0.0040 (-0.0074 to -0.0007), 24 days; Bet 1 -0.17 (-0.47 to +0.10), 24 days
* league_total_hierarchical: log loss -0.0127 (-0.0219 to -0.0047), 24 days; Bet 1 -0.06 (-0.38 to +0.28), 24 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0022 (-0.0057 to +0.0007), 24 days; Bet 1 +0.10 (-0.12 to +0.34), 24 days
* history_poisson_only (games with V51 evidence only): log loss -0.0687 (-0.0997 to -0.0408), 24 days; Bet 1 +0.90 (-0.16 to +2.25), 12 days
* elo_only (games with V51 evidence only): log loss -0.0733 (-0.1081 to -0.0428), 24 days; Bet 1 +0.53 (-0.71 to +1.96), 12 days
* venue_only (games with V51 evidence only): log loss -0.0895 (-0.1243 to -0.0599), 24 days; Bet 1 +0.42 (-0.84 to +1.70), 11 days
* form_only (games with V51 evidence only): log loss -0.1506 (-0.1939 to -0.1119), 24 days; Bet 1 -0.28 (-1.45 to +1.13), 12 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 705 | 2.94531 | 0.19567 | 0.5333 / 0.5218 | 0.06556 / 0.07426 | 39704 |
| v47_calibrated | 705 | 2.94531 | 0.19567 | 0.5333 / 0.5218 | 0.06556 / 0.07426 | 39704 |
| v49_smoothed_v51_base | 705 | 2.85975 | 0.19571 | 0.5319 / 0.5145 | 0.06737 / 0.07113 | 39704 |
| dixon_coles | 705 | 2.85745 | 0.19579 | 0.5319 / 0.5075 | 0.06803 / 0.06819 | 39704 |
| bivariate_poisson | 705 | 2.85671 | 0.19542 | 0.5291 / 0.5147 | 0.06571 / 0.0699 | 39704 |
| neg_binomial_dc | 705 | 2.85803 | 0.19579 | 0.5319 / 0.5077 | 0.06765 / 0.06862 | 39704 |
| cell_recalibration | 705 | 2.86186 | 0.19581 | 0.5234 / 0.516 | 0.06188 / 0.07296 | 39704 |
| cell_recalibration_by_total_ml | 705 | 2.86798 | 0.19592 | 0.5177 / 0.5152 | 0.06037 / 0.07403 | 39704 |
| league_total_hierarchical | 705 | 2.86311 | 0.19563 | 0.5277 / 0.5166 | 0.06702 / 0.07213 | 39704 |
| subset_v51_base | 688 | 2.86882 | 0.19628 | 0.5291 / 0.5127 | 0.06622 / 0.07106 | 39472 |
| v51_pooled_bugfix | 688 | 2.86932 | 0.19676 | 0.5189 / 0.5109 | 0.06602 / 0.07034 | 39472 |
| history_poisson_only | 688 | 2.90758 | 0.20656 | 0.5015 / 0.5171 | 0.06209 / 0.07142 | 39472 |
| elo_only | 688 | 2.91646 | 0.21 | 0.4985 / 0.5041 | 0.06293 / 0.06876 | 39472 |
| venue_only | 688 | 2.93474 | 0.20848 | 0.4826 / 0.5279 | 0.06227 / 0.07574 | 39472 |
| form_only | 688 | 2.94864 | 0.2077 | 0.484 / 0.5197 | 0.05376 / 0.0741 | 39472 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0650 (-0.1461 to -0.0083), 7 days; Bet 1 +0.13 (-0.32 to +0.67), 7 days
* v47_calibrated: log loss -0.0650 (-0.1461 to -0.0083), 7 days; Bet 1 +0.13 (-0.32 to +0.67), 7 days
* dixon_coles: log loss +0.0001 (-0.0038 to +0.0041), 7 days; Bet 1 +0.05 (-0.04 to +0.15), 7 days
* bivariate_poisson: log loss +0.0024 (-0.0043 to +0.0084), 7 days; Bet 1 -0.35 (-0.66 to -0.00), 7 days
* neg_binomial_dc: log loss -0.0010 (-0.0063 to +0.0037), 7 days; Bet 1 +0.18 (-0.18 to +0.55), 7 days
* cell_recalibration: log loss +0.0003 (-0.0055 to +0.0068), 7 days; Bet 1 -0.22 (-1.01 to +0.73), 7 days
* cell_recalibration_by_total_ml: log loss -0.0070 (-0.0114 to -0.0004), 7 days; Bet 1 -0.81 (-1.56 to +0.10), 7 days
* league_total_hierarchical: log loss -0.0009 (-0.0124 to +0.0128), 7 days; Bet 1 -0.03 (-0.54 to +0.56), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0005 (-0.0042 to +0.0034), 7 days; Bet 1 +0.17 (-0.01 to +0.35), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0306 (-0.0734 to +0.0244), 7 days; Bet 1 -0.74 (-2.50 to +1.36), 7 days
* elo_only (games with V51 evidence only): log loss -0.0361 (-0.0713 to +0.0089), 7 days; Bet 1 -0.76 (-2.39 to +0.83), 7 days
* venue_only (games with V51 evidence only): log loss -0.0700 (-0.1253 to -0.0045), 7 days; Bet 1 -1.10 (-3.14 to +1.26), 7 days
* form_only (games with V51 evidence only): log loss -0.0563 (-0.0869 to -0.0220), 7 days; Bet 1 -0.62 (-2.17 to +0.87), 7 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3779 | 3.02024 | 0.19998 | 0.4895 / 0.5023 | 0.06695 / 0.07023 | 296275 |
| v47_calibrated | 3779 | 3.02024 | 0.19998 | 0.4895 / 0.5023 | 0.06695 / 0.07023 | 296275 |
| v49_smoothed_v51_base | 3779 | 2.93474 | 0.20003 | 0.4866 / 0.4939 | 0.06681 / 0.06676 | 296275 |
| dixon_coles | 3779 | 2.93248 | 0.20011 | 0.4861 / 0.486 | 0.06626 / 0.06355 | 296275 |
| bivariate_poisson | 3779 | 2.93523 | 0.19988 | 0.4845 / 0.4935 | 0.06439 / 0.0649 | 296275 |
| neg_binomial_dc | 3779 | 2.93273 | 0.2001 | 0.4843 / 0.4854 | 0.06659 / 0.06383 | 296275 |
| cell_recalibration | 3779 | 2.93737 | 0.20013 | 0.4837 / 0.4983 | 0.06333 / 0.06804 | 296275 |
| cell_recalibration_by_total_ml | 3779 | 2.93914 | 0.20022 | 0.4853 / 0.4978 | 0.06258 / 0.06931 | 296275 |
| league_total_hierarchical | 3779 | 2.94329 | 0.20009 | 0.4872 / 0.5032 | 0.06466 / 0.06938 | 296275 |
| subset_v51_base | 2807 | 2.93774 | 0.20089 | 0.4863 / 0.4923 | 0.06333 / 0.06558 | 183493 |
| v51_pooled_bugfix | 2807 | 2.93866 | 0.201 | 0.4866 / 0.492 | 0.06313 / 0.06591 | 183493 |
| history_poisson_only | 2736 | 2.98578 | 0.2098 | 0.4616 / 0.4996 | 0.05674 / 0.06713 | 179374 |
| elo_only | 2736 | 2.99048 | 0.21351 | 0.4605 / 0.4833 | 0.05526 / 0.06326 | 179374 |
| venue_only | 2734 | 3.00941 | 0.21097 | 0.462 / 0.5089 | 0.05469 / 0.07077 | 179052 |
| form_only | 2736 | 3.04302 | 0.21561 | 0.4459 / 0.5055 | 0.05114 / 0.0697 | 179374 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0761 (-0.1155 to -0.0407), 31 days; Bet 1 +0.13 (-0.02 to +0.29), 31 days
* v47_calibrated: log loss -0.0761 (-0.1155 to -0.0407), 31 days; Bet 1 +0.13 (-0.02 to +0.29), 31 days
* dixon_coles: log loss +0.0016 (-0.0008 to +0.0038), 31 days; Bet 1 +0.01 (-0.11 to +0.11), 31 days
* bivariate_poisson: log loss -0.0014 (-0.0050 to +0.0021), 31 days; Bet 1 -0.22 (-0.37 to -0.08), 31 days
* neg_binomial_dc: log loss +0.0014 (-0.0011 to +0.0037), 31 days; Bet 1 +0.02 (-0.16 to +0.18), 31 days
* cell_recalibration: log loss -0.0015 (-0.0051 to +0.0021), 31 days; Bet 1 -0.08 (-0.35 to +0.22), 31 days
* cell_recalibration_by_total_ml: log loss -0.0047 (-0.0077 to -0.0017), 31 days; Bet 1 -0.32 (-0.63 to -0.02), 31 days
* league_total_hierarchical: log loss -0.0100 (-0.0178 to -0.0028), 31 days; Bet 1 -0.06 (-0.34 to +0.24), 31 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0018 (-0.0045 to +0.0007), 31 days; Bet 1 +0.11 (-0.05 to +0.30), 31 days
* history_poisson_only (games with V51 evidence only): log loss -0.0601 (-0.0868 to -0.0340), 31 days; Bet 1 +0.30 (-0.77 to +1.48), 19 days
* elo_only (games with V51 evidence only): log loss -0.0649 (-0.0936 to -0.0382), 31 days; Bet 1 +0.05 (-1.00 to +1.13), 19 days
* venue_only (games with V51 evidence only): log loss -0.0851 (-0.1159 to -0.0571), 31 days; Bet 1 -0.17 (-1.36 to +1.10), 18 days
* form_only (games with V51 evidence only): log loss -0.1293 (-0.1656 to -0.0948), 31 days; Bet 1 -0.40 (-1.35 to +0.61), 19 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 59909 | 3943 | 0.06582 | 0.06546 | +0.00 (+0.00 to +0.00), 32 days |
| calibrated_ranking (V47 grid) | development | 59909 | 3975 | 0.06635 | 0.06538 | -0.01 (-0.16 to +0.14), 32 days |
| uncertainty_adjusted | development | 59909 | 3908 | 0.06523 | 0.06499 | -0.07 (-0.28 to +0.14), 32 days |
| diversified (cap 2) | development | 59909 | 3746 | 0.06253 | 0.06129 | -0.43 (-0.78 to -0.11), 32 days |
| diversified (cap 3) | development | 59909 | 3976 | 0.06637 | 0.06505 | -0.01 (-0.15 to +0.12), 32 days |
| winning_margin_first | development | 59909 | 3816 | 0.0637 | 0.06304 | -0.17 (-0.52 to +0.17), 32 days |
| model_consensus | development | 59909 | 3919 | 0.06542 | 0.06527 | -0.05 (-0.21 to +0.09), 32 days |
| robust_max_min | development | 59909 | 3831 | 0.06395 | 0.06444 | -0.14 (-0.42 to +0.13), 32 days |
| top5_joint (live) | final | 10708 | 905 | 0.08452 | 0.07529 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 10708 | 889 | 0.08302 | 0.07522 | +0.09 (-0.40 to +0.66), 7 days |
| uncertainty_adjusted | final | 10708 | 881 | 0.08227 | 0.07487 | -0.17 (-0.53 to +0.20), 7 days |
| diversified (cap 2) | final | 10708 | 875 | 0.08171 | 0.07079 | -0.61 (-1.27 to -0.01), 7 days |
| diversified (cap 3) | final | 10708 | 914 | 0.08536 | 0.07493 | -0.01 (-0.31 to +0.25), 7 days |
| winning_margin_first | final | 10708 | 873 | 0.08153 | 0.07243 | -0.04 (-0.95 to +0.97), 7 days |
| model_consensus | final | 10708 | 892 | 0.0833 | 0.0751 | -0.09 (-0.34 to +0.19), 7 days |
| robust_max_min | final | 10708 | 862 | 0.0805 | 0.07441 | -0.36 (-0.54 to -0.18), 7 days |
| top5_joint (live) | all | 70617 | 4848 | 0.06865 | 0.06695 | +0.00 (+0.00 to +0.00), 39 days |
| calibrated_ranking (V47 grid) | all | 70617 | 4864 | 0.06888 | 0.06688 | +0.01 (-0.15 to +0.17), 39 days |
| uncertainty_adjusted | all | 70617 | 4789 | 0.06782 | 0.06649 | -0.08 (-0.27 to +0.10), 39 days |
| diversified (cap 2) | all | 70617 | 4621 | 0.06544 | 0.06273 | -0.46 (-0.78 to -0.18), 39 days |
| diversified (cap 3) | all | 70617 | 4890 | 0.06925 | 0.06654 | -0.01 (-0.13 to +0.11), 39 days |
| winning_margin_first | all | 70617 | 4689 | 0.0664 | 0.06447 | -0.15 (-0.49 to +0.18), 39 days |
| model_consensus | all | 70617 | 4811 | 0.06813 | 0.06676 | -0.06 (-0.19 to +0.07), 39 days |
| robust_max_min | all | 70617 | 4693 | 0.06646 | 0.06595 | -0.18 (-0.41 to +0.05), 39 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 28 | 11 | 1 / 2.037 | 4 / 3.645 | 0.0727 | +0.000 (+0.000 to +0.000), 28 days |
| big_v49_rule | final | 3 | 4 | 0 / 0.21 | 0 / 0.374 | 0.0701 | +0.000 (+0.000 to +0.000), 3 days |
| big_no_20_rule | all | 28 | 11 | 0 / 2.109 | 4 / 3.771 | 0.0753 | -0.036 (-0.107 to +0.000), 28 days |
| big_no_20_rule | final | 3 | 4 | 0 / 0.21 | 0 / 0.374 | 0.0701 | +0.000 (+0.000 to +0.000), 3 days |
| world_v49_rule | all | 39 | 0 | 4 / 4.969 | 7 / 8.819 | 0.1274 | +0.071 (-0.071 to +0.214), 28 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.995 | 0 / 1.756 | 0.1421 | +0.000 (+0.000 to +0.000), 3 days |
| world_no_20_rule | all | 39 | 0 | 4 / 5.015 | 8 / 8.871 | 0.1286 | +0.071 (-0.071 to +0.214), 28 days |
| world_no_20_rule | final | 7 | 0 | 0 / 1.005 | 0 / 1.764 | 0.1436 | +0.000 (+0.000 to +0.000), 3 days |
| world_8_books | all | 33 | 6 | 4 / 3.32 | 9 / 5.903 | 0.1006 | +0.043 (-0.087 to +0.174), 23 days |
| world_8_books | final | 5 | 2 | 1 / 0.554 | 2 / 0.989 | 0.1108 | +0.000 (+0.000 to +0.000), 1 days |
| world_reliability | all | 39 | 0 | 3 / 4.838 | 7 / 8.6 | 0.1241 | +0.036 (-0.071 to +0.179), 28 days |
| world_reliability | final | 7 | 0 | 0 / 0.96 | 0 / 1.702 | 0.1372 | +0.000 (+0.000 to +0.000), 3 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 39 | 0.10256 | 0.1274 | -2.48 (-10.57 to +7.94), 39 days |
| ranks 2-10 | 351 | 0.12251 | 0.11675 | +0.58 (-3.62 to +5.20), 39 days |
| ranks 11-100 | 3476 | 0.09753 | 0.09886 | -0.15 (-2.10 to +1.86), 39 days |
| rank 101+ | 255775 | 0.0679 | 0.06576 | +0.80 (-0.16 to +1.77), 38 days |

