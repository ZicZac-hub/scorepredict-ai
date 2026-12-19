# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3080 (2026-11-19 to 2026-12-18). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3080 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 199.05 | 224 | 1.125 | 1.84 |
| 0-1 | 225.94 | 225 | 0.996 | -0.07 |
| 0-2 | 153.92 | 143 | 0.929 | -0.91 |
| 0-3 | 75.02 | 76 | 1.013 | 0.12 |
| 0-4 | 30.45 | 27 | 0.887 | -0.63 |
| 1-0 | 272.59 | 303 | 1.112 | 1.94 |
| 1-1 | 347.12 | 356 | 1.026 | 0.51 |
| 1-2 | 212.53 | 187 | 0.88 | -1.82 |
| 1-3 | 96.72 | 91 | 0.941 | -0.59 |
| 1-4 | 36.45 | 32 | 0.878 | -0.75 |
| 2-0 | 218.61 | 192 | 0.878 | -1.88 |
| 2-1 | 253.51 | 249 | 0.982 | -0.3 |
| 2-2 | 157.88 | 170 | 1.077 | 0.99 |
| 2-3 | 67.45 | 61 | 0.904 | -0.8 |
| 2-4 | 23.94 | 28 | 1.17 | 0.83 |
| 3-0 | 124.49 | 133 | 1.068 | 0.79 |
| 3-1 | 135.72 | 124 | 0.914 | -1.03 |
| 3-2 | 79.98 | 99 | 1.238 | 2.16 |
| 3-3 | 34.19 | 41 | 1.199 | 1.17 |
| 3-4 | 11.79 | 6 | 0.509 | -1.69 |
| 4-0 | 57.96 | 69 | 1.19 | 1.48 |
| 4-1 | 59.41 | 53 | 0.892 | -0.84 |
| 4-2 | 32.99 | 37 | 1.121 | 0.7 |
| 4-3 | 13.68 | 10 | 0.731 | -1.0 |
| 4-4 | 5.42 | 4 | 0.737 | -0.61 |
| other | 153.21 | 140 | 0.914 | -1.12 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 199.05 | 224 | 1.83 |
| 1 | 498.53 | 528 | 1.44 |
| 2 | 719.65 | 691 | -1.22 |
| 3 | 665.54 | 645 | -0.9 |
| 4 | 478.73 | 481 | 0.11 |
| 5 | 278.28 | 275 | -0.21 |
| 6+ | 240.22 | 236 | -0.28 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 546.17 | 580 | 1.6 |
| draw 2-2+ | 197.83 | 215 | 1.26 |
| home by 1 | 620.95 | 662 | 1.84 |
| home by 2 | 391.61 | 354 | -2.03 |
| home by 3 | 197.32 | 194 | -0.24 |
| home by 4+ | 138.92 | 142 | 0.27 |
| away by 1 | 518.75 | 482 | -1.77 |
| away by 2 | 277.71 | 266 | -0.74 |
| away by 3 | 120.13 | 114 | -0.57 |
| away by 4+ | 70.6 | 71 | 0.05 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 196 | 0.2788 | 0.199 | -2.49 |
| 0.3–0.4 | 1939 | 0.3489 | 0.3363 | -1.17 |
| 0.4–0.5 | 622 | 0.439 | 0.4244 | -0.73 |
| 0.5–1.0 | 323 | 0.5945 | 0.5759 | -0.69 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1222 expected, 0.1256 observed
* top 3: 0.3214 expected, 0.3276 observed
* top 5: 0.4825 expected, 0.4864 observed
* top 7: 0.6109 expected, 0.6091 observed
* top 10: 0.7514 expected, 0.7649 observed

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
| subset_v51_base | 1801 | 2.94547 | 0.19858 | 0.487 / 0.4836 | 0.07356 / 0.06532 | 144515 |
| v51_pooled_bugfix | 1801 | 2.94546 | 0.19853 | 0.4897 / 0.4852 | 0.07322 / 0.0655 | 144515 |
| history_poisson_only | 854 | 3.01323 | 0.21281 | 0.4625 / 0.4884 | 0.0704 / 0.06587 | 33083 |
| elo_only | 854 | 3.01459 | 0.21707 | 0.459 / 0.4653 | 0.06475 / 0.05954 | 33083 |
| venue_only | 854 | 3.03095 | 0.21362 | 0.4649 / 0.5016 | 0.06472 / 0.07074 | 33083 |
| form_only | 854 | 3.0976 | 0.22253 | 0.4309 / 0.5044 | 0.05776 / 0.07222 | 33083 |

