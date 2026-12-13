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
| 1-0 | 285.75 | 313 | 1.095 | 1.7 |
| 1-1 | 361.14 | 386 | 1.069 | 1.39 |
| 1-2 | 219.35 | 199 | 0.907 | -1.43 |
| 1-3 | 99.09 | 95 | 0.959 | -0.42 |
| 1-4 | 37.12 | 31 | 0.835 | -1.02 |
| 2-0 | 227.6 | 193 | 0.848 | -2.4 |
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
| 1 | 521.35 | 559 | 1.8 |
| 2 | 747.69 | 720 | -1.16 |
| 3 | 687.2 | 666 | -0.91 |
| 4 | 491.97 | 486 | -0.29 |
| 5 | 284.87 | 280 | -0.3 |
| 6+ | 247.27 | 244 | -0.22 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 570.78 | 621 | 2.32 |
| draw 2-2+ | 203.94 | 213 | 0.66 |
| home by 1 | 645.99 | 686 | 1.76 |
| home by 2 | 405.72 | 365 | -2.16 |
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
| 0.4–0.5 | 639 | 0.4383 | 0.4194 | -0.97 |
| 0.5–1.0 | 317 | 0.5927 | 0.5899 | -0.1 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1226 expected, 0.1266 observed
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
| subset_v51_base | 744 | 2.95022 | 0.19966 | 0.5081 / 0.4769 | 0.07407 / 0.06254 | 42633 |
| v51_pooled_bugfix | 744 | 2.94292 | 0.19911 | 0.504 / 0.4781 | 0.07691 / 0.06218 | 42633 |
| history_poisson_only | 744 | 2.97806 | 0.20855 | 0.4798 / 0.4796 | 0.0756 / 0.06242 | 42633 |
| elo_only | 744 | 2.98461 | 0.21043 | 0.4677 / 0.466 | 0.06751 / 0.0597 | 42633 |
| venue_only | 743 | 3.00771 | 0.21051 | 0.4791 / 0.4999 | 0.0709 / 0.07022 | 42396 |
| form_only | 744 | 3.03571 | 0.21602 | 0.4772 / 0.4961 | 0.07443 / 0.06902 | 42633 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0515 (-0.1156 to -0.0048), 10 days; Bet 1 +0.15 (+0.01 to +0.31), 10 days
* v47_calibrated: log loss -0.0527 (-0.1173 to -0.0061), 10 days; Bet 1 +0.16 (-0.01 to +0.34), 10 days
* dixon_coles: log loss +0.0034 (-0.0007 to +0.0071), 10 days; Bet 1 -0.15 (-0.37 to +0.03), 10 days
* bivariate_poisson: log loss -0.0015 (-0.0078 to +0.0051), 10 days; Bet 1 -0.29 (-0.63 to +0.05), 10 days
* neg_binomial_dc: log loss +0.0039 (-0.0002 to +0.0081), 10 days; Bet 1 -0.20 (-0.50 to +0.10), 10 days
* cell_recalibration: log loss -0.0062 (-0.0142 to -0.0001), 10 days; Bet 1 -0.35 (-0.68 to -0.00), 10 days
* cell_recalibration_by_total_ml: log loss -0.0071 (-0.0136 to -0.0012), 10 days; Bet 1 -0.27 (-0.82 to +0.21), 10 days
* league_total_hierarchical: log loss -0.0034 (-0.0112 to +0.0043), 10 days; Bet 1 -0.09 (-0.63 to +0.45), 10 days
* v51_pooled_bugfix (games with V51 evidence only): log loss +0.0022 (-0.0078 to +0.0120), 10 days; Bet 1 +0.53 (-0.28 to +1.37), 10 days
* history_poisson_only (games with V51 evidence only): log loss -0.0434 (-0.0819 to -0.0025), 10 days; Bet 1 -0.98 (-2.69 to +0.58), 10 days
* elo_only (games with V51 evidence only): log loss -0.0548 (-0.0830 to -0.0276), 10 days; Bet 1 -1.29 (-2.46 to -0.35), 10 days
* venue_only (games with V51 evidence only): log loss -0.0801 (-0.1228 to -0.0333), 10 days; Bet 1 -1.34 (-3.60 to +0.44), 9 days
* form_only (games with V51 evidence only): log loss -0.0980 (-0.1339 to -0.0613), 10 days; Bet 1 -2.36 (-4.28 to -0.73), 10 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 1199 | 2.9914 | 0.19302 | 0.5104 / 0.5066 | 0.07846 / 0.07227 | 117241 |
| v47_calibrated | 1199 | 2.99284 | 0.19313 | 0.5104 / 0.4988 | 0.07825 / 0.06946 | 117241 |
| v49_smoothed_v51_base | 1199 | 2.91728 | 0.19331 | 0.5063 / 0.491 | 0.07746 / 0.0664 | 117241 |
| dixon_coles | 1199 | 2.91872 | 0.19352 | 0.5054 / 0.4836 | 0.07758 / 0.06356 | 117241 |
| bivariate_poisson | 1199 | 2.92246 | 0.19299 | 0.5013 / 0.4909 | 0.07399 / 0.0648 | 117241 |
| neg_binomial_dc | 1199 | 2.92001 | 0.19357 | 0.5038 / 0.4811 | 0.07821 / 0.06307 | 117241 |
| cell_recalibration | 1199 | 2.9201 | 0.19327 | 0.5021 / 0.5011 | 0.07211 / 0.0706 | 117241 |
| cell_recalibration_by_total_ml | 1199 | 2.92341 | 0.1936 | 0.5121 / 0.5013 | 0.07173 / 0.07282 | 117241 |
| league_total_hierarchical | 1199 | 2.92909 | 0.19342 | 0.5096 / 0.5063 | 0.07199 / 0.07124 | 117241 |
| subset_v51_base | 1048 | 2.91408 | 0.1936 | 0.5057 / 0.4889 | 0.07467 / 0.06519 | 88296 |
| v51_pooled_bugfix | 1048 | 2.91952 | 0.19469 | 0.5038 / 0.4913 | 0.07126 / 0.06564 | 88296 |
| history_poisson_only | 856 | 3.0002 | 0.205 | 0.4673 / 0.4914 | 0.06714 / 0.06482 | 68182 |
| elo_only | 856 | 2.98101 | 0.20655 | 0.4731 / 0.4774 | 0.0654 / 0.06189 | 68182 |
| venue_only | 851 | 3.05354 | 0.20797 | 0.4653 / 0.5116 | 0.05215 / 0.07255 | 67598 |
| form_only | 856 | 3.05948 | 0.21158 | 0.4556 / 0.5064 | 0.06041 / 0.07092 | 68182 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0850 (-0.1625 to -0.0196), 7 days; Bet 1 +0.05 (-0.11 to +0.18), 7 days
* v47_calibrated: log loss -0.0856 (-0.1635 to -0.0198), 7 days; Bet 1 +0.08 (-0.06 to +0.21), 7 days
* dixon_coles: log loss -0.0001 (-0.0037 to +0.0035), 7 days; Bet 1 +0.02 (-0.04 to +0.09), 7 days
* bivariate_poisson: log loss -0.0044 (-0.0097 to +0.0006), 7 days; Bet 1 -0.04 (-0.28 to +0.20), 7 days
* neg_binomial_dc: log loss -0.0013 (-0.0046 to +0.0024), 7 days; Bet 1 +0.04 (-0.19 to +0.27), 7 days
* cell_recalibration: log loss -0.0011 (-0.0099 to +0.0081), 7 days; Bet 1 -0.09 (-0.52 to +0.40), 7 days
* cell_recalibration_by_total_ml: log loss -0.0041 (-0.0120 to +0.0033), 7 days; Bet 1 -0.35 (-0.87 to +0.19), 7 days
* league_total_hierarchical: log loss -0.0137 (-0.0247 to -0.0025), 7 days; Bet 1 -0.21 (-0.71 to +0.38), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0076 (-0.0188 to -0.0001), 7 days; Bet 1 -0.24 (-0.47 to +0.05), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.1045 (-0.1787 to -0.0505), 7 days; Bet 1 -1.18 (-1.18 to -1.18), 1 days
* elo_only (games with V51 evidence only): log loss -0.0815 (-0.1484 to -0.0340), 7 days; Bet 1 -1.46 (-1.46 to -1.46), 1 days
* venue_only (games with V51 evidence only): log loss -0.1530 (-0.2343 to -0.1025), 7 days; Bet 1 -2.91 (-2.91 to -2.91), 1 days
* form_only (games with V51 evidence only): log loss -0.1845 (-0.2814 to -0.1106), 7 days; Bet 1 -1.65 (-1.65 to -1.65), 1 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2654 | 2.99314 | 0.19725 | 0.5049 / 0.5029 | 0.07493 / 0.07173 | 269523 |
| v47_calibrated | 2654 | 2.99442 | 0.19734 | 0.5049 / 0.4951 | 0.07511 / 0.06885 | 269523 |
| v49_smoothed_v51_base | 2654 | 2.92385 | 0.19745 | 0.4996 / 0.4861 | 0.07404 / 0.06543 | 269523 |
| dixon_coles | 2654 | 2.92163 | 0.19761 | 0.4959 / 0.4779 | 0.07294 / 0.06238 | 269523 |
| bivariate_poisson | 2654 | 2.92479 | 0.1973 | 0.4981 / 0.4853 | 0.07151 / 0.06366 | 269523 |
| neg_binomial_dc | 2654 | 2.92194 | 0.19757 | 0.4974 / 0.4766 | 0.07373 / 0.06258 | 269523 |
| cell_recalibration | 2654 | 2.92689 | 0.19751 | 0.4955 / 0.4958 | 0.0701 / 0.06785 | 269523 |
| cell_recalibration_by_total_ml | 2654 | 2.9286 | 0.19768 | 0.4974 / 0.496 | 0.06974 / 0.0698 | 269523 |
| league_total_hierarchical | 2654 | 2.93035 | 0.19745 | 0.497 / 0.5017 | 0.07176 / 0.06974 | 269523 |
| subset_v51_base | 1792 | 2.92908 | 0.19612 | 0.5067 / 0.4839 | 0.07448 / 0.06433 | 130929 |
| v51_pooled_bugfix | 1792 | 2.92923 | 0.19652 | 0.5039 / 0.4858 | 0.0731 / 0.06452 | 130929 |
| history_poisson_only | 1600 | 2.9899 | 0.20665 | 0.4731 / 0.4859 | 0.0704 / 0.06389 | 110815 |
| elo_only | 1600 | 2.98269 | 0.20836 | 0.4706 / 0.4721 | 0.06621 / 0.06105 | 110815 |
| venue_only | 1594 | 3.03218 | 0.20915 | 0.4718 / 0.5062 | 0.05938 / 0.07165 | 109994 |
| form_only | 1600 | 3.04843 | 0.21364 | 0.4656 / 0.5016 | 0.0658 / 0.07019 | 110815 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0653 (-0.1133 to -0.0236), 17 days; Bet 1 +0.11 (+0.00 to +0.23), 17 days
* v47_calibrated: log loss -0.0662 (-0.1143 to -0.0246), 17 days; Bet 1 +0.13 (+0.01 to +0.25), 17 days
* dixon_coles: log loss +0.0020 (-0.0010 to +0.0049), 17 days; Bet 1 -0.08 (-0.22 to +0.03), 17 days
* bivariate_poisson: log loss -0.0027 (-0.0071 to +0.0018), 17 days; Bet 1 -0.19 (-0.42 to +0.04), 17 days
* neg_binomial_dc: log loss +0.0018 (-0.0012 to +0.0049), 17 days; Bet 1 -0.10 (-0.31 to +0.10), 17 days
* cell_recalibration: log loss -0.0041 (-0.0101 to +0.0014), 17 days; Bet 1 -0.24 (-0.52 to +0.05), 17 days
* cell_recalibration_by_total_ml: log loss -0.0059 (-0.0112 to -0.0011), 17 days; Bet 1 -0.30 (-0.70 to +0.06), 17 days
* league_total_hierarchical: log loss -0.0076 (-0.0149 to -0.0006), 17 days; Bet 1 -0.14 (-0.52 to +0.26), 17 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0018 (-0.0096 to +0.0055), 17 days; Bet 1 +0.22 (-0.27 to +0.77), 17 days
* history_poisson_only (games with V51 evidence only): log loss -0.0686 (-0.1082 to -0.0320), 17 days; Bet 1 -1.00 (-2.59 to +0.39), 11 days
* elo_only (games with V51 evidence only): log loss -0.0658 (-0.0983 to -0.0388), 17 days; Bet 1 -1.31 (-2.42 to -0.44), 11 days
* venue_only (games with V51 evidence only): log loss -0.1101 (-0.1558 to -0.0699), 17 days; Bet 1 -1.50 (-3.48 to +0.21), 10 days
* form_only (games with V51 evidence only): log loss -0.1336 (-0.1816 to -0.0930), 17 days; Bet 1 -2.29 (-4.08 to -0.82), 11 days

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

