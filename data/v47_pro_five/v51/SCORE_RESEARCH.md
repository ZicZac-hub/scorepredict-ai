# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 4455 (2026-11-19 to 2026-12-29). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

4455 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 305.72 | 319 | 1.043 | 0.79 |
| 0-1 | 336.97 | 342 | 1.015 | 0.29 |
| 0-2 | 224.13 | 204 | 0.91 | -1.39 |
| 0-3 | 107.22 | 112 | 1.045 | 0.47 |
| 0-4 | 43.11 | 43 | 0.998 | -0.02 |
| 1-0 | 408.27 | 432 | 1.058 | 1.24 |
| 1-1 | 509.96 | 517 | 1.014 | 0.33 |
| 1-2 | 304.53 | 272 | 0.893 | -1.94 |
| 1-3 | 136.23 | 131 | 0.962 | -0.46 |
| 1-4 | 50.89 | 49 | 0.963 | -0.27 |
| 2-0 | 319.79 | 294 | 0.919 | -1.51 |
| 2-1 | 364.23 | 366 | 1.005 | 0.1 |
| 2-2 | 222.96 | 250 | 1.121 | 1.86 |
| 2-3 | 93.99 | 95 | 1.011 | 0.11 |
| 2-4 | 33.12 | 33 | 0.996 | -0.02 |
| 3-0 | 178.28 | 182 | 1.021 | 0.29 |
| 3-1 | 191.5 | 169 | 0.882 | -1.67 |
| 3-2 | 111.56 | 139 | 1.246 | 2.64 |
| 3-3 | 47.37 | 55 | 1.161 | 1.12 |
| 3-4 | 16.23 | 13 | 0.801 | -0.8 |
| 4-0 | 81.58 | 87 | 1.066 | 0.61 |
| 4-1 | 82.81 | 76 | 0.918 | -0.76 |
| 4-2 | 45.7 | 50 | 1.094 | 0.64 |
| 4-3 | 18.87 | 13 | 0.689 | -1.35 |
| 4-4 | 7.42 | 7 | 0.943 | -0.15 |
| other | 212.56 | 205 | 0.964 | -0.54 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 305.72 | 319 | 0.79 |
| 1 | 745.24 | 774 | 1.15 |
| 2 | 1053.88 | 1015 | -1.37 |
| 3 | 954.25 | 932 | -0.81 |
| 4 | 675.38 | 680 | 0.19 |
| 5 | 388.35 | 407 | 0.99 |
| 6+ | 332.17 | 328 | -0.24 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 815.68 | 836 | 0.79 |
| draw 2-2+ | 278.17 | 312 | 2.09 |
| home by 1 | 904.53 | 952 | 1.77 |
| home by 2 | 562.94 | 515 | -2.16 |
| home by 3 | 279.58 | 270 | -0.59 |
| home by 4+ | 193.34 | 190 | -0.25 |
| away by 1 | 753.11 | 725 | -1.12 |
| away by 2 | 397.82 | 374 | -1.25 |
| away by 3 | 170.11 | 171 | 0.07 |
| away by 4+ | 99.72 | 110 | 1.04 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 542 | 0.2733 | 0.214 | -3.1 |
| 0.3–0.4 | 2590 | 0.3496 | 0.3429 | -0.72 |
| 0.4–0.5 | 886 | 0.4388 | 0.4187 | -1.2 |
| 0.5–1.0 | 437 | 0.5975 | 0.5835 | -0.61 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1251 expected, 0.1239 observed
* top 3: 0.3292 expected, 0.3302 observed
* top 5: 0.4924 expected, 0.4918 observed
* top 7: 0.621 expected, 0.6153 observed
* top 10: 0.7595 expected, 0.7661 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3359 | 3.02739 | 0.20056 | 0.4841 / 0.5001 | 0.06716 / 0.06995 | 270969 |
| v47_calibrated | 3359 | 3.02739 | 0.20056 | 0.4841 / 0.5001 | 0.06716 / 0.06995 | 270969 |
| v49_smoothed_v51_base | 3359 | 2.94349 | 0.20061 | 0.4811 / 0.4916 | 0.06678 / 0.06644 | 270969 |
| dixon_coles | 3359 | 2.94128 | 0.20069 | 0.4811 / 0.4835 | 0.06606 / 0.06319 | 270969 |
| bivariate_poisson | 3359 | 2.94369 | 0.20045 | 0.479 / 0.4912 | 0.06456 / 0.06453 | 270969 |
| neg_binomial_dc | 3359 | 2.94146 | 0.20068 | 0.479 / 0.4829 | 0.06636 / 0.06347 | 270969 |
| cell_recalibration | 3359 | 2.94587 | 0.20068 | 0.4793 / 0.4964 | 0.06358 / 0.0677 | 270969 |
| cell_recalibration_by_total_ml | 3359 | 2.94698 | 0.20076 | 0.4823 / 0.4959 | 0.06311 / 0.069 | 270969 |
| league_total_hierarchical | 3359 | 2.9526 | 0.20065 | 0.482 / 0.5018 | 0.06454 / 0.06921 | 270969 |
| subset_v51_base | 2391 | 2.95006 | 0.20179 | 0.4785 / 0.4888 | 0.06268 / 0.06484 | 158254 |
| v51_pooled_bugfix | 2391 | 2.95015 | 0.2018 | 0.4806 / 0.489 | 0.06279 / 0.0646 | 158254 |
| history_poisson_only | 2320 | 2.99948 | 0.21035 | 0.4517 / 0.4932 | 0.05576 / 0.06526 | 154135 |
| elo_only | 2320 | 3.00195 | 0.21363 | 0.4543 / 0.4796 | 0.05419 / 0.06249 | 154135 |
| venue_only | 2318 | 3.03064 | 0.21223 | 0.4633 / 0.5058 | 0.05312 / 0.06999 | 153813 |
| form_only | 2320 | 3.07005 | 0.21812 | 0.4414 / 0.5042 | 0.04954 / 0.06944 | 154135 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0762 (-0.1192 to -0.0383), 26 days; Bet 1 +0.14 (+0.02 to +0.27), 26 days
* v47_calibrated: log loss -0.0762 (-0.1192 to -0.0383), 26 days; Bet 1 +0.14 (+0.02 to +0.27), 26 days
* dixon_coles: log loss +0.0018 (-0.0008 to +0.0043), 26 days; Bet 1 -0.01 (-0.14 to +0.11), 26 days
* bivariate_poisson: log loss -0.0015 (-0.0056 to +0.0026), 26 days; Bet 1 -0.17 (-0.34 to -0.01), 26 days
* neg_binomial_dc: log loss +0.0019 (-0.0007 to +0.0043), 26 days; Bet 1 -0.04 (-0.23 to +0.12), 26 days
* cell_recalibration: log loss -0.0017 (-0.0057 to +0.0021), 26 days; Bet 1 +0.02 (-0.26 to +0.32), 26 days
* cell_recalibration_by_total_ml: log loss -0.0034 (-0.0069 to -0.0001), 26 days; Bet 1 -0.11 (-0.40 to +0.15), 26 days
* league_total_hierarchical: log loss -0.0110 (-0.0195 to -0.0029), 26 days; Bet 1 -0.00 (-0.31 to +0.33), 26 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0016 (-0.0048 to +0.0012), 26 days; Bet 1 +0.13 (-0.06 to +0.35), 26 days
* history_poisson_only (games with V51 evidence only): log loss -0.0681 (-0.0990 to -0.0392), 26 days; Bet 1 +0.73 (-0.25 to +1.84), 14 days
* elo_only (games with V51 evidence only): log loss -0.0692 (-0.1022 to -0.0398), 26 days; Bet 1 +0.55 (-0.55 to +1.74), 14 days
* venue_only (games with V51 evidence only): log loss -0.0969 (-0.1335 to -0.0654), 26 days; Bet 1 +0.41 (-0.64 to +1.56), 13 days
* form_only (games with V51 evidence only): log loss -0.1521 (-0.1950 to -0.1129), 26 days; Bet 1 -0.48 (-1.49 to +0.81), 14 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 562 | 2.96534 | 0.20346 | 0.5374 / 0.5189 | 0.06445 / 0.07346 | 29293 |
| v47_calibrated | 562 | 2.96534 | 0.20346 | 0.5374 / 0.5189 | 0.06445 / 0.07346 | 29293 |
| v49_smoothed_v51_base | 562 | 2.85547 | 0.20344 | 0.5427 / 0.5114 | 0.06674 / 0.07037 | 29293 |
| dixon_coles | 562 | 2.85207 | 0.20344 | 0.5374 / 0.5044 | 0.06783 / 0.06748 | 29293 |
| bivariate_poisson | 562 | 2.85756 | 0.20342 | 0.5338 / 0.5108 | 0.06227 / 0.06906 | 29293 |
| neg_binomial_dc | 562 | 2.85294 | 0.20349 | 0.5356 / 0.5045 | 0.06834 / 0.06784 | 29293 |
| cell_recalibration | 562 | 2.86059 | 0.20367 | 0.532 / 0.5124 | 0.06118 / 0.07185 | 29293 |
| cell_recalibration_by_total_ml | 562 | 2.86617 | 0.20381 | 0.5214 / 0.512 | 0.05756 / 0.0727 | 29293 |
| league_total_hierarchical | 562 | 2.86229 | 0.20371 | 0.5338 / 0.5119 | 0.06541 / 0.07111 | 29293 |
| subset_v51_base | 554 | 2.85246 | 0.20323 | 0.5451 / 0.5112 | 0.06689 / 0.07037 | 29226 |
| v51_pooled_bugfix | 554 | 2.85416 | 0.20384 | 0.5307 / 0.5107 | 0.06539 / 0.07025 | 29226 |
| history_poisson_only | 553 | 2.8841 | 0.21048 | 0.4901 / 0.5075 | 0.06784 / 0.06886 | 29155 |
| elo_only | 553 | 2.903 | 0.21782 | 0.5045 / 0.5039 | 0.06133 / 0.06833 | 29155 |
| venue_only | 553 | 2.90416 | 0.20995 | 0.4973 / 0.5197 | 0.06791 / 0.07392 | 29155 |
| form_only | 553 | 2.93049 | 0.21353 | 0.4792 / 0.5144 | 0.05738 / 0.07333 | 29155 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0908 (-0.1837 to -0.0119), 7 days; Bet 1 -0.01 (-0.39 to +0.52), 7 days
* v47_calibrated: log loss -0.0908 (-0.1837 to -0.0119), 7 days; Bet 1 -0.01 (-0.39 to +0.52), 7 days
* dixon_coles: log loss +0.0017 (-0.0032 to +0.0065), 7 days; Bet 1 +0.08 (+0.02 to +0.16), 7 days
* bivariate_poisson: log loss -0.0010 (-0.0069 to +0.0049), 7 days; Bet 1 -0.47 (-0.76 to -0.15), 7 days
* neg_binomial_dc: log loss +0.0003 (-0.0060 to +0.0058), 7 days; Bet 1 +0.24 (-0.10 to +0.60), 7 days
* cell_recalibration: log loss -0.0019 (-0.0080 to +0.0054), 7 days; Bet 1 -0.43 (-1.00 to +0.13), 7 days
* cell_recalibration_by_total_ml: log loss -0.0101 (-0.0115 to -0.0088), 7 days; Bet 1 -1.08 (-1.64 to -0.56), 7 days
* league_total_hierarchical: log loss -0.0079 (-0.0160 to +0.0034), 7 days; Bet 1 -0.43 (-1.10 to +0.19), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0000 (-0.0034 to +0.0030), 7 days; Bet 1 -0.07 (-0.27 to +0.11), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0171 (-0.0476 to +0.0219), 7 days; Bet 1 -0.12 (-1.86 to +1.88), 6 days
* elo_only (games with V51 evidence only): log loss -0.0377 (-0.0714 to +0.0062), 7 days; Bet 1 -1.01 (-2.93 to +0.72), 6 days
* venue_only (games with V51 evidence only): log loss -0.0458 (-0.0943 to +0.0081), 7 days; Bet 1 -0.78 (-3.22 to +1.48), 6 days
* form_only (games with V51 evidence only): log loss -0.0665 (-0.0962 to -0.0342), 7 days; Bet 1 -0.65 (-2.12 to +0.79), 6 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3921 | 3.0185 | 0.20098 | 0.4917 / 0.5028 | 0.06689 / 0.07029 | 300262 |
| v47_calibrated | 3921 | 3.0185 | 0.20098 | 0.4917 / 0.5028 | 0.06689 / 0.07029 | 300262 |
| v49_smoothed_v51_base | 3921 | 2.93088 | 0.20101 | 0.4899 / 0.4944 | 0.06677 / 0.06682 | 300262 |
| dixon_coles | 3921 | 2.92849 | 0.20108 | 0.4892 / 0.4865 | 0.06623 / 0.06361 | 300262 |
| bivariate_poisson | 3921 | 2.93135 | 0.20088 | 0.4869 / 0.494 | 0.06433 / 0.06497 | 300262 |
| neg_binomial_dc | 3921 | 2.92877 | 0.20108 | 0.4871 / 0.486 | 0.06656 / 0.0639 | 300262 |
| cell_recalibration | 3921 | 2.93364 | 0.20111 | 0.4869 / 0.4987 | 0.06334 / 0.0681 | 300262 |
| cell_recalibration_by_total_ml | 3921 | 2.9354 | 0.2012 | 0.4879 / 0.4982 | 0.06257 / 0.06936 | 300262 |
| league_total_hierarchical | 3921 | 2.93966 | 0.20109 | 0.4894 / 0.5033 | 0.06462 / 0.06939 | 300262 |
| subset_v51_base | 2945 | 2.9317 | 0.20206 | 0.491 / 0.4931 | 0.06334 / 0.06571 | 187480 |
| v51_pooled_bugfix | 2945 | 2.93209 | 0.20218 | 0.49 / 0.4931 | 0.06319 / 0.06548 | 187480 |
| history_poisson_only | 2873 | 2.97727 | 0.21038 | 0.4591 / 0.4959 | 0.05768 / 0.06583 | 183290 |
| elo_only | 2873 | 2.9829 | 0.21443 | 0.464 / 0.4843 | 0.05533 / 0.06341 | 183290 |
| venue_only | 2871 | 3.00627 | 0.21179 | 0.4699 / 0.5085 | 0.05548 / 0.07061 | 182968 |
| form_only | 2873 | 3.04319 | 0.21724 | 0.4487 / 0.5062 | 0.05079 / 0.07006 | 183290 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0793 (-0.1169 to -0.0448), 33 days; Bet 1 +0.11 (-0.03 to +0.26), 33 days
* v47_calibrated: log loss -0.0793 (-0.1169 to -0.0448), 33 days; Bet 1 +0.11 (-0.03 to +0.26), 33 days
* dixon_coles: log loss +0.0018 (-0.0006 to +0.0040), 33 days; Bet 1 +0.01 (-0.10 to +0.11), 33 days
* bivariate_poisson: log loss -0.0014 (-0.0048 to +0.0020), 33 days; Bet 1 -0.24 (-0.39 to -0.09), 33 days
* neg_binomial_dc: log loss +0.0015 (-0.0009 to +0.0039), 33 days; Bet 1 +0.02 (-0.15 to +0.17), 33 days
* cell_recalibration: log loss -0.0017 (-0.0053 to +0.0016), 33 days; Bet 1 -0.07 (-0.34 to +0.20), 33 days
* cell_recalibration_by_total_ml: log loss -0.0049 (-0.0077 to -0.0021), 33 days; Bet 1 -0.32 (-0.61 to -0.04), 33 days
* league_total_hierarchical: log loss -0.0103 (-0.0179 to -0.0038), 33 days; Bet 1 -0.09 (-0.39 to +0.21), 33 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0013 (-0.0039 to +0.0011), 33 days; Bet 1 +0.09 (-0.07 to +0.26), 33 days
* history_poisson_only (games with V51 evidence only): log loss -0.0573 (-0.0837 to -0.0332), 33 days; Bet 1 +0.48 (-0.43 to +1.42), 20 days
* elo_only (games with V51 evidence only): log loss -0.0625 (-0.0899 to -0.0371), 33 days; Bet 1 +0.08 (-0.90 to +1.09), 20 days
* venue_only (games with V51 evidence only): log loss -0.0861 (-0.1167 to -0.0586), 33 days; Bet 1 +0.03 (-1.06 to +1.09), 19 days
* form_only (games with V51 evidence only): log loss -0.1339 (-0.1709 to -0.1009), 33 days; Bet 1 -0.53 (-1.37 to +0.44), 20 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 63112 | 4152 | 0.06579 | 0.06579 | +0.00 (+0.00 to +0.00), 34 days |
| calibrated_ranking (V47 grid) | development | 63112 | 4186 | 0.06633 | 0.06572 | +0.01 (-0.14 to +0.15), 34 days |
| uncertainty_adjusted | development | 63112 | 4101 | 0.06498 | 0.06533 | -0.09 (-0.29 to +0.10), 34 days |
| diversified (cap 2) | development | 63112 | 3967 | 0.06286 | 0.06162 | -0.40 (-0.75 to -0.10), 34 days |
| diversified (cap 3) | development | 63112 | 4195 | 0.06647 | 0.06538 | +0.01 (-0.12 to +0.13), 34 days |
| winning_margin_first | development | 63112 | 4060 | 0.06433 | 0.06336 | -0.08 (-0.43 to +0.25), 34 days |
| model_consensus | development | 63112 | 4129 | 0.06542 | 0.0656 | -0.06 (-0.20 to +0.07), 34 days |
| robust_max_min | development | 63112 | 4031 | 0.06387 | 0.06479 | -0.15 (-0.41 to +0.11), 34 days |
| top5_joint (live) | final | 11436 | 942 | 0.08237 | 0.07493 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 11436 | 917 | 0.08019 | 0.07485 | -0.06 (-0.48 to +0.51), 7 days |
| uncertainty_adjusted | final | 11436 | 925 | 0.08088 | 0.07447 | -0.12 (-0.49 to +0.24), 7 days |
| diversified (cap 2) | final | 11436 | 885 | 0.07739 | 0.0703 | -0.79 (-1.43 to -0.11), 7 days |
| diversified (cap 3) | final | 11436 | 952 | 0.08325 | 0.07451 | -0.02 (-0.34 to +0.25), 7 days |
| winning_margin_first | final | 11436 | 893 | 0.07809 | 0.072 | -0.27 (-1.06 to +0.60), 7 days |
| model_consensus | final | 11436 | 929 | 0.08123 | 0.07473 | -0.04 (-0.32 to +0.24), 7 days |
| robust_max_min | final | 11436 | 917 | 0.08019 | 0.07394 | -0.19 (-0.46 to +0.13), 7 days |
| top5_joint (live) | all | 74548 | 5094 | 0.06833 | 0.0672 | +0.00 (+0.00 to +0.00), 41 days |
| calibrated_ranking (V47 grid) | all | 74548 | 5103 | 0.06845 | 0.06712 | -0.00 (-0.15 to +0.14), 41 days |
| uncertainty_adjusted | all | 74548 | 5026 | 0.06742 | 0.06673 | -0.09 (-0.26 to +0.08), 41 days |
| diversified (cap 2) | all | 74548 | 4852 | 0.06509 | 0.06295 | -0.47 (-0.78 to -0.19), 41 days |
| diversified (cap 3) | all | 74548 | 5147 | 0.06904 | 0.06678 | +0.01 (-0.12 to +0.12), 41 days |
| winning_margin_first | all | 74548 | 4953 | 0.06644 | 0.06469 | -0.11 (-0.45 to +0.20), 41 days |
| model_consensus | all | 74548 | 5058 | 0.06785 | 0.067 | -0.06 (-0.18 to +0.07), 41 days |
| robust_max_min | all | 74548 | 4948 | 0.06637 | 0.06619 | -0.15 (-0.37 to +0.06), 41 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 29 | 12 | 1 / 2.097 | 4 / 3.752 | 0.0723 | +0.000 (+0.000 to +0.000), 29 days |
| big_v49_rule | final | 2 | 5 | 0 / 0.137 | 0 / 0.248 | 0.0686 | +0.000 (+0.000 to +0.000), 2 days |
| big_no_20_rule | all | 29 | 12 | 0 / 2.17 | 4 / 3.882 | 0.0748 | -0.034 (-0.103 to +0.000), 29 days |
| big_no_20_rule | final | 2 | 5 | 0 / 0.138 | 0 / 0.251 | 0.0691 | +0.000 (+0.000 to +0.000), 2 days |
| world_v49_rule | all | 41 | 0 | 4 / 5.249 | 7 / 9.301 | 0.128 | +0.069 (-0.069 to +0.207), 29 days |
| world_v49_rule | final | 7 | 0 | 0 / 1.021 | 0 / 1.779 | 0.1459 | +0.000 (+0.000 to +0.000), 2 days |
| world_no_20_rule | all | 41 | 0 | 4 / 5.295 | 8 / 9.353 | 0.1292 | +0.069 (-0.069 to +0.207), 29 days |
| world_no_20_rule | final | 7 | 0 | 0 / 1.028 | 0 / 1.788 | 0.1468 | +0.000 (+0.000 to +0.000), 2 days |
| world_8_books | all | 35 | 6 | 4 / 3.562 | 9 / 6.334 | 0.1018 | +0.042 (-0.083 to +0.167), 24 days |
| world_8_books | final | 7 | 0 | 1 / 0.795 | 2 / 1.42 | 0.1136 | +0.000 (+0.000 to +0.000), 2 days |
| world_reliability | all | 41 | 0 | 3 / 5.108 | 8 / 9.09 | 0.1246 | +0.034 (-0.069 to +0.138), 29 days |
| world_reliability | final | 7 | 0 | 0 / 0.982 | 1 / 1.75 | 0.1402 | +0.000 (+0.000 to +0.000), 2 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 41 | 0.09756 | 0.12803 | -3.05 (-10.76 to +6.86), 41 days |
| ranks 2-10 | 369 | 0.11653 | 0.11748 | -0.09 (-4.24 to +4.27), 41 days |
| ranks 11-100 | 3656 | 0.09683 | 0.09957 | -0.29 (-2.18 to +1.70), 41 days |
| rank 101+ | 259049 | 0.0678 | 0.0658 | +0.73 (-0.19 to +1.68), 40 days |

