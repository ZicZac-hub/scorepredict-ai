# V51 exact-score research: calibration, score models, five-line and pair selection

Settled, priced senior league games: 3065 (2026-11-19 to 2026-12-18). Every learned method is fitted on earlier Sydney days only; the final segment is the last 7 test days and nothing was chosen on it. Research only: no pick or weight changes here.

## 1. Is there a low-score bias? Scoreline calibration of the V51 market base

3065 games. Expected = sum of predicted chances; z = (observed - expected) / sd. With 26 scorelines, one or two |z| near 2 are expected by chance.

| Score | Expected | Observed | Observed / expected | z |
| --- | --- | --- | --- | --- |
| 0-0 | 197.8 | 221 | 1.117 | 1.71 |
| 0-1 | 224.72 | 225 | 1.001 | 0.02 |
| 0-2 | 153.1 | 143 | 0.934 | -0.84 |
| 0-3 | 74.6 | 74 | 0.992 | -0.07 |
| 0-4 | 30.26 | 27 | 0.892 | -0.6 |
| 1-0 | 271.11 | 302 | 1.114 | 1.98 |
| 1-1 | 345.41 | 354 | 1.025 | 0.49 |
| 1-2 | 211.57 | 187 | 0.884 | -1.76 |
| 1-3 | 96.28 | 90 | 0.935 | -0.65 |
| 1-4 | 36.27 | 32 | 0.882 | -0.72 |
| 2-0 | 217.53 | 190 | 0.873 | -1.95 |
| 2-1 | 252.4 | 248 | 0.983 | -0.29 |
| 2-2 | 157.23 | 168 | 1.068 | 0.88 |
| 2-3 | 67.18 | 61 | 0.908 | -0.76 |
| 2-4 | 23.84 | 28 | 1.175 | 0.86 |
| 3-0 | 123.93 | 133 | 1.073 | 0.84 |
| 3-1 | 135.17 | 124 | 0.917 | -0.99 |
| 3-2 | 79.68 | 99 | 1.243 | 2.2 |
| 3-3 | 34.06 | 41 | 1.204 | 1.2 |
| 3-4 | 11.74 | 6 | 0.511 | -1.68 |
| 4-0 | 57.7 | 69 | 1.196 | 1.52 |
| 4-1 | 59.17 | 53 | 0.896 | -0.81 |
| 4-2 | 32.87 | 37 | 1.126 | 0.73 |
| 4-3 | 13.63 | 10 | 0.734 | -0.99 |
| 4-4 | 5.4 | 4 | 0.74 | -0.6 |
| other | 152.38 | 139 | 0.912 | -1.13 |

Total goals:

| Goals | Expected | Observed | z |
| --- | --- | --- | --- |
| 0 | 197.8 | 221 | 1.71 |
| 1 | 495.82 | 527 | 1.53 |
| 2 | 716.03 | 687 | -1.24 |
| 3 | 662.49 | 642 | -0.9 |
| 4 | 476.64 | 478 | 0.07 |
| 5 | 277.09 | 275 | -0.13 |
| 6+ | 239.12 | 235 | -0.28 |

Winning margins:

| Margin | Expected | Observed | z |
| --- | --- | --- | --- |
| draw | 543.2 | 575 | 1.5 |
| draw 2-2+ | 197.03 | 213 | 1.18 |
| home by 1 | 618.01 | 660 | 1.89 |
| home by 2 | 389.85 | 352 | -2.05 |
| home by 3 | 196.47 | 194 | -0.18 |
| home by 4+ | 138.24 | 142 | 0.33 |
| away by 1 | 516.25 | 482 | -1.65 |
| away by 2 | 276.34 | 265 | -0.72 |
| away by 3 | 119.49 | 112 | -0.7 |
| away by 4+ | 70.12 | 70 | -0.01 |

Comfortable (2+ goal) wins by predicted chance:

