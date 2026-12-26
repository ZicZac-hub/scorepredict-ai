# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 4100 (2026-11-19 to 2026-12-26). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

4100 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 280.73 | 291 | 1.037 | 0.64 |
| 0-1 | 309.7 | 315 | 1.017 | 0.32 |
| 0-2 | 206.21 | 183 | 0.887 | -1.67 |
| 0-3 | 98.64 | 100 | 1.014 | 0.14 |
| 0-4 | 39.6 | 40 | 1.01 | 0.06 |
| 1-0 | 375.05 | 408 | 1.088 | 1.8 |
| 1-1 | 469.48 | 472 | 1.005 | 0.12 |
| 1-2 | 280.39 | 249 | 0.888 | -1.95 |
| 1-3 | 125.41 | 118 | 0.941 | -0.68 |
| 1-4 | 46.79 | 44 | 0.94 | -0.41 |
| 2-0 | 294.16 | 269 | 0.914 | -1.53 |
| 2-1 | 335.35 | 332 | 0.99 | -0.19 |
| 2-2 | 205.35 | 234 | 1.14 | 2.06 |
| 2-3 | 86.52 | 85 | 0.982 | -0.17 |
| 2-4 | 30.46 | 31 | 1.018 | 0.1 |
| 3-0 | 164.23 | 164 | 0.999 | -0.02 |
| 3-1 | 176.35 | 156 | 0.885 | -1.57 |
| 3-2 | 102.69 | 133 | 1.295 | 3.04 |
| 3-3 | 43.59 | 54 | 1.239 | 1.59 |
| 3-4 | 14.93 | 12 | 0.804 | -0.76 |
| 4-0 | 75.34 | 83 | 1.102 | 0.9 |
| 4-1 | 76.33 | 72 | 0.943 | -0.5 |
| 4-2 | 42.07 | 48 | 1.141 | 0.92 |
| 4-3 | 17.35 | 12 | 0.692 | -1.29 |
| 4-4 | 6.84 | 6 | 0.878 | -0.32 |
| other | 196.43 | 189 | 0.962 | -0.55 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 280.73 | 291 | 0.63 |
| 1 | 684.75 | 723 | 1.6 |
| 2 | 969.85 | 924 | -1.68 |
| 3 | 878.61 | 845 | -1.28 |
| 4 | 622.06 | 631 | 0.39 |
| 5 | 357.69 | 378 | 1.12 |
| 6+ | 306.31 | 308 | 0.1 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 750.21 | 763 | 0.52 |
| draw 2-2+ | 256.17 | 294 | 2.44 |
| home by 1 | 831.94 | 887 | 2.14 |
| home by 2 | 518.09 | 474 | -2.07 |
| home by 3 | 257.61 | 248 | -0.62 |
| home by 4+ | 179.16 | 176 | -0.24 |
| away by 1 | 692.83 | 664 | -1.2 |
| away by 2 | 366.11 | 337 | -1.59 |
| away by 3 | 156.47 | 154 | -0.2 |
| away by 4+ | 91.4 | 103 | 1.23 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 494 | 0.2741 | 0.2126 | -3.07 |
| 0.3–0.4 | 2389 | 0.3494 | 0.3399 | -0.98 |
| 0.4–0.5 | 812 | 0.4389 | 0.4175 | -1.23 |
| 0.5–1.0 | 405 | 0.5985 | 0.5827 | -0.66 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.125 expected, 0.1239 observed
* top 3: 0.3289 expected, 0.3302 observed
* top 5: 0.4921 expected, 0.4893 observed
* top 7: 0.6207 expected, 0.6139 observed
* top 10: 0.7594 expected, 0.7646 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2708 | 3.02493 | 0.19917 | 0.4823 / 0.4989 | 0.07122 / 0.07043 | 204387 |
| v47_calibrated | 2708 | 3.02493 | 0.19917 | 0.4823 / 0.4989 | 0.07122 / 0.07043 | 204387 |
| v49_smoothed_v51_base | 2708 | 2.94911 | 0.19925 | 0.4797 / 0.49 | 0.07043 / 0.06674 | 204387 |
| dixon_coles | 2708 | 2.94733 | 0.19936 | 0.4782 / 0.4817 | 0.06951 / 0.06335 | 204387 |
| bivariate_poisson | 2708 | 2.95172 | 0.19909 | 0.479 / 0.4893 | 0.06728 / 0.06476 | 204387 |
| neg_binomial_dc | 2708 | 2.94745 | 0.19936 | 0.4764 / 0.4809 | 0.07032 / 0.06355 | 204387 |
| cell_recalibration | 2708 | 2.95225 | 0.19924 | 0.4775 / 0.4957 | 0.06651 / 0.06786 | 204387 |
| cell_recalibration_by_total_ml | 2708 | 2.9534 | 0.19936 | 0.4793 / 0.4952 | 0.0656 / 0.0692 | 204387 |
| league_total_hierarchical | 2708 | 2.95769 | 0.19933 | 0.4812 / 0.5022 | 0.06743 / 0.07033 | 204387 |
| subset_v51_base | 1755 | 2.95647 | 0.19996 | 0.4775 / 0.4864 | 0.0682 / 0.06449 | 92158 |
| v51_pooled_bugfix | 1755 | 2.95764 | 0.19993 | 0.4815 / 0.4871 | 0.06832 / 0.06478 | 92158 |
| history_poisson_only | 1684 | 3.01238 | 0.20869 | 0.4525 / 0.4937 | 0.06009 / 0.06591 | 88039 |
| elo_only | 1684 | 3.01681 | 0.21272 | 0.4513 / 0.4761 | 0.0581 / 0.06178 | 88039 |
| venue_only | 1683 | 3.03095 | 0.20898 | 0.4575 / 0.5025 | 0.05562 / 0.06948 | 88039 |
| form_only | 1684 | 3.07915 | 0.21638 | 0.4376 / 0.5019 | 0.05607 / 0.06911 | 88039 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0759 (-0.1209 to -0.0346), 23 days; Bet 1 +0.14 (+0.01 to +0.28), 23 days
* v47_calibrated: log loss -0.0759 (-0.1209 to -0.0346), 23 days; Bet 1 +0.14 (+0.01 to +0.28), 23 days
* dixon_coles: log loss +0.0018 (-0.0012 to +0.0045), 23 days; Bet 1 -0.00 (-0.15 to +0.13), 23 days
* bivariate_poisson: log loss -0.0030 (-0.0072 to +0.0012), 23 days; Bet 1 -0.18 (-0.36 to -0.03), 23 days
* neg_binomial_dc: log loss +0.0019 (-0.0010 to +0.0046), 23 days; Bet 1 -0.03 (-0.23 to +0.16), 23 days
* cell_recalibration: log loss -0.0021 (-0.0068 to +0.0022), 23 days; Bet 1 -0.04 (-0.31 to +0.24), 23 days
* cell_recalibration_by_total_ml: log loss -0.0043 (-0.0079 to -0.0009), 23 days; Bet 1 -0.18 (-0.47 to +0.10), 23 days
* league_total_hierarchical: log loss -0.0125 (-0.0224 to -0.0043), 23 days; Bet 1 -0.06 (-0.41 to +0.29), 23 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0023 (-0.0060 to +0.0008), 23 days; Bet 1 +0.10 (-0.12 to +0.35), 23 days
* history_poisson_only (games with V51 evidence only): log loss -0.0702 (-0.1033 to -0.0400), 23 days; Bet 1 +1.04 (-0.10 to +2.45), 11 days
* elo_only (games with V51 evidence only): log loss -0.0752 (-0.1111 to -0.0432), 23 days; Bet 1 +0.65 (-0.74 to +2.18), 11 days
* venue_only (games with V51 evidence only): log loss -0.0902 (-0.1272 to -0.0588), 23 days; Bet 1 +0.42 (-0.84 to +1.70), 11 days
* form_only (games with V51 evidence only): log loss -0.1538 (-0.1981 to -0.1126), 23 days; Bet 1 -0.20 (-1.51 to +1.32), 11 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 858 | 3.00208 | 0.20436 | 0.514 / 0.5148 | 0.05826 / 0.06968 | 71596 |
| v47_calibrated | 858 | 3.00208 | 0.20436 | 0.514 / 0.5148 | 0.05826 / 0.06968 | 71596 |
| v49_smoothed_v51_base | 858 | 2.8901 | 0.2043 | 0.5093 / 0.5075 | 0.05918 / 0.06666 | 71596 |
| dixon_coles | 858 | 2.88704 | 0.20426 | 0.5128 / 0.5004 | 0.05918 / 0.0638 | 71596 |
| bivariate_poisson | 858 | 2.88233 | 0.20415 | 0.5058 / 0.5081 | 0.05939 / 0.06506 | 71596 |
| neg_binomial_dc | 858 | 2.88779 | 0.20424 | 0.5117 / 0.5006 | 0.05816 / 0.06431 | 71596 |
| cell_recalibration | 858 | 2.88942 | 0.20456 | 0.5082 / 0.509 | 0.0576 / 0.06841 | 71596 |
| cell_recalibration_by_total_ml | 858 | 2.89269 | 0.20454 | 0.5093 / 0.5083 | 0.05799 / 0.06951 | 71596 |
| league_total_hierarchical | 858 | 2.90008 | 0.20431 | 0.5105 / 0.5097 | 0.05898 / 0.06699 | 71596 |
| subset_v51_base | 841 | 2.89924 | 0.20489 | 0.5054 / 0.5055 | 0.05867 / 0.0665 | 71108 |
| v51_pooled_bugfix | 841 | 2.89876 | 0.20516 | 0.4994 / 0.5034 | 0.05926 / 0.06541 | 71108 |
| history_poisson_only | 841 | 2.92915 | 0.21267 | 0.4828 / 0.5152 | 0.05175 / 0.0687 | 71108 |
| elo_only | 841 | 2.93315 | 0.21522 | 0.4816 / 0.4978 | 0.05164 / 0.06444 | 71108 |
| venue_only | 840 | 2.96868 | 0.21647 | 0.4845 / 0.5259 | 0.05111 / 0.07256 | 70786 |
| form_only | 841 | 2.97287 | 0.2154 | 0.4721 / 0.5168 | 0.04679 / 0.07048 | 71108 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0745 (-0.1590 to -0.0087), 7 days; Bet 1 +0.15 (-0.30 to +0.68), 7 days
* v47_calibrated: log loss -0.0745 (-0.1590 to -0.0087), 7 days; Bet 1 +0.15 (-0.30 to +0.68), 7 days
* dixon_coles: log loss +0.0003 (-0.0037 to +0.0045), 7 days; Bet 1 +0.04 (-0.05 to +0.15), 7 days
* bivariate_poisson: log loss +0.0047 (-0.0017 to +0.0099), 7 days; Bet 1 -0.28 (-0.61 to +0.06), 7 days
* neg_binomial_dc: log loss -0.0008 (-0.0062 to +0.0041), 7 days; Bet 1 +0.17 (-0.21 to +0.56), 7 days
* cell_recalibration: log loss +0.0017 (-0.0035 to +0.0071), 7 days; Bet 1 -0.14 (-0.93 to +0.76), 7 days
* cell_recalibration_by_total_ml: log loss -0.0049 (-0.0100 to +0.0015), 7 days; Bet 1 -0.67 (-1.46 to +0.22), 7 days
* league_total_hierarchical: log loss -0.0030 (-0.0153 to +0.0106), 7 days; Bet 1 -0.03 (-0.53 to +0.53), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss +0.0003 (-0.0028 to +0.0037), 7 days; Bet 1 +0.16 (-0.04 to +0.33), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0263 (-0.0666 to +0.0245), 7 days; Bet 1 -0.86 (-2.63 to +1.24), 7 days
* elo_only (games with V51 evidence only): log loss -0.0304 (-0.0646 to +0.0108), 7 days; Bet 1 -0.85 (-2.50 to +0.75), 7 days
* venue_only (games with V51 evidence only): log loss -0.0715 (-0.1245 to -0.0072), 7 days; Bet 1 -1.40 (-3.77 to +1.41), 6 days
* form_only (games with V51 evidence only): log loss -0.0532 (-0.0822 to -0.0217), 7 days; Bet 1 -0.65 (-2.20 to +0.85), 7 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3566 | 3.01943 | 0.20042 | 0.4899 / 0.5027 | 0.06786 / 0.07024 | 275983 |
| v47_calibrated | 3566 | 3.01943 | 0.20042 | 0.4899 / 0.5027 | 0.06786 / 0.07024 | 275983 |
| v49_smoothed_v51_base | 3566 | 2.93492 | 0.20046 | 0.4868 / 0.4942 | 0.06751 / 0.06672 | 275983 |
| dixon_coles | 3566 | 2.93283 | 0.20054 | 0.4865 / 0.4862 | 0.06683 / 0.06347 | 275983 |
| bivariate_poisson | 3566 | 2.93502 | 0.20031 | 0.4854 / 0.4938 | 0.06524 / 0.06483 | 275983 |
| neg_binomial_dc | 3566 | 2.9331 | 0.20053 | 0.4849 / 0.4856 | 0.06716 / 0.06375 | 275983 |
| cell_recalibration | 3566 | 2.93713 | 0.20052 | 0.4849 / 0.4989 | 0.0642 / 0.068 | 275983 |
| cell_recalibration_by_total_ml | 3566 | 2.93879 | 0.20061 | 0.4865 / 0.4983 | 0.06363 / 0.06928 | 275983 |
| league_total_hierarchical | 3566 | 2.94383 | 0.20053 | 0.4882 / 0.504 | 0.06524 / 0.06946 | 275983 |
| subset_v51_base | 2596 | 2.93793 | 0.20155 | 0.4865 / 0.4926 | 0.06405 / 0.06537 | 163266 |
| v51_pooled_bugfix | 2596 | 2.93856 | 0.20162 | 0.4873 / 0.4924 | 0.06437 / 0.06506 | 163266 |
| history_poisson_only | 2525 | 2.98466 | 0.21001 | 0.4626 / 0.5009 | 0.05636 / 0.06715 | 159147 |
| elo_only | 2525 | 2.98895 | 0.21356 | 0.4614 / 0.4833 | 0.05521 / 0.06297 | 159147 |
| venue_only | 2523 | 3.01022 | 0.21148 | 0.4665 / 0.5102 | 0.05361 / 0.07085 | 158825 |
| form_only | 2525 | 3.04375 | 0.21606 | 0.4491 / 0.5069 | 0.05192 / 0.06973 | 159147 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0756 (-0.1161 to -0.0396), 30 days; Bet 1 +0.14 (-0.01 to +0.30), 30 days
* v47_calibrated: log loss -0.0756 (-0.1161 to -0.0396), 30 days; Bet 1 +0.14 (-0.01 to +0.30), 30 days
* dixon_coles: log loss +0.0015 (-0.0009 to +0.0038), 30 days; Bet 1 +0.01 (-0.11 to +0.11), 30 days
* bivariate_poisson: log loss -0.0012 (-0.0050 to +0.0024), 30 days; Bet 1 -0.21 (-0.36 to -0.06), 30 days
* neg_binomial_dc: log loss +0.0013 (-0.0013 to +0.0038), 30 days; Bet 1 +0.02 (-0.16 to +0.19), 30 days
* cell_recalibration: log loss -0.0012 (-0.0051 to +0.0024), 30 days; Bet 1 -0.06 (-0.35 to +0.25), 30 days
* cell_recalibration_by_total_ml: log loss -0.0044 (-0.0074 to -0.0014), 30 days; Bet 1 -0.30 (-0.61 to +0.02), 30 days
* league_total_hierarchical: log loss -0.0103 (-0.0180 to -0.0030), 30 days; Bet 1 -0.06 (-0.34 to +0.24), 30 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0017 (-0.0046 to +0.0009), 30 days; Bet 1 +0.12 (-0.06 to +0.31), 30 days
* history_poisson_only (games with V51 evidence only): log loss -0.0600 (-0.0883 to -0.0326), 30 days; Bet 1 +0.30 (-0.82 to +1.51), 18 days
* elo_only (games with V51 evidence only): log loss -0.0647 (-0.0947 to -0.0369), 30 days; Bet 1 +0.07 (-1.04 to +1.27), 18 days
* venue_only (games with V51 evidence only): log loss -0.0859 (-0.1170 to -0.0560), 30 days; Bet 1 -0.22 (-1.51 to +1.07), 17 days
* form_only (games with V51 evidence only): log loss -0.1304 (-0.1693 to -0.0955), 30 days; Bet 1 -0.38 (-1.37 to +0.72), 18 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 57409 | 3822 | 0.06657 | 0.06556 | +0.00 (+0.00 to +0.00), 31 days |
| calibrated_ranking (V47 grid) | development | 57409 | 3858 | 0.0672 | 0.06548 | -0.00 (-0.16 to +0.14), 31 days |
| uncertainty_adjusted | development | 57409 | 3778 | 0.06581 | 0.06508 | -0.08 (-0.28 to +0.13), 31 days |
| diversified (cap 2) | development | 57409 | 3613 | 0.06293 | 0.06139 | -0.46 (-0.82 to -0.13), 31 days |
| diversified (cap 3) | development | 57409 | 3848 | 0.06703 | 0.06514 | -0.02 (-0.16 to +0.11), 31 days |
| winning_margin_first | development | 57409 | 3663 | 0.06381 | 0.0631 | -0.22 (-0.58 to +0.14), 31 days |
| model_consensus | development | 57409 | 3796 | 0.06612 | 0.06536 | -0.06 (-0.21 to +0.09), 31 days |
| robust_max_min | development | 57409 | 3713 | 0.06468 | 0.06452 | -0.14 (-0.43 to +0.14), 31 days |
| top5_joint (live) | final | 10575 | 877 | 0.08293 | 0.07442 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 10575 | 863 | 0.08161 | 0.07435 | +0.09 (-0.40 to +0.65), 7 days |
| uncertainty_adjusted | final | 10575 | 855 | 0.08085 | 0.07401 | -0.16 (-0.53 to +0.21), 7 days |
| diversified (cap 2) | final | 10575 | 838 | 0.07924 | 0.06992 | -0.66 (-1.28 to -0.11), 7 days |
| diversified (cap 3) | final | 10575 | 885 | 0.08369 | 0.07405 | -0.02 (-0.31 to +0.25), 7 days |
| winning_margin_first | final | 10575 | 875 | 0.08274 | 0.07173 | +0.12 (-0.86 to +1.07), 7 days |
| model_consensus | final | 10575 | 863 | 0.08161 | 0.07423 | -0.10 (-0.36 to +0.18), 7 days |
| robust_max_min | final | 10575 | 838 | 0.07924 | 0.07357 | -0.34 (-0.53 to -0.16), 7 days |
| top5_joint (live) | all | 67984 | 4699 | 0.06912 | 0.06693 | +0.00 (+0.00 to +0.00), 38 days |
| calibrated_ranking (V47 grid) | all | 67984 | 4721 | 0.06944 | 0.06686 | +0.01 (-0.15 to +0.17), 38 days |
| uncertainty_adjusted | all | 67984 | 4633 | 0.06815 | 0.06647 | -0.09 (-0.27 to +0.09), 38 days |
| diversified (cap 2) | all | 67984 | 4451 | 0.06547 | 0.06272 | -0.49 (-0.83 to -0.21), 38 days |
| diversified (cap 3) | all | 67984 | 4733 | 0.06962 | 0.06653 | -0.02 (-0.14 to +0.11), 38 days |
| winning_margin_first | all | 67984 | 4538 | 0.06675 | 0.06445 | -0.16 (-0.49 to +0.18), 38 days |
| model_consensus | all | 67984 | 4659 | 0.06853 | 0.06674 | -0.07 (-0.19 to +0.06), 38 days |
| robust_max_min | all | 67984 | 4551 | 0.06694 | 0.06593 | -0.18 (-0.42 to +0.06), 38 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 27 | 11 | 1 / 1.96 | 4 / 3.505 | 0.0726 | +0.000 (+0.000 to +0.000), 27 days |
| big_v49_rule | final | 3 | 4 | 0 / 0.21 | 0 / 0.371 | 0.0701 | +0.000 (+0.000 to +0.000), 3 days |
| big_no_20_rule | all | 27 | 11 | 0 / 2.031 | 4 / 3.631 | 0.0752 | -0.037 (-0.111 to +0.000), 27 days |
| big_no_20_rule | final | 3 | 4 | 0 / 0.21 | 0 / 0.371 | 0.0701 | +0.000 (+0.000 to +0.000), 3 days |
| world_v49_rule | all | 38 | 0 | 4 / 4.823 | 7 / 8.562 | 0.1269 | +0.074 (-0.074 to +0.222), 27 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.973 | 0 / 1.72 | 0.139 | +0.000 (+0.000 to +0.000), 3 days |
| world_no_20_rule | all | 38 | 0 | 4 / 4.869 | 8 / 8.614 | 0.1281 | +0.074 (-0.074 to +0.222), 27 days |
| world_no_20_rule | final | 7 | 0 | 0 / 0.983 | 0 / 1.728 | 0.1405 | +0.000 (+0.000 to +0.000), 3 days |
| world_8_books | all | 32 | 6 | 4 / 3.208 | 9 / 5.696 | 0.1003 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 4 | 3 | 1 / 0.442 | 2 / 0.781 | 0.1104 | – |
| world_reliability | all | 38 | 0 | 3 / 4.702 | 7 / 8.346 | 0.1237 | +0.037 (-0.074 to +0.185), 27 days |
| world_reliability | final | 7 | 0 | 0 / 0.947 | 0 / 1.668 | 0.1352 | +0.000 (+0.000 to +0.000), 3 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 38 | 0.10526 | 0.12692 | -2.17 (-10.32 to +8.56), 38 days |
| ranks 2-10 | 342 | 0.12573 | 0.11621 | +0.95 (-3.27 to +5.61), 38 days |
| ranks 11-100 | 3386 | 0.09716 | 0.09812 | -0.11 (-2.17 to +2.02), 38 days |
| rank 101+ | 240482 | 0.06815 | 0.06568 | +0.83 (-0.13 to +1.84), 37 days |

