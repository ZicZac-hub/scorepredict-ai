# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3983 (2026-11-19 to 2026-12-24). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3983 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 270.84 | 283 | 1.045 | 0.77 |
| 0-1 | 299.51 | 304 | 1.015 | 0.27 |
| 0-2 | 199.58 | 178 | 0.892 | -1.58 |
| 0-3 | 95.44 | 96 | 1.006 | 0.06 |
| 0-4 | 38.28 | 40 | 1.045 | 0.28 |
| 1-0 | 363.23 | 395 | 1.087 | 1.76 |
| 1-1 | 455.76 | 459 | 1.007 | 0.16 |
| 1-2 | 272.51 | 237 | 0.87 | -2.24 |
| 1-3 | 121.89 | 117 | 0.96 | -0.45 |
| 1-4 | 45.44 | 43 | 0.946 | -0.37 |
| 2-0 | 285.71 | 258 | 0.903 | -1.71 |
| 2-1 | 326.6 | 324 | 0.992 | -0.15 |
| 2-2 | 200.19 | 227 | 1.134 | 1.95 |
| 2-3 | 84.37 | 82 | 0.972 | -0.26 |
| 2-4 | 29.69 | 31 | 1.044 | 0.24 |
| 3-0 | 159.85 | 159 | 0.995 | -0.07 |
| 3-1 | 172.13 | 153 | 0.889 | -1.5 |
| 3-2 | 100.34 | 132 | 1.316 | 3.21 |
| 3-3 | 42.61 | 53 | 1.244 | 1.6 |
| 3-4 | 14.58 | 12 | 0.823 | -0.68 |
| 4-0 | 73.45 | 82 | 1.116 | 1.02 |
| 4-1 | 74.63 | 70 | 0.938 | -0.54 |
| 4-2 | 41.18 | 46 | 1.117 | 0.76 |
| 4-3 | 16.98 | 12 | 0.707 | -1.21 |
| 4-4 | 6.68 | 6 | 0.898 | -0.26 |
| other | 191.53 | 184 | 0.961 | -0.57 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 270.84 | 283 | 0.77 |
| 1 | 662.74 | 699 | 1.54 |
| 2 | 941.06 | 895 | -1.72 |
| 3 | 854.4 | 816 | -1.48 |
| 4 | 605.94 | 619 | 0.58 |
| 5 | 348.87 | 368 | 1.07 |
| 6+ | 299.15 | 303 | 0.23 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 726.6 | 742 | 0.63 |
| draw 2-2+ | 249.87 | 286 | 2.36 |
| home by 1 | 808.62 | 865 | 2.22 |
| home by 2 | 504.43 | 458 | -2.21 |
| home by 3 | 251.2 | 240 | -0.73 |
| home by 4+ | 174.93 | 173 | -0.15 |
| away by 1 | 672.22 | 638 | -1.45 |
| away by 2 | 355.09 | 331 | -1.34 |
| away by 3 | 151.62 | 149 | -0.22 |
| away by 4+ | 88.42 | 101 | 1.35 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 466 | 0.2746 | 0.2124 | -3.01 |
| 0.3–0.4 | 2329 | 0.3494 | 0.3413 | -0.81 |
| 0.4–0.5 | 796 | 0.4389 | 0.4146 | -1.39 |
| 0.5–1.0 | 392 | 0.5987 | 0.5816 | -0.7 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1247 expected, 0.122 observed
* top 3: 0.328 expected, 0.3279 observed
* top 5: 0.491 expected, 0.4866 observed
* top 7: 0.6196 expected, 0.6113 observed
* top 10: 0.7584 expected, 0.7622 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2481 | 3.00622 | 0.19884 | 0.4885 / 0.4996 | 0.07232 / 0.07063 | 192908 |
| v47_calibrated | 2481 | 3.00622 | 0.19884 | 0.4885 / 0.4996 | 0.07232 / 0.07063 | 192908 |
| v49_smoothed_v51_base | 2481 | 2.93912 | 0.19893 | 0.4845 / 0.4905 | 0.07166 / 0.06688 | 192908 |
| dixon_coles | 2481 | 2.9366 | 0.19906 | 0.4829 / 0.4821 | 0.07066 / 0.06345 | 192908 |
| bivariate_poisson | 2481 | 2.94056 | 0.19877 | 0.4841 / 0.4898 | 0.06829 / 0.06488 | 192908 |
| neg_binomial_dc | 2481 | 2.93673 | 0.19905 | 0.4805 / 0.4812 | 0.07154 / 0.06364 | 192908 |
| cell_recalibration | 2481 | 2.94272 | 0.19893 | 0.48 / 0.4968 | 0.0673 / 0.06799 | 192908 |
| cell_recalibration_by_total_ml | 2481 | 2.94404 | 0.19907 | 0.4825 / 0.4961 | 0.06634 / 0.06936 | 192908 |
| league_total_hierarchical | 2481 | 2.94746 | 0.19896 | 0.4849 / 0.5032 | 0.06869 / 0.07053 | 192908 |
| subset_v51_base | 1534 | 2.94344 | 0.19933 | 0.4857 / 0.4869 | 0.07078 / 0.06452 | 81013 |
| v51_pooled_bugfix | 1534 | 2.94466 | 0.1993 | 0.4863 / 0.4877 | 0.07032 / 0.06451 | 81013 |
| history_poisson_only | 1463 | 2.9925 | 0.20911 | 0.4552 / 0.4913 | 0.06362 / 0.06497 | 76894 |
| elo_only | 1463 | 2.99832 | 0.21241 | 0.4539 / 0.4764 | 0.05971 / 0.06185 | 76894 |
| venue_only | 1462 | 3.01869 | 0.21037 | 0.4692 / 0.5034 | 0.05756 / 0.06959 | 76894 |
| form_only | 1463 | 3.06609 | 0.21726 | 0.4429 / 0.5048 | 0.05729 / 0.07003 | 76894 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0623 (-0.1054 to -0.0240), 21 days; Bet 1 +0.13 (-0.01 to +0.28), 21 days
* v47_calibrated: log loss -0.0623 (-0.1054 to -0.0240), 21 days; Bet 1 +0.13 (-0.01 to +0.28), 21 days
* dixon_coles: log loss +0.0026 (-0.0006 to +0.0052), 21 days; Bet 1 -0.01 (-0.17 to +0.14), 21 days
* bivariate_poisson: log loss -0.0018 (-0.0063 to +0.0024), 21 days; Bet 1 -0.22 (-0.40 to -0.04), 21 days
* neg_binomial_dc: log loss +0.0027 (-0.0004 to +0.0054), 21 days; Bet 1 -0.04 (-0.25 to +0.16), 21 days
* cell_recalibration: log loss -0.0024 (-0.0072 to +0.0021), 21 days; Bet 1 -0.09 (-0.37 to +0.22), 21 days
* cell_recalibration_by_total_ml: log loss -0.0048 (-0.0085 to -0.0011), 21 days; Bet 1 -0.24 (-0.56 to +0.06), 21 days
* league_total_hierarchical: log loss -0.0126 (-0.0229 to -0.0035), 21 days; Bet 1 -0.00 (-0.37 to +0.37), 21 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0025 (-0.0059 to +0.0006), 21 days; Bet 1 +0.08 (-0.15 to +0.35), 21 days
* history_poisson_only (games with V51 evidence only): log loss -0.0666 (-0.1029 to -0.0334), 21 days; Bet 1 +1.26 (-0.17 to +2.84), 9 days
* elo_only (games with V51 evidence only): log loss -0.0711 (-0.1095 to -0.0370), 21 days; Bet 1 +0.99 (-0.52 to +2.69), 9 days
* venue_only (games with V51 evidence only): log loss -0.0926 (-0.1323 to -0.0577), 21 days; Bet 1 +1.06 (-0.18 to +2.36), 9 days
* form_only (games with V51 evidence only): log loss -0.1578 (-0.2075 to -0.1129), 21 days; Bet 1 -0.20 (-1.75 to +1.65), 9 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 968 | 3.07052 | 0.20649 | 0.4824 / 0.5065 | 0.05557 / 0.06882 | 79940 |
| v47_calibrated | 968 | 3.07052 | 0.20649 | 0.4824 / 0.5065 | 0.05557 / 0.06882 | 79940 |
| v49_smoothed_v51_base | 968 | 2.95161 | 0.20639 | 0.4814 / 0.4994 | 0.05589 / 0.06586 | 79940 |
| dixon_coles | 968 | 2.95078 | 0.20632 | 0.4835 / 0.4925 | 0.05585 / 0.06305 | 79940 |
| bivariate_poisson | 968 | 2.94915 | 0.20626 | 0.4762 / 0.4999 | 0.05635 / 0.06421 | 79940 |
| neg_binomial_dc | 968 | 2.9515 | 0.2063 | 0.4824 / 0.4927 | 0.05478 / 0.06356 | 79940 |
| cell_recalibration | 968 | 2.94975 | 0.20658 | 0.4876 / 0.5005 | 0.05544 / 0.06753 | 79940 |
| cell_recalibration_by_total_ml | 968 | 2.95207 | 0.20653 | 0.4886 / 0.5003 | 0.05604 / 0.0686 | 79940 |
| league_total_hierarchical | 968 | 2.96152 | 0.20651 | 0.4845 / 0.5027 | 0.05538 / 0.06649 | 79940 |
| subset_v51_base | 946 | 2.95821 | 0.20738 | 0.4757 / 0.4975 | 0.0554 / 0.06572 | 79118 |
| v51_pooled_bugfix | 946 | 2.95795 | 0.20764 | 0.482 / 0.4962 | 0.05573 / 0.06509 | 79118 |
| history_poisson_only | 946 | 3.00035 | 0.21268 | 0.4567 / 0.501 | 0.04933 / 0.06609 | 79118 |
| elo_only | 946 | 3.00064 | 0.21636 | 0.4662 / 0.4899 | 0.05022 / 0.06363 | 79118 |
| venue_only | 945 | 3.04049 | 0.21582 | 0.4656 / 0.5146 | 0.04986 / 0.07102 | 78796 |
| form_only | 946 | 3.06381 | 0.21969 | 0.4482 / 0.5081 | 0.04302 / 0.06953 | 79118 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0955 (-0.1847 to -0.0248), 7 days; Bet 1 +0.24 (-0.20 to +0.72), 7 days
* v47_calibrated: log loss -0.0955 (-0.1847 to -0.0248), 7 days; Bet 1 +0.24 (-0.20 to +0.72), 7 days
* dixon_coles: log loss -0.0020 (-0.0054 to +0.0018), 7 days; Bet 1 -0.00 (-0.06 to +0.06), 7 days
* bivariate_poisson: log loss -0.0013 (-0.0096 to +0.0067), 7 days; Bet 1 -0.17 (-0.48 to +0.12), 7 days
* neg_binomial_dc: log loss -0.0032 (-0.0077 to +0.0010), 7 days; Bet 1 +0.04 (-0.26 to +0.42), 7 days
* cell_recalibration: log loss +0.0041 (+0.0012 to +0.0081), 7 days; Bet 1 +0.40 (-0.18 to +1.03), 7 days
* cell_recalibration_by_total_ml: log loss -0.0017 (-0.0073 to +0.0043), 7 days; Bet 1 +0.00 (-0.61 to +0.63), 7 days
* league_total_hierarchical: log loss -0.0022 (-0.0141 to +0.0122), 7 days; Bet 1 -0.08 (-0.64 to +0.51), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0006 (-0.0027 to +0.0013), 7 days; Bet 1 -0.10 (-0.27 to +0.05), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0424 (-0.0974 to +0.0107), 7 days; Bet 1 +0.14 (-1.12 to +1.68), 7 days
* elo_only (games with V51 evidence only): log loss -0.0416 (-0.0941 to +0.0093), 7 days; Bet 1 -0.01 (-0.94 to +0.97), 7 days
* venue_only (games with V51 evidence only): log loss -0.0823 (-0.1440 to -0.0161), 7 days; Bet 1 -0.77 (-2.12 to +0.38), 6 days
* form_only (games with V51 evidence only): log loss -0.0970 (-0.1663 to -0.0388), 7 days; Bet 1 -1.14 (-2.28 to +0.06), 7 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3449 | 3.02426 | 0.20099 | 0.4868 / 0.5016 | 0.06741 / 0.0701 | 272848 |
| v47_calibrated | 3449 | 3.02426 | 0.20099 | 0.4868 / 0.5016 | 0.06741 / 0.0701 | 272848 |
| v49_smoothed_v51_base | 3449 | 2.94263 | 0.20102 | 0.4836 / 0.493 | 0.06704 / 0.06658 | 272848 |
| dixon_coles | 3449 | 2.94058 | 0.20109 | 0.483 / 0.485 | 0.06632 / 0.06333 | 272848 |
| bivariate_poisson | 3449 | 2.94297 | 0.20087 | 0.4819 / 0.4926 | 0.06479 / 0.06468 | 272848 |
| neg_binomial_dc | 3449 | 2.94088 | 0.20109 | 0.481 / 0.4844 | 0.06663 / 0.06361 | 272848 |
| cell_recalibration | 3449 | 2.94469 | 0.20108 | 0.4822 / 0.4978 | 0.06382 / 0.06785 | 272848 |
| cell_recalibration_by_total_ml | 3449 | 2.9463 | 0.20116 | 0.4842 / 0.4973 | 0.06332 / 0.06914 | 272848 |
| league_total_hierarchical | 3449 | 2.95141 | 0.20108 | 0.4848 / 0.503 | 0.06479 / 0.06934 | 272848 |
| subset_v51_base | 2480 | 2.94907 | 0.2024 | 0.4819 / 0.4909 | 0.06318 / 0.06511 | 160131 |
| v51_pooled_bugfix | 2480 | 2.94973 | 0.20248 | 0.4847 / 0.491 | 0.06311 / 0.0648 | 160131 |
| history_poisson_only | 2409 | 2.99558 | 0.21051 | 0.4558 / 0.4951 | 0.05637 / 0.06554 | 156012 |
| elo_only | 2409 | 2.99923 | 0.21396 | 0.4587 / 0.4817 | 0.05489 / 0.06275 | 156012 |
| venue_only | 2407 | 3.02724 | 0.21251 | 0.4678 / 0.5078 | 0.05366 / 0.07031 | 155690 |
| form_only | 2409 | 3.0652 | 0.21821 | 0.445 / 0.5061 | 0.05005 / 0.06978 | 156012 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0706 (-0.1093 to -0.0362), 28 days; Bet 1 +0.16 (+0.00 to +0.32), 28 days
* v47_calibrated: log loss -0.0706 (-0.1093 to -0.0362), 28 days; Bet 1 +0.16 (+0.00 to +0.32), 28 days
* dixon_coles: log loss +0.0014 (-0.0011 to +0.0039), 28 days; Bet 1 -0.01 (-0.13 to +0.11), 28 days
* bivariate_poisson: log loss -0.0017 (-0.0057 to +0.0022), 28 days; Bet 1 -0.21 (-0.36 to -0.05), 28 days
* neg_binomial_dc: log loss +0.0012 (-0.0015 to +0.0038), 28 days; Bet 1 -0.02 (-0.21 to +0.16), 28 days
* cell_recalibration: log loss -0.0008 (-0.0049 to +0.0029), 28 days; Bet 1 +0.03 (-0.24 to +0.32), 28 days
* cell_recalibration_by_total_ml: log loss -0.0040 (-0.0071 to -0.0009), 28 days; Bet 1 -0.18 (-0.47 to +0.10), 28 days
* league_total_hierarchical: log loss -0.0100 (-0.0184 to -0.0022), 28 days; Bet 1 -0.02 (-0.34 to +0.31), 28 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0020 (-0.0047 to +0.0004), 28 days; Bet 1 +0.04 (-0.14 to +0.25), 28 days
* history_poisson_only (games with V51 evidence only): log loss -0.0605 (-0.0905 to -0.0316), 28 days; Bet 1 +0.77 (-0.26 to +1.94), 16 days
* elo_only (games with V51 evidence only): log loss -0.0637 (-0.0956 to -0.0335), 28 days; Bet 1 +0.56 (-0.43 to +1.69), 16 days
* venue_only (games with V51 evidence only): log loss -0.0900 (-0.1246 to -0.0587), 28 days; Bet 1 +0.33 (-0.66 to +1.36), 15 days
* form_only (games with V51 evidence only): log loss -0.1426 (-0.1844 to -0.1031), 28 days; Bet 1 -0.61 (-1.66 to +0.67), 16 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 53583 | 3594 | 0.06707 | 0.06555 | +0.00 (+0.00 to +0.00), 29 days |
| calibrated_ranking (V47 grid) | development | 53583 | 3623 | 0.06761 | 0.06546 | -0.02 (-0.18 to +0.15), 29 days |
| uncertainty_adjusted | development | 53583 | 3550 | 0.06625 | 0.06506 | -0.08 (-0.30 to +0.14), 29 days |
| diversified (cap 2) | development | 53583 | 3398 | 0.06342 | 0.06137 | -0.46 (-0.84 to -0.11), 29 days |
| diversified (cap 3) | development | 53583 | 3619 | 0.06754 | 0.06512 | -0.02 (-0.17 to +0.12), 29 days |
| winning_margin_first | development | 53583 | 3440 | 0.0642 | 0.0631 | -0.24 (-0.62 to +0.13), 29 days |
| model_consensus | development | 53583 | 3563 | 0.06649 | 0.06534 | -0.07 (-0.23 to +0.07), 29 days |
| robust_max_min | development | 53583 | 3482 | 0.06498 | 0.0645 | -0.14 (-0.44 to +0.15), 29 days |
| top5_joint (live) | final | 11266 | 765 | 0.0679 | 0.07027 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 11266 | 767 | 0.06808 | 0.07021 | +0.19 (-0.29 to +0.69), 7 days |
| uncertainty_adjusted | final | 11266 | 740 | 0.06568 | 0.0699 | -0.25 (-0.57 to +0.03), 7 days |
| diversified (cap 2) | final | 11266 | 741 | 0.06577 | 0.06597 | -0.41 (-0.76 to -0.03), 7 days |
| diversified (cap 3) | final | 11266 | 778 | 0.06906 | 0.06992 | +0.09 (-0.14 to +0.26), 7 days |
| winning_margin_first | final | 11266 | 793 | 0.07039 | 0.06774 | +0.46 (-0.45 to +1.28), 7 days |
| model_consensus | final | 11266 | 752 | 0.06675 | 0.0701 | -0.13 (-0.35 to +0.06), 7 days |
| robust_max_min | final | 11266 | 736 | 0.06533 | 0.06946 | -0.33 (-0.63 to +0.04), 7 days |
| top5_joint (live) | all | 64849 | 4359 | 0.06722 | 0.06637 | +0.00 (+0.00 to +0.00), 36 days |
| calibrated_ranking (V47 grid) | all | 64849 | 4390 | 0.0677 | 0.06629 | +0.02 (-0.15 to +0.19), 36 days |
| uncertainty_adjusted | all | 64849 | 4290 | 0.06615 | 0.0659 | -0.11 (-0.30 to +0.08), 36 days |
| diversified (cap 2) | all | 64849 | 4139 | 0.06383 | 0.06217 | -0.45 (-0.78 to -0.17), 36 days |
| diversified (cap 3) | all | 64849 | 4397 | 0.0678 | 0.06596 | -0.00 (-0.13 to +0.12), 36 days |
| winning_margin_first | all | 64849 | 4233 | 0.06527 | 0.0639 | -0.11 (-0.48 to +0.24), 36 days |
| model_consensus | all | 64849 | 4315 | 0.06654 | 0.06617 | -0.08 (-0.22 to +0.05), 36 days |
| robust_max_min | all | 64849 | 4218 | 0.06504 | 0.06536 | -0.18 (-0.43 to +0.08), 36 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 27 | 9 | 1 / 1.96 | 4 / 3.505 | 0.0726 | +0.000 (+0.000 to +0.000), 27 days |
| big_v49_rule | final | 5 | 2 | 0 / 0.328 | 0 / 0.582 | 0.0656 | +0.000 (+0.000 to +0.000), 5 days |
| big_no_20_rule | all | 27 | 9 | 0 / 2.031 | 4 / 3.631 | 0.0752 | -0.037 (-0.111 to +0.000), 27 days |
| big_no_20_rule | final | 5 | 2 | 0 / 0.364 | 0 / 0.644 | 0.0727 | +0.000 (+0.000 to +0.000), 5 days |
| world_v49_rule | all | 36 | 0 | 4 / 4.52 | 7 / 8.033 | 0.1256 | +0.074 (-0.074 to +0.222), 27 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.95 | 0 / 1.69 | 0.1358 | +0.000 (+0.000 to +0.000), 5 days |
| world_no_20_rule | all | 36 | 0 | 4 / 4.566 | 8 / 8.085 | 0.1268 | +0.074 (-0.074 to +0.222), 27 days |
| world_no_20_rule | final | 7 | 0 | 1 / 0.964 | 1 / 1.7 | 0.1377 | +0.200 (+0.000 to +0.600), 5 days |
| world_8_books | all | 30 | 6 | 3 / 2.957 | 8 / 5.25 | 0.0986 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 2 | 5 | 0 / 0.191 | 1 / 0.336 | 0.0953 | – |
| world_reliability | all | 36 | 0 | 3 / 4.417 | 7 / 7.845 | 0.1227 | +0.037 (-0.074 to +0.185), 27 days |
| world_reliability | final | 7 | 0 | 0 / 0.941 | 0 / 1.667 | 0.1345 | +0.000 (+0.000 to +0.000), 5 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 36 | 0.11111 | 0.12556 | -1.45 (-10.08 to +9.54), 36 days |
| ranks 2-10 | 324 | 0.12346 | 0.11494 | +0.85 (-3.30 to +5.63), 36 days |
| ranks 11-100 | 3206 | 0.09389 | 0.09709 | -0.34 (-2.35 to +1.65), 36 days |
| rank 101+ | 238132 | 0.06782 | 0.06558 | +0.70 (-0.29 to +1.76), 35 days |

