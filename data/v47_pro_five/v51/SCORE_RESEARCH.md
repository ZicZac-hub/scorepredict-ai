# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 4651 (2026-11-19 to 2027-01-01). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

4651 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 321.24 | 336 | 1.046 | 0.86 |
| 0-1 | 353.35 | 356 | 1.008 | 0.15 |
| 0-2 | 234.54 | 209 | 0.891 | -1.73 |
| 0-3 | 111.96 | 120 | 1.072 | 0.78 |
| 0-4 | 44.9 | 44 | 0.98 | -0.14 |
| 1-0 | 428.03 | 456 | 1.065 | 1.43 |
| 1-1 | 533.07 | 546 | 1.024 | 0.6 |
| 1-2 | 317.8 | 283 | 0.89 | -2.03 |
| 1-3 | 141.96 | 136 | 0.958 | -0.51 |
| 1-4 | 52.96 | 50 | 0.944 | -0.41 |
| 2-0 | 334.42 | 306 | 0.915 | -1.63 |
| 2-1 | 379.85 | 379 | 0.998 | -0.05 |
| 2-2 | 232.08 | 260 | 1.12 | 1.88 |
| 2-3 | 97.72 | 98 | 1.003 | 0.03 |
| 2-4 | 34.41 | 33 | 0.959 | -0.24 |
| 3-0 | 185.98 | 187 | 1.006 | 0.08 |
| 3-1 | 199.27 | 178 | 0.893 | -1.55 |
| 3-2 | 115.89 | 146 | 1.26 | 2.84 |
| 3-3 | 49.15 | 58 | 1.18 | 1.27 |
| 3-4 | 16.85 | 14 | 0.831 | -0.7 |
| 4-0 | 84.91 | 90 | 1.06 | 0.56 |
| 4-1 | 85.98 | 81 | 0.942 | -0.54 |
| 4-2 | 47.38 | 51 | 1.076 | 0.53 |
| 4-3 | 19.55 | 13 | 0.665 | -1.48 |
| 4-4 | 7.69 | 7 | 0.91 | -0.25 |
| other | 220.07 | 214 | 0.972 | -0.43 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 321.24 | 336 | 0.85 |
| 1 | 781.37 | 812 | 1.2 |
| 2 | 1102.03 | 1061 | -1.41 |
| 3 | 995.58 | 969 | -0.95 |
| 4 | 703.12 | 708 | 0.2 |
| 5 | 403.54 | 426 | 1.17 |
| 6+ | 344.11 | 339 | -0.29 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 854.31 | 882 | 1.05 |
| draw 2-2+ | 289.35 | 325 | 2.16 |
| home by 1 | 944.97 | 996 | 1.86 |
| home by 2 | 587.21 | 537 | -2.22 |
| home by 3 | 291.07 | 280 | -0.67 |
| home by 4+ | 200.69 | 196 | -0.34 |
| away by 1 | 787.14 | 754 | -1.3 |
| away by 2 | 415.4 | 384 | -1.61 |
| away by 3 | 177.36 | 183 | 0.43 |
| away by 4+ | 103.49 | 114 | 1.05 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 577 | 0.2732 | 0.2114 | -3.34 |
| 0.3–0.4 | 2702 | 0.3496 | 0.3416 | -0.87 |
| 0.4–0.5 | 924 | 0.4389 | 0.4199 | -1.16 |
| 0.5–1.0 | 448 | 0.5972 | 0.5826 | -0.64 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1254 expected, 0.1256 observed
* top 3: 0.33 expected, 0.3311 observed
* top 5: 0.4936 expected, 0.4926 observed
* top 7: 0.6221 expected, 0.6169 observed
* top 10: 0.7606 expected, 0.7667 observed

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
| v51_pooled_bugfix | 2527 | 2.94467 | 0.20203 | 0.4852 / 0.4917 | 0.06358 / 0.06494 | 160981 |
| history_poisson_only | 2456 | 2.9918 | 0.2105 | 0.4577 / 0.4958 | 0.05667 / 0.06561 | 156862 |
| elo_only | 2456 | 2.99569 | 0.21392 | 0.4597 / 0.4823 | 0.05496 / 0.06281 | 156862 |
| venue_only | 2454 | 3.02394 | 0.21243 | 0.4682 / 0.5087 | 0.05393 / 0.07043 | 156540 |
| form_only | 2456 | 3.06046 | 0.21819 | 0.4467 / 0.5069 | 0.05057 / 0.06986 | 156862 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0681 (-0.1070 to -0.0341), 29 days; Bet 1 +0.16 (+0.01 to +0.32), 29 days
* v47_calibrated: log loss -0.0681 (-0.1070 to -0.0341), 29 days; Bet 1 +0.16 (+0.01 to +0.32), 29 days
* dixon_coles: log loss +0.0012 (-0.0013 to +0.0035), 29 days; Bet 1 +0.00 (-0.12 to +0.11), 29 days
* bivariate_poisson: log loss -0.0016 (-0.0054 to +0.0020), 29 days; Bet 1 -0.19 (-0.34 to -0.04), 29 days
* neg_binomial_dc: log loss +0.0010 (-0.0016 to +0.0035), 29 days; Bet 1 +0.00 (-0.18 to +0.17), 29 days
* cell_recalibration: log loss -0.0011 (-0.0050 to +0.0025), 29 days; Bet 1 -0.01 (-0.30 to +0.30), 29 days
* cell_recalibration_by_total_ml: log loss -0.0042 (-0.0073 to -0.0012), 29 days; Bet 1 -0.24 (-0.55 to +0.07), 29 days
* league_total_hierarchical: log loss -0.0103 (-0.0187 to -0.0028), 29 days; Bet 1 -0.05 (-0.35 to +0.27), 29 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0014 (-0.0043 to +0.0011), 29 days; Bet 1 +0.12 (-0.06 to +0.31), 29 days
* history_poisson_only (games with V51 evidence only): log loss -0.0613 (-0.0904 to -0.0348), 29 days; Bet 1 +0.63 (-0.37 to +1.76), 17 days
* elo_only (games with V51 evidence only): log loss -0.0650 (-0.0958 to -0.0368), 29 days; Bet 1 +0.25 (-0.78 to +1.42), 17 days
* venue_only (games with V51 evidence only): log loss -0.0919 (-0.1253 to -0.0625), 29 days; Bet 1 +0.13 (-0.90 to +1.23), 16 days
* form_only (games with V51 evidence only): log loss -0.1408 (-0.1799 to -0.1036), 29 days; Bet 1 -0.41 (-1.39 to +0.74), 17 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 619 | 2.99285 | 0.20065 | 0.5202 / 0.515 | 0.06523 / 0.07374 | 33358 |
| v47_calibrated | 619 | 2.99285 | 0.20065 | 0.5202 / 0.515 | 0.06523 / 0.07374 | 33358 |
| v49_smoothed_v51_base | 619 | 2.86696 | 0.2007 | 0.5267 / 0.5076 | 0.06715 / 0.07068 | 33358 |
| dixon_coles | 619 | 2.8621 | 0.20078 | 0.5267 / 0.5006 | 0.06784 / 0.06781 | 33358 |
| bivariate_poisson | 619 | 2.86802 | 0.20075 | 0.5283 / 0.5068 | 0.06319 / 0.06946 | 33358 |
| neg_binomial_dc | 619 | 2.86259 | 0.2008 | 0.5218 / 0.5007 | 0.06817 / 0.06814 | 33358 |
| cell_recalibration | 619 | 2.86984 | 0.20085 | 0.5186 / 0.5086 | 0.06385 / 0.07227 | 33358 |
| cell_recalibration_by_total_ml | 619 | 2.87376 | 0.20094 | 0.5089 / 0.5086 | 0.06094 / 0.07313 | 33358 |
| league_total_hierarchical | 619 | 2.87901 | 0.20089 | 0.5186 / 0.5105 | 0.06568 / 0.07206 | 33358 |
| subset_v51_base | 612 | 2.86513 | 0.20031 | 0.5278 / 0.5075 | 0.06729 / 0.07067 | 33291 |
| v51_pooled_bugfix | 612 | 2.86883 | 0.201 | 0.5196 / 0.5055 | 0.06578 / 0.06995 | 33291 |
| history_poisson_only | 610 | 2.90576 | 0.20777 | 0.4869 / 0.5006 | 0.0647 / 0.06872 | 33122 |
| elo_only | 610 | 2.91475 | 0.21462 | 0.4934 / 0.5008 | 0.06265 / 0.06882 | 33122 |
| venue_only | 610 | 2.93738 | 0.20899 | 0.4754 / 0.5128 | 0.06576 / 0.07354 | 33122 |
| form_only | 610 | 2.967 | 0.21254 | 0.4574 / 0.5077 | 0.05425 / 0.07353 | 33122 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.1141 (-0.1983 to -0.0348), 7 days; Bet 1 -0.11 (-0.25 to +0.02), 7 days
* v47_calibrated: log loss -0.1141 (-0.1983 to -0.0348), 7 days; Bet 1 -0.11 (-0.25 to +0.02), 7 days
* dixon_coles: log loss +0.0038 (-0.0012 to +0.0079), 7 days; Bet 1 +0.06 (-0.07 to +0.19), 7 days
* bivariate_poisson: log loss -0.0004 (-0.0057 to +0.0051), 7 days; Bet 1 -0.42 (-0.73 to -0.11), 7 days
* neg_binomial_dc: log loss +0.0029 (-0.0026 to +0.0076), 7 days; Bet 1 +0.11 (-0.04 to +0.25), 7 days
* cell_recalibration: log loss -0.0013 (-0.0070 to +0.0046), 7 days; Bet 1 -0.16 (-0.53 to +0.27), 7 days
* cell_recalibration_by_total_ml: log loss -0.0073 (-0.0139 to +0.0011), 7 days; Bet 1 -0.49 (-1.07 to +0.09), 7 days
* league_total_hierarchical: log loss -0.0152 (-0.0268 to -0.0073), 7 days; Bet 1 -0.23 (-0.94 to +0.37), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0034 (-0.0075 to +0.0004), 7 days; Bet 1 -0.00 (-0.14 to +0.14), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0393 (-0.0588 to -0.0228), 7 days; Bet 1 -1.07 (-2.86 to +0.55), 5 days
* elo_only (games with V51 evidence only): log loss -0.0413 (-0.0604 to -0.0186), 7 days; Bet 1 -0.63 (-2.29 to +0.89), 5 days
* venue_only (games with V51 evidence only): log loss -0.0852 (-0.1271 to -0.0429), 7 days; Bet 1 -1.16 (-3.76 to +1.52), 5 days
* form_only (games with V51 evidence only): log loss -0.1056 (-0.1316 to -0.0792), 7 days; Bet 1 -1.93 (-3.40 to -1.09), 5 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 4116 | 3.01604 | 0.20077 | 0.4922 / 0.504 | 0.06738 / 0.07052 | 307054 |
| v47_calibrated | 4116 | 3.01604 | 0.20077 | 0.4922 / 0.504 | 0.06738 / 0.07052 | 307054 |
| v49_smoothed_v51_base | 4116 | 2.92874 | 0.20081 | 0.4908 / 0.4956 | 0.06724 / 0.06706 | 307054 |
| dixon_coles | 4116 | 2.92635 | 0.20088 | 0.4903 / 0.4878 | 0.06669 / 0.06385 | 307054 |
| bivariate_poisson | 4116 | 2.9292 | 0.20068 | 0.4893 / 0.4952 | 0.06483 / 0.06523 | 307054 |
| neg_binomial_dc | 4116 | 2.92666 | 0.20088 | 0.4881 / 0.4873 | 0.06701 / 0.06413 | 307054 |
| cell_recalibration | 4116 | 2.93099 | 0.20088 | 0.4876 / 0.5 | 0.06411 / 0.06851 | 307054 |
| cell_recalibration_by_total_ml | 4116 | 2.93296 | 0.20096 | 0.4881 / 0.4996 | 0.0633 / 0.0698 | 307054 |
| league_total_hierarchical | 4116 | 2.93807 | 0.20089 | 0.4908 / 0.5046 | 0.06506 / 0.06968 | 307054 |
| subset_v51_base | 3139 | 2.92911 | 0.20174 | 0.4919 / 0.4947 | 0.0642 / 0.06611 | 194272 |
| v51_pooled_bugfix | 3139 | 2.92988 | 0.20182 | 0.4919 / 0.4944 | 0.06396 / 0.0658 | 194272 |
| history_poisson_only | 3066 | 2.97468 | 0.20996 | 0.4635 / 0.4967 | 0.05807 / 0.06615 | 189984 |
| elo_only | 3066 | 2.97959 | 0.21406 | 0.4664 / 0.486 | 0.0563 / 0.06386 | 189984 |
| venue_only | 3064 | 3.00671 | 0.21174 | 0.4696 / 0.5095 | 0.05599 / 0.07097 | 189662 |
| form_only | 3066 | 3.04186 | 0.21706 | 0.4488 / 0.5071 | 0.05121 / 0.0705 | 189984 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0770 (-0.1127 to -0.0461), 36 days; Bet 1 +0.11 (-0.02 to +0.24), 36 days
* v47_calibrated: log loss -0.0770 (-0.1127 to -0.0461), 36 days; Bet 1 +0.11 (-0.02 to +0.24), 36 days
* dixon_coles: log loss +0.0017 (-0.0005 to +0.0038), 36 days; Bet 1 +0.01 (-0.09 to +0.11), 36 days
* bivariate_poisson: log loss -0.0014 (-0.0046 to +0.0017), 36 days; Bet 1 -0.23 (-0.37 to -0.10), 36 days
* neg_binomial_dc: log loss +0.0014 (-0.0009 to +0.0035), 36 days; Bet 1 +0.02 (-0.13 to +0.17), 36 days
* cell_recalibration: log loss -0.0011 (-0.0045 to +0.0020), 36 days; Bet 1 -0.04 (-0.28 to +0.23), 36 days
* cell_recalibration_by_total_ml: log loss -0.0048 (-0.0078 to -0.0019), 36 days; Bet 1 -0.29 (-0.56 to -0.02), 36 days
* league_total_hierarchical: log loss -0.0112 (-0.0183 to -0.0048), 36 days; Bet 1 -0.08 (-0.35 to +0.20), 36 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0018 (-0.0041 to +0.0005), 36 days; Bet 1 +0.09 (-0.05 to +0.25), 36 days
* history_poisson_only (games with V51 evidence only): log loss -0.0570 (-0.0807 to -0.0342), 36 days; Bet 1 +0.25 (-0.69 to +1.24), 22 days
* elo_only (games with V51 evidence only): log loss -0.0604 (-0.0859 to -0.0367), 36 days; Bet 1 +0.05 (-0.91 to +1.02), 22 days
* venue_only (games with V51 evidence only): log loss -0.0906 (-0.1185 to -0.0645), 36 days; Bet 1 -0.18 (-1.18 to +0.87), 21 days
* form_only (games with V51 evidence only): log loss -0.1340 (-0.1667 to -0.1027), 36 days; Bet 1 -0.75 (-1.60 to +0.22), 22 days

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

