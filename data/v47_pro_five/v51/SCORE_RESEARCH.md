# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3439 (2026-11-19 to 2026-12-17). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3439 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 226.66 | 252 | 1.112 | 1.75 |
| 0-1 | 254.32 | 257 | 1.011 | 0.18 |
| 0-2 | 171.51 | 153 | 0.892 | -1.46 |
| 0-3 | 82.92 | 81 | 0.977 | -0.22 |
| 0-4 | 33.51 | 27 | 0.806 | -1.14 |
| 1-0 | 308.6 | 341 | 1.105 | 1.94 |
| 1-1 | 388.99 | 406 | 1.044 | 0.92 |
| 1-2 | 236.07 | 214 | 0.907 | -1.49 |
| 1-3 | 106.68 | 105 | 0.984 | -0.17 |
| 1-4 | 40.01 | 35 | 0.875 | -0.8 |
| 2-0 | 245.75 | 212 | 0.863 | -2.25 |
| 2-1 | 282.65 | 276 | 0.976 | -0.41 |
| 2-2 | 174.99 | 185 | 1.057 | 0.78 |
| 2-3 | 74.36 | 66 | 0.888 | -0.98 |
| 2-4 | 26.31 | 28 | 1.064 | 0.33 |
| 3-0 | 138.87 | 147 | 1.059 | 0.71 |
| 3-1 | 150.61 | 144 | 0.956 | -0.55 |
| 3-2 | 88.45 | 110 | 1.244 | 2.32 |
| 3-3 | 37.67 | 44 | 1.168 | 1.04 |
| 3-4 | 13.01 | 7 | 0.538 | -1.67 |
| 4-0 | 64.08 | 72 | 1.124 | 1.01 |
| 4-1 | 65.58 | 62 | 0.945 | -0.45 |
| 4-2 | 36.37 | 44 | 1.21 | 1.27 |
| 4-3 | 15.11 | 10 | 0.662 | -1.32 |
| 4-4 | 6.03 | 4 | 0.663 | -0.83 |
| other | 169.89 | 157 | 0.924 | -1.03 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 226.66 | 252 | 1.74 |
| 1 | 562.91 | 598 | 1.62 |
| 2 | 806.24 | 771 | -1.42 |
| 3 | 740.51 | 718 | -0.93 |
| 4 | 529.87 | 533 | 0.15 |
| 5 | 306.82 | 306 | -0.05 |
| 6+ | 265.98 | 261 | -0.32 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 615.65 | 658 | 1.88 |
| draw 2-2+ | 219.11 | 233 | 0.97 |
| home by 1 | 696.23 | 738 | 1.77 |
| home by 2 | 437.55 | 403 | -1.77 |
| home by 3 | 219.33 | 217 | -0.16 |
| home by 4+ | 152.99 | 156 | 0.25 |
| away by 1 | 578.99 | 547 | -1.46 |
| away by 2 | 308.03 | 290 | -1.08 |
| away by 3 | 132.59 | 124 | -0.76 |
| away by 4+ | 78.53 | 73 | -0.63 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 257 | 0.2781 | 0.2179 | -2.15 |
| 0.3–0.4 | 2140 | 0.349 | 0.3304 | -1.81 |
| 0.4–0.5 | 694 | 0.439 | 0.4251 | -0.74 |
| 0.5–1.0 | 348 | 0.5923 | 0.5891 | -0.13 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1228 expected, 0.1253 observed
* top 3: 0.3232 expected, 0.3332 observed
* top 5: 0.4848 expected, 0.4952 observed
* top 7: 0.6132 expected, 0.6141 observed
* top 10: 0.7532 expected, 0.7688 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2048 | 2.9961 | 0.19864 | 0.5 / 0.5038 | 0.07425 / 0.07269 | 209576 |
| v47_calibrated | 2048 | 2.99731 | 0.19873 | 0.5 / 0.4957 | 0.0745 / 0.06959 | 209576 |
| v49_smoothed_v51_base | 2048 | 2.93328 | 0.19882 | 0.4951 / 0.4861 | 0.07335 / 0.06597 | 209576 |
| dixon_coles | 2048 | 2.9305 | 0.19896 | 0.4907 / 0.4774 | 0.07173 / 0.06276 | 209576 |
| bivariate_poisson | 2048 | 2.93254 | 0.19871 | 0.4927 / 0.4849 | 0.07095 / 0.0641 | 209576 |
| neg_binomial_dc | 2048 | 2.93034 | 0.19888 | 0.4912 / 0.477 | 0.07278 / 0.06343 | 209576 |
| cell_recalibration | 2048 | 2.93682 | 0.19892 | 0.4893 / 0.4963 | 0.06893 / 0.06784 | 209576 |
| cell_recalibration_by_total_ml | 2048 | 2.93794 | 0.19904 | 0.4897 / 0.4962 | 0.06867 / 0.06972 | 209576 |
| league_total_hierarchical | 2048 | 2.93747 | 0.19881 | 0.4907 / 0.502 | 0.07303 / 0.07041 | 209576 |
| subset_v51_base | 1803 | 2.92817 | 0.19854 | 0.5042 / 0.4862 | 0.07418 / 0.06611 | 196199 |
| v51_pooled_bugfix | 1803 | 2.92707 | 0.19829 | 0.5042 / 0.4863 | 0.0741 / 0.06615 | 196199 |
| history_poisson_only | 884 | 3.00205 | 0.20929 | 0.4593 / 0.493 | 0.06621 / 0.06783 | 37595 |
| elo_only | 884 | 3.01183 | 0.2152 | 0.4581 / 0.4662 | 0.05998 / 0.06009 | 37595 |
| venue_only | 882 | 3.01226 | 0.20918 | 0.4637 / 0.5012 | 0.06752 / 0.07105 | 37308 |
| form_only | 884 | 3.06238 | 0.21943 | 0.4446 / 0.5024 | 0.05921 / 0.07271 | 37595 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0541 (-0.1081 to -0.0134), 14 days; Bet 1 +0.16 (+0.05 to +0.27), 14 days
* v47_calibrated: log loss -0.0552 (-0.1088 to -0.0142), 14 days; Bet 1 +0.17 (+0.05 to +0.30), 14 days
* dixon_coles: log loss +0.0022 (-0.0014 to +0.0053), 14 days; Bet 1 -0.11 (-0.28 to +0.02), 14 days
* bivariate_poisson: log loss -0.0013 (-0.0058 to +0.0034), 14 days; Bet 1 -0.20 (-0.49 to +0.07), 14 days
* neg_binomial_dc: log loss +0.0022 (-0.0013 to +0.0058), 14 days; Bet 1 -0.10 (-0.36 to +0.13), 14 days
* cell_recalibration: log loss -0.0040 (-0.0107 to +0.0020), 14 days; Bet 1 -0.23 (-0.57 to +0.13), 14 days
* cell_recalibration_by_total_ml: log loss -0.0057 (-0.0110 to -0.0008), 14 days; Bet 1 -0.36 (-0.82 to +0.05), 14 days
* league_total_hierarchical: log loss -0.0062 (-0.0141 to +0.0014), 14 days; Bet 1 +0.01 (-0.42 to +0.43), 14 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0013 (-0.0054 to +0.0024), 14 days; Bet 1 +0.35 (-0.13 to +0.86), 14 days
* history_poisson_only (games with V51 evidence only): log loss -0.0652 (-0.0976 to -0.0311), 14 days; Bet 1 -1.59 (-4.13 to +0.95), 6 days
* elo_only (games with V51 evidence only): log loss -0.0794 (-0.1176 to -0.0427), 14 days; Bet 1 -2.37 (-5.42 to -0.29), 6 days
* venue_only (games with V51 evidence only): log loss -0.0749 (-0.1031 to -0.0450), 14 days; Bet 1 -1.99 (-4.94 to +0.40), 6 days
* form_only (games with V51 evidence only): log loss -0.1363 (-0.1789 to -0.0947), 14 days; Bet 1 -2.77 (-6.36 to -0.37), 6 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 855 | 2.99744 | 0.19525 | 0.4947 / 0.5023 | 0.07446 / 0.06866 | 67864 |
| v47_calibrated | 855 | 2.99819 | 0.19526 | 0.4947 / 0.4952 | 0.07434 / 0.06651 | 67864 |
| v49_smoothed_v51_base | 855 | 2.91115 | 0.1954 | 0.4889 / 0.4883 | 0.07371 / 0.06382 | 67864 |
| dixon_coles | 855 | 2.90971 | 0.19556 | 0.4877 / 0.4818 | 0.07422 / 0.06131 | 67864 |
| bivariate_poisson | 855 | 2.9139 | 0.19517 | 0.4924 / 0.4887 | 0.07097 / 0.06242 | 67864 |
| neg_binomial_dc | 855 | 2.91076 | 0.19561 | 0.4924 / 0.4791 | 0.07428 / 0.06013 | 67864 |
| cell_recalibration | 855 | 2.91344 | 0.19522 | 0.4901 / 0.4962 | 0.07157 / 0.06805 | 67864 |
| cell_recalibration_by_total_ml | 855 | 2.9173 | 0.19533 | 0.4924 / 0.4973 | 0.07089 / 0.07016 | 67864 |
| league_total_hierarchical | 855 | 2.92897 | 0.19551 | 0.4912 / 0.5011 | 0.06559 / 0.06747 | 67864 |
| subset_v51_base | 848 | 2.91113 | 0.19562 | 0.4894 / 0.4885 | 0.07357 / 0.06382 | 67622 |
| v51_pooled_bugfix | 848 | 2.91168 | 0.19584 | 0.4917 / 0.4924 | 0.07409 / 0.06466 | 67622 |
| history_poisson_only | 800 | 2.9699 | 0.20511 | 0.465 / 0.4989 | 0.06675 / 0.06643 | 63518 |
| elo_only | 800 | 2.96685 | 0.20665 | 0.4675 / 0.4806 | 0.06408 / 0.06183 | 63518 |
| venue_only | 798 | 2.9971 | 0.2063 | 0.4712 / 0.5087 | 0.05914 / 0.07076 | 63245 |
| form_only | 800 | 3.01856 | 0.20921 | 0.45 / 0.504 | 0.06044 / 0.06926 | 63518 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0787 (-0.1545 to -0.0137), 7 days; Bet 1 -0.07 (-0.20 to +0.04), 7 days
* v47_calibrated: log loss -0.0778 (-0.1545 to -0.0143), 7 days; Bet 1 -0.09 (-0.26 to +0.05), 7 days
* dixon_coles: log loss +0.0022 (-0.0011 to +0.0055), 7 days; Bet 1 -0.02 (-0.17 to +0.11), 7 days
* bivariate_poisson: log loss -0.0004 (-0.0079 to +0.0058), 7 days; Bet 1 -0.03 (-0.21 to +0.16), 7 days
* neg_binomial_dc: log loss +0.0019 (-0.0015 to +0.0054), 7 days; Bet 1 +0.00 (-0.18 to +0.18), 7 days
* cell_recalibration: log loss -0.0035 (-0.0104 to +0.0027), 7 days; Bet 1 -0.09 (-0.41 to +0.25), 7 days
* cell_recalibration_by_total_ml: log loss -0.0066 (-0.0141 to +0.0014), 7 days; Bet 1 -0.09 (-0.80 to +0.52), 7 days
* league_total_hierarchical: log loss -0.0207 (-0.0298 to -0.0111), 7 days; Bet 1 -0.46 (-0.95 to +0.02), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0032 (-0.0115 to +0.0042), 7 days; Bet 1 +0.12 (-0.07 to +0.31), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0703 (-0.1353 to -0.0167), 7 days; Bet 1 +0.16 (-1.26 to +1.58), 2 days
* elo_only (games with V51 evidence only): log loss -0.0683 (-0.1356 to -0.0144), 7 days; Bet 1 +1.65 (+1.33 to +1.98), 2 days
* venue_only (games with V51 evidence only): log loss -0.1015 (-0.1722 to -0.0427), 7 days; Bet 1 +0.06 (-0.28 to +0.40), 2 days
* form_only (games with V51 evidence only): log loss -0.1261 (-0.2000 to -0.0687), 7 days; Bet 1 +0.44 (-3.07 to +3.95), 2 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2903 | 2.9965 | 0.19764 | 0.4984 / 0.5033 | 0.0743 / 0.07171 | 277440 |
| v47_calibrated | 2903 | 2.99757 | 0.19771 | 0.4984 / 0.4956 | 0.07446 / 0.06884 | 277440 |
| v49_smoothed_v51_base | 2903 | 2.92676 | 0.19781 | 0.4933 / 0.4868 | 0.07344 / 0.06544 | 277440 |
| dixon_coles | 2903 | 2.92438 | 0.19795 | 0.4898 / 0.4787 | 0.07234 / 0.0624 | 277440 |
| bivariate_poisson | 2903 | 2.92705 | 0.19767 | 0.4926 / 0.486 | 0.07095 / 0.06369 | 277440 |
| neg_binomial_dc | 2903 | 2.92458 | 0.19792 | 0.4916 / 0.4776 | 0.07315 / 0.06263 | 277440 |
| cell_recalibration | 2903 | 2.92993 | 0.19783 | 0.4895 / 0.4963 | 0.06958 / 0.06789 | 277440 |
| cell_recalibration_by_total_ml | 2903 | 2.93186 | 0.19794 | 0.4905 / 0.4965 | 0.06921 / 0.06983 | 277440 |
| league_total_hierarchical | 2903 | 2.93496 | 0.19784 | 0.4909 / 0.5018 | 0.07121 / 0.06969 | 277440 |
| subset_v51_base | 2651 | 2.92272 | 0.19761 | 0.4994 / 0.4869 | 0.07402 / 0.06552 | 263821 |
| v51_pooled_bugfix | 2651 | 2.92215 | 0.19751 | 0.5002 / 0.4883 | 0.0741 / 0.06577 | 263821 |
| history_poisson_only | 1684 | 2.98678 | 0.20731 | 0.462 / 0.4958 | 0.06655 / 0.06695 | 101113 |
| elo_only | 1684 | 2.99046 | 0.21114 | 0.4626 / 0.473 | 0.06255 / 0.06118 | 101113 |
| venue_only | 1680 | 3.00506 | 0.20781 | 0.4673 / 0.5048 | 0.06225 / 0.07087 | 100553 |
| form_only | 1684 | 3.04157 | 0.21458 | 0.4471 / 0.5032 | 0.05998 / 0.07054 | 101113 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0623 (-0.1037 to -0.0249), 21 days; Bet 1 +0.08 (-0.01 to +0.18), 21 days
* v47_calibrated: log loss -0.0627 (-0.1043 to -0.0255), 21 days; Bet 1 +0.08 (-0.03 to +0.20), 21 days
* dixon_coles: log loss +0.0022 (-0.0004 to +0.0046), 21 days; Bet 1 -0.08 (-0.20 to +0.02), 21 days
* bivariate_poisson: log loss -0.0010 (-0.0049 to +0.0028), 21 days; Bet 1 -0.14 (-0.35 to +0.05), 21 days
* neg_binomial_dc: log loss +0.0021 (-0.0005 to +0.0048), 21 days; Bet 1 -0.06 (-0.24 to +0.11), 21 days
* cell_recalibration: log loss -0.0039 (-0.0090 to +0.0006), 21 days; Bet 1 -0.18 (-0.44 to +0.08), 21 days
* cell_recalibration_by_total_ml: log loss -0.0060 (-0.0105 to -0.0019), 21 days; Bet 1 -0.27 (-0.65 to +0.08), 21 days
* league_total_hierarchical: log loss -0.0111 (-0.0178 to -0.0041), 21 days; Bet 1 -0.15 (-0.49 to +0.19), 21 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0019 (-0.0059 to +0.0018), 21 days; Bet 1 +0.27 (-0.05 to +0.65), 21 days
* history_poisson_only (games with V51 evidence only): log loss -0.0669 (-0.0976 to -0.0377), 21 days; Bet 1 -1.15 (-3.38 to +1.03), 8 days
* elo_only (games with V51 evidence only): log loss -0.0757 (-0.1114 to -0.0449), 21 days; Bet 1 -1.36 (-3.92 to +0.56), 8 days
* venue_only (games with V51 evidence only): log loss -0.0838 (-0.1149 to -0.0550), 21 days; Bet 1 -1.48 (-3.80 to +0.32), 8 days
* form_only (games with V51 evidence only): log loss -0.1329 (-0.1709 to -0.0977), 21 days; Bet 1 -1.97 (-5.00 to +0.59), 8 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 43547 | 3028 | 0.06953 | 0.06396 | +0.00 (+0.00 to +0.00), 22 days |
| calibrated_ranking (V47 grid) | development | 43547 | 3048 | 0.06999 | 0.06385 | -0.02 (-0.18 to +0.12), 22 days |
| uncertainty_adjusted | development | 43547 | 3019 | 0.06933 | 0.06351 | -0.03 (-0.28 to +0.24), 22 days |
| diversified (cap 2) | development | 43547 | 2848 | 0.0654 | 0.05991 | -0.56 (-1.07 to -0.10), 22 days |
| diversified (cap 3) | development | 43547 | 3022 | 0.0694 | 0.06354 | -0.10 (-0.34 to +0.12), 22 days |
| winning_margin_first | development | 43547 | 2931 | 0.06731 | 0.06162 | -0.24 (-0.60 to +0.11), 22 days |
| model_consensus | development | 43547 | 3010 | 0.06912 | 0.06378 | -0.09 (-0.28 to +0.07), 22 days |
| robust_max_min | development | 43547 | 2966 | 0.06811 | 0.06299 | -0.12 (-0.45 to +0.21), 22 days |
| top5_joint (live) | final | 13272 | 823 | 0.06201 | 0.06619 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 13272 | 805 | 0.06065 | 0.06612 | -0.13 (-0.28 to -0.02), 7 days |
| uncertainty_adjusted | final | 13272 | 791 | 0.0596 | 0.06579 | -0.19 (-0.48 to +0.15), 7 days |
| diversified (cap 2) | final | 13272 | 761 | 0.05734 | 0.0621 | -0.14 (-0.66 to +0.57), 7 days |
| diversified (cap 3) | final | 13272 | 809 | 0.06096 | 0.0658 | -0.06 (-0.27 to +0.15), 7 days |
| winning_margin_first | final | 13272 | 818 | 0.06163 | 0.06356 | +0.22 (-0.54 to +0.93), 7 days |
| model_consensus | final | 13272 | 800 | 0.06028 | 0.06602 | -0.12 (-0.31 to +0.07), 7 days |
| robust_max_min | final | 13272 | 786 | 0.05922 | 0.06527 | -0.12 (-0.54 to +0.33), 7 days |
| top5_joint (live) | all | 56819 | 3851 | 0.06778 | 0.06448 | +0.00 (+0.00 to +0.00), 29 days |
| calibrated_ranking (V47 grid) | all | 56819 | 3853 | 0.06781 | 0.06438 | -0.05 (-0.18 to +0.07), 29 days |
| uncertainty_adjusted | all | 56819 | 3810 | 0.06706 | 0.06404 | -0.07 (-0.28 to +0.16), 29 days |
| diversified (cap 2) | all | 56819 | 3609 | 0.06352 | 0.06043 | -0.46 (-0.89 to -0.07), 29 days |
| diversified (cap 3) | all | 56819 | 3831 | 0.06742 | 0.06407 | -0.09 (-0.28 to +0.08), 29 days |
| winning_margin_first | all | 56819 | 3749 | 0.06598 | 0.06208 | -0.13 (-0.47 to +0.19), 29 days |
| model_consensus | all | 56819 | 3810 | 0.06706 | 0.0643 | -0.10 (-0.25 to +0.04), 29 days |
| robust_max_min | all | 56819 | 3752 | 0.06603 | 0.06353 | -0.12 (-0.40 to +0.15), 29 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 22 | 7 | 1 / 1.563 | 4 / 2.814 | 0.071 | +0.000 (+0.000 to +0.000), 22 days |
| big_v49_rule | final | 5 | 2 | 0 / 0.371 | 0 / 0.671 | 0.0742 | +0.000 (+0.000 to +0.000), 5 days |
| big_no_20_rule | all | 22 | 7 | 0 / 1.598 | 4 / 2.876 | 0.0726 | -0.045 (-0.136 to +0.000), 22 days |
| big_no_20_rule | final | 5 | 2 | 0 / 0.387 | 0 / 0.693 | 0.0775 | +0.000 (+0.000 to +0.000), 5 days |
| world_v49_rule | all | 29 | 0 | 4 / 3.329 | 9 / 5.968 | 0.1148 | +0.091 (-0.091 to +0.273), 22 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.875 | 2 / 1.543 | 0.125 | +0.000 (+0.000 to +0.000), 5 days |
| world_no_20_rule | all | 29 | 0 | 1 / 3.36 | 7 / 6.005 | 0.1159 | +0.000 (-0.136 to +0.136), 22 days |
| world_no_20_rule | final | 7 | 0 | 0 / 0.883 | 3 / 1.547 | 0.1261 | +0.000 (+0.000 to +0.000), 5 days |
| world_8_books | all | 28 | 1 | 2 / 2.617 | 4 / 4.699 | 0.0935 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 7 | 0 | 0 / 0.717 | 1 / 1.269 | 0.1025 | +0.000 (+0.000 to +0.000), 5 days |
| world_reliability | all | 29 | 0 | 5 / 3.28 | 9 / 5.882 | 0.1131 | +0.136 (-0.045 to +0.318), 22 days |
| world_reliability | final | 7 | 0 | 0 / 0.861 | 2 / 1.531 | 0.1229 | +0.000 (+0.000 to +0.000), 5 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 29 | 0.13793 | 0.11478 | +2.31 (-8.36 to +16.20), 29 days |
| ranks 2-10 | 261 | 0.14943 | 0.10566 | +4.38 (-1.27 to +10.53), 29 days |
| ranks 11-100 | 2576 | 0.10093 | 0.091 | +0.94 (-1.32 to +3.26), 29 days |
| rank 101+ | 239272 | 0.0749 | 0.06468 | +0.62 (-0.50 to +1.90), 28 days |

