# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 4032 (2026-11-19 to 2026-12-25). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

4032 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 275.11 | 284 | 1.032 | 0.56 |
| 0-1 | 304.34 | 309 | 1.015 | 0.28 |
| 0-2 | 202.94 | 181 | 0.892 | -1.59 |
| 0-3 | 97.15 | 98 | 1.009 | 0.09 |
| 0-4 | 39.02 | 40 | 1.025 | 0.16 |
| 1-0 | 367.76 | 400 | 1.088 | 1.77 |
| 1-1 | 461.63 | 466 | 1.009 | 0.22 |
| 1-2 | 276.1 | 243 | 0.88 | -2.07 |
| 1-3 | 123.58 | 117 | 0.947 | -0.6 |
| 1-4 | 46.12 | 44 | 0.954 | -0.32 |
| 2-0 | 288.65 | 262 | 0.908 | -1.64 |
| 2-1 | 329.96 | 326 | 0.988 | -0.23 |
| 2-2 | 202.34 | 230 | 1.137 | 2.0 |
| 2-3 | 85.31 | 85 | 0.996 | -0.03 |
| 2-4 | 30.04 | 31 | 1.032 | 0.18 |
| 3-0 | 161.26 | 162 | 1.005 | 0.06 |
| 3-1 | 173.62 | 154 | 0.887 | -1.53 |
| 3-2 | 101.23 | 133 | 1.314 | 3.2 |
| 3-3 | 43.01 | 53 | 1.232 | 1.53 |
| 3-4 | 14.73 | 12 | 0.815 | -0.71 |
| 4-0 | 74.02 | 82 | 1.108 | 0.95 |
| 4-1 | 75.19 | 70 | 0.931 | -0.61 |
| 4-2 | 41.49 | 46 | 1.109 | 0.71 |
| 4-3 | 17.12 | 12 | 0.701 | -1.24 |
| 4-4 | 6.74 | 6 | 0.89 | -0.29 |
| other | 193.54 | 186 | 0.961 | -0.57 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 275.11 | 284 | 0.56 |
| 1 | 672.1 | 709 | 1.56 |
| 2 | 953.22 | 909 | -1.64 |
| 3 | 864.47 | 829 | -1.36 |
| 4 | 612.58 | 623 | 0.46 |
| 5 | 352.47 | 374 | 1.2 |
| 6+ | 302.04 | 304 | 0.12 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 736.74 | 750 | 0.54 |
| draw 2-2+ | 252.48 | 289 | 2.37 |
| home by 1 | 817.55 | 873 | 2.17 |
| home by 2 | 509.2 | 463 | -2.19 |
| home by 3 | 253.27 | 244 | -0.6 |
| home by 4+ | 176.2 | 173 | -0.25 |
| away by 1 | 681.74 | 652 | -1.25 |
| away by 2 | 360.53 | 334 | -1.46 |
| away by 3 | 154.16 | 152 | -0.18 |
| away by 4+ | 90.12 | 102 | 1.27 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 480 | 0.2743 | 0.2167 | -2.83 |
| 0.3–0.4 | 2355 | 0.3494 | 0.3397 | -0.99 |
| 0.4–0.5 | 798 | 0.4388 | 0.4148 | -1.37 |
| 0.5–1.0 | 399 | 0.5986 | 0.584 | -0.61 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1249 expected, 0.1228 observed
* top 3: 0.3284 expected, 0.3284 observed
* top 5: 0.4915 expected, 0.4871 observed
* top 7: 0.6201 expected, 0.6121 observed
* top 10: 0.7589 expected, 0.7631 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2544 | 3.00969 | 0.1985 | 0.4878 / 0.4997 | 0.07249 / 0.07064 | 194234 |
| v47_calibrated | 2544 | 3.00969 | 0.1985 | 0.4878 / 0.4997 | 0.07249 / 0.07064 | 194234 |
| v49_smoothed_v51_base | 2544 | 2.9362 | 0.19859 | 0.4843 / 0.4906 | 0.07182 / 0.0669 | 194234 |
| dixon_coles | 2544 | 2.93386 | 0.19871 | 0.4827 / 0.4823 | 0.07084 / 0.06347 | 194234 |
| bivariate_poisson | 2544 | 2.93794 | 0.19844 | 0.4839 / 0.4899 | 0.06848 / 0.0649 | 194234 |
| neg_binomial_dc | 2544 | 2.93399 | 0.19871 | 0.4803 / 0.4813 | 0.07171 / 0.06366 | 194234 |
| cell_recalibration | 2544 | 2.93969 | 0.19856 | 0.4815 / 0.4967 | 0.06754 / 0.06801 | 194234 |
| cell_recalibration_by_total_ml | 2544 | 2.94105 | 0.1987 | 0.4835 / 0.4961 | 0.06656 / 0.06938 | 194234 |
| league_total_hierarchical | 2544 | 2.94456 | 0.19863 | 0.4847 / 0.503 | 0.06879 / 0.07053 | 194234 |
| subset_v51_base | 1596 | 2.9389 | 0.19879 | 0.485 / 0.4871 | 0.07121 / 0.06459 | 82288 |
| v51_pooled_bugfix | 1596 | 2.94032 | 0.19881 | 0.4875 / 0.488 | 0.07107 / 0.06465 | 82288 |
| history_poisson_only | 1525 | 2.99392 | 0.20871 | 0.4538 / 0.4948 | 0.06201 / 0.06607 | 78169 |
| elo_only | 1525 | 2.99863 | 0.21226 | 0.4551 / 0.4763 | 0.05999 / 0.06185 | 78169 |
| venue_only | 1524 | 3.0132 | 0.20939 | 0.4639 / 0.5036 | 0.05677 / 0.06974 | 78169 |
| form_only | 1525 | 3.05964 | 0.21575 | 0.4466 / 0.5038 | 0.05849 / 0.06966 | 78169 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0743 (-0.1217 to -0.0299), 22 days; Bet 1 +0.13 (-0.00 to +0.28), 22 days
* v47_calibrated: log loss -0.0743 (-0.1217 to -0.0299), 22 days; Bet 1 +0.13 (-0.00 to +0.28), 22 days
* dixon_coles: log loss +0.0022 (-0.0008 to +0.0049), 22 days; Bet 1 -0.00 (-0.16 to +0.14), 22 days
* bivariate_poisson: log loss -0.0024 (-0.0066 to +0.0018), 22 days; Bet 1 -0.20 (-0.38 to -0.03), 22 days
* neg_binomial_dc: log loss +0.0023 (-0.0006 to +0.0052), 22 days; Bet 1 -0.03 (-0.25 to +0.17), 22 days
* cell_recalibration: log loss -0.0023 (-0.0070 to +0.0023), 22 days; Bet 1 -0.05 (-0.34 to +0.24), 22 days
* cell_recalibration_by_total_ml: log loss -0.0047 (-0.0083 to -0.0011), 22 days; Bet 1 -0.21 (-0.53 to +0.08), 22 days
* league_total_hierarchical: log loss -0.0125 (-0.0226 to -0.0040), 22 days; Bet 1 -0.06 (-0.42 to +0.31), 22 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0025 (-0.0062 to +0.0007), 22 days; Bet 1 +0.08 (-0.15 to +0.34), 22 days
* history_poisson_only (games with V51 evidence only): log loss -0.0709 (-0.1049 to -0.0377), 22 days; Bet 1 +1.12 (-0.14 to +2.63), 10 days
* elo_only (games with V51 evidence only): log loss -0.0760 (-0.1136 to -0.0412), 22 days; Bet 1 +0.67 (-0.79 to +2.26), 10 days
* venue_only (games with V51 evidence only): log loss -0.0912 (-0.1299 to -0.0563), 22 days; Bet 1 +0.47 (-0.96 to +1.81), 10 days
* form_only (games with V51 evidence only): log loss -0.1543 (-0.1996 to -0.1111), 22 days; Bet 1 -0.06 (-1.37 to +1.53), 10 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 954 | 3.04765 | 0.20686 | 0.4853 / 0.5084 | 0.05568 / 0.06894 | 79604 |
| v47_calibrated | 954 | 3.04765 | 0.20686 | 0.4853 / 0.5084 | 0.05568 / 0.06894 | 79604 |
| v49_smoothed_v51_base | 954 | 2.94866 | 0.20677 | 0.4843 / 0.5012 | 0.056 / 0.06597 | 79604 |
| dixon_coles | 954 | 2.94774 | 0.20671 | 0.4864 / 0.4944 | 0.05598 / 0.06315 | 79604 |
| bivariate_poisson | 954 | 2.94525 | 0.20662 | 0.478 / 0.5018 | 0.05647 / 0.06432 | 79604 |
| neg_binomial_dc | 954 | 2.94842 | 0.2067 | 0.4864 / 0.4945 | 0.05492 / 0.06366 | 79604 |
| cell_recalibration | 954 | 2.94728 | 0.20707 | 0.4843 / 0.5025 | 0.0552 / 0.06765 | 79604 |
| cell_recalibration_by_total_ml | 954 | 2.94952 | 0.207 | 0.4864 / 0.5021 | 0.05579 / 0.06871 | 79604 |
| league_total_hierarchical | 954 | 2.95898 | 0.20691 | 0.4885 / 0.5049 | 0.05559 / 0.0666 | 79604 |
| subset_v51_base | 932 | 2.95405 | 0.20771 | 0.4796 / 0.4993 | 0.05547 / 0.06583 | 78833 |
| v51_pooled_bugfix | 932 | 2.95377 | 0.20775 | 0.4807 / 0.4977 | 0.05625 / 0.06515 | 78833 |
| history_poisson_only | 932 | 2.98911 | 0.21299 | 0.4721 / 0.5086 | 0.05033 / 0.06791 | 78833 |
| elo_only | 932 | 2.99038 | 0.2165 | 0.4667 / 0.4925 | 0.05003 / 0.0638 | 78833 |
| venue_only | 931 | 3.02155 | 0.21548 | 0.4683 / 0.5188 | 0.0505 / 0.07158 | 78511 |
| form_only | 932 | 3.03813 | 0.21889 | 0.4474 / 0.5095 | 0.04463 / 0.06936 | 78833 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0485 (-0.0985 to -0.0084), 7 days; Bet 1 +0.25 (-0.19 to +0.73), 7 days
* v47_calibrated: log loss -0.0485 (-0.0985 to -0.0084), 7 days; Bet 1 +0.25 (-0.19 to +0.73), 7 days
* dixon_coles: log loss -0.0019 (-0.0056 to +0.0018), 7 days; Bet 1 +0.02 (-0.06 to +0.13), 7 days
* bivariate_poisson: log loss +0.0007 (-0.0072 to +0.0078), 7 days; Bet 1 -0.16 (-0.47 to +0.13), 7 days
* neg_binomial_dc: log loss -0.0031 (-0.0077 to +0.0010), 7 days; Bet 1 +0.09 (-0.25 to +0.50), 7 days
* cell_recalibration: log loss +0.0027 (-0.0020 to +0.0077), 7 days; Bet 1 +0.03 (-0.76 to +0.84), 7 days
* cell_recalibration_by_total_ml: log loss -0.0029 (-0.0088 to +0.0033), 7 days; Bet 1 -0.39 (-1.23 to +0.40), 7 days
* league_total_hierarchical: log loss -0.0033 (-0.0155 to +0.0103), 7 days; Bet 1 -0.02 (-0.52 to +0.55), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss +0.0000 (-0.0030 to +0.0035), 7 days; Bet 1 +0.20 (+0.06 to +0.34), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0312 (-0.0716 to +0.0231), 7 days; Bet 1 -0.37 (-2.11 to +1.59), 7 days
* elo_only (games with V51 evidence only): log loss -0.0303 (-0.0643 to +0.0111), 7 days; Bet 1 -0.35 (-1.86 to +0.92), 7 days
* venue_only (games with V51 evidence only): log loss -0.0679 (-0.1219 to -0.0029), 7 days; Bet 1 -0.51 (-2.55 to +1.82), 6 days
* form_only (games with V51 evidence only): log loss -0.0631 (-0.0984 to -0.0267), 7 days; Bet 1 -0.48 (-2.03 to +0.96), 7 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3498 | 3.02004 | 0.20078 | 0.4871 / 0.5021 | 0.0676 / 0.07015 | 273838 |
| v47_calibrated | 3498 | 3.02004 | 0.20078 | 0.4871 / 0.5021 | 0.0676 / 0.07015 | 273838 |
| v49_smoothed_v51_base | 3498 | 2.93959 | 0.20082 | 0.4843 / 0.4935 | 0.06722 / 0.06663 | 273838 |
| dixon_coles | 3498 | 2.93764 | 0.20089 | 0.4837 / 0.4856 | 0.06652 / 0.06338 | 273838 |
| bivariate_poisson | 3498 | 2.93994 | 0.20067 | 0.4823 / 0.4932 | 0.06499 / 0.06473 | 273838 |
| neg_binomial_dc | 3498 | 2.93792 | 0.20089 | 0.482 / 0.4849 | 0.06683 / 0.06366 | 273838 |
| cell_recalibration | 3498 | 2.94176 | 0.20088 | 0.4823 / 0.4983 | 0.06395 / 0.0679 | 273838 |
| cell_recalibration_by_total_ml | 3498 | 2.94336 | 0.20096 | 0.4843 / 0.4977 | 0.06343 / 0.06919 | 273838 |
| league_total_hierarchical | 3498 | 2.9485 | 0.20089 | 0.4857 / 0.5035 | 0.06495 / 0.06939 | 273838 |
| subset_v51_base | 2528 | 2.94449 | 0.20208 | 0.483 / 0.4916 | 0.06351 / 0.0652 | 161121 |
| v51_pooled_bugfix | 2528 | 2.94527 | 0.20211 | 0.485 / 0.4916 | 0.06382 / 0.0649 | 161121 |
| history_poisson_only | 2457 | 2.99209 | 0.21033 | 0.4607 / 0.5 | 0.05615 / 0.06699 | 157002 |
| elo_only | 2457 | 2.9955 | 0.21387 | 0.4595 / 0.4824 | 0.05499 / 0.06283 | 157002 |
| venue_only | 2455 | 3.01637 | 0.2117 | 0.4656 / 0.5094 | 0.05363 / 0.07066 | 156680 |
| form_only | 2457 | 3.05148 | 0.21694 | 0.4469 / 0.506 | 0.05153 / 0.06951 | 157002 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0681 (-0.1070 to -0.0341), 29 days; Bet 1 +0.16 (+0.01 to +0.32), 29 days
* v47_calibrated: log loss -0.0681 (-0.1070 to -0.0341), 29 days; Bet 1 +0.16 (+0.01 to +0.32), 29 days
* dixon_coles: log loss +0.0012 (-0.0013 to +0.0035), 29 days; Bet 1 +0.00 (-0.12 to +0.11), 29 days
* bivariate_poisson: log loss -0.0016 (-0.0054 to +0.0020), 29 days; Bet 1 -0.19 (-0.34 to -0.04), 29 days
* neg_binomial_dc: log loss +0.0010 (-0.0016 to +0.0035), 29 days; Bet 1 +0.00 (-0.18 to +0.17), 29 days
* cell_recalibration: log loss -0.0011 (-0.0050 to +0.0024), 29 days; Bet 1 -0.03 (-0.33 to +0.27), 29 days
* cell_recalibration_by_total_ml: log loss -0.0042 (-0.0073 to -0.0012), 29 days; Bet 1 -0.25 (-0.56 to +0.05), 29 days
* league_total_hierarchical: log loss -0.0103 (-0.0187 to -0.0028), 29 days; Bet 1 -0.05 (-0.35 to +0.27), 29 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0019 (-0.0049 to +0.0008), 29 days; Bet 1 +0.11 (-0.07 to +0.31), 29 days
* history_poisson_only (games with V51 evidence only): log loss -0.0613 (-0.0898 to -0.0351), 29 days; Bet 1 +0.51 (-0.64 to +1.76), 17 days
* elo_only (games with V51 evidence only): log loss -0.0650 (-0.0958 to -0.0367), 29 days; Bet 1 +0.25 (-0.78 to +1.42), 17 days
* venue_only (games with V51 evidence only): log loss -0.0856 (-0.1177 to -0.0566), 29 days; Bet 1 +0.10 (-1.14 to +1.38), 16 days
* form_only (games with V51 evidence only): log loss -0.1323 (-0.1700 to -0.0965), 29 days; Bet 1 -0.23 (-1.26 to +0.90), 17 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 54909 | 3712 | 0.0676 | 0.06564 | +0.00 (+0.00 to +0.00), 30 days |
| calibrated_ranking (V47 grid) | development | 54909 | 3743 | 0.06817 | 0.06556 | -0.01 (-0.17 to +0.14), 30 days |
| uncertainty_adjusted | development | 54909 | 3661 | 0.06667 | 0.06515 | -0.09 (-0.30 to +0.11), 30 days |
| diversified (cap 2) | development | 54909 | 3526 | 0.06422 | 0.06147 | -0.44 (-0.83 to -0.10), 30 days |
| diversified (cap 3) | development | 54909 | 3745 | 0.0682 | 0.06522 | -0.01 (-0.16 to +0.13), 30 days |
| winning_margin_first | development | 54909 | 3578 | 0.06516 | 0.06318 | -0.19 (-0.57 to +0.16), 30 days |
| model_consensus | development | 54909 | 3692 | 0.06724 | 0.06543 | -0.06 (-0.21 to +0.09), 30 days |
| robust_max_min | development | 54909 | 3598 | 0.06553 | 0.06459 | -0.15 (-0.43 to +0.12), 30 days |
| top5_joint (live) | final | 10930 | 755 | 0.06908 | 0.07118 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 10930 | 757 | 0.06926 | 0.07112 | +0.20 (-0.29 to +0.71), 7 days |
| uncertainty_adjusted | final | 10930 | 742 | 0.06789 | 0.07081 | -0.10 (-0.49 to +0.27), 7 days |
| diversified (cap 2) | final | 10930 | 716 | 0.06551 | 0.06682 | -0.66 (-1.28 to -0.08), 7 days |
| diversified (cap 3) | final | 10930 | 758 | 0.06935 | 0.07082 | -0.05 (-0.36 to +0.22), 7 days |
| winning_margin_first | final | 10930 | 760 | 0.06953 | 0.06881 | +0.18 (-0.79 to +1.09), 7 days |
| model_consensus | final | 10930 | 746 | 0.06825 | 0.07101 | -0.07 (-0.33 to +0.21), 7 days |
| robust_max_min | final | 10930 | 737 | 0.06743 | 0.07039 | -0.21 (-0.49 to +0.09), 7 days |
| top5_joint (live) | all | 65839 | 4467 | 0.06785 | 0.06656 | +0.00 (+0.00 to +0.00), 37 days |
| calibrated_ranking (V47 grid) | all | 65839 | 4500 | 0.06835 | 0.06648 | +0.03 (-0.14 to +0.19), 37 days |
| uncertainty_adjusted | all | 65839 | 4403 | 0.06688 | 0.06609 | -0.09 (-0.27 to +0.08), 37 days |
| diversified (cap 2) | all | 65839 | 4242 | 0.06443 | 0.06236 | -0.48 (-0.83 to -0.18), 37 days |
| diversified (cap 3) | all | 65839 | 4503 | 0.06839 | 0.06615 | -0.02 (-0.15 to +0.11), 37 days |
| winning_margin_first | all | 65839 | 4338 | 0.06589 | 0.06411 | -0.12 (-0.48 to +0.22), 37 days |
| model_consensus | all | 65839 | 4438 | 0.06741 | 0.06636 | -0.06 (-0.19 to +0.07), 37 days |
| robust_max_min | all | 65839 | 4335 | 0.06584 | 0.06556 | -0.16 (-0.40 to +0.06), 37 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 27 | 10 | 1 / 1.96 | 4 / 3.505 | 0.0726 | +0.000 (+0.000 to +0.000), 27 days |
| big_v49_rule | final | 4 | 3 | 0 / 0.256 | 0 / 0.453 | 0.064 | +0.000 (+0.000 to +0.000), 4 days |
| big_no_20_rule | all | 27 | 10 | 0 / 2.031 | 4 / 3.631 | 0.0752 | -0.037 (-0.111 to +0.000), 27 days |
| big_no_20_rule | final | 4 | 3 | 0 / 0.266 | 0 / 0.472 | 0.0665 | +0.000 (+0.000 to +0.000), 4 days |
| world_v49_rule | all | 37 | 0 | 4 / 4.667 | 7 / 8.29 | 0.1261 | +0.074 (-0.074 to +0.222), 27 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.969 | 0 / 1.718 | 0.1384 | +0.000 (+0.000 to +0.000), 4 days |
| world_no_20_rule | all | 37 | 0 | 4 / 4.713 | 8 / 8.341 | 0.1274 | +0.074 (-0.074 to +0.222), 27 days |
| world_no_20_rule | final | 7 | 0 | 0 / 0.979 | 0 / 1.726 | 0.1398 | +0.000 (+0.000 to +0.000), 4 days |
| world_8_books | all | 31 | 6 | 3 / 3.056 | 8 / 5.431 | 0.0986 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 3 | 4 | 0 / 0.289 | 1 / 0.516 | 0.0965 | – |
| world_reliability | all | 37 | 0 | 3 / 4.563 | 7 / 8.101 | 0.1233 | +0.037 (-0.074 to +0.185), 27 days |
| world_reliability | final | 7 | 0 | 0 / 0.96 | 0 / 1.695 | 0.1371 | +0.000 (+0.000 to +0.000), 4 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 37 | 0.10811 | 0.12612 | -1.80 (-10.30 to +9.06), 37 days |
| ranks 2-10 | 333 | 0.12012 | 0.11541 | +0.47 (-3.90 to +5.06), 37 days |
| ranks 11-100 | 3296 | 0.09254 | 0.0974 | -0.50 (-2.46 to +1.53), 37 days |
| rank 101+ | 238812 | 0.06796 | 0.06561 | +0.79 (-0.17 to +1.84), 36 days |

