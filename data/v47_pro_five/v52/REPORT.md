# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-23T00:45:11.558867+00:00. Settled games: 3896 (2026-11-19 to 2026-12-22). Walk-forward test days: 2026-11-27 to 2026-12-22; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-23T00:45:11.558867+00:00 on 3896 games through 2026-12-22.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.356422, "w_goals": 0.299846}.
* Inner split gain: 0.001706 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2387 | 2.94131 / 2.9392 | 0.93027 / 0.93024 | 0.19863 / 0.19861 | 302 / 302 | 1160 / 1163 | 1236 / 1235 |
| final | 975 | 2.94992 / 2.94779 | 0.93117 / 0.93109 | 0.2061 / 0.20592 | 113 / 112 | 463 / 460 | 485 / 483 |
| all | 3362 | 2.94381 / 2.94169 | 0.93053 / 0.93048 | 0.2008 / 0.20073 | 415 / 414 | 1623 / 1623 | 1721 / 1718 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00228 (+0.00089 to +0.00394), 19 days; big games only (223): +0.00252 (+0.00068 to +0.00457), 19 days
* final: +0.00178 (-0.00029 to +0.00353), 7 days; big games only (57): +0.01121 (-0.00411 to +0.03245), 5 days
* all: +0.00214 (+0.00099 to +0.00345), 26 days; big games only (280): +0.00433 (+0.00066 to +0.00938), 24 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 191818 | 13761 / 13750 | 12797.4 / 12607.3 | +0.062 (-0.006 to +0.140), 19 days |
| development, big games | 2261 | 103 / 106 | 135.8 / 134.2 | +0.057 (+0.000 to +0.152), 17 days |
| final, all leagues | 80006 | 4312 / 4337 | 5473.3 / 5210.4 | +0.131 (+0.048 to +0.213), 7 days |
| final, big games | 416 | 13 / 16 | 25.0 / 24.2 | +0.480 (+0.000 to +1.147), 5 days |
| all, all leagues | 271824 | 18073 / 18087 | 18270.7 / 17817.7 | +0.081 (+0.022 to +0.141), 26 days |
| all, big games | 2677 | 116 / 122 | 160.8 / 158.5 | +0.153 (+0.014 to +0.338), 22 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 5700 | 366 | 0.06421 | 0.06556 | 0.3667 | -0.123 (-0.263 to +0.018), 19 days |
| B_v13_diversified_cap2 | development | 5700 | 345 | 0.06053 | 0.06158 | 0.0 | -0.491 (-1.035 to +0.053), 19 days |
| B3_diversified_cap3 | development | 5700 | 373 | 0.06544 | 0.06521 | 0.0 | -0.000 (-0.316 to +0.281), 19 days |
| C_balanced_marginal | development | 5700 | 375 | 0.06579 | 0.06543 | 0.4681 | +0.035 (-0.158 to +0.228), 19 days |
| D_uncertainty_adjusted | development | 5700 | 355 | 0.06228 | 0.06518 | 0.3616 | -0.316 (-0.702 to +0.053), 19 days |
| E_v52_calibrated_joint | development | 5700 | 373 | 0.06544 | 0.06558 | 0.3733 | +0.000 (+0.000 to +0.000), 19 days |
| F_bayesian_model_average | development | 5700 | 358 | 0.06281 | 0.06539 | 0.3526 | -0.263 (-0.579 to +0.053), 19 days |
| G_scenario_robust | development | 5700 | 376 | 0.06596 | 0.06252 | 0.3354 | +0.053 (-0.649 to +0.807), 19 days |
| A_v51_max_probability | final | 2100 | 128 | 0.06095 | 0.06842 | 0.4105 | -0.238 (-0.429 to -0.095), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 125 | 0.05952 | 0.06411 | 0.0 | -0.381 (-1.333 to +0.667), 7 days |
| B3_diversified_cap3 | final | 2100 | 132 | 0.06286 | 0.06811 | 0.0 | -0.048 (-0.333 to +0.190), 7 days |
| C_balanced_marginal | final | 2100 | 137 | 0.06524 | 0.06838 | 0.4952 | +0.190 (-0.238 to +0.524), 7 days |
| D_uncertainty_adjusted | final | 2100 | 126 | 0.06 | 0.06822 | 0.369 | -0.333 (-0.667 to +0.000), 7 days |
| E_v52_calibrated_joint | final | 2100 | 133 | 0.06333 | 0.06852 | 0.4057 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 132 | 0.06286 | 0.06827 | 0.3429 | -0.048 (-0.286 to +0.238), 7 days |
| G_scenario_robust | final | 2100 | 118 | 0.05619 | 0.06534 | 0.3419 | -0.714 (-1.524 to +0.000), 7 days |
| A_v51_max_probability | all | 7800 | 494 | 0.06333 | 0.06633 | 0.3785 | -0.154 (-0.269 to -0.051), 26 days |
| B_v13_diversified_cap2 | all | 7800 | 470 | 0.06026 | 0.06226 | 0.0 | -0.462 (-0.949 to +0.026), 26 days |
| B3_diversified_cap3 | all | 7800 | 505 | 0.06474 | 0.06599 | 0.0 | -0.013 (-0.244 to +0.205), 26 days |
| C_balanced_marginal | all | 7800 | 512 | 0.06564 | 0.06622 | 0.4754 | +0.077 (-0.115 to +0.256), 26 days |
| D_uncertainty_adjusted | all | 7800 | 481 | 0.06167 | 0.06599 | 0.3636 | -0.321 (-0.628 to -0.038), 26 days |
| E_v52_calibrated_joint | all | 7800 | 506 | 0.06487 | 0.06637 | 0.3821 | +0.000 (+0.000 to +0.000), 26 days |
| F_bayesian_model_average | all | 7800 | 490 | 0.06282 | 0.06616 | 0.35 | -0.205 (-0.474 to +0.038), 26 days |
| G_scenario_robust | all | 7800 | 494 | 0.06333 | 0.06328 | 0.3372 | -0.154 (-0.756 to +0.449), 26 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3362 | 233.6 / 237 (0.23) | 231.8 / 237 (0.35) |
| 1-1 | 3362 | 389.2 / 390 (0.04) | 383.7 / 390 (0.34) |
| draw | 3362 | 833.9 / 885 (2.05) | 823.8 / 885 (2.47) |
| under_1_5 | 3362 | 794.7 / 806 (0.47) | 786.7 / 806 (0.8) |
| under_2_5 | 3362 | 1593.7 / 1570 (-0.83) | 1584.2 / 1570 (-0.5) |
| four_plus | 3362 | 1049.5 / 1108 (2.22) | 1055.0 / 1108 (2.01) |
| both_score | 3362 | 1790.5 / 1808 (0.61) | 1789.9 / 1808 (0.63) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 905 | 0.0383 | 0.0383 | 0.0398 |
| 0.05-0.08 | 1473 | 0.064 | 0.0643 | 0.0686 |
| 0.08-0.11 | 707 | 0.0921 | 0.0933 | 0.0849 |
| 0.11-0.15 | 209 | 0.1268 | 0.1282 | 0.134 |
| 0.15-1.00 | 68 | 0.166 | 0.1683 | 0.1765 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 12 of 26 days
* pool_dc: 25 of 26 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00214 (+0.00099 to +0.00345), 26 days | +0.00178 (-0.00029 to +0.00353), 7 days | +0.081 (+0.022 to +0.141), 26 days | 116 / 122 of 2677 | 0.00468 | yes |
| production_dc_pool | +0.00153 (+0.00068 to +0.00246), 26 days | +0.00135 (-0.00010 to +0.00264), 7 days | +0.058 (+0.004 to +0.117), 26 days | 116 / 121 of 2677 | 0.01448 | no |
| all_terms_forward_selection | +0.00038 (-0.00422 to +0.00450), 26 days | +0.00272 (-0.00148 to +0.00739), 7 days | +0.184 (+0.007 to +0.371), 26 days | 116 / 145 of 2677 | 0.2786 | no |
| conservative_forward_selection | -0.00093 (-0.00429 to +0.00183), 26 days | +0.00069 (-0.00266 to +0.00434), 7 days | +0.132 (-0.053 to +0.343), 26 days | 116 / 121 of 2677 | 0.91568 | no |
| low_goal_and_draw_fixed | -0.00091 (-0.00401 to +0.00225), 26 days | -0.00004 (-0.00315 to +0.00316), 7 days | -0.048 (-0.298 to +0.182), 26 days | 116 / 106 of 2677 | 0.91568 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its five most likely lines hit more same-day pairs than the base (95% range above zero). At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