| Predicted chance of a 2+ goal win | Games | Predicted | Observed | z |
| --- | --- | --- | --- | --- |
| 0.2–0.3 | 193 | 0.2787 | 0.1969 | -2.54 |
| 0.3–0.4 | 1930 | 0.3489 | 0.3358 | -1.21 |
| 0.4–0.5 | 621 | 0.439 | 0.4251 | -0.7 |
| 0.5–1.0 | 321 | 0.594 | 0.5763 | -0.65 |

Real score among the grid's k most likely (expected share against observed):

* top 1: 0.1221 expected, 0.1259 observed
* top 3: 0.3213 expected, 0.3282 observed
* top 5: 0.4823 expected, 0.4868 observed
* top 7: 0.6107 expected, 0.6091 observed
* top 10: 0.7513 expected, 0.7651 observed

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
| venue_only | 865 | 3.02134 | 0.21259 | 0.4566 / 0.4987 | 0.06391 / 0.06988 | 33923 |
| form_only | 865 | 3.07522 | 0.21916 | 0.4416 / 0.499 | 0.05483 / 0.07081 | 33923 |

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
* venue_only (games with V51 evidence only): log loss -0.0939 (-0.1356 to -0.0549), 15 days; Bet 1 -4.65 (-4.65 to -4.65), 1 days
* form_only (games with V51 evidence only): log loss -0.1547 (-0.2041 to -0.1100), 15 days; Bet 1 -2.33 (-2.33 to -2.33), 1 days

### Final

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 715 | 2.99525 | 0.19883 | 0.4727 / 0.4981 | 0.06746 / 0.06777 | 48579 |
| v47_calibrated | 715 | 2.99599 | 0.19874 | 0.4727 / 0.4916 | 0.06756 / 0.06576 | 48579 |
| v49_smoothed_v51_base | 715 | 2.91879 | 0.19878 | 0.4685 / 0.4849 | 0.06665 / 0.0632 | 48579 |
| dixon_coles | 715 | 2.91853 | 0.19886 | 0.4671 / 0.4786 | 0.06641 / 0.06081 | 48579 |
| bivariate_poisson | 715 | 2.92117 | 0.19865 | 0.4741 / 0.4856 | 0.06507 / 0.06183 | 48579 |
| neg_binomial_dc | 715 | 2.91978 | 0.19891 | 0.4685 / 0.4761 | 0.06684 / 0.0596 | 48579 |
| cell_recalibration | 715 | 2.91882 | 0.19846 | 0.4741 / 0.4914 | 0.06624 / 0.06691 | 48579 |
| cell_recalibration_by_total_ml | 715 | 2.92216 | 0.19861 | 0.4853 / 0.4918 | 0.06379 / 0.06904 | 48579 |
| league_total_hierarchical | 715 | 2.93467 | 0.19886 | 0.4741 / 0.4971 | 0.05951 / 0.06681 | 48579 |
| subset_v51_base | 714 | 2.91779 | 0.1989 | 0.4692 / 0.4851 | 0.06672 / 0.06322 | 48533 |
| v51_pooled_bugfix | 714 | 2.91747 | 0.19896 | 0.4678 / 0.4882 | 0.06793 / 0.06387 | 48533 |
| history_poisson_only | 691 | 2.96854 | 0.20619 | 0.4544 / 0.4951 | 0.0616 / 0.06494 | 47289 |
| elo_only | 691 | 2.97552 | 0.20741 | 0.4588 / 0.4778 | 0.05735 / 0.06137 | 47289 |
| venue_only | 690 | 2.99552 | 0.20733 | 0.4725 / 0.5035 | 0.05371 / 0.0686 | 47289 |
| form_only | 691 | 3.02056 | 0.21213 | 0.453 / 0.499 | 0.06194 / 0.06704 | 47289 |

