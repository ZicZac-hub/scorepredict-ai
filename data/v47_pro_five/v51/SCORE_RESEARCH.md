# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3336 (2026-11-19 to 2026-12-15). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3336 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 218.93 | 245 | 1.119 | 1.83 |
| 0-1 | 245.93 | 251 | 1.021 | 0.34 |
| 0-2 | 165.84 | 146 | 0.88 | -1.59 |
| 0-3 | 80.11 | 78 | 0.974 | -0.24 |
| 0-4 | 32.33 | 26 | 0.804 | -1.13 |
| 1-0 | 298.81 | 327 | 1.094 | 1.72 |
| 1-1 | 377.16 | 397 | 1.053 | 1.09 |
| 1-2 | 228.96 | 206 | 0.9 | -1.58 |
| 1-3 | 103.4 | 103 | 0.996 | -0.04 |
| 1-4 | 38.74 | 33 | 0.852 | -0.93 |
| 2-0 | 238.45 | 203 | 0.851 | -2.4 |
| 2-1 | 274.63 | 271 | 0.987 | -0.23 |
| 2-2 | 170.09 | 180 | 1.058 | 0.78 |
| 2-3 | 72.25 | 62 | 0.858 | -1.22 |
| 2-4 | 25.54 | 27 | 1.057 | 0.29 |
| 3-0 | 135.0 | 141 | 1.044 | 0.53 |
| 3-1 | 146.59 | 140 | 0.955 | -0.56 |
| 3-2 | 86.11 | 106 | 1.231 | 2.17 |
| 3-3 | 36.67 | 43 | 1.173 | 1.05 |
| 3-4 | 12.66 | 7 | 0.553 | -1.59 |
| 4-0 | 62.4 | 71 | 1.138 | 1.11 |
| 4-1 | 63.92 | 62 | 0.97 | -0.24 |
| 4-2 | 35.45 | 42 | 1.185 | 1.11 |
| 4-3 | 14.72 | 10 | 0.679 | -1.23 |
| 4-4 | 5.88 | 4 | 0.681 | -0.77 |
| other | 165.42 | 155 | 0.937 | -0.85 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 218.93 | 245 | 1.82 |
| 1 | 544.74 | 578 | 1.56 |
| 2 | 781.45 | 746 | -1.45 |
| 3 | 718.69 | 696 | -0.96 |
| 4 | 514.82 | 520 | 0.25 |
| 5 | 298.35 | 296 | -0.14 |
| 6+ | 259.02 | 255 | -0.26 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 596.1 | 642 | 2.07 |
| draw 2-2+ | 213.04 | 227 | 0.99 |
| home by 1 | 675.66 | 715 | 1.69 |
| home by 2 | 425.2 | 388 | -1.93 |
| home by 3 | 213.44 | 211 | -0.17 |
| home by 4+ | 149.27 | 154 | 0.4 |
| away by 1 | 561.0 | 529 | -1.48 |
| away by 2 | 298.22 | 280 | -1.11 |
| away by 3 | 128.22 | 119 | -0.83 |
| away by 4+ | 75.86 | 71 | -0.56 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 237 | 0.2782 | 0.2068 | -2.46 |
| 0.3–0.4 | 2089 | 0.349 | 0.3303 | -1.79 |
| 0.4–0.5 | 674 | 0.4387 | 0.4243 | -0.75 |
| 0.5–1.0 | 336 | 0.5941 | 0.5893 | -0.18 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1226 expected, 0.1256 observed
* top 3: 0.3228 expected, 0.3327 observed
* top 5: 0.4841 expected, 0.4955 observed
* top 7: 0.6126 expected, 0.6139 observed
* top 10: 0.7527 expected, 0.7689 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 1897 | 2.98919 | 0.19815 | 0.5029 / 0.5041 | 0.07438 / 0.07276 | 204152 |
| v47_calibrated | 1897 | 2.99038 | 0.19822 | 0.5029 / 0.4961 | 0.07464 / 0.06966 | 204152 |
| v49_smoothed_v51_base | 1897 | 2.9311 | 0.19831 | 0.4971 / 0.4863 | 0.07352 / 0.06601 | 204152 |
| dixon_coles | 1897 | 2.9284 | 0.19845 | 0.4918 / 0.4774 | 0.07187 / 0.06277 | 204152 |
| bivariate_poisson | 1897 | 2.9304 | 0.19821 | 0.4945 / 0.4849 | 0.07107 / 0.06412 | 204152 |
| neg_binomial_dc | 1897 | 2.92809 | 0.19837 | 0.4929 / 0.4772 | 0.07291 / 0.06349 | 204152 |
| cell_recalibration | 1897 | 2.93551 | 0.19845 | 0.4902 / 0.4965 | 0.06891 / 0.06783 | 204152 |
| cell_recalibration_by_total_ml | 1897 | 2.93614 | 0.19854 | 0.4902 / 0.4966 | 0.06886 / 0.06976 | 204152 |
| league_total_hierarchical | 1897 | 2.93491 | 0.19838 | 0.4913 / 0.5029 | 0.0732 / 0.07049 | 204152 |
| subset_v51_base | 1409 | 2.92764 | 0.19739 | 0.5117 / 0.4857 | 0.0768 / 0.06591 | 159958 |
| v51_pooled_bugfix | 1409 | 2.92673 | 0.19723 | 0.5089 / 0.4855 | 0.0769 / 0.06584 | 159958 |
| history_poisson_only | 791 | 3.0163 | 0.21122 | 0.4576 / 0.4826 | 0.06756 / 0.06425 | 35452 |
| elo_only | 791 | 3.01054 | 0.21321 | 0.4539 / 0.4654 | 0.06065 / 0.0599 | 35452 |
| venue_only | 789 | 3.04688 | 0.21255 | 0.4639 / 0.5036 | 0.06606 / 0.07212 | 35164 |
| form_only | 791 | 3.07408 | 0.21983 | 0.4463 / 0.5031 | 0.05952 / 0.07245 | 35452 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0462 (-0.1025 to -0.0065), 12 days; Bet 1 +0.15 (+0.04 to +0.29), 12 days
* v47_calibrated: log loss -0.0472 (-0.1037 to -0.0077), 12 days; Bet 1 +0.16 (+0.02 to +0.31), 12 days
* dixon_coles: log loss +0.0019 (-0.0021 to +0.0058), 12 days; Bet 1 -0.12 (-0.32 to +0.04), 12 days
* bivariate_poisson: log loss -0.0015 (-0.0069 to +0.0040), 12 days; Bet 1 -0.23 (-0.56 to +0.09), 12 days
* neg_binomial_dc: log loss +0.0022 (-0.0019 to +0.0063), 12 days; Bet 1 -0.11 (-0.40 to +0.14), 12 days
* cell_recalibration: log loss -0.0063 (-0.0128 to -0.0011), 12 days; Bet 1 -0.36 (-0.68 to -0.04), 12 days
* cell_recalibration_by_total_ml: log loss -0.0068 (-0.0127 to -0.0017), 12 days; Bet 1 -0.28 (-0.79 to +0.15), 12 days
* league_total_hierarchical: log loss -0.0064 (-0.0151 to +0.0019), 12 days; Bet 1 +0.01 (-0.49 to +0.53), 12 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0014 (-0.0060 to +0.0026), 12 days; Bet 1 +0.46 (-0.10 to +1.09), 12 days
* history_poisson_only (games with V51 evidence only): log loss -0.0877 (-0.1290 to -0.0479), 12 days; Bet 1 -1.18 (-2.72 to +0.38), 9 days
* elo_only (games with V51 evidence only): log loss -0.0834 (-0.1241 to -0.0444), 12 days; Bet 1 -1.68 (-3.80 to -0.13), 9 days
* venue_only (games with V51 evidence only): log loss -0.1180 (-0.1508 to -0.0850), 12 days; Bet 1 -2.11 (-4.56 to -0.07), 9 days
* form_only (games with V51 evidence only): log loss -0.1510 (-0.1924 to -0.1094), 12 days; Bet 1 -2.77 (-5.08 to -1.10), 9 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 903 | 3.02743 | 0.19481 | 0.4906 / 0.4995 | 0.07392 / 0.06854 | 71012 |
| v47_calibrated | 903 | 3.02828 | 0.19494 | 0.4906 / 0.4925 | 0.07389 / 0.06636 | 71012 |
| v49_smoothed_v51_base | 903 | 2.92548 | 0.19509 | 0.4862 / 0.4857 | 0.07299 / 0.06369 | 71012 |
| dixon_coles | 903 | 2.92366 | 0.19526 | 0.4862 / 0.4792 | 0.07337 / 0.06119 | 71012 |
| bivariate_poisson | 903 | 2.92863 | 0.19482 | 0.4884 / 0.4863 | 0.07027 / 0.06229 | 71012 |
| neg_binomial_dc | 903 | 2.92492 | 0.1953 | 0.4906 / 0.4762 | 0.07358 / 0.05999 | 71012 |
| cell_recalibration | 903 | 2.92601 | 0.19486 | 0.4884 / 0.4938 | 0.07128 / 0.06786 | 71012 |
| cell_recalibration_by_total_ml | 903 | 2.93042 | 0.195 | 0.4917 / 0.4943 | 0.07024 / 0.06984 | 71012 |
| league_total_hierarchical | 903 | 2.94084 | 0.19502 | 0.4895 / 0.498 | 0.06554 / 0.06732 | 71012 |
| subset_v51_base | 902 | 2.9247 | 0.19517 | 0.4867 / 0.4858 | 0.07303 / 0.06369 | 70966 |
| v51_pooled_bugfix | 902 | 2.92346 | 0.19542 | 0.4867 / 0.4913 | 0.07227 / 0.06554 | 70966 |
| history_poisson_only | 796 | 2.98693 | 0.20634 | 0.451 / 0.4885 | 0.0642 / 0.06417 | 63758 |
| elo_only | 796 | 2.98198 | 0.20785 | 0.4636 / 0.477 | 0.0625 / 0.06163 | 63758 |
| venue_only | 794 | 3.04854 | 0.21152 | 0.4559 / 0.5089 | 0.05009 / 0.07189 | 63485 |
| form_only | 796 | 3.05431 | 0.21308 | 0.4384 / 0.5049 | 0.05806 / 0.07045 | 63758 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.1066 (-0.1810 to -0.0317), 7 days; Bet 1 +0.01 (-0.14 to +0.14), 7 days
* v47_calibrated: log loss -0.1063 (-0.1805 to -0.0316), 7 days; Bet 1 +0.04 (-0.10 to +0.16), 7 days
* dixon_coles: log loss +0.0027 (-0.0008 to +0.0061), 7 days; Bet 1 -0.04 (-0.12 to +0.03), 7 days
* bivariate_poisson: log loss -0.0026 (-0.0089 to +0.0031), 7 days; Bet 1 -0.04 (-0.23 to +0.17), 7 days
* neg_binomial_dc: log loss +0.0024 (-0.0010 to +0.0060), 7 days; Bet 1 +0.03 (-0.14 to +0.19), 7 days
* cell_recalibration: log loss +0.0003 (-0.0084 to +0.0098), 7 days; Bet 1 +0.13 (-0.24 to +0.58), 7 days
* cell_recalibration_by_total_ml: log loss -0.0041 (-0.0116 to +0.0031), 7 days; Bet 1 -0.24 (-0.75 to +0.22), 7 days
* league_total_hierarchical: log loss -0.0136 (-0.0243 to -0.0023), 7 days; Bet 1 -0.26 (-0.70 to +0.15), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss +0.0006 (-0.0076 to +0.0071), 7 days; Bet 1 -0.12 (-0.35 to +0.18), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0717 (-0.1565 to -0.0037), 7 days; Bet 1 –
* elo_only (games with V51 evidence only): log loss -0.0627 (-0.1338 to -0.0057), 7 days; Bet 1 –
* venue_only (games with V51 evidence only): log loss -0.1352 (-0.2343 to -0.0560), 7 days; Bet 1 –
* form_only (games with V51 evidence only): log loss -0.1598 (-0.2607 to -0.0700), 7 days; Bet 1 –

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2800 | 3.00152 | 0.19707 | 0.4989 / 0.5027 | 0.07426 / 0.07167 | 275164 |
| v47_calibrated | 2800 | 3.0026 | 0.19716 | 0.4989 / 0.495 | 0.07445 / 0.0688 | 275164 |
| v49_smoothed_v51_base | 2800 | 2.92929 | 0.19727 | 0.4936 / 0.4861 | 0.07339 / 0.06541 | 275164 |
| dixon_coles | 2800 | 2.92687 | 0.19742 | 0.49 / 0.478 | 0.07226 / 0.06236 | 275164 |
| bivariate_poisson | 2800 | 2.92983 | 0.19712 | 0.4925 / 0.4853 | 0.07087 / 0.06365 | 275164 |
| neg_binomial_dc | 2800 | 2.92707 | 0.19738 | 0.4921 / 0.4769 | 0.07308 / 0.06259 | 275164 |
| cell_recalibration | 2800 | 2.93245 | 0.19729 | 0.4896 / 0.4956 | 0.06952 / 0.06784 | 275164 |
| cell_recalibration_by_total_ml | 2800 | 2.9343 | 0.1974 | 0.4907 / 0.4958 | 0.06922 / 0.06978 | 275164 |
| league_total_hierarchical | 2800 | 2.93682 | 0.1973 | 0.4907 / 0.5013 | 0.07122 / 0.06967 | 275164 |
| subset_v51_base | 2311 | 2.92649 | 0.19653 | 0.5019 / 0.4858 | 0.07564 / 0.06523 | 230924 |
| v51_pooled_bugfix | 2311 | 2.92545 | 0.19653 | 0.5002 / 0.4878 | 0.07548 / 0.06575 | 230924 |
| history_poisson_only | 1587 | 3.00157 | 0.20877 | 0.4543 / 0.4855 | 0.0654 / 0.0642 | 99210 |
| elo_only | 1587 | 2.99621 | 0.21052 | 0.4587 / 0.4712 | 0.06184 / 0.06101 | 99210 |
| venue_only | 1583 | 3.04771 | 0.21203 | 0.4599 / 0.5062 | 0.05578 / 0.07197 | 98649 |
| form_only | 1587 | 3.06416 | 0.21644 | 0.4423 / 0.504 | 0.05858 / 0.07116 | 99210 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0685 (-0.1141 to -0.0276), 19 days; Bet 1 +0.10 (+0.00 to +0.20), 19 days
* v47_calibrated: log loss -0.0690 (-0.1150 to -0.0282), 19 days; Bet 1 +0.12 (+0.01 to +0.23), 19 days
* dixon_coles: log loss +0.0022 (-0.0007 to +0.0049), 19 days; Bet 1 -0.09 (-0.22 to +0.01), 19 days
* bivariate_poisson: log loss -0.0019 (-0.0061 to +0.0022), 19 days; Bet 1 -0.16 (-0.39 to +0.05), 19 days
* neg_binomial_dc: log loss +0.0022 (-0.0006 to +0.0052), 19 days; Bet 1 -0.06 (-0.26 to +0.12), 19 days
* cell_recalibration: log loss -0.0039 (-0.0096 to +0.0012), 19 days; Bet 1 -0.18 (-0.45 to +0.11), 19 days
* cell_recalibration_by_total_ml: log loss -0.0058 (-0.0105 to -0.0013), 19 days; Bet 1 -0.27 (-0.62 to +0.06), 19 days
* league_total_hierarchical: log loss -0.0090 (-0.0161 to -0.0023), 19 days; Bet 1 -0.09 (-0.44 to +0.29), 19 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0007 (-0.0047 to +0.0030), 19 days; Bet 1 +0.24 (-0.12 to +0.69), 19 days
* history_poisson_only (games with V51 evidence only): log loss -0.0818 (-0.1222 to -0.0452), 19 days; Bet 1 -1.18 (-2.72 to +0.38), 9 days
* elo_only (games with V51 evidence only): log loss -0.0758 (-0.1142 to -0.0413), 19 days; Bet 1 -1.68 (-3.80 to -0.13), 9 days
* venue_only (games with V51 evidence only): log loss -0.1243 (-0.1677 to -0.0873), 19 days; Bet 1 -2.11 (-4.56 to -0.07), 9 days
* form_only (games with V51 evidence only): log loss -0.1542 (-0.2021 to -0.1115), 19 days; Bet 1 -2.77 (-5.08 to -1.10), 9 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 39451 | 2714 | 0.06879 | 0.06388 | +0.00 (+0.00 to +0.00), 20 days |
| calibrated_ranking (V47 grid) | development | 39451 | 2723 | 0.06902 | 0.06377 | -0.05 (-0.22 to +0.11), 20 days |
| uncertainty_adjusted | development | 39451 | 2691 | 0.06821 | 0.06342 | -0.06 (-0.35 to +0.23), 20 days |
| diversified (cap 2) | development | 39451 | 2574 | 0.06525 | 0.05983 | -0.52 (-1.09 to -0.00), 20 days |
| diversified (cap 3) | development | 39451 | 2703 | 0.06852 | 0.06346 | -0.13 (-0.39 to +0.10), 20 days |
| winning_margin_first | development | 39451 | 2614 | 0.06626 | 0.06147 | -0.27 (-0.65 to +0.11), 20 days |
| model_consensus | development | 39451 | 2689 | 0.06816 | 0.0637 | -0.12 (-0.33 to +0.06), 20 days |
| robust_max_min | development | 39451 | 2657 | 0.06735 | 0.06291 | -0.13 (-0.48 to +0.23), 20 days |
| top5_joint (live) | final | 15092 | 923 | 0.06116 | 0.0653 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 15092 | 921 | 0.06103 | 0.06524 | -0.01 (-0.13 to +0.11), 7 days |
| uncertainty_adjusted | final | 15092 | 905 | 0.05997 | 0.06491 | -0.03 (-0.39 to +0.35), 7 days |
| diversified (cap 2) | final | 15092 | 830 | 0.055 | 0.06127 | -0.59 (-0.88 to -0.30), 7 days |
| diversified (cap 3) | final | 15092 | 905 | 0.05997 | 0.06492 | -0.06 (-0.32 to +0.24), 7 days |
| winning_margin_first | final | 15092 | 924 | 0.06122 | 0.06313 | +0.01 (-0.60 to +0.55), 7 days |
| model_consensus | final | 15092 | 908 | 0.06016 | 0.06514 | -0.04 (-0.27 to +0.17), 7 days |
| robust_max_min | final | 15092 | 902 | 0.05977 | 0.06437 | -0.03 (-0.49 to +0.44), 7 days |
| top5_joint (live) | all | 54543 | 3637 | 0.06668 | 0.06427 | +0.00 (+0.00 to +0.00), 27 days |
| calibrated_ranking (V47 grid) | all | 54543 | 3644 | 0.06681 | 0.06418 | -0.04 (-0.17 to +0.08), 27 days |
| uncertainty_adjusted | all | 54543 | 3596 | 0.06593 | 0.06383 | -0.05 (-0.28 to +0.17), 27 days |
| diversified (cap 2) | all | 54543 | 3404 | 0.06241 | 0.06023 | -0.54 (-0.99 to -0.15), 27 days |
| diversified (cap 3) | all | 54543 | 3608 | 0.06615 | 0.06386 | -0.11 (-0.32 to +0.08), 27 days |
| winning_margin_first | all | 54543 | 3538 | 0.06487 | 0.06193 | -0.20 (-0.52 to +0.12), 27 days |
| model_consensus | all | 54543 | 3597 | 0.06595 | 0.0641 | -0.10 (-0.27 to +0.05), 27 days |
| robust_max_min | all | 54543 | 3559 | 0.06525 | 0.06332 | -0.10 (-0.39 to +0.18), 27 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 22 | 5 | 1 / 1.563 | 4 / 2.814 | 0.071 | +0.000 (+0.000 to +0.000), 22 days |
| big_v49_rule | final | 7 | 0 | 0 / 0.487 | 0 / 0.876 | 0.0696 | +0.000 (+0.000 to +0.000), 7 days |
| big_no_20_rule | all | 22 | 5 | 0 / 1.598 | 4 / 2.876 | 0.0726 | -0.045 (-0.136 to +0.000), 22 days |
| big_no_20_rule | final | 7 | 0 | 0 / 0.503 | 0 / 0.898 | 0.0719 | +0.000 (+0.000 to +0.000), 7 days |
| world_v49_rule | all | 27 | 0 | 4 / 3.077 | 9 / 5.527 | 0.114 | +0.091 (-0.091 to +0.273), 22 days |
| world_v49_rule | final | 7 | 0 | 1 / 0.886 | 3 / 1.571 | 0.1266 | +0.143 (+0.000 to +0.429), 7 days |
| world_no_20_rule | all | 27 | 0 | 1 / 3.102 | 6 / 5.554 | 0.1149 | +0.000 (-0.136 to +0.136), 22 days |
| world_no_20_rule | final | 7 | 0 | 0 / 0.891 | 2 / 1.564 | 0.1273 | +0.000 (+0.000 to +0.000), 7 days |
| world_8_books | all | 26 | 1 | 2 / 2.4 | 3 / 4.308 | 0.0923 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 7 | 0 | 1 / 0.687 | 1 / 1.231 | 0.0982 | +0.143 (+0.000 to +0.429), 7 days |
| world_reliability | all | 27 | 0 | 5 / 3.035 | 9 / 5.446 | 0.1124 | +0.136 (-0.045 to +0.318), 22 days |
| world_reliability | final | 7 | 0 | 1 / 0.878 | 3 / 1.566 | 0.1254 | +0.143 (+0.000 to +0.429), 7 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 27 | 0.14815 | 0.11397 | +3.42 (-7.99 to +18.24), 27 days |
| ranks 2-10 | 243 | 0.15638 | 0.105 | +5.14 (-0.91 to +11.55), 27 days |
| ranks 11-100 | 2396 | 0.10434 | 0.0907 | +1.30 (-1.16 to +3.61), 27 days |
| rank 101+ | 237880 | 0.07496 | 0.06467 | +0.88 (-0.20 to +2.09), 26 days |

