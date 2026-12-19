# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-19T08:32:28.335616+00:00. Settled games: 3080 (2026-11-19 to 2026-12-18). Walk-forward test days: 2026-11-27 to 2026-12-18; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-19T08:32:28.335616+00:00 on 3080 games through 2026-12-18.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.369613, "w_goals": 0.301378}.
* Inner split gain: 0.001834 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 1816 | 2.94445 / 2.94195 | 0.9299 / 0.9299 | 0.1988 / 0.19881 | 239 / 236 | 890 / 892 | 941 / 941 |
| final | 730 | 2.92175 / 2.9196 | 0.93047 / 0.9303 | 0.19865 / 0.1987 | 91 / 90 | 343 / 344 | 373 / 372 |
| all | 2546 | 2.93794 / 2.93554 | 0.93007 / 0.93001 | 0.19876 / 0.19878 | 330 / 326 | 1233 / 1236 | 1314 / 1313 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00245 (+0.00089 to +0.00442), 15 days; big games only (175): +0.00427 (-0.00153 to +0.01144), 15 days
* final: +0.00188 (-0.00085 to +0.00474), 7 days; big games only (66): -0.00049 (-0.00844 to +0.00571), 5 days
* all: +0.00227 (+0.00085 to +0.00391), 22 days; big games only (241): +0.00308 (-0.00166 to +0.00876), 20 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 145988 | 10739 / 10777 | 10017.1 / 9783.6 | +0.027 (-0.033 to +0.080), 15 days |
| development, big games | 1865 | 105 / 104 | 118.5 / 116.6 | -0.216 (-0.631 to +0.056), 13 days |
| final, all leagues | 48959 | 3293 / 3273 | 3171.0 / 3055.6 | +0.046 (-0.111 to +0.199), 7 days |
| final, big games | 549 | 14 / 13 | 32.7 / 31.8 | -0.087 (-0.260 to +0.000), 5 days |
| all, all leagues | 194947 | 14032 / 14050 | 13188.1 / 12839.2 | +0.033 (-0.032 to +0.094), 22 days |
| all, big games | 2414 | 119 / 117 | 151.1 / 148.4 | -0.180 (-0.471 to +0.020), 18 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 4500 | 349 | 0.07756 | 0.06448 | 0.3196 | +0.111 (-0.067 to +0.311), 15 days |
| B_v13_diversified_cap2 | development | 4500 | 321 | 0.07133 | 0.06081 | 0.0 | -0.511 (-1.244 to +0.267), 15 days |
| B3_diversified_cap3 | development | 4500 | 339 | 0.07533 | 0.0642 | 0.0 | -0.111 (-0.511 to +0.244), 15 days |
| C_balanced_marginal | development | 4500 | 340 | 0.07556 | 0.06435 | 0.4173 | -0.089 (-0.356 to +0.156), 15 days |
| D_uncertainty_adjusted | development | 4500 | 308 | 0.06844 | 0.06407 | 0.3438 | -0.800 (-1.200 to -0.422), 15 days |
| E_v52_calibrated_joint | development | 4500 | 344 | 0.07644 | 0.06451 | 0.3269 | +0.000 (+0.000 to +0.000), 15 days |
| F_bayesian_model_average | development | 4500 | 314 | 0.06978 | 0.06431 | 0.3342 | -0.667 (-1.044 to -0.311), 15 days |
| G_scenario_robust | development | 4500 | 344 | 0.07644 | 0.06141 | 0.3056 | -0.000 (-1.022 to +1.044), 15 days |
| A_v51_max_probability | final | 2100 | 106 | 0.05048 | 0.06592 | 0.3643 | -0.143 (-0.333 to +0.000), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 100 | 0.04762 | 0.06187 | 0.0 | -0.429 (-1.143 to +0.095), 7 days |
| B3_diversified_cap3 | final | 2100 | 108 | 0.05143 | 0.06564 | 0.0 | -0.048 (-0.381 to +0.286), 7 days |
| C_balanced_marginal | final | 2100 | 111 | 0.05286 | 0.06586 | 0.4914 | +0.095 (-0.143 to +0.333), 7 days |
| D_uncertainty_adjusted | final | 2100 | 105 | 0.05 | 0.06568 | 0.3486 | -0.190 (-0.524 to +0.143), 7 days |
| E_v52_calibrated_joint | final | 2100 | 109 | 0.0519 | 0.06602 | 0.3905 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 108 | 0.05143 | 0.06577 | 0.3271 | -0.048 (-0.333 to +0.238), 7 days |
| G_scenario_robust | final | 2100 | 102 | 0.04857 | 0.06285 | 0.311 | -0.333 (-1.190 to +0.571), 7 days |
| A_v51_max_probability | all | 6600 | 455 | 0.06894 | 0.06494 | 0.3338 | +0.030 (-0.121 to +0.182), 22 days |
| B_v13_diversified_cap2 | all | 6600 | 421 | 0.06379 | 0.06115 | 0.0 | -0.485 (-1.015 to +0.045), 22 days |
| B3_diversified_cap3 | all | 6600 | 447 | 0.06773 | 0.06466 | 0.0 | -0.091 (-0.379 to +0.182), 22 days |
| C_balanced_marginal | all | 6600 | 451 | 0.06833 | 0.06483 | 0.4409 | -0.030 (-0.242 to +0.167), 22 days |
| D_uncertainty_adjusted | all | 6600 | 413 | 0.06258 | 0.06458 | 0.3453 | -0.606 (-0.924 to -0.303), 22 days |
| E_v52_calibrated_joint | all | 6600 | 453 | 0.06864 | 0.06499 | 0.3471 | +0.000 (+0.000 to +0.000), 22 days |
| F_bayesian_model_average | all | 6600 | 422 | 0.06394 | 0.06477 | 0.332 | -0.470 (-0.788 to -0.182), 22 days |
| G_scenario_robust | all | 6600 | 446 | 0.06758 | 0.06187 | 0.3073 | -0.106 (-0.848 to +0.682), 22 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 2546 | 166.6 / 185 (1.48) | 166.1 / 185 (1.53) |
| 1-1 | 2546 | 287.6 / 299 (0.71) | 285.5 / 299 (0.85) |
| draw | 2546 | 611.4 / 676 (3.01) | 608.3 / 676 (3.16) |
| under_1_5 | 2546 | 590.3 / 605 (0.7) | 584.2 / 605 (0.99) |
| under_2_5 | 2546 | 1191.3 / 1186 (-0.21) | 1184.4 / 1186 (0.06) |
| four_plus | 2546 | 800.1 / 836 (1.56) | 806.3 / 836 (1.29) |
| both_score | 2546 | 1360.5 / 1362 (0.06) | 1362.3 / 1362 (-0.01) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 744 | 0.0383 | 0.0381 | 0.043 |
| 0.05-0.08 | 1171 | 0.064 | 0.0639 | 0.0743 |
| 0.08-0.11 | 497 | 0.0905 | 0.0916 | 0.0966 |
| 0.11-0.15 | 113 | 0.1273 | 0.1283 | 0.115 |
| 0.15-1.00 | 21 | 0.1587 | 0.1602 | 0.2381 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 8 of 22 days
* pool_dc: 21 of 22 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00227 (+0.00085 to +0.00391), 22 days | +0.00188 (-0.00085 to +0.00474), 7 days | +0.033 (-0.032 to +0.094), 22 days | 119 / 117 of 2414 | 0.00845 | yes |
| production_dc_pool | +0.00171 (+0.00064 to +0.00294), 22 days | +0.00068 (-0.00100 to +0.00240), 7 days | +0.007 (-0.048 to +0.055), 22 days | 119 / 117 of 2414 | 0.02624 | no |
| all_terms_forward_selection | -0.00094 (-0.00731 to +0.00434), 22 days | +0.00077 (-0.00233 to +0.00335), 7 days | -0.032 (-0.222 to +0.162), 22 days | 119 / 113 of 2414 | 0.26173 | no |
| conservative_forward_selection | -0.00078 (-0.00504 to +0.00268), 22 days | +0.00108 (-0.00183 to +0.00392), 7 days | +0.011 (-0.136 to +0.183), 22 days | 119 / 113 of 2414 | 0.26173 | no |
| low_goal_and_draw_fixed | -0.00061 (-0.00469 to +0.00372), 22 days | +0.00027 (-0.00363 to +0.00417), 7 days | -0.309 (-0.655 to +0.007), 22 days | 119 / 102 of 2414 | 0.9331 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