Paired against the V51 market base (final): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0440 (-0.1073 to +0.0045), 7 days; Bet 1 +0.00 (-0.05 to +0.06), 7 days
* v47_calibrated: log loss -0.0447 (-0.1084 to +0.0031), 7 days; Bet 1 -0.01 (-0.13 to +0.08), 7 days
* dixon_coles: log loss -0.0023 (-0.0112 to +0.0045), 7 days; Bet 1 +0.09 (-0.04 to +0.21), 7 days
* bivariate_poisson: log loss -0.0039 (-0.0112 to +0.0033), 7 days; Bet 1 +0.21 (-0.10 to +0.48), 7 days
* neg_binomial_dc: log loss -0.0027 (-0.0117 to +0.0043), 7 days; Bet 1 +0.13 (-0.07 to +0.31), 7 days
* cell_recalibration: log loss +0.0003 (-0.0040 to +0.0049), 7 days; Bet 1 +0.33 (-0.11 to +0.87), 7 days
* cell_recalibration_by_total_ml: log loss -0.0022 (-0.0091 to +0.0062), 7 days; Bet 1 -0.39 (-1.26 to +0.22), 7 days
* league_total_hierarchical: log loss -0.0236 (-0.0460 to -0.0058), 7 days; Bet 1 -0.29 (-0.92 to +0.36), 7 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0002 (-0.0052 to +0.0036), 7 days; Bet 1 +0.21 (-0.03 to +0.42), 7 days
* history_poisson_only (games with V51 evidence only): log loss -0.0464 (-0.1018 to -0.0014), 7 days; Bet 1 -1.18 (-1.48 to -0.88), 2 days
* elo_only (games with V51 evidence only): log loss -0.0520 (-0.1113 to -0.0059), 7 days; Bet 1 -2.37 (-3.28 to -1.47), 2 days
* venue_only (games with V51 evidence only): log loss -0.0771 (-0.1408 to -0.0256), 7 days; Bet 1 -2.75 (-3.70 to -1.80), 2 days
* form_only (games with V51 evidence only): log loss -0.1110 (-0.1863 to -0.0566), 7 days; Bet 1 -1.95 (-3.38 to -0.51), 2 days

### All

| Model | Games | Log loss | RPS | Top-5 observed / expected | Bet 1 pair rate (observed / expected) | Pairs |
| --- | --- | --- | --- | --- | --- | --- |
| market_plain | 2531 | 3.00053 | 0.19867 | 0.4883 / 0.4995 | 0.07278 / 0.07062 | 194567 |
| v47_calibrated | 2531 | 3.00161 | 0.1987 | 0.4883 / 0.4925 | 0.07299 / 0.06804 | 194567 |
| v49_smoothed_v51_base | 2531 | 2.93602 | 0.19879 | 0.4828 / 0.484 | 0.07198 / 0.06478 | 194567 |
| dixon_coles | 2531 | 2.93395 | 0.19891 | 0.4816 / 0.4763 | 0.07109 / 0.06184 | 194567 |
| bivariate_poisson | 2531 | 2.93763 | 0.19865 | 0.4844 / 0.4836 | 0.06923 / 0.06306 | 194567 |
| neg_binomial_dc | 2531 | 2.93409 | 0.1989 | 0.4797 / 0.4754 | 0.07194 / 0.06201 | 194567 |
| cell_recalibration | 2531 | 2.9394 | 0.19877 | 0.48 / 0.4932 | 0.06796 / 0.06679 | 194567 |
| cell_recalibration_by_total_ml | 2531 | 2.9414 | 0.19887 | 0.4848 / 0.4927 | 0.06766 / 0.06855 | 194567 |
| league_total_hierarchical | 2531 | 2.94393 | 0.19881 | 0.4836 / 0.5001 | 0.06874 / 0.06937 | 194567 |
| subset_v51_base | 2482 | 2.93307 | 0.19755 | 0.4855 / 0.4839 | 0.07217 / 0.06479 | 191509 |
| v51_pooled_bugfix | 2482 | 2.93393 | 0.19762 | 0.4871 / 0.485 | 0.07182 / 0.06499 | 191509 |
| history_poisson_only | 1556 | 2.99099 | 0.20937 | 0.4576 / 0.4922 | 0.06304 / 0.06562 | 81212 |
| elo_only | 1556 | 2.99709 | 0.21277 | 0.4557 / 0.4709 | 0.05973 / 0.06065 | 81212 |
| venue_only | 1555 | 3.00988 | 0.21026 | 0.4637 / 0.5009 | 0.05797 / 0.06913 | 81212 |
| form_only | 1556 | 3.05094 | 0.21604 | 0.4467 / 0.499 | 0.05897 / 0.06862 | 81212 |

