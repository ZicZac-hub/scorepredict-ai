# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3931 (2026-11-19 to 2026-12-23). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3931 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 266.03 | 280 | 1.053 | 0.89 |
| 0-1 | 294.65 | 296 | 1.005 | 0.08 |
| 0-2 | 196.66 | 177 | 0.9 | -1.45 |
| 0-3 | 94.14 | 94 | 0.998 | -0.02 |
| 0-4 | 37.79 | 39 | 1.032 | 0.2 |
| 1-0 | 357.64 | 386 | 1.079 | 1.58 |
| 1-1 | 449.65 | 455 | 1.012 | 0.27 |
| 1-2 | 269.22 | 235 | 0.873 | -2.17 |
| 1-3 | 120.52 | 116 | 0.962 | -0.42 |
| 1-4 | 44.94 | 42 | 0.935 | -0.44 |
| 2-0 | 281.79 | 254 | 0.901 | -1.73 |
| 2-1 | 322.82 | 323 | 1.001 | 0.01 |
| 2-2 | 198.17 | 225 | 1.135 | 1.96 |
| 2-3 | 83.57 | 81 | 0.969 | -0.28 |
| 2-4 | 29.41 | 30 | 1.02 | 0.11 |
| 3-0 | 157.77 | 158 | 1.001 | 0.02 |
| 3-1 | 170.33 | 152 | 0.892 | -1.44 |
| 3-2 | 99.44 | 131 | 1.317 | 3.21 |
| 3-3 | 42.26 | 53 | 1.254 | 1.66 |
| 3-4 | 14.46 | 11 | 0.761 | -0.91 |
| 4-0 | 72.46 | 80 | 1.104 | 0.9 |
| 4-1 | 73.86 | 70 | 0.948 | -0.46 |
| 4-2 | 40.82 | 45 | 1.102 | 0.66 |
| 4-3 | 16.84 | 12 | 0.713 | -1.18 |
| 4-4 | 6.63 | 6 | 0.905 | -0.25 |
| other | 189.14 | 180 | 0.952 | -0.69 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 266.03 | 280 | 0.89 |
| 1 | 652.3 | 682 | 1.27 |
| 2 | 928.1 | 886 | -1.58 |
| 3 | 843.95 | 810 | -1.32 |
| 4 | 599.26 | 612 | 0.57 |
| 5 | 345.27 | 364 | 1.06 |
| 6+ | 296.09 | 297 | 0.06 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 715.68 | 735 | 0.8 |
| draw 2-2+ | 247.44 | 284 | 2.4 |
| home by 1 | 798.19 | 854 | 2.21 |
| home by 2 | 498.3 | 452 | -2.22 |
| home by 3 | 248.18 | 237 | -0.73 |
| home by 4+ | 172.47 | 169 | -0.27 |
| away by 1 | 663.15 | 626 | -1.58 |
| away by 2 | 350.49 | 328 | -1.26 |
| away by 3 | 149.73 | 146 | -0.31 |
| away by 4+ | 87.37 | 100 | 1.37 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 449 | 0.2749 | 0.2205 | -2.58 |
| 0.3–0.4 | 2308 | 0.3495 | 0.3401 | -0.94 |
| 0.4–0.5 | 787 | 0.4387 | 0.4117 | -1.53 |
| 0.5–1.0 | 387 | 0.5976 | 0.5788 | -0.76 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1245 expected, 0.1208 observed
* top 3: 0.3274 expected, 0.3266 observed
* top 5: 0.4902 expected, 0.4854 observed
* top 7: 0.6187 expected, 0.6105 observed
* top 10: 0.7577 expected, 0.7629 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2442 | 3.00726 | 0.19909 | 0.4898 / 0.499 | 0.07287 / 0.0706 | 192736 |
| v47_calibrated | 2442 | 3.00726 | 0.19909 | 0.4898 / 0.499 | 0.07287 / 0.0706 | 192736 |
| v49_smoothed_v51_base | 2442 | 2.93911 | 0.19918 | 0.4853 / 0.4899 | 0.0722 / 0.06685 | 192736 |
| dixon_coles | 2442 | 2.93656 | 0.19931 | 0.4832 / 0.4814 | 0.07119 / 0.06341 | 192736 |
| bivariate_poisson | 2442 | 2.94038 | 0.19903 | 0.4848 / 0.4891 | 0.06878 / 0.06484 | 192736 |
| neg_binomial_dc | 2442 | 2.93661 | 0.19931 | 0.4816 / 0.4805 | 0.0721 / 0.0636 | 192736 |
| cell_recalibration | 2442 | 2.94283 | 0.19915 | 0.4812 / 0.4963 | 0.06763 / 0.06803 | 192736 |
| cell_recalibration_by_total_ml | 2442 | 2.94401 | 0.1993 | 0.4832 / 0.4956 | 0.06675 / 0.06943 | 192736 |
| league_total_hierarchical | 2442 | 2.94623 | 0.19918 | 0.4857 / 0.5026 | 0.06921 / 0.0705 | 192736 |
| subset_v51_base | 1499 | 2.94463 | 0.19966 | 0.4857 / 0.4855 | 0.07101 / 0.06442 | 80607 |
| v51_pooled_bugfix | 1499 | 2.94549 | 0.19959 | 0.4877 / 0.4862 | 0.07086 / 0.06443 | 80607 |
| history_poisson_only | 1428 | 2.99417 | 0.20917 | 0.4531 / 0.4927 | 0.06162 / 0.06589 | 76488 |
| elo_only | 1428 | 2.99936 | 0.21282 | 0.4531 / 0.4749 | 0.05955 / 0.06174 | 76488 |
| venue_only | 1428 | 3.01216 | 0.2096 | 0.4643 / 0.5018 | 0.05675 / 0.06957 | 76488 |
| form_only | 1428 | 3.06042 | 0.21685 | 0.4433 / 0.5025 | 0.05798 / 0.06956 | 76488 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0655 (-0.1096 to -0.0252), 20 days; Bet 1 +0.14 (-0.01 to +0.30), 20 days
* v47_calibrated: log loss -0.0655 (-0.1096 to -0.0252), 20 days; Bet 1 +0.14 (-0.01 to +0.30), 20 days
* dixon_coles: log loss +0.0027 (-0.0006 to +0.0056), 20 days; Bet 1 -0.02 (-0.19 to +0.14), 20 days
* bivariate_poisson: log loss -0.0013 (-0.0059 to +0.0031), 20 days; Bet 1 -0.25 (-0.43 to -0.08), 20 days
* neg_binomial_dc: log loss +0.0030 (-0.0002 to +0.0058), 20 days; Bet 1 -0.05 (-0.28 to +0.16), 20 days
* cell_recalibration: log loss -0.0027 (-0.0079 to +0.0022), 20 days; Bet 1 -0.14 (-0.43 to +0.17), 20 days
* cell_recalibration_by_total_ml: log loss -0.0047 (-0.0087 to -0.0009), 20 days; Bet 1 -0.25 (-0.59 to +0.06), 20 days
* league_total_hierarchical: log loss -0.0092 (-0.0165 to -0.0019), 20 days; Bet 1 -0.03 (-0.39 to +0.36), 20 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0019 (-0.0057 to +0.0013), 20 days; Bet 1 +0.09 (-0.16 to +0.37), 20 days
* history_poisson_only (games with V51 evidence only): log loss -0.0655 (-0.1016 to -0.0330), 20 days; Bet 1 +1.17 (-0.24 to +2.98), 8 days
* elo_only (games with V51 evidence only): log loss -0.0715 (-0.1115 to -0.0365), 20 days; Bet 1 +0.42 (-0.94 to +2.00), 8 days
* venue_only (games with V51 evidence only): log loss -0.0839 (-0.1236 to -0.0495), 20 days; Bet 1 +0.78 (-0.54 to +2.12), 8 days
* form_only (games with V51 evidence only): log loss -0.1523 (-0.2007 to -0.1072), 20 days; Bet 1 -0.56 (-1.65 to +0.52), 8 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 955 | 3.06675 | 0.20451 | 0.4733 / 0.5048 | 0.05431 / 0.06854 | 79292 |
| v47_calibrated | 955 | 3.06675 | 0.20451 | 0.4733 / 0.5048 | 0.05431 / 0.06854 | 79292 |
| v49_smoothed_v51_base | 955 | 2.94587 | 0.20442 | 0.4743 / 0.4977 | 0.05453 / 0.0656 | 79292 |
| dixon_coles | 955 | 2.94461 | 0.20435 | 0.4785 / 0.4909 | 0.05451 / 0.0628 | 79292 |
| bivariate_poisson | 955 | 2.94327 | 0.20426 | 0.4681 / 0.4984 | 0.05514 / 0.06394 | 79292 |
| neg_binomial_dc | 955 | 2.94516 | 0.20432 | 0.4754 / 0.491 | 0.0535 / 0.06331 | 79292 |
| cell_recalibration | 955 | 2.94419 | 0.20468 | 0.4785 / 0.4989 | 0.05419 / 0.06736 | 79292 |
| cell_recalibration_by_total_ml | 955 | 2.94603 | 0.20457 | 0.4838 / 0.4987 | 0.05461 / 0.06846 | 79292 |
| league_total_hierarchical | 955 | 2.96059 | 0.2046 | 0.4775 / 0.5014 | 0.0542 / 0.06624 | 79292 |
| subset_v51_base | 929 | 2.95143 | 0.20559 | 0.4693 / 0.496 | 0.0541 / 0.06544 | 78348 |
| v51_pooled_bugfix | 929 | 2.95207 | 0.20586 | 0.4715 / 0.4951 | 0.05496 / 0.06485 | 78348 |
| history_poisson_only | 929 | 2.99457 | 0.21106 | 0.465 / 0.5058 | 0.04985 / 0.06748 | 78348 |
| elo_only | 929 | 2.99347 | 0.21436 | 0.4618 / 0.4886 | 0.04932 / 0.06338 | 78348 |
| venue_only | 927 | 3.02444 | 0.21368 | 0.4639 / 0.5152 | 0.0496 / 0.07104 | 78026 |
| form_only | 929 | 3.05155 | 0.21702 | 0.4446 / 0.5056 | 0.04372 / 0.06873 | 78348 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0964 (-0.1873 to -0.0233), 7 days; Bet 1 +0.34 (+0.01 to +0.74), 7 days
* v47_calibrated: log loss -0.0964 (-0.1873 to -0.0233), 7 days; Bet 1 +0.34 (+0.01 to +0.74), 7 days
* dixon_coles: log loss -0.0009 (-0.0039 to +0.0021), 7 days; Bet 1 +0.03 (-0.05 to +0.10), 7 days
* bivariate_poisson: log loss -0.0014 (-0.0107 to +0.0067), 7 days; Bet 1 -0.01 (-0.29 to +0.25), 7 days
* neg_binomial_dc: log loss -0.0019 (-0.0047 to +0.0012), 7 days; Bet 1 +0.14 (-0.11 to +0.47), 7 days
* cell_recalibration: log loss +0.0037 (+0.0011 to +0.0078), 7 days; Bet 1 +0.54 (+0.02 to +1.13), 7 days
* cell_recalibration_by_total_ml: log loss -0.0012 (-0.0063 to +0.0043), 7 days; Bet 1 +0.25 (-0.08 to +0.69), 7 days
* league_total_hierarchical: log loss -0.0171 (-0.0422 to +0.0040), 7 days; Bet 1 +0.14 (-0.42 to +0.70), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0024 (-0.0073 to +0.0024), 7 days; Bet 1 +0.22 (+0.12 to +0.32), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0489 (-0.1050 to +0.0142), 7 days; Bet 1 +0.87 (-0.42 to +2.40), 7 days
* elo_only (games with V51 evidence only): log loss -0.0417 (-0.0976 to +0.0094), 7 days; Bet 1 +0.90 (-0.57 to +2.59), 7 days
* venue_only (games with V51 evidence only): log loss -0.0791 (-0.1450 to -0.0072), 7 days; Bet 1 +0.44 (-1.65 to +2.43), 6 days
* form_only (games with V51 evidence only): log loss -0.0992 (-0.1594 to -0.0496), 7 days; Bet 1 +0.54 (-1.06 to +2.51), 7 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3397 | 3.02398 | 0.20061 | 0.4851 / 0.5006 | 0.06746 / 0.07 | 272028 |
| v47_calibrated | 3397 | 3.02398 | 0.20061 | 0.4851 / 0.5006 | 0.06746 / 0.07 | 272028 |
| v49_smoothed_v51_base | 3397 | 2.94101 | 0.20065 | 0.4822 / 0.4921 | 0.06705 / 0.06648 | 272028 |
| dixon_coles | 3397 | 2.93882 | 0.20073 | 0.4819 / 0.4841 | 0.06633 / 0.06323 | 272028 |
| bivariate_poisson | 3397 | 2.94119 | 0.2005 | 0.4801 / 0.4917 | 0.06481 / 0.06458 | 272028 |
| neg_binomial_dc | 3397 | 2.93902 | 0.20072 | 0.4798 / 0.4834 | 0.06668 / 0.06351 | 272028 |
| cell_recalibration | 3397 | 2.94321 | 0.2007 | 0.4804 / 0.497 | 0.06371 / 0.06783 | 272028 |
| cell_recalibration_by_total_ml | 3397 | 2.94458 | 0.20078 | 0.4834 / 0.4965 | 0.06321 / 0.06914 | 272028 |
| league_total_hierarchical | 3397 | 2.95026 | 0.2007 | 0.4834 / 0.5022 | 0.06484 / 0.06926 | 272028 |
| subset_v51_base | 2428 | 2.94723 | 0.20193 | 0.4794 / 0.4895 | 0.06268 / 0.06493 | 158955 |
| v51_pooled_bugfix | 2428 | 2.94801 | 0.20199 | 0.4815 / 0.4896 | 0.06302 / 0.06464 | 158955 |
| history_poisson_only | 2357 | 2.99433 | 0.20992 | 0.4578 / 0.4978 | 0.05567 / 0.06669 | 154836 |
| elo_only | 2357 | 2.99704 | 0.21343 | 0.4565 / 0.4803 | 0.05437 / 0.06257 | 154836 |
| venue_only | 2355 | 3.017 | 0.21121 | 0.4641 / 0.5071 | 0.05314 / 0.07031 | 154514 |
| form_only | 2357 | 3.05693 | 0.21692 | 0.4438 / 0.5037 | 0.05076 / 0.06914 | 154836 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0735 (-0.1137 to -0.0375), 27 days; Bet 1 +0.19 (+0.04 to +0.35), 27 days
* v47_calibrated: log loss -0.0735 (-0.1137 to -0.0375), 27 days; Bet 1 +0.19 (+0.04 to +0.35), 27 days
* dixon_coles: log loss +0.0018 (-0.0008 to +0.0041), 27 days; Bet 1 -0.01 (-0.14 to +0.11), 27 days
* bivariate_poisson: log loss -0.0013 (-0.0054 to +0.0027), 27 days; Bet 1 -0.18 (-0.35 to -0.04), 27 days
* neg_binomial_dc: log loss +0.0018 (-0.0008 to +0.0042), 27 days; Bet 1 -0.00 (-0.20 to +0.18), 27 days
* cell_recalibration: log loss -0.0010 (-0.0052 to +0.0029), 27 days; Bet 1 +0.04 (-0.23 to +0.33), 27 days
* cell_recalibration_by_total_ml: log loss -0.0038 (-0.0071 to -0.0005), 27 days; Bet 1 -0.12 (-0.40 to +0.15), 27 days
* league_total_hierarchical: log loss -0.0112 (-0.0194 to -0.0034), 27 days; Bet 1 +0.01 (-0.30 to +0.34), 27 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0021 (-0.0051 to +0.0007), 27 days; Bet 1 +0.12 (-0.07 to +0.34), 27 days
* history_poisson_only (games with V51 evidence only): log loss -0.0612 (-0.0919 to -0.0318), 27 days; Bet 1 +1.03 (+0.05 to +2.20), 15 days
* elo_only (games with V51 evidence only): log loss -0.0638 (-0.0984 to -0.0333), 27 days; Bet 1 +0.64 (-0.36 to +1.78), 15 days
* venue_only (games with V51 evidence only): log loss -0.0827 (-0.1183 to -0.0509), 27 days; Bet 1 +0.64 (-0.51 to +1.77), 14 days
* form_only (games with V51 evidence only): log loss -0.1385 (-0.1794 to -0.1009), 27 days; Bet 1 -0.05 (-1.00 to +1.11), 15 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 53055 | 3574 | 0.06736 | 0.06541 | +0.00 (+0.00 to +0.00), 28 days |
| calibrated_ranking (V47 grid) | development | 53055 | 3594 | 0.06774 | 0.06532 | -0.03 (-0.20 to +0.13), 28 days |
| uncertainty_adjusted | development | 53055 | 3532 | 0.06657 | 0.06492 | -0.08 (-0.30 to +0.14), 28 days |
| diversified (cap 2) | development | 53055 | 3389 | 0.06388 | 0.06124 | -0.47 (-0.88 to -0.10), 28 days |
| diversified (cap 3) | development | 53055 | 3601 | 0.06787 | 0.06498 | -0.01 (-0.17 to +0.14), 28 days |
| winning_margin_first | development | 53055 | 3410 | 0.06427 | 0.06299 | -0.29 (-0.64 to +0.09), 28 days |
| model_consensus | development | 53055 | 3552 | 0.06695 | 0.0652 | -0.06 (-0.23 to +0.09), 28 days |
| robust_max_min | development | 53055 | 3474 | 0.06548 | 0.06436 | -0.13 (-0.43 to +0.16), 28 days |
| top5_joint (live) | final | 10618 | 621 | 0.05849 | 0.06856 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 10618 | 633 | 0.05962 | 0.06852 | +0.31 (-0.03 to +0.73), 7 days |
| uncertainty_adjusted | final | 10618 | 608 | 0.05726 | 0.06822 | -0.11 (-0.30 to +0.08), 7 days |
| diversified (cap 2) | final | 10618 | 612 | 0.05764 | 0.06432 | -0.20 (-0.54 to +0.14), 7 days |
| diversified (cap 3) | final | 10618 | 628 | 0.05914 | 0.0682 | -0.02 (-0.25 to +0.19), 7 days |
| winning_margin_first | final | 10618 | 674 | 0.06348 | 0.06603 | +0.83 (+0.21 to +1.36), 7 days |
| model_consensus | final | 10618 | 615 | 0.05792 | 0.0684 | -0.05 (-0.21 to +0.10), 7 days |
| robust_max_min | final | 10618 | 602 | 0.0567 | 0.06778 | -0.19 (-0.51 to +0.14), 7 days |
| top5_joint (live) | all | 63673 | 4195 | 0.06588 | 0.06593 | +0.00 (+0.00 to +0.00), 35 days |
| calibrated_ranking (V47 grid) | all | 63673 | 4227 | 0.06639 | 0.06586 | +0.04 (-0.12 to +0.20), 35 days |
| uncertainty_adjusted | all | 63673 | 4140 | 0.06502 | 0.06547 | -0.09 (-0.27 to +0.09), 35 days |
| diversified (cap 2) | all | 63673 | 4001 | 0.06284 | 0.06175 | -0.42 (-0.76 to -0.11), 35 days |
| diversified (cap 3) | all | 63673 | 4229 | 0.06642 | 0.06552 | -0.01 (-0.15 to +0.12), 35 days |
| winning_margin_first | all | 63673 | 4084 | 0.06414 | 0.06349 | -0.07 (-0.42 to +0.28), 35 days |
| model_consensus | all | 63673 | 4167 | 0.06544 | 0.06574 | -0.06 (-0.20 to +0.07), 35 days |
| robust_max_min | all | 63673 | 4076 | 0.06401 | 0.06493 | -0.14 (-0.39 to +0.09), 35 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 27 | 8 | 1 / 1.96 | 4 / 3.505 | 0.0726 | +0.000 (+0.000 to +0.000), 27 days |
| big_v49_rule | final | 5 | 2 | 0 / 0.328 | 0 / 0.582 | 0.0656 | +0.000 (+0.000 to +0.000), 5 days |
| big_no_20_rule | all | 27 | 8 | 0 / 2.031 | 4 / 3.631 | 0.0752 | -0.037 (-0.111 to +0.000), 27 days |
| big_no_20_rule | final | 5 | 2 | 0 / 0.364 | 0 / 0.644 | 0.0727 | +0.000 (+0.000 to +0.000), 5 days |
| world_v49_rule | all | 35 | 0 | 4 / 4.368 | 7 / 7.767 | 0.1248 | +0.074 (-0.074 to +0.222), 27 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.932 | 0 / 1.658 | 0.1331 | +0.000 (+0.000 to +0.000), 5 days |
| world_no_20_rule | all | 35 | 0 | 4 / 4.414 | 8 / 7.818 | 0.1261 | +0.074 (-0.074 to +0.222), 27 days |
| world_no_20_rule | final | 7 | 0 | 1 / 0.956 | 2 / 1.681 | 0.1366 | +0.200 (+0.000 to +0.600), 5 days |
| world_8_books | all | 29 | 6 | 3 / 2.831 | 8 / 5.03 | 0.0976 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 2 | 5 | 0 / 0.143 | 1 / 0.255 | 0.0717 | – |
| world_reliability | all | 35 | 0 | 3 / 4.266 | 7 / 7.584 | 0.1219 | +0.037 (-0.074 to +0.185), 27 days |
| world_reliability | final | 7 | 0 | 0 / 0.921 | 0 / 1.642 | 0.1315 | +0.000 (+0.000 to +0.000), 5 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 35 | 0.11429 | 0.12481 | -1.05 (-9.98 to +10.39), 35 days |
| ranks 2-10 | 315 | 0.11746 | 0.11408 | +0.34 (-4.13 to +4.95), 35 days |
| ranks 11-100 | 3116 | 0.09114 | 0.09623 | -0.52 (-2.48 to +1.44), 35 days |
| rank 101+ | 237606 | 0.06792 | 0.06551 | +0.61 (-0.37 to +1.69), 34 days |

