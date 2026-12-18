# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3455 (2026-11-19 to 2026-12-17). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3455 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 227.79 | 253 | 1.111 | 1.74 |
| 0-1 | 255.6 | 258 | 1.009 | 0.16 |
| 0-2 | 172.45 | 154 | 0.893 | -1.45 |
| 0-3 | 83.45 | 81 | 0.971 | -0.27 |
| 0-4 | 33.78 | 27 | 0.799 | -1.18 |
| 1-0 | 309.95 | 343 | 1.107 | 1.98 |
| 1-1 | 390.73 | 407 | 1.042 | 0.88 |
| 1-2 | 237.16 | 214 | 0.902 | -1.56 |
| 1-3 | 107.21 | 107 | 0.998 | -0.02 |
| 1-4 | 40.25 | 36 | 0.894 | -0.68 |
| 2-0 | 246.79 | 212 | 0.859 | -2.32 |
| 2-1 | 283.82 | 277 | 0.976 | -0.42 |
| 2-2 | 175.7 | 187 | 1.064 | 0.88 |
| 2-3 | 74.67 | 67 | 0.897 | -0.9 |
| 2-4 | 26.43 | 29 | 1.097 | 0.5 |
| 3-0 | 139.47 | 147 | 1.054 | 0.66 |
| 3-1 | 151.22 | 144 | 0.952 | -0.6 |
| 3-2 | 88.79 | 110 | 1.239 | 2.28 |
| 3-3 | 37.81 | 44 | 1.164 | 1.01 |
| 3-4 | 13.07 | 7 | 0.536 | -1.68 |
| 4-0 | 64.37 | 72 | 1.119 | 0.97 |
| 4-1 | 65.86 | 62 | 0.941 | -0.48 |
| 4-2 | 36.51 | 44 | 1.205 | 1.25 |
| 4-3 | 15.17 | 10 | 0.659 | -1.33 |
| 4-4 | 6.05 | 4 | 0.661 | -0.84 |
| other | 170.88 | 159 | 0.93 | -0.95 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 227.79 | 253 | 1.73 |
| 1 | 565.55 | 601 | 1.63 |
| 2 | 809.97 | 773 | -1.48 |
| 3 | 743.9 | 719 | -1.03 |
| 4 | 532.29 | 537 | 0.22 |
| 5 | 308.24 | 310 | 0.11 |
| 6+ | 267.25 | 262 | -0.33 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 618.52 | 660 | 1.84 |
| draw 2-2+ | 219.98 | 235 | 1.05 |
| home by 1 | 699.15 | 741 | 1.77 |
| home by 2 | 439.36 | 403 | -1.86 |
| home by 3 | 220.27 | 217 | -0.23 |
| home by 4+ | 153.72 | 158 | 0.35 |
| away by 1 | 581.73 | 549 | -1.49 |
| away by 2 | 309.65 | 294 | -0.93 |
| away by 3 | 133.42 | 125 | -0.74 |
| away by 4+ | 79.2 | 73 | -0.71 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 259 | 0.2779 | 0.2162 | -2.22 |
| 0.3–0.4 | 2148 | 0.349 | 0.3305 | -1.79 |
| 0.4–0.5 | 696 | 0.4389 | 0.4253 | -0.72 |
| 0.5–1.0 | 352 | 0.5926 | 0.5909 | -0.07 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1228 expected, 0.125 observed
* top 3: 0.3233 expected, 0.3326 observed
* top 5: 0.4848 expected, 0.4946 observed
* top 7: 0.6133 expected, 0.6133 observed
* top 10: 0.7533 expected, 0.7685 observed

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
| subset_v51_base | 2000 | 2.9299 | 0.19725 | 0.4985 / 0.486 | 0.07355 / 0.06599 | 206540 |
| v51_pooled_bugfix | 2000 | 2.92994 | 0.19719 | 0.5025 / 0.4858 | 0.07281 / 0.06603 | 206540 |
| history_poisson_only | 871 | 3.00135 | 0.20974 | 0.4592 / 0.4929 | 0.06663 / 0.06766 | 36818 |
| elo_only | 871 | 3.00955 | 0.21521 | 0.4592 / 0.4662 | 0.06089 / 0.05995 | 36818 |
| venue_only | 871 | 3.00957 | 0.20925 | 0.465 / 0.502 | 0.06755 / 0.07118 | 36818 |
| form_only | 871 | 3.06157 | 0.21915 | 0.4501 / 0.5012 | 0.06027 / 0.07222 | 36818 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0541 (-0.1081 to -0.0134), 14 days; Bet 1 +0.16 (+0.05 to +0.27), 14 days
* v47_calibrated: log loss -0.0552 (-0.1088 to -0.0142), 14 days; Bet 1 +0.17 (+0.05 to +0.30), 14 days
* dixon_coles: log loss +0.0022 (-0.0014 to +0.0053), 14 days; Bet 1 -0.11 (-0.28 to +0.02), 14 days
* bivariate_poisson: log loss -0.0013 (-0.0058 to +0.0034), 14 days; Bet 1 -0.20 (-0.49 to +0.07), 14 days
* neg_binomial_dc: log loss +0.0022 (-0.0013 to +0.0058), 14 days; Bet 1 -0.10 (-0.36 to +0.13), 14 days
* cell_recalibration: log loss -0.0040 (-0.0107 to +0.0020), 14 days; Bet 1 -0.23 (-0.57 to +0.13), 14 days
* cell_recalibration_by_total_ml: log loss -0.0057 (-0.0110 to -0.0008), 14 days; Bet 1 -0.36 (-0.82 to +0.05), 14 days
* league_total_hierarchical: log loss -0.0062 (-0.0141 to +0.0014), 14 days; Bet 1 +0.01 (-0.42 to +0.43), 14 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0002 (-0.0023 to +0.0021), 14 days; Bet 1 +0.05 (-0.22 to +0.31), 14 days
* history_poisson_only (games with V51 evidence only): log loss -0.0694 (-0.1010 to -0.0350), 14 days; Bet 1 -3.91 (-3.91 to -3.91), 1 days
* elo_only (games with V51 evidence only): log loss -0.0809 (-0.1182 to -0.0451), 14 days; Bet 1 -2.33 (-2.33 to -2.33), 1 days
* venue_only (games with V51 evidence only): log loss -0.0779 (-0.1074 to -0.0472), 14 days; Bet 1 -4.12 (-4.12 to -4.12), 1 days
* form_only (games with V51 evidence only): log loss -0.1428 (-0.1905 to -0.0980), 14 days; Bet 1 -1.48 (-1.48 to -1.48), 1 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 871 | 2.99846 | 0.19497 | 0.4925 / 0.5025 | 0.07417 / 0.06874 | 68291 |
| v47_calibrated | 871 | 2.99918 | 0.19499 | 0.4925 / 0.4954 | 0.07405 / 0.06657 | 68291 |
| v49_smoothed_v51_base | 871 | 2.91388 | 0.19512 | 0.4868 / 0.4885 | 0.07342 / 0.06388 | 68291 |
| dixon_coles | 871 | 2.91261 | 0.19527 | 0.4856 / 0.482 | 0.07395 / 0.06137 | 68291 |
| bivariate_poisson | 871 | 2.91724 | 0.19487 | 0.4902 / 0.489 | 0.07074 / 0.0625 | 68291 |
| neg_binomial_dc | 871 | 2.91369 | 0.19532 | 0.4902 / 0.4794 | 0.07401 / 0.06021 | 68291 |
| cell_recalibration | 871 | 2.9161 | 0.19497 | 0.4879 / 0.4964 | 0.0713 / 0.06812 | 68291 |
| cell_recalibration_by_total_ml | 871 | 2.9204 | 0.19506 | 0.4902 / 0.4976 | 0.07061 / 0.07023 | 68291 |
| league_total_hierarchical | 871 | 2.93289 | 0.19526 | 0.4891 / 0.5013 | 0.06537 / 0.06753 | 68291 |
| subset_v51_base | 870 | 2.91306 | 0.1952 | 0.4874 / 0.4887 | 0.07348 / 0.06389 | 68237 |
| v51_pooled_bugfix | 870 | 2.91342 | 0.19535 | 0.4862 / 0.4926 | 0.07364 / 0.06474 | 68237 |
| history_poisson_only | 813 | 2.97205 | 0.20498 | 0.4637 / 0.5003 | 0.06671 / 0.06657 | 63826 |
| elo_only | 813 | 2.96785 | 0.20626 | 0.4662 / 0.4808 | 0.06422 / 0.06188 | 63826 |
| venue_only | 810 | 2.99814 | 0.20579 | 0.4704 / 0.5097 | 0.05913 / 0.07089 | 63553 |
| form_only | 813 | 3.01994 | 0.20912 | 0.4502 / 0.5054 | 0.06049 / 0.06938 | 63826 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0779 (-0.1540 to -0.0135), 7 days; Bet 1 -0.07 (-0.20 to +0.04), 7 days
* v47_calibrated: log loss -0.0773 (-0.1545 to -0.0138), 7 days; Bet 1 -0.09 (-0.26 to +0.05), 7 days
* dixon_coles: log loss +0.0017 (-0.0016 to +0.0051), 7 days; Bet 1 +0.04 (-0.07 to +0.12), 7 days
* bivariate_poisson: log loss -0.0027 (-0.0092 to +0.0031), 7 days; Bet 1 +0.03 (-0.20 to +0.27), 7 days
* neg_binomial_dc: log loss +0.0014 (-0.0023 to +0.0052), 7 days; Bet 1 +0.06 (-0.11 to +0.20), 7 days
* cell_recalibration: log loss -0.0033 (-0.0102 to +0.0029), 7 days; Bet 1 -0.12 (-0.42 to +0.20), 7 days
* cell_recalibration_by_total_ml: log loss -0.0076 (-0.0152 to +0.0009), 7 days; Bet 1 -0.21 (-0.85 to +0.31), 7 days
* league_total_hierarchical: log loss -0.0231 (-0.0358 to -0.0115), 7 days; Bet 1 -0.44 (-0.94 to +0.06), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0013 (-0.0071 to +0.0036), 7 days; Bet 1 +0.15 (-0.03 to +0.34), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0630 (-0.1253 to -0.0159), 7 days; Bet 1 –
* elo_only (games with V51 evidence only): log loss -0.0583 (-0.1253 to -0.0123), 7 days; Bet 1 –
* venue_only (games with V51 evidence only): log loss -0.0926 (-0.1604 to -0.0415), 7 days; Bet 1 –
* form_only (games with V51 evidence only): log loss -0.1190 (-0.1947 to -0.0627), 7 days; Bet 1 –

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2919 | 2.99681 | 0.19754 | 0.4978 / 0.5034 | 0.07423 / 0.07172 | 277867 |
| v47_calibrated | 2919 | 2.99787 | 0.19761 | 0.4978 / 0.4956 | 0.07439 / 0.06885 | 277867 |
| v49_smoothed_v51_base | 2919 | 2.92749 | 0.19772 | 0.4926 / 0.4868 | 0.07337 / 0.06546 | 277867 |
| dixon_coles | 2919 | 2.92516 | 0.19786 | 0.4892 / 0.4788 | 0.07228 / 0.06242 | 277867 |
| bivariate_poisson | 2919 | 2.92798 | 0.19756 | 0.4919 / 0.4861 | 0.0709 / 0.06371 | 277867 |
| neg_binomial_dc | 2919 | 2.92537 | 0.19782 | 0.4909 / 0.4777 | 0.07308 / 0.06264 | 277867 |
| cell_recalibration | 2919 | 2.93064 | 0.19774 | 0.4889 / 0.4963 | 0.06951 / 0.06791 | 277867 |
| cell_recalibration_by_total_ml | 2919 | 2.93271 | 0.19785 | 0.4899 / 0.4966 | 0.06914 / 0.06984 | 277867 |
| league_total_hierarchical | 2919 | 2.9361 | 0.19775 | 0.4902 / 0.5018 | 0.07115 / 0.06971 | 277867 |
| subset_v51_base | 2870 | 2.9248 | 0.19663 | 0.4951 / 0.4868 | 0.07353 / 0.06547 | 274777 |
| v51_pooled_bugfix | 2870 | 2.92493 | 0.19663 | 0.4976 / 0.4879 | 0.07302 / 0.06571 | 274777 |
| history_poisson_only | 1684 | 2.98721 | 0.20744 | 0.4614 / 0.4965 | 0.06668 / 0.06697 | 100644 |
| elo_only | 1684 | 2.98941 | 0.21089 | 0.4626 / 0.4733 | 0.063 / 0.06118 | 100644 |
| venue_only | 1681 | 3.00406 | 0.20758 | 0.4676 / 0.5057 | 0.06222 / 0.07099 | 100371 |
| form_only | 1684 | 3.04147 | 0.21431 | 0.4501 / 0.5032 | 0.06041 / 0.07042 | 100644 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0621 (-0.1034 to -0.0248), 21 days; Bet 1 +0.08 (-0.01 to +0.18), 21 days
* v47_calibrated: log loss -0.0625 (-0.1041 to -0.0253), 21 days; Bet 1 +0.08 (-0.03 to +0.20), 21 days
* dixon_coles: log loss +0.0020 (-0.0006 to +0.0045), 21 days; Bet 1 -0.06 (-0.18 to +0.04), 21 days
* bivariate_poisson: log loss -0.0018 (-0.0056 to +0.0019), 21 days; Bet 1 -0.12 (-0.34 to +0.08), 21 days
* neg_binomial_dc: log loss +0.0020 (-0.0007 to +0.0047), 21 days; Bet 1 -0.05 (-0.22 to +0.12), 21 days
* cell_recalibration: log loss -0.0038 (-0.0089 to +0.0007), 21 days; Bet 1 -0.19 (-0.44 to +0.06), 21 days
* cell_recalibration_by_total_ml: log loss -0.0063 (-0.0108 to -0.0021), 21 days; Bet 1 -0.31 (-0.68 to +0.03), 21 days
* league_total_hierarchical: log loss -0.0119 (-0.0194 to -0.0044), 21 days; Bet 1 -0.14 (-0.49 to +0.19), 21 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0005 (-0.0029 to +0.0018), 21 days; Bet 1 +0.08 (-0.11 to +0.28), 21 days
* history_poisson_only (games with V51 evidence only): log loss -0.0673 (-0.0972 to -0.0392), 21 days; Bet 1 -3.91 (-3.91 to -3.91), 1 days
* elo_only (games with V51 evidence only): log loss -0.0734 (-0.1081 to -0.0439), 21 days; Bet 1 -2.33 (-2.33 to -2.33), 1 days
* venue_only (games with V51 evidence only): log loss -0.0828 (-0.1128 to -0.0553), 21 days; Bet 1 -4.12 (-4.12 to -4.12), 1 days
* form_only (games with V51 evidence only): log loss -0.1349 (-0.1750 to -0.0989), 21 days; Bet 1 -1.48 (-1.48 to -1.48), 1 days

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
| top5_joint (live) | final | 13699 | 835 | 0.06095 | 0.06644 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 13699 | 817 | 0.05964 | 0.06638 | -0.13 (-0.28 to -0.02), 7 days |
| uncertainty_adjusted | final | 13699 | 803 | 0.05862 | 0.06605 | -0.16 (-0.46 to +0.18), 7 days |
| diversified (cap 2) | final | 13699 | 771 | 0.05628 | 0.06235 | -0.34 (-0.67 to -0.01), 7 days |
| diversified (cap 3) | final | 13699 | 819 | 0.05979 | 0.06606 | -0.10 (-0.31 to +0.12), 7 days |
| winning_margin_first | final | 13699 | 832 | 0.06073 | 0.0638 | +0.10 (-0.56 to +0.68), 7 days |
| model_consensus | final | 13699 | 814 | 0.05942 | 0.06627 | -0.08 (-0.30 to +0.14), 7 days |
| robust_max_min | final | 13699 | 798 | 0.05825 | 0.06553 | -0.15 (-0.55 to +0.28), 7 days |
| top5_joint (live) | all | 57246 | 3863 | 0.06748 | 0.06455 | +0.00 (+0.00 to +0.00), 29 days |
| calibrated_ranking (V47 grid) | all | 57246 | 3865 | 0.06752 | 0.06446 | -0.05 (-0.18 to +0.07), 29 days |
| uncertainty_adjusted | all | 57246 | 3822 | 0.06676 | 0.06412 | -0.06 (-0.27 to +0.16), 29 days |
| diversified (cap 2) | all | 57246 | 3619 | 0.06322 | 0.0605 | -0.51 (-0.92 to -0.15), 29 days |
| diversified (cap 3) | all | 57246 | 3841 | 0.0671 | 0.06414 | -0.10 (-0.29 to +0.07), 29 days |
| winning_margin_first | all | 57246 | 3763 | 0.06573 | 0.06214 | -0.16 (-0.49 to +0.15), 29 days |
| model_consensus | all | 57246 | 3824 | 0.0668 | 0.06438 | -0.09 (-0.25 to +0.05), 29 days |
| robust_max_min | all | 57246 | 3764 | 0.06575 | 0.0636 | -0.13 (-0.40 to +0.14), 29 days |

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
| ranks 2-10 | 261 | 0.14943 | 0.10573 | +4.37 (-1.27 to +10.52), 29 days |
| ranks 11-100 | 2576 | 0.10248 | 0.09123 | +1.07 (-1.15 to +3.34), 29 days |
| rank 101+ | 239536 | 0.07485 | 0.06468 | +0.69 (-0.37 to +1.93), 28 days |

