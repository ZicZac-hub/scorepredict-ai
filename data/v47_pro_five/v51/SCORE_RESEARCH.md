# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 4376 (2026-11-19 to 2026-12-28). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

4376 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 300.49 | 315 | 1.048 | 0.87 |
| 0-1 | 331.16 | 331 | 1.0 | -0.01 |
| 0-2 | 220.29 | 201 | 0.912 | -1.35 |
| 0-3 | 105.43 | 108 | 1.024 | 0.26 |
| 0-4 | 42.43 | 43 | 1.014 | 0.09 |
| 1-0 | 401.01 | 429 | 1.07 | 1.48 |
| 1-1 | 500.88 | 508 | 1.014 | 0.34 |
| 1-2 | 299.04 | 266 | 0.89 | -1.99 |
| 1-3 | 133.79 | 128 | 0.957 | -0.51 |
| 1-4 | 50.0 | 49 | 0.98 | -0.14 |
| 2-0 | 314.07 | 287 | 0.914 | -1.6 |
| 2-1 | 357.6 | 357 | 0.998 | -0.03 |
| 2-2 | 218.8 | 248 | 1.133 | 2.03 |
| 2-3 | 92.22 | 92 | 0.998 | -0.02 |
| 2-4 | 32.5 | 32 | 0.985 | -0.09 |
| 3-0 | 175.14 | 178 | 1.016 | 0.22 |
| 3-1 | 188.01 | 166 | 0.883 | -1.65 |
| 3-2 | 109.44 | 138 | 1.261 | 2.77 |
| 3-3 | 46.45 | 54 | 1.163 | 1.12 |
| 3-4 | 15.92 | 13 | 0.817 | -0.73 |
| 4-0 | 80.2 | 85 | 1.06 | 0.55 |
| 4-1 | 81.33 | 75 | 0.922 | -0.71 |
| 4-2 | 44.83 | 50 | 1.115 | 0.78 |
| 4-3 | 18.49 | 13 | 0.703 | -1.28 |
| 4-4 | 7.28 | 7 | 0.962 | -0.1 |
| other | 209.21 | 203 | 0.97 | -0.45 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 300.49 | 315 | 0.87 |
| 1 | 732.17 | 760 | 1.13 |
| 2 | 1035.24 | 996 | -1.4 |
| 3 | 937.21 | 909 | -1.04 |
| 4 | 663.23 | 670 | 0.29 |
| 5 | 381.34 | 402 | 1.11 |
| 6+ | 326.32 | 324 | -0.13 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 801.37 | 823 | 0.85 |
| draw 2-2+ | 272.94 | 309 | 2.25 |
| home by 1 | 888.12 | 939 | 1.91 |
| home by 2 | 552.75 | 504 | -2.22 |
| home by 3 | 274.63 | 265 | -0.6 |
| home by 4+ | 190.19 | 188 | -0.16 |
| away by 1 | 739.7 | 705 | -1.4 |
| away by 2 | 390.85 | 367 | -1.26 |
| away by 3 | 167.22 | 167 | -0.02 |
| away by 4+ | 98.22 | 109 | 1.1 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 536 | 0.2735 | 0.2164 | -2.97 |
| 0.3–0.4 | 2540 | 0.3496 | 0.3421 | -0.8 |
| 0.4–0.5 | 867 | 0.4388 | 0.4175 | -1.26 |
| 0.5–1.0 | 433 | 0.5976 | 0.5843 | -0.57 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1252 expected, 0.1243 observed
* top 3: 0.3293 expected, 0.3309 observed
* top 5: 0.4926 expected, 0.4909 observed
* top 7: 0.6211 expected, 0.6149 observed
* top 10: 0.7597 expected, 0.766 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3316 | 3.02632 | 0.20059 | 0.4849 / 0.5001 | 0.06712 / 0.06995 | 270266 |
| v47_calibrated | 3316 | 3.02632 | 0.20059 | 0.4849 / 0.5001 | 0.06712 / 0.06995 | 270266 |
| v49_smoothed_v51_base | 3316 | 2.94133 | 0.20063 | 0.4819 / 0.4915 | 0.06676 / 0.06643 | 270266 |
| dixon_coles | 3316 | 2.93904 | 0.20071 | 0.4819 / 0.4834 | 0.06604 / 0.06319 | 270266 |
| bivariate_poisson | 3316 | 2.94166 | 0.20048 | 0.4795 / 0.4911 | 0.06455 / 0.06452 | 270266 |
| neg_binomial_dc | 3316 | 2.93922 | 0.2007 | 0.4798 / 0.4828 | 0.06635 / 0.06346 | 270266 |
| cell_recalibration | 3316 | 2.94377 | 0.20071 | 0.4798 / 0.4964 | 0.0635 / 0.06769 | 270266 |
| cell_recalibration_by_total_ml | 3316 | 2.94502 | 0.20079 | 0.4828 / 0.4959 | 0.06305 / 0.069 | 270266 |
| league_total_hierarchical | 3316 | 2.95092 | 0.20068 | 0.4828 / 0.5019 | 0.06448 / 0.06921 | 270266 |
| subset_v51_base | 2350 | 2.94691 | 0.20177 | 0.4796 / 0.4887 | 0.06263 / 0.06483 | 157551 |
| v51_pooled_bugfix | 2350 | 2.94702 | 0.20178 | 0.4817 / 0.4889 | 0.0627 / 0.06458 | 157551 |
| history_poisson_only | 2279 | 2.99602 | 0.21045 | 0.4524 / 0.4932 | 0.05561 / 0.06526 | 153432 |
| elo_only | 2279 | 2.99952 | 0.21381 | 0.4555 / 0.4796 | 0.05406 / 0.06247 | 153432 |
| venue_only | 2277 | 3.02653 | 0.21225 | 0.4638 / 0.5059 | 0.05304 / 0.06999 | 153110 |
| form_only | 2279 | 3.06854 | 0.21851 | 0.441 / 0.5043 | 0.04934 / 0.06943 | 153432 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0793 (-0.1221 to -0.0416), 25 days; Bet 1 +0.12 (-0.01 to +0.25), 25 days
* v47_calibrated: log loss -0.0793 (-0.1221 to -0.0416), 25 days; Bet 1 +0.12 (-0.01 to +0.25), 25 days
* dixon_coles: log loss +0.0020 (-0.0006 to +0.0046), 25 days; Bet 1 -0.00 (-0.14 to +0.12), 25 days
* bivariate_poisson: log loss -0.0019 (-0.0062 to +0.0022), 25 days; Bet 1 -0.15 (-0.32 to -0.00), 25 days
* neg_binomial_dc: log loss +0.0021 (-0.0006 to +0.0047), 25 days; Bet 1 -0.04 (-0.23 to +0.13), 25 days
* cell_recalibration: log loss -0.0018 (-0.0060 to +0.0021), 25 days; Bet 1 -0.06 (-0.31 to +0.22), 25 days
* cell_recalibration_by_total_ml: log loss -0.0041 (-0.0072 to -0.0009), 25 days; Bet 1 -0.17 (-0.45 to +0.08), 25 days
* league_total_hierarchical: log loss -0.0125 (-0.0212 to -0.0050), 25 days; Bet 1 -0.06 (-0.38 to +0.27), 25 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0017 (-0.0050 to +0.0012), 25 days; Bet 1 +0.12 (-0.08 to +0.34), 25 days
* history_poisson_only (games with V51 evidence only): log loss -0.0684 (-0.1013 to -0.0389), 25 days; Bet 1 +0.69 (-0.38 to +1.93), 13 days
* elo_only (games with V51 evidence only): log loss -0.0717 (-0.1068 to -0.0414), 25 days; Bet 1 +0.49 (-0.69 to +1.79), 13 days
* venue_only (games with V51 evidence only): log loss -0.0957 (-0.1326 to -0.0644), 25 days; Bet 1 +0.48 (-0.66 to +1.73), 12 days
* form_only (games with V51 evidence only): log loss -0.1571 (-0.2033 to -0.1178), 25 days; Bet 1 -0.60 (-1.74 to +0.79), 13 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 526 | 2.94184 | 0.19677 | 0.5323 / 0.5217 | 0.06655 / 0.07401 | 27440 |
| v47_calibrated | 526 | 2.94184 | 0.19677 | 0.5323 / 0.5217 | 0.06655 / 0.07401 | 27440 |
| v49_smoothed_v51_base | 526 | 2.86342 | 0.19683 | 0.5323 / 0.5143 | 0.0687 / 0.07092 | 27440 |
| dixon_coles | 526 | 2.86185 | 0.19692 | 0.5285 / 0.5073 | 0.06979 / 0.06803 | 27440 |
| bivariate_poisson | 526 | 2.86591 | 0.19677 | 0.5304 / 0.5138 | 0.06385 / 0.06967 | 27440 |
| neg_binomial_dc | 526 | 2.86266 | 0.19695 | 0.5285 / 0.5075 | 0.07044 / 0.0684 | 27440 |
| cell_recalibration | 526 | 2.86691 | 0.19692 | 0.5285 / 0.5153 | 0.06327 / 0.0724 | 27440 |
| cell_recalibration_by_total_ml | 526 | 2.87275 | 0.19713 | 0.5152 / 0.5148 | 0.05918 / 0.07327 | 27440 |
| league_total_hierarchical | 526 | 2.86556 | 0.19695 | 0.5266 / 0.5163 | 0.06687 / 0.07206 | 27440 |
| subset_v51_base | 519 | 2.86675 | 0.19754 | 0.5318 / 0.514 | 0.06886 / 0.07092 | 27373 |
| v51_pooled_bugfix | 519 | 2.86883 | 0.19818 | 0.5279 / 0.5137 | 0.06696 / 0.0708 | 27373 |
| history_poisson_only | 519 | 2.90363 | 0.20577 | 0.4875 / 0.511 | 0.06937 / 0.06947 | 27373 |
| elo_only | 519 | 2.91743 | 0.21164 | 0.4971 / 0.5055 | 0.06411 / 0.0687 | 27373 |
| venue_only | 519 | 2.92948 | 0.20594 | 0.4894 / 0.5233 | 0.06817 / 0.07477 | 27373 |
| form_only | 519 | 2.94641 | 0.20849 | 0.474 / 0.5197 | 0.05673 / 0.07444 | 27373 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0537 (-0.1344 to +0.0025), 7 days; Bet 1 +0.11 (-0.34 to +0.66), 7 days
* v47_calibrated: log loss -0.0537 (-0.1344 to +0.0025), 7 days; Bet 1 +0.11 (-0.34 to +0.66), 7 days
* dixon_coles: log loss -0.0005 (-0.0044 to +0.0034), 7 days; Bet 1 +0.05 (-0.04 to +0.15), 7 days
* bivariate_poisson: log loss -0.0006 (-0.0067 to +0.0057), 7 days; Bet 1 -0.54 (-0.79 to -0.24), 7 days
* neg_binomial_dc: log loss -0.0018 (-0.0066 to +0.0029), 7 days; Bet 1 +0.23 (-0.11 to +0.59), 7 days
* cell_recalibration: log loss +0.0001 (-0.0055 to +0.0066), 7 days; Bet 1 -0.15 (-0.95 to +0.74), 7 days
* cell_recalibration_by_total_ml: log loss -0.0074 (-0.0115 to -0.0007), 7 days; Bet 1 -0.89 (-1.61 to -0.00), 7 days
* league_total_hierarchical: log loss -0.0012 (-0.0130 to +0.0127), 7 days; Bet 1 -0.34 (-1.10 to +0.43), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss +0.0003 (-0.0030 to +0.0036), 7 days; Bet 1 -0.02 (-0.26 to +0.22), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0236 (-0.0548 to +0.0188), 7 days; Bet 1 +0.08 (-1.47 to +1.82), 7 days
* elo_only (games with V51 evidence only): log loss -0.0341 (-0.0692 to +0.0087), 7 days; Bet 1 -0.62 (-2.32 to +0.91), 7 days
* venue_only (games with V51 evidence only): log loss -0.0613 (-0.1129 to -0.0022), 7 days; Bet 1 -0.75 (-2.83 to +1.16), 7 days
* form_only (games with V51 evidence only): log loss -0.0650 (-0.0965 to -0.0316), 7 days; Bet 1 -0.58 (-1.86 to +0.72), 7 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3842 | 3.01476 | 0.20007 | 0.4914 / 0.503 | 0.06707 / 0.07032 | 297706 |
| v47_calibrated | 3842 | 3.01476 | 0.20007 | 0.4914 / 0.503 | 0.06707 / 0.07032 | 297706 |
| v49_smoothed_v51_base | 3842 | 2.93066 | 0.20011 | 0.4888 / 0.4946 | 0.06694 / 0.06685 | 297706 |
| dixon_coles | 3842 | 2.92847 | 0.20019 | 0.4883 / 0.4867 | 0.06638 / 0.06363 | 297706 |
| bivariate_poisson | 3842 | 2.93129 | 0.19997 | 0.4865 / 0.4942 | 0.06448 / 0.065 | 297706 |
| neg_binomial_dc | 3842 | 2.92874 | 0.20019 | 0.4865 / 0.4861 | 0.06672 / 0.06392 | 297706 |
| cell_recalibration | 3842 | 2.93325 | 0.2002 | 0.4865 / 0.499 | 0.06348 / 0.06813 | 297706 |
| cell_recalibration_by_total_ml | 3842 | 2.93512 | 0.20029 | 0.4872 / 0.4985 | 0.06269 / 0.06939 | 297706 |
| league_total_hierarchical | 3842 | 2.93923 | 0.20017 | 0.4888 / 0.5039 | 0.0647 / 0.06947 | 297706 |
| subset_v51_base | 2869 | 2.93241 | 0.201 | 0.489 / 0.4933 | 0.06356 / 0.06573 | 184924 |
| v51_pooled_bugfix | 2869 | 2.93287 | 0.20113 | 0.4901 / 0.4934 | 0.06333 / 0.0655 | 184924 |
| history_poisson_only | 2798 | 2.97888 | 0.20958 | 0.4589 / 0.4965 | 0.0577 / 0.06589 | 180805 |
| elo_only | 2798 | 2.98429 | 0.2134 | 0.4632 / 0.4844 | 0.05558 / 0.06341 | 180805 |
| venue_only | 2796 | 3.00851 | 0.21108 | 0.4685 / 0.5091 | 0.05533 / 0.07071 | 180483 |
| form_only | 2798 | 3.04589 | 0.21666 | 0.4471 / 0.5071 | 0.05046 / 0.07019 | 180805 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0737 (-0.1109 to -0.0401), 32 days; Bet 1 +0.12 (-0.02 to +0.27), 32 days
* v47_calibrated: log loss -0.0737 (-0.1109 to -0.0401), 32 days; Bet 1 +0.12 (-0.02 to +0.27), 32 days
* dixon_coles: log loss +0.0015 (-0.0009 to +0.0037), 32 days; Bet 1 +0.01 (-0.10 to +0.11), 32 days
* bivariate_poisson: log loss -0.0016 (-0.0052 to +0.0018), 32 days; Bet 1 -0.24 (-0.39 to -0.09), 32 days
* neg_binomial_dc: log loss +0.0012 (-0.0012 to +0.0036), 32 days; Bet 1 +0.02 (-0.15 to +0.18), 32 days
* cell_recalibration: log loss -0.0014 (-0.0048 to +0.0020), 32 days; Bet 1 -0.08 (-0.34 to +0.21), 32 days
* cell_recalibration_by_total_ml: log loss -0.0048 (-0.0076 to -0.0018), 32 days; Bet 1 -0.33 (-0.64 to -0.04), 32 days
* league_total_hierarchical: log loss -0.0100 (-0.0176 to -0.0031), 32 days; Bet 1 -0.12 (-0.42 to +0.19), 32 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0013 (-0.0039 to +0.0011), 32 days; Bet 1 +0.08 (-0.08 to +0.27), 32 days
* history_poisson_only (games with V51 evidence only): log loss -0.0586 (-0.0856 to -0.0342), 32 days; Bet 1 +0.48 (-0.43 to +1.42), 20 days
* elo_only (games with V51 evidence only): log loss -0.0635 (-0.0913 to -0.0377), 32 days; Bet 1 +0.10 (-0.90 to +1.11), 20 days
* venue_only (games with V51 evidence only): log loss -0.0882 (-0.1202 to -0.0601), 32 days; Bet 1 +0.03 (-1.07 to +1.08), 19 days
* form_only (games with V51 evidence only): log loss -0.1370 (-0.1752 to -0.1037), 32 days; Bet 1 -0.59 (-1.46 to +0.41), 20 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 62409 | 4108 | 0.06582 | 0.06577 | +0.00 (+0.00 to +0.00), 33 days |
| calibrated_ranking (V47 grid) | development | 62409 | 4137 | 0.06629 | 0.06569 | -0.01 (-0.16 to +0.13), 33 days |
| uncertainty_adjusted | development | 62409 | 4061 | 0.06507 | 0.0653 | -0.08 (-0.29 to +0.12), 33 days |
| diversified (cap 2) | development | 62409 | 3910 | 0.06265 | 0.06159 | -0.42 (-0.78 to -0.10), 33 days |
| diversified (cap 3) | development | 62409 | 4144 | 0.0664 | 0.06535 | -0.00 (-0.14 to +0.13), 33 days |
| winning_margin_first | development | 62409 | 3997 | 0.06405 | 0.06335 | -0.15 (-0.50 to +0.19), 33 days |
| model_consensus | development | 62409 | 4079 | 0.06536 | 0.06557 | -0.06 (-0.21 to +0.08), 33 days |
| robust_max_min | development | 62409 | 3980 | 0.06377 | 0.06476 | -0.15 (-0.43 to +0.11), 33 days |
| top5_joint (live) | final | 9639 | 873 | 0.09057 | 0.0773 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 9639 | 856 | 0.08881 | 0.07722 | +0.06 (-0.42 to +0.65), 7 days |
| uncertainty_adjusted | final | 9639 | 856 | 0.08881 | 0.07685 | -0.15 (-0.51 to +0.20), 7 days |
| diversified (cap 2) | final | 9639 | 822 | 0.08528 | 0.07268 | -0.82 (-1.46 to -0.18), 7 days |
| diversified (cap 3) | final | 9639 | 883 | 0.09161 | 0.07692 | +0.01 (-0.32 to +0.28), 7 days |
| winning_margin_first | final | 9639 | 840 | 0.08715 | 0.07408 | +0.02 (-0.95 to +1.00), 7 days |
| model_consensus | final | 9639 | 868 | 0.09005 | 0.0771 | -0.03 (-0.32 to +0.24), 7 days |
| robust_max_min | final | 9639 | 855 | 0.0887 | 0.07635 | -0.18 (-0.44 to +0.13), 7 days |
| top5_joint (live) | all | 72048 | 4981 | 0.06913 | 0.06731 | +0.00 (+0.00 to +0.00), 40 days |
| calibrated_ranking (V47 grid) | all | 72048 | 4993 | 0.0693 | 0.06723 | +0.00 (-0.14 to +0.15), 40 days |
| uncertainty_adjusted | all | 72048 | 4917 | 0.06825 | 0.06685 | -0.09 (-0.27 to +0.10), 40 days |
| diversified (cap 2) | all | 72048 | 4732 | 0.06568 | 0.06307 | -0.49 (-0.80 to -0.20), 40 days |
| diversified (cap 3) | all | 72048 | 5027 | 0.06977 | 0.0669 | -0.00 (-0.13 to +0.11), 40 days |
| winning_margin_first | all | 72048 | 4837 | 0.06714 | 0.06478 | -0.12 (-0.45 to +0.21), 40 days |
| model_consensus | all | 72048 | 4947 | 0.06866 | 0.06711 | -0.05 (-0.18 to +0.07), 40 days |
| robust_max_min | all | 72048 | 4835 | 0.06711 | 0.06631 | -0.16 (-0.39 to +0.08), 40 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 29 | 11 | 1 / 2.097 | 4 / 3.752 | 0.0723 | +0.000 (+0.000 to +0.000), 29 days |
| big_v49_rule | final | 3 | 4 | 0 / 0.188 | 0 / 0.337 | 0.0627 | +0.000 (+0.000 to +0.000), 3 days |
| big_no_20_rule | all | 29 | 11 | 0 / 2.17 | 4 / 3.882 | 0.0748 | -0.034 (-0.103 to +0.000), 29 days |
| big_no_20_rule | final | 3 | 4 | 0 / 0.189 | 0 / 0.34 | 0.0631 | +0.000 (+0.000 to +0.000), 3 days |
| world_v49_rule | all | 40 | 0 | 4 / 5.122 | 7 / 9.084 | 0.128 | +0.069 (-0.069 to +0.207), 29 days |
| world_v49_rule | final | 7 | 0 | 0 / 1.006 | 0 / 1.766 | 0.1437 | +0.000 (+0.000 to +0.000), 3 days |
| world_no_20_rule | all | 40 | 0 | 4 / 5.168 | 8 / 9.136 | 0.1292 | +0.069 (-0.069 to +0.207), 29 days |
| world_no_20_rule | final | 7 | 0 | 0 / 1.016 | 0 / 1.774 | 0.1451 | +0.000 (+0.000 to +0.000), 3 days |
| world_8_books | all | 34 | 6 | 4 / 3.452 | 9 / 6.134 | 0.1015 | +0.042 (-0.083 to +0.167), 24 days |
| world_8_books | final | 6 | 1 | 1 / 0.685 | 2 / 1.22 | 0.1142 | +0.000 (+0.000 to +0.000), 2 days |
| world_reliability | all | 40 | 0 | 3 / 4.987 | 7 / 8.861 | 0.1247 | +0.034 (-0.069 to +0.138), 29 days |
| world_reliability | final | 7 | 0 | 0 / 0.967 | 0 / 1.707 | 0.1382 | +0.000 (+0.000 to +0.000), 3 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 40 | 0.1 | 0.12804 | -2.80 (-10.62 to +7.33), 40 days |
| ranks 2-10 | 360 | 0.11944 | 0.11749 | +0.20 (-4.05 to +4.57), 40 days |
| ranks 11-100 | 3566 | 0.09703 | 0.09959 | -0.27 (-2.14 to +1.71), 40 days |
| rank 101+ | 256803 | 0.06795 | 0.06583 | +0.78 (-0.15 to +1.76), 39 days |