Paired against the V51 market base (development): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0639 (-0.1204 to -0.0180), 15 days; Bet 1 +0.16 (-0.01 to +0.33), 15 days
* v47_calibrated: log loss -0.0652 (-0.1215 to -0.0189), 15 days; Bet 1 +0.17 (-0.01 to +0.36), 15 days
* dixon_coles: log loss +0.0026 (-0.0014 to +0.0061), 15 days; Bet 1 -0.13 (-0.37 to +0.04), 15 days
* bivariate_poisson: log loss -0.0021 (-0.0073 to +0.0028), 15 days; Bet 1 -0.26 (-0.57 to -0.00), 15 days
* neg_binomial_dc: log loss +0.0030 (-0.0009 to +0.0065), 15 days; Bet 1 -0.17 (-0.49 to +0.11), 15 days
* cell_recalibration: log loss -0.0034 (-0.0103 to +0.0038), 15 days; Bet 1 -0.18 (-0.55 to +0.27), 15 days
* cell_recalibration_by_total_ml: log loss -0.0062 (-0.0118 to -0.0010), 15 days; Bet 1 -0.07 (-0.43 to +0.27), 15 days
* league_total_hierarchical: log loss -0.0063 (-0.0153 to +0.0028), 15 days; Bet 1 -0.05 (-0.55 to +0.44), 15 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0006 (-0.0040 to +0.0022), 15 days; Bet 1 +0.16 (-0.10 to +0.43), 15 days
* history_poisson_only (games with V51 evidence only): log loss -0.0892 (-0.1304 to -0.0494), 15 days; Bet 1 –
* elo_only (games with V51 evidence only): log loss -0.0894 (-0.1336 to -0.0498), 15 days; Bet 1 –
* venue_only (games with V51 evidence only): log loss -0.1119 (-0.1640 to -0.0646), 15 days; Bet 1 –
* form_only (games with V51 evidence only): log loss -0.1878 (-0.2449 to -0.1356), 15 days; Bet 1 –

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 730 | 3.02648 | 0.19877 | 0.4712 / 0.4989 | 0.0674 / 0.06789 | 48959 |
| v47_calibrated | 730 | 3.02738 | 0.19868 | 0.4712 / 0.4922 | 0.06753 / 0.06586 | 48959 |
| v49_smoothed_v51_base | 730 | 2.9228 | 0.19874 | 0.4671 / 0.4856 | 0.06663 / 0.0633 | 48959 |
| dixon_coles | 730 | 2.92117 | 0.19882 | 0.4658 / 0.4793 | 0.06644 / 0.06091 | 48959 |
| bivariate_poisson | 730 | 2.92483 | 0.19862 | 0.4712 / 0.4863 | 0.06497 / 0.06194 | 48959 |
| neg_binomial_dc | 730 | 2.92241 | 0.19887 | 0.4671 / 0.4768 | 0.06687 / 0.0597 | 48959 |
| cell_recalibration | 730 | 2.92262 | 0.1984 | 0.474 / 0.4919 | 0.06624 / 0.067 | 48959 |
| cell_recalibration_by_total_ml | 730 | 2.9257 | 0.19849 | 0.4822 / 0.4924 | 0.06379 / 0.06914 | 48959 |
| league_total_hierarchical | 730 | 2.93883 | 0.19887 | 0.4726 / 0.4976 | 0.05944 / 0.06692 | 48959 |
| subset_v51_base | 728 | 2.92236 | 0.19888 | 0.467 / 0.4857 | 0.06676 / 0.0633 | 48862 |
| v51_pooled_bugfix | 728 | 2.92276 | 0.19888 | 0.4684 / 0.4886 | 0.06676 / 0.06391 | 48862 |
| history_poisson_only | 705 | 2.96898 | 0.20509 | 0.4553 / 0.4923 | 0.06256 / 0.06396 | 47618 |
| elo_only | 705 | 2.9798 | 0.20722 | 0.4567 / 0.4783 | 0.05763 / 0.06145 | 47618 |
| venue_only | 704 | 3.0051 | 0.20689 | 0.4744 / 0.5033 | 0.05544 / 0.06823 | 47618 |
| form_only | 705 | 3.02921 | 0.21186 | 0.461 / 0.501 | 0.06099 / 0.06765 | 47618 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0922 (-0.1843 to -0.0166), 7 days; Bet 1 -0.01 (-0.06 to +0.04), 7 days
* v47_calibrated: log loss -0.0930 (-0.1862 to -0.0172), 7 days; Bet 1 -0.01 (-0.13 to +0.07), 7 days
* dixon_coles: log loss +0.0009 (-0.0026 to +0.0049), 7 days; Bet 1 +0.12 (-0.02 to +0.24), 7 days
* bivariate_poisson: log loss -0.0027 (-0.0085 to +0.0035), 7 days; Bet 1 +0.14 (-0.13 to +0.39), 7 days
* neg_binomial_dc: log loss +0.0004 (-0.0036 to +0.0047), 7 days; Bet 1 +0.15 (-0.06 to +0.34), 7 days
* cell_recalibration: log loss +0.0006 (-0.0038 to +0.0051), 7 days; Bet 1 +0.27 (-0.11 to +0.71), 7 days
* cell_recalibration_by_total_ml: log loss -0.0015 (-0.0085 to +0.0069), 7 days; Bet 1 -0.39 (-1.26 to +0.21), 7 days
* league_total_hierarchical: log loss -0.0244 (-0.0465 to -0.0069), 7 days; Bet 1 -0.29 (-0.93 to +0.36), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0006 (-0.0032 to +0.0019), 7 days; Bet 1 +0.18 (-0.01 to +0.35), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0354 (-0.0869 to +0.0064), 7 days; Bet 1 -1.07 (-1.41 to -0.73), 2 days
* elo_only (games with V51 evidence only): log loss -0.0462 (-0.0942 to -0.0059), 7 days; Bet 1 -1.64 (-1.80 to -1.47), 2 days
* venue_only (games with V51 evidence only): log loss -0.0716 (-0.1277 to -0.0247), 7 days; Bet 1 -2.60 (-3.69 to -1.51), 2 days
* form_only (games with V51 evidence only): log loss -0.1068 (-0.1682 to -0.0592), 7 days; Bet 1 -1.68 (-2.82 to -0.54), 2 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2546 | 3.00945 | 0.19866 | 0.4878 / 0.4997 | 0.07275 / 0.07065 | 194947 |
| v47_calibrated | 2546 | 3.01058 | 0.19868 | 0.4878 / 0.4926 | 0.07297 / 0.06806 | 194947 |
| v49_smoothed_v51_base | 2546 | 2.93707 | 0.19877 | 0.4823 / 0.4842 | 0.07196 / 0.0648 | 194947 |
| dixon_coles | 2546 | 2.93462 | 0.1989 | 0.4811 / 0.4765 | 0.07109 / 0.06186 | 194947 |
| bivariate_poisson | 2546 | 2.93858 | 0.19864 | 0.4835 / 0.4838 | 0.06919 / 0.06309 | 194947 |
| neg_binomial_dc | 2546 | 2.93476 | 0.19888 | 0.4792 / 0.4756 | 0.07194 / 0.06203 | 194947 |
| cell_recalibration | 2546 | 2.94037 | 0.19875 | 0.48 / 0.4933 | 0.06795 / 0.06682 | 194947 |
| cell_recalibration_by_total_ml | 2546 | 2.9423 | 0.19883 | 0.4839 / 0.4928 | 0.06765 / 0.06858 | 194947 |
| league_total_hierarchical | 2546 | 2.94507 | 0.19881 | 0.4831 / 0.5003 | 0.0687 / 0.0694 | 194947 |
| subset_v51_base | 2529 | 2.93882 | 0.19867 | 0.4812 / 0.4842 | 0.07184 / 0.06481 | 193377 |
| v51_pooled_bugfix | 2529 | 2.93893 | 0.19863 | 0.4836 / 0.4862 | 0.07159 / 0.0651 | 193377 |
| history_poisson_only | 1559 | 2.99322 | 0.20932 | 0.4593 / 0.4901 | 0.06577 / 0.06475 | 80701 |
| elo_only | 1559 | 2.99886 | 0.21261 | 0.458 / 0.4712 | 0.06054 / 0.06067 | 80701 |
| venue_only | 1558 | 3.01927 | 0.21058 | 0.4692 / 0.5024 | 0.05924 / 0.06926 | 80701 |
| form_only | 1559 | 3.06667 | 0.2177 | 0.4445 / 0.5028 | 0.05966 / 0.06952 | 80701 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0729 (-0.1205 to -0.0286), 22 days; Bet 1 +0.10 (-0.01 to +0.23), 22 days
* v47_calibrated: log loss -0.0741 (-0.1216 to -0.0296), 22 days; Bet 1 +0.11 (-0.02 to +0.26), 22 days
* dixon_coles: log loss +0.0021 (-0.0010 to +0.0047), 22 days; Bet 1 -0.05 (-0.23 to +0.08), 22 days
* bivariate_poisson: log loss -0.0023 (-0.0063 to +0.0015), 22 days; Bet 1 -0.13 (-0.39 to +0.07), 22 days
* neg_binomial_dc: log loss +0.0022 (-0.0008 to +0.0051), 22 days; Bet 1 -0.07 (-0.31 to +0.15), 22 days
* cell_recalibration: log loss -0.0021 (-0.0072 to +0.0029), 22 days; Bet 1 -0.03 (-0.35 to +0.29), 22 days
* cell_recalibration_by_total_ml: log loss -0.0047 (-0.0093 to -0.0000), 22 days; Bet 1 -0.17 (-0.54 to +0.14), 22 days
* league_total_hierarchical: log loss -0.0120 (-0.0224 to -0.0032), 22 days; Bet 1 -0.13 (-0.53 to +0.26), 22 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0006 (-0.0030 to +0.0016), 22 days; Bet 1 +0.16 (-0.02 to +0.36), 22 days
* history_poisson_only (games with V51 evidence only): log loss -0.0721 (-0.1065 to -0.0391), 22 days; Bet 1 -1.07 (-1.41 to -0.73), 2 days
* elo_only (games with V51 evidence only): log loss -0.0756 (-0.1111 to -0.0442), 22 days; Bet 1 -1.64 (-1.80 to -1.47), 2 days
* venue_only (games with V51 evidence only): log loss -0.0990 (-0.1398 to -0.0612), 22 days; Bet 1 -2.60 (-3.69 to -1.51), 2 days
* form_only (games with V51 evidence only): log loss -0.1620 (-0.2086 to -0.1188), 22 days; Bet 1 -1.68 (-2.82 to -0.54), 2 days

