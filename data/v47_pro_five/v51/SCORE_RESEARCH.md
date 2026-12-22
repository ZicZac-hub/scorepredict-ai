# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3847 (2026-11-19 to 2026-12-21). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3847 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 253.03 | 272 | 1.075 | 1.24 |
| 0-1 | 283.79 | 290 | 1.022 | 0.39 |
| 0-2 | 191.7 | 174 | 0.908 | -1.32 |
| 0-3 | 92.55 | 93 | 1.005 | 0.05 |
| 0-4 | 37.26 | 37 | 0.993 | -0.04 |
| 1-0 | 343.56 | 375 | 1.092 | 1.79 |
| 1-1 | 435.6 | 441 | 1.012 | 0.28 |
| 1-2 | 264.53 | 232 | 0.877 | -2.08 |
| 1-3 | 119.59 | 116 | 0.97 | -0.34 |
| 1-4 | 44.82 | 41 | 0.915 | -0.58 |
| 2-0 | 273.93 | 250 | 0.913 | -1.51 |
| 2-1 | 316.8 | 317 | 1.001 | 0.01 |
| 2-2 | 196.5 | 222 | 1.13 | 1.87 |
| 2-3 | 83.63 | 79 | 0.945 | -0.51 |
| 2-4 | 29.6 | 30 | 1.013 | 0.07 |
| 3-0 | 154.96 | 157 | 1.013 | 0.17 |
| 3-1 | 168.84 | 148 | 0.877 | -1.65 |
| 3-2 | 99.43 | 128 | 1.287 | 2.91 |
| 3-3 | 42.55 | 51 | 1.199 | 1.3 |
| 3-4 | 14.65 | 10 | 0.682 | -1.22 |
| 4-0 | 71.68 | 79 | 1.102 | 0.88 |
| 4-1 | 73.69 | 68 | 0.923 | -0.67 |
| 4-2 | 41.03 | 45 | 1.097 | 0.62 |
| 4-3 | 17.04 | 12 | 0.704 | -1.22 |
| 4-4 | 6.77 | 5 | 0.738 | -0.68 |
| other | 189.46 | 175 | 0.924 | -1.1 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 253.03 | 272 | 1.23 |
| 1 | 627.35 | 665 | 1.64 |
| 2 | 901.23 | 865 | -1.38 |
| 3 | 828.83 | 799 | -1.17 |
| 4 | 593.87 | 602 | 0.36 |
| 5 | 344.68 | 355 | 0.58 |
| 6+ | 298.01 | 289 | -0.54 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 688.64 | 713 | 1.02 |
| draw 2-2+ | 246.21 | 278 | 2.09 |
| home by 1 | 778.29 | 834 | 2.24 |
| home by 2 | 489.21 | 444 | -2.19 |
| home by 3 | 245.34 | 234 | -0.75 |
| home by 4+ | 171.92 | 165 | -0.54 |
| away by 1 | 647.86 | 614 | -1.46 |
| away by 2 | 344.82 | 325 | -1.12 |
| away by 3 | 148.11 | 143 | -0.43 |
| away by 4+ | 86.59 | 97 | 1.13 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 271 | 0.2785 | 0.2066 | -2.64 |
| 0.3–0.4 | 2423 | 0.3489 | 0.3359 | -1.34 |
| 0.4–0.5 | 777 | 0.4385 | 0.4144 | -1.36 |
| 0.5–1.0 | 376 | 0.5969 | 0.5745 | -0.9 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1225 expected, 0.1227 observed
* top 3: 0.3221 expected, 0.3249 observed
* top 5: 0.4834 expected, 0.4835 observed
* top 7: 0.6119 expected, 0.6101 observed
* top 10: 0.7521 expected, 0.7627 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2337 | 3.01255 | 0.19863 | 0.4925 / 0.4986 | 0.07273 / 0.07056 | 190737 |
| v47_calibrated | 2337 | 3.01359 | 0.19868 | 0.4925 / 0.4916 | 0.07296 / 0.06798 | 190737 |
| v49_smoothed_v51_base | 2337 | 2.94239 | 0.19878 | 0.4865 / 0.483 | 0.07192 / 0.06471 | 190737 |
| dixon_coles | 2337 | 2.93965 | 0.19892 | 0.4852 / 0.4752 | 0.07097 / 0.06176 | 190737 |
| bivariate_poisson | 2337 | 2.94351 | 0.19864 | 0.4865 / 0.4825 | 0.06903 / 0.06297 | 190737 |
| neg_binomial_dc | 2337 | 2.93983 | 0.19892 | 0.4831 / 0.4741 | 0.07181 / 0.06192 | 190737 |
| cell_recalibration | 2337 | 2.94607 | 0.19881 | 0.4814 / 0.4925 | 0.0677 / 0.06671 | 190737 |
| cell_recalibration_by_total_ml | 2337 | 2.94794 | 0.19892 | 0.4857 / 0.4919 | 0.0677 / 0.06847 | 190737 |
| league_total_hierarchical | 2337 | 2.94843 | 0.19875 | 0.4869 / 0.4997 | 0.0687 / 0.06933 | 190737 |
| subset_v51_base | 1403 | 2.94836 | 0.1987 | 0.4911 / 0.479 | 0.07074 / 0.0627 | 78706 |
| v51_pooled_bugfix | 1403 | 2.94898 | 0.19862 | 0.4911 / 0.4804 | 0.07097 / 0.0628 | 78706 |
| history_poisson_only | 1332 | 3.00099 | 0.20872 | 0.4497 / 0.4913 | 0.06122 / 0.06568 | 74579 |
| elo_only | 1332 | 3.00789 | 0.21325 | 0.455 / 0.4688 | 0.05782 / 0.06048 | 74579 |
| venue_only | 1332 | 3.01786 | 0.20901 | 0.4602 / 0.5002 | 0.05589 / 0.06933 | 74579 |
| form_only | 1332 | 3.06647 | 0.21556 | 0.4392 / 0.5013 | 0.05762 / 0.06936 | 74579 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0712 (-0.1200 to -0.0267), 18 days; Bet 1 +0.14 (-0.01 to +0.28), 18 days
* v47_calibrated: log loss -0.0722 (-0.1207 to -0.0281), 18 days; Bet 1 +0.16 (+0.01 to +0.32), 18 days
* dixon_coles: log loss +0.0027 (-0.0010 to +0.0059), 18 days; Bet 1 -0.12 (-0.31 to +0.03), 18 days
* bivariate_poisson: log loss -0.0014 (-0.0062 to +0.0029), 18 days; Bet 1 -0.23 (-0.50 to -0.01), 18 days
* neg_binomial_dc: log loss +0.0028 (-0.0008 to +0.0061), 18 days; Bet 1 -0.16 (-0.42 to +0.09), 18 days
* cell_recalibration: log loss -0.0028 (-0.0090 to +0.0033), 18 days; Bet 1 -0.16 (-0.49 to +0.19), 18 days
* cell_recalibration_by_total_ml: log loss -0.0054 (-0.0104 to -0.0000), 18 days; Bet 1 -0.07 (-0.37 to +0.22), 18 days
* league_total_hierarchical: log loss -0.0072 (-0.0154 to +0.0008), 18 days; Bet 1 -0.09 (-0.50 to +0.32), 18 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0020 (-0.0064 to +0.0020), 18 days; Bet 1 +0.11 (-0.18 to +0.45), 18 days
* history_poisson_only (games with V51 evidence only): log loss -0.0723 (-0.1089 to -0.0371), 18 days; Bet 1 +1.42 (-0.25 to +3.58), 6 days
* elo_only (games with V51 evidence only): log loss -0.0814 (-0.1227 to -0.0422), 18 days; Bet 1 +0.03 (-1.53 to +2.26), 6 days
* venue_only (games with V51 evidence only): log loss -0.0888 (-0.1310 to -0.0509), 18 days; Bet 1 +0.47 (-1.00 to +2.16), 6 days
* form_only (games with V51 evidence only): log loss -0.1607 (-0.2112 to -0.1113), 18 days; Bet 1 -0.77 (-1.95 to +0.50), 6 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 976 | 3.06041 | 0.20548 | 0.4652 / 0.5035 | 0.05434 / 0.06856 | 79732 |
| v47_calibrated | 976 | 3.06235 | 0.2054 | 0.4652 / 0.4961 | 0.05433 / 0.06644 | 79732 |
| v49_smoothed_v51_base | 976 | 2.94323 | 0.20533 | 0.4641 / 0.4896 | 0.05526 / 0.06385 | 79732 |
| dixon_coles | 976 | 2.94127 | 0.20528 | 0.4662 / 0.4833 | 0.05527 / 0.06141 | 79732 |
| bivariate_poisson | 976 | 2.94081 | 0.20522 | 0.457 / 0.4906 | 0.05581 / 0.06239 | 79732 |
| neg_binomial_dc | 976 | 2.94155 | 0.20526 | 0.4641 / 0.4835 | 0.05463 / 0.06191 | 79732 |
| cell_recalibration | 976 | 2.94263 | 0.20555 | 0.4682 / 0.4946 | 0.05439 / 0.06671 | 79732 |
| cell_recalibration_by_total_ml | 976 | 2.94298 | 0.20539 | 0.4785 / 0.4948 | 0.05305 / 0.06798 | 79732 |
| league_total_hierarchical | 976 | 2.96052 | 0.20557 | 0.4652 / 0.4985 | 0.05446 / 0.06563 | 79732 |
| subset_v51_base | 946 | 2.94792 | 0.20652 | 0.4609 / 0.4886 | 0.05468 / 0.06371 | 78509 |
| v51_pooled_bugfix | 946 | 2.94763 | 0.20663 | 0.4672 / 0.493 | 0.05439 / 0.06673 | 78509 |
| history_poisson_only | 946 | 2.98714 | 0.21234 | 0.4651 / 0.5059 | 0.04982 / 0.06755 | 78509 |
| elo_only | 946 | 2.98864 | 0.21452 | 0.4567 / 0.4826 | 0.04979 / 0.06209 | 78509 |
| venue_only | 944 | 3.0168 | 0.21489 | 0.4619 / 0.5156 | 0.04982 / 0.07113 | 78188 |
| form_only | 946 | 3.04851 | 0.21946 | 0.4408 / 0.5062 | 0.04341 / 0.06883 | 78509 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0956 (-0.1809 to -0.0238), 7 days; Bet 1 -0.02 (-0.10 to +0.09), 7 days
* v47_calibrated: log loss -0.0973 (-0.1831 to -0.0244), 7 days; Bet 1 -0.04 (-0.17 to +0.09), 7 days
* dixon_coles: log loss -0.0000 (-0.0034 to +0.0030), 7 days; Bet 1 +0.14 (+0.03 to +0.24), 7 days
* bivariate_poisson: log loss -0.0027 (-0.0102 to +0.0049), 7 days; Bet 1 +0.23 (+0.07 to +0.41), 7 days
* neg_binomial_dc: log loss -0.0001 (-0.0038 to +0.0034), 7 days; Bet 1 +0.16 (-0.01 to +0.33), 7 days
* cell_recalibration: log loss +0.0007 (-0.0006 to +0.0020), 7 days; Bet 1 +0.28 (-0.13 to +0.73), 7 days
* cell_recalibration_by_total_ml: log loss -0.0007 (-0.0043 to +0.0015), 7 days; Bet 1 -0.39 (-1.24 to +0.19), 7 days
* league_total_hierarchical: log loss -0.0249 (-0.0459 to -0.0100), 7 days; Bet 1 -0.20 (-0.82 to +0.39), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0004 (-0.0034 to +0.0021), 7 days; Bet 1 +0.17 (+0.04 to +0.31), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0453 (-0.0939 to -0.0054), 7 days; Bet 1 +0.18 (-0.71 to +1.30), 7 days
* elo_only (games with V51 evidence only): log loss -0.0457 (-0.0951 to -0.0058), 7 days; Bet 1 +0.83 (-0.52 to +2.43), 7 days
* venue_only (games with V51 evidence only): log loss -0.0762 (-0.1325 to -0.0300), 7 days; Bet 1 +0.13 (-1.70 to +1.78), 6 days
* form_only (games with V51 evidence only): log loss -0.1089 (-0.1637 to -0.0640), 7 days; Bet 1 -0.08 (-1.84 to +2.16), 7 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3313 | 3.02665 | 0.20065 | 0.4845 / 0.5001 | 0.06731 / 0.06997 | 270469 |
| v47_calibrated | 3313 | 3.02795 | 0.20066 | 0.4845 / 0.493 | 0.06747 / 0.06753 | 270469 |
| v49_smoothed_v51_base | 3313 | 2.94264 | 0.20071 | 0.4799 / 0.485 | 0.06701 / 0.06446 | 270469 |
| dixon_coles | 3313 | 2.94013 | 0.2008 | 0.4796 / 0.4776 | 0.06634 / 0.06165 | 270469 |
| bivariate_poisson | 3313 | 2.94272 | 0.20058 | 0.4778 / 0.4849 | 0.06513 / 0.0628 | 270469 |
| neg_binomial_dc | 3313 | 2.94034 | 0.20078 | 0.4775 / 0.4769 | 0.06675 / 0.06192 | 270469 |
| cell_recalibration | 3313 | 2.94505 | 0.20079 | 0.4775 / 0.4931 | 0.06377 / 0.06671 | 270469 |
| cell_recalibration_by_total_ml | 3313 | 2.94648 | 0.20083 | 0.4835 / 0.4927 | 0.06338 / 0.06832 | 270469 |
| league_total_hierarchical | 3313 | 2.95199 | 0.20076 | 0.4805 / 0.4993 | 0.0645 / 0.06824 | 270469 |
| subset_v51_base | 2349 | 2.94818 | 0.20185 | 0.4789 / 0.4829 | 0.06272 / 0.06321 | 157215 |
| v51_pooled_bugfix | 2349 | 2.94844 | 0.20185 | 0.4815 / 0.4855 | 0.06269 / 0.06476 | 157215 |
| history_poisson_only | 2278 | 2.99524 | 0.21023 | 0.4561 / 0.4973 | 0.05537 / 0.06664 | 153088 |
| elo_only | 2278 | 2.9999 | 0.21378 | 0.4557 / 0.4745 | 0.0537 / 0.06131 | 153088 |
| venue_only | 2276 | 3.01742 | 0.21145 | 0.4609 / 0.5066 | 0.05278 / 0.07025 | 152767 |
| form_only | 2278 | 3.05901 | 0.21718 | 0.4399 / 0.5033 | 0.05033 / 0.06909 | 153088 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0780 (-0.1210 to -0.0403), 25 days; Bet 1 +0.09 (-0.02 to +0.20), 25 days
* v47_calibrated: log loss -0.0792 (-0.1224 to -0.0412), 25 days; Bet 1 +0.10 (-0.02 to +0.23), 25 days
* dixon_coles: log loss +0.0019 (-0.0008 to +0.0045), 25 days; Bet 1 -0.05 (-0.20 to +0.07), 25 days
* bivariate_poisson: log loss -0.0018 (-0.0058 to +0.0021), 25 days; Bet 1 -0.10 (-0.32 to +0.08), 25 days
* neg_binomial_dc: log loss +0.0020 (-0.0007 to +0.0047), 25 days; Bet 1 -0.07 (-0.28 to +0.12), 25 days
* cell_recalibration: log loss -0.0018 (-0.0063 to +0.0026), 25 days; Bet 1 -0.04 (-0.32 to +0.26), 25 days
* cell_recalibration_by_total_ml: log loss -0.0041 (-0.0080 to -0.0000), 25 days; Bet 1 -0.16 (-0.48 to +0.12), 25 days
* league_total_hierarchical: log loss -0.0121 (-0.0212 to -0.0043), 25 days; Bet 1 -0.12 (-0.48 to +0.22), 25 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0015 (-0.0049 to +0.0014), 25 days; Bet 1 +0.13 (-0.11 to +0.38), 25 days
* history_poisson_only (games with V51 evidence only): log loss -0.0648 (-0.0967 to -0.0365), 25 days; Bet 1 +0.75 (-0.24 to +1.96), 13 days
* elo_only (games with V51 evidence only): log loss -0.0714 (-0.1062 to -0.0411), 25 days; Bet 1 +0.46 (-0.72 to +1.74), 13 days
* venue_only (games with V51 evidence only): log loss -0.0853 (-0.1204 to -0.0548), 25 days; Bet 1 +0.30 (-0.88 to +1.55), 12 days
* form_only (games with V51 evidence only): log loss -0.1462 (-0.1902 to -0.1083), 25 days; Bet 1 -0.40 (-1.52 to +0.93), 13 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 50699 | 3389 | 0.06685 | 0.06346 | +0.00 (+0.00 to +0.00), 26 days |
| calibrated_ranking (V47 grid) | development | 50699 | 3417 | 0.0674 | 0.06338 | +0.02 (-0.15 to +0.17), 26 days |
| uncertainty_adjusted | development | 50699 | 3346 | 0.066 | 0.06303 | -0.08 (-0.33 to +0.16), 26 days |
| diversified (cap 2) | development | 50699 | 3170 | 0.06253 | 0.05944 | -0.54 (-1.00 to -0.16), 26 days |
| diversified (cap 3) | development | 50699 | 3396 | 0.06698 | 0.06305 | -0.07 (-0.25 to +0.08), 26 days |
| winning_margin_first | development | 50699 | 3227 | 0.06365 | 0.06115 | -0.32 (-0.68 to +0.03), 26 days |
| model_consensus | development | 50699 | 3345 | 0.06598 | 0.06329 | -0.13 (-0.32 to +0.03), 26 days |
| robust_max_min | development | 50699 | 3274 | 0.06458 | 0.06249 | -0.20 (-0.52 to +0.11), 26 days |
| top5_joint (live) | final | 11710 | 696 | 0.05944 | 0.0664 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 11710 | 689 | 0.05884 | 0.06635 | -0.06 (-0.19 to +0.05), 7 days |
| uncertainty_adjusted | final | 11710 | 695 | 0.05935 | 0.0661 | +0.02 (-0.27 to +0.37), 7 days |
| diversified (cap 2) | final | 11710 | 694 | 0.05927 | 0.06229 | +0.06 (-0.28 to +0.46), 7 days |
| diversified (cap 3) | final | 11710 | 707 | 0.06038 | 0.06606 | +0.09 (-0.11 to +0.29), 7 days |
| winning_margin_first | final | 11710 | 730 | 0.06234 | 0.06392 | +0.44 (-0.06 to +0.87), 7 days |
| model_consensus | final | 11710 | 696 | 0.05944 | 0.06626 | +0.07 (-0.09 to +0.21), 7 days |
| robust_max_min | final | 11710 | 700 | 0.05978 | 0.06567 | +0.08 (-0.36 to +0.55), 7 days |
| top5_joint (live) | all | 62409 | 4085 | 0.06546 | 0.06402 | +0.00 (+0.00 to +0.00), 33 days |
| calibrated_ranking (V47 grid) | all | 62409 | 4106 | 0.06579 | 0.06394 | -0.00 (-0.13 to +0.13), 33 days |
| uncertainty_adjusted | all | 62409 | 4041 | 0.06475 | 0.06361 | -0.06 (-0.26 to +0.14), 33 days |
| diversified (cap 2) | all | 62409 | 3864 | 0.06191 | 0.05998 | -0.41 (-0.79 to -0.10), 33 days |
| diversified (cap 3) | all | 62409 | 4103 | 0.06574 | 0.06361 | -0.04 (-0.18 to +0.10), 33 days |
| winning_margin_first | all | 62409 | 3957 | 0.0634 | 0.06167 | -0.16 (-0.47 to +0.16), 33 days |
| model_consensus | all | 62409 | 4041 | 0.06475 | 0.06385 | -0.09 (-0.24 to +0.04), 33 days |
| robust_max_min | all | 62409 | 3974 | 0.06368 | 0.06309 | -0.14 (-0.41 to +0.12), 33 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 26 | 7 | 1 / 1.837 | 4 / 3.303 | 0.0707 | +0.000 (+0.000 to +0.000), 26 days |
| big_v49_rule | final | 5 | 2 | 0 / 0.342 | 0 / 0.612 | 0.0685 | +0.000 (+0.000 to +0.000), 5 days |
| big_no_20_rule | all | 26 | 7 | 0 / 1.901 | 4 / 3.415 | 0.0731 | -0.038 (-0.115 to +0.000), 26 days |
| big_no_20_rule | final | 5 | 2 | 0 / 0.374 | 0 / 0.667 | 0.0747 | +0.000 (+0.000 to +0.000), 5 days |
| world_v49_rule | all | 33 | 0 | 4 / 3.688 | 9 / 6.615 | 0.1118 | +0.077 (-0.077 to +0.231), 26 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.858 | 2 / 1.534 | 0.1226 | +0.000 (+0.000 to +0.000), 5 days |
| world_no_20_rule | all | 33 | 0 | 4 / 3.716 | 8 / 6.653 | 0.1126 | +0.077 (-0.077 to +0.231), 26 days |
| world_no_20_rule | final | 7 | 0 | 1 / 0.871 | 2 / 1.544 | 0.1244 | +0.200 (+0.000 to +0.600), 5 days |
| world_8_books | all | 28 | 5 | 2 / 2.532 | 4 / 4.548 | 0.0904 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 3 | 4 | 0 / 0.284 | 1 / 0.505 | 0.0946 | +0.000 (+0.000 to +0.000), 1 days |
| world_reliability | all | 33 | 0 | 3 / 3.607 | 7 / 6.464 | 0.1093 | +0.038 (-0.077 to +0.192), 26 days |
| world_reliability | final | 7 | 0 | 0 / 0.839 | 0 / 1.506 | 0.1199 | +0.000 (+0.000 to +0.000), 5 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 33 | 0.12121 | 0.11177 | +0.94 (-8.39 to +13.03), 33 days |
| ranks 2-10 | 297 | 0.11785 | 0.10303 | +1.48 (-3.19 to +6.47), 33 days |
| ranks 11-100 | 2936 | 0.09435 | 0.08911 | +0.48 (-1.60 to +2.65), 33 days |
| rank 101+ | 236362 | 0.0679 | 0.06361 | +0.58 (-0.40 to +1.71), 32 days |

