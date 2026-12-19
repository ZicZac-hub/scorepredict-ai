# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3189 (2026-11-19 to 2026-12-19). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3189 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 205.87 | 229 | 1.112 | 1.68 |
| 0-1 | 233.76 | 229 | 0.98 | -0.33 |
| 0-2 | 159.45 | 146 | 0.916 | -1.1 |
| 0-3 | 77.81 | 81 | 1.041 | 0.37 |
| 0-4 | 31.61 | 32 | 1.012 | 0.07 |
| 1-0 | 281.85 | 315 | 1.118 | 2.08 |
| 1-1 | 359.22 | 367 | 1.022 | 0.44 |
| 1-2 | 220.22 | 192 | 0.872 | -1.98 |
| 1-3 | 100.39 | 94 | 0.936 | -0.65 |
| 1-4 | 37.89 | 32 | 0.844 | -0.97 |
| 2-0 | 226.02 | 203 | 0.898 | -1.6 |
| 2-1 | 262.39 | 260 | 0.991 | -0.15 |
| 2-2 | 163.64 | 176 | 1.076 | 0.99 |
| 2-3 | 70.04 | 63 | 0.899 | -0.85 |
| 2-4 | 24.92 | 28 | 1.124 | 0.62 |
| 3-0 | 128.66 | 135 | 1.049 | 0.58 |
| 3-1 | 140.44 | 129 | 0.919 | -0.99 |
| 3-2 | 82.91 | 103 | 1.242 | 2.24 |
| 3-3 | 35.53 | 41 | 1.154 | 0.92 |
| 3-4 | 12.28 | 6 | 0.489 | -1.8 |
| 4-0 | 59.84 | 70 | 1.17 | 1.34 |
| 4-1 | 61.46 | 55 | 0.895 | -0.84 |
| 4-2 | 34.22 | 39 | 1.14 | 0.82 |
| 4-3 | 14.22 | 10 | 0.703 | -1.12 |
| 4-4 | 5.65 | 4 | 0.708 | -0.69 |
| other | 158.71 | 150 | 0.945 | -0.72 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 205.87 | 229 | 1.67 |
| 1 | 515.61 | 544 | 1.37 |
| 2 | 744.69 | 716 | -1.2 |
| 3 | 689.08 | 668 | -0.91 |
| 4 | 495.92 | 501 | 0.25 |
| 5 | 288.48 | 283 | -0.34 |
| 6+ | 249.35 | 248 | -0.09 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 565.09 | 596 | 1.43 |
| draw 2-2+ | 205.16 | 221 | 1.14 |
| home by 1 | 642.63 | 689 | 2.05 |
| home by 2 | 405.16 | 372 | -1.76 |
| home by 3 | 204.04 | 198 | -0.44 |
| home by 4+ | 143.38 | 145 | 0.14 |
| away by 1 | 537.39 | 493 | -2.1 |
| away by 2 | 288.05 | 272 | -0.99 |
| away by 3 | 124.76 | 119 | -0.53 |
| away by 4+ | 73.34 | 84 | 1.26 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 201 | 0.2788 | 0.204 | -2.37 |
| 0.3–0.4 | 2005 | 0.3491 | 0.3392 | -0.94 |
| 0.4–0.5 | 651 | 0.4389 | 0.4255 | -0.69 |
| 0.5–1.0 | 332 | 0.5933 | 0.5783 | -0.57 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1221 expected, 0.1251 observed
* top 3: 0.3212 expected, 0.3255 observed
* top 5: 0.4821 expected, 0.4845 observed
* top 7: 0.6104 expected, 0.608 observed
* top 10: 0.7509 expected, 0.7629 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 1939 | 2.99838 | 0.19841 | 0.4946 / 0.4999 | 0.0738 / 0.07153 | 152891 |
| v47_calibrated | 1939 | 2.99942 | 0.19848 | 0.4946 / 0.4928 | 0.07406 / 0.06879 | 152891 |
| v49_smoothed_v51_base | 1939 | 2.94237 | 0.19858 | 0.4894 / 0.4838 | 0.07303 / 0.06532 | 152891 |
| dixon_coles | 1939 | 2.94006 | 0.19872 | 0.4889 / 0.4756 | 0.07203 / 0.06222 | 152891 |
| bivariate_poisson | 1939 | 2.94386 | 0.19844 | 0.4889 / 0.483 | 0.07018 / 0.0635 | 152891 |
| neg_binomial_dc | 1939 | 2.93978 | 0.19869 | 0.4858 / 0.475 | 0.07294 / 0.06275 | 152891 |
| cell_recalibration | 1939 | 2.94599 | 0.19862 | 0.4843 / 0.4938 | 0.068 / 0.06686 | 152891 |
| cell_recalibration_by_total_ml | 1939 | 2.94691 | 0.1987 | 0.4874 / 0.4929 | 0.06859 / 0.06852 | 152891 |
| league_total_hierarchical | 1939 | 2.94644 | 0.19853 | 0.4884 / 0.5017 | 0.07106 / 0.0703 | 152891 |
| subset_v51_base | 1924 | 2.94486 | 0.19839 | 0.488 / 0.4837 | 0.07284 / 0.06533 | 151418 |
| v51_pooled_bugfix | 1924 | 2.94463 | 0.19825 | 0.4917 / 0.4856 | 0.0724 / 0.06557 | 151418 |
| history_poisson_only | 968 | 3.00595 | 0.21054 | 0.4659 / 0.489 | 0.07084 / 0.06618 | 39188 |
| elo_only | 968 | 3.00938 | 0.21436 | 0.4638 / 0.4663 | 0.06525 / 0.06002 | 39188 |
| venue_only | 968 | 3.02567 | 0.21108 | 0.4721 / 0.5014 | 0.06454 / 0.07063 | 39188 |
| form_only | 968 | 3.08609 | 0.21937 | 0.4318 / 0.5054 | 0.05913 / 0.07275 | 39188 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0599 (-0.1137 to -0.0153), 16 days; Bet 1 +0.15 (-0.01 to +0.31), 16 days
* v47_calibrated: log loss -0.0610 (-0.1146 to -0.0163), 16 days; Bet 1 +0.17 (-0.01 to +0.35), 16 days
* dixon_coles: log loss +0.0022 (-0.0017 to +0.0056), 16 days; Bet 1 -0.12 (-0.33 to +0.04), 16 days
* bivariate_poisson: log loss -0.0022 (-0.0072 to +0.0024), 16 days; Bet 1 -0.22 (-0.52 to +0.03), 16 days
* neg_binomial_dc: log loss +0.0025 (-0.0012 to +0.0060), 16 days; Bet 1 -0.16 (-0.45 to +0.12), 16 days
* cell_recalibration: log loss -0.0024 (-0.0093 to +0.0041), 16 days; Bet 1 -0.17 (-0.53 to +0.24), 16 days
* cell_recalibration_by_total_ml: log loss -0.0046 (-0.0103 to +0.0010), 16 days; Bet 1 -0.04 (-0.39 to +0.27), 16 days
* league_total_hierarchical: log loss -0.0055 (-0.0146 to +0.0032), 16 days; Bet 1 -0.06 (-0.53 to +0.39), 16 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0005 (-0.0039 to +0.0023), 16 days; Bet 1 +0.15 (-0.09 to +0.42), 16 days
* history_poisson_only (games with V51 evidence only): log loss -0.0838 (-0.1250 to -0.0450), 16 days; Bet 1 –
* elo_only (games with V51 evidence only): log loss -0.0850 (-0.1290 to -0.0477), 16 days; Bet 1 –
* venue_only (games with V51 evidence only): log loss -0.1072 (-0.1588 to -0.0619), 16 days; Bet 1 –
* form_only (games with V51 evidence only): log loss -0.1794 (-0.2362 to -0.1275), 16 days; Bet 1 –

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 716 | 3.08945 | 0.20095 | 0.4581 / 0.4968 | 0.06641 / 0.06726 | 47309 |
| v47_calibrated | 716 | 3.08992 | 0.20086 | 0.4581 / 0.49 | 0.06644 / 0.06525 | 47309 |
| v49_smoothed_v51_base | 716 | 2.95834 | 0.20088 | 0.4553 / 0.4836 | 0.06529 / 0.06275 | 47309 |
| dixon_coles | 716 | 2.95829 | 0.20092 | 0.4525 / 0.4775 | 0.06502 / 0.06042 | 47309 |
| bivariate_poisson | 716 | 2.96324 | 0.20076 | 0.4609 / 0.4843 | 0.06352 / 0.06142 | 47309 |
| neg_binomial_dc | 716 | 2.95963 | 0.20097 | 0.4553 / 0.4757 | 0.06546 / 0.05943 | 47309 |
| cell_recalibration | 716 | 2.96092 | 0.20069 | 0.4581 / 0.4895 | 0.06576 / 0.06636 | 47309 |
| cell_recalibration_by_total_ml | 716 | 2.96605 | 0.20081 | 0.4651 / 0.49 | 0.06259 / 0.06832 | 47309 |
| league_total_hierarchical | 716 | 2.97815 | 0.2013 | 0.4623 / 0.495 | 0.05794 / 0.06621 | 47309 |
| subset_v51_base | 713 | 2.94971 | 0.20114 | 0.4558 / 0.4838 | 0.06543 / 0.06276 | 47212 |
| v51_pooled_bugfix | 713 | 2.95197 | 0.20126 | 0.46 / 0.4877 | 0.06617 / 0.0638 | 47212 |
| history_poisson_only | 699 | 3.01143 | 0.20815 | 0.4406 / 0.4895 | 0.05893 / 0.06326 | 46766 |
| elo_only | 699 | 3.01097 | 0.21054 | 0.4464 / 0.4771 | 0.05453 / 0.06111 | 46766 |
| venue_only | 698 | 3.04807 | 0.21012 | 0.4513 / 0.5008 | 0.05301 / 0.06762 | 46766 |
| form_only | 699 | 3.07367 | 0.21698 | 0.4521 / 0.4958 | 0.05671 / 0.06622 | 46766 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.1160 (-0.2033 to -0.0372), 7 days; Bet 1 +0.03 (-0.05 to +0.14), 7 days
* v47_calibrated: log loss -0.1164 (-0.2041 to -0.0370), 7 days; Bet 1 +0.02 (-0.12 to +0.14), 7 days
* dixon_coles: log loss -0.0007 (-0.0066 to +0.0047), 7 days; Bet 1 +0.12 (-0.02 to +0.24), 7 days
* bivariate_poisson: log loss -0.0054 (-0.0135 to +0.0028), 7 days; Bet 1 +0.15 (-0.14 to +0.40), 7 days
* neg_binomial_dc: log loss -0.0012 (-0.0074 to +0.0046), 7 days; Bet 1 +0.15 (-0.07 to +0.34), 7 days
* cell_recalibration: log loss -0.0018 (-0.0048 to +0.0008), 7 days; Bet 1 +0.38 (-0.02 to +0.78), 7 days
* cell_recalibration_by_total_ml: log loss -0.0056 (-0.0102 to -0.0013), 7 days; Bet 1 -0.35 (-1.22 to +0.30), 7 days
* league_total_hierarchical: log loss -0.0275 (-0.0481 to -0.0124), 7 days; Bet 1 -0.29 (-0.93 to +0.36), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0026 (-0.0060 to +0.0007), 7 days; Bet 1 +0.16 (+0.01 to +0.30), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0507 (-0.1012 to -0.0047), 7 days; Bet 1 -0.72 (-1.41 to -0.02), 3 days
* elo_only (games with V51 evidence only): log loss -0.0512 (-0.0972 to -0.0108), 7 days; Bet 1 -1.12 (-1.80 to -0.08), 3 days
* venue_only (games with V51 evidence only): log loss -0.0873 (-0.1427 to -0.0358), 7 days; Bet 1 -1.72 (-3.69 to +0.04), 3 days
* form_only (games with V51 evidence only): log loss -0.1239 (-0.1798 to -0.0707), 7 days; Bet 1 -1.57 (-2.82 to -0.54), 3 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2655 | 3.02294 | 0.1991 | 0.4847 / 0.4991 | 0.07205 / 0.07052 | 200200 |
| v47_calibrated | 2655 | 3.02382 | 0.19912 | 0.4847 / 0.492 | 0.07226 / 0.06795 | 200200 |
| v49_smoothed_v51_base | 2655 | 2.94668 | 0.1992 | 0.4802 / 0.4838 | 0.0712 / 0.06472 | 200200 |
| dixon_coles | 2655 | 2.94498 | 0.19932 | 0.4791 / 0.4761 | 0.07037 / 0.06179 | 200200 |
| bivariate_poisson | 2655 | 2.94909 | 0.19907 | 0.4814 / 0.4833 | 0.06861 / 0.06301 | 200200 |
| neg_binomial_dc | 2655 | 2.94514 | 0.1993 | 0.4776 / 0.4752 | 0.07117 / 0.06197 | 200200 |
| cell_recalibration | 2655 | 2.95001 | 0.19918 | 0.4772 / 0.4926 | 0.06747 / 0.06674 | 200200 |
| cell_recalibration_by_total_ml | 2655 | 2.95207 | 0.19927 | 0.4814 / 0.4921 | 0.06717 / 0.06847 | 200200 |
| league_total_hierarchical | 2655 | 2.95499 | 0.19928 | 0.4814 / 0.4999 | 0.06796 / 0.06933 | 200200 |
| subset_v51_base | 2637 | 2.94617 | 0.19913 | 0.4793 / 0.4837 | 0.07108 / 0.06472 | 198630 |
| v51_pooled_bugfix | 2637 | 2.94661 | 0.19907 | 0.4831 / 0.4862 | 0.07092 / 0.06515 | 198630 |
| history_poisson_only | 1667 | 3.00825 | 0.20954 | 0.4553 / 0.4892 | 0.06436 / 0.06459 | 85954 |
| elo_only | 1667 | 3.01005 | 0.21276 | 0.4565 / 0.4708 | 0.05942 / 0.06062 | 85954 |
| venue_only | 1666 | 3.03505 | 0.21068 | 0.4634 / 0.5011 | 0.05826 / 0.06899 | 85954 |
| form_only | 1667 | 3.08088 | 0.21836 | 0.4403 / 0.5014 | 0.05781 / 0.0692 | 85954 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0770 (-0.1229 to -0.0348), 23 days; Bet 1 +0.11 (-0.00 to +0.23), 23 days
* v47_calibrated: log loss -0.0779 (-0.1236 to -0.0359), 23 days; Bet 1 +0.12 (-0.00 to +0.26), 23 days
* dixon_coles: log loss +0.0013 (-0.0021 to +0.0042), 23 days; Bet 1 -0.05 (-0.21 to +0.08), 23 days
* bivariate_poisson: log loss -0.0032 (-0.0074 to +0.0009), 23 days; Bet 1 -0.11 (-0.35 to +0.09), 23 days
* neg_binomial_dc: log loss +0.0014 (-0.0020 to +0.0044), 23 days; Bet 1 -0.06 (-0.29 to +0.14), 23 days
* cell_recalibration: log loss -0.0022 (-0.0073 to +0.0025), 23 days; Bet 1 -0.00 (-0.31 to +0.31), 23 days
* cell_recalibration_by_total_ml: log loss -0.0049 (-0.0093 to -0.0006), 23 days; Bet 1 -0.13 (-0.48 to +0.18), 23 days
* league_total_hierarchical: log loss -0.0122 (-0.0224 to -0.0036), 23 days; Bet 1 -0.13 (-0.50 to +0.23), 23 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0011 (-0.0037 to +0.0012), 23 days; Bet 1 +0.15 (-0.02 to +0.35), 23 days
* history_poisson_only (games with V51 evidence only): log loss -0.0737 (-0.1065 to -0.0432), 23 days; Bet 1 -0.72 (-1.41 to -0.02), 3 days
* elo_only (games with V51 evidence only): log loss -0.0747 (-0.1097 to -0.0451), 23 days; Bet 1 -1.12 (-1.80 to -0.08), 3 days
* venue_only (games with V51 evidence only): log loss -0.1011 (-0.1410 to -0.0663), 23 days; Bet 1 -1.72 (-3.69 to +0.04), 3 days
* form_only (games with V51 evidence only): log loss -0.1625 (-0.2071 to -0.1215), 23 days; Bet 1 -1.57 (-2.82 to -0.54), 3 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 45699 | 3095 | 0.06773 | 0.06363 | +0.00 (+0.00 to +0.00), 24 days |
| calibrated_ranking (V47 grid) | development | 45699 | 3123 | 0.06834 | 0.06354 | +0.02 (-0.16 to +0.19), 24 days |
| uncertainty_adjusted | development | 45699 | 3083 | 0.06746 | 0.06319 | -0.04 (-0.29 to +0.21), 24 days |
| diversified (cap 2) | development | 45699 | 2926 | 0.06403 | 0.05959 | -0.50 (-0.96 to -0.08), 24 days |
| diversified (cap 3) | development | 45699 | 3109 | 0.06803 | 0.06321 | -0.07 (-0.25 to +0.10), 24 days |
| winning_margin_first | development | 45699 | 2952 | 0.0646 | 0.06127 | -0.31 (-0.70 to +0.08), 24 days |
| model_consensus | development | 45699 | 3064 | 0.06705 | 0.06345 | -0.12 (-0.32 to +0.05), 24 days |
| robust_max_min | development | 45699 | 3017 | 0.06602 | 0.06266 | -0.16 (-0.50 to +0.16), 24 days |
| top5_joint (live) | final | 11710 | 709 | 0.06055 | 0.0644 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 11710 | 709 | 0.06055 | 0.06435 | -0.02 (-0.14 to +0.07), 7 days |
| uncertainty_adjusted | final | 11710 | 702 | 0.05995 | 0.06405 | -0.02 (-0.45 to +0.45), 7 days |
| diversified (cap 2) | final | 11710 | 657 | 0.05611 | 0.06046 | -0.22 (-0.71 to +0.31), 7 days |
| diversified (cap 3) | final | 11710 | 709 | 0.06055 | 0.06407 | +0.03 (-0.18 to +0.25), 7 days |
| winning_margin_first | final | 11710 | 702 | 0.05995 | 0.06191 | +0.21 (-0.30 to +0.69), 7 days |
| model_consensus | final | 11710 | 715 | 0.06106 | 0.06425 | +0.10 (-0.10 to +0.28), 7 days |
| robust_max_min | final | 11710 | 702 | 0.05995 | 0.06352 | +0.01 (-0.57 to +0.63), 7 days |
| top5_joint (live) | all | 57409 | 3804 | 0.06626 | 0.06379 | +0.00 (+0.00 to +0.00), 31 days |
| calibrated_ranking (V47 grid) | all | 57409 | 3832 | 0.06675 | 0.0637 | +0.01 (-0.13 to +0.14), 31 days |
| uncertainty_adjusted | all | 57409 | 3785 | 0.06593 | 0.06336 | -0.03 (-0.25 to +0.19), 31 days |
| diversified (cap 2) | all | 57409 | 3583 | 0.06241 | 0.05976 | -0.44 (-0.83 to -0.10), 31 days |
| diversified (cap 3) | all | 57409 | 3818 | 0.06651 | 0.06338 | -0.05 (-0.20 to +0.09), 31 days |
| winning_margin_first | all | 57409 | 3654 | 0.06365 | 0.0614 | -0.19 (-0.52 to +0.13), 31 days |
| model_consensus | all | 57409 | 3779 | 0.06583 | 0.06361 | -0.07 (-0.22 to +0.07), 31 days |
| robust_max_min | all | 57409 | 3719 | 0.06478 | 0.06283 | -0.12 (-0.41 to +0.17), 31 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 24 | 7 | 1 / 1.678 | 4 / 3.022 | 0.0699 | +0.000 (+0.000 to +0.000), 24 days |
| big_v49_rule | final | 5 | 2 | 0 / 0.34 | 0 / 0.616 | 0.0681 | +0.000 (+0.000 to +0.000), 5 days |
| big_no_20_rule | all | 24 | 7 | 0 / 1.742 | 4 / 3.135 | 0.0726 | -0.042 (-0.125 to +0.000), 24 days |
| big_no_20_rule | final | 5 | 2 | 0 / 0.373 | 0 / 0.667 | 0.0745 | +0.000 (+0.000 to +0.000), 5 days |
| world_v49_rule | all | 31 | 0 | 4 / 3.438 | 9 / 6.166 | 0.1109 | +0.083 (-0.083 to +0.250), 24 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.808 | 2 / 1.437 | 0.1154 | +0.000 (+0.000 to +0.000), 5 days |
| world_no_20_rule | all | 31 | 0 | 4 / 3.466 | 8 / 6.204 | 0.1118 | +0.083 (-0.083 to +0.250), 24 days |
| world_no_20_rule | final | 7 | 0 | 1 / 0.821 | 2 / 1.446 | 0.1173 | +0.200 (+0.000 to +0.600), 5 days |
| world_8_books | all | 28 | 3 | 2 / 2.532 | 4 / 4.548 | 0.0904 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 5 | 2 | 0 / 0.47 | 1 / 0.832 | 0.0941 | +0.000 (+0.000 to +0.000), 3 days |
| world_reliability | all | 31 | 0 | 3 / 3.357 | 7 / 6.013 | 0.1083 | +0.042 (-0.083 to +0.208), 24 days |
| world_reliability | final | 7 | 0 | 0 / 0.779 | 0 / 1.387 | 0.1113 | +0.000 (+0.000 to +0.000), 5 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 31 | 0.12903 | 0.11092 | +1.81 (-8.19 to +14.65), 31 days |
| ranks 2-10 | 279 | 0.12186 | 0.10179 | +2.01 (-3.05 to +7.27), 31 days |
| ranks 11-100 | 2756 | 0.0947 | 0.08787 | +0.64 (-1.67 to +2.87), 31 days |
| rank 101+ | 176107 | 0.07251 | 0.06365 | +0.64 (-0.45 to +1.82), 30 days |

