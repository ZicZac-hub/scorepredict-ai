# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-26T09:02:36.540104+00:00. Settled games: 4032 (2026-11-19 to 2026-12-25). Walk-forward test days: 2026-11-27 to 2026-12-25; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-26T09:02:36.540104+00:00 on 4032 games through 2026-12-25.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.340226, "w_goals": 0.280316}.
* Inner split gain: 0.001542 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2544 | 2.93644 / 2.9345 | 0.93001 / 0.92997 | 0.19862 / 0.19861 | 320 / 320 | 1234 / 1234 | 1316 / 1316 |
| final | 954 | 2.94938 / 2.94758 | 0.92977 / 0.92975 | 0.2068 / 0.20667 | 115 / 113 | 467 / 466 | 476 / 474 |
| all | 3498 | 2.93997 / 2.93806 | 0.92995 / 0.92991 | 0.20085 / 0.20081 | 435 / 433 | 1701 / 1700 | 1792 / 1790 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00192 (+0.00066 to +0.00331), 22 days; big games only (241): +0.00153 (-0.00101 to +0.00396), 20 days
* final: +0.00079 (-0.00331 to +0.00390), 7 days; big games only (39): +0.01453 (+0.00299 to +0.03191), 4 days
* all: +0.00165 (+0.00030 to +0.00299), 29 days; big games only (280): +0.00369 (+0.00034 to +0.00784), 24 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 194234 | 13918 / 13930 | 12972.5 / 12777.5 | +0.091 (+0.024 to +0.162), 22 days |
| development, big games | 2414 | 108 / 110 | 145.3 / 143.6 | +0.045 (+0.000 to +0.127), 18 days |
| final, all leagues | 79604 | 4363 / 4370 | 5482.3 / 5222.7 | -0.132 (-1.340 to +0.734), 7 days |
| final, big games | 263 | 9 / 12 | 15.6 / 14.9 | +0.600 (+0.000 to +1.250), 4 days |
| all, all leagues | 273838 | 18281 / 18300 | 18454.8 / 18000.2 | +0.037 (-0.257 to +0.260), 29 days |
| all, big games | 2677 | 117 / 122 | 160.8 / 158.5 | +0.146 (+0.007 to +0.331), 22 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 6600 | 431 | 0.0653 | 0.06629 | 0.3638 | -0.167 (-0.303 to -0.030), 22 days |
| B_v13_diversified_cap2 | development | 6600 | 412 | 0.06242 | 0.06227 | 0.0 | -0.455 (-1.000 to +0.106), 22 days |
| B3_diversified_cap3 | development | 6600 | 440 | 0.06667 | 0.06595 | 0.0 | -0.030 (-0.318 to +0.242), 22 days |
| C_balanced_marginal | development | 6600 | 445 | 0.06742 | 0.06617 | 0.4661 | +0.045 (-0.136 to +0.212), 22 days |
| D_uncertainty_adjusted | development | 6600 | 416 | 0.06303 | 0.06592 | 0.3638 | -0.394 (-0.742 to -0.045), 22 days |
| E_v52_calibrated_joint | development | 6600 | 442 | 0.06697 | 0.06632 | 0.3718 | +0.000 (+0.000 to +0.000), 22 days |
| F_bayesian_model_average | development | 6600 | 424 | 0.06424 | 0.06611 | 0.3489 | -0.273 (-0.561 to +0.015), 22 days |
| G_scenario_robust | development | 6600 | 441 | 0.06682 | 0.06322 | 0.3276 | -0.015 (-0.697 to +0.727), 22 days |
| A_v51_max_probability | final | 2100 | 169 | 0.08048 | 0.07282 | 0.4095 | -0.048 (-1.048 to +1.286), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 150 | 0.07143 | 0.06833 | 0.0 | -0.952 (-1.571 to -0.286), 7 days |
| B3_diversified_cap3 | final | 2100 | 170 | 0.08095 | 0.07251 | 0.0 | +0.000 (-0.190 to +0.190), 7 days |
| C_balanced_marginal | final | 2100 | 172 | 0.0819 | 0.07277 | 0.4938 | +0.095 (-0.381 to +0.524), 7 days |
| D_uncertainty_adjusted | final | 2100 | 163 | 0.07762 | 0.07269 | 0.3443 | -0.333 (-0.762 to +0.048), 7 days |
| E_v52_calibrated_joint | final | 2100 | 170 | 0.08095 | 0.07295 | 0.4 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 167 | 0.07952 | 0.07266 | 0.3233 | -0.143 (-0.667 to +0.429), 7 days |
| G_scenario_robust | final | 2100 | 176 | 0.08381 | 0.06963 | 0.4048 | +0.286 (-1.429 to +2.143), 7 days |
| A_v51_max_probability | all | 8700 | 600 | 0.06897 | 0.06787 | 0.3748 | -0.138 (-0.402 to +0.172), 29 days |
| B_v13_diversified_cap2 | all | 8700 | 562 | 0.0646 | 0.06374 | 0.0 | -0.575 (-1.023 to -0.103), 29 days |
| B3_diversified_cap3 | all | 8700 | 610 | 0.07011 | 0.06753 | 0.0 | -0.023 (-0.241 to +0.195), 29 days |
| C_balanced_marginal | all | 8700 | 617 | 0.07092 | 0.06776 | 0.4728 | +0.057 (-0.126 to +0.230), 29 days |
| D_uncertainty_adjusted | all | 8700 | 579 | 0.06655 | 0.06755 | 0.3591 | -0.379 (-0.667 to -0.103), 29 days |
| E_v52_calibrated_joint | all | 8700 | 612 | 0.07034 | 0.06792 | 0.3786 | +0.000 (+0.000 to +0.000), 29 days |
| F_bayesian_model_average | all | 8700 | 591 | 0.06793 | 0.06769 | 0.3428 | -0.241 (-0.494 to +0.011), 29 days |
| G_scenario_robust | all | 8700 | 617 | 0.07092 | 0.06477 | 0.3462 | +0.057 (-0.632 to +0.759), 29 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3498 | 246.3 / 245 (-0.09) | 244.2 / 245 (0.05) |
| 1-1 | 3498 | 406.0 / 409 (0.16) | 400.1 / 409 (0.47) |
| draw | 3498 | 870.8 / 920 (1.93) | 859.6 / 920 (2.39) |
| under_1_5 | 3498 | 832.9 / 846 (0.53) | 824.7 / 846 (0.86) |
| under_2_5 | 3498 | 1666.0 / 1645 (-0.73) | 1656.3 / 1645 (-0.39) |
| four_plus | 3498 | 1086.0 / 1145 (2.2) | 1091.3 / 1145 (2.0) |
| both_score | 3498 | 1855.8 / 1871 (0.52) | 1854.9 / 1871 (0.55) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 921 | 0.0382 | 0.0382 | 0.0413 |
| 0.05-0.08 | 1516 | 0.064 | 0.0643 | 0.0666 |
| 0.08-0.11 | 746 | 0.0924 | 0.0936 | 0.0831 |
| 0.11-0.15 | 235 | 0.1273 | 0.1289 | 0.1319 |
| 0.15-1.00 | 80 | 0.1661 | 0.1688 | 0.1625 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 15 of 29 days
* pool_dc: 28 of 29 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00165 (+0.00030 to +0.00299), 29 days | +0.00079 (-0.00331 to +0.00390), 7 days | +0.037 (-0.257 to +0.260), 29 days | 117 / 122 of 2677 | 0.01206 | no |
| production_dc_pool | +0.00120 (+0.00028 to +0.00209), 29 days | +0.00052 (-0.00192 to +0.00250), 7 days | -0.019 (-0.287 to +0.169), 29 days | 117 / 119 of 2677 | 0.01206 | no |
| all_terms_forward_selection | -0.00035 (-0.00466 to +0.00373), 29 days | +0.00091 (-0.00726 to +0.00806), 7 days | +0.091 (-0.255 to +0.370), 29 days | 117 / 145 of 2677 | 0.35554 | no |
| conservative_forward_selection | -0.00155 (-0.00521 to +0.00148), 29 days | -0.00089 (-0.01060 to +0.00591), 7 days | +0.061 (-0.156 to +0.302), 29 days | 117 / 119 of 2677 | 0.86753 | no |
| low_goal_and_draw_fixed | -0.00053 (-0.00323 to +0.00230), 29 days | +0.00097 (-0.00206 to +0.00415), 7 days | -0.032 (-0.280 to +0.202), 29 days | 117 / 106 of 2677 | 0.86753 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

