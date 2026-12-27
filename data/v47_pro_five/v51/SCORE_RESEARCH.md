# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 4307 (2026-11-19 to 2026-12-27). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

4307 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 294.61 | 310 | 1.052 | 0.94 |
| 0-1 | 325.23 | 323 | 0.993 | -0.13 |
| 0-2 | 216.58 | 200 | 0.923 | -1.17 |
| 0-3 | 103.64 | 106 | 1.023 | 0.24 |
| 0-4 | 41.63 | 42 | 1.009 | 0.06 |
| 1-0 | 393.75 | 419 | 1.064 | 1.34 |
| 1-1 | 492.79 | 495 | 1.004 | 0.11 |
| 1-2 | 294.55 | 263 | 0.893 | -1.91 |
| 1-3 | 131.8 | 125 | 0.948 | -0.61 |
| 1-4 | 49.21 | 47 | 0.955 | -0.32 |
| 2-0 | 308.95 | 282 | 0.913 | -1.6 |
| 2-1 | 352.35 | 349 | 0.99 | -0.19 |
| 2-2 | 215.81 | 246 | 1.14 | 2.11 |
| 2-3 | 90.98 | 91 | 1.0 | 0.0 |
| 2-4 | 32.04 | 32 | 0.999 | -0.01 |
| 3-0 | 172.55 | 177 | 1.026 | 0.35 |
| 3-1 | 185.47 | 165 | 0.89 | -1.54 |
| 3-2 | 108.05 | 138 | 1.277 | 2.92 |
| 3-3 | 45.87 | 54 | 1.177 | 1.21 |
| 3-4 | 15.71 | 13 | 0.828 | -0.69 |
| 4-0 | 79.14 | 84 | 1.061 | 0.56 |
| 4-1 | 80.32 | 75 | 0.934 | -0.6 |
| 4-2 | 44.29 | 50 | 1.129 | 0.86 |
| 4-3 | 18.27 | 13 | 0.712 | -1.24 |
| 4-4 | 7.18 | 7 | 0.974 | -0.07 |
| other | 206.23 | 201 | 0.975 | -0.38 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 294.61 | 310 | 0.93 |
| 1 | 718.98 | 742 | 0.94 |
| 2 | 1018.32 | 977 | -1.48 |
| 3 | 923.08 | 895 | -1.04 |
| 4 | 653.85 | 662 | 0.35 |
| 5 | 376.19 | 399 | 1.23 |
| 6+ | 321.98 | 322 | 0.0 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 787.4 | 805 | 0.69 |
| draw 2-2+ | 269.28 | 307 | 2.37 |
| home by 1 | 873.98 | 921 | 1.78 |
| home by 2 | 544.49 | 498 | -2.13 |
| home by 3 | 270.82 | 264 | -0.43 |
| home by 4+ | 187.93 | 186 | -0.14 |
| away by 1 | 727.81 | 693 | -1.42 |
| away by 2 | 384.64 | 363 | -1.16 |
| away by 3 | 164.45 | 163 | -0.12 |
| away by 4+ | 96.2 | 107 | 1.11 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 516 | 0.2737 | 0.219 | -2.79 |
| 0.3–0.4 | 2512 | 0.3496 | 0.3432 | -0.68 |
| 0.4–0.5 | 852 | 0.4389 | 0.4178 | -1.24 |
| 0.5–1.0 | 427 | 0.5974 | 0.5855 | -0.51 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.125 expected, 0.1235 observed
* top 3: 0.3288 expected, 0.3302 observed
* top 5: 0.4919 expected, 0.4885 observed
* top 7: 0.6205 expected, 0.6125 observed
* top 10: 0.7591 expected, 0.7648 observed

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
| market_plain | 699 | 2.94911 | 0.19561 | 0.5308 / 0.5222 | 0.06561 / 0.0745 | 38513 |
| v47_calibrated | 699 | 2.94911 | 0.19561 | 0.5308 / 0.5222 | 0.06561 / 0.0745 | 38513 |
| v49_smoothed_v51_base | 699 | 2.86282 | 0.19566 | 0.5293 / 0.5149 | 0.06725 / 0.07136 | 38513 |
| dixon_coles | 699 | 2.86049 | 0.19574 | 0.5293 / 0.5079 | 0.0678 / 0.0684 | 38513 |
| bivariate_poisson | 699 | 2.8601 | 0.19537 | 0.5265 / 0.5151 | 0.06499 / 0.07014 | 38513 |
| neg_binomial_dc | 699 | 2.861 | 0.19574 | 0.5293 / 0.5081 | 0.06751 / 0.06883 | 38513 |
| cell_recalibration | 699 | 2.86491 | 0.19571 | 0.5207 / 0.5164 | 0.06149 / 0.07322 | 38513 |
| cell_recalibration_by_total_ml | 699 | 2.8709 | 0.1958 | 0.515 / 0.5156 | 0.06014 / 0.07427 | 38513 |
| league_total_hierarchical | 699 | 2.86604 | 0.1956 | 0.525 / 0.5172 | 0.06673 / 0.07242 | 38513 |
| subset_v51_base | 682 | 2.87205 | 0.19624 | 0.5264 / 0.5131 | 0.06606 / 0.07129 | 38281 |
| v51_pooled_bugfix | 682 | 2.87257 | 0.19674 | 0.5161 / 0.5114 | 0.06575 / 0.07058 | 38281 |
| history_poisson_only | 682 | 2.91168 | 0.20678 | 0.4985 / 0.5175 | 0.0611 / 0.07165 | 38281 |
| elo_only | 682 | 2.92006 | 0.21008 | 0.4971 / 0.5045 | 0.06275 / 0.06897 | 38281 |
| venue_only | 682 | 2.93891 | 0.20883 | 0.4809 / 0.5284 | 0.06154 / 0.07604 | 38281 |
| form_only | 682 | 2.95423 | 0.20822 | 0.4809 / 0.5199 | 0.05227 / 0.07418 | 38281 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0654 (-0.1466 to -0.0083), 7 days; Bet 1 +0.14 (-0.32 to +0.67), 7 days
* v47_calibrated: log loss -0.0654 (-0.1466 to -0.0083), 7 days; Bet 1 +0.14 (-0.32 to +0.67), 7 days
* dixon_coles: log loss +0.0002 (-0.0038 to +0.0041), 7 days; Bet 1 +0.05 (-0.05 to +0.15), 7 days
* bivariate_poisson: log loss +0.0022 (-0.0045 to +0.0084), 7 days; Bet 1 -0.37 (-0.68 to -0.02), 7 days
* neg_binomial_dc: log loss -0.0009 (-0.0063 to +0.0038), 7 days; Bet 1 +0.18 (-0.18 to +0.55), 7 days
* cell_recalibration: log loss +0.0003 (-0.0055 to +0.0068), 7 days; Bet 1 -0.23 (-1.01 to +0.73), 7 days
* cell_recalibration_by_total_ml: log loss -0.0070 (-0.0113 to -0.0004), 7 days; Bet 1 -0.81 (-1.57 to +0.10), 7 days
* league_total_hierarchical: log loss -0.0008 (-0.0124 to +0.0128), 7 days; Bet 1 -0.04 (-0.54 to +0.56), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0005 (-0.0043 to +0.0034), 7 days; Bet 1 +0.16 (-0.02 to +0.35), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0311 (-0.0743 to +0.0244), 7 days; Bet 1 -0.75 (-2.52 to +1.36), 7 days
* elo_only (games with V51 evidence only): log loss -0.0364 (-0.0718 to +0.0087), 7 days; Bet 1 -0.76 (-2.39 to +0.83), 7 days
* venue_only (games with V51 evidence only): log loss -0.0704 (-0.1257 to -0.0050), 7 days; Bet 1 -1.11 (-3.14 to +1.25), 7 days
* form_only (games with V51 evidence only): log loss -0.0575 (-0.0892 to -0.0221), 7 days; Bet 1 -0.66 (-2.20 to +0.86), 7 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3773 | 3.02106 | 0.19998 | 0.489 / 0.5023 | 0.06697 / 0.07025 | 295084 |
| v47_calibrated | 3773 | 3.02106 | 0.19998 | 0.489 / 0.5023 | 0.06697 / 0.07025 | 295084 |
| v49_smoothed_v51_base | 3773 | 2.93542 | 0.20002 | 0.4861 / 0.4939 | 0.06679 / 0.06677 | 295084 |
| dixon_coles | 3773 | 2.93317 | 0.20011 | 0.4856 / 0.486 | 0.06622 / 0.06356 | 295084 |
| bivariate_poisson | 3773 | 2.93598 | 0.19987 | 0.484 / 0.4935 | 0.06429 / 0.06492 | 295084 |
| neg_binomial_dc | 3773 | 2.9334 | 0.2001 | 0.4837 / 0.4855 | 0.06657 / 0.06384 | 295084 |
| cell_recalibration | 3773 | 2.93806 | 0.20011 | 0.4832 / 0.4983 | 0.06329 / 0.06805 | 295084 |
| cell_recalibration_by_total_ml | 3773 | 2.93979 | 0.20021 | 0.4848 / 0.4978 | 0.06256 / 0.06932 | 295084 |
| league_total_hierarchical | 3773 | 2.94396 | 0.20009 | 0.4866 / 0.5033 | 0.06462 / 0.06941 | 295084 |
| subset_v51_base | 2801 | 2.93867 | 0.20089 | 0.4855 / 0.4924 | 0.06327 / 0.06559 | 182302 |
| v51_pooled_bugfix | 2801 | 2.9396 | 0.20101 | 0.4859 / 0.492 | 0.06305 / 0.06593 | 182302 |
| history_poisson_only | 2730 | 2.98697 | 0.20987 | 0.4608 / 0.4997 | 0.05649 / 0.06715 | 178183 |
| elo_only | 2730 | 2.99154 | 0.21354 | 0.4601 / 0.4834 | 0.05517 / 0.06327 | 178183 |
| venue_only | 2728 | 3.01061 | 0.21106 | 0.4615 / 0.5089 | 0.05448 / 0.0708 | 177861 |
| form_only | 2730 | 3.04462 | 0.21576 | 0.4451 / 0.5055 | 0.05081 / 0.06969 | 178183 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0762 (-0.1156 to -0.0408), 31 days; Bet 1 +0.13 (-0.01 to +0.29), 31 days
* v47_calibrated: log loss -0.0762 (-0.1156 to -0.0408), 31 days; Bet 1 +0.13 (-0.01 to +0.29), 31 days
* dixon_coles: log loss +0.0016 (-0.0008 to +0.0039), 31 days; Bet 1 +0.01 (-0.11 to +0.11), 31 days
* bivariate_poisson: log loss -0.0014 (-0.0051 to +0.0020), 31 days; Bet 1 -0.22 (-0.37 to -0.08), 31 days
* neg_binomial_dc: log loss +0.0014 (-0.0011 to +0.0037), 31 days; Bet 1 +0.02 (-0.16 to +0.18), 31 days
* cell_recalibration: log loss -0.0015 (-0.0052 to +0.0021), 31 days; Bet 1 -0.08 (-0.35 to +0.21), 31 days
* cell_recalibration_by_total_ml: log loss -0.0047 (-0.0076 to -0.0017), 31 days; Bet 1 -0.32 (-0.63 to -0.02), 31 days
* league_total_hierarchical: log loss -0.0100 (-0.0178 to -0.0028), 31 days; Bet 1 -0.06 (-0.34 to +0.24), 31 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0018 (-0.0045 to +0.0007), 31 days; Bet 1 +0.11 (-0.05 to +0.30), 31 days
* history_poisson_only (games with V51 evidence only): log loss -0.0602 (-0.0870 to -0.0341), 31 days; Bet 1 +0.29 (-0.77 to +1.47), 19 days
* elo_only (games with V51 evidence only): log loss -0.0650 (-0.0938 to -0.0382), 31 days; Bet 1 +0.05 (-1.00 to +1.13), 19 days
* venue_only (games with V51 evidence only): log loss -0.0852 (-0.1160 to -0.0571), 31 days; Bet 1 -0.17 (-1.37 to +1.10), 18 days
* form_only (games with V51 evidence only): log loss -0.1296 (-0.1660 to -0.0952), 31 days; Bet 1 -0.42 (-1.36 to +0.60), 19 days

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
| top5_joint (live) | final | 10708 | 917 | 0.08564 | 0.07538 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 10708 | 900 | 0.08405 | 0.07531 | +0.08 (-0.41 to +0.65), 7 days |
| uncertainty_adjusted | final | 10708 | 896 | 0.08368 | 0.07495 | -0.15 (-0.52 to +0.23), 7 days |
| diversified (cap 2) | final | 10708 | 875 | 0.08171 | 0.07087 | -0.67 (-1.29 to -0.17), 7 days |
| diversified (cap 3) | final | 10708 | 926 | 0.08648 | 0.07502 | -0.01 (-0.31 to +0.25), 7 days |
| winning_margin_first | final | 10708 | 876 | 0.08181 | 0.0725 | -0.09 (-1.00 to +0.94), 7 days |
| model_consensus | final | 10708 | 900 | 0.08405 | 0.07519 | -0.12 (-0.37 to +0.17), 7 days |
| robust_max_min | final | 10708 | 876 | 0.08181 | 0.07449 | -0.35 (-0.53 to -0.17), 7 days |
| top5_joint (live) | all | 70617 | 4860 | 0.06882 | 0.06697 | +0.00 (+0.00 to +0.00), 39 days |
| calibrated_ranking (V47 grid) | all | 70617 | 4875 | 0.06903 | 0.06689 | +0.01 (-0.15 to +0.17), 39 days |
| uncertainty_adjusted | all | 70617 | 4804 | 0.06803 | 0.0665 | -0.08 (-0.27 to +0.11), 39 days |
| diversified (cap 2) | all | 70617 | 4621 | 0.06544 | 0.06275 | -0.47 (-0.78 to -0.20), 39 days |
| diversified (cap 3) | all | 70617 | 4902 | 0.06942 | 0.06656 | -0.01 (-0.13 to +0.11), 39 days |
| winning_margin_first | all | 70617 | 4692 | 0.06644 | 0.06448 | -0.16 (-0.50 to +0.17), 39 days |
| model_consensus | all | 70617 | 4819 | 0.06824 | 0.06677 | -0.07 (-0.19 to +0.06), 39 days |
| robust_max_min | all | 70617 | 4707 | 0.06666 | 0.06597 | -0.18 (-0.41 to +0.06), 39 days |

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
| rank 101+ | 254910 | 0.06781 | 0.06576 | +0.80 (-0.16 to +1.76), 38 days |

