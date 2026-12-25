# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 4029 (2026-11-19 to 2026-12-25). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

4029 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 274.97 | 284 | 1.033 | 0.57 |
| 0-1 | 304.15 | 309 | 1.016 | 0.29 |
| 0-2 | 202.73 | 181 | 0.893 | -1.58 |
| 0-3 | 96.98 | 97 | 1.0 | 0.0 |
| 0-4 | 38.92 | 40 | 1.028 | 0.18 |
| 1-0 | 367.54 | 399 | 1.086 | 1.73 |
| 1-1 | 461.4 | 465 | 1.008 | 0.18 |
| 1-2 | 275.92 | 243 | 0.881 | -2.06 |
| 1-3 | 123.46 | 117 | 0.948 | -0.59 |
| 1-4 | 46.05 | 44 | 0.955 | -0.31 |
| 2-0 | 288.44 | 262 | 0.908 | -1.63 |
| 2-1 | 329.8 | 326 | 0.988 | -0.22 |
| 2-2 | 202.24 | 230 | 1.137 | 2.01 |
| 2-3 | 85.26 | 85 | 0.997 | -0.03 |
| 2-4 | 30.02 | 31 | 1.033 | 0.18 |
| 3-0 | 161.1 | 162 | 1.006 | 0.07 |
| 3-1 | 173.52 | 154 | 0.887 | -1.52 |
| 3-2 | 101.19 | 133 | 1.314 | 3.21 |
| 3-3 | 42.99 | 53 | 1.233 | 1.54 |
| 3-4 | 14.72 | 12 | 0.815 | -0.71 |
| 4-0 | 73.93 | 82 | 1.109 | 0.96 |
| 4-1 | 75.14 | 70 | 0.932 | -0.6 |
| 4-2 | 41.47 | 46 | 1.109 | 0.71 |
| 4-3 | 17.11 | 12 | 0.701 | -1.24 |
| 4-4 | 6.74 | 6 | 0.89 | -0.28 |
| other | 193.23 | 186 | 0.963 | -0.54 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 274.97 | 284 | 0.56 |
| 1 | 671.69 | 708 | 1.53 |
| 2 | 952.57 | 908 | -1.65 |
| 3 | 863.8 | 828 | -1.37 |
| 4 | 612.07 | 623 | 0.48 |
| 5 | 352.15 | 374 | 1.22 |
| 6+ | 301.75 | 304 | 0.13 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 736.37 | 749 | 0.52 |
| draw 2-2+ | 252.35 | 289 | 2.38 |
| home by 1 | 817.11 | 872 | 2.15 |
| home by 2 | 508.87 | 463 | -2.18 |
| home by 3 | 253.05 | 244 | -0.59 |
| home by 4+ | 176.0 | 173 | -0.23 |
| away by 1 | 681.32 | 652 | -1.23 |
| away by 2 | 360.18 | 334 | -1.45 |
| away by 3 | 153.91 | 151 | -0.24 |
| away by 4+ | 89.85 | 102 | 1.3 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 480 | 0.2743 | 0.2167 | -2.83 |
| 0.3–0.4 | 2354 | 0.3494 | 0.3398 | -0.97 |
| 0.4–0.5 | 798 | 0.4388 | 0.4148 | -1.37 |
| 0.5–1.0 | 397 | 0.5984 | 0.5844 | -0.58 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1249 expected, 0.1226 observed
* top 3: 0.3284 expected, 0.3279 observed
* top 5: 0.4915 expected, 0.4867 observed
* top 7: 0.62 expected, 0.6118 observed
* top 10: 0.7589 expected, 0.763 observed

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
| v51_pooled_bugfix | 1596 | 2.94013 | 0.19875 | 0.4856 / 0.4879 | 0.07095 / 0.0646 | 82288 |
| history_poisson_only | 1525 | 2.99293 | 0.20878 | 0.4564 / 0.4913 | 0.06399 / 0.06499 | 78169 |
| elo_only | 1525 | 2.99852 | 0.21222 | 0.4551 / 0.4763 | 0.06005 / 0.06186 | 78169 |
| venue_only | 1524 | 3.02002 | 0.21015 | 0.4705 / 0.5035 | 0.05766 / 0.06961 | 78169 |
| form_only | 1525 | 3.06733 | 0.21682 | 0.4466 / 0.5048 | 0.05753 / 0.07003 | 78169 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0743 (-0.1217 to -0.0299), 22 days; Bet 1 +0.13 (-0.00 to +0.28), 22 days
* v47_calibrated: log loss -0.0743 (-0.1217 to -0.0299), 22 days; Bet 1 +0.13 (-0.00 to +0.28), 22 days
* dixon_coles: log loss +0.0022 (-0.0008 to +0.0049), 22 days; Bet 1 -0.00 (-0.16 to +0.14), 22 days
* bivariate_poisson: log loss -0.0024 (-0.0066 to +0.0018), 22 days; Bet 1 -0.20 (-0.38 to -0.03), 22 days
* neg_binomial_dc: log loss +0.0023 (-0.0006 to +0.0052), 22 days; Bet 1 -0.03 (-0.25 to +0.17), 22 days
* cell_recalibration: log loss -0.0023 (-0.0070 to +0.0023), 22 days; Bet 1 -0.05 (-0.34 to +0.24), 22 days
* cell_recalibration_by_total_ml: log loss -0.0047 (-0.0083 to -0.0011), 22 days; Bet 1 -0.21 (-0.53 to +0.08), 22 days
* league_total_hierarchical: log loss -0.0125 (-0.0226 to -0.0040), 22 days; Bet 1 -0.06 (-0.42 to +0.31), 22 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0024 (-0.0058 to +0.0007), 22 days; Bet 1 +0.11 (-0.11 to +0.37), 22 days
* history_poisson_only (games with V51 evidence only): log loss -0.0716 (-0.1069 to -0.0378), 22 days; Bet 1 +1.01 (-0.34 to +2.47), 10 days
* elo_only (games with V51 evidence only): log loss -0.0759 (-0.1134 to -0.0410), 22 days; Bet 1 +0.71 (-0.77 to +2.31), 10 days
* venue_only (games with V51 evidence only): log loss -0.0986 (-0.1386 to -0.0622), 22 days; Bet 1 +0.60 (-0.81 to +1.97), 10 days
* form_only (games with V51 evidence only): log loss -0.1629 (-0.2106 to -0.1172), 22 days; Bet 1 -0.45 (-1.95 to +1.34), 10 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 951 | 3.05087 | 0.20734 | 0.4837 / 0.5083 | 0.05548 / 0.06891 | 79517 |
| v47_calibrated | 951 | 3.05087 | 0.20734 | 0.4837 / 0.5083 | 0.05548 / 0.06891 | 79517 |
| v49_smoothed_v51_base | 951 | 2.95147 | 0.20725 | 0.4826 / 0.5012 | 0.05582 / 0.06594 | 79517 |
| dixon_coles | 951 | 2.95046 | 0.20718 | 0.4848 / 0.4943 | 0.0558 / 0.06312 | 79517 |
| bivariate_poisson | 951 | 2.94814 | 0.2071 | 0.4763 / 0.5017 | 0.05621 / 0.06429 | 79517 |
| neg_binomial_dc | 951 | 2.95118 | 0.20717 | 0.4848 / 0.4945 | 0.05473 / 0.06364 | 79517 |
| cell_recalibration | 951 | 2.95021 | 0.20755 | 0.4826 / 0.5025 | 0.05494 / 0.06763 | 79517 |
| cell_recalibration_by_total_ml | 951 | 2.95244 | 0.20748 | 0.4848 / 0.5021 | 0.05559 / 0.06869 | 79517 |
| league_total_hierarchical | 951 | 2.96195 | 0.20738 | 0.4869 / 0.5049 | 0.0554 / 0.06657 | 79517 |
| subset_v51_base | 929 | 2.95695 | 0.2082 | 0.4779 / 0.4993 | 0.05529 / 0.0658 | 78746 |
| v51_pooled_bugfix | 929 | 2.95632 | 0.20839 | 0.4801 / 0.4979 | 0.0558 / 0.06513 | 78746 |
| history_poisson_only | 929 | 2.99134 | 0.21356 | 0.4575 / 0.5032 | 0.04939 / 0.06625 | 78746 |
| elo_only | 929 | 2.99254 | 0.21693 | 0.4661 / 0.4926 | 0.05 / 0.06379 | 78746 |
| venue_only | 928 | 3.033 | 0.21652 | 0.4634 / 0.5171 | 0.05011 / 0.07127 | 78424 |
| form_only | 929 | 3.05231 | 0.22058 | 0.4446 / 0.5103 | 0.04337 / 0.0697 | 78746 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0487 (-0.0987 to -0.0087), 7 days; Bet 1 +0.24 (-0.21 to +0.73), 7 days
* v47_calibrated: log loss -0.0487 (-0.0987 to -0.0087), 7 days; Bet 1 +0.24 (-0.21 to +0.73), 7 days
* dixon_coles: log loss -0.0017 (-0.0053 to +0.0019), 7 days; Bet 1 +0.03 (-0.06 to +0.14), 7 days
* bivariate_poisson: log loss +0.0005 (-0.0074 to +0.0076), 7 days; Bet 1 -0.25 (-0.51 to +0.04), 7 days
* neg_binomial_dc: log loss -0.0030 (-0.0076 to +0.0012), 7 days; Bet 1 +0.08 (-0.25 to +0.49), 7 days
* cell_recalibration: log loss +0.0023 (-0.0034 to +0.0077), 7 days; Bet 1 -0.09 (-1.07 to +0.84), 7 days
* cell_recalibration_by_total_ml: log loss -0.0033 (-0.0095 to +0.0032), 7 days; Bet 1 -0.46 (-1.40 to +0.40), 7 days
* league_total_hierarchical: log loss -0.0038 (-0.0163 to +0.0101), 7 days; Bet 1 -0.05 (-0.58 to +0.53), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss +0.0010 (-0.0018 to +0.0039), 7 days; Bet 1 +0.04 (-0.24 to +0.30), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0269 (-0.0583 to +0.0149), 7 days; Bet 1 +0.30 (-0.94 to +1.87), 7 days
* elo_only (games with V51 evidence only): log loss -0.0286 (-0.0609 to +0.0114), 7 days; Bet 1 -0.22 (-1.47 to +0.92), 7 days
* venue_only (games with V51 evidence only): log loss -0.0717 (-0.1159 to -0.0143), 7 days; Bet 1 -0.46 (-1.29 to +0.47), 6 days
* form_only (games with V51 evidence only): log loss -0.0757 (-0.1133 to -0.0373), 7 days; Bet 1 -0.66 (-1.88 to +0.49), 7 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3495 | 3.02089 | 0.20091 | 0.4867 / 0.502 | 0.06755 / 0.07014 | 273751 |
| v47_calibrated | 3495 | 3.02089 | 0.20091 | 0.4867 / 0.502 | 0.06755 / 0.07014 | 273751 |
| v49_smoothed_v51_base | 3495 | 2.94035 | 0.20094 | 0.4838 / 0.4935 | 0.06717 / 0.06662 | 273751 |
| dixon_coles | 3495 | 2.93838 | 0.20102 | 0.4833 / 0.4855 | 0.06647 / 0.06337 | 273751 |
| bivariate_poisson | 3495 | 2.94072 | 0.20079 | 0.4818 / 0.4931 | 0.06492 / 0.06473 | 273751 |
| neg_binomial_dc | 3495 | 2.93867 | 0.20101 | 0.4815 / 0.4849 | 0.06678 / 0.06365 | 273751 |
| cell_recalibration | 3495 | 2.94255 | 0.20101 | 0.4818 / 0.4983 | 0.06388 / 0.06789 | 273751 |
| cell_recalibration_by_total_ml | 3495 | 2.94415 | 0.20109 | 0.4838 / 0.4977 | 0.06338 / 0.06918 | 273751 |
| league_total_hierarchical | 3495 | 2.94929 | 0.20101 | 0.4853 / 0.5035 | 0.0649 / 0.06938 | 273751 |
| subset_v51_base | 2525 | 2.94554 | 0.20225 | 0.4824 / 0.4916 | 0.06343 / 0.06518 | 161034 |
| v51_pooled_bugfix | 2525 | 2.94609 | 0.2023 | 0.4836 / 0.4916 | 0.06354 / 0.06486 | 161034 |
| history_poisson_only | 2454 | 2.99233 | 0.21059 | 0.4568 / 0.4958 | 0.05666 / 0.06563 | 156915 |
| elo_only | 2454 | 2.99625 | 0.214 | 0.4593 / 0.4825 | 0.055 / 0.06283 | 156915 |
| venue_only | 2452 | 3.02493 | 0.21256 | 0.4678 / 0.5087 | 0.05388 / 0.07044 | 156593 |
| form_only | 2454 | 3.06165 | 0.21824 | 0.4458 / 0.5069 | 0.05042 / 0.06986 | 156915 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0681 (-0.1071 to -0.0341), 29 days; Bet 1 +0.16 (+0.01 to +0.31), 29 days
* v47_calibrated: log loss -0.0681 (-0.1071 to -0.0341), 29 days; Bet 1 +0.16 (+0.01 to +0.31), 29 days
* dixon_coles: log loss +0.0013 (-0.0012 to +0.0036), 29 days; Bet 1 +0.00 (-0.12 to +0.11), 29 days
* bivariate_poisson: log loss -0.0017 (-0.0054 to +0.0019), 29 days; Bet 1 -0.21 (-0.36 to -0.07), 29 days
* neg_binomial_dc: log loss +0.0010 (-0.0016 to +0.0035), 29 days; Bet 1 -0.00 (-0.18 to +0.17), 29 days
* cell_recalibration: log loss -0.0012 (-0.0051 to +0.0023), 29 days; Bet 1 -0.06 (-0.39 to +0.26), 29 days
* cell_recalibration_by_total_ml: log loss -0.0043 (-0.0075 to -0.0013), 29 days; Bet 1 -0.27 (-0.59 to +0.05), 29 days
* league_total_hierarchical: log loss -0.0104 (-0.0188 to -0.0030), 29 days; Bet 1 -0.05 (-0.35 to +0.27), 29 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0016 (-0.0044 to +0.0009), 29 days; Bet 1 +0.09 (-0.09 to +0.30), 29 days
* history_poisson_only (games with V51 evidence only): log loss -0.0608 (-0.0897 to -0.0340), 29 days; Bet 1 +0.72 (-0.28 to +1.83), 17 days
* elo_only (games with V51 evidence only): log loss -0.0645 (-0.0952 to -0.0363), 29 days; Bet 1 +0.33 (-0.66 to +1.49), 17 days
* venue_only (games with V51 evidence only): log loss -0.0921 (-0.1254 to -0.0630), 29 days; Bet 1 +0.20 (-0.78 to +1.24), 16 days
* form_only (games with V51 evidence only): log loss -0.1418 (-0.1810 to -0.1046), 29 days; Bet 1 -0.53 (-1.55 to +0.62), 17 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 54909 | 3720 | 0.06775 | 0.06564 | +0.00 (+0.00 to +0.00), 30 days |
| calibrated_ranking (V47 grid) | development | 54909 | 3751 | 0.06831 | 0.06556 | -0.01 (-0.17 to +0.14), 30 days |
| uncertainty_adjusted | development | 54909 | 3671 | 0.06686 | 0.06516 | -0.09 (-0.31 to +0.13), 30 days |
| diversified (cap 2) | development | 54909 | 3517 | 0.06405 | 0.06147 | -0.46 (-0.84 to -0.13), 30 days |
| diversified (cap 3) | development | 54909 | 3748 | 0.06826 | 0.06522 | -0.01 (-0.17 to +0.12), 30 days |
| winning_margin_first | development | 54909 | 3580 | 0.0652 | 0.06318 | -0.20 (-0.57 to +0.15), 30 days |
| model_consensus | development | 54909 | 3691 | 0.06722 | 0.06544 | -0.07 (-0.22 to +0.08), 30 days |
| robust_max_min | development | 54909 | 3597 | 0.06551 | 0.0646 | -0.16 (-0.45 to +0.12), 30 days |
| top5_joint (live) | final | 10843 | 736 | 0.06788 | 0.07104 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 10843 | 737 | 0.06797 | 0.07099 | +0.18 (-0.30 to +0.71), 7 days |
| uncertainty_adjusted | final | 10843 | 718 | 0.06622 | 0.07067 | -0.17 (-0.51 to +0.11), 7 days |
| diversified (cap 2) | final | 10843 | 701 | 0.06465 | 0.06669 | -0.62 (-1.19 to -0.08), 7 days |
| diversified (cap 3) | final | 10843 | 739 | 0.06815 | 0.07068 | -0.06 (-0.38 to +0.22), 7 days |
| winning_margin_first | final | 10843 | 748 | 0.06898 | 0.06867 | +0.28 (-0.65 to +1.12), 7 days |
| model_consensus | final | 10843 | 722 | 0.06659 | 0.07087 | -0.14 (-0.34 to +0.05), 7 days |
| robust_max_min | final | 10843 | 714 | 0.06585 | 0.07025 | -0.27 (-0.54 to +0.04), 7 days |
| top5_joint (live) | all | 65752 | 4456 | 0.06777 | 0.06653 | +0.00 (+0.00 to +0.00), 37 days |
| calibrated_ranking (V47 grid) | all | 65752 | 4488 | 0.06826 | 0.06646 | +0.03 (-0.14 to +0.18), 37 days |
| uncertainty_adjusted | all | 65752 | 4389 | 0.06675 | 0.06607 | -0.10 (-0.29 to +0.08), 37 days |
| diversified (cap 2) | all | 65752 | 4218 | 0.06415 | 0.06233 | -0.49 (-0.83 to -0.21), 37 days |
| diversified (cap 3) | all | 65752 | 4487 | 0.06824 | 0.06612 | -0.02 (-0.15 to +0.10), 37 days |
| winning_margin_first | all | 65752 | 4328 | 0.06582 | 0.06408 | -0.11 (-0.47 to +0.23), 37 days |
| model_consensus | all | 65752 | 4413 | 0.06712 | 0.06634 | -0.08 (-0.21 to +0.04), 37 days |
| robust_max_min | all | 65752 | 4311 | 0.06556 | 0.06553 | -0.18 (-0.42 to +0.05), 37 days |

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

