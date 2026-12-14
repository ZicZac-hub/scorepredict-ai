# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3190 (2026-11-19 to 2026-12-13). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3190 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 209.64 | 235 | 1.121 | 1.82 |
| 0-1 | 235.6 | 246 | 1.044 | 0.71 |
| 0-2 | 158.95 | 141 | 0.887 | -1.47 |
| 0-3 | 76.78 | 75 | 0.977 | -0.21 |
| 0-4 | 30.98 | 24 | 0.775 | -1.27 |
| 1-0 | 285.75 | 312 | 1.092 | 1.64 |
| 1-1 | 361.14 | 386 | 1.069 | 1.39 |
| 1-2 | 219.35 | 199 | 0.907 | -1.43 |
| 1-3 | 99.09 | 95 | 0.959 | -0.42 |
| 1-4 | 37.12 | 31 | 0.835 | -1.02 |
| 2-0 | 227.6 | 194 | 0.852 | -2.33 |
| 2-1 | 262.56 | 261 | 0.994 | -0.1 |
| 2-2 | 162.84 | 167 | 1.026 | 0.33 |
| 2-3 | 69.2 | 59 | 0.853 | -1.24 |
| 2-4 | 24.46 | 27 | 1.104 | 0.52 |
| 3-0 | 128.51 | 131 | 1.019 | 0.23 |
| 3-1 | 139.85 | 131 | 0.937 | -0.77 |
| 3-2 | 82.3 | 103 | 1.252 | 2.32 |
| 3-3 | 35.09 | 42 | 1.197 | 1.17 |
| 3-4 | 12.11 | 7 | 0.578 | -1.47 |
| 4-0 | 59.21 | 69 | 1.165 | 1.3 |
| 4-1 | 60.79 | 55 | 0.905 | -0.75 |
| 4-2 | 33.8 | 39 | 1.154 | 0.9 |
| 4-3 | 14.06 | 9 | 0.64 | -1.35 |
| 4-4 | 5.62 | 4 | 0.712 | -0.68 |
| other | 157.6 | 148 | 0.939 | -0.8 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 209.64 | 235 | 1.81 |
| 1 | 521.35 | 558 | 1.75 |
| 2 | 747.69 | 721 | -1.12 |
| 3 | 687.2 | 666 | -0.91 |
| 4 | 491.97 | 486 | -0.29 |
| 5 | 284.87 | 280 | -0.3 |
| 6+ | 247.27 | 244 | -0.22 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 570.78 | 621 | 2.32 |
| draw 2-2+ | 203.94 | 213 | 0.66 |
| home by 1 | 645.99 | 685 | 1.72 |
| home by 2 | 405.72 | 366 | -2.11 |
| home by 3 | 203.11 | 193 | -0.73 |
| home by 4+ | 141.48 | 149 | 0.65 |
| away by 1 | 537.42 | 514 | -1.11 |
| away by 2 | 285.81 | 267 | -1.17 |
| away by 3 | 122.9 | 114 | -0.82 |
| away by 4+ | 72.83 | 68 | -0.57 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 228 | 0.2781 | 0.2018 | -2.57 |
| 0.3–0.4 | 2006 | 0.3492 | 0.3265 | -2.13 |
| 0.4–0.5 | 639 | 0.4383 | 0.421 | -0.89 |
| 0.5–1.0 | 317 | 0.5927 | 0.5899 | -0.1 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1226 expected, 0.127 observed
* top 3: 0.3227 expected, 0.3361 observed
* top 5: 0.4841 expected, 0.5006 observed
* top 7: 0.6125 expected, 0.6179 observed
* top 10: 0.7527 expected, 0.7705 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 1455 | 2.99457 | 0.20074 | 0.5003 / 0.4998 | 0.07221 / 0.07131 | 152282 |
| v47_calibrated | 1455 | 2.99571 | 0.20081 | 0.5003 / 0.4921 | 0.07269 / 0.06837 | 152282 |
| v49_smoothed_v51_base | 1455 | 2.92926 | 0.20087 | 0.4942 / 0.4821 | 0.07141 / 0.06469 | 152282 |
| dixon_coles | 1455 | 2.92403 | 0.20098 | 0.488 / 0.4732 | 0.06936 / 0.06146 | 152282 |
| bivariate_poisson | 1455 | 2.92672 | 0.20084 | 0.4955 / 0.4807 | 0.0696 / 0.06277 | 152282 |
| neg_binomial_dc | 1455 | 2.92354 | 0.20088 | 0.4921 / 0.473 | 0.07027 / 0.06221 | 152282 |
| cell_recalibration | 1455 | 2.93249 | 0.20101 | 0.49 / 0.4914 | 0.06855 / 0.06572 | 152282 |
| cell_recalibration_by_total_ml | 1455 | 2.93287 | 0.20103 | 0.4852 / 0.4915 | 0.0682 / 0.06747 | 152282 |
| league_total_hierarchical | 1455 | 2.93138 | 0.20078 | 0.4866 / 0.4978 | 0.07158 / 0.06859 | 152282 |
| subset_v51_base | 674 | 2.92378 | 0.20031 | 0.5193 / 0.4776 | 0.07907 / 0.06315 | 32429 |
| v51_pooled_bugfix | 674 | 2.92084 | 0.20002 | 0.5148 / 0.4777 | 0.08036 / 0.06262 | 32429 |
| history_poisson_only | 674 | 2.96781 | 0.21083 | 0.4837 / 0.4816 | 0.07937 / 0.06395 | 32429 |
| elo_only | 674 | 2.96077 | 0.21141 | 0.4777 / 0.4658 | 0.06513 / 0.06019 | 32429 |
| venue_only | 673 | 3.0021 | 0.21388 | 0.4889 / 0.5009 | 0.07142 / 0.07152 | 32232 |
| form_only | 674 | 3.02681 | 0.21753 | 0.4733 / 0.4988 | 0.0741 / 0.07179 | 32429 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0515 (-0.1156 to -0.0048), 10 days; Bet 1 +0.15 (+0.01 to +0.31), 10 days
* v47_calibrated: log loss -0.0527 (-0.1173 to -0.0061), 10 days; Bet 1 +0.16 (-0.01 to +0.34), 10 days
* dixon_coles: log loss +0.0034 (-0.0007 to +0.0071), 10 days; Bet 1 -0.15 (-0.37 to +0.03), 10 days
* bivariate_poisson: log loss -0.0015 (-0.0078 to +0.0051), 10 days; Bet 1 -0.29 (-0.63 to +0.05), 10 days
* neg_binomial_dc: log loss +0.0039 (-0.0002 to +0.0081), 10 days; Bet 1 -0.20 (-0.50 to +0.10), 10 days
* cell_recalibration: log loss -0.0062 (-0.0142 to -0.0001), 10 days; Bet 1 -0.35 (-0.68 to -0.00), 10 days
* cell_recalibration_by_total_ml: log loss -0.0071 (-0.0136 to -0.0012), 10 days; Bet 1 -0.27 (-0.82 to +0.21), 10 days
* league_total_hierarchical: log loss -0.0034 (-0.0112 to +0.0043), 10 days; Bet 1 -0.09 (-0.63 to +0.45), 10 days
* v51_pooled_bugfix (games with V51 evidence only): log loss +0.0002 (-0.0051 to +0.0058), 10 days; Bet 1 +0.49 (-0.25 to +1.31), 10 days
* history_poisson_only (games with V51 evidence only): log loss -0.0602 (-0.0959 to -0.0247), 10 days; Bet 1 -1.03 (-2.18 to +0.18), 10 days
* elo_only (games with V51 evidence only): log loss -0.0525 (-0.0869 to -0.0242), 10 days; Bet 1 -1.48 (-3.28 to -0.13), 10 days
* venue_only (games with V51 evidence only): log loss -0.0960 (-0.1472 to -0.0497), 10 days; Bet 1 -1.87 (-3.95 to -0.19), 9 days
* form_only (games with V51 evidence only): log loss -0.1179 (-0.1492 to -0.0904), 10 days; Bet 1 -2.50 (-4.70 to -0.68), 10 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 1199 | 2.9914 | 0.19302 | 0.5104 / 0.5066 | 0.07846 / 0.07227 | 117241 |
| v47_calibrated | 1199 | 2.99284 | 0.19313 | 0.5104 / 0.4988 | 0.07825 / 0.06946 | 117241 |
| v49_smoothed_v51_base | 1199 | 2.91726 | 0.19331 | 0.5063 / 0.491 | 0.07746 / 0.0664 | 117241 |
| dixon_coles | 1199 | 2.91868 | 0.19352 | 0.5054 / 0.4836 | 0.07758 / 0.06356 | 117241 |
| bivariate_poisson | 1199 | 2.92241 | 0.19299 | 0.5013 / 0.4909 | 0.07399 / 0.0648 | 117241 |
| neg_binomial_dc | 1199 | 2.91986 | 0.19355 | 0.5054 / 0.4814 | 0.07833 / 0.0631 | 117241 |
| cell_recalibration | 1199 | 2.92031 | 0.19327 | 0.5021 / 0.501 | 0.07205 / 0.07056 | 117241 |
| cell_recalibration_by_total_ml | 1199 | 2.92377 | 0.1936 | 0.5121 / 0.5012 | 0.07181 / 0.07275 | 117241 |
| league_total_hierarchical | 1199 | 2.9291 | 0.19342 | 0.5096 / 0.5063 | 0.07199 / 0.07123 | 117241 |
| subset_v51_base | 1049 | 2.91359 | 0.19344 | 0.5062 / 0.4888 | 0.0749 / 0.06511 | 88289 |
| v51_pooled_bugfix | 1049 | 2.91504 | 0.19368 | 0.51 / 0.4907 | 0.07341 / 0.06546 | 88289 |
| history_poisson_only | 830 | 2.9975 | 0.20545 | 0.4663 / 0.4904 | 0.06599 / 0.06461 | 65975 |
| elo_only | 830 | 2.98436 | 0.20719 | 0.4699 / 0.4766 | 0.06434 / 0.06172 | 65975 |
| venue_only | 827 | 3.05246 | 0.20823 | 0.4667 / 0.5108 | 0.05188 / 0.07243 | 65594 |
| form_only | 830 | 3.0586 | 0.21174 | 0.4554 / 0.5047 | 0.05863 / 0.07053 | 65975 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0850 (-0.1625 to -0.0196), 7 days; Bet 1 +0.05 (-0.11 to +0.18), 7 days
* v47_calibrated: log loss -0.0856 (-0.1635 to -0.0198), 7 days; Bet 1 +0.08 (-0.06 to +0.21), 7 days
* dixon_coles: log loss -0.0001 (-0.0037 to +0.0035), 7 days; Bet 1 +0.02 (-0.04 to +0.09), 7 days
* bivariate_poisson: log loss -0.0044 (-0.0097 to +0.0006), 7 days; Bet 1 -0.04 (-0.28 to +0.20), 7 days
* neg_binomial_dc: log loss -0.0010 (-0.0045 to +0.0029), 7 days; Bet 1 +0.13 (-0.03 to +0.30), 7 days
* cell_recalibration: log loss -0.0012 (-0.0102 to +0.0080), 7 days; Bet 1 -0.08 (-0.52 to +0.44), 7 days
* cell_recalibration_by_total_ml: log loss -0.0043 (-0.0121 to +0.0032), 7 days; Bet 1 -0.34 (-0.86 to +0.19), 7 days
* league_total_hierarchical: log loss -0.0137 (-0.0246 to -0.0026), 7 days; Bet 1 -0.21 (-0.71 to +0.38), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0028 (-0.0089 to +0.0014), 7 days; Bet 1 -0.15 (-0.31 to +0.02), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.1016 (-0.1770 to -0.0464), 7 days; Bet 1 –
* elo_only (games with V51 evidence only): log loss -0.0864 (-0.1539 to -0.0355), 7 days; Bet 1 –
* venue_only (games with V51 evidence only): log loss -0.1486 (-0.2413 to -0.0799), 7 days; Bet 1 –
* form_only (games with V51 evidence only): log loss -0.1840 (-0.2767 to -0.1151), 7 days; Bet 1 –

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2654 | 2.99314 | 0.19725 | 0.5049 / 0.5029 | 0.07493 / 0.07173 | 269523 |
| v47_calibrated | 2654 | 2.99442 | 0.19734 | 0.5049 / 0.4951 | 0.07511 / 0.06885 | 269523 |
| v49_smoothed_v51_base | 2654 | 2.92384 | 0.19745 | 0.4996 / 0.4861 | 0.07404 / 0.06543 | 269523 |
| dixon_coles | 2654 | 2.92162 | 0.19761 | 0.4959 / 0.4779 | 0.07294 / 0.06238 | 269523 |
| bivariate_poisson | 2654 | 2.92477 | 0.1973 | 0.4981 / 0.4853 | 0.07151 / 0.06366 | 269523 |
| neg_binomial_dc | 2654 | 2.92187 | 0.19757 | 0.4981 / 0.4768 | 0.07378 / 0.0626 | 269523 |
| cell_recalibration | 2654 | 2.92699 | 0.19751 | 0.4955 / 0.4958 | 0.07007 / 0.06783 | 269523 |
| cell_recalibration_by_total_ml | 2654 | 2.92876 | 0.19768 | 0.4974 / 0.4959 | 0.06977 / 0.06977 | 269523 |
| league_total_hierarchical | 2654 | 2.93035 | 0.19745 | 0.497 / 0.5016 | 0.07176 / 0.06974 | 269523 |
| subset_v51_base | 1723 | 2.91758 | 0.19613 | 0.5113 / 0.4845 | 0.07602 / 0.06458 | 120718 |
| v51_pooled_bugfix | 1723 | 2.91731 | 0.19616 | 0.5119 / 0.4856 | 0.07527 / 0.0647 | 120718 |
| history_poisson_only | 1504 | 2.98419 | 0.20786 | 0.4741 / 0.4865 | 0.0704 / 0.06439 | 98404 |
| elo_only | 1504 | 2.97379 | 0.20908 | 0.4734 / 0.4718 | 0.0646 / 0.06121 | 98404 |
| venue_only | 1500 | 3.02986 | 0.21077 | 0.4767 / 0.5063 | 0.05832 / 0.07213 | 97826 |
| form_only | 1504 | 3.04435 | 0.21433 | 0.4634 / 0.5021 | 0.06373 / 0.07094 | 98404 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0653 (-0.1133 to -0.0236), 17 days; Bet 1 +0.11 (+0.00 to +0.23), 17 days
* v47_calibrated: log loss -0.0662 (-0.1143 to -0.0246), 17 days; Bet 1 +0.13 (+0.01 to +0.25), 17 days
* dixon_coles: log loss +0.0020 (-0.0010 to +0.0049), 17 days; Bet 1 -0.08 (-0.22 to +0.03), 17 days
* bivariate_poisson: log loss -0.0027 (-0.0071 to +0.0018), 17 days; Bet 1 -0.19 (-0.42 to +0.04), 17 days
* neg_binomial_dc: log loss +0.0019 (-0.0011 to +0.0051), 17 days; Bet 1 -0.06 (-0.28 to +0.12), 17 days
* cell_recalibration: log loss -0.0041 (-0.0102 to +0.0013), 17 days; Bet 1 -0.24 (-0.52 to +0.06), 17 days
* cell_recalibration_by_total_ml: log loss -0.0059 (-0.0112 to -0.0012), 17 days; Bet 1 -0.30 (-0.70 to +0.06), 17 days
* league_total_hierarchical: log loss -0.0076 (-0.0149 to -0.0006), 17 days; Bet 1 -0.14 (-0.52 to +0.26), 17 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0010 (-0.0052 to +0.0030), 17 days; Bet 1 +0.23 (-0.23 to +0.75), 17 days
* history_poisson_only (games with V51 evidence only): log loss -0.0773 (-0.1151 to -0.0429), 17 days; Bet 1 -1.03 (-2.18 to +0.18), 10 days
* elo_only (games with V51 evidence only): log loss -0.0665 (-0.1003 to -0.0383), 17 days; Bet 1 -1.48 (-3.28 to -0.13), 10 days
* venue_only (games with V51 evidence only): log loss -0.1177 (-0.1655 to -0.0748), 17 days; Bet 1 -1.87 (-3.95 to -0.19), 9 days
* form_only (games with V51 evidence only): log loss -0.1451 (-0.1887 to -0.1090), 17 days; Bet 1 -2.50 (-4.70 to -0.68), 10 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 34536 | 2290 | 0.06631 | 0.06335 | +0.00 (+0.00 to +0.00), 18 days |
| calibrated_ranking (V47 grid) | development | 34536 | 2295 | 0.06645 | 0.06325 | -0.07 (-0.25 to +0.11), 18 days |
| uncertainty_adjusted | development | 34536 | 2268 | 0.06567 | 0.06289 | -0.07 (-0.36 to +0.25), 18 days |
| diversified (cap 2) | development | 34536 | 2245 | 0.065 | 0.05933 | -0.36 (-0.98 to +0.16), 18 days |
| diversified (cap 3) | development | 34536 | 2290 | 0.06631 | 0.06293 | -0.12 (-0.42 to +0.13), 18 days |
| winning_margin_first | development | 34536 | 2233 | 0.06466 | 0.06103 | -0.20 (-0.60 to +0.21), 18 days |
| model_consensus | development | 34536 | 2256 | 0.06532 | 0.06317 | -0.16 (-0.37 to +0.04), 18 days |
| robust_max_min | development | 34536 | 2234 | 0.06469 | 0.06237 | -0.14 (-0.50 to +0.25), 18 days |
| top5_joint (live) | final | 16426 | 1193 | 0.07263 | 0.06606 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 16426 | 1195 | 0.07275 | 0.06599 | +0.02 (-0.12 to +0.17), 7 days |
| uncertainty_adjusted | final | 16426 | 1180 | 0.07184 | 0.06567 | -0.06 (-0.37 to +0.23), 7 days |
| diversified (cap 2) | final | 16426 | 1028 | 0.06258 | 0.06191 | -1.01 (-1.54 to -0.56), 7 days |
| diversified (cap 3) | final | 16426 | 1171 | 0.07129 | 0.06565 | -0.09 (-0.36 to +0.22), 7 days |
| winning_margin_first | final | 16426 | 1158 | 0.0705 | 0.06367 | -0.22 (-0.85 to +0.40), 7 days |
| model_consensus | final | 16426 | 1190 | 0.07245 | 0.06589 | -0.00 (-0.24 to +0.23), 7 days |
| robust_max_min | final | 16426 | 1182 | 0.07196 | 0.06517 | -0.05 (-0.43 to +0.32), 7 days |
| top5_joint (live) | all | 50962 | 3483 | 0.06835 | 0.06423 | +0.00 (+0.00 to +0.00), 25 days |
| calibrated_ranking (V47 grid) | all | 50962 | 3490 | 0.06848 | 0.06413 | -0.04 (-0.19 to +0.09), 25 days |
| uncertainty_adjusted | all | 50962 | 3448 | 0.06766 | 0.06379 | -0.06 (-0.30 to +0.17), 25 days |
| diversified (cap 2) | all | 50962 | 3273 | 0.06422 | 0.06017 | -0.55 (-1.03 to -0.12), 25 days |
| diversified (cap 3) | all | 50962 | 3461 | 0.06791 | 0.06381 | -0.11 (-0.33 to +0.09), 25 days |
| winning_margin_first | all | 50962 | 3391 | 0.06654 | 0.06188 | -0.21 (-0.55 to +0.14), 25 days |
| model_consensus | all | 50962 | 3446 | 0.06762 | 0.06405 | -0.11 (-0.30 to +0.05), 25 days |
| robust_max_min | all | 50962 | 3416 | 0.06703 | 0.06327 | -0.12 (-0.40 to +0.17), 25 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 20 | 5 | 1 / 1.404 | 4 / 2.525 | 0.0702 | +0.000 (+0.000 to +0.000), 20 days |
| big_v49_rule | final | 7 | 0 | 0 / 0.492 | 0 / 0.891 | 0.0702 | +0.000 (+0.000 to +0.000), 7 days |
| big_no_20_rule | all | 20 | 5 | 0 / 1.436 | 4 / 2.587 | 0.0718 | -0.050 (-0.150 to +0.000), 20 days |
| big_no_20_rule | final | 7 | 0 | 0 / 0.505 | 0 / 0.913 | 0.0722 | +0.000 (+0.000 to +0.000), 7 days |
| world_v49_rule | all | 25 | 0 | 4 / 2.852 | 9 / 5.114 | 0.1141 | +0.100 (-0.100 to +0.300), 20 days |
| world_v49_rule | final | 7 | 0 | 1 / 0.893 | 3 / 1.564 | 0.1276 | +0.143 (+0.000 to +0.429), 7 days |
| world_no_20_rule | all | 25 | 0 | 1 / 2.876 | 6 / 5.146 | 0.115 | +0.000 (-0.150 to +0.150), 20 days |
| world_no_20_rule | final | 7 | 0 | 0 / 0.904 | 2 / 1.57 | 0.1291 | +0.000 (+0.000 to +0.000), 7 days |
| world_8_books | all | 24 | 1 | 2 / 2.215 | 3 / 3.979 | 0.0923 | +0.050 (-0.100 to +0.200), 20 days |
| world_8_books | final | 7 | 0 | 1 / 0.734 | 1 / 1.308 | 0.1048 | +0.143 (+0.000 to +0.429), 7 days |
| world_reliability | all | 25 | 0 | 5 / 2.81 | 9 / 5.033 | 0.1124 | +0.150 (-0.050 to +0.350), 20 days |
| world_reliability | final | 7 | 0 | 1 / 0.874 | 3 / 1.54 | 0.1249 | +0.143 (+0.000 to +0.429), 7 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 25 | 0.16 | 0.11409 | +4.59 (-7.73 to +20.59), 25 days |
| ranks 2-10 | 225 | 0.16 | 0.10535 | +5.46 (-0.73 to +12.52), 25 days |
| ranks 11-100 | 2216 | 0.10875 | 0.09099 | +1.70 (-0.68 to +4.13), 25 days |
| rank 101+ | 233684 | 0.07552 | 0.06471 | +1.16 (+0.06 to +2.43), 24 days |

