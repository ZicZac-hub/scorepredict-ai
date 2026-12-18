# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3072 (2026-11-19 to 2026-12-18). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3072 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 198.54 | 221 | 1.113 | 1.66 |
| 0-1 | 225.3 | 225 | 0.999 | -0.02 |
| 0-2 | 153.4 | 143 | 0.932 | -0.87 |
| 0-3 | 74.72 | 75 | 1.004 | 0.03 |
| 0-4 | 30.3 | 27 | 0.891 | -0.61 |
| 1-0 | 271.99 | 303 | 1.114 | 1.98 |
| 1-1 | 346.27 | 355 | 1.025 | 0.5 |
| 1-2 | 211.97 | 187 | 0.882 | -1.78 |
| 1-3 | 96.43 | 91 | 0.944 | -0.57 |
| 1-4 | 36.32 | 32 | 0.881 | -0.72 |
| 2-0 | 218.16 | 192 | 0.88 | -1.85 |
| 2-1 | 252.96 | 249 | 0.984 | -0.26 |
| 2-2 | 157.52 | 168 | 1.067 | 0.86 |
| 2-3 | 67.29 | 61 | 0.907 | -0.78 |
| 2-4 | 23.87 | 28 | 1.173 | 0.85 |
| 3-0 | 124.22 | 133 | 1.071 | 0.81 |
| 3-1 | 135.43 | 124 | 0.916 | -1.01 |
| 3-2 | 79.81 | 99 | 1.241 | 2.18 |
| 3-3 | 34.11 | 41 | 1.202 | 1.19 |
| 3-4 | 11.76 | 6 | 0.51 | -1.68 |
| 4-0 | 57.81 | 69 | 1.194 | 1.5 |
| 4-1 | 59.27 | 53 | 0.894 | -0.83 |
| 4-2 | 32.92 | 37 | 1.124 | 0.72 |
| 4-3 | 13.65 | 10 | 0.733 | -0.99 |
| 4-4 | 5.41 | 4 | 0.739 | -0.61 |
| other | 152.58 | 139 | 0.911 | -1.15 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 198.54 | 221 | 1.65 |
| 1 | 497.3 | 528 | 1.5 |
| 2 | 717.83 | 690 | -1.19 |
| 3 | 663.87 | 644 | -0.87 |
| 4 | 477.49 | 479 | 0.08 |
| 5 | 277.52 | 275 | -0.16 |
| 6+ | 239.46 | 235 | -0.3 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 544.81 | 576 | 1.47 |
| draw 2-2+ | 197.37 | 213 | 1.15 |
| home by 1 | 619.61 | 662 | 1.91 |
| home by 2 | 390.79 | 354 | -1.99 |
| home by 3 | 196.87 | 194 | -0.21 |
| home by 4+ | 138.46 | 142 | 0.31 |
| away by 1 | 517.36 | 482 | -1.7 |
| away by 2 | 276.84 | 266 | -0.68 |
| away by 3 | 119.68 | 113 | -0.62 |
| away by 4+ | 70.22 | 70 | -0.03 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 196 | 0.2788 | 0.199 | -2.49 |
| 0.3–0.4 | 1933 | 0.3489 | 0.3368 | -1.12 |
| 0.4–0.5 | 622 | 0.439 | 0.4244 | -0.73 |
| 0.5–1.0 | 321 | 0.594 | 0.5763 | -0.65 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1222 expected, 0.126 observed
* top 3: 0.3214 expected, 0.3281 observed
* top 5: 0.4825 expected, 0.487 observed
* top 7: 0.6109 expected, 0.6094 observed
* top 10: 0.7514 expected, 0.7653 observed

By match type (total goals expected / observed are in score_research.json).

## 2. Score models, walk-forward (refitted every day on earlier days)

Bet 1 pair rate: share of every same-day pair of eligible games (4+ bookmakers) whose real combination was in its five most likely lines; days are the unit of uncertainty.

