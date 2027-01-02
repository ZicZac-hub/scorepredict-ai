# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 4652 (2026-11-19 to 2027-01-01). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

4652 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 321.26 | 336 | 1.046 | 0.86 |
| 0-1 | 353.36 | 356 | 1.007 | 0.15 |
| 0-2 | 234.54 | 209 | 0.891 | -1.73 |
| 0-3 | 111.96 | 120 | 1.072 | 0.78 |
| 0-4 | 44.9 | 44 | 0.98 | -0.14 |
| 1-0 | 428.09 | 456 | 1.065 | 1.42 |
| 1-1 | 533.11 | 546 | 1.024 | 0.6 |
| 1-2 | 317.81 | 283 | 0.89 | -2.03 |
| 1-3 | 141.97 | 136 | 0.958 | -0.51 |
| 1-4 | 52.96 | 50 | 0.944 | -0.41 |
| 2-0 | 334.53 | 306 | 0.915 | -1.63 |
| 2-1 | 379.91 | 379 | 0.998 | -0.05 |
| 2-2 | 232.09 | 260 | 1.12 | 1.88 |
| 2-3 | 97.73 | 98 | 1.003 | 0.03 |
| 2-4 | 34.41 | 33 | 0.959 | -0.24 |
| 3-0 | 186.11 | 187 | 1.005 | 0.07 |
| 3-1 | 199.34 | 178 | 0.893 | -1.55 |
| 3-2 | 115.91 | 146 | 1.26 | 2.84 |
| 3-3 | 49.16 | 58 | 1.18 | 1.27 |
| 3-4 | 16.85 | 14 | 0.831 | -0.7 |
| 4-0 | 85.02 | 90 | 1.059 | 0.55 |
| 4-1 | 86.04 | 81 | 0.941 | -0.55 |
| 4-2 | 47.4 | 51 | 1.076 | 0.53 |
| 4-3 | 19.55 | 13 | 0.665 | -1.49 |
| 4-4 | 7.69 | 7 | 0.91 | -0.25 |
| other | 220.33 | 215 | 0.976 | -0.38 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 321.26 | 336 | 0.85 |
| 1 | 781.45 | 812 | 1.2 |
| 2 | 1102.18 | 1061 | -1.42 |
| 3 | 995.78 | 969 | -0.96 |
| 4 | 703.31 | 708 | 0.19 |
| 5 | 403.7 | 427 | 1.21 |
| 6+ | 344.31 | 339 | -0.3 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 854.37 | 882 | 1.05 |
| draw 2-2+ | 289.38 | 325 | 2.16 |
| home by 1 | 945.12 | 996 | 1.85 |
| home by 2 | 587.41 | 537 | -2.23 |
| home by 3 | 291.27 | 280 | -0.68 |
| home by 4+ | 201.04 | 197 | -0.29 |
| away by 1 | 787.17 | 754 | -1.3 |
| away by 2 | 415.41 | 384 | -1.61 |
| away by 3 | 177.36 | 183 | 0.43 |
| away by 4+ | 103.49 | 114 | 1.05 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 577 | 0.2732 | 0.2114 | -3.34 |
| 0.3–0.4 | 2702 | 0.3496 | 0.3416 | -0.87 |
| 0.4–0.5 | 924 | 0.4389 | 0.4199 | -1.16 |
| 0.5–1.0 | 449 | 0.5975 | 0.5835 | -0.62 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1254 expected, 0.1255 observed
* top 3: 0.33 expected, 0.331 observed
* top 5: 0.4936 expected, 0.4927 observed
* top 7: 0.6221 expected, 0.6169 observed
* top 10: 0.7606 expected, 0.7668 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3497 | 3.02015 | 0.20079 | 0.4873 / 0.502 | 0.06764 / 0.07013 | 273696 |
| v47_calibrated | 3497 | 3.02015 | 0.20079 | 0.4873 / 0.502 | 0.06764 / 0.07013 | 273696 |
| v49_smoothed_v51_base | 3497 | 2.93968 | 0.20083 | 0.4844 / 0.4935 | 0.06725 / 0.06661 | 273696 |
| dixon_coles | 3497 | 2.93772 | 0.2009 | 0.4838 / 0.4855 | 0.06655 / 0.06336 | 273696 |
| bivariate_poisson | 3497 | 2.94003 | 0.20067 | 0.4824 / 0.4931 | 0.06502 / 0.06472 | 273696 |
| neg_binomial_dc | 3497 | 2.938 | 0.20089 | 0.4821 / 0.4849 | 0.06687 / 0.06364 | 273696 |
| cell_recalibration | 3497 | 2.94181 | 0.20089 | 0.4821 / 0.4985 | 0.06414 / 0.06805 | 273696 |
| cell_recalibration_by_total_ml | 3497 | 2.94344 | 0.20097 | 0.4844 / 0.4979 | 0.06359 / 0.06939 | 273696 |
| league_total_hierarchical | 3497 | 2.94852 | 0.20089 | 0.4858 / 0.5035 | 0.06498 / 0.06939 | 273696 |
| subset_v51_base | 2527 | 2.9446 | 0.20209 | 0.4832 / 0.4916 | 0.06357 / 0.06517 | 160981 |
| v51_pooled_bugfix | 2527 | 2.94529 | 0.20215 | 0.4848 / 0.4921 | 0.06353 / 0.06532 | 160981 |
| history_poisson_only | 2456 | 3.00216 | 0.21213 | 0.4589 / 0.4906 | 0.05537 / 0.06437 | 156862 |
| elo_only | 2456 | 2.99569 | 0.21392 | 0.4597 / 0.4823 | 0.05496 / 0.06281 | 156862 |
| venue_only | 2454 | 3.05857 | 0.21602 | 0.4601 / 0.5133 | 0.04944 / 0.07275 | 156540 |
| form_only | 2456 | 3.07408 | 0.22014 | 0.4361 / 0.5085 | 0.0488 / 0.07063 | 156862 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0681 (-0.1070 to -0.0341), 29 days; Bet 1 +0.16 (+0.01 to +0.32), 29 days
* v47_calibrated: log loss -0.0681 (-0.1070 to -0.0341), 29 days; Bet 1 +0.16 (+0.01 to +0.32), 29 days
* dixon_coles: log loss +0.0012 (-0.0013 to +0.0035), 29 days; Bet 1 +0.00 (-0.12 to +0.11), 29 days
* bivariate_poisson: log loss -0.0016 (-0.0054 to +0.0020), 29 days; Bet 1 -0.19 (-0.34 to -0.04), 29 days
* neg_binomial_dc: log loss +0.0010 (-0.0016 to +0.0035), 29 days; Bet 1 +0.00 (-0.18 to +0.17), 29 days
* cell_recalibration: log loss -0.0011 (-0.0050 to +0.0025), 29 days; Bet 1 -0.01 (-0.30 to +0.30), 29 days
* cell_recalibration_by_total_ml: log loss -0.0042 (-0.0073 to -0.0012), 29 days; Bet 1 -0.24 (-0.55 to +0.07), 29 days
* league_total_hierarchical: log loss -0.0103 (-0.0187 to -0.0028), 29 days; Bet 1 -0.05 (-0.35 to +0.27), 29 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0017 (-0.0044 to +0.0007), 29 days; Bet 1 +0.06 (-0.10 to +0.26), 29 days
* history_poisson_only (games with V51 evidence only): log loss -0.0725 (-0.1016 to -0.0441), 29 days; Bet 1 +0.46 (-0.52 to +1.61), 17 days
* elo_only (games with V51 evidence only): log loss -0.0650 (-0.0958 to -0.0368), 29 days; Bet 1 +0.25 (-0.78 to +1.42), 17 days
* venue_only (games with V51 evidence only): log loss -0.1239 (-0.1597 to -0.0916), 29 days; Bet 1 -0.32 (-1.35 to +0.79), 16 days
* form_only (games with V51 evidence only): log loss -0.1536 (-0.1935 to -0.1153), 29 days; Bet 1 -0.50 (-1.63 to +0.76), 17 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 620 | 2.99211 | 0.20034 | 0.521 / 0.515 | 0.06523 / 0.07374 | 33358 |
| v47_calibrated | 620 | 2.99211 | 0.20034 | 0.521 / 0.515 | 0.06523 / 0.07374 | 33358 |
| v49_smoothed_v51_base | 620 | 2.8665 | 0.20039 | 0.5274 / 0.5076 | 0.06715 / 0.07068 | 33358 |
| dixon_coles | 620 | 2.86172 | 0.20047 | 0.5274 / 0.5006 | 0.06784 / 0.06781 | 33358 |
| bivariate_poisson | 620 | 2.86767 | 0.20043 | 0.529 / 0.5068 | 0.06319 / 0.06946 | 33358 |
| neg_binomial_dc | 620 | 2.8622 | 0.20048 | 0.5226 / 0.5007 | 0.06817 / 0.06814 | 33358 |
| cell_recalibration | 620 | 2.86939 | 0.20053 | 0.5194 / 0.5086 | 0.06385 / 0.07227 | 33358 |
| cell_recalibration_by_total_ml | 620 | 2.87329 | 0.20063 | 0.5097 / 0.5086 | 0.06094 / 0.07313 | 33358 |
| league_total_hierarchical | 620 | 2.87861 | 0.20058 | 0.5194 / 0.5105 | 0.06568 / 0.07206 | 33358 |
| subset_v51_base | 613 | 2.86466 | 0.19999 | 0.5285 / 0.5075 | 0.06729 / 0.07067 | 33291 |
| v51_pooled_bugfix | 613 | 2.86643 | 0.20036 | 0.5188 / 0.5061 | 0.06596 / 0.0703 | 33291 |
| history_poisson_only | 611 | 2.91401 | 0.20754 | 0.491 / 0.4976 | 0.06358 / 0.06812 | 33122 |
| elo_only | 611 | 2.91554 | 0.21433 | 0.4926 / 0.5006 | 0.06265 / 0.06882 | 33122 |
| venue_only | 611 | 2.96803 | 0.21006 | 0.4517 / 0.5185 | 0.06056 / 0.07699 | 33122 |
| form_only | 611 | 2.97648 | 0.21329 | 0.4468 / 0.5097 | 0.05401 / 0.07477 | 33122 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.1139 (-0.1983 to -0.0347), 7 days; Bet 1 -0.11 (-0.25 to +0.02), 7 days
* v47_calibrated: log loss -0.1139 (-0.1983 to -0.0347), 7 days; Bet 1 -0.11 (-0.25 to +0.02), 7 days
* dixon_coles: log loss +0.0037 (-0.0013 to +0.0079), 7 days; Bet 1 +0.06 (-0.07 to +0.19), 7 days
* bivariate_poisson: log loss -0.0007 (-0.0062 to +0.0051), 7 days; Bet 1 -0.42 (-0.73 to -0.11), 7 days
* neg_binomial_dc: log loss +0.0027 (-0.0028 to +0.0074), 7 days; Bet 1 +0.11 (-0.04 to +0.25), 7 days
* cell_recalibration: log loss -0.0013 (-0.0070 to +0.0045), 7 days; Bet 1 -0.16 (-0.53 to +0.27), 7 days
* cell_recalibration_by_total_ml: log loss -0.0073 (-0.0137 to +0.0011), 7 days; Bet 1 -0.49 (-1.07 to +0.09), 7 days
* league_total_hierarchical: log loss -0.0154 (-0.0269 to -0.0076), 7 days; Bet 1 -0.23 (-0.94 to +0.37), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0013 (-0.0053 to +0.0024), 7 days; Bet 1 +0.07 (-0.08 to +0.19), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0500 (-0.0697 to -0.0326), 7 days; Bet 1 -1.13 (-2.85 to +0.28), 5 days
* elo_only (games with V51 evidence only): log loss -0.0444 (-0.0607 to -0.0265), 7 days; Bet 1 -0.63 (-2.29 to +0.89), 5 days
* venue_only (games with V51 evidence only): log loss -0.1236 (-0.1808 to -0.0672), 7 days; Bet 1 -1.23 (-4.15 to +1.98), 5 days
* form_only (games with V51 evidence only): log loss -0.1145 (-0.1433 to -0.0858), 7 days; Bet 1 -2.05 (-3.78 to -0.85), 5 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 4117 | 3.01592 | 0.20072 | 0.4923 / 0.504 | 0.06738 / 0.07052 | 307054 |
| v47_calibrated | 4117 | 3.01592 | 0.20072 | 0.4923 / 0.504 | 0.06738 / 0.07052 | 307054 |
| v49_smoothed_v51_base | 4117 | 2.92866 | 0.20076 | 0.4909 / 0.4956 | 0.06724 / 0.06706 | 307054 |
| dixon_coles | 4117 | 2.92628 | 0.20084 | 0.4904 / 0.4878 | 0.06669 / 0.06385 | 307054 |
| bivariate_poisson | 4117 | 2.92913 | 0.20064 | 0.4894 / 0.4952 | 0.06483 / 0.06523 | 307054 |
| neg_binomial_dc | 4117 | 2.92659 | 0.20083 | 0.4882 / 0.4873 | 0.06701 / 0.06413 | 307054 |
| cell_recalibration | 4117 | 2.93091 | 0.20083 | 0.4877 / 0.5 | 0.06411 / 0.06851 | 307054 |
| cell_recalibration_by_total_ml | 4117 | 2.93287 | 0.20092 | 0.4882 / 0.4996 | 0.0633 / 0.0698 | 307054 |
| league_total_hierarchical | 4117 | 2.93799 | 0.20084 | 0.4909 / 0.5046 | 0.06506 / 0.06968 | 307054 |
| subset_v51_base | 3140 | 2.929 | 0.20168 | 0.492 / 0.4947 | 0.0642 / 0.06611 | 194272 |
| v51_pooled_bugfix | 3140 | 2.92989 | 0.2018 | 0.4914 / 0.4948 | 0.06395 / 0.06617 | 194272 |
| history_poisson_only | 3067 | 2.9846 | 0.21122 | 0.4653 / 0.492 | 0.0568 / 0.06503 | 189984 |
| elo_only | 3067 | 2.97972 | 0.214 | 0.4663 / 0.486 | 0.0563 / 0.06386 | 189984 |
| venue_only | 3065 | 3.04052 | 0.21483 | 0.4584 / 0.5144 | 0.05139 / 0.07349 | 189662 |
| form_only | 3067 | 3.05464 | 0.21878 | 0.4382 / 0.5087 | 0.04971 / 0.07135 | 189984 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0770 (-0.1126 to -0.0460), 36 days; Bet 1 +0.11 (-0.02 to +0.24), 36 days
* v47_calibrated: log loss -0.0770 (-0.1126 to -0.0460), 36 days; Bet 1 +0.11 (-0.02 to +0.24), 36 days
* dixon_coles: log loss +0.0017 (-0.0006 to +0.0038), 36 days; Bet 1 +0.01 (-0.09 to +0.11), 36 days
* bivariate_poisson: log loss -0.0015 (-0.0046 to +0.0016), 36 days; Bet 1 -0.23 (-0.37 to -0.10), 36 days
* neg_binomial_dc: log loss +0.0014 (-0.0010 to +0.0035), 36 days; Bet 1 +0.02 (-0.13 to +0.17), 36 days
* cell_recalibration: log loss -0.0011 (-0.0045 to +0.0020), 36 days; Bet 1 -0.04 (-0.28 to +0.23), 36 days
* cell_recalibration_by_total_ml: log loss -0.0048 (-0.0078 to -0.0019), 36 days; Bet 1 -0.29 (-0.56 to -0.02), 36 days
* league_total_hierarchical: log loss -0.0113 (-0.0183 to -0.0049), 36 days; Bet 1 -0.08 (-0.35 to +0.20), 36 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0016 (-0.0039 to +0.0004), 36 days; Bet 1 +0.07 (-0.08 to +0.22), 36 days
* history_poisson_only (games with V51 evidence only): log loss -0.0681 (-0.0921 to -0.0449), 36 days; Bet 1 +0.10 (-0.78 to +1.10), 22 days
* elo_only (games with V51 evidence only): log loss -0.0610 (-0.0862 to -0.0372), 36 days; Bet 1 +0.05 (-0.91 to +1.02), 22 days
* venue_only (games with V51 evidence only): log loss -0.1239 (-0.1545 to -0.0948), 36 days; Bet 1 -0.53 (-1.63 to +0.63), 21 days
* form_only (games with V51 evidence only): log loss -0.1460 (-0.1796 to -0.1139), 36 days; Bet 1 -0.85 (-1.82 to +0.21), 22 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 65885 | 4486 | 0.06809 | 0.06657 | +0.00 (+0.00 to +0.00), 37 days |
| calibrated_ranking (V47 grid) | development | 65885 | 4526 | 0.0687 | 0.06649 | +0.03 (-0.14 to +0.20), 37 days |
| uncertainty_adjusted | development | 65885 | 4441 | 0.06741 | 0.06611 | -0.07 (-0.25 to +0.10), 37 days |
| diversified (cap 2) | development | 65885 | 4212 | 0.06393 | 0.06237 | -0.54 (-0.90 to -0.24), 37 days |
| diversified (cap 3) | development | 65885 | 4503 | 0.06835 | 0.06617 | -0.04 (-0.17 to +0.09), 37 days |
| winning_margin_first | development | 65885 | 4404 | 0.06684 | 0.06413 | -0.07 (-0.44 to +0.27), 37 days |
| model_consensus | development | 65885 | 4453 | 0.06759 | 0.06637 | -0.06 (-0.20 to +0.07), 37 days |
| robust_max_min | development | 65885 | 4344 | 0.06593 | 0.06557 | -0.17 (-0.41 to +0.05), 37 days |
| top5_joint (live) | final | 13150 | 1026 | 0.07802 | 0.07362 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 13150 | 1000 | 0.07605 | 0.07355 | -0.16 (-0.30 to -0.02), 7 days |
| uncertainty_adjusted | final | 13150 | 1006 | 0.0765 | 0.07316 | -0.17 (-0.31 to -0.02), 7 days |
| diversified (cap 2) | final | 13150 | 968 | 0.07361 | 0.06907 | -0.54 (-1.22 to +0.09), 7 days |
| diversified (cap 3) | final | 13150 | 1059 | 0.08053 | 0.07323 | +0.17 (-0.09 to +0.45), 7 days |
| winning_margin_first | final | 13150 | 980 | 0.07452 | 0.07069 | -0.21 (-0.69 to +0.29), 7 days |
| model_consensus | final | 13150 | 1009 | 0.07673 | 0.07342 | -0.12 (-0.27 to +0.04), 7 days |
| robust_max_min | final | 13150 | 1024 | 0.07787 | 0.0726 | +0.09 (-0.21 to +0.39), 7 days |
| top5_joint (live) | all | 79035 | 5512 | 0.06974 | 0.06774 | +0.00 (+0.00 to +0.00), 44 days |
| calibrated_ranking (V47 grid) | all | 79035 | 5526 | 0.06992 | 0.06767 | +0.00 (-0.14 to +0.14), 44 days |
| uncertainty_adjusted | all | 79035 | 5447 | 0.06892 | 0.06728 | -0.09 (-0.25 to +0.07), 44 days |
| diversified (cap 2) | all | 79035 | 5180 | 0.06554 | 0.06348 | -0.54 (-0.85 to -0.27), 44 days |
| diversified (cap 3) | all | 79035 | 5562 | 0.07037 | 0.06734 | -0.01 (-0.12 to +0.11), 44 days |
| winning_margin_first | all | 79035 | 5384 | 0.06812 | 0.06522 | -0.10 (-0.41 to +0.21), 44 days |
| model_consensus | all | 79035 | 5462 | 0.06911 | 0.06755 | -0.07 (-0.19 to +0.05), 44 days |
| robust_max_min | all | 79035 | 5368 | 0.06792 | 0.06674 | -0.13 (-0.33 to +0.08), 44 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 31 | 13 | 1 / 2.246 | 4 / 4.024 | 0.0724 | +0.000 (+0.000 to +0.000), 31 days |
| big_v49_rule | final | 4 | 3 | 0 / 0.286 | 0 / 0.519 | 0.0715 | +0.000 (+0.000 to +0.000), 4 days |
| big_no_20_rule | all | 31 | 13 | 0 / 2.318 | 4 / 4.153 | 0.0748 | -0.032 (-0.097 to +0.000), 31 days |
| big_no_20_rule | final | 4 | 3 | 0 / 0.287 | 0 / 0.522 | 0.0718 | +0.000 (+0.000 to +0.000), 4 days |
| world_v49_rule | all | 44 | 0 | 4 / 5.647 | 7 / 9.995 | 0.1283 | +0.065 (-0.065 to +0.194), 31 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.988 | 0 / 1.719 | 0.1412 | +0.000 (+0.000 to +0.000), 4 days |
| world_no_20_rule | all | 44 | 0 | 4 / 5.693 | 8 / 10.047 | 0.1294 | +0.065 (-0.065 to +0.194), 31 days |
| world_no_20_rule | final | 7 | 0 | 0 / 0.988 | 0 / 1.719 | 0.1412 | +0.000 (+0.000 to +0.000), 4 days |
| world_8_books | all | 38 | 6 | 4 / 3.849 | 10 / 6.847 | 0.1013 | +0.038 (-0.077 to +0.154), 26 days |
| world_8_books | final | 7 | 0 | 1 / 0.793 | 2 / 1.417 | 0.1133 | +0.000 (+0.000 to +0.000), 4 days |
| world_reliability | all | 44 | 0 | 3 / 5.505 | 8 / 9.784 | 0.1251 | +0.032 (-0.065 to +0.129), 31 days |
| world_reliability | final | 7 | 0 | 0 / 0.951 | 1 / 1.696 | 0.1358 | +0.000 (+0.000 to +0.000), 4 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 44 | 0.09091 | 0.12833 | -3.74 (-10.98 to +5.56), 44 days |
| ranks 2-10 | 396 | 0.10859 | 0.1179 | -0.93 (-4.84 to +3.52), 44 days |
| ranks 11-100 | 3926 | 0.09603 | 0.10008 | -0.42 (-2.26 to +1.46), 44 days |
| rank 101+ | 264377 | 0.06841 | 0.066 | +0.86 (-0.05 to +1.84), 43 days |

