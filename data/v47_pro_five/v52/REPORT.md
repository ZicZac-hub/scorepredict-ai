# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-12T23:39:14.739939+00:00. Settled games: 2743 (2026-11-19 to 2026-12-12). Walk-forward test days: 2026-11-27 to 2026-12-12; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's market base. **Base live:** V51's full-evidence grid.

## 1. Layer in force for new predictions

* Fitted 2026-12-12T23:39:14.739939+00:00 on 2743 games through 2026-12-12.
* Terms switched on: pool_dc.
* Parameters: {"w_dc": 0.350058}.
* Inner split gain: 0.00182 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 903 | 2.94439 / 2.94229 | 0.93127 / 0.93127 | 0.20001 / 0.20004 | 102 / 100 | 436 / 436 | 486 / 486 |
| final | 1304 | 2.92843 / 2.92691 | 0.92771 / 0.92779 | 0.19718 / 0.19722 | 181 / 181 | 658 / 658 | 652 / 651 |
| all | 2207 | 2.93496 / 2.9332 | 0.92916 / 0.92921 | 0.19834 / 0.19837 | 283 / 281 | 1094 / 1094 | 1138 / 1137 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00144 (+0.00058 to +0.00257), 9 days; big games only (79): +0.00038 (-0.00155 to +0.00285), 9 days
* final: +0.00077 (-0.00098 to +0.00242), 7 days; big games only (100): +0.00602 (+0.00055 to +0.01245), 7 days
* all: +0.00115 (+0.00017 to +0.00211), 16 days; big games only (179): +0.00285 (+0.00001 to +0.00628), 16 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 49451 | 2870 / 2830 | 3208.2 / 3188.6 | +0.026 (-0.037 to +0.077), 9 days |
| development, big games | 779 | 51 / 51 | 47.0 / 47.0 | +0.000 (+0.000 to +0.000), 7 days |
| final, all leagues | 166026 | 12909 / 12914 | 11007.5 / 10852.8 | +0.034 (-0.038 to +0.112), 7 days |
| final, big games | 1092 | 48 / 47 | 64.7 / 64.0 | -0.023 (-0.068 to +0.000), 7 days |
| all, all leagues | 215477 | 15779 / 15744 | 14215.6 / 14041.4 | +0.029 (-0.019 to +0.075), 16 days |
| all, big games | 1871 | 99 / 98 | 111.7 / 110.9 | -0.011 (-0.034 to +0.000), 14 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 2700 | 185 | 0.06852 | 0.06476 | 0.3826 | -0.074 (-0.185 to +0.000), 9 days |
| B_v13_diversified_cap2 | development | 2700 | 179 | 0.0663 | 0.06071 | 0.0 | -0.296 (-0.519 to -0.074), 9 days |
| B3_diversified_cap3 | development | 2700 | 191 | 0.07074 | 0.06434 | 0.0 | +0.148 (-0.296 to +0.630), 9 days |
| C_balanced_marginal | development | 2700 | 188 | 0.06963 | 0.06463 | 0.487 | +0.037 (-0.259 to +0.333), 9 days |
| D_uncertainty_adjusted | development | 2700 | 178 | 0.06593 | 0.06436 | 0.3859 | -0.333 (-0.815 to +0.148), 9 days |
| E_v52_calibrated_joint | development | 2700 | 187 | 0.06926 | 0.06477 | 0.3867 | +0.000 (+0.000 to +0.000), 9 days |
| F_bayesian_model_average | development | 2700 | 183 | 0.06778 | 0.0646 | 0.3756 | -0.148 (-0.481 to +0.185), 9 days |
| G_scenario_robust | development | 2700 | 183 | 0.06778 | 0.0616 | 0.3196 | -0.148 (-1.741 to +1.259), 9 days |
| A_v51_max_probability | final | 2100 | 188 | 0.08952 | 0.06497 | 0.3967 | -0.048 (-0.333 to +0.190), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 159 | 0.07571 | 0.06091 | 0.0 | -1.429 (-2.714 to -0.333), 7 days |
| B3_diversified_cap3 | final | 2100 | 185 | 0.0881 | 0.06458 | 0.0 | -0.190 (-0.429 to +0.048), 7 days |
| C_balanced_marginal | final | 2100 | 190 | 0.09048 | 0.06485 | 0.4957 | +0.048 (-0.190 to +0.333), 7 days |
| D_uncertainty_adjusted | final | 2100 | 186 | 0.08857 | 0.06466 | 0.3848 | -0.143 (-0.762 to +0.524), 7 days |
| E_v52_calibrated_joint | final | 2100 | 189 | 0.09 | 0.06498 | 0.4124 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 183 | 0.08714 | 0.06483 | 0.3743 | -0.286 (-1.000 to +0.333), 7 days |
| G_scenario_robust | final | 2100 | 165 | 0.07857 | 0.06196 | 0.3886 | -1.143 (-2.571 to +0.048), 7 days |
| A_v51_max_probability | all | 4800 | 373 | 0.07771 | 0.06485 | 0.3887 | -0.062 (-0.208 to +0.062), 16 days |
| B_v13_diversified_cap2 | all | 4800 | 338 | 0.07042 | 0.0608 | 0.0 | -0.792 (-1.458 to -0.250), 16 days |
| B3_diversified_cap3 | all | 4800 | 376 | 0.07833 | 0.06444 | 0.0 | +0.000 (-0.292 to +0.312), 16 days |
| C_balanced_marginal | all | 4800 | 378 | 0.07875 | 0.06472 | 0.4908 | +0.042 (-0.167 to +0.250), 16 days |
| D_uncertainty_adjusted | all | 4800 | 364 | 0.07583 | 0.06449 | 0.3854 | -0.250 (-0.646 to +0.167), 16 days |
| E_v52_calibrated_joint | all | 4800 | 376 | 0.07833 | 0.06486 | 0.3979 | +0.000 (+0.000 to +0.000), 16 days |
| F_bayesian_model_average | all | 4800 | 366 | 0.07625 | 0.0647 | 0.375 | -0.208 (-0.562 to +0.146), 16 days |
| G_scenario_robust | all | 4800 | 348 | 0.0725 | 0.06176 | 0.3498 | -0.583 (-1.646 to +0.417), 16 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 2207 | 147.6 / 165 (1.49) | 147.3 / 165 (1.52) |
| 1-1 | 2207 | 251.0 / 270 (1.27) | 250.2 / 270 (1.34) |
| draw | 2207 | 538.3 / 596 (2.88) | 536.5 / 596 (2.97) |
| under_1_5 | 2207 | 511.2 / 539 (1.42) | 509.7 / 539 (1.5) |
| under_2_5 | 2207 | 1030.5 / 1046 (0.67) | 1029.8 / 1046 (0.7) |
| four_plus | 2207 | 702.4 / 720 (0.82) | 701.2 / 720 (0.88) |
| both_score | 2207 | 1183.0 / 1189 (0.26) | 1182.7 / 1189 (0.27) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 595 | 0.0387 | 0.0385 | 0.0403 |
| 0.05-0.08 | 1045 | 0.0644 | 0.0643 | 0.0756 |
| 0.08-0.11 | 432 | 0.0905 | 0.0912 | 0.0995 |
| 0.11-0.15 | 116 | 0.1274 | 0.1285 | 0.1293 |
| 0.15-1.00 | 19 | 0.1658 | 0.1668 | 0.2105 |

## 6. Terms chosen across the walk-forward days

* pool_dc: 15 of 16 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production_dc_pool | +0.00115 (+0.00017 to +0.00211), 16 days | +0.00077 (-0.00098 to +0.00242), 7 days | +0.029 (-0.019 to +0.075), 16 days | 99 / 98 of 1871 | 0.03841 | no |
| all_terms_forward_selection | -0.00193 (-0.00845 to +0.00376), 16 days | -0.00022 (-0.00446 to +0.00443), 7 days | +0.060 (-0.244 to +0.377), 16 days | 99 / 116 of 1871 | 0.89494 | no |
| conservative_forward_selection | -0.00249 (-0.00726 to +0.00156), 16 days | -0.00051 (-0.00335 to +0.00291), 7 days | +0.112 (-0.116 to +0.344), 16 days | 99 / 98 of 1871 | 0.99791 | no |
| low_goal_and_draw_fixed | -0.00128 (-0.00544 to +0.00282), 16 days | +0.00005 (-0.00532 to +0.00675), 7 days | -0.189 (-0.536 to +0.145), 16 days | 99 / 88 of 1871 | 0.77275 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

