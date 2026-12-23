# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3895 (2026-11-19 to 2026-12-22). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3895 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 262.98 | 276 | 1.05 | 0.84 |
| 0-1 | 291.48 | 294 | 1.009 | 0.15 |
| 0-2 | 194.66 | 176 | 0.904 | -1.38 |
| 0-3 | 93.25 | 94 | 1.008 | 0.08 |
| 0-4 | 37.45 | 38 | 1.015 | 0.09 |
| 1-0 | 353.96 | 383 | 1.082 | 1.63 |
| 1-1 | 445.42 | 447 | 1.004 | 0.08 |
| 1-2 | 266.87 | 233 | 0.873 | -2.16 |
| 1-3 | 119.52 | 116 | 0.971 | -0.33 |
| 1-4 | 44.58 | 42 | 0.942 | -0.39 |
| 2-0 | 279.07 | 251 | 0.899 | -1.76 |
| 2-1 | 320.07 | 320 | 1.0 | -0.0 |
| 2-2 | 196.63 | 223 | 1.134 | 1.93 |
| 2-3 | 82.96 | 80 | 0.964 | -0.33 |
| 2-4 | 29.21 | 30 | 1.027 | 0.15 |
| 3-0 | 156.28 | 157 | 1.005 | 0.06 |
| 3-1 | 168.96 | 151 | 0.894 | -1.42 |
| 3-2 | 98.73 | 129 | 1.307 | 3.09 |
| 3-3 | 41.98 | 52 | 1.239 | 1.56 |
| 3-4 | 14.36 | 11 | 0.766 | -0.89 |
| 4-0 | 71.77 | 79 | 1.101 | 0.87 |
| 4-1 | 73.26 | 70 | 0.955 | -0.39 |
| 4-2 | 40.53 | 45 | 1.11 | 0.71 |
| 4-3 | 16.73 | 12 | 0.717 | -1.16 |
| 4-4 | 6.59 | 6 | 0.91 | -0.23 |
| other | 187.68 | 180 | 0.959 | -0.59 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 262.98 | 276 | 0.83 |
| 1 | 645.44 | 677 | 1.36 |
| 2 | 919.15 | 874 | -1.7 |
| 3 | 836.47 | 804 | -1.27 |
| 4 | 594.33 | 607 | 0.56 |
| 5 | 342.61 | 361 | 1.04 |
| 6+ | 294.02 | 296 | 0.12 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 708.4 | 723 | 0.61 |
| draw 2-2+ | 245.59 | 281 | 2.33 |
| home by 1 | 790.94 | 846 | 2.19 |
| home by 2 | 493.89 | 448 | -2.21 |
| home by 3 | 245.98 | 236 | -0.66 |
| home by 4+ | 170.93 | 168 | -0.23 |
| away by 1 | 656.92 | 621 | -1.54 |
| away by 2 | 347.26 | 327 | -1.14 |
| away by 3 | 148.41 | 146 | -0.2 |
| away by 4+ | 86.68 | 99 | 1.34 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 440 | 0.275 | 0.225 | -2.35 |
| 0.3–0.4 | 2293 | 0.3495 | 0.3415 | -0.81 |
| 0.4–0.5 | 779 | 0.4387 | 0.4134 | -1.43 |
| 0.5–1.0 | 383 | 0.5977 | 0.5744 | -0.94 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1245 expected, 0.1209 observed
* top 3: 0.3271 expected, 0.3261 observed
* top 5: 0.4897 expected, 0.4845 observed
* top 7: 0.6183 expected, 0.6092 observed
* top 10: 0.7574 expected, 0.7623 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2386 | 3.0106 | 0.19829 | 0.4904 / 0.4989 | 0.07269 / 0.07059 | 191461 |
| v47_calibrated | 2386 | 3.0106 | 0.19829 | 0.4904 / 0.4989 | 0.07269 / 0.07059 | 191461 |
| v49_smoothed_v51_base | 2386 | 2.94089 | 0.19839 | 0.4858 / 0.4897 | 0.07202 / 0.06683 | 191461 |
| dixon_coles | 2386 | 2.93829 | 0.19854 | 0.4837 / 0.4812 | 0.07098 / 0.06339 | 191461 |
| bivariate_poisson | 2386 | 2.94223 | 0.19824 | 0.4853 / 0.4889 | 0.06862 / 0.06481 | 191461 |
| neg_binomial_dc | 2386 | 2.93835 | 0.19854 | 0.482 / 0.4802 | 0.0719 / 0.06357 | 191461 |
| cell_recalibration | 2386 | 2.94462 | 0.19839 | 0.4816 / 0.4962 | 0.06744 / 0.06801 | 191461 |
| cell_recalibration_by_total_ml | 2386 | 2.94565 | 0.19854 | 0.4832 / 0.4955 | 0.06668 / 0.06942 | 191461 |
| league_total_hierarchical | 2386 | 2.94723 | 0.19839 | 0.4853 / 0.5026 | 0.06911 / 0.07051 | 191461 |
| subset_v51_base | 1448 | 2.94621 | 0.19822 | 0.4869 / 0.485 | 0.07072 / 0.06435 | 79479 |
| v51_pooled_bugfix | 1448 | 2.94716 | 0.19819 | 0.489 / 0.4856 | 0.07053 / 0.06431 | 79479 |
| history_poisson_only | 1377 | 2.99895 | 0.20837 | 0.4495 / 0.4921 | 0.06127 / 0.0658 | 75360 |
| elo_only | 1377 | 3.00358 | 0.21219 | 0.4517 / 0.4742 | 0.05877 / 0.06165 | 75360 |
| venue_only | 1377 | 3.01732 | 0.20897 | 0.4626 / 0.5014 | 0.0562 / 0.0695 | 75360 |
| form_only | 1377 | 3.06254 | 0.21515 | 0.4401 / 0.5024 | 0.05775 / 0.06954 | 75360 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0688 (-0.1153 to -0.0260), 19 days; Bet 1 +0.14 (-0.02 to +0.30), 19 days
* v47_calibrated: log loss -0.0688 (-0.1153 to -0.0260), 19 days; Bet 1 +0.14 (-0.02 to +0.30), 19 days
* dixon_coles: log loss +0.0029 (-0.0007 to +0.0059), 19 days; Bet 1 -0.04 (-0.21 to +0.13), 19 days
* bivariate_poisson: log loss -0.0014 (-0.0062 to +0.0031), 19 days; Bet 1 -0.22 (-0.42 to -0.05), 19 days
* neg_binomial_dc: log loss +0.0032 (-0.0001 to +0.0062), 19 days; Bet 1 -0.07 (-0.31 to +0.15), 19 days
* cell_recalibration: log loss -0.0026 (-0.0085 to +0.0026), 19 days; Bet 1 -0.12 (-0.42 to +0.20), 19 days
* cell_recalibration_by_total_ml: log loss -0.0044 (-0.0086 to -0.0003), 19 days; Bet 1 -0.15 (-0.43 to +0.12), 19 days
* league_total_hierarchical: log loss -0.0075 (-0.0147 to -0.0005), 19 days; Bet 1 +0.04 (-0.32 to +0.44), 19 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0021 (-0.0061 to +0.0013), 19 days; Bet 1 +0.09 (-0.17 to +0.37), 19 days
* history_poisson_only (games with V51 evidence only): log loss -0.0708 (-0.1067 to -0.0374), 19 days; Bet 1 +1.42 (-0.07 to +3.37), 7 days
* elo_only (games with V51 evidence only): log loss -0.0761 (-0.1181 to -0.0388), 19 days; Bet 1 +0.19 (-1.20 to +1.96), 7 days
* venue_only (games with V51 evidence only): log loss -0.0898 (-0.1291 to -0.0552), 19 days; Bet 1 +0.86 (-0.58 to +2.36), 7 days
* form_only (games with V51 evidence only): log loss -0.1549 (-0.2071 to -0.1075), 19 days; Bet 1 -0.39 (-1.56 to +0.77), 7 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 975 | 3.06708 | 0.20606 | 0.4687 / 0.5034 | 0.05478 / 0.0685 | 80006 |
| v47_calibrated | 975 | 3.06708 | 0.20606 | 0.4687 / 0.5034 | 0.05478 / 0.0685 | 80006 |
| v49_smoothed_v51_base | 975 | 2.94868 | 0.20595 | 0.4697 / 0.4963 | 0.0551 / 0.06556 | 80006 |
| dixon_coles | 975 | 2.94746 | 0.20587 | 0.4749 / 0.4896 | 0.05512 / 0.06277 | 80006 |
| bivariate_poisson | 975 | 2.94613 | 0.20579 | 0.4636 / 0.4969 | 0.05562 / 0.06391 | 80006 |
| neg_binomial_dc | 975 | 2.94791 | 0.20585 | 0.4718 / 0.4897 | 0.05405 / 0.06328 | 80006 |
| cell_recalibration | 975 | 2.9478 | 0.20623 | 0.4749 / 0.4975 | 0.05462 / 0.06731 | 80006 |
| cell_recalibration_by_total_ml | 975 | 2.94902 | 0.20612 | 0.48 / 0.4973 | 0.05485 / 0.0684 | 80006 |
| league_total_hierarchical | 975 | 2.96477 | 0.20612 | 0.4738 / 0.5002 | 0.05452 / 0.06619 | 80006 |
| subset_v51_base | 945 | 2.95546 | 0.20723 | 0.4646 / 0.4948 | 0.05448 / 0.0654 | 78915 |
| v51_pooled_bugfix | 945 | 2.95619 | 0.20749 | 0.4667 / 0.494 | 0.05538 / 0.06484 | 78915 |
| history_poisson_only | 945 | 3.00016 | 0.21275 | 0.4635 / 0.5052 | 0.04985 / 0.06747 | 78915 |
| elo_only | 945 | 2.99866 | 0.21556 | 0.4582 / 0.4876 | 0.04994 / 0.06335 | 78915 |
| venue_only | 943 | 3.02983 | 0.21502 | 0.4592 / 0.5144 | 0.04965 / 0.071 | 78593 |
| form_only | 945 | 3.06002 | 0.21942 | 0.4402 / 0.5045 | 0.04353 / 0.06865 | 78915 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0962 (-0.1829 to -0.0237), 7 days; Bet 1 +0.15 (-0.02 to +0.37), 7 days
* v47_calibrated: log loss -0.0962 (-0.1829 to -0.0237), 7 days; Bet 1 +0.15 (-0.02 to +0.37), 7 days
* dixon_coles: log loss -0.0010 (-0.0040 to +0.0019), 7 days; Bet 1 +0.07 (-0.03 to +0.18), 7 days
* bivariate_poisson: log loss -0.0016 (-0.0106 to +0.0067), 7 days; Bet 1 -0.04 (-0.35 to +0.26), 7 days
* neg_binomial_dc: log loss -0.0016 (-0.0046 to +0.0014), 7 days; Bet 1 +0.03 (-0.11 to +0.18), 7 days
* cell_recalibration: log loss +0.0010 (-0.0007 to +0.0022), 7 days; Bet 1 +0.35 (-0.18 to +0.95), 7 days
* cell_recalibration_by_total_ml: log loss -0.0010 (-0.0060 to +0.0044), 7 days; Bet 1 -0.03 (-0.86 to +0.64), 7 days
* league_total_hierarchical: log loss -0.0204 (-0.0450 to +0.0010), 7 days; Bet 1 -0.11 (-0.79 to +0.53), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0030 (-0.0071 to +0.0007), 7 days; Bet 1 +0.25 (+0.13 to +0.37), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0601 (-0.1058 to -0.0168), 7 days; Bet 1 +0.15 (-0.67 to +1.24), 7 days
* elo_only (games with V51 evidence only): log loss -0.0501 (-0.0980 to -0.0131), 7 days; Bet 1 +0.98 (-0.49 to +2.70), 7 days
* venue_only (games with V51 evidence only): log loss -0.0907 (-0.1452 to -0.0370), 7 days; Bet 1 -0.36 (-1.89 to +1.00), 6 days
* form_only (games with V51 evidence only): log loss -0.1153 (-0.1667 to -0.0766), 7 days; Bet 1 -0.26 (-1.83 to +1.93), 7 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3361 | 3.02698 | 0.20054 | 0.4841 / 0.5002 | 0.06741 / 0.06997 | 271467 |
| v47_calibrated | 3361 | 3.02698 | 0.20054 | 0.4841 / 0.5002 | 0.06741 / 0.06997 | 271467 |
| v49_smoothed_v51_base | 3361 | 2.94315 | 0.20059 | 0.4811 / 0.4916 | 0.06703 / 0.06646 | 271467 |
| dixon_coles | 3361 | 2.94095 | 0.20067 | 0.4811 / 0.4836 | 0.06631 / 0.06321 | 271467 |
| bivariate_poisson | 3361 | 2.94336 | 0.20043 | 0.479 / 0.4912 | 0.06479 / 0.06455 | 271467 |
| neg_binomial_dc | 3361 | 2.94112 | 0.20066 | 0.479 / 0.4829 | 0.06664 / 0.06349 | 271467 |
| cell_recalibration | 3361 | 2.94554 | 0.20066 | 0.4796 / 0.4966 | 0.06367 / 0.0678 | 271467 |
| cell_recalibration_by_total_ml | 3361 | 2.94663 | 0.20074 | 0.4823 / 0.496 | 0.06319 / 0.06912 | 271467 |
| league_total_hierarchical | 3361 | 2.95232 | 0.20063 | 0.482 / 0.5019 | 0.06481 / 0.06924 | 271467 |
| subset_v51_base | 2393 | 2.94986 | 0.20178 | 0.4781 / 0.4889 | 0.06263 / 0.06487 | 158394 |
| v51_pooled_bugfix | 2393 | 2.95073 | 0.20186 | 0.4802 / 0.4889 | 0.06298 / 0.06458 | 158394 |
| history_poisson_only | 2322 | 2.99944 | 0.21015 | 0.4552 / 0.4974 | 0.05543 / 0.06666 | 154275 |
| elo_only | 2322 | 3.00158 | 0.21356 | 0.4543 / 0.4797 | 0.05425 / 0.06252 | 154275 |
| venue_only | 2320 | 3.0224 | 0.21143 | 0.4612 / 0.5067 | 0.05285 / 0.07027 | 153953 |
| form_only | 2322 | 3.06152 | 0.21688 | 0.4401 / 0.5032 | 0.05047 / 0.06908 | 154275 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0762 (-0.1191 to -0.0383), 26 days; Bet 1 +0.14 (+0.02 to +0.27), 26 days
* v47_calibrated: log loss -0.0762 (-0.1191 to -0.0383), 26 days; Bet 1 +0.14 (+0.02 to +0.27), 26 days
* dixon_coles: log loss +0.0018 (-0.0008 to +0.0043), 26 days; Bet 1 -0.01 (-0.14 to +0.11), 26 days
* bivariate_poisson: log loss -0.0015 (-0.0056 to +0.0026), 26 days; Bet 1 -0.17 (-0.34 to -0.01), 26 days
* neg_binomial_dc: log loss +0.0019 (-0.0007 to +0.0043), 26 days; Bet 1 -0.04 (-0.23 to +0.12), 26 days
* cell_recalibration: log loss -0.0017 (-0.0058 to +0.0021), 26 days; Bet 1 +0.01 (-0.27 to +0.30), 26 days
* cell_recalibration_by_total_ml: log loss -0.0035 (-0.0069 to -0.0001), 26 days; Bet 1 -0.12 (-0.40 to +0.15), 26 days
* league_total_hierarchical: log loss -0.0110 (-0.0196 to -0.0029), 26 days; Bet 1 -0.00 (-0.31 to +0.33), 26 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0024 (-0.0055 to +0.0004), 26 days; Bet 1 +0.13 (-0.07 to +0.35), 26 days
* history_poisson_only (games with V51 evidence only): log loss -0.0679 (-0.0976 to -0.0397), 26 days; Bet 1 +0.79 (-0.14 to +1.91), 14 days
* elo_only (games with V51 evidence only): log loss -0.0691 (-0.1021 to -0.0396), 26 days; Bet 1 +0.58 (-0.52 to +1.79), 14 days
* venue_only (games with V51 evidence only): log loss -0.0900 (-0.1243 to -0.0601), 26 days; Bet 1 +0.30 (-0.74 to +1.42), 13 days
* form_only (games with V51 evidence only): log loss -0.1442 (-0.1855 to -0.1069), 26 days; Bet 1 -0.32 (-1.36 to +0.90), 14 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 51780 | 3455 | 0.06672 | 0.06531 | +0.00 (+0.00 to +0.00), 27 days |
| calibrated_ranking (V47 grid) | development | 51780 | 3474 | 0.06709 | 0.06523 | -0.03 (-0.21 to +0.14), 27 days |
| uncertainty_adjusted | development | 51780 | 3410 | 0.06586 | 0.06482 | -0.09 (-0.33 to +0.14), 27 days |
| diversified (cap 2) | development | 51780 | 3238 | 0.06253 | 0.06115 | -0.56 (-0.95 to -0.21), 27 days |
| diversified (cap 3) | development | 51780 | 3471 | 0.06703 | 0.06488 | -0.04 (-0.20 to +0.11), 27 days |
| winning_margin_first | development | 51780 | 3272 | 0.06319 | 0.06292 | -0.35 (-0.73 to +0.02), 27 days |
| model_consensus | development | 51780 | 3422 | 0.06609 | 0.06511 | -0.08 (-0.26 to +0.08), 27 days |
| robust_max_min | development | 51780 | 3345 | 0.0646 | 0.06426 | -0.15 (-0.47 to +0.16), 27 days |
| top5_joint (live) | final | 11332 | 705 | 0.06221 | 0.06813 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 11332 | 710 | 0.06265 | 0.06809 | +0.12 (-0.06 to +0.34), 7 days |
| uncertainty_adjusted | final | 11332 | 696 | 0.06142 | 0.06778 | -0.08 (-0.29 to +0.14), 7 days |
| diversified (cap 2) | final | 11332 | 716 | 0.06318 | 0.06391 | +0.09 (-0.31 to +0.55), 7 days |
| diversified (cap 3) | final | 11332 | 721 | 0.06363 | 0.06778 | +0.13 (-0.08 to +0.30), 7 days |
| winning_margin_first | final | 11332 | 762 | 0.06724 | 0.0655 | +0.74 (+0.17 to +1.23), 7 days |
| model_consensus | final | 11332 | 700 | 0.06177 | 0.06797 | -0.05 (-0.21 to +0.09), 7 days |
| robust_max_min | final | 11332 | 688 | 0.06071 | 0.06733 | -0.16 (-0.48 to +0.16), 7 days |
| top5_joint (live) | all | 63112 | 4160 | 0.06591 | 0.06582 | +0.00 (+0.00 to +0.00), 34 days |
| calibrated_ranking (V47 grid) | all | 63112 | 4184 | 0.06629 | 0.06574 | -0.00 (-0.15 to +0.14), 34 days |
| uncertainty_adjusted | all | 63112 | 4106 | 0.06506 | 0.06535 | -0.09 (-0.29 to +0.11), 34 days |
| diversified (cap 2) | all | 63112 | 3954 | 0.06265 | 0.06164 | -0.42 (-0.77 to -0.12), 34 days |
| diversified (cap 3) | all | 63112 | 4192 | 0.06642 | 0.06541 | -0.00 (-0.14 to +0.12), 34 days |
| winning_margin_first | all | 63112 | 4034 | 0.06392 | 0.06338 | -0.12 (-0.48 to +0.22), 34 days |
| model_consensus | all | 63112 | 4122 | 0.06531 | 0.06562 | -0.08 (-0.22 to +0.06), 34 days |
| robust_max_min | all | 63112 | 4033 | 0.0639 | 0.06481 | -0.15 (-0.42 to +0.12), 34 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 27 | 7 | 1 / 1.96 | 4 / 3.505 | 0.0726 | +0.000 (+0.000 to +0.000), 27 days |
| big_v49_rule | final | 5 | 2 | 0 / 0.328 | 0 / 0.582 | 0.0656 | +0.000 (+0.000 to +0.000), 5 days |
| big_no_20_rule | all | 27 | 7 | 0 / 2.031 | 4 / 3.631 | 0.0752 | -0.037 (-0.111 to +0.000), 27 days |
| big_no_20_rule | final | 5 | 2 | 0 / 0.364 | 0 / 0.644 | 0.0727 | +0.000 (+0.000 to +0.000), 5 days |
| world_v49_rule | all | 34 | 0 | 4 / 4.236 | 7 / 7.535 | 0.1246 | +0.074 (-0.074 to +0.222), 27 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.938 | 0 / 1.664 | 0.1341 | +0.000 (+0.000 to +0.000), 5 days |
| world_no_20_rule | all | 34 | 0 | 4 / 4.276 | 8 / 7.578 | 0.1258 | +0.074 (-0.074 to +0.222), 27 days |
| world_no_20_rule | final | 7 | 0 | 1 / 0.956 | 2 / 1.678 | 0.1366 | +0.200 (+0.000 to +0.600), 5 days |
| world_8_books | all | 28 | 6 | 3 / 2.767 | 7 / 4.915 | 0.0988 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 2 | 5 | 0 / 0.205 | 1 / 0.36 | 0.1023 | – |
| world_reliability | all | 34 | 0 | 3 / 4.134 | 7 / 7.353 | 0.1216 | +0.037 (-0.074 to +0.185), 27 days |
| world_reliability | final | 7 | 0 | 0 / 0.928 | 0 / 1.649 | 0.1326 | +0.000 (+0.000 to +0.000), 5 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 34 | 0.11765 | 0.1246 | -0.69 (-9.81 to +10.96), 34 days |
| ranks 2-10 | 306 | 0.12092 | 0.11384 | +0.71 (-3.75 to +5.63), 34 days |
| ranks 11-100 | 3026 | 0.09286 | 0.09613 | -0.34 (-2.37 to +1.65), 34 days |
| rank 101+ | 237328 | 0.06785 | 0.0655 | +0.46 (-0.52 to +1.49), 33 days |