### Development

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 1816 | 3.00261 | 0.19861 | 0.4945 / 0.5 | 0.07455 / 0.07157 | 145988 |
| v47_calibrated | 1816 | 3.00382 | 0.19868 | 0.4945 / 0.4928 | 0.07479 / 0.0688 | 145988 |
| v49_smoothed_v51_base | 1816 | 2.9428 | 0.19879 | 0.4884 / 0.4837 | 0.07375 / 0.06531 | 145988 |
| dixon_coles | 1816 | 2.94003 | 0.19893 | 0.4873 / 0.4754 | 0.07265 / 0.06218 | 145988 |
| bivariate_poisson | 1816 | 2.94411 | 0.19865 | 0.4884 / 0.4828 | 0.07061 / 0.06347 | 145988 |
| neg_binomial_dc | 1816 | 2.93973 | 0.19889 | 0.484 / 0.4751 | 0.07364 / 0.06281 | 145988 |
| cell_recalibration | 1816 | 2.9475 | 0.19889 | 0.4824 / 0.4939 | 0.06853 / 0.06675 | 145988 |
| cell_recalibration_by_total_ml | 1816 | 2.94898 | 0.19897 | 0.4846 / 0.493 | 0.06895 / 0.06839 | 145988 |
| league_total_hierarchical | 1816 | 2.94758 | 0.19879 | 0.4873 / 0.5013 | 0.07181 / 0.07023 | 145988 |
| subset_v51_base | 1768 | 2.93924 | 0.19701 | 0.4921 / 0.4835 | 0.07403 / 0.06532 | 142976 |
| v51_pooled_bugfix | 1768 | 2.94058 | 0.19707 | 0.4949 / 0.4838 | 0.07314 / 0.06537 | 142976 |
| history_poisson_only | 865 | 3.00891 | 0.21191 | 0.4601 / 0.4899 | 0.06506 / 0.06656 | 33923 |
| elo_only | 865 | 3.01431 | 0.21705 | 0.4532 / 0.4653 | 0.06305 / 0.05963 | 33923 |
| venue_only | 865 | 3.02133 | 0.21259 | 0.4566 / 0.4987 | 0.06391 / 0.06988 | 33923 |
| form_only | 865 | 3.07522 | 0.21917 | 0.4416 / 0.499 | 0.05483 / 0.07081 | 33923 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0639 (-0.1204 to -0.0180), 15 days; Bet 1 +0.16 (-0.01 to +0.33), 15 days
* v47_calibrated: log loss -0.0652 (-0.1215 to -0.0189), 15 days; Bet 1 +0.17 (-0.01 to +0.36), 15 days
* dixon_coles: log loss +0.0026 (-0.0014 to +0.0061), 15 days; Bet 1 -0.13 (-0.37 to +0.04), 15 days
* bivariate_poisson: log loss -0.0021 (-0.0073 to +0.0028), 15 days; Bet 1 -0.26 (-0.57 to -0.00), 15 days
* neg_binomial_dc: log loss +0.0030 (-0.0009 to +0.0065), 15 days; Bet 1 -0.17 (-0.49 to +0.11), 15 days
* cell_recalibration: log loss -0.0034 (-0.0103 to +0.0038), 15 days; Bet 1 -0.18 (-0.55 to +0.27), 15 days
* cell_recalibration_by_total_ml: log loss -0.0062 (-0.0118 to -0.0010), 15 days; Bet 1 -0.07 (-0.43 to +0.27), 15 days
* league_total_hierarchical: log loss -0.0063 (-0.0153 to +0.0028), 15 days; Bet 1 -0.05 (-0.55 to +0.44), 15 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0017 (-0.0042 to +0.0004), 15 days; Bet 1 +0.08 (-0.15 to +0.34), 15 days
* history_poisson_only (games with V51 evidence only): log loss -0.0770 (-0.1137 to -0.0410), 15 days; Bet 1 -4.12 (-4.12 to -4.12), 1 days
* elo_only (games with V51 evidence only): log loss -0.0839 (-0.1227 to -0.0475), 15 days; Bet 1 -2.33 (-2.33 to -2.33), 1 days
* venue_only (games with V51 evidence only): log loss -0.0939 (-0.1356 to -0.0548), 15 days; Bet 1 -4.65 (-4.65 to -4.65), 1 days
* form_only (games with V51 evidence only): log loss -0.1547 (-0.2041 to -0.1100), 15 days; Bet 1 -2.33 (-2.33 to -2.33), 1 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 722 | 2.99141 | 0.19886 | 0.4737 / 0.4989 | 0.06747 / 0.06788 | 48908 |
| v47_calibrated | 722 | 2.99233 | 0.19876 | 0.4737 / 0.4923 | 0.0676 / 0.06585 | 48908 |
| v49_smoothed_v51_base | 722 | 2.91561 | 0.19881 | 0.4695 / 0.4856 | 0.0667 / 0.06329 | 48908 |
| dixon_coles | 722 | 2.91511 | 0.19888 | 0.4681 / 0.4793 | 0.06651 / 0.0609 | 48908 |
| bivariate_poisson | 722 | 2.91835 | 0.19866 | 0.4737 / 0.4863 | 0.06504 / 0.06193 | 48908 |
| neg_binomial_dc | 722 | 2.91637 | 0.19894 | 0.4695 / 0.4768 | 0.06694 / 0.0597 | 48908 |
| cell_recalibration | 722 | 2.91604 | 0.1985 | 0.4737 / 0.492 | 0.06627 / 0.067 | 48908 |
| cell_recalibration_by_total_ml | 722 | 2.91888 | 0.19859 | 0.4848 / 0.4925 | 0.06383 / 0.06913 | 48908 |
| league_total_hierarchical | 722 | 2.93132 | 0.1989 | 0.4751 / 0.498 | 0.0595 / 0.06692 | 48908 |
| subset_v51_base | 721 | 2.91463 | 0.19892 | 0.4702 / 0.4858 | 0.06676 / 0.0633 | 48862 |
| v51_pooled_bugfix | 721 | 2.91446 | 0.199 | 0.4716 / 0.4888 | 0.06803 / 0.06394 | 48862 |
| history_poisson_only | 698 | 2.96514 | 0.20645 | 0.4556 / 0.4957 | 0.06164 / 0.06502 | 47618 |
| elo_only | 698 | 2.97194 | 0.20747 | 0.4599 / 0.4785 | 0.05748 / 0.06144 | 47618 |
| venue_only | 697 | 2.99128 | 0.20753 | 0.4749 / 0.5043 | 0.05364 / 0.06869 | 47618 |
| form_only | 698 | 3.01478 | 0.21193 | 0.457 / 0.4995 | 0.06246 / 0.06711 | 47618 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0444 (-0.1077 to +0.0036), 7 days; Bet 1 -0.01 (-0.06 to +0.04), 7 days
* v47_calibrated: log loss -0.0454 (-0.1091 to +0.0019), 7 days; Bet 1 -0.01 (-0.13 to +0.07), 7 days
* dixon_coles: log loss -0.0014 (-0.0084 to +0.0045), 7 days; Bet 1 +0.12 (-0.02 to +0.24), 7 days
* bivariate_poisson: log loss -0.0042 (-0.0119 to +0.0033), 7 days; Bet 1 +0.14 (-0.13 to +0.39), 7 days
* neg_binomial_dc: log loss -0.0018 (-0.0090 to +0.0043), 7 days; Bet 1 +0.16 (-0.06 to +0.34), 7 days
* cell_recalibration: log loss -0.0005 (-0.0046 to +0.0045), 7 days; Bet 1 +0.26 (-0.11 to +0.67), 7 days
* cell_recalibration_by_total_ml: log loss -0.0020 (-0.0089 to +0.0062), 7 days; Bet 1 -0.40 (-1.27 to +0.20), 7 days
* league_total_hierarchical: log loss -0.0236 (-0.0459 to -0.0057), 7 days; Bet 1 -0.30 (-0.94 to +0.36), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0004 (-0.0055 to +0.0038), 7 days; Bet 1 +0.24 (-0.02 to +0.45), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0434 (-0.0926 to -0.0015), 7 days; Bet 1 -1.07 (-1.25 to -0.88), 2 days
* elo_only (games with V51 evidence only): log loss -0.0486 (-0.0997 to -0.0069), 7 days; Bet 1 -1.64 (-1.80 to -1.47), 2 days
* venue_only (games with V51 evidence only): log loss -0.0722 (-0.1270 to -0.0242), 7 days; Bet 1 -2.86 (-3.92 to -1.80), 2 days
* form_only (games with V51 evidence only): log loss -0.1024 (-0.1642 to -0.0552), 7 days; Bet 1 -1.20 (-1.88 to -0.51), 2 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2538 | 2.99942 | 0.19868 | 0.4886 / 0.4997 | 0.07277 / 0.07065 | 194896 |
| v47_calibrated | 2538 | 3.00055 | 0.19871 | 0.4886 / 0.4927 | 0.07299 / 0.06806 | 194896 |
| v49_smoothed_v51_base | 2538 | 2.93507 | 0.19879 | 0.4831 / 0.4842 | 0.07198 / 0.0648 | 194896 |
| dixon_coles | 2538 | 2.93294 | 0.19892 | 0.4819 / 0.4765 | 0.07111 / 0.06186 | 194896 |
| bivariate_poisson | 2538 | 2.93678 | 0.19865 | 0.4842 / 0.4838 | 0.06921 / 0.06308 | 194896 |
| neg_binomial_dc | 2538 | 2.93308 | 0.1989 | 0.4799 / 0.4756 | 0.07196 / 0.06203 | 194896 |
| cell_recalibration | 2538 | 2.93855 | 0.19878 | 0.4799 / 0.4934 | 0.06796 / 0.06682 | 194896 |
| cell_recalibration_by_total_ml | 2538 | 2.94041 | 0.19886 | 0.4846 / 0.4929 | 0.06767 / 0.06858 | 194896 |
| league_total_hierarchical | 2538 | 2.94296 | 0.19882 | 0.4838 / 0.5004 | 0.06872 / 0.0694 | 194896 |
| subset_v51_base | 2489 | 2.93211 | 0.19756 | 0.4857 / 0.4841 | 0.07218 / 0.0648 | 191838 |
| v51_pooled_bugfix | 2489 | 2.93301 | 0.19763 | 0.4881 / 0.4852 | 0.07184 / 0.06501 | 191838 |
| history_poisson_only | 1563 | 2.98936 | 0.20947 | 0.4581 / 0.4925 | 0.06306 / 0.06566 | 81541 |
| elo_only | 1563 | 2.99539 | 0.21277 | 0.4562 / 0.4712 | 0.0598 / 0.06069 | 81541 |
| venue_only | 1562 | 3.00792 | 0.21033 | 0.4648 / 0.5012 | 0.05791 / 0.06918 | 81541 |
| form_only | 1563 | 3.04823 | 0.21593 | 0.4485 / 0.4992 | 0.05928 / 0.06865 | 81541 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0577 (-0.1013 to -0.0202), 22 days; Bet 1 +0.10 (-0.01 to +0.23), 22 days
* v47_calibrated: log loss -0.0589 (-0.1023 to -0.0218), 22 days; Bet 1 +0.11 (-0.02 to +0.26), 22 days
* dixon_coles: log loss +0.0014 (-0.0023 to +0.0045), 22 days; Bet 1 -0.05 (-0.23 to +0.08), 22 days
* bivariate_poisson: log loss -0.0028 (-0.0071 to +0.0014), 22 days; Bet 1 -0.13 (-0.39 to +0.07), 22 days
* neg_binomial_dc: log loss +0.0015 (-0.0022 to +0.0047), 22 days; Bet 1 -0.07 (-0.31 to +0.15), 22 days
* cell_recalibration: log loss -0.0025 (-0.0074 to +0.0026), 22 days; Bet 1 -0.04 (-0.35 to +0.28), 22 days
* cell_recalibration_by_total_ml: log loss -0.0049 (-0.0095 to -0.0002), 22 days; Bet 1 -0.17 (-0.54 to +0.14), 22 days
* league_total_hierarchical: log loss -0.0118 (-0.0221 to -0.0029), 22 days; Bet 1 -0.13 (-0.53 to +0.25), 22 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0013 (-0.0036 to +0.0009), 22 days; Bet 1 +0.13 (-0.05 to +0.32), 22 days
* history_poisson_only (games with V51 evidence only): log loss -0.0663 (-0.0967 to -0.0359), 22 days; Bet 1 -2.09 (-4.12 to -0.88), 3 days
* elo_only (games with V51 evidence only): log loss -0.0727 (-0.1049 to -0.0428), 22 days; Bet 1 -1.87 (-2.33 to -1.47), 3 days
* venue_only (games with V51 evidence only): log loss -0.0870 (-0.1203 to -0.0544), 22 days; Bet 1 -3.46 (-4.65 to -1.80), 3 days
* form_only (games with V51 evidence only): log loss -0.1381 (-0.1770 to -0.1013), 22 days; Bet 1 -1.57 (-2.33 to -0.51), 3 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 43199 | 2934 | 0.06792 | 0.06351 | +0.00 (+0.00 to +0.00), 23 days |
| calibrated_ranking (V47 grid) | development | 43199 | 2959 | 0.0685 | 0.06342 | +0.01 (-0.17 to +0.19), 23 days |
| uncertainty_adjusted | development | 43199 | 2920 | 0.06759 | 0.06307 | -0.04 (-0.31 to +0.22), 23 days |
| diversified (cap 2) | development | 43199 | 2799 | 0.06479 | 0.05948 | -0.47 (-0.97 to -0.05), 23 days |
| diversified (cap 3) | development | 43199 | 2961 | 0.06854 | 0.06309 | -0.05 (-0.24 to +0.14), 23 days |
| winning_margin_first | development | 43199 | 2798 | 0.06477 | 0.06114 | -0.31 (-0.69 to +0.07), 23 days |
| model_consensus | development | 43199 | 2911 | 0.06739 | 0.06333 | -0.12 (-0.32 to +0.07), 23 days |
| robust_max_min | development | 43199 | 2866 | 0.06634 | 0.06254 | -0.15 (-0.47 to +0.18), 23 days |
| top5_joint (live) | final | 11659 | 760 | 0.06519 | 0.06525 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 11659 | 759 | 0.0651 | 0.06519 | -0.03 (-0.14 to +0.06), 7 days |
| uncertainty_adjusted | final | 11659 | 734 | 0.06296 | 0.06485 | -0.13 (-0.47 to +0.27), 7 days |
| diversified (cap 2) | final | 11659 | 700 | 0.06004 | 0.0612 | -0.27 (-0.78 to +0.29), 7 days |
| diversified (cap 3) | final | 11659 | 756 | 0.06484 | 0.06488 | +0.00 (-0.21 to +0.25), 7 days |
| winning_margin_first | final | 11659 | 771 | 0.06613 | 0.0628 | +0.32 (-0.13 to +0.73), 7 days |
| model_consensus | final | 11659 | 753 | 0.06459 | 0.06508 | +0.03 (-0.14 to +0.20), 7 days |
| robust_max_min | final | 11659 | 725 | 0.06218 | 0.0643 | -0.15 (-0.63 to +0.38), 7 days |
| top5_joint (live) | all | 54858 | 3694 | 0.06734 | 0.06388 | +0.00 (+0.00 to +0.00), 30 days |
| calibrated_ranking (V47 grid) | all | 54858 | 3718 | 0.06777 | 0.06379 | +0.00 (-0.14 to +0.14), 30 days |
| uncertainty_adjusted | all | 54858 | 3654 | 0.06661 | 0.06345 | -0.06 (-0.28 to +0.15), 30 days |
| diversified (cap 2) | all | 54858 | 3499 | 0.06378 | 0.05984 | -0.42 (-0.82 to -0.07), 30 days |
| diversified (cap 3) | all | 54858 | 3717 | 0.06776 | 0.06347 | -0.04 (-0.19 to +0.11), 30 days |
| winning_margin_first | all | 54858 | 3569 | 0.06506 | 0.06149 | -0.17 (-0.51 to +0.16), 30 days |
| model_consensus | all | 54858 | 3664 | 0.06679 | 0.0637 | -0.08 (-0.25 to +0.06), 30 days |
| robust_max_min | all | 54858 | 3591 | 0.06546 | 0.06291 | -0.15 (-0.43 to +0.12), 30 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 23 | 7 | 1 / 1.64 | 4 / 2.952 | 0.0713 | +0.000 (+0.000 to +0.000), 23 days |
| big_v49_rule | final | 5 | 2 | 0 / 0.37 | 0 / 0.67 | 0.0741 | +0.000 (+0.000 to +0.000), 5 days |
| big_no_20_rule | all | 23 | 7 | 0 / 1.694 | 4 / 3.045 | 0.0736 | -0.043 (-0.130 to +0.000), 23 days |
| big_no_20_rule | final | 5 | 2 | 0 / 0.393 | 0 / 0.701 | 0.0785 | +0.000 (+0.000 to +0.000), 5 days |
| world_v49_rule | all | 30 | 0 | 4 / 3.311 | 9 / 5.937 | 0.1104 | +0.087 (-0.087 to +0.261), 23 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.802 | 3 / 1.423 | 0.1145 | +0.000 (+0.000 to +0.000), 5 days |
| world_no_20_rule | all | 30 | 0 | 4 / 3.339 | 8 / 5.975 | 0.1113 | +0.087 (-0.087 to +0.261), 23 days |
| world_no_20_rule | final | 7 | 0 | 1 / 0.814 | 3 / 1.433 | 0.1163 | +0.200 (+0.000 to +0.600), 5 days |
| world_8_books | all | 28 | 2 | 2 / 2.532 | 4 / 4.548 | 0.0904 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 6 | 1 | 0 / 0.56 | 1 / 0.989 | 0.0933 | +0.000 (+0.000 to +0.000), 4 days |
| world_reliability | all | 30 | 0 | 3 / 3.23 | 7 / 5.785 | 0.1077 | +0.043 (-0.087 to +0.174), 23 days |
| world_reliability | final | 7 | 0 | 0 / 0.773 | 1 / 1.374 | 0.1104 | +0.000 (+0.000 to +0.000), 5 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 30 | 0.13333 | 0.11037 | +2.30 (-7.95 to +15.62), 30 days |
| ranks 2-10 | 270 | 0.12593 | 0.10153 | +2.44 (-2.76 to +8.22), 30 days |
| ranks 11-100 | 2666 | 0.09715 | 0.08767 | +0.90 (-1.33 to +3.20), 30 days |
| rank 101+ | 171888 | 0.0733 | 0.06375 | +0.75 (-0.37 to +2.00), 29 days |

