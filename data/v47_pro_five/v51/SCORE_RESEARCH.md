# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3981 (2026-11-19 to 2026-12-24). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3981 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 270.76 | 283 | 1.045 | 0.78 |
| 0-1 | 299.38 | 304 | 1.015 | 0.28 |
| 0-2 | 199.45 | 178 | 0.892 | -1.57 |
| 0-3 | 95.35 | 96 | 1.007 | 0.07 |
| 0-4 | 38.23 | 40 | 1.046 | 0.29 |
| 1-0 | 363.12 | 395 | 1.088 | 1.77 |
| 1-1 | 455.65 | 459 | 1.007 | 0.17 |
| 1-2 | 272.41 | 236 | 0.866 | -2.29 |
| 1-3 | 121.82 | 117 | 0.96 | -0.45 |
| 1-4 | 45.4 | 43 | 0.947 | -0.36 |
| 2-0 | 285.57 | 258 | 0.903 | -1.71 |
| 2-1 | 326.53 | 324 | 0.992 | -0.15 |
| 2-2 | 200.15 | 227 | 1.134 | 1.95 |
| 2-3 | 84.34 | 82 | 0.972 | -0.26 |
| 2-4 | 29.68 | 31 | 1.045 | 0.24 |
| 3-0 | 159.69 | 159 | 0.996 | -0.06 |
| 3-1 | 172.08 | 153 | 0.889 | -1.49 |
| 3-2 | 100.32 | 132 | 1.316 | 3.21 |
| 3-3 | 42.6 | 53 | 1.244 | 1.6 |
| 3-4 | 14.57 | 12 | 0.823 | -0.68 |
| 4-0 | 73.3 | 82 | 1.119 | 1.04 |
| 4-1 | 74.59 | 70 | 0.938 | -0.54 |
| 4-2 | 41.17 | 46 | 1.117 | 0.76 |
| 4-3 | 16.98 | 12 | 0.707 | -1.21 |
| 4-4 | 6.68 | 6 | 0.898 | -0.26 |
| other | 191.17 | 183 | 0.957 | -0.62 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 270.76 | 283 | 0.77 |
| 1 | 662.51 | 699 | 1.55 |
| 2 | 940.67 | 895 | -1.7 |
| 3 | 853.97 | 815 | -1.5 |
| 4 | 605.59 | 619 | 0.59 |
| 5 | 348.63 | 368 | 1.09 |
| 6+ | 298.88 | 302 | 0.19 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 726.41 | 742 | 0.64 |
| draw 2-2+ | 249.82 | 286 | 2.36 |
| home by 1 | 808.42 | 865 | 2.23 |
| home by 2 | 504.22 | 458 | -2.2 |
| home by 3 | 250.99 | 240 | -0.72 |
| home by 4+ | 174.48 | 172 | -0.19 |
| away by 1 | 671.96 | 637 | -1.48 |
| away by 2 | 354.88 | 331 | -1.33 |
| away by 3 | 151.5 | 149 | -0.21 |
| away by 4+ | 88.32 | 101 | 1.36 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 466 | 0.2746 | 0.2124 | -3.01 |
| 0.3–0.4 | 2329 | 0.3494 | 0.3413 | -0.81 |
| 0.4–0.5 | 795 | 0.4389 | 0.4151 | -1.35 |
| 0.5–1.0 | 391 | 0.5981 | 0.5806 | -0.72 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1247 expected, 0.1221 observed
* top 3: 0.328 expected, 0.3278 observed
* top 5: 0.491 expected, 0.4866 observed
* top 7: 0.6195 expected, 0.6112 observed
* top 10: 0.7584 expected, 0.7621 observed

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
| v51_pooled_bugfix | 1534 | 2.94456 | 0.1993 | 0.487 / 0.4877 | 0.07064 / 0.06454 | 81013 |
| history_poisson_only | 1463 | 2.99358 | 0.2088 | 0.4532 / 0.4947 | 0.06158 / 0.06604 | 76894 |
| elo_only | 1463 | 2.99832 | 0.21241 | 0.4539 / 0.4764 | 0.05971 / 0.06185 | 76894 |
| venue_only | 1462 | 3.01173 | 0.2093 | 0.4637 / 0.5034 | 0.05664 / 0.06971 | 76894 |
| form_only | 1463 | 3.05931 | 0.21608 | 0.4429 / 0.5038 | 0.05794 / 0.06966 | 76894 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0623 (-0.1054 to -0.0240), 21 days; Bet 1 +0.13 (-0.01 to +0.28), 21 days
* v47_calibrated: log loss -0.0623 (-0.1054 to -0.0240), 21 days; Bet 1 +0.13 (-0.01 to +0.28), 21 days
* dixon_coles: log loss +0.0026 (-0.0006 to +0.0052), 21 days; Bet 1 -0.01 (-0.17 to +0.14), 21 days
* bivariate_poisson: log loss -0.0018 (-0.0063 to +0.0024), 21 days; Bet 1 -0.22 (-0.40 to -0.04), 21 days
* neg_binomial_dc: log loss +0.0027 (-0.0004 to +0.0054), 21 days; Bet 1 -0.04 (-0.25 to +0.16), 21 days
* cell_recalibration: log loss -0.0024 (-0.0072 to +0.0021), 21 days; Bet 1 -0.09 (-0.37 to +0.22), 21 days
* cell_recalibration_by_total_ml: log loss -0.0048 (-0.0085 to -0.0011), 21 days; Bet 1 -0.24 (-0.56 to +0.06), 21 days
* league_total_hierarchical: log loss -0.0126 (-0.0229 to -0.0035), 21 days; Bet 1 -0.00 (-0.37 to +0.37), 21 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0024 (-0.0059 to +0.0009), 21 days; Bet 1 +0.10 (-0.14 to +0.37), 21 days
* history_poisson_only (games with V51 evidence only): log loss -0.0659 (-0.1007 to -0.0338), 21 days; Bet 1 +1.37 (+0.05 to +2.96), 9 days
* elo_only (games with V51 evidence only): log loss -0.0711 (-0.1095 to -0.0370), 21 days; Bet 1 +0.99 (-0.52 to +2.69), 9 days
* venue_only (games with V51 evidence only): log loss -0.0850 (-0.1227 to -0.0521), 21 days; Bet 1 +0.89 (-0.34 to +2.19), 9 days
* form_only (games with V51 evidence only): log loss -0.1503 (-0.1972 to -0.1070), 21 days; Bet 1 +0.00 (-1.51 to +1.73), 9 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 966 | 3.07168 | 0.20686 | 0.4814 / 0.5063 | 0.05553 / 0.06879 | 79845 |
| v47_calibrated | 966 | 3.07168 | 0.20686 | 0.4814 / 0.5063 | 0.05553 / 0.06879 | 79845 |
| v49_smoothed_v51_base | 966 | 2.95249 | 0.20675 | 0.4814 / 0.4992 | 0.05586 / 0.06583 | 79845 |
| dixon_coles | 966 | 2.95162 | 0.20668 | 0.4834 / 0.4924 | 0.05586 / 0.06302 | 79845 |
| bivariate_poisson | 966 | 2.94999 | 0.20663 | 0.4762 / 0.4997 | 0.05638 / 0.06418 | 79845 |
| neg_binomial_dc | 966 | 2.95234 | 0.20666 | 0.4824 / 0.4925 | 0.05478 / 0.06353 | 79845 |
| cell_recalibration | 966 | 2.95051 | 0.20694 | 0.4876 / 0.5003 | 0.0555 / 0.0675 | 79845 |
| cell_recalibration_by_total_ml | 966 | 2.95286 | 0.20689 | 0.4886 / 0.5002 | 0.0561 / 0.06857 | 79845 |
| league_total_hierarchical | 966 | 2.96241 | 0.20687 | 0.4834 / 0.5025 | 0.05544 / 0.06645 | 79845 |
| subset_v51_base | 944 | 2.95912 | 0.20776 | 0.4756 / 0.4974 | 0.05536 / 0.06568 | 79023 |
| v51_pooled_bugfix | 944 | 2.95853 | 0.20788 | 0.4788 / 0.4959 | 0.05617 / 0.06504 | 79023 |
| history_poisson_only | 944 | 2.99965 | 0.21287 | 0.4703 / 0.5064 | 0.05061 / 0.0677 | 79023 |
| elo_only | 944 | 3.00024 | 0.21649 | 0.4661 / 0.49 | 0.05023 / 0.06362 | 79023 |
| venue_only | 943 | 3.03132 | 0.21573 | 0.4687 / 0.5163 | 0.05038 / 0.07131 | 78701 |
| form_only | 944 | 3.05345 | 0.21904 | 0.4502 / 0.5069 | 0.0442 / 0.0691 | 79023 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0955 (-0.1847 to -0.0249), 7 days; Bet 1 +0.24 (-0.22 to +0.72), 7 days
* v47_calibrated: log loss -0.0955 (-0.1847 to -0.0249), 7 days; Bet 1 +0.24 (-0.22 to +0.72), 7 days
* dixon_coles: log loss -0.0019 (-0.0053 to +0.0018), 7 days; Bet 1 +0.04 (-0.05 to +0.14), 7 days
* bivariate_poisson: log loss -0.0012 (-0.0095 to +0.0067), 7 days; Bet 1 -0.12 (-0.37 to +0.14), 7 days
* neg_binomial_dc: log loss -0.0032 (-0.0076 to +0.0010), 7 days; Bet 1 +0.07 (-0.19 to +0.43), 7 days
* cell_recalibration: log loss +0.0044 (+0.0012 to +0.0085), 7 days; Bet 1 +0.49 (-0.04 to +1.06), 7 days
* cell_recalibration_by_total_ml: log loss -0.0015 (-0.0069 to +0.0043), 7 days; Bet 1 +0.08 (-0.41 to +0.64), 7 days
* league_total_hierarchical: log loss -0.0020 (-0.0141 to +0.0126), 7 days; Bet 1 +0.01 (-0.51 to +0.56), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss +0.0008 (-0.0017 to +0.0031), 7 days; Bet 1 +0.18 (+0.08 to +0.29), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0408 (-0.0999 to +0.0203), 7 days; Bet 1 +0.04 (-1.37 to +1.70), 7 days
* elo_only (games with V51 evidence only): log loss -0.0382 (-0.0914 to +0.0115), 7 days; Bet 1 +0.03 (-0.88 to +0.97), 7 days
* venue_only (games with V51 evidence only): log loss -0.0748 (-0.1439 to -0.0039), 7 days; Bet 1 -0.42 (-2.44 to +1.69), 6 days
* form_only (games with V51 evidence only): log loss -0.0843 (-0.1510 to -0.0272), 7 days; Bet 1 -0.84 (-2.18 to +0.56), 7 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3447 | 3.02456 | 0.20108 | 0.4865 / 0.5015 | 0.06741 / 0.07009 | 272753 |
| v47_calibrated | 3447 | 3.02456 | 0.20108 | 0.4865 / 0.5015 | 0.06741 / 0.07009 | 272753 |
| v49_smoothed_v51_base | 3447 | 2.94287 | 0.20112 | 0.4836 / 0.493 | 0.06703 / 0.06657 | 272753 |
| dixon_coles | 3447 | 2.94081 | 0.20119 | 0.483 / 0.485 | 0.06633 / 0.06332 | 272753 |
| bivariate_poisson | 3447 | 2.9432 | 0.20097 | 0.4819 / 0.4926 | 0.0648 / 0.06467 | 272753 |
| neg_binomial_dc | 3447 | 2.94111 | 0.20118 | 0.481 / 0.4843 | 0.06663 / 0.0636 | 272753 |
| cell_recalibration | 3447 | 2.9449 | 0.20117 | 0.4822 / 0.4978 | 0.06384 / 0.06784 | 272753 |
| cell_recalibration_by_total_ml | 3447 | 2.94651 | 0.20126 | 0.4842 / 0.4972 | 0.06334 / 0.06913 | 272753 |
| league_total_hierarchical | 3447 | 2.95165 | 0.20117 | 0.4845 / 0.503 | 0.06481 / 0.06933 | 272753 |
| subset_v51_base | 2478 | 2.94942 | 0.20254 | 0.4818 / 0.4909 | 0.06317 / 0.06509 | 160036 |
| v51_pooled_bugfix | 2478 | 2.94988 | 0.20257 | 0.4839 / 0.4908 | 0.0635 / 0.06479 | 160036 |
| history_poisson_only | 2407 | 2.99596 | 0.2104 | 0.4599 / 0.4992 | 0.05602 / 0.06688 | 155917 |
| elo_only | 2407 | 2.99908 | 0.21401 | 0.4587 / 0.4818 | 0.0549 / 0.06275 | 155917 |
| venue_only | 2405 | 3.01941 | 0.21182 | 0.4657 / 0.5085 | 0.05347 / 0.07052 | 155595 |
| form_only | 2407 | 3.05701 | 0.21724 | 0.4458 / 0.505 | 0.05098 / 0.06937 | 155917 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0706 (-0.1094 to -0.0362), 28 days; Bet 1 +0.16 (-0.00 to +0.32), 28 days
* v47_calibrated: log loss -0.0706 (-0.1094 to -0.0362), 28 days; Bet 1 +0.16 (-0.00 to +0.32), 28 days
* dixon_coles: log loss +0.0014 (-0.0011 to +0.0039), 28 days; Bet 1 +0.00 (-0.13 to +0.12), 28 days
* bivariate_poisson: log loss -0.0017 (-0.0057 to +0.0022), 28 days; Bet 1 -0.19 (-0.35 to -0.05), 28 days
* neg_binomial_dc: log loss +0.0012 (-0.0015 to +0.0038), 28 days; Bet 1 -0.01 (-0.20 to +0.16), 28 days
* cell_recalibration: log loss -0.0007 (-0.0048 to +0.0030), 28 days; Bet 1 +0.05 (-0.21 to +0.33), 28 days
* cell_recalibration_by_total_ml: log loss -0.0040 (-0.0070 to -0.0009), 28 days; Bet 1 -0.16 (-0.43 to +0.12), 28 days
* league_total_hierarchical: log loss -0.0100 (-0.0184 to -0.0021), 28 days; Bet 1 -0.00 (-0.31 to +0.32), 28 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0016 (-0.0044 to +0.0009), 28 days; Bet 1 +0.12 (-0.07 to +0.33), 28 days
* history_poisson_only (games with V51 evidence only): log loss -0.0596 (-0.0886 to -0.0305), 28 days; Bet 1 +0.79 (-0.27 to +2.00), 16 days
* elo_only (games with V51 evidence only): log loss -0.0629 (-0.0949 to -0.0329), 28 days; Bet 1 +0.57 (-0.41 to +1.70), 16 days
* venue_only (games with V51 evidence only): log loss -0.0824 (-0.1156 to -0.0509), 28 days; Bet 1 +0.37 (-0.81 to +1.55), 15 days
* form_only (games with V51 evidence only): log loss -0.1338 (-0.1744 to -0.0960), 28 days; Bet 1 -0.37 (-1.42 to +0.91), 16 days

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
| top5_joint (live) | final | 11171 | 757 | 0.06776 | 0.07009 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 11171 | 760 | 0.06803 | 0.07004 | +0.19 (-0.28 to +0.69), 7 days |
| uncertainty_adjusted | final | 11171 | 740 | 0.06624 | 0.06972 | -0.16 (-0.34 to +0.04), 7 days |
| diversified (cap 2) | final | 11171 | 735 | 0.0658 | 0.06579 | -0.40 (-0.74 to -0.03), 7 days |
| diversified (cap 3) | final | 11171 | 770 | 0.06893 | 0.06974 | +0.09 (-0.14 to +0.27), 7 days |
| winning_margin_first | final | 11171 | 781 | 0.06991 | 0.06758 | +0.39 (-0.65 to +1.28), 7 days |
| model_consensus | final | 11171 | 748 | 0.06696 | 0.06992 | -0.09 (-0.25 to +0.07), 7 days |
| robust_max_min | final | 11171 | 736 | 0.06588 | 0.06929 | -0.23 (-0.52 to +0.09), 7 days |
| top5_joint (live) | all | 64754 | 4351 | 0.06719 | 0.06633 | +0.00 (+0.00 to +0.00), 36 days |
| calibrated_ranking (V47 grid) | all | 64754 | 4383 | 0.06769 | 0.06625 | +0.02 (-0.15 to +0.19), 36 days |
| uncertainty_adjusted | all | 64754 | 4290 | 0.06625 | 0.06586 | -0.10 (-0.27 to +0.09), 36 days |
| diversified (cap 2) | all | 64754 | 4133 | 0.06383 | 0.06214 | -0.45 (-0.77 to -0.17), 36 days |
| diversified (cap 3) | all | 64754 | 4389 | 0.06778 | 0.06592 | -0.00 (-0.13 to +0.12), 36 days |
| winning_margin_first | all | 64754 | 4221 | 0.06519 | 0.06387 | -0.12 (-0.50 to +0.24), 36 days |
| model_consensus | all | 64754 | 4311 | 0.06658 | 0.06613 | -0.08 (-0.21 to +0.06), 36 days |
| robust_max_min | all | 64754 | 4218 | 0.06514 | 0.06532 | -0.16 (-0.40 to +0.10), 36 days |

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
| ranks 11-100 | 3206 | 0.0942 | 0.09707 | -0.30 (-2.32 to +1.70), 36 days |
| rank 101+ | 238089 | 0.06783 | 0.06558 | +0.72 (-0.28 to +1.78), 35 days |

