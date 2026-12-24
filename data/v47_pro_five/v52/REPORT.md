# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-24T20:14:14.100113+00:00. Settled games: 3981 (2026-11-19 to 2026-12-24). Walk-forward test days: 2026-11-27 to 2026-12-24; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-24T20:14:14.100113+00:00 on 3981 games through 2026-12-24.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.338425, "w_goals": 0.263149}.
* Inner split gain: 0.001475 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2481 | 2.93916 / 2.9372 | 0.93024 / 0.93022 | 0.19896 / 0.19895 | 311 / 313 | 1202 / 1205 | 1283 / 1283 |
| final | 966 | 2.95302 / 2.95161 | 0.92967 / 0.92963 | 0.20673 / 0.20665 | 115 / 114 | 470 / 468 | 482 / 478 |
| all | 3447 | 2.94304 / 2.94124 | 0.93008 / 0.93005 | 0.20114 / 0.20111 | 426 / 427 | 1672 / 1673 | 1765 / 1761 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00189 (+0.00054 to +0.00337), 21 days; big games only (223): +0.00211 (+0.00039 to +0.00407), 19 days
* final: -0.00031 (-0.00368 to +0.00227), 7 days; big games only (57): +0.00847 (-0.00577 to +0.02581), 5 days
* all: +0.00134 (-0.00001 to +0.00275), 28 days; big games only (280): +0.00344 (+0.00016 to +0.00757), 24 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 192908 | 13811 / 13824 | 12874.4 / 12682.8 | +0.061 (-0.002 to +0.129), 21 days |
| development, big games | 2261 | 107 / 106 | 135.2 / 133.9 | +0.004 (-0.079 to +0.106), 17 days |
| final, all leagues | 79845 | 4363 / 4377 | 5481.5 / 5225.9 | -0.158 (-1.005 to +0.448), 7 days |
| final, big games | 416 | 14 / 16 | 25.1 / 24.2 | +0.333 (+0.000 to +1.000), 5 days |
| all, all leagues | 272753 | 18174 / 18201 | 18355.8 / 17908.7 | +0.007 (-0.217 to +0.174), 28 days |
| all, big games | 2677 | 121 / 122 | 160.2 / 158.1 | +0.079 (-0.047 to +0.267), 22 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 6300 | 408 | 0.06476 | 0.06614 | 0.3665 | -0.127 (-0.254 to +0.016), 21 days |
| B_v13_diversified_cap2 | development | 6300 | 391 | 0.06206 | 0.06213 | 0.0 | -0.397 (-0.952 to +0.111), 21 days |
| B3_diversified_cap3 | development | 6300 | 414 | 0.06571 | 0.06579 | 0.0 | -0.032 (-0.333 to +0.254), 21 days |
| C_balanced_marginal | development | 6300 | 418 | 0.06635 | 0.06601 | 0.471 | +0.032 (-0.159 to +0.190), 21 days |
| D_uncertainty_adjusted | development | 6300 | 398 | 0.06317 | 0.06577 | 0.3663 | -0.286 (-0.619 to +0.016), 21 days |
| E_v52_calibrated_joint | development | 6300 | 416 | 0.06603 | 0.06616 | 0.376 | +0.000 (+0.000 to +0.000), 21 days |
| F_bayesian_model_average | development | 6300 | 401 | 0.06365 | 0.06596 | 0.3535 | -0.238 (-0.540 to +0.048), 21 days |
| G_scenario_robust | development | 6300 | 417 | 0.06619 | 0.06307 | 0.3343 | +0.016 (-0.698 to +0.762), 21 days |
| A_v51_max_probability | final | 2100 | 159 | 0.07571 | 0.07137 | 0.3957 | +0.238 (-0.333 to +1.095), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 138 | 0.06571 | 0.06698 | 0.0 | -0.762 (-1.619 to +0.238), 7 days |
| B3_diversified_cap3 | final | 2100 | 156 | 0.07429 | 0.07107 | 0.0 | +0.095 (-0.238 to +0.524), 7 days |
| C_balanced_marginal | final | 2100 | 161 | 0.07667 | 0.07131 | 0.4771 | +0.333 (-0.190 to +0.714), 7 days |
| D_uncertainty_adjusted | final | 2100 | 151 | 0.0719 | 0.0712 | 0.3405 | -0.143 (-0.571 to +0.286), 7 days |
| E_v52_calibrated_joint | final | 2100 | 154 | 0.07333 | 0.07148 | 0.3848 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 156 | 0.07429 | 0.07121 | 0.3195 | +0.095 (-0.190 to +0.429), 7 days |
| G_scenario_robust | final | 2100 | 157 | 0.07476 | 0.06823 | 0.3752 | +0.143 (-1.048 to +1.619), 7 days |
| A_v51_max_probability | all | 8400 | 567 | 0.0675 | 0.06744 | 0.3738 | -0.036 (-0.226 to +0.202), 28 days |
| B_v13_diversified_cap2 | all | 8400 | 529 | 0.06298 | 0.06334 | 0.0 | -0.488 (-0.976 to -0.024), 28 days |
| B3_diversified_cap3 | all | 8400 | 570 | 0.06786 | 0.06711 | 0.0 | -0.000 (-0.250 to +0.226), 28 days |
| C_balanced_marginal | all | 8400 | 579 | 0.06893 | 0.06733 | 0.4725 | +0.107 (-0.083 to +0.286), 28 days |
| D_uncertainty_adjusted | all | 8400 | 549 | 0.06536 | 0.06713 | 0.3599 | -0.250 (-0.536 to +0.012), 28 days |
| E_v52_calibrated_joint | all | 8400 | 570 | 0.06786 | 0.06749 | 0.3782 | +0.000 (+0.000 to +0.000), 28 days |
| F_bayesian_model_average | all | 8400 | 557 | 0.06631 | 0.06727 | 0.345 | -0.155 (-0.417 to +0.071), 28 days |
| G_scenario_robust | all | 8400 | 574 | 0.06833 | 0.06436 | 0.3445 | +0.048 (-0.571 to +0.690), 28 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3447 | 241.5 / 244 (0.17) | 239.7 / 244 (0.29) |
| 1-1 | 3447 | 399.5 / 402 (0.13) | 393.9 / 402 (0.43) |
| draw | 3447 | 856.7 / 909 (2.07) | 846.1 / 909 (2.5) |
| under_1_5 | 3447 | 818.4 / 835 (0.67) | 810.7 / 835 (0.99) |
| under_2_5 | 3447 | 1638.5 / 1620 (-0.65) | 1629.5 / 1620 (-0.33) |
| four_plus | 3447 | 1072.8 / 1133 (2.26) | 1077.6 / 1133 (2.08) |
| both_score | 3447 | 1831.4 / 1845 (0.47) | 1830.4 / 1845 (0.51) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 914 | 0.0382 | 0.0382 | 0.0416 |
| 0.05-0.08 | 1497 | 0.064 | 0.0642 | 0.0681 |
| 0.08-0.11 | 736 | 0.0923 | 0.0935 | 0.0829 |
| 0.11-0.15 | 224 | 0.1274 | 0.1289 | 0.1339 |
| 0.15-1.00 | 76 | 0.1658 | 0.1681 | 0.1711 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 14 of 28 days
* pool_dc: 27 of 28 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00134 (-0.00001 to +0.00275), 28 days | -0.00031 (-0.00368 to +0.00227), 7 days | +0.007 (-0.217 to +0.174), 28 days | 121 / 122 of 2677 | 0.01785 | no |
| production_dc_pool | +0.00104 (+0.00012 to +0.00199), 28 days | +0.00012 (-0.00199 to +0.00194), 7 days | -0.039 (-0.318 to +0.165), 28 days | 121 / 120 of 2677 | 0.09247 | no |
| all_terms_forward_selection | -0.00105 (-0.00562 to +0.00314), 28 days | -0.00146 (-0.01091 to +0.00629), 7 days | +0.046 (-0.295 to +0.323), 28 days | 121 / 146 of 2677 | 0.42528 | no |
| conservative_forward_selection | -0.00194 (-0.00572 to +0.00130), 28 days | -0.00250 (-0.01278 to +0.00462), 7 days | +0.096 (-0.110 to +0.323), 28 days | 121 / 121 of 2677 | 0.90753 | no |
| low_goal_and_draw_fixed | -0.00042 (-0.00337 to +0.00264), 28 days | +0.00248 (-0.00109 to +0.00555), 7 days | -0.038 (-0.283 to +0.190), 28 days | 121 / 106 of 2677 | 0.82754 | no |

## 8. Reading

The V52 layer lowers the log loss on average on unseen days, but the 95% range includes zero. Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

