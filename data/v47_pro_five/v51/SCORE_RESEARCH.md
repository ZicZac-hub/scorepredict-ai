# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3896 (2026-11-19 to 2026-12-22). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3896 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 263.04 | 276 | 1.049 | 0.83 |
| 0-1 | 291.52 | 294 | 1.009 | 0.15 |
| 0-2 | 194.67 | 176 | 0.904 | -1.39 |
| 0-3 | 93.25 | 94 | 1.008 | 0.08 |
| 0-4 | 37.45 | 38 | 1.015 | 0.09 |
| 1-0 | 354.07 | 383 | 1.082 | 1.62 |
| 1-1 | 445.52 | 447 | 1.003 | 0.07 |
| 1-2 | 266.9 | 234 | 0.877 | -2.09 |
| 1-3 | 119.53 | 116 | 0.97 | -0.33 |
| 1-4 | 44.58 | 42 | 0.942 | -0.39 |
| 2-0 | 279.19 | 251 | 0.899 | -1.76 |
| 2-1 | 320.17 | 320 | 0.999 | -0.01 |
| 2-2 | 196.67 | 223 | 1.134 | 1.93 |
| 2-3 | 82.97 | 80 | 0.964 | -0.33 |
| 2-4 | 29.21 | 30 | 1.027 | 0.15 |
| 3-0 | 156.37 | 157 | 1.004 | 0.05 |
| 3-1 | 169.03 | 151 | 0.893 | -1.42 |
| 3-2 | 98.75 | 129 | 1.306 | 3.09 |
| 3-3 | 41.99 | 52 | 1.238 | 1.55 |
| 3-4 | 14.37 | 11 | 0.766 | -0.89 |
| 4-0 | 71.82 | 79 | 1.1 | 0.86 |
| 4-1 | 73.3 | 70 | 0.955 | -0.39 |
| 4-2 | 40.55 | 45 | 1.11 | 0.7 |
| 4-3 | 16.74 | 12 | 0.717 | -1.16 |
| 4-4 | 6.59 | 6 | 0.91 | -0.23 |
| other | 187.74 | 180 | 0.959 | -0.59 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 263.04 | 276 | 0.83 |
| 1 | 645.59 | 677 | 1.35 |
| 2 | 919.38 | 874 | -1.71 |
| 3 | 836.69 | 805 | -1.24 |
| 4 | 594.5 | 607 | 0.56 |
| 5 | 342.7 | 361 | 1.03 |
| 6+ | 294.09 | 296 | 0.12 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 708.55 | 723 | 0.6 |
| draw 2-2+ | 245.64 | 281 | 2.33 |
| home by 1 | 791.18 | 846 | 2.18 |
| home by 2 | 494.1 | 448 | -2.22 |
| home by 3 | 246.11 | 236 | -0.67 |
| home by 4+ | 171.03 | 168 | -0.24 |
| away by 1 | 657.0 | 622 | -1.5 |
| away by 2 | 347.29 | 327 | -1.14 |
| away by 3 | 148.41 | 146 | -0.2 |
| away by 4+ | 86.68 | 99 | 1.34 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 440 | 0.275 | 0.225 | -2.35 |
| 0.3–0.4 | 2293 | 0.3495 | 0.3415 | -0.81 |
| 0.4–0.5 | 780 | 0.4387 | 0.4128 | -1.46 |
| 0.5–1.0 | 383 | 0.5977 | 0.5744 | -0.94 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1245 expected, 0.1209 observed
* top 3: 0.3271 expected, 0.326 observed
* top 5: 0.4898 expected, 0.4843 observed
* top 7: 0.6183 expected, 0.6091 observed
* top 10: 0.7574 expected, 0.7621 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2387 | 3.01076 | 0.19847 | 0.4902 / 0.4989 | 0.07255 / 0.07059 | 191818 |
| v47_calibrated | 2387 | 3.01076 | 0.19847 | 0.4902 / 0.4989 | 0.07255 / 0.07059 | 191818 |
| v49_smoothed_v51_base | 2387 | 2.94107 | 0.19858 | 0.4855 / 0.4897 | 0.07189 / 0.06684 | 191818 |
| dixon_coles | 2387 | 2.93847 | 0.19872 | 0.4835 / 0.4812 | 0.07085 / 0.0634 | 191818 |
| bivariate_poisson | 2387 | 2.94248 | 0.19843 | 0.4851 / 0.4889 | 0.0685 / 0.06482 | 191818 |
| neg_binomial_dc | 2387 | 2.93853 | 0.19871 | 0.4818 / 0.4802 | 0.07177 / 0.06358 | 191818 |
| cell_recalibration | 2387 | 2.94484 | 0.19857 | 0.4814 / 0.4962 | 0.06723 / 0.06799 | 191818 |
| cell_recalibration_by_total_ml | 2387 | 2.94587 | 0.19872 | 0.4835 / 0.4955 | 0.06657 / 0.06939 | 191818 |
| league_total_hierarchical | 2387 | 2.94742 | 0.19857 | 0.4851 / 0.5026 | 0.06897 / 0.07051 | 191818 |
| subset_v51_base | 1449 | 2.94651 | 0.19852 | 0.4865 / 0.4851 | 0.07057 / 0.06435 | 79652 |
| v51_pooled_bugfix | 1449 | 2.94752 | 0.19848 | 0.4886 / 0.4856 | 0.07016 / 0.06429 | 79652 |
| history_poisson_only | 1378 | 2.99796 | 0.20886 | 0.4528 / 0.4887 | 0.06328 / 0.06473 | 75525 |
| elo_only | 1378 | 3.00365 | 0.21243 | 0.4514 / 0.4742 | 0.05864 / 0.06165 | 75525 |
| venue_only | 1378 | 3.02543 | 0.21028 | 0.4673 / 0.5015 | 0.05695 / 0.06938 | 75525 |
| form_only | 1378 | 3.06933 | 0.21648 | 0.439 / 0.5033 | 0.057 / 0.0699 | 75525 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0688 (-0.1153 to -0.0260), 19 days; Bet 1 +0.14 (-0.02 to +0.30), 19 days
* v47_calibrated: log loss -0.0688 (-0.1153 to -0.0260), 19 days; Bet 1 +0.14 (-0.02 to +0.30), 19 days
* dixon_coles: log loss +0.0029 (-0.0007 to +0.0059), 19 days; Bet 1 -0.04 (-0.21 to +0.13), 19 days
* bivariate_poisson: log loss -0.0014 (-0.0062 to +0.0030), 19 days; Bet 1 -0.22 (-0.42 to -0.05), 19 days
* neg_binomial_dc: log loss +0.0032 (-0.0001 to +0.0062), 19 days; Bet 1 -0.07 (-0.31 to +0.15), 19 days
* cell_recalibration: log loss -0.0027 (-0.0085 to +0.0025), 19 days; Bet 1 -0.13 (-0.43 to +0.20), 19 days
* cell_recalibration_by_total_ml: log loss -0.0044 (-0.0086 to -0.0003), 19 days; Bet 1 -0.15 (-0.43 to +0.13), 19 days
* league_total_hierarchical: log loss -0.0075 (-0.0147 to -0.0005), 19 days; Bet 1 +0.04 (-0.32 to +0.44), 19 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0023 (-0.0062 to +0.0013), 19 days; Bet 1 +0.07 (-0.19 to +0.35), 19 days
* history_poisson_only (games with V51 evidence only): log loss -0.0719 (-0.1095 to -0.0370), 19 days; Bet 1 +1.22 (-0.18 to +2.87), 7 days
* elo_only (games with V51 evidence only): log loss -0.0760 (-0.1180 to -0.0388), 19 days; Bet 1 +0.19 (-1.20 to +1.96), 7 days
* venue_only (games with V51 evidence only): log loss -0.0995 (-0.1415 to -0.0624), 19 days; Bet 1 +0.92 (-0.46 to +2.40), 7 days
* form_only (games with V51 evidence only): log loss -0.1626 (-0.2172 to -0.1124), 19 days; Bet 1 -0.63 (-1.71 to +0.54), 7 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 975 | 3.06708 | 0.20606 | 0.4687 / 0.5034 | 0.05478 / 0.0685 | 80006 |
| v47_calibrated | 975 | 3.06708 | 0.20606 | 0.4687 / 0.5034 | 0.05478 / 0.0685 | 80006 |
| v49_smoothed_v51_base | 975 | 2.94868 | 0.20595 | 0.4697 / 0.4963 | 0.0551 / 0.06556 | 80006 |
| dixon_coles | 975 | 2.94746 | 0.20587 | 0.4749 / 0.4896 | 0.05512 / 0.06277 | 80006 |
| bivariate_poisson | 975 | 2.94613 | 0.20579 | 0.4636 / 0.4969 | 0.05562 / 0.06391 | 80006 |
| neg_binomial_dc | 975 | 2.94791 | 0.20585 | 0.4718 / 0.4897 | 0.05405 / 0.06328 | 80006 |
| cell_recalibration | 975 | 2.94781 | 0.20622 | 0.4749 / 0.4975 | 0.05431 / 0.06728 | 80006 |
| cell_recalibration_by_total_ml | 975 | 2.94896 | 0.20611 | 0.48 / 0.4973 | 0.05486 / 0.06837 | 80006 |
| league_total_hierarchical | 975 | 2.96477 | 0.20612 | 0.4738 / 0.5002 | 0.05452 / 0.06619 | 80006 |
| subset_v51_base | 945 | 2.95546 | 0.20723 | 0.4646 / 0.4948 | 0.05448 / 0.0654 | 78915 |
| v51_pooled_bugfix | 945 | 2.95572 | 0.20737 | 0.4688 / 0.4944 | 0.05524 / 0.06492 | 78915 |
| history_poisson_only | 945 | 3.00041 | 0.21263 | 0.4497 / 0.4998 | 0.04842 / 0.06582 | 78915 |
| elo_only | 945 | 2.99866 | 0.21556 | 0.4582 / 0.4876 | 0.04994 / 0.06335 | 78915 |
| venue_only | 943 | 3.03751 | 0.21521 | 0.4571 / 0.5123 | 0.04924 / 0.07064 | 78593 |
| form_only | 945 | 3.07037 | 0.22047 | 0.4434 / 0.5055 | 0.04232 / 0.06902 | 78915 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0962 (-0.1829 to -0.0237), 7 days; Bet 1 +0.15 (-0.02 to +0.37), 7 days
* v47_calibrated: log loss -0.0962 (-0.1829 to -0.0237), 7 days; Bet 1 +0.15 (-0.02 to +0.37), 7 days
* dixon_coles: log loss -0.0010 (-0.0040 to +0.0019), 7 days; Bet 1 +0.07 (-0.03 to +0.18), 7 days
* bivariate_poisson: log loss -0.0016 (-0.0106 to +0.0067), 7 days; Bet 1 -0.04 (-0.35 to +0.26), 7 days
* neg_binomial_dc: log loss -0.0016 (-0.0046 to +0.0014), 7 days; Bet 1 +0.03 (-0.11 to +0.18), 7 days
* cell_recalibration: log loss +0.0009 (-0.0006 to +0.0021), 7 days; Bet 1 +0.32 (-0.24 to +0.95), 7 days
* cell_recalibration_by_total_ml: log loss -0.0010 (-0.0059 to +0.0044), 7 days; Bet 1 -0.02 (-0.86 to +0.64), 7 days
* league_total_hierarchical: log loss -0.0204 (-0.0449 to +0.0010), 7 days; Bet 1 -0.11 (-0.79 to +0.53), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0016 (-0.0047 to +0.0012), 7 days; Bet 1 +0.26 (+0.13 to +0.39), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0563 (-0.1026 to -0.0151), 7 days; Bet 1 +0.25 (-0.96 to +1.82), 7 days
* elo_only (games with V51 evidence only): log loss -0.0501 (-0.0980 to -0.0131), 7 days; Bet 1 +0.98 (-0.49 to +2.70), 7 days
* venue_only (games with V51 evidence only): log loss -0.0897 (-0.1426 to -0.0373), 7 days; Bet 1 -0.21 (-1.83 to +1.47), 6 days
* form_only (games with V51 evidence only): log loss -0.1240 (-0.1790 to -0.0820), 7 days; Bet 1 -0.49 (-2.21 to +1.90), 7 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 3362 | 3.02709 | 0.20067 | 0.4839 / 0.5002 | 0.06732 / 0.06998 | 271824 |
| v47_calibrated | 3362 | 3.02709 | 0.20067 | 0.4839 / 0.5002 | 0.06732 / 0.06998 | 271824 |
| v49_smoothed_v51_base | 3362 | 2.94328 | 0.20072 | 0.481 / 0.4916 | 0.06694 / 0.06646 | 271824 |
| dixon_coles | 3362 | 2.94108 | 0.20079 | 0.481 / 0.4836 | 0.06622 / 0.06321 | 271824 |
| bivariate_poisson | 3362 | 2.94354 | 0.20057 | 0.4789 / 0.4912 | 0.06471 / 0.06455 | 271824 |
| neg_binomial_dc | 3362 | 2.94125 | 0.20078 | 0.4789 / 0.483 | 0.06655 / 0.06349 | 271824 |
| cell_recalibration | 3362 | 2.9457 | 0.20079 | 0.4795 / 0.4966 | 0.06343 / 0.06778 | 271824 |
| cell_recalibration_by_total_ml | 3362 | 2.94676 | 0.20086 | 0.4825 / 0.496 | 0.06312 / 0.06909 | 271824 |
| league_total_hierarchical | 3362 | 2.95245 | 0.20076 | 0.4819 / 0.5019 | 0.06472 / 0.06924 | 271824 |
| subset_v51_base | 2394 | 2.95004 | 0.20196 | 0.4779 / 0.4889 | 0.06256 / 0.06488 | 158567 |
| v51_pooled_bugfix | 2394 | 2.95076 | 0.20199 | 0.4808 / 0.4891 | 0.06273 / 0.0646 | 158567 |
| history_poisson_only | 2323 | 2.99896 | 0.21039 | 0.4516 / 0.4932 | 0.05569 / 0.06529 | 154440 |
| elo_only | 2323 | 3.00162 | 0.2137 | 0.4542 / 0.4797 | 0.0542 / 0.06252 | 154440 |
| venue_only | 2321 | 3.03034 | 0.21229 | 0.4632 / 0.5059 | 0.05302 / 0.07002 | 154118 |
| form_only | 2323 | 3.06975 | 0.2181 | 0.4408 / 0.5042 | 0.0495 / 0.06945 | 154440 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0762 (-0.1191 to -0.0383), 26 days; Bet 1 +0.14 (+0.02 to +0.27), 26 days
* v47_calibrated: log loss -0.0762 (-0.1191 to -0.0383), 26 days; Bet 1 +0.14 (+0.02 to +0.27), 26 days
* dixon_coles: log loss +0.0018 (-0.0008 to +0.0043), 26 days; Bet 1 -0.01 (-0.14 to +0.11), 26 days
* bivariate_poisson: log loss -0.0015 (-0.0056 to +0.0026), 26 days; Bet 1 -0.17 (-0.34 to -0.01), 26 days
* neg_binomial_dc: log loss +0.0019 (-0.0007 to +0.0043), 26 days; Bet 1 -0.04 (-0.23 to +0.12), 26 days
* cell_recalibration: log loss -0.0017 (-0.0058 to +0.0021), 26 days; Bet 1 -0.01 (-0.29 to +0.29), 26 days
* cell_recalibration_by_total_ml: log loss -0.0035 (-0.0069 to -0.0001), 26 days; Bet 1 -0.11 (-0.40 to +0.16), 26 days
* league_total_hierarchical: log loss -0.0110 (-0.0196 to -0.0029), 26 days; Bet 1 -0.00 (-0.31 to +0.33), 26 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0021 (-0.0052 to +0.0006), 26 days; Bet 1 +0.12 (-0.08 to +0.34), 26 days
* history_poisson_only (games with V51 evidence only): log loss -0.0677 (-0.0988 to -0.0385), 26 days; Bet 1 +0.73 (-0.25 to +1.84), 14 days
* elo_only (games with V51 evidence only): log loss -0.0690 (-0.1021 to -0.0394), 26 days; Bet 1 +0.58 (-0.52 to +1.79), 14 days
* venue_only (games with V51 evidence only): log loss -0.0968 (-0.1334 to -0.0653), 26 days; Bet 1 +0.40 (-0.65 to +1.55), 13 days
* form_only (games with V51 evidence only): log loss -0.1522 (-0.1953 to -0.1130), 26 days; Bet 1 -0.56 (-1.63 to +0.77), 14 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 51780 | 3427 | 0.06618 | 0.06532 | +0.00 (+0.00 to +0.00), 27 days |
| calibrated_ranking (V47 grid) | development | 51780 | 3459 | 0.0668 | 0.06524 | -0.02 (-0.20 to +0.16), 27 days |
| uncertainty_adjusted | development | 51780 | 3375 | 0.06518 | 0.06483 | -0.10 (-0.35 to +0.13), 27 days |
| diversified (cap 2) | development | 51780 | 3199 | 0.06178 | 0.06116 | -0.58 (-0.97 to -0.22), 27 days |
| diversified (cap 3) | development | 51780 | 3449 | 0.06661 | 0.0649 | -0.03 (-0.19 to +0.12), 27 days |
| winning_margin_first | development | 51780 | 3265 | 0.06306 | 0.06293 | -0.32 (-0.71 to +0.05), 27 days |
| model_consensus | development | 51780 | 3385 | 0.06537 | 0.06512 | -0.10 (-0.27 to +0.07), 27 days |
| robust_max_min | development | 51780 | 3307 | 0.06387 | 0.06427 | -0.17 (-0.49 to +0.15), 27 days |
| top5_joint (live) | final | 11332 | 703 | 0.06204 | 0.06819 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 11332 | 710 | 0.06265 | 0.06814 | +0.13 (-0.04 to +0.34), 7 days |
| uncertainty_adjusted | final | 11332 | 697 | 0.06151 | 0.06783 | -0.06 (-0.25 to +0.14), 7 days |
| diversified (cap 2) | final | 11332 | 717 | 0.06327 | 0.06396 | +0.11 (-0.29 to +0.56), 7 days |
| diversified (cap 3) | final | 11332 | 719 | 0.06345 | 0.06784 | +0.13 (-0.08 to +0.30), 7 days |
| winning_margin_first | final | 11332 | 761 | 0.06715 | 0.06555 | +0.75 (+0.17 to +1.23), 7 days |
| model_consensus | final | 11332 | 698 | 0.0616 | 0.06802 | -0.05 (-0.21 to +0.09), 7 days |
| robust_max_min | final | 11332 | 688 | 0.06071 | 0.06738 | -0.14 (-0.46 to +0.16), 7 days |
| top5_joint (live) | all | 63112 | 4130 | 0.06544 | 0.06584 | +0.00 (+0.00 to +0.00), 34 days |
| calibrated_ranking (V47 grid) | all | 63112 | 4169 | 0.06606 | 0.06576 | +0.01 (-0.13 to +0.16), 34 days |
| uncertainty_adjusted | all | 63112 | 4072 | 0.06452 | 0.06537 | -0.10 (-0.30 to +0.11), 34 days |
| diversified (cap 2) | all | 63112 | 3916 | 0.06205 | 0.06166 | -0.43 (-0.78 to -0.12), 34 days |
| diversified (cap 3) | all | 63112 | 4168 | 0.06604 | 0.06543 | +0.00 (-0.12 to +0.13), 34 days |
| winning_margin_first | all | 63112 | 4026 | 0.06379 | 0.0634 | -0.10 (-0.45 to +0.25), 34 days |
| model_consensus | all | 63112 | 4083 | 0.06469 | 0.06564 | -0.09 (-0.23 to +0.05), 34 days |
| robust_max_min | all | 63112 | 3995 | 0.0633 | 0.06483 | -0.16 (-0.43 to +0.11), 34 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 27 | 7 | 1 / 1.96 | 4 / 3.505 | 0.0726 | +0.000 (+0.000 to +0.000), 27 days |
| big_v49_rule | final | 5 | 2 | 0 / 0.328 | 0 / 0.582 | 0.0656 | +0.000 (+0.000 to +0.000), 5 days |
| big_no_20_rule | all | 27 | 7 | 0 / 2.031 | 4 / 3.631 | 0.0752 | -0.037 (-0.111 to +0.000), 27 days |
| big_no_20_rule | final | 5 | 2 | 0 / 0.364 | 0 / 0.644 | 0.0727 | +0.000 (+0.000 to +0.000), 5 days |
| world_v49_rule | all | 34 | 0 | 4 / 4.236 | 7 / 7.535 | 0.1246 | +0.074 (-0.074 to +0.222), 27 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.938 | 0 / 1.664 | 0.1341 | +0.000 (+0.000 to +0.000), 5 days |
| world_no_20_rule | all | 34 | 0 | 4 / 4.276 | 8 / 7.578 | 0.1258 | +0.074 (-0.074 to +0.222), 27 days |
| world_no_20_rule | final | 7 | 0 | 1 / 0.956 | 2 / 1.678 | 0.1366 | +0.200 (+0.000 to +0.600), 5 days |
| world_8_books | all | 28 | 6 | 3 / 2.767 | 7 / 4.915 | 0.0988 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 2 | 5 | 0 / 0.205 | 1 / 0.36 | 0.1023 | – |
| world_reliability | all | 34 | 0 | 3 / 4.134 | 7 / 7.353 | 0.1216 | +0.037 (-0.074 to +0.185), 27 days |
| world_reliability | final | 7 | 0 | 0 / 0.928 | 0 / 1.649 | 0.1326 | +0.000 (+0.000 to +0.000), 5 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 34 | 0.11765 | 0.1246 | -0.69 (-9.81 to +10.96), 34 days |
| ranks 2-10 | 306 | 0.12092 | 0.11384 | +0.71 (-3.75 to +5.63), 34 days |
| ranks 11-100 | 3026 | 0.09286 | 0.09613 | -0.34 (-2.37 to +1.65), 34 days |
| rank 101+ | 237328 | 0.06785 | 0.0655 | +0.46 (-0.52 to +1.49), 33 days |

