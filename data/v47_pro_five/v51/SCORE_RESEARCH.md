# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3060 (2026-11-19 to 2026-12-18). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3060 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 197.48 | 221 | 1.119 | 1.74 |
| 0-1 | 224.44 | 224 | 0.998 | -0.03 |
| 0-2 | 152.96 | 143 | 0.935 | -0.83 |
| 0-3 | 74.55 | 74 | 0.993 | -0.07 |
| 0-4 | 30.24 | 27 | 0.893 | -0.6 |
| 1-0 | 270.57 | 301 | 1.112 | 1.95 |
| 1-1 | 344.87 | 353 | 1.024 | 0.47 |
| 1-2 | 211.31 | 187 | 0.885 | -1.74 |
| 1-3 | 96.2 | 90 | 0.936 | -0.65 |
| 1-4 | 36.24 | 32 | 0.883 | -0.71 |
| 2-0 | 217.02 | 190 | 0.875 | -1.92 |
| 2-1 | 251.92 | 247 | 0.98 | -0.32 |
| 2-2 | 157.0 | 168 | 1.07 | 0.9 |
| 2-3 | 67.11 | 61 | 0.909 | -0.76 |
| 2-4 | 23.82 | 28 | 1.175 | 0.86 |
| 3-0 | 123.61 | 133 | 1.076 | 0.87 |
| 3-1 | 134.88 | 124 | 0.919 | -0.96 |
| 3-2 | 79.54 | 98 | 1.232 | 2.1 |
| 3-3 | 34.02 | 41 | 1.205 | 1.21 |
| 3-4 | 11.73 | 6 | 0.512 | -1.68 |
| 4-0 | 57.54 | 69 | 1.199 | 1.54 |
| 4-1 | 59.03 | 53 | 0.898 | -0.8 |
| 4-2 | 32.81 | 37 | 1.128 | 0.74 |
| 4-3 | 13.61 | 10 | 0.735 | -0.98 |
| 4-4 | 5.4 | 4 | 0.741 | -0.6 |
| other | 152.13 | 139 | 0.914 | -1.11 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 197.48 | 221 | 1.73 |
| 1 | 495.01 | 525 | 1.47 |
| 2 | 714.84 | 686 | -1.23 |
| 3 | 661.39 | 641 | -0.9 |
| 4 | 475.86 | 478 | 0.11 |
| 5 | 276.64 | 274 | -0.17 |
| 6+ | 238.77 | 235 | -0.25 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 542.34 | 574 | 1.5 |
| draw 2-2+ | 196.75 | 213 | 1.2 |
| home by 1 | 616.82 | 657 | 1.81 |
| home by 2 | 388.98 | 352 | -2.01 |
| home by 3 | 195.98 | 194 | -0.15 |
| home by 4+ | 137.89 | 142 | 0.36 |
| away by 1 | 515.63 | 481 | -1.67 |
| away by 2 | 276.1 | 265 | -0.7 |
| away by 3 | 119.42 | 112 | -0.69 |
| away by 4+ | 70.09 | 70 | -0.01 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 193 | 0.2787 | 0.1969 | -2.54 |
| 0.3–0.4 | 1927 | 0.3489 | 0.3363 | -1.17 |
| 0.4–0.5 | 620 | 0.4389 | 0.4258 | -0.66 |
| 0.5–1.0 | 320 | 0.5943 | 0.5781 | -0.6 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1221 expected, 0.1261 observed
* top 3: 0.3213 expected, 0.3278 observed
* top 5: 0.4823 expected, 0.4866 observed
* top 7: 0.6107 expected, 0.6088 observed
* top 10: 0.7513 expected, 0.765 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 1816 | 3.00261 | 0.19861 | 0.4945 / 0.5 | 0.07455 / 0.07157 | 145988 |
| v47_calibrated | 1816 | 3.00382 | 0.19868 | 0.4945 / 0.4928 | 0.07479 / 0.0688 | 145988 |
| v49_smoothed_v51_base | 1816 | 2.9428 | 0.19879 | 0.4884 / 0.4837 | 0.07375 / 0.06531 | 145988 |
| dixon_coles | 1816 | 2.94003 | 0.19893 | 0.4873 / 0.4754 | 0.07265 / 0.06218 | 145988 |
| bivariate_poisson | 1816 | 2.94411 | 0.19865 | 0.4884 / 0.4828 | 0.07061 / 0.06347 | 145988 |
| neg_binomial_dc | 1816 | 2.93973 | 0.19889 | 0.484 / 0.4751 | 0.07364 / 0.06281 | 145988 |
| cell_recalibration | 1816 | 2.9475 | 0.19889 | 0.4824 / 0.4939 | 0.06853 / 0.06675 | 145988 |
| cell_recalibration_by_total_ml | 1816 | 2.94898 | 0.19897 | 0.4846 / 0.493 | 0.06895 / 0.06839 | 145988 |
| league_total_hierarchical | 1816 | 2.94758 | 0.19879 | 0.4873 / 0.5013 | 0.07181 / 0.07023 | 145988 |
| subset_v51_base | 1768 | 2.93924 | 0.19701 | 0.4921 / 0.4835 | 0.07403 / 0.06532 | 142976 |
| v51_pooled_bugfix | 1768 | 2.94058 | 0.19707 | 0.4949 / 0.4838 | 0.07314 / 0.06537 | 142976 |
| history_poisson_only | 865 | 3.00891 | 0.21191 | 0.4601 / 0.4899 | 0.06506 / 0.06656 | 33923 |
| elo_only | 865 | 3.01431 | 0.21705 | 0.4532 / 0.4653 | 0.06305 / 0.05963 | 33923 |
| venue_only | 865 | 3.02134 | 0.21259 | 0.4566 / 0.4987 | 0.06391 / 0.06988 | 33923 |
| form_only | 865 | 3.07522 | 0.21916 | 0.4416 / 0.499 | 0.05483 / 0.07081 | 33923 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0639 (-0.1204 to -0.0180), 15 days; Bet 1 +0.16 (-0.01 to +0.33), 15 days
* v47_calibrated: log loss -0.0652 (-0.1215 to -0.0189), 15 days; Bet 1 +0.17 (-0.01 to +0.36), 15 days
* dixon_coles: log loss +0.0026 (-0.0014 to +0.0061), 15 days; Bet 1 -0.13 (-0.37 to +0.04), 15 days
* bivariate_poisson: log loss -0.0021 (-0.0073 to +0.0028), 15 days; Bet 1 -0.26 (-0.57 to -0.00), 15 days
* neg_binomial_dc: log loss +0.0030 (-0.0009 to +0.0065), 15 days; Bet 1 -0.17 (-0.49 to +0.11), 15 days
* cell_recalibration: log loss -0.0034 (-0.0103 to +0.0038), 15 days; Bet 1 -0.18 (-0.55 to +0.27), 15 days
* cell_recalibration_by_total_ml: log loss -0.0062 (-0.0118 to -0.0010), 15 days; Bet 1 -0.07 (-0.43 to +0.27), 15 days
* league_total_hierarchical: log loss -0.0063 (-0.0153 to +0.0028), 15 days; Bet 1 -0.05 (-0.55 to +0.44), 15 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0017 (-0.0042 to +0.0004), 15 days; Bet 1 +0.08 (-0.15 to +0.34), 15 days
* history_poisson_only (games with V51 evidence only): log loss -0.0770 (-0.1137 to -0.0410), 15 days; Bet 1 -4.12 (-4.12 to -4.12), 1 days
* elo_only (games with V51 evidence only): log loss -0.0839 (-0.1227 to -0.0475), 15 days; Bet 1 -2.33 (-2.33 to -2.33), 1 days
* venue_only (games with V51 evidence only): log loss -0.0939 (-0.1356 to -0.0549), 15 days; Bet 1 -4.65 (-4.65 to -4.65), 1 days
* form_only (games with V51 evidence only): log loss -0.1547 (-0.2041 to -0.1100), 15 days; Bet 1 -2.33 (-2.33 to -2.33), 1 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 710 | 2.99879 | 0.19902 | 0.4718 / 0.4981 | 0.06735 / 0.06777 | 48374 |
| v47_calibrated | 710 | 2.9995 | 0.19893 | 0.4718 / 0.4915 | 0.06745 / 0.06575 | 48374 |
| v49_smoothed_v51_base | 710 | 2.92158 | 0.19898 | 0.4676 / 0.4849 | 0.06656 / 0.0632 | 48374 |
| dixon_coles | 710 | 2.92114 | 0.19905 | 0.4662 / 0.4786 | 0.06632 / 0.06081 | 48374 |
| bivariate_poisson | 710 | 2.92404 | 0.19885 | 0.4718 / 0.4855 | 0.06493 / 0.06182 | 48374 |
| neg_binomial_dc | 710 | 2.92237 | 0.19911 | 0.4676 / 0.476 | 0.06673 / 0.05958 | 48374 |
| cell_recalibration | 710 | 2.92197 | 0.19864 | 0.4718 / 0.4913 | 0.06601 / 0.0669 | 48374 |
| cell_recalibration_by_total_ml | 710 | 2.92532 | 0.1988 | 0.4831 / 0.4917 | 0.06355 / 0.06904 | 48374 |
| league_total_hierarchical | 710 | 2.938 | 0.19907 | 0.4718 / 0.497 | 0.05937 / 0.0668 | 48374 |
| subset_v51_base | 709 | 2.92058 | 0.19909 | 0.4683 / 0.485 | 0.06663 / 0.06321 | 48328 |
| v51_pooled_bugfix | 709 | 2.92028 | 0.19913 | 0.4669 / 0.488 | 0.06779 / 0.06385 | 48328 |
| history_poisson_only | 686 | 2.97215 | 0.20637 | 0.4519 / 0.4947 | 0.06142 / 0.06491 | 47084 |
| elo_only | 686 | 2.97851 | 0.20726 | 0.4577 / 0.4779 | 0.05728 / 0.06138 | 47084 |
| venue_only | 685 | 2.99858 | 0.2074 | 0.4701 / 0.5031 | 0.05367 / 0.06857 | 47084 |
| form_only | 686 | 3.02396 | 0.21259 | 0.4519 / 0.4985 | 0.06189 / 0.067 | 47084 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0443 (-0.1076 to +0.0040), 7 days; Bet 1 -0.01 (-0.06 to +0.04), 7 days
* v47_calibrated: log loss -0.0449 (-0.1086 to +0.0026), 7 days; Bet 1 -0.02 (-0.14 to +0.06), 7 days
* dixon_coles: log loss -0.0023 (-0.0112 to +0.0045), 7 days; Bet 1 +0.09 (-0.04 to +0.21), 7 days
* bivariate_poisson: log loss -0.0044 (-0.0124 to +0.0033), 7 days; Bet 1 +0.19 (-0.10 to +0.46), 7 days
* neg_binomial_dc: log loss -0.0026 (-0.0115 to +0.0043), 7 days; Bet 1 +0.12 (-0.08 to +0.30), 7 days
* cell_recalibration: log loss -0.0006 (-0.0046 to +0.0045), 7 days; Bet 1 +0.26 (-0.11 to +0.68), 7 days
* cell_recalibration_by_total_ml: log loss -0.0031 (-0.0100 to +0.0058), 7 days; Bet 1 -0.52 (-1.38 to +0.11), 7 days
* league_total_hierarchical: log loss -0.0246 (-0.0466 to -0.0074), 7 days; Bet 1 -0.36 (-1.06 to +0.34), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0004 (-0.0061 to +0.0036), 7 days; Bet 1 +0.17 (-0.06 to +0.38), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0505 (-0.1142 to -0.0014), 7 days; Bet 1 -1.59 (-2.29 to -0.88), 2 days
* elo_only (games with V51 evidence only): log loss -0.0549 (-0.1199 to -0.0059), 7 days; Bet 1 -2.62 (-3.78 to -1.47), 2 days
* venue_only (games with V51 evidence only): log loss -0.0803 (-0.1505 to -0.0256), 7 days; Bet 1 -2.92 (-4.05 to -1.80), 2 days
* form_only (games with V51 evidence only): log loss -0.1157 (-0.2004 to -0.0566), 7 days; Bet 1 -2.21 (-3.91 to -0.51), 2 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2526 | 3.00153 | 0.19873 | 0.4881 / 0.4995 | 0.07276 / 0.07062 | 194362 |
| v47_calibrated | 2526 | 3.00261 | 0.19875 | 0.4881 / 0.4924 | 0.07297 / 0.06804 | 194362 |
| v49_smoothed_v51_base | 2526 | 2.93684 | 0.19884 | 0.4826 / 0.484 | 0.07196 / 0.06478 | 194362 |
| dixon_coles | 2526 | 2.93472 | 0.19896 | 0.4814 / 0.4763 | 0.07107 / 0.06184 | 194362 |
| bivariate_poisson | 2526 | 2.93847 | 0.1987 | 0.4838 / 0.4836 | 0.0692 / 0.06306 | 194362 |
| neg_binomial_dc | 2526 | 2.93485 | 0.19895 | 0.4794 / 0.4753 | 0.07192 / 0.06201 | 194362 |
| cell_recalibration | 2526 | 2.94033 | 0.19882 | 0.4794 / 0.4932 | 0.0679 / 0.06679 | 194362 |
| cell_recalibration_by_total_ml | 2526 | 2.94233 | 0.19892 | 0.4842 / 0.4926 | 0.06761 / 0.06855 | 194362 |
| league_total_hierarchical | 2526 | 2.94489 | 0.19887 | 0.483 / 0.5001 | 0.06871 / 0.06938 | 194362 |
| subset_v51_base | 2477 | 2.9339 | 0.1976 | 0.4853 / 0.4839 | 0.07216 / 0.06478 | 191304 |
| v51_pooled_bugfix | 2477 | 2.93477 | 0.19766 | 0.4869 / 0.485 | 0.07179 / 0.06499 | 191304 |
| history_poisson_only | 1551 | 2.99265 | 0.20946 | 0.4565 / 0.492 | 0.06295 / 0.0656 | 81007 |
| elo_only | 1551 | 2.99848 | 0.21272 | 0.4552 / 0.4709 | 0.0597 / 0.06065 | 81007 |
| venue_only | 1550 | 3.01128 | 0.2103 | 0.4626 / 0.5007 | 0.05796 / 0.06912 | 81007 |
| form_only | 1551 | 3.05255 | 0.21626 | 0.4462 / 0.4988 | 0.05893 / 0.0686 | 81007 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0577 (-0.1013 to -0.0201), 22 days; Bet 1 +0.10 (-0.01 to +0.23), 22 days
* v47_calibrated: log loss -0.0587 (-0.1023 to -0.0215), 22 days; Bet 1 +0.11 (-0.02 to +0.26), 22 days
* dixon_coles: log loss +0.0011 (-0.0030 to +0.0045), 22 days; Bet 1 -0.06 (-0.24 to +0.07), 22 days
* bivariate_poisson: log loss -0.0028 (-0.0072 to +0.0014), 22 days; Bet 1 -0.11 (-0.38 to +0.10), 22 days
* neg_binomial_dc: log loss +0.0012 (-0.0029 to +0.0047), 22 days; Bet 1 -0.08 (-0.32 to +0.14), 22 days
* cell_recalibration: log loss -0.0025 (-0.0074 to +0.0026), 22 days; Bet 1 -0.04 (-0.35 to +0.29), 22 days
* cell_recalibration_by_total_ml: log loss -0.0052 (-0.0098 to -0.0005), 22 days; Bet 1 -0.21 (-0.59 to +0.11), 22 days
* league_total_hierarchical: log loss -0.0121 (-0.0224 to -0.0032), 22 days; Bet 1 -0.15 (-0.57 to +0.24), 22 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0013 (-0.0038 to +0.0009), 22 days; Bet 1 +0.11 (-0.07 to +0.29), 22 days
* history_poisson_only (games with V51 evidence only): log loss -0.0686 (-0.1004 to -0.0363), 22 days; Bet 1 -2.43 (-4.12 to -0.88), 3 days
* elo_only (games with V51 evidence only): log loss -0.0747 (-0.1084 to -0.0433), 22 days; Bet 1 -2.53 (-3.78 to -1.47), 3 days
* venue_only (games with V51 evidence only): log loss -0.0896 (-0.1252 to -0.0553), 22 days; Bet 1 -3.50 (-4.65 to -1.80), 3 days
* form_only (games with V51 evidence only): log loss -0.1423 (-0.1847 to -0.1028), 22 days; Bet 1 -2.25 (-3.91 to -0.51), 3 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 43199 | 2941 | 0.06808 | 0.06351 | +0.00 (+0.00 to +0.00), 23 days |
| calibrated_ranking (V47 grid) | development | 43199 | 2966 | 0.06866 | 0.06342 | +0.01 (-0.17 to +0.19), 23 days |
| uncertainty_adjusted | development | 43199 | 2927 | 0.06776 | 0.06308 | -0.04 (-0.31 to +0.23), 23 days |
| diversified (cap 2) | development | 43199 | 2789 | 0.06456 | 0.05949 | -0.50 (-0.99 to -0.08), 23 days |
| diversified (cap 3) | development | 43199 | 2962 | 0.06857 | 0.0631 | -0.06 (-0.24 to +0.12), 23 days |
| winning_margin_first | development | 43199 | 2801 | 0.06484 | 0.06114 | -0.32 (-0.71 to +0.08), 23 days |
| model_consensus | development | 43199 | 2913 | 0.06743 | 0.06334 | -0.12 (-0.32 to +0.06), 23 days |
| robust_max_min | development | 43199 | 2862 | 0.06625 | 0.06255 | -0.17 (-0.51 to +0.18), 23 days |
| top5_joint (live) | final | 11125 | 718 | 0.06454 | 0.06493 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 11125 | 716 | 0.06436 | 0.06487 | -0.04 (-0.15 to +0.04), 7 days |
| uncertainty_adjusted | final | 11125 | 695 | 0.06247 | 0.06453 | -0.13 (-0.47 to +0.27), 7 days |
| diversified (cap 2) | final | 11125 | 657 | 0.05906 | 0.06088 | -0.36 (-0.93 to +0.24), 7 days |
| diversified (cap 3) | final | 11125 | 714 | 0.06418 | 0.06455 | +0.03 (-0.20 to +0.29), 7 days |
| winning_margin_first | final | 11125 | 709 | 0.06373 | 0.06252 | +0.04 (-0.38 to +0.47), 7 days |
| model_consensus | final | 11125 | 710 | 0.06382 | 0.06476 | +0.04 (-0.14 to +0.21), 7 days |
| robust_max_min | final | 11125 | 691 | 0.06211 | 0.06397 | -0.10 (-0.52 to +0.38), 7 days |
| top5_joint (live) | all | 54324 | 3659 | 0.06736 | 0.0638 | +0.00 (+0.00 to +0.00), 30 days |
| calibrated_ranking (V47 grid) | all | 54324 | 3682 | 0.06778 | 0.06372 | -0.00 (-0.14 to +0.14), 30 days |
| uncertainty_adjusted | all | 54324 | 3622 | 0.06667 | 0.06338 | -0.06 (-0.28 to +0.16), 30 days |
| diversified (cap 2) | all | 54324 | 3446 | 0.06343 | 0.05977 | -0.46 (-0.87 to -0.11), 30 days |
| diversified (cap 3) | all | 54324 | 3676 | 0.06767 | 0.0634 | -0.04 (-0.19 to +0.11), 30 days |
| winning_margin_first | all | 54324 | 3510 | 0.06461 | 0.06142 | -0.23 (-0.56 to +0.08), 30 days |
| model_consensus | all | 54324 | 3623 | 0.06669 | 0.06363 | -0.08 (-0.25 to +0.06), 30 days |
| robust_max_min | all | 54324 | 3553 | 0.0654 | 0.06284 | -0.15 (-0.44 to +0.13), 30 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 23 | 7 | 1 / 1.64 | 4 / 2.952 | 0.0713 | +0.000 (+0.000 to +0.000), 23 days |
| big_v49_rule | final | 5 | 2 | 0 / 0.37 | 0 / 0.67 | 0.0741 | +0.000 (+0.000 to +0.000), 5 days |
| big_no_20_rule | all | 23 | 7 | 0 / 1.694 | 4 / 3.045 | 0.0736 | -0.043 (-0.130 to +0.000), 23 days |
| big_no_20_rule | final | 5 | 2 | 0 / 0.393 | 0 / 0.701 | 0.0785 | +0.000 (+0.000 to +0.000), 5 days |
| world_v49_rule | all | 30 | 0 | 4 / 3.297 | 8 / 5.908 | 0.1099 | +0.087 (-0.087 to +0.261), 23 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.787 | 2 / 1.394 | 0.1125 | +0.000 (+0.000 to +0.000), 5 days |
| world_no_20_rule | all | 30 | 0 | 3 / 3.327 | 7 / 5.954 | 0.1109 | +0.043 (-0.087 to +0.174), 23 days |
| world_no_20_rule | final | 7 | 0 | 0 / 0.803 | 2 / 1.412 | 0.1147 | +0.000 (+0.000 to +0.000), 5 days |
| world_8_books | all | 28 | 2 | 2 / 2.532 | 4 / 4.548 | 0.0904 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 6 | 1 | 0 / 0.56 | 1 / 0.989 | 0.0933 | +0.000 (+0.000 to +0.000), 4 days |
| world_reliability | all | 30 | 0 | 3 / 3.211 | 7 / 5.753 | 0.107 | +0.043 (-0.087 to +0.174), 23 days |
| world_reliability | final | 7 | 0 | 0 / 0.754 | 1 / 1.342 | 0.1077 | +0.000 (+0.000 to +0.000), 5 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 30 | 0.13333 | 0.10989 | +2.34 (-7.91 to +15.65), 30 days |
| ranks 2-10 | 270 | 0.12222 | 0.10089 | +2.13 (-3.14 to +8.02), 30 days |
| ranks 11-100 | 2666 | 0.0964 | 0.08719 | +0.87 (-1.35 to +3.19), 30 days |
| rank 101+ | 171533 | 0.07329 | 0.06374 | +0.85 (-0.34 to +2.18), 29 days |

