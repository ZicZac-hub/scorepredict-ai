# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3287 (2026-11-19 to 2026-12-14). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3287 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 215.57 | 239 | 1.109 | 1.66 |
| 0-1 | 242.35 | 250 | 1.032 | 0.51 |
| 0-2 | 163.54 | 144 | 0.881 | -1.58 |
| 0-3 | 79.03 | 78 | 0.987 | -0.12 |
| 0-4 | 31.9 | 25 | 0.784 | -1.24 |
| 1-0 | 294.11 | 320 | 1.088 | 1.59 |
| 1-1 | 371.69 | 392 | 1.055 | 1.12 |
| 1-2 | 225.79 | 204 | 0.903 | -1.51 |
| 1-3 | 102.01 | 100 | 0.98 | -0.2 |
| 1-4 | 38.21 | 33 | 0.864 | -0.85 |
| 2-0 | 234.59 | 200 | 0.853 | -2.36 |
| 2-1 | 270.57 | 271 | 1.002 | 0.03 |
| 2-2 | 167.77 | 178 | 1.061 | 0.81 |
| 2-3 | 71.29 | 60 | 0.842 | -1.36 |
| 2-4 | 25.2 | 27 | 1.071 | 0.36 |
| 3-0 | 132.73 | 137 | 1.032 | 0.38 |
| 3-1 | 144.39 | 136 | 0.942 | -0.72 |
| 3-2 | 84.92 | 105 | 1.236 | 2.21 |
| 3-3 | 36.19 | 43 | 1.188 | 1.14 |
| 3-4 | 12.49 | 7 | 0.56 | -1.56 |
| 4-0 | 61.33 | 69 | 1.125 | 1.0 |
| 4-1 | 62.93 | 60 | 0.953 | -0.38 |
| 4-2 | 34.96 | 42 | 1.201 | 1.2 |
| 4-3 | 14.53 | 10 | 0.688 | -1.19 |
| 4-4 | 5.8 | 4 | 0.69 | -0.75 |
| other | 163.12 | 153 | 0.938 | -0.83 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 215.57 | 239 | 1.65 |
| 1 | 536.46 | 570 | 1.58 |
| 2 | 769.81 | 736 | -1.39 |
| 3 | 708.12 | 690 | -0.77 |
| 4 | 507.39 | 508 | 0.03 |
| 5 | 294.11 | 291 | -0.19 |
| 6+ | 255.55 | 253 | -0.17 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 587.25 | 631 | 1.99 |
| draw 2-2+ | 210.15 | 225 | 1.06 |
| home by 1 | 665.5 | 707 | 1.8 |
| home by 2 | 418.58 | 381 | -1.97 |
| home by 3 | 209.99 | 204 | -0.43 |
| home by 4+ | 146.86 | 151 | 0.35 |
| away by 1 | 553.12 | 524 | -1.36 |
| away by 2 | 294.15 | 275 | -1.17 |
| away by 3 | 126.49 | 119 | -0.68 |
| away by 4+ | 74.9 | 70 | -0.57 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 233 | 0.2782 | 0.206 | -2.46 |
| 0.3–0.4 | 2062 | 0.3491 | 0.3283 | -1.98 |
| 0.4–0.5 | 662 | 0.4384 | 0.4245 | -0.72 |
| 0.5–1.0 | 330 | 0.5942 | 0.5879 | -0.24 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1226 expected, 0.126 observed
* top 3: 0.3226 expected, 0.3337 observed
* top 5: 0.4839 expected, 0.4971 observed
* top 7: 0.6123 expected, 0.6136 observed
* top 10: 0.7525 expected, 0.7691 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 1822 | 2.98972 | 0.19916 | 0.5038 / 0.5044 | 0.07413 / 0.0728 | 201737 |
| v47_calibrated | 1822 | 2.99101 | 0.19922 | 0.5038 / 0.4963 | 0.07438 / 0.06968 | 201737 |
| v49_smoothed_v51_base | 1822 | 2.92913 | 0.1993 | 0.4967 / 0.4863 | 0.07329 / 0.06602 | 201737 |
| dixon_coles | 1822 | 2.92606 | 0.19942 | 0.4918 / 0.4773 | 0.0716 / 0.06278 | 201737 |
| bivariate_poisson | 1822 | 2.92857 | 0.19924 | 0.4962 / 0.4849 | 0.07075 / 0.06413 | 201737 |
| neg_binomial_dc | 1822 | 2.92568 | 0.19934 | 0.4929 / 0.4772 | 0.0726 / 0.0635 | 201737 |
| cell_recalibration | 1822 | 2.93349 | 0.19942 | 0.4912 / 0.4967 | 0.06859 / 0.06784 | 201737 |
| cell_recalibration_by_total_ml | 1822 | 2.93441 | 0.1995 | 0.4907 / 0.4966 | 0.06854 / 0.06975 | 201737 |
| league_total_hierarchical | 1822 | 2.93148 | 0.19933 | 0.4918 / 0.503 | 0.0728 / 0.07051 | 201737 |
| subset_v51_base | 1117 | 2.92086 | 0.19888 | 0.513 / 0.4869 | 0.07961 / 0.06697 | 101626 |
| v51_pooled_bugfix | 1117 | 2.91967 | 0.1986 | 0.5121 / 0.4868 | 0.07923 / 0.06687 | 101626 |
| history_poisson_only | 753 | 2.98754 | 0.21134 | 0.4714 / 0.4833 | 0.07122 / 0.06438 | 35371 |
| elo_only | 753 | 2.98053 | 0.21345 | 0.4635 / 0.466 | 0.06268 / 0.06011 | 35371 |
| venue_only | 751 | 3.02568 | 0.21435 | 0.4727 / 0.5044 | 0.06445 / 0.07252 | 35080 |
| form_only | 753 | 3.04788 | 0.22033 | 0.4529 / 0.4998 | 0.06104 / 0.07162 | 35371 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0507 (-0.1133 to -0.0081), 11 days; Bet 1 +0.14 (+0.02 to +0.29), 11 days
* v47_calibrated: log loss -0.0519 (-0.1142 to -0.0098), 11 days; Bet 1 +0.15 (-0.00 to +0.32), 11 days
* dixon_coles: log loss +0.0026 (-0.0016 to +0.0065), 11 days; Bet 1 -0.15 (-0.35 to +0.02), 11 days
* bivariate_poisson: log loss -0.0021 (-0.0077 to +0.0039), 11 days; Bet 1 -0.31 (-0.64 to +0.01), 11 days
* neg_binomial_dc: log loss +0.0030 (-0.0011 to +0.0073), 11 days; Bet 1 -0.17 (-0.47 to +0.10), 11 days
* cell_recalibration: log loss -0.0064 (-0.0136 to -0.0010), 11 days; Bet 1 -0.41 (-0.73 to -0.06), 11 days
* cell_recalibration_by_total_ml: log loss -0.0075 (-0.0137 to -0.0017), 11 days; Bet 1 -0.33 (-0.85 to +0.14), 11 days
* league_total_hierarchical: log loss -0.0034 (-0.0106 to +0.0038), 11 days; Bet 1 -0.11 (-0.60 to +0.40), 11 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0011 (-0.0063 to +0.0035), 11 days; Bet 1 +0.44 (-0.16 to +1.13), 11 days
* history_poisson_only (games with V51 evidence only): log loss -0.0712 (-0.1081 to -0.0381), 11 days; Bet 1 -1.17 (-2.19 to -0.10), 9 days
* elo_only (games with V51 evidence only): log loss -0.0631 (-0.0993 to -0.0328), 11 days; Bet 1 -1.53 (-3.64 to +0.03), 9 days
* venue_only (games with V51 evidence only): log loss -0.1050 (-0.1327 to -0.0758), 11 days; Bet 1 -2.07 (-3.76 to -0.52), 9 days
* form_only (games with V51 evidence only): log loss -0.1312 (-0.1587 to -0.1036), 11 days; Bet 1 -3.06 (-5.23 to -1.40), 9 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 929 | 3.03093 | 0.19367 | 0.4941 / 0.4987 | 0.07511 / 0.06847 | 72346 |
| v47_calibrated | 929 | 3.03183 | 0.19379 | 0.4941 / 0.4919 | 0.07511 / 0.0663 | 72346 |
| v49_smoothed_v51_base | 929 | 2.93216 | 0.19396 | 0.493 / 0.4849 | 0.07412 / 0.06363 | 72346 |
| dixon_coles | 929 | 2.9308 | 0.19416 | 0.493 / 0.4784 | 0.07456 / 0.06114 | 72346 |
| bivariate_poisson | 929 | 2.93483 | 0.19364 | 0.4898 / 0.4854 | 0.07156 / 0.06223 | 72346 |
| neg_binomial_dc | 929 | 2.93225 | 0.19421 | 0.4973 / 0.4755 | 0.07483 / 0.05997 | 72346 |
| cell_recalibration | 929 | 2.93325 | 0.19383 | 0.4909 / 0.493 | 0.07242 / 0.06776 | 72346 |
| cell_recalibration_by_total_ml | 929 | 2.9369 | 0.19409 | 0.4962 / 0.4936 | 0.07152 / 0.06977 | 72346 |
| league_total_hierarchical | 929 | 2.94997 | 0.19394 | 0.4952 / 0.4973 | 0.06718 / 0.06726 | 72346 |
| subset_v51_base | 926 | 2.93425 | 0.19401 | 0.4914 / 0.4849 | 0.07407 / 0.06362 | 72064 |
| v51_pooled_bugfix | 926 | 2.93408 | 0.1945 | 0.4924 / 0.4889 | 0.07263 / 0.06493 | 72064 |
| history_poisson_only | 804 | 3.00805 | 0.20626 | 0.4527 / 0.4876 | 0.06399 / 0.06414 | 64087 |
| elo_only | 804 | 3.00357 | 0.2082 | 0.4627 / 0.4754 | 0.06217 / 0.06153 | 64087 |
| venue_only | 802 | 3.0677 | 0.21005 | 0.4589 / 0.5079 | 0.04953 / 0.07187 | 63814 |
| form_only | 804 | 3.07781 | 0.21321 | 0.4403 / 0.503 | 0.05758 / 0.07028 | 64087 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.1059 (-0.1810 to -0.0296), 7 days; Bet 1 +0.05 (-0.11 to +0.18), 7 days
* v47_calibrated: log loss -0.1059 (-0.1804 to -0.0288), 7 days; Bet 1 +0.10 (-0.05 to +0.22), 7 days
* dixon_coles: log loss +0.0021 (-0.0021 to +0.0060), 7 days; Bet 1 -0.00 (-0.10 to +0.08), 7 days
* bivariate_poisson: log loss -0.0019 (-0.0082 to +0.0040), 7 days; Bet 1 -0.03 (-0.23 to +0.21), 7 days
* neg_binomial_dc: log loss +0.0012 (-0.0031 to +0.0056), 7 days; Bet 1 +0.07 (-0.14 to +0.28), 7 days
* cell_recalibration: log loss -0.0008 (-0.0093 to +0.0085), 7 days; Bet 1 +0.07 (-0.24 to +0.51), 7 days
* cell_recalibration_by_total_ml: log loss -0.0040 (-0.0114 to +0.0035), 7 days; Bet 1 -0.19 (-0.73 to +0.28), 7 days
* league_total_hierarchical: log loss -0.0185 (-0.0300 to -0.0063), 7 days; Bet 1 -0.13 (-0.66 to +0.45), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0019 (-0.0083 to +0.0037), 7 days; Bet 1 -0.25 (-0.45 to -0.03), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0954 (-0.1749 to -0.0317), 7 days; Bet 1 -0.86 (-0.86 to -0.86), 1 days
* elo_only (games with V51 evidence only): log loss -0.0865 (-0.1517 to -0.0308), 7 days; Bet 1 -0.75 (-0.75 to -0.75), 1 days
* venue_only (games with V51 evidence only): log loss -0.1519 (-0.2473 to -0.0754), 7 days; Bet 1 -0.86 (-0.86 to -0.86), 1 days
* form_only (games with V51 evidence only): log loss -0.1871 (-0.2734 to -0.1139), 7 days; Bet 1 -1.96 (-1.96 to -1.96), 1 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2751 | 3.00363 | 0.19731 | 0.5005 / 0.5025 | 0.07439 / 0.07166 | 274083 |
| v47_calibrated | 2751 | 3.00479 | 0.19739 | 0.5005 / 0.4948 | 0.07458 / 0.06879 | 274083 |
| v49_smoothed_v51_base | 2751 | 2.93015 | 0.1975 | 0.4955 / 0.4859 | 0.07351 / 0.06539 | 274083 |
| dixon_coles | 2751 | 2.92766 | 0.19765 | 0.4922 / 0.4777 | 0.07238 / 0.06235 | 274083 |
| bivariate_poisson | 2751 | 2.93069 | 0.19735 | 0.494 / 0.4851 | 0.07096 / 0.06363 | 274083 |
| neg_binomial_dc | 2751 | 2.9279 | 0.19761 | 0.4944 / 0.4766 | 0.07319 / 0.06257 | 274083 |
| cell_recalibration | 2751 | 2.93341 | 0.19753 | 0.4911 / 0.4954 | 0.0696 / 0.06782 | 274083 |
| cell_recalibration_by_total_ml | 2751 | 2.93525 | 0.19767 | 0.4925 / 0.4956 | 0.06933 / 0.06976 | 274083 |
| league_total_hierarchical | 2751 | 2.93773 | 0.19751 | 0.4929 / 0.501 | 0.07132 / 0.06965 | 274083 |
| subset_v51_base | 2043 | 2.92693 | 0.19667 | 0.5032 / 0.486 | 0.07731 / 0.06558 | 173690 |
| v51_pooled_bugfix | 2043 | 2.9262 | 0.19674 | 0.5032 / 0.4878 | 0.07649 / 0.06607 | 173690 |
| history_poisson_only | 1557 | 2.99813 | 0.20871 | 0.4618 / 0.4855 | 0.06656 / 0.06422 | 99458 |
| elo_only | 1557 | 2.99243 | 0.21074 | 0.4631 / 0.4708 | 0.06235 / 0.06103 | 99458 |
| venue_only | 1553 | 3.04738 | 0.21213 | 0.4656 / 0.5062 | 0.05483 / 0.0721 | 98894 |
| form_only | 1557 | 3.06334 | 0.21665 | 0.4464 / 0.5014 | 0.05881 / 0.07076 | 99458 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0721 (-0.1188 to -0.0295), 18 days; Bet 1 +0.11 (+0.01 to +0.21), 18 days
* v47_calibrated: log loss -0.0729 (-0.1197 to -0.0304), 18 days; Bet 1 +0.13 (+0.02 to +0.25), 18 days
* dixon_coles: log loss +0.0024 (-0.0007 to +0.0053), 18 days; Bet 1 -0.09 (-0.23 to +0.02), 18 days
* bivariate_poisson: log loss -0.0020 (-0.0063 to +0.0024), 18 days; Bet 1 -0.20 (-0.43 to +0.01), 18 days
* neg_binomial_dc: log loss +0.0023 (-0.0008 to +0.0054), 18 days; Bet 1 -0.08 (-0.28 to +0.10), 18 days
* cell_recalibration: log loss -0.0042 (-0.0099 to +0.0009), 18 days; Bet 1 -0.22 (-0.49 to +0.06), 18 days
* cell_recalibration_by_total_ml: log loss -0.0062 (-0.0108 to -0.0016), 18 days; Bet 1 -0.28 (-0.64 to +0.08), 18 days
* league_total_hierarchical: log loss -0.0093 (-0.0165 to -0.0022), 18 days; Bet 1 -0.11 (-0.48 to +0.27), 18 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0014 (-0.0053 to +0.0024), 18 days; Bet 1 +0.17 (-0.21 to +0.65), 18 days
* history_poisson_only (games with V51 evidence only): log loss -0.0806 (-0.1182 to -0.0462), 18 days; Bet 1 -1.14 (-2.06 to -0.13), 10 days
* elo_only (games with V51 evidence only): log loss -0.0722 (-0.1064 to -0.0411), 18 days; Bet 1 -1.45 (-3.31 to -0.05), 10 days
* venue_only (games with V51 evidence only): log loss -0.1232 (-0.1647 to -0.0870), 18 days; Bet 1 -1.95 (-3.46 to -0.58), 10 days
* form_only (games with V51 evidence only): log loss -0.1529 (-0.1921 to -0.1174), 18 days; Bet 1 -2.95 (-4.95 to -1.41), 10 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 37036 | 2478 | 0.06691 | 0.06382 | +0.00 (+0.00 to +0.00), 19 days |
| calibrated_ranking (V47 grid) | development | 37036 | 2489 | 0.0672 | 0.06371 | -0.05 (-0.23 to +0.11), 19 days |
| uncertainty_adjusted | development | 37036 | 2453 | 0.06623 | 0.06336 | -0.07 (-0.36 to +0.24), 19 days |
| diversified (cap 2) | development | 37036 | 2385 | 0.0644 | 0.05978 | -0.44 (-1.05 to +0.07), 19 days |
| diversified (cap 3) | development | 37036 | 2475 | 0.06683 | 0.0634 | -0.12 (-0.40 to +0.12), 19 days |
| winning_margin_first | development | 37036 | 2409 | 0.06504 | 0.06149 | -0.22 (-0.62 to +0.20), 19 days |
| model_consensus | development | 37036 | 2435 | 0.06575 | 0.06364 | -0.17 (-0.37 to +0.02), 19 days |
| robust_max_min | development | 37036 | 2413 | 0.06515 | 0.06285 | -0.15 (-0.50 to +0.22), 19 days |
| top5_joint (live) | final | 16426 | 1102 | 0.06709 | 0.06494 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 16426 | 1108 | 0.06745 | 0.06487 | +0.04 (-0.10 to +0.18), 7 days |
| uncertainty_adjusted | final | 16426 | 1085 | 0.06605 | 0.06454 | -0.09 (-0.41 to +0.23), 7 days |
| diversified (cap 2) | final | 16426 | 956 | 0.0582 | 0.06089 | -0.91 (-1.41 to -0.50), 7 days |
| diversified (cap 3) | final | 16426 | 1085 | 0.06605 | 0.06453 | -0.06 (-0.31 to +0.24), 7 days |
| winning_margin_first | final | 16426 | 1084 | 0.06599 | 0.06261 | -0.12 (-0.73 to +0.47), 7 days |
| model_consensus | final | 16426 | 1095 | 0.06666 | 0.06477 | -0.02 (-0.27 to +0.23), 7 days |
| robust_max_min | final | 16426 | 1083 | 0.06593 | 0.064 | -0.10 (-0.50 to +0.30), 7 days |
| top5_joint (live) | all | 53462 | 3580 | 0.06696 | 0.06416 | +0.00 (+0.00 to +0.00), 26 days |
| calibrated_ranking (V47 grid) | all | 53462 | 3597 | 0.06728 | 0.06407 | -0.03 (-0.17 to +0.10), 26 days |
| uncertainty_adjusted | all | 53462 | 3538 | 0.06618 | 0.06372 | -0.07 (-0.31 to +0.16), 26 days |
| diversified (cap 2) | all | 53462 | 3341 | 0.06249 | 0.06012 | -0.57 (-1.04 to -0.18), 26 days |
| diversified (cap 3) | all | 53462 | 3560 | 0.06659 | 0.06375 | -0.11 (-0.33 to +0.09), 26 days |
| winning_margin_first | all | 53462 | 3493 | 0.06534 | 0.06183 | -0.19 (-0.54 to +0.14), 26 days |
| model_consensus | all | 53462 | 3530 | 0.06603 | 0.06399 | -0.13 (-0.30 to +0.02), 26 days |
| robust_max_min | all | 53462 | 3496 | 0.06539 | 0.0632 | -0.14 (-0.42 to +0.15), 26 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 21 | 5 | 1 / 1.491 | 4 / 2.684 | 0.071 | +0.000 (+0.000 to +0.000), 21 days |
| big_v49_rule | final | 7 | 0 | 0 / 0.486 | 0 / 0.879 | 0.0695 | +0.000 (+0.000 to +0.000), 7 days |
| big_no_20_rule | all | 21 | 5 | 0 / 1.523 | 4 / 2.741 | 0.0725 | -0.048 (-0.143 to +0.000), 21 days |
| big_no_20_rule | final | 7 | 0 | 0 / 0.5 | 0 / 0.896 | 0.0715 | +0.000 (+0.000 to +0.000), 7 days |
| world_v49_rule | all | 26 | 0 | 4 / 2.959 | 9 / 5.312 | 0.1138 | +0.095 (-0.095 to +0.286), 21 days |
| world_v49_rule | final | 7 | 0 | 1 / 0.854 | 3 / 1.51 | 0.122 | +0.143 (+0.000 to +0.429), 7 days |
| world_no_20_rule | all | 26 | 0 | 1 / 2.983 | 6 / 5.344 | 0.1147 | +0.000 (-0.143 to +0.143), 21 days |
| world_no_20_rule | final | 7 | 0 | 0 / 0.865 | 2 / 1.516 | 0.1235 | +0.000 (+0.000 to +0.000), 7 days |
| world_8_books | all | 25 | 1 | 2 / 2.305 | 3 / 4.138 | 0.0922 | +0.048 (-0.095 to +0.190), 21 days |
| world_8_books | final | 7 | 0 | 1 / 0.678 | 1 / 1.215 | 0.0968 | +0.143 (+0.000 to +0.429), 7 days |
| world_reliability | all | 26 | 0 | 5 / 2.917 | 9 / 5.231 | 0.1122 | +0.143 (-0.048 to +0.333), 21 days |
| world_reliability | final | 7 | 0 | 1 / 0.839 | 3 / 1.495 | 0.1199 | +0.143 (+0.000 to +0.429), 7 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 26 | 0.15385 | 0.11382 | +4.00 (-7.88 to +19.23), 26 days |
| ranks 2-10 | 234 | 0.15385 | 0.10508 | +4.88 (-1.28 to +11.53), 26 days |
| ranks 11-100 | 2306 | 0.10494 | 0.09086 | +1.34 (-1.01 to +3.69), 26 days |
| rank 101+ | 237239 | 0.07508 | 0.06467 | +1.05 (-0.06 to +2.30), 25 days |