## 3. Five-line selection methods on the same pairs

Sampled same-day pairs of eligible games, the same pairs for every method.

| Method | Segment | Pairs | Hits | Hit rate | V51 coverage of the five lines | Gain vs live per day (points) |
| --- | --- | --- | --- | --- | --- | --- |
| top5_joint (live) | development | 43199 | 2941 | 0.06808 | 0.06351 | +0.00 (+0.00 to +0.00), 23 days |
| calibrated_ranking (V47 grid) | development | 43199 | 2966 | 0.06866 | 0.06342 | +0.01 (-0.17 to +0.19), 23 days |
| uncertainty_adjusted | development | 43199 | 2927 | 0.06776 | 0.06308 | -0.04 (-0.31 to +0.23), 23 days |
| diversified (cap 2) | development | 43199 | 2789 | 0.06456 | 0.05949 | -0.50 (-0.99 to -0.08), 23 days |
| diversified (cap 3) | development | 43199 | 2962 | 0.06857 | 0.0631 | -0.06 (-0.24 to +0.12), 23 days |
| winning_margin_first | development | 43199 | 2801 | 0.06484 | 0.06114 | -0.32 (-0.71 to +0.08), 23 days |
| model_consensus | development | 43199 | 2913 | 0.06743 | 0.06334 | -0.12 (-0.32 to +0.06), 23 days |
| robust_max_min | development | 43199 | 2862 | 0.06625 | 0.06255 | -0.17 (-0.51 to +0.18), 23 days |
| top5_joint (live) | final | 11710 | 760 | 0.0649 | 0.06527 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 11710 | 759 | 0.06482 | 0.06521 | -0.03 (-0.14 to +0.05), 7 days |
| uncertainty_adjusted | final | 11710 | 734 | 0.06268 | 0.06487 | -0.12 (-0.47 to +0.27), 7 days |
| diversified (cap 2) | final | 11710 | 700 | 0.05978 | 0.06122 | -0.27 (-0.77 to +0.29), 7 days |
| diversified (cap 3) | final | 11710 | 756 | 0.06456 | 0.0649 | +0.00 (-0.21 to +0.25), 7 days |
| winning_margin_first | final | 11710 | 771 | 0.06584 | 0.06281 | +0.31 (-0.13 to +0.72), 7 days |
| model_consensus | final | 11710 | 752 | 0.06422 | 0.0651 | +0.02 (-0.15 to +0.18), 7 days |
| robust_max_min | final | 11710 | 725 | 0.06191 | 0.06432 | -0.15 (-0.62 to +0.38), 7 days |
| top5_joint (live) | all | 54909 | 3701 | 0.0674 | 0.06389 | +0.00 (+0.00 to +0.00), 30 days |
| calibrated_ranking (V47 grid) | all | 54909 | 3725 | 0.06784 | 0.06381 | +0.00 (-0.14 to +0.14), 30 days |
| uncertainty_adjusted | all | 54909 | 3661 | 0.06667 | 0.06346 | -0.06 (-0.28 to +0.16), 30 days |
| diversified (cap 2) | all | 54909 | 3489 | 0.06354 | 0.05986 | -0.44 (-0.85 to -0.10), 30 days |
| diversified (cap 3) | all | 54909 | 3718 | 0.06771 | 0.06348 | -0.04 (-0.20 to +0.10), 30 days |
| winning_margin_first | all | 54909 | 3572 | 0.06505 | 0.0615 | -0.17 (-0.52 to +0.15), 30 days |
| model_consensus | all | 54909 | 3665 | 0.06675 | 0.06371 | -0.09 (-0.25 to +0.05), 30 days |
| robust_max_min | all | 54909 | 3587 | 0.06533 | 0.06293 | -0.16 (-0.45 to +0.12), 30 days |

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
| ranks 11-100 | 2666 | 0.09677 | 0.08768 | +0.86 (-1.36 to +3.19), 30 days |
| rank 101+ | 171929 | 0.07329 | 0.06375 | +0.73 (-0.38 to +1.98), 29 days |