Paired against the V51 market base (all): log-loss gain (positive = better) and Bet 1 pair-rate gain in percentage points, mean (95% range):

* market_plain: log loss -0.0576 (-0.1013 to -0.0200), 22 days; Bet 1 +0.11 (-0.01 to +0.24), 22 days
* v47_calibrated: log loss -0.0587 (-0.1023 to -0.0214), 22 days; Bet 1 +0.11 (-0.02 to +0.26), 22 days
* dixon_coles: log loss +0.0011 (-0.0030 to +0.0045), 22 days; Bet 1 -0.06 (-0.24 to +0.07), 22 days
* bivariate_poisson: log loss -0.0027 (-0.0069 to +0.0014), 22 days; Bet 1 -0.11 (-0.38 to +0.10), 22 days
* neg_binomial_dc: log loss +0.0012 (-0.0030 to +0.0047), 22 days; Bet 1 -0.07 (-0.32 to +0.14), 22 days
* cell_recalibration: log loss -0.0022 (-0.0073 to +0.0029), 22 days; Bet 1 -0.02 (-0.35 to +0.33), 22 days
* cell_recalibration_by_total_ml: log loss -0.0050 (-0.0095 to -0.0003), 22 days; Bet 1 -0.17 (-0.54 to +0.14), 22 days
* league_total_hierarchical: log loss -0.0118 (-0.0221 to -0.0029), 22 days; Bet 1 -0.13 (-0.53 to +0.26), 22 days
* v51_pooled_bugfix (games with V51 evidence only): log loss -0.0012 (-0.0036 to +0.0009), 22 days; Bet 1 +0.12 (-0.06 to +0.31), 22 days
* history_poisson_only (games with V51 evidence only): log loss -0.0673 (-0.0980 to -0.0360), 22 days; Bet 1 -2.16 (-4.12 to -0.88), 3 days
* elo_only (games with V51 evidence only): log loss -0.0738 (-0.1068 to -0.0431), 22 days; Bet 1 -2.36 (-3.28 to -1.47), 3 days
* venue_only (games with V51 evidence only): log loss -0.0885 (-0.1234 to -0.0550), 22 days; Bet 1 -3.38 (-4.65 to -1.80), 3 days
* form_only (games with V51 evidence only): log loss -0.1408 (-0.1817 to -0.1023), 22 days; Bet 1 -2.07 (-3.38 to -0.51), 3 days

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
| top5_joint (live) | final | 11330 | 736 | 0.06496 | 0.06494 | +0.00 (+0.00 to +0.00), 7 days |
| calibrated_ranking (V47 grid) | final | 11330 | 735 | 0.06487 | 0.06488 | -0.03 (-0.13 to +0.06), 7 days |
| uncertainty_adjusted | final | 11330 | 714 | 0.06302 | 0.06453 | -0.09 (-0.43 to +0.28), 7 days |
| diversified (cap 2) | final | 11330 | 680 | 0.06002 | 0.06089 | -0.25 (-0.75 to +0.31), 7 days |
| diversified (cap 3) | final | 11330 | 734 | 0.06478 | 0.06456 | +0.05 (-0.20 to +0.32), 7 days |
| winning_margin_first | final | 11330 | 743 | 0.06558 | 0.06249 | +0.31 (-0.13 to +0.72), 7 days |
| model_consensus | final | 11330 | 729 | 0.06434 | 0.06476 | +0.04 (-0.14 to +0.22), 7 days |
| robust_max_min | final | 11330 | 707 | 0.0624 | 0.06397 | -0.11 (-0.53 to +0.38), 7 days |
| top5_joint (live) | all | 54529 | 3677 | 0.06743 | 0.06381 | +0.00 (+0.00 to +0.00), 30 days |
| calibrated_ranking (V47 grid) | all | 54529 | 3701 | 0.06787 | 0.06373 | +0.00 (-0.14 to +0.14), 30 days |
| uncertainty_adjusted | all | 54529 | 3641 | 0.06677 | 0.06338 | -0.06 (-0.27 to +0.17), 30 days |
| diversified (cap 2) | all | 54529 | 3469 | 0.06362 | 0.05978 | -0.44 (-0.84 to -0.09), 30 days |
| diversified (cap 3) | all | 54529 | 3696 | 0.06778 | 0.0634 | -0.03 (-0.19 to +0.11), 30 days |
| winning_margin_first | all | 54529 | 3544 | 0.06499 | 0.06142 | -0.17 (-0.52 to +0.15), 30 days |
| model_consensus | all | 54529 | 3642 | 0.06679 | 0.06363 | -0.08 (-0.25 to +0.06), 30 days |
| robust_max_min | all | 54529 | 3569 | 0.06545 | 0.06284 | -0.15 (-0.44 to +0.12), 30 days |

