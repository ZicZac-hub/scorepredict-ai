# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 4556 (2026-11-19 to 2026-12-30). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

4556 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 314.15 | 330 | 1.05 | 0.93 |
| 0-1 | 345.25 | 350 | 1.014 | 0.27 |
| 0-2 | 229.1 | 207 | 0.904 | -1.51 |
| 0-3 | 109.4 | 117 | 1.069 | 0.74 |
| 0-4 | 43.92 | 43 | 0.979 | -0.14 |
| 1-0 | 419.23 | 444 | 1.059 | 1.28 |
| 1-1 | 521.88 | 528 | 1.012 | 0.29 |
| 1-2 | 311.01 | 275 | 0.884 | -2.12 |
| 1-3 | 138.9 | 133 | 0.958 | -0.51 |
| 1-4 | 51.83 | 49 | 0.945 | -0.4 |
| 2-0 | 327.95 | 299 | 0.912 | -1.67 |
| 2-1 | 372.51 | 374 | 1.004 | 0.08 |
| 2-2 | 227.49 | 254 | 1.117 | 1.81 |
| 2-3 | 95.76 | 97 | 1.013 | 0.13 |
| 2-4 | 33.71 | 33 | 0.979 | -0.12 |
| 3-0 | 182.54 | 185 | 1.013 | 0.19 |
| 3-1 | 195.67 | 175 | 0.894 | -1.52 |
| 3-2 | 113.76 | 144 | 1.266 | 2.88 |
| 3-3 | 48.23 | 57 | 1.182 | 1.27 |
| 3-4 | 16.52 | 14 | 0.848 | -0.62 |
| 4-0 | 83.36 | 88 | 1.056 | 0.52 |
| 4-1 | 84.52 | 78 | 0.923 | -0.72 |
| 4-2 | 46.57 | 51 | 1.095 | 0.65 |
| 4-3 | 19.2 | 13 | 0.677 | -1.42 |
| 4-4 | 7.55 | 7 | 0.928 | -0.2 |
| other | 216.01 | 211 | 0.977 | -0.36 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 314.15 | 330 | 0.93 |
| 1 | 764.48 | 794 | 1.17 |
| 2 | 1078.94 | 1034 | -1.57 |
| 3 | 975.45 | 951 | -0.88 |
| 4 | 689.34 | 693 | 0.15 |
| 5 | 395.87 | 419 | 1.22 |
| 6+ | 337.77 | 335 | -0.16 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 836.03 | 858 | 0.84 |
| draw 2-2+ | 283.69 | 318 | 2.1 |
| home by 1 | 926.33 | 977 | 1.87 |
| home by 2 | 576.23 | 527 | -2.19 |
| home by 3 | 285.87 | 275 | -0.66 |
| home by 4+ | 197.01 | 193 | -0.29 |
| away by 1 | 769.93 | 739 | -1.22 |
| away by 2 | 406.11 | 379 | -1.41 |
| away by 3 | 173.43 | 177 | 0.28 |
| away by 4+ | 101.39 | 113 | 1.17 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 562 | 0.2732 | 0.2153 | -3.08 |
| 0.3–0.4 | 2644 | 0.3495 | 0.3411 | -0.9 |
| 0.4–0.5 | 907 | 0.439 | 0.4212 | -1.08 |
| 0.5–1.0 | 443 | 0.5965 | 0.5847 | -0.52 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1253 expected, 0.1251 observed
* top 3: 0.3298 expected, 0.331 observed
* top 5: 0.4933 expected, 0.491 observed
* top 7: 0.6218 expected, 0.6144 observed
* top 10: 0.7603 expected, 0.7651 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3395 | 3.02439 | 0.20063 | 0.4851 / 0.5006 | 0.0672 / 0.06998 | 271530 |
| v47_calibrated | 3395 | 3.02439 | 0.20063 | 0.4851 / 0.5006 | 0.0672 / 0.06998 | 271530 |
| v49_smoothed_v51_base | 3395 | 2.94135 | 0.20067 | 0.4822 / 0.492 | 0.0668 / 0.06647 | 271530 |
| dixon_coles | 3395 | 2.93914 | 0.20075 | 0.4819 / 0.484 | 0.06608 / 0.06322 | 271530 |
| bivariate_poisson | 3395 | 2.94152 | 0.20052 | 0.4801 / 0.4916 | 0.06457 / 0.06456 | 271530 |
| neg_binomial_dc | 3395 | 2.93935 | 0.20074 | 0.4798 / 0.4834 | 0.06641 / 0.0635 | 271530 |
| cell_recalibration | 3395 | 2.94353 | 0.20072 | 0.4801 / 0.4968 | 0.06362 / 0.06773 | 271530 |
| cell_recalibration_by_total_ml | 3395 | 2.94493 | 0.2008 | 0.4834 / 0.4963 | 0.06313 / 0.06903 | 271530 |
| league_total_hierarchical | 3395 | 2.95055 | 0.20072 | 0.4834 / 0.5022 | 0.06457 / 0.06923 | 271530 |
| subset_v51_base | 2426 | 2.94743 | 0.20194 | 0.4798 / 0.4895 | 0.06273 / 0.0649 | 158815 |
| v51_pooled_bugfix | 2426 | 2.94742 | 0.20191 | 0.4819 / 0.4897 | 0.06283 / 0.06465 | 158815 |
| history_poisson_only | 2355 | 2.99471 | 0.21018 | 0.4539 / 0.4936 | 0.05599 / 0.0653 | 154696 |
| elo_only | 2355 | 2.99726 | 0.21344 | 0.4565 / 0.4803 | 0.05438 / 0.06254 | 154696 |
| venue_only | 2353 | 3.02556 | 0.21209 | 0.4662 / 0.5062 | 0.05325 / 0.07004 | 154374 |
| form_only | 2355 | 3.06621 | 0.21813 | 0.4433 / 0.5046 | 0.04961 / 0.06948 | 154696 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0735 (-0.1138 to -0.0375), 27 days; Bet 1 +0.19 (+0.04 to +0.35), 27 days
* v47_calibrated: log loss -0.0735 (-0.1138 to -0.0375), 27 days; Bet 1 +0.19 (+0.04 to +0.35), 27 days
* dixon_coles: log loss +0.0018 (-0.0008 to +0.0041), 27 days; Bet 1 -0.01 (-0.14 to +0.11), 27 days
* bivariate_poisson: log loss -0.0013 (-0.0054 to +0.0028), 27 days; Bet 1 -0.18 (-0.35 to -0.04), 27 days
* neg_binomial_dc: log loss +0.0018 (-0.0008 to +0.0042), 27 days; Bet 1 -0.00 (-0.20 to +0.18), 27 days
* cell_recalibration: log loss -0.0010 (-0.0051 to +0.0029), 27 days; Bet 1 +0.05 (-0.22 to +0.36), 27 days
* cell_recalibration_by_total_ml: log loss -0.0038 (-0.0071 to -0.0005), 27 days; Bet 1 -0.13 (-0.41 to +0.14), 27 days
* league_total_hierarchical: log loss -0.0112 (-0.0194 to -0.0033), 27 days; Bet 1 +0.01 (-0.30 to +0.34), 27 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0013 (-0.0044 to +0.0014), 27 days; Bet 1 +0.14 (-0.05 to +0.34), 27 days
* history_poisson_only (games with V51 evidence only): log loss -0.0623 (-0.0932 to -0.0326), 27 days; Bet 1 +0.97 (-0.06 to +2.13), 15 days
* elo_only (games with V51 evidence only): log loss -0.0637 (-0.0984 to -0.0331), 27 days; Bet 1 +0.67 (-0.35 to +1.84), 15 days
* venue_only (games with V51 evidence only): log loss -0.0904 (-0.1272 to -0.0586), 27 days; Bet 1 +0.48 (-0.54 to +1.50), 14 days
* form_only (games with V51 evidence only): log loss -0.1479 (-0.1904 to -0.1087), 27 days; Bet 1 -0.41 (-1.42 to +0.85), 15 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 627 | 3.01265 | 0.2041 | 0.5215 / 0.5205 | 0.06688 / 0.07447 | 33583 |
| v47_calibrated | 627 | 3.01265 | 0.2041 | 0.5215 / 0.5205 | 0.06688 / 0.07447 | 33583 |
| v49_smoothed_v51_base | 627 | 2.88884 | 0.20411 | 0.5263 / 0.5132 | 0.06902 / 0.07139 | 33583 |
| dixon_coles | 627 | 2.88457 | 0.20414 | 0.5231 / 0.5062 | 0.06965 / 0.06852 | 33583 |
| bivariate_poisson | 627 | 2.89039 | 0.20414 | 0.5215 / 0.5125 | 0.06518 / 0.07024 | 33583 |
| neg_binomial_dc | 627 | 2.88519 | 0.20418 | 0.5215 / 0.5063 | 0.06989 / 0.06885 | 33583 |
| cell_recalibration | 627 | 2.89236 | 0.20438 | 0.5199 / 0.5144 | 0.0653 / 0.07297 | 33583 |
| cell_recalibration_by_total_ml | 627 | 2.89531 | 0.20444 | 0.504 / 0.5141 | 0.06206 / 0.07375 | 33583 |
| league_total_hierarchical | 627 | 2.89564 | 0.20431 | 0.5136 / 0.5158 | 0.0667 / 0.07275 | 33583 |
| subset_v51_base | 620 | 2.88486 | 0.20363 | 0.529 / 0.5131 | 0.06916 / 0.07139 | 33516 |
| v51_pooled_bugfix | 620 | 2.8878 | 0.20436 | 0.5242 / 0.5126 | 0.0674 / 0.07124 | 33516 |
| history_poisson_only | 618 | 2.92304 | 0.21141 | 0.4854 / 0.5092 | 0.0669 / 0.0699 | 33347 |
| elo_only | 618 | 2.943 | 0.21942 | 0.4903 / 0.5063 | 0.06336 / 0.0695 | 33347 |
| venue_only | 618 | 2.95044 | 0.21085 | 0.479 / 0.5219 | 0.06756 / 0.07508 | 33347 |
| form_only | 618 | 2.97267 | 0.2145 | 0.4693 / 0.5175 | 0.05752 / 0.07507 | 33347 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.1130 (-0.1972 to -0.0341), 7 days; Bet 1 -0.20 (-0.41 to -0.01), 7 days
* v47_calibrated: log loss -0.1130 (-0.1972 to -0.0341), 7 days; Bet 1 -0.20 (-0.41 to -0.01), 7 days
* dixon_coles: log loss +0.0027 (-0.0025 to +0.0075), 7 days; Bet 1 +0.05 (-0.07 to +0.16), 7 days
* bivariate_poisson: log loss -0.0010 (-0.0069 to +0.0048), 7 days; Bet 1 -0.40 (-0.73 to -0.06), 7 days
* neg_binomial_dc: log loss +0.0016 (-0.0051 to +0.0073), 7 days; Bet 1 +0.05 (-0.21 to +0.31), 7 days
* cell_recalibration: log loss -0.0024 (-0.0082 to +0.0038), 7 days; Bet 1 -0.44 (-1.04 to +0.16), 7 days
* cell_recalibration_by_total_ml: log loss -0.0062 (-0.0107 to +0.0011), 7 days; Bet 1 -0.91 (-1.60 to -0.18), 7 days
* league_total_hierarchical: log loss -0.0069 (-0.0148 to +0.0035), 7 days; Bet 1 -0.59 (-1.21 to +0.00), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0015 (-0.0042 to +0.0012), 7 days; Bet 1 -0.14 (-0.31 to +0.02), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0363 (-0.0542 to -0.0209), 7 days; Bet 1 -1.00 (-2.26 to +0.29), 5 days
* elo_only (games with V51 evidence only): log loss -0.0585 (-0.0771 to -0.0400), 7 days; Bet 1 -1.61 (-3.33 to +0.11), 5 days
* venue_only (games with V51 evidence only): log loss -0.0729 (-0.1094 to -0.0392), 7 days; Bet 1 -1.26 (-3.70 to +1.56), 5 days
* form_only (games with V51 evidence only): log loss -0.0824 (-0.1139 to -0.0462), 7 days; Bet 1 -1.14 (-2.66 to +0.48), 5 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 4022 | 3.02256 | 0.20117 | 0.4908 / 0.5037 | 0.06717 / 0.07047 | 305113 |
| v47_calibrated | 4022 | 3.02256 | 0.20117 | 0.4908 / 0.5037 | 0.06717 / 0.07047 | 305113 |
| v49_smoothed_v51_base | 4022 | 2.93316 | 0.20121 | 0.4891 / 0.4953 | 0.06704 / 0.06701 | 305113 |
| dixon_coles | 4022 | 2.93064 | 0.20128 | 0.4883 / 0.4875 | 0.06647 / 0.0638 | 305113 |
| bivariate_poisson | 4022 | 2.93355 | 0.20108 | 0.4866 / 0.4949 | 0.06464 / 0.06518 | 305113 |
| neg_binomial_dc | 4022 | 2.9309 | 0.20127 | 0.4863 / 0.4869 | 0.06679 / 0.06409 | 305113 |
| cell_recalibration | 4022 | 2.93556 | 0.20129 | 0.4863 / 0.4996 | 0.06381 / 0.0683 | 305113 |
| cell_recalibration_by_total_ml | 4022 | 2.9372 | 0.20137 | 0.4866 / 0.4991 | 0.06301 / 0.06955 | 305113 |
| league_total_hierarchical | 4022 | 2.94199 | 0.20128 | 0.4881 / 0.5043 | 0.06481 / 0.06962 | 305113 |
| subset_v51_base | 3046 | 2.9347 | 0.20229 | 0.4898 / 0.4943 | 0.06385 / 0.06603 | 192331 |
| v51_pooled_bugfix | 3046 | 2.93529 | 0.20241 | 0.4905 / 0.4943 | 0.06363 / 0.0658 | 192331 |
| history_poisson_only | 2973 | 2.97982 | 0.21044 | 0.4605 / 0.4968 | 0.05792 / 0.06612 | 188043 |
| elo_only | 2973 | 2.98598 | 0.21469 | 0.4635 / 0.4857 | 0.05597 / 0.06378 | 188043 |
| venue_only | 2971 | 3.00993 | 0.21183 | 0.4689 / 0.5095 | 0.0558 / 0.07093 | 187721 |
| form_only | 2973 | 3.04677 | 0.21737 | 0.4487 / 0.5073 | 0.05101 / 0.07047 | 188043 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0816 (-0.1190 to -0.0482), 34 days; Bet 1 +0.11 (-0.03 to +0.26), 34 days
* v47_calibrated: log loss -0.0816 (-0.1190 to -0.0482), 34 days; Bet 1 +0.11 (-0.03 to +0.26), 34 days
* dixon_coles: log loss +0.0020 (-0.0003 to +0.0042), 34 days; Bet 1 +0.00 (-0.10 to +0.10), 34 days
* bivariate_poisson: log loss -0.0012 (-0.0047 to +0.0021), 34 days; Bet 1 -0.23 (-0.37 to -0.09), 34 days
* neg_binomial_dc: log loss +0.0017 (-0.0007 to +0.0041), 34 days; Bet 1 +0.01 (-0.15 to +0.16), 34 days
* cell_recalibration: log loss -0.0013 (-0.0047 to +0.0020), 34 days; Bet 1 -0.05 (-0.31 to +0.23), 34 days
* cell_recalibration_by_total_ml: log loss -0.0043 (-0.0072 to -0.0015), 34 days; Bet 1 -0.29 (-0.58 to -0.01), 34 days
* league_total_hierarchical: log loss -0.0103 (-0.0175 to -0.0036), 34 days; Bet 1 -0.11 (-0.40 to +0.18), 34 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0013 (-0.0038 to +0.0009), 34 days; Bet 1 +0.08 (-0.07 to +0.25), 34 days
* history_poisson_only (games with V51 evidence only): log loss -0.0570 (-0.0827 to -0.0332), 34 days; Bet 1 +0.48 (-0.43 to +1.42), 20 days
* elo_only (games with V51 evidence only): log loss -0.0626 (-0.0899 to -0.0384), 34 days; Bet 1 +0.10 (-0.90 to +1.11), 20 days
* venue_only (games with V51 evidence only): log loss -0.0868 (-0.1161 to -0.0598), 34 days; Bet 1 +0.03 (-1.07 to +1.08), 19 days
* form_only (games with V51 evidence only): log loss -0.1344 (-0.1704 to -0.1021), 34 days; Bet 1 -0.59 (-1.46 to +0.41), 20 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 63673 | 4203 | 0.06601 | 0.06592 | +0.00 (+0.00 to +0.00), 35 days |
| calibrated_ranking (V47 grid) | development | 63673 | 4245 | 0.06667 | 0.06584 | +0.05 (-0.11 to +0.21), 35 days |
| uncertainty_adjusted | development | 63673 | 4155 | 0.06526 | 0.06546 | -0.08 (-0.27 to +0.12), 35 days |
| diversified (cap 2) | development | 63673 | 3996 | 0.06276 | 0.06174 | -0.43 (-0.77 to -0.13), 35 days |
| diversified (cap 3) | development | 63673 | 4238 | 0.06656 | 0.06551 | -0.01 (-0.14 to +0.11), 35 days |
| winning_margin_first | development | 63673 | 4114 | 0.06461 | 0.06348 | -0.04 (-0.39 to +0.30), 35 days |
| model_consensus | development | 63673 | 4172 | 0.06552 | 0.06572 | -0.06 (-0.20 to +0.07), 35 days |
| robust_max_min | development | 63673 | 4072 | 0.06395 | 0.06492 | -0.16 (-0.42 to +0.09), 35 days |
| top5_joint (live) | final | 13375 | 1091 | 0.08157 | 0.07526 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 13375 | 1059 | 0.07918 | 0.07519 | -0.25 (-0.51 to -0.03), 7 days |
| uncertainty_adjusted | final | 13375 | 1071 | 0.08007 | 0.0748 | -0.16 (-0.52 to +0.22), 7 days |
| diversified (cap 2) | final | 13375 | 1028 | 0.07686 | 0.07066 | -0.73 (-1.39 to -0.06), 7 days |
| diversified (cap 3) | final | 13375 | 1120 | 0.08374 | 0.07488 | +0.15 (-0.18 to +0.39), 7 days |
| winning_margin_first | final | 13375 | 1003 | 0.07499 | 0.07225 | -0.67 (-1.24 to +0.00), 7 days |
| model_consensus | final | 13375 | 1070 | 0.08 | 0.07506 | -0.10 (-0.37 to +0.20), 7 days |
| robust_max_min | final | 13375 | 1069 | 0.07993 | 0.07426 | -0.15 (-0.45 to +0.17), 7 days |
| top5_joint (live) | all | 77048 | 5294 | 0.06871 | 0.06754 | +0.00 (+0.00 to +0.00), 42 days |
| calibrated_ranking (V47 grid) | all | 77048 | 5304 | 0.06884 | 0.06747 | -0.00 (-0.14 to +0.14), 42 days |
| uncertainty_adjusted | all | 77048 | 5226 | 0.06783 | 0.06708 | -0.09 (-0.26 to +0.08), 42 days |
| diversified (cap 2) | all | 77048 | 5024 | 0.06521 | 0.06329 | -0.48 (-0.78 to -0.21), 42 days |
| diversified (cap 3) | all | 77048 | 5358 | 0.06954 | 0.06713 | +0.02 (-0.10 to +0.13), 42 days |
| winning_margin_first | all | 77048 | 5117 | 0.06641 | 0.065 | -0.14 (-0.46 to +0.17), 42 days |
| model_consensus | all | 77048 | 5242 | 0.06804 | 0.06734 | -0.07 (-0.19 to +0.06), 42 days |
| robust_max_min | all | 77048 | 5141 | 0.06672 | 0.06654 | -0.16 (-0.38 to +0.06), 42 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 30 | 12 | 1 / 2.17 | 4 / 3.884 | 0.0723 | +0.000 (+0.000 to +0.000), 30 days |
| big_v49_rule | final | 3 | 4 | 0 / 0.211 | 0 / 0.379 | 0.0702 | +0.000 (+0.000 to +0.000), 3 days |
| big_no_20_rule | all | 30 | 12 | 0 / 2.243 | 4 / 4.013 | 0.0748 | -0.033 (-0.100 to +0.000), 30 days |
| big_no_20_rule | final | 3 | 4 | 0 / 0.212 | 0 / 0.382 | 0.0706 | +0.000 (+0.000 to +0.000), 3 days |
| world_v49_rule | all | 42 | 0 | 4 / 5.419 | 7 / 9.586 | 0.129 | +0.067 (-0.067 to +0.200), 30 days |
| world_v49_rule | final | 7 | 0 | 0 / 1.059 | 0 / 1.833 | 0.1513 | +0.000 (+0.000 to +0.000), 3 days |
| world_no_20_rule | all | 42 | 0 | 4 / 5.465 | 8 / 9.638 | 0.1301 | +0.067 (-0.067 to +0.200), 30 days |
| world_no_20_rule | final | 7 | 0 | 0 / 1.059 | 0 / 1.833 | 0.1513 | +0.000 (+0.000 to +0.000), 3 days |
| world_8_books | all | 36 | 6 | 4 / 3.687 | 10 / 6.558 | 0.1024 | +0.040 (-0.080 to +0.160), 25 days |
| world_8_books | final | 7 | 0 | 1 / 0.856 | 2 / 1.528 | 0.1223 | +0.000 (+0.000 to +0.000), 3 days |
| world_reliability | all | 42 | 0 | 3 / 5.277 | 8 / 9.375 | 0.1256 | +0.033 (-0.067 to +0.133), 30 days |
| world_reliability | final | 7 | 0 | 0 / 1.019 | 1 / 1.804 | 0.1456 | +0.000 (+0.000 to +0.000), 3 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 42 | 0.09524 | 0.12902 | -3.38 (-10.83 to +6.39), 42 days |
| ranks 2-10 | 378 | 0.11376 | 0.1184 | -0.46 (-4.47 to +3.89), 42 days |
| ranks 11-100 | 3746 | 0.09664 | 0.10041 | -0.39 (-2.21 to +1.50), 42 days |
| rank 101+ | 262777 | 0.0681 | 0.06598 | +0.74 (-0.12 to +1.68), 41 days |

