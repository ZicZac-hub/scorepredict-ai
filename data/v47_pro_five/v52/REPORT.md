# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-22T09:32:26.934222+00:00. Settled games: 3853 (2026-11-19 to 2026-12-21). Walk-forward test days: 2026-11-27 to 2026-12-21; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-22T09:32:26.934222+00:00 on 3853 games through 2026-12-21.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.357051, "w_goals": 0.287966}.
* Inner split gain: 0.001693 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2337 | 2.94174 / 2.93969 | 0.9302 / 0.93017 | 0.19877 / 0.19876 | 297 / 297 | 1142 / 1145 | 1211 / 1210 |
| final | 982 | 2.9411 / 2.93897 | 0.93096 / 0.93086 | 0.20564 / 0.20548 | 114 / 113 | 463 / 460 | 485 / 484 |
| all | 3319 | 2.94155 / 2.93947 | 0.93042 / 0.93037 | 0.2008 / 0.20075 | 411 / 410 | 1605 / 1605 | 1696 / 1694 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00212 (+0.00070 to +0.00377), 18 days; big games only (219): +0.00240 (+0.00052 to +0.00455), 18 days
* final: +0.00172 (-0.00042 to +0.00334), 7 days; big games only (59): +0.01222 (-0.00411 to +0.03345), 5 days
* all: +0.00201 (+0.00082 to +0.00333), 25 days; big games only (278): +0.00453 (+0.00074 to +0.00983), 23 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 190737 | 13713 / 13702 | 12718.4 / 12531.4 | +0.065 (-0.011 to +0.148), 18 days |
| development, big games | 2255 | 103 / 106 | 135.3 / 133.8 | +0.061 (+0.000 to +0.162), 16 days |
| final, all leagues | 80384 | 4306 / 4331 | 5504.0 / 5239.2 | +0.131 (+0.050 to +0.214), 7 days |
| final, big games | 421 | 13 / 16 | 25.4 / 24.6 | +0.480 (+0.000 to +1.147), 5 days |
| all, all leagues | 271121 | 18019 / 18033 | 18222.4 / 17770.6 | +0.084 (+0.021 to +0.148), 25 days |
| all, big games | 2676 | 116 / 122 | 160.8 / 158.4 | +0.161 (+0.030 to +0.349), 21 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 5400 | 353 | 0.06537 | 0.06528 | 0.3694 | -0.148 (-0.296 to -0.019), 18 days |
| B_v13_diversified_cap2 | development | 5400 | 335 | 0.06204 | 0.06131 | 0.0 | -0.481 (-1.037 to +0.093), 18 days |
| B3_diversified_cap3 | development | 5400 | 361 | 0.06685 | 0.06492 | 0.0 | -0.000 (-0.315 to +0.296), 18 days |
| C_balanced_marginal | development | 5400 | 362 | 0.06704 | 0.06515 | 0.4704 | +0.019 (-0.204 to +0.204), 18 days |
| D_uncertainty_adjusted | development | 5400 | 342 | 0.06333 | 0.06489 | 0.3648 | -0.352 (-0.778 to +0.019), 18 days |
| E_v52_calibrated_joint | development | 5400 | 361 | 0.06685 | 0.0653 | 0.3756 | +0.000 (+0.000 to +0.000), 18 days |
| F_bayesian_model_average | development | 5400 | 344 | 0.0637 | 0.06511 | 0.3572 | -0.315 (-0.648 to -0.000), 18 days |
| G_scenario_robust | development | 5400 | 366 | 0.06778 | 0.06225 | 0.3343 | +0.093 (-0.667 to +0.870), 18 days |
| A_v51_max_probability | final | 2100 | 124 | 0.05905 | 0.06891 | 0.4129 | -0.190 (-0.429 to +0.048), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 117 | 0.05571 | 0.06451 | 0.0 | -0.524 (-1.381 to +0.571), 7 days |
| B3_diversified_cap3 | final | 2100 | 126 | 0.06 | 0.06857 | 0.0 | -0.095 (-0.333 to +0.143), 7 days |
| C_balanced_marginal | final | 2100 | 131 | 0.06238 | 0.06886 | 0.4924 | +0.143 (-0.286 to +0.476), 7 days |
| D_uncertainty_adjusted | final | 2100 | 121 | 0.05762 | 0.0687 | 0.3871 | -0.333 (-0.714 to -0.000), 7 days |
| E_v52_calibrated_joint | final | 2100 | 128 | 0.06095 | 0.069 | 0.4105 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 127 | 0.06048 | 0.06874 | 0.3557 | -0.048 (-0.286 to +0.238), 7 days |
| G_scenario_robust | final | 2100 | 110 | 0.05238 | 0.06583 | 0.3514 | -0.857 (-1.619 to -0.190), 7 days |
| A_v51_max_probability | all | 7500 | 477 | 0.0636 | 0.0663 | 0.3816 | -0.160 (-0.280 to -0.040), 25 days |
| B_v13_diversified_cap2 | all | 7500 | 452 | 0.06027 | 0.06221 | 0.0 | -0.493 (-0.987 to +0.040), 25 days |
| B3_diversified_cap3 | all | 7500 | 487 | 0.06493 | 0.06594 | 0.0 | -0.027 (-0.267 to +0.213), 25 days |
| C_balanced_marginal | all | 7500 | 493 | 0.06573 | 0.06619 | 0.4765 | +0.053 (-0.147 to +0.240), 25 days |
| D_uncertainty_adjusted | all | 7500 | 463 | 0.06173 | 0.06596 | 0.3711 | -0.347 (-0.653 to -0.053), 25 days |
| E_v52_calibrated_joint | all | 7500 | 489 | 0.0652 | 0.06634 | 0.3853 | +0.000 (+0.000 to +0.000), 25 days |
| F_bayesian_model_average | all | 7500 | 471 | 0.0628 | 0.06613 | 0.3568 | -0.240 (-0.507 to +0.013), 25 days |
| G_scenario_robust | all | 7500 | 476 | 0.06347 | 0.06325 | 0.3391 | -0.173 (-0.800 to +0.467), 25 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3319 | 230.7 / 235 (0.29) | 228.9 / 235 (0.42) |
| 1-1 | 3319 | 384.6 / 385 (0.02) | 379.2 / 385 (0.32) |
| draw | 3319 | 824.0 / 875 (2.06) | 813.8 / 875 (2.48) |
| under_1_5 | 3319 | 784.8 / 794 (0.38) | 777.0 / 794 (0.71) |
| under_2_5 | 3319 | 1573.8 / 1550 (-0.85) | 1564.5 / 1550 (-0.52) |
| four_plus | 3319 | 1035.5 / 1091 (2.12) | 1040.9 / 1091 (1.91) |
| both_score | 3319 | 1768.4 / 1784 (0.55) | 1767.7 / 1784 (0.57) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 890 | 0.0383 | 0.0383 | 0.0404 |
| 0.05-0.08 | 1455 | 0.064 | 0.0643 | 0.0687 |
| 0.08-0.11 | 700 | 0.0921 | 0.0933 | 0.0857 |
| 0.11-0.15 | 208 | 0.1268 | 0.1282 | 0.1346 |
| 0.15-1.00 | 66 | 0.1663 | 0.1687 | 0.1667 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 11 of 25 days
* pool_dc: 24 of 25 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00201 (+0.00082 to +0.00333), 25 days | +0.00172 (-0.00042 to +0.00334), 7 days | +0.084 (+0.021 to +0.148), 25 days | 116 / 122 of 2676 | 0.00732 | yes |
| production_dc_pool | +0.00148 (+0.00060 to +0.00243), 25 days | +0.00118 (-0.00024 to +0.00240), 7 days | +0.055 (-0.004 to +0.118), 25 days | 116 / 121 of 2676 | 0.02164 | no |
| all_terms_forward_selection | -0.00020 (-0.00493 to +0.00410), 25 days | +0.00098 (-0.00175 to +0.00340), 7 days | +0.146 (-0.015 to +0.325), 25 days | 116 / 145 of 2676 | 0.34502 | no |
| conservative_forward_selection | -0.00133 (-0.00473 to +0.00150), 25 days | -0.00047 (-0.00289 to +0.00182), 7 days | +0.063 (-0.087 to +0.235), 25 days | 116 / 121 of 2676 | 0.94612 | no |
| low_goal_and_draw_fixed | -0.00114 (-0.00428 to +0.00217), 25 days | -0.00058 (-0.00330 to +0.00240), 7 days | -0.079 (-0.329 to +0.156), 25 days | 116 / 106 of 2676 | 0.94612 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its five most likely lines hit more same-day pairs than the base (95% range above zero). At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