## 4. Daily pair selection rules (one pair a day, same grids)

| Rule | Segment | Slates | No pick | Bet 1 wins / expected | Bet 2 wins / expected | Mean Bet 1 coverage | Bet 1 vs live rule per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| big_v49_rule | all | 23 | 7 | 1 / 1.64 | 4 / 2.952 | 0.0713 | +0.000 (+0.000 to +0.000), 23 days |
| big_v49_rule | final | 5 | 2 | 0 / 0.37 | 0 / 0.67 | 0.0741 | +0.000 (+0.000 to +0.000), 5 days |
| big_no_20_rule | all | 23 | 7 | 0 / 1.694 | 4 / 3.045 | 0.0736 | -0.043 (-0.130 to +0.000), 23 days |
| big_no_20_rule | final | 5 | 2 | 0 / 0.393 | 0 / 0.701 | 0.0785 | +0.000 (+0.000 to +0.000), 5 days |
| world_v49_rule | all | 30 | 0 | 4 / 3.297 | 8 / 5.908 | 0.1099 | +0.087 (-0.087 to +0.261), 23 days |
| world_v49_rule | final | 7 | 0 | 0 / 0.787 | 2 / 1.394 | 0.1125 | +0.000 (+0.000 to +0.000), 5 days |
| world_no_20_rule | all | 30 | 0 | 3 / 3.327 | 7 / 5.954 | 0.1109 | +0.043 (-0.087 to +0.174), 23 days |
| world_no_20_rule | final | 7 | 0 | 0 / 0.803 | 2 / 1.412 | 0.1147 | +0.000 (+0.000 to +0.000), 5 days |
| world_8_books | all | 28 | 2 | 2 / 2.532 | 4 / 4.548 | 0.0904 | +0.045 (-0.091 to +0.182), 22 days |
| world_8_books | final | 6 | 1 | 0 / 0.56 | 1 / 0.989 | 0.0933 | +0.000 (+0.000 to +0.000), 4 days |
| world_reliability | all | 30 | 0 | 3 / 3.211 | 7 / 5.753 | 0.107 | +0.043 (-0.087 to +0.174), 23 days |
| world_reliability | final | 7 | 0 | 0 / 0.754 | 1 / 1.342 | 0.1077 | +0.000 (+0.000 to +0.000), 5 days |

Does choosing the highest-coverage pair keep its promise? All eligible same-day pairs ranked by Bet 1 coverage:

| Rank band | Pairs | Observed | Expected | Observed - expected per day |
| --- | --- | --- | --- | --- |
| rank 1 | 30 | 0.13333 | 0.10989 | +2.34 (-7.91 to +15.65), 30 days |
| ranks 2-10 | 270 | 0.12222 | 0.10091 | +2.13 (-3.14 to +8.02), 30 days |
| ranks 11-100 | 2666 | 0.09677 | 0.08725 | +0.90 (-1.33 to +3.21), 30 days |
| rank 101+ | 171629 | 0.07331 | 0.06374 | +0.83 (-0.34 to +2.14), 29 days |

