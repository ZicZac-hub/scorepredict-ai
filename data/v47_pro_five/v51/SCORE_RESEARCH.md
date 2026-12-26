# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 4101 (2026-11-19 to 2026-12-26). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

4101 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 280.83 | 291 | 1.036 | 0.63 |
| 0-1 | 309.82 | 316 | 1.02 | 0.37 |
| 0-2 | 206.28 | 183 | 0.887 | -1.68 |
| 0-3 | 98.67 | 100 | 1.013 | 0.14 |
| 0-4 | 39.61 | 40 | 1.01 | 0.06 |
| 1-0 | 375.15 | 408 | 1.088 | 1.79 |
| 1-1 | 469.61 | 472 | 1.005 | 0.12 |
| 1-2 | 280.47 | 249 | 0.888 | -1.95 |
| 1-3 | 125.45 | 118 | 0.941 | -0.68 |
| 1-4 | 46.8 | 44 | 0.94 | -0.41 |
| 2-0 | 294.21 | 269 | 0.914 | -1.54 |
| 2-1 | 335.42 | 332 | 0.99 | -0.2 |
| 2-2 | 205.39 | 234 | 1.139 | 2.05 |
| 2-3 | 86.54 | 85 | 0.982 | -0.17 |
| 2-4 | 30.47 | 31 | 1.017 | 0.1 |
| 3-0 | 164.25 | 164 | 0.998 | -0.02 |
| 3-1 | 176.38 | 156 | 0.884 | -1.58 |
| 3-2 | 102.7 | 133 | 1.295 | 3.03 |
| 3-3 | 43.6 | 54 | 1.238 | 1.59 |
| 3-4 | 14.93 | 12 | 0.804 | -0.76 |
| 4-0 | 75.35 | 83 | 1.102 | 0.9 |
| 4-1 | 76.34 | 72 | 0.943 | -0.5 |
| 4-2 | 42.07 | 48 | 1.141 | 0.92 |
| 4-3 | 17.35 | 12 | 0.692 | -1.29 |
| 4-4 | 6.84 | 6 | 0.878 | -0.32 |
| other | 196.46 | 189 | 0.962 | -0.56 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 280.83 | 291 | 0.63 |
| 1 | 684.97 | 724 | 1.63 |
| 2 | 970.11 | 924 | -1.69 |
| 3 | 878.81 | 845 | -1.29 |
| 4 | 622.18 | 631 | 0.38 |
| 5 | 357.74 | 378 | 1.12 |
| 6+ | 306.36 | 308 | 0.1 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 750.44 | 763 | 0.51 |
| draw 2-2+ | 256.22 | 294 | 2.44 |
| home by 1 | 832.13 | 887 | 2.13 |
| home by 2 | 518.18 | 474 | -2.08 |
| home by 3 | 257.64 | 248 | -0.62 |
| home by 4+ | 179.18 | 176 | -0.24 |
| away by 1 | 693.05 | 665 | -1.17 |
| away by 2 | 366.23 | 337 | -1.6 |
| away by 3 | 156.51 | 154 | -0.2 |
| away by 4+ | 91.42 | 103 | 1.23 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 494 | 0.2741 | 0.2126 | -3.07 |
| 0.3–0.4 | 2390 | 0.3494 | 0.3397 | -0.99 |
| 0.4–0.5 | 812 | 0.4389 | 0.4175 | -1.23 |
| 0.5–1.0 | 405 | 0.5985 | 0.5827 | -0.66 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.125 expected, 0.1239 observed
* top 3: 0.3289 expected, 0.3304 observed
* top 5: 0.4921 expected, 0.4894 observed
* top 7: 0.6207 expected, 0.614 observed
* top 10: 0.7594 expected, 0.7647 observed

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
| market_plain | 859 | 3.00099 | 0.20439 | 0.5146 / 0.5149 | 0.05843 / 0.06969 | 71662 |
| v47_calibrated | 859 | 3.00099 | 0.20439 | 0.5146 / 0.5149 | 0.05843 / 0.06969 | 71662 |
| v49_smoothed_v51_base | 859 | 2.88922 | 0.20433 | 0.5099 / 0.5075 | 0.05935 / 0.06667 | 71662 |
| dixon_coles | 859 | 2.88626 | 0.2043 | 0.5134 / 0.5004 | 0.05932 / 0.06381 | 71662 |
| bivariate_poisson | 859 | 2.8815 | 0.20419 | 0.5064 / 0.5081 | 0.05953 / 0.06507 | 71662 |
| neg_binomial_dc | 859 | 2.88707 | 0.20428 | 0.5122 / 0.5006 | 0.05829 / 0.06432 | 71662 |
| cell_recalibration | 859 | 2.88853 | 0.20461 | 0.5087 / 0.509 | 0.05774 / 0.06842 | 71662 |
| cell_recalibration_by_total_ml | 859 | 2.89186 | 0.20459 | 0.5099 / 0.5083 | 0.05811 / 0.06952 | 71662 |
| league_total_hierarchical | 859 | 2.89932 | 0.20434 | 0.5111 / 0.5097 | 0.05914 / 0.067 | 71662 |
| subset_v51_base | 842 | 2.89833 | 0.20492 | 0.5059 / 0.5055 | 0.05884 / 0.06651 | 71174 |
| v51_pooled_bugfix | 842 | 2.89783 | 0.20519 | 0.5 / 0.5035 | 0.05946 / 0.06543 | 71174 |
| history_poisson_only | 842 | 2.92805 | 0.21266 | 0.4834 / 0.5153 | 0.05193 / 0.06872 | 71174 |
| elo_only | 842 | 2.93214 | 0.21514 | 0.4822 / 0.4978 | 0.05179 / 0.06444 | 71174 |
| venue_only | 841 | 2.96748 | 0.21645 | 0.4851 / 0.5259 | 0.05129 / 0.07257 | 70852 |
| form_only | 842 | 2.97164 | 0.21528 | 0.4727 / 0.5169 | 0.04707 / 0.0705 | 71174 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0737 (-0.1567 to -0.0087), 7 days; Bet 1 +0.15 (-0.30 to +0.68), 7 days
* v47_calibrated: log loss -0.0737 (-0.1567 to -0.0087), 7 days; Bet 1 +0.15 (-0.30 to +0.68), 7 days
* dixon_coles: log loss +0.0002 (-0.0037 to +0.0041), 7 days; Bet 1 +0.03 (-0.05 to +0.13), 7 days
* bivariate_poisson: log loss +0.0046 (-0.0017 to +0.0098), 7 days; Bet 1 -0.29 (-0.64 to +0.06), 7 days
* neg_binomial_dc: log loss -0.0010 (-0.0062 to +0.0035), 7 days; Bet 1 +0.15 (-0.22 to +0.54), 7 days
* cell_recalibration: log loss +0.0017 (-0.0034 to +0.0072), 7 days; Bet 1 -0.14 (-0.95 to +0.76), 7 days
* cell_recalibration_by_total_ml: log loss -0.0050 (-0.0101 to +0.0015), 7 days; Bet 1 -0.69 (-1.48 to +0.22), 7 days
* league_total_hierarchical: log loss -0.0032 (-0.0155 to +0.0104), 7 days; Bet 1 -0.03 (-0.53 to +0.53), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss +0.0003 (-0.0028 to +0.0038), 7 days; Bet 1 +0.17 (-0.02 to +0.34), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0259 (-0.0664 to +0.0248), 7 days; Bet 1 -0.85 (-2.61 to +1.26), 7 days
* elo_only (games with V51 evidence only): log loss -0.0302 (-0.0644 to +0.0110), 7 days; Bet 1 -0.85 (-2.49 to +0.75), 7 days
* venue_only (games with V51 evidence only): log loss -0.0709 (-0.1239 to -0.0066), 7 days; Bet 1 -1.38 (-3.71 to +1.41), 6 days
* form_only (games with V51 evidence only): log loss -0.0527 (-0.0819 to -0.0214), 7 days; Bet 1 -0.60 (-2.15 to +0.85), 7 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3567 | 3.01916 | 0.20043 | 0.49 / 0.5027 | 0.0679 / 0.07024 | 276049 |
| v47_calibrated | 3567 | 3.01916 | 0.20043 | 0.49 / 0.5027 | 0.0679 / 0.07024 | 276049 |
| v49_smoothed_v51_base | 3567 | 2.93469 | 0.20047 | 0.487 / 0.4942 | 0.06755 / 0.06672 | 276049 |
| dixon_coles | 3567 | 2.93263 | 0.20055 | 0.4867 / 0.4862 | 0.06686 / 0.06347 | 276049 |
| bivariate_poisson | 3567 | 2.93481 | 0.20032 | 0.4856 / 0.4938 | 0.06527 / 0.06484 | 276049 |
| neg_binomial_dc | 3567 | 2.93291 | 0.20054 | 0.485 / 0.4856 | 0.06719 / 0.06375 | 276049 |
| cell_recalibration | 3567 | 2.93691 | 0.20054 | 0.485 / 0.4989 | 0.06423 / 0.068 | 276049 |
| cell_recalibration_by_total_ml | 3567 | 2.93858 | 0.20062 | 0.4867 / 0.4983 | 0.06366 / 0.06928 | 276049 |
| league_total_hierarchical | 3567 | 2.94364 | 0.20054 | 0.4884 / 0.504 | 0.06527 / 0.06946 | 276049 |
| subset_v51_base | 2597 | 2.93762 | 0.20157 | 0.4867 / 0.4926 | 0.06412 / 0.06537 | 163332 |
| v51_pooled_bugfix | 2597 | 2.93825 | 0.20163 | 0.4875 / 0.4924 | 0.06446 / 0.06506 | 163332 |
| history_poisson_only | 2526 | 2.98427 | 0.21001 | 0.4628 / 0.5009 | 0.05644 / 0.06716 | 159213 |
| elo_only | 2526 | 2.98859 | 0.21353 | 0.4616 / 0.4833 | 0.05528 / 0.06297 | 159213 |
| venue_only | 2524 | 3.0098 | 0.21147 | 0.4667 / 0.5103 | 0.05369 / 0.07086 | 158891 |
| form_only | 2526 | 3.04332 | 0.21602 | 0.4493 / 0.5069 | 0.05204 / 0.06973 | 159213 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0754 (-0.1158 to -0.0396), 30 days; Bet 1 +0.14 (-0.01 to +0.30), 30 days
* v47_calibrated: log loss -0.0754 (-0.1158 to -0.0396), 30 days; Bet 1 +0.14 (-0.01 to +0.30), 30 days
* dixon_coles: log loss +0.0015 (-0.0009 to +0.0038), 30 days; Bet 1 +0.00 (-0.11 to +0.11), 30 days
* bivariate_poisson: log loss -0.0012 (-0.0050 to +0.0024), 30 days; Bet 1 -0.21 (-0.37 to -0.06), 30 days
* neg_binomial_dc: log loss +0.0012 (-0.0013 to +0.0037), 30 days; Bet 1 +0.01 (-0.17 to +0.18), 30 days
* cell_recalibration: log loss -0.0012 (-0.0051 to +0.0024), 30 days; Bet 1 -0.06 (-0.36 to +0.25), 30 days
* cell_recalibration_by_total_ml: log loss -0.0044 (-0.0075 to -0.0014), 30 days; Bet 1 -0.30 (-0.62 to +0.02), 30 days
* league_total_hierarchical: log loss -0.0103 (-0.0181 to -0.0030), 30 days; Bet 1 -0.06 (-0.34 to +0.24), 30 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0017 (-0.0046 to +0.0009), 30 days; Bet 1 +0.12 (-0.06 to +0.31), 30 days
* history_poisson_only (games with V51 evidence only): log loss -0.0599 (-0.0881 to -0.0325), 30 days; Bet 1 +0.30 (-0.81 to +1.51), 18 days
* elo_only (games with V51 evidence only): log loss -0.0647 (-0.0946 to -0.0368), 30 days; Bet 1 +0.07 (-1.04 to +1.27), 18 days
* venue_only (games with V51 evidence only): log loss -0.0857 (-0.1169 to -0.0558), 30 days; Bet 1 -0.21 (-1.50 to +1.08), 17 days
* form_only (games with V51 evidence only): log loss -0.1302 (-0.1693 to -0.0954), 30 days; Bet 1 -0.36 (-1.35 to +0.73), 18 days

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
| top5_joint (live) | final | 10641 | 893 | 0.08392 | 0.07444 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 10641 | 879 | 0.08261 | 0.07437 | +0.10 (-0.39 to +0.65), 7 days |
| uncertainty_adjusted | final | 10641 | 869 | 0.08167 | 0.07403 | -0.17 (-0.55 to +0.19), 7 days |
| diversified (cap 2) | final | 10641 | 858 | 0.08063 | 0.06995 | -0.63 (-1.26 to -0.06), 7 days |
| diversified (cap 3) | final | 10641 | 903 | 0.08486 | 0.07408 | -0.00 (-0.30 to +0.26), 7 days |
| winning_margin_first | final | 10641 | 892 | 0.08383 | 0.07175 | +0.13 (-0.84 to +1.08), 7 days |
| model_consensus | final | 10641 | 879 | 0.08261 | 0.07426 | -0.10 (-0.36 to +0.18), 7 days |
| robust_max_min | final | 10641 | 853 | 0.08016 | 0.0736 | -0.34 (-0.54 to -0.16), 7 days |
| top5_joint (live) | all | 68050 | 4715 | 0.06929 | 0.06694 | +0.00 (+0.00 to +0.00), 38 days |
| calibrated_ranking (V47 grid) | all | 68050 | 4737 | 0.06961 | 0.06687 | +0.01 (-0.15 to +0.17), 38 days |
| uncertainty_adjusted | all | 68050 | 4647 | 0.06829 | 0.06648 | -0.10 (-0.28 to +0.09), 38 days |
| diversified (cap 2) | all | 68050 | 4471 | 0.0657 | 0.06273 | -0.49 (-0.82 to -0.21), 38 days |
| diversified (cap 3) | all | 68050 | 4751 | 0.06982 | 0.06654 | -0.01 (-0.14 to +0.11), 38 days |
| winning_margin_first | all | 68050 | 4555 | 0.06694 | 0.06446 | -0.15 (-0.49 to +0.18), 38 days |
| model_consensus | all | 68050 | 4675 | 0.0687 | 0.06675 | -0.07 (-0.19 to +0.06), 38 days |
| robust_max_min | all | 68050 | 4566 | 0.0671 | 0.06594 | -0.18 (-0.42 to +0.05), 38 days |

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
| rank 101+ | 240542 | 0.0682 | 0.06568 | +0.84 (-0.13 to +1.86), 37 days |

