# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3409 (2026-11-19 to 2026-12-16). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3409 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 224.02 | 249 | 1.112 | 1.74 |
| 0-1 | 251.72 | 254 | 1.009 | 0.15 |
| 0-2 | 169.88 | 151 | 0.889 | -1.5 |
| 0-3 | 82.14 | 79 | 0.962 | -0.35 |
| 0-4 | 33.19 | 26 | 0.783 | -1.26 |
| 1-0 | 305.33 | 338 | 1.107 | 1.97 |
| 1-1 | 385.47 | 405 | 1.051 | 1.06 |
| 1-2 | 234.13 | 213 | 0.91 | -1.44 |
| 1-3 | 105.83 | 104 | 0.983 | -0.18 |
| 1-4 | 39.68 | 34 | 0.857 | -0.91 |
| 2-0 | 243.41 | 211 | 0.867 | -2.17 |
| 2-1 | 280.37 | 276 | 0.984 | -0.27 |
| 2-2 | 173.72 | 184 | 1.059 | 0.8 |
| 2-3 | 73.84 | 65 | 0.88 | -1.04 |
| 2-4 | 26.13 | 27 | 1.033 | 0.17 |
| 3-0 | 137.68 | 144 | 1.046 | 0.56 |
| 3-1 | 149.52 | 142 | 0.95 | -0.63 |
| 3-2 | 87.88 | 109 | 1.24 | 2.29 |
| 3-3 | 37.44 | 44 | 1.175 | 1.08 |
| 3-4 | 12.93 | 7 | 0.541 | -1.65 |
| 4-0 | 63.59 | 72 | 1.132 | 1.08 |
| 4-1 | 65.16 | 62 | 0.952 | -0.4 |
| 4-2 | 36.15 | 42 | 1.162 | 0.98 |
| 4-3 | 15.02 | 10 | 0.666 | -1.3 |
| 4-4 | 6.0 | 4 | 0.667 | -0.82 |
| other | 168.78 | 157 | 0.93 | -0.95 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 224.02 | 249 | 1.73 |
| 1 | 557.05 | 592 | 1.62 |
| 2 | 798.75 | 767 | -1.28 |
| 3 | 734.32 | 712 | -0.93 |
| 4 | 525.85 | 528 | 0.1 |
| 5 | 304.67 | 303 | -0.1 |
| 6+ | 264.34 | 258 | -0.41 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 609.48 | 654 | 1.99 |
| draw 2-2+ | 217.57 | 232 | 1.01 |
| home by 1 | 690.01 | 734 | 1.88 |
| home by 2 | 433.88 | 398 | -1.84 |
| home by 3 | 217.64 | 214 | -0.25 |
| home by 4+ | 151.98 | 156 | 0.33 |
| away by 1 | 573.86 | 542 | -1.46 |
| away by 2 | 305.36 | 286 | -1.16 |
| away by 3 | 131.42 | 121 | -0.93 |
| away by 4+ | 77.81 | 72 | -0.67 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 248 | 0.2783 | 0.2097 | -2.41 |
| 0.3–0.4 | 2128 | 0.349 | 0.3299 | -1.85 |
| 0.4–0.5 | 688 | 0.4389 | 0.423 | -0.84 |
| 0.5–1.0 | 345 | 0.5929 | 0.5855 | -0.28 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1227 expected, 0.1264 observed
* top 3: 0.3229 expected, 0.3338 observed
* top 5: 0.4843 expected, 0.4955 observed
* top 7: 0.6128 expected, 0.614 observed
* top 10: 0.7529 expected, 0.7688 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 1989 | 3.00113 | 0.19827 | 0.4992 / 0.5036 | 0.07421 / 0.07269 | 207980 |
| v47_calibrated | 1989 | 3.00238 | 0.19837 | 0.4992 / 0.4956 | 0.07446 / 0.06959 | 207980 |
| v49_smoothed_v51_base | 1989 | 2.93666 | 0.19846 | 0.4937 / 0.4859 | 0.07332 / 0.06596 | 207980 |
| dixon_coles | 1989 | 2.93393 | 0.1986 | 0.4887 / 0.4771 | 0.07169 / 0.06274 | 207980 |
| bivariate_poisson | 1989 | 2.93581 | 0.19835 | 0.4912 / 0.4846 | 0.07088 / 0.06408 | 207980 |
| neg_binomial_dc | 1989 | 2.93379 | 0.19852 | 0.4897 / 0.4767 | 0.07276 / 0.06342 | 207980 |
| cell_recalibration | 1989 | 2.94094 | 0.19859 | 0.4877 / 0.496 | 0.06877 / 0.06781 | 207980 |
| cell_recalibration_by_total_ml | 1989 | 2.9416 | 0.19869 | 0.4882 / 0.496 | 0.06872 / 0.0697 | 207980 |
| league_total_hierarchical | 1989 | 2.94129 | 0.19849 | 0.4897 / 0.5022 | 0.073 / 0.07043 | 207980 |
| subset_v51_base | 1744 | 2.93185 | 0.19812 | 0.5029 / 0.4859 | 0.07415 / 0.0661 | 194603 |
| v51_pooled_bugfix | 1744 | 2.93077 | 0.19793 | 0.5029 / 0.486 | 0.07451 / 0.06613 | 194603 |
| history_poisson_only | 857 | 3.00034 | 0.20759 | 0.4597 / 0.4932 | 0.06628 / 0.06782 | 37432 |
| elo_only | 857 | 3.00954 | 0.2135 | 0.4574 / 0.4659 | 0.05976 / 0.06004 | 37432 |
| venue_only | 855 | 3.01038 | 0.20757 | 0.4667 / 0.5012 | 0.06795 / 0.07098 | 37144 |
| form_only | 857 | 3.05674 | 0.21653 | 0.4446 / 0.5018 | 0.05923 / 0.07248 | 37432 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0578 (-0.1162 to -0.0129), 13 days; Bet 1 +0.16 (+0.05 to +0.28), 13 days
* v47_calibrated: log loss -0.0589 (-0.1180 to -0.0141), 13 days; Bet 1 +0.17 (+0.04 to +0.31), 13 days
* dixon_coles: log loss +0.0020 (-0.0017 to +0.0055), 13 days; Bet 1 -0.11 (-0.29 to +0.03), 13 days
* bivariate_poisson: log loss -0.0011 (-0.0062 to +0.0041), 13 days; Bet 1 -0.23 (-0.53 to +0.06), 13 days
* neg_binomial_dc: log loss +0.0020 (-0.0017 to +0.0059), 13 days; Bet 1 -0.09 (-0.36 to +0.17), 13 days
* cell_recalibration: log loss -0.0060 (-0.0124 to -0.0013), 13 days; Bet 1 -0.34 (-0.64 to -0.04), 13 days
* cell_recalibration_by_total_ml: log loss -0.0065 (-0.0120 to -0.0018), 13 days; Bet 1 -0.27 (-0.74 to +0.14), 13 days
* league_total_hierarchical: log loss -0.0075 (-0.0161 to +0.0007), 13 days; Bet 1 +0.01 (-0.45 to +0.49), 13 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0015 (-0.0064 to +0.0032), 13 days; Bet 1 +0.41 (-0.10 to +0.98), 13 days
* history_poisson_only (games with V51 evidence only): log loss -0.0619 (-0.0962 to -0.0271), 13 days; Bet 1 -1.59 (-4.13 to +0.95), 6 days
* elo_only (games with V51 evidence only): log loss -0.0761 (-0.1192 to -0.0377), 13 days; Bet 1 -2.37 (-5.42 to -0.29), 6 days
* venue_only (games with V51 evidence only): log loss -0.0716 (-0.1016 to -0.0405), 13 days; Bet 1 -1.99 (-4.94 to +0.40), 6 days
* form_only (games with V51 evidence only): log loss -0.1245 (-0.1622 to -0.0884), 13 days; Bet 1 -2.91 (-6.46 to -0.45), 6 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 884 | 2.98773 | 0.19644 | 0.4977 / 0.5009 | 0.07484 / 0.06869 | 69184 |
| v47_calibrated | 884 | 2.98868 | 0.19647 | 0.4977 / 0.4939 | 0.07474 / 0.06651 | 69184 |
| v49_smoothed_v51_base | 884 | 2.90412 | 0.1966 | 0.4932 / 0.487 | 0.07408 / 0.06383 | 69184 |
| dixon_coles | 884 | 2.90248 | 0.19675 | 0.4932 / 0.4805 | 0.07458 / 0.06132 | 69184 |
| bivariate_poisson | 884 | 2.90732 | 0.19638 | 0.4955 / 0.4875 | 0.07143 / 0.06243 | 69184 |
| neg_binomial_dc | 884 | 2.90335 | 0.19679 | 0.4977 / 0.4779 | 0.0746 / 0.06018 | 69184 |
| cell_recalibration | 884 | 2.90482 | 0.19626 | 0.4943 / 0.4951 | 0.07226 / 0.06805 | 69184 |
| cell_recalibration_by_total_ml | 884 | 2.90949 | 0.19643 | 0.4966 / 0.4959 | 0.07091 / 0.07012 | 69184 |
| league_total_hierarchical | 884 | 2.91943 | 0.19658 | 0.4943 / 0.4991 | 0.0661 / 0.06741 | 69184 |
| subset_v51_base | 878 | 2.90566 | 0.19693 | 0.4932 / 0.4872 | 0.07392 / 0.06383 | 68965 |
| v51_pooled_bugfix | 878 | 2.90504 | 0.19705 | 0.4943 / 0.4943 | 0.07424 / 0.06623 | 68965 |
| history_poisson_only | 799 | 2.97107 | 0.20735 | 0.4643 / 0.4959 | 0.06678 / 0.0663 | 63616 |
| elo_only | 799 | 2.96909 | 0.20858 | 0.4656 / 0.4782 | 0.06417 / 0.06174 | 63616 |
| venue_only | 797 | 2.9974 | 0.20818 | 0.4705 / 0.5059 | 0.05909 / 0.07064 | 63343 |
| form_only | 799 | 3.02668 | 0.21368 | 0.4481 / 0.5029 | 0.06033 / 0.06922 | 63616 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0783 (-0.1546 to -0.0141), 7 days; Bet 1 -0.05 (-0.19 to +0.07), 7 days
* v47_calibrated: log loss -0.0784 (-0.1544 to -0.0151), 7 days; Bet 1 -0.06 (-0.25 to +0.10), 7 days
* dixon_coles: log loss +0.0025 (-0.0008 to +0.0060), 7 days; Bet 1 +0.03 (-0.08 to +0.12), 7 days
* bivariate_poisson: log loss -0.0023 (-0.0088 to +0.0037), 7 days; Bet 1 -0.00 (-0.20 to +0.21), 7 days
* neg_binomial_dc: log loss +0.0028 (-0.0006 to +0.0062), 7 days; Bet 1 +0.02 (-0.16 to +0.18), 7 days
* cell_recalibration: log loss -0.0001 (-0.0094 to +0.0094), 7 days; Bet 1 +0.04 (-0.39 to +0.56), 7 days
* cell_recalibration_by_total_ml: log loss -0.0049 (-0.0133 to +0.0035), 7 days; Bet 1 -0.47 (-1.13 to +0.15), 7 days
* league_total_hierarchical: log loss -0.0141 (-0.0252 to -0.0024), 7 days; Bet 1 -0.47 (-0.95 to -0.01), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0005 (-0.0076 to +0.0051), 7 days; Bet 1 -0.00 (-0.21 to +0.21), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0644 (-0.1282 to -0.0163), 7 days; Bet 1 -1.26 (-1.26 to -1.26), 1 days
* elo_only (games with V51 evidence only): log loss -0.0667 (-0.1360 to -0.0134), 7 days; Bet 1 +1.33 (+1.33 to +1.33), 1 days
* venue_only (games with V51 evidence only): log loss -0.0922 (-0.1612 to -0.0415), 7 days; Bet 1 -0.28 (-0.28 to -0.28), 1 days
* form_only (games with V51 evidence only): log loss -0.1483 (-0.2337 to -0.0743), 7 days; Bet 1 -3.07 (-3.07 to -3.07), 1 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2873 | 2.99701 | 0.19771 | 0.4988 / 0.5028 | 0.07437 / 0.07169 | 277164 |
| v47_calibrated | 2873 | 2.99816 | 0.19778 | 0.4988 / 0.4951 | 0.07453 / 0.06882 | 277164 |
| v49_smoothed_v51_base | 2873 | 2.92665 | 0.19789 | 0.4936 / 0.4862 | 0.07351 / 0.06543 | 277164 |
| dixon_coles | 2873 | 2.92426 | 0.19803 | 0.4901 / 0.4781 | 0.07241 / 0.06239 | 277164 |
| bivariate_poisson | 2873 | 2.92704 | 0.19774 | 0.4925 / 0.4855 | 0.07102 / 0.06367 | 277164 |
| neg_binomial_dc | 2873 | 2.92443 | 0.19799 | 0.4922 / 0.4771 | 0.07322 / 0.06261 | 277164 |
| cell_recalibration | 2873 | 2.92983 | 0.19787 | 0.4897 / 0.4957 | 0.06964 / 0.06787 | 277164 |
| cell_recalibration_by_total_ml | 2873 | 2.93172 | 0.198 | 0.4908 / 0.496 | 0.06927 / 0.06981 | 277164 |
| league_total_hierarchical | 2873 | 2.93456 | 0.1979 | 0.4911 / 0.5012 | 0.07128 / 0.06967 | 277164 |
| subset_v51_base | 2622 | 2.92308 | 0.19772 | 0.4996 / 0.4863 | 0.07409 / 0.06551 | 263568 |
| v51_pooled_bugfix | 2622 | 2.92216 | 0.19764 | 0.5 / 0.4888 | 0.07444 / 0.06615 | 263568 |
| history_poisson_only | 1656 | 2.98622 | 0.20748 | 0.462 / 0.4945 | 0.06659 / 0.06686 | 101048 |
| elo_only | 1656 | 2.99002 | 0.21113 | 0.4614 / 0.4719 | 0.06253 / 0.06111 | 101048 |
| venue_only | 1652 | 3.00412 | 0.20787 | 0.4685 / 0.5035 | 0.06237 / 0.07076 | 100487 |
| form_only | 1656 | 3.04224 | 0.21516 | 0.4463 / 0.5023 | 0.05992 / 0.07043 | 101048 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0650 (-0.1092 to -0.0259), 20 days; Bet 1 +0.08 (-0.01 to +0.19), 20 days
* v47_calibrated: log loss -0.0657 (-0.1098 to -0.0266), 20 days; Bet 1 +0.09 (-0.03 to +0.21), 20 days
* dixon_coles: log loss +0.0022 (-0.0006 to +0.0047), 20 days; Bet 1 -0.07 (-0.19 to +0.04), 20 days
* bivariate_poisson: log loss -0.0015 (-0.0056 to +0.0024), 20 days; Bet 1 -0.15 (-0.37 to +0.05), 20 days
* neg_binomial_dc: log loss +0.0023 (-0.0005 to +0.0050), 20 days; Bet 1 -0.05 (-0.24 to +0.13), 20 days
* cell_recalibration: log loss -0.0039 (-0.0093 to +0.0009), 20 days; Bet 1 -0.21 (-0.48 to +0.07), 20 days
* cell_recalibration_by_total_ml: log loss -0.0060 (-0.0107 to -0.0016), 20 days; Bet 1 -0.34 (-0.72 to +0.02), 20 days
* league_total_hierarchical: log loss -0.0098 (-0.0168 to -0.0030), 20 days; Bet 1 -0.16 (-0.50 to +0.21), 20 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0011 (-0.0051 to +0.0024), 20 days; Bet 1 +0.27 (-0.06 to +0.66), 20 days
* history_poisson_only (games with V51 evidence only): log loss -0.0628 (-0.0941 to -0.0348), 20 days; Bet 1 -1.54 (-3.88 to +0.94), 7 days
* elo_only (games with V51 evidence only): log loss -0.0728 (-0.1077 to -0.0422), 20 days; Bet 1 -1.84 (-4.64 to +0.17), 7 days
* venue_only (games with V51 evidence only): log loss -0.0788 (-0.1097 to -0.0511), 20 days; Bet 1 -1.75 (-4.37 to +0.30), 7 days
* form_only (games with V51 evidence only): log loss -0.1328 (-0.1722 to -0.0976), 20 days; Bet 1 -2.93 (-6.04 to -0.74), 7 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 41951 | 2872 | 0.06846 | 0.06384 | +0.00 (+0.00 to +0.00), 21 days |
| calibrated_ranking (V47 grid) | development | 41951 | 2886 | 0.06879 | 0.06374 | -0.04 (-0.20 to +0.11), 21 days |
| uncertainty_adjusted | development | 41951 | 2860 | 0.06817 | 0.06339 | -0.04 (-0.29 to +0.23), 21 days |
| diversified (cap 2) | development | 41951 | 2721 | 0.06486 | 0.0598 | -0.52 (-1.09 to -0.01), 21 days |
| diversified (cap 3) | development | 41951 | 2852 | 0.06798 | 0.06343 | -0.14 (-0.38 to +0.08), 21 days |
| winning_margin_first | development | 41951 | 2788 | 0.06646 | 0.06147 | -0.23 (-0.59 to +0.14), 21 days |
| model_consensus | development | 41951 | 2850 | 0.06794 | 0.06366 | -0.11 (-0.31 to +0.07), 21 days |
| robust_max_min | development | 41951 | 2831 | 0.06748 | 0.06288 | -0.09 (-0.41 to +0.24), 21 days |
| top5_joint (live) | final | 14592 | 946 | 0.06483 | 0.06603 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 14592 | 931 | 0.0638 | 0.06596 | -0.11 (-0.27 to +0.04), 7 days |
| uncertainty_adjusted | final | 14592 | 918 | 0.06291 | 0.06563 | -0.11 (-0.43 to +0.24), 7 days |
| diversified (cap 2) | final | 14592 | 861 | 0.059 | 0.06194 | -0.56 (-0.86 to -0.26), 7 days |
| diversified (cap 3) | final | 14592 | 943 | 0.06462 | 0.06565 | +0.04 (-0.24 to +0.34), 7 days |
| winning_margin_first | final | 14592 | 934 | 0.06401 | 0.0636 | -0.06 (-0.66 to +0.47), 7 days |
| model_consensus | final | 14592 | 927 | 0.06353 | 0.06586 | -0.08 (-0.29 to +0.13), 7 days |
| robust_max_min | final | 14592 | 910 | 0.06236 | 0.06512 | -0.15 (-0.54 to +0.28), 7 days |
| top5_joint (live) | all | 56543 | 3818 | 0.06752 | 0.06441 | +0.00 (+0.00 to +0.00), 28 days |
| calibrated_ranking (V47 grid) | all | 56543 | 3817 | 0.06751 | 0.06431 | -0.06 (-0.19 to +0.07), 28 days |
| uncertainty_adjusted | all | 56543 | 3778 | 0.06682 | 0.06397 | -0.05 (-0.28 to +0.16), 28 days |
| diversified (cap 2) | all | 56543 | 3582 | 0.06335 | 0.06035 | -0.53 (-0.95 to -0.13), 28 days |
| diversified (cap 3) | all | 56543 | 3795 | 0.06712 | 0.064 | -0.10 (-0.31 to +0.09), 28 days |
| winning_margin_first | all | 56543 | 3722 | 0.06583 | 0.06202 | -0.19 (-0.50 to +0.13), 28 days |
| model_consensus | all | 56543 | 3777 | 0.0668 | 0.06423 | -0.10 (-0.27 to +0.04), 28 days |
| robust_max_min | all | 56543 | 3741 | 0.06616 | 0.06345 | -0.10 (-0.38 to +0.17), 28 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 22 | 6 | 1 / 1.563 | 4 / 2.814 | 0.071 | +0.000 (+0.000 to +0.000), 22 days |
| big_v49_rule | final | 6 | 1 | 0 / 0.433 | 0 / 0.781 | 0.0722 | +0.000 (+0.000 to +0.000), 6 days |
| big_no_20_rule | all | 22 | 6 | 0 / 1.598 | 4 / 2.876 | 0.0726 | -0.045 (-0.136 to +0.000), 22 days |
| big_no_20_rule | final | 6 | 1 | 0 / 0.45 | 0 / 0.803 | 0.0749 | +0.000 (+0.000 to +0.000), 6 days |
| world_v49_rule | all | 28 | 0 | 4 / 3.209 | 9 / 5.749 | 0.1146 | +0.091 (-0.091 to +0.273), 22 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.89 | 2 / 1.56 | 0.1272 | +0.000 (+0.000 to +0.000), 6 days |
| world_no_20_rule | all | 28 | 0 | 1 / 3.232 | 6 / 5.781 | 0.1154 | +0.000 (-0.136 to +0.136), 22 days |
| world_no_20_rule | final | 7 | 0 | 0 / 0.89 | 2 / 1.56 | 0.1272 | +0.000 (+0.000 to +0.000), 6 days |
| world_8_books | all | 27 | 1 | 2 / 2.513 | 4 / 4.51 | 0.0931 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 7 | 0 | 1 / 0.701 | 2 / 1.24 | 0.1002 | +0.167 (+0.000 to +0.500), 6 days |
| world_reliability | all | 28 | 0 | 5 / 3.161 | 9 / 5.662 | 0.1129 | +0.136 (-0.045 to +0.318), 22 days |
| world_reliability | final | 7 | 0 | 0 / 0.876 | 2 / 1.549 | 0.1251 | +0.000 (+0.000 to +0.000), 6 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 28 | 0.14286 | 0.1146 | +2.83 (-8.24 to +17.10), 28 days |
| ranks 2-10 | 252 | 0.15079 | 0.10541 | +4.54 (-1.23 to +10.86), 28 days |
| ranks 11-100 | 2486 | 0.10459 | 0.09099 | +1.30 (-0.99 to +3.57), 28 days |
| rank 101+ | 239201 | 0.07492 | 0.06467 | +0.90 (-0.14 to +2.10), 27 days |

