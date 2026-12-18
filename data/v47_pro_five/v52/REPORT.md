# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-17T23:52:21.831625+00:00. Settled games: 3439 (2026-11-19 to 2026-12-17). Walk-forward test days: 2026-11-27 to 2026-12-17; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's market base. **Base live:** V51's full-evidence grid.

## 1. Layer in force for new predictions

* Fitted 2026-12-17T23:52:21.831625+00:00 on 3439 games through 2026-12-17.
* Terms switched on: pool_dc.
* Parameters: {"w_dc": 0.385799}.
* Inner split gain: 0.00161 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2048 | 2.93328 / 2.93135 | 0.92917 / 0.92922 | 0.19882 / 0.19885 | 263 / 262 | 1014 / 1013 | 1056 / 1055 |
| final | 855 | 2.91115 / 2.9098 | 0.9286 / 0.92865 | 0.1954 / 0.19545 | 105 / 105 | 418 / 421 | 449 / 448 |
| all | 2903 | 2.92676 / 2.925 | 0.929 / 0.92905 | 0.19781 / 0.19785 | 368 / 367 | 1432 / 1434 | 1505 / 1503 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00135 (+0.00053 to +0.00223), 14 days; big games only (139): +0.00354 (+0.00029 to +0.00741), 14 days
* final: +0.00159 (+0.00046 to +0.00275), 7 days; big games only (84): +0.00115 (-0.00174 to +0.00528), 5 days
* all: +0.00143 (+0.00074 to +0.00213), 21 days; big games only (223): +0.00291 (+0.00037 to +0.00598), 19 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 209576 | 15373 / 15332 | 13825.7 / 13656.6 | +0.022 (-0.025 to +0.067), 14 days |
| development, big games | 1235 | 75 / 75 | 73.5 / 73.2 | +0.000 (+0.000 to +0.000), 12 days |
| final, all leagues | 67864 | 5002 / 5016 | 4330.9 / 4273.5 | -0.079 (-0.190 to +0.018), 7 days |
| final, big games | 1026 | 33 / 31 | 60.9 / 60.2 | -0.118 (-0.291 to +0.000), 5 days |
| all, all leagues | 277440 | 20375 / 20348 | 18156.6 / 17930.1 | -0.012 (-0.064 to +0.037), 21 days |
| all, big games | 2261 | 108 / 106 | 134.4 / 133.3 | -0.035 (-0.095 to +0.000), 17 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 4200 | 330 | 0.07857 | 0.06479 | 0.3902 | -0.071 (-0.214 to +0.048), 14 days |
| B_v13_diversified_cap2 | development | 4200 | 295 | 0.07024 | 0.06074 | 0.0 | -0.905 (-1.619 to -0.286), 14 days |
| B3_diversified_cap3 | development | 4200 | 334 | 0.07952 | 0.06438 | 0.0 | +0.024 (-0.286 to +0.357), 14 days |
| C_balanced_marginal | development | 4200 | 336 | 0.08 | 0.06466 | 0.4931 | +0.071 (-0.167 to +0.286), 14 days |
| D_uncertainty_adjusted | development | 4200 | 320 | 0.07619 | 0.06443 | 0.386 | -0.310 (-0.643 to +0.024), 14 days |
| E_v52_calibrated_joint | development | 4200 | 333 | 0.07929 | 0.0648 | 0.3964 | +0.000 (+0.000 to +0.000), 14 days |
| F_bayesian_model_average | development | 4200 | 328 | 0.0781 | 0.06464 | 0.3776 | -0.119 (-0.429 to +0.190), 14 days |
| G_scenario_robust | development | 4200 | 312 | 0.07429 | 0.06168 | 0.356 | -0.500 (-1.714 to +0.667), 14 days |
| A_v51_max_probability | final | 2076 | 135 | 0.06503 | 0.06752 | 0.3637 | +0.147 (-0.143 to +0.342), 7 days |
| B_v13_diversified_cap2 | final | 2076 | 136 | 0.06551 | 0.06344 | 0.0 | +0.215 (-0.429 to +0.979), 7 days |
| B3_diversified_cap3 | final | 2076 | 127 | 0.06118 | 0.06716 | 0.0 | -0.238 (-0.524 to -0.048), 7 days |
| C_balanced_marginal | final | 2076 | 137 | 0.06599 | 0.06736 | 0.4947 | +0.238 (-0.095 to +0.619), 7 days |
| D_uncertainty_adjusted | final | 2076 | 141 | 0.06792 | 0.06723 | 0.354 | +0.429 (+0.048 to +0.857), 7 days |
| E_v52_calibrated_joint | final | 2076 | 132 | 0.06358 | 0.06753 | 0.3719 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2076 | 136 | 0.06551 | 0.06737 | 0.3396 | +0.190 (-0.143 to +0.524), 7 days |
| G_scenario_robust | final | 2076 | 128 | 0.06166 | 0.06423 | 0.3247 | -0.182 (-0.810 to +0.532), 7 days |
| A_v51_max_probability | all | 6276 | 465 | 0.07409 | 0.06569 | 0.3815 | +0.001 (-0.140 to +0.130), 21 days |
| B_v13_diversified_cap2 | all | 6276 | 431 | 0.06867 | 0.06163 | 0.0 | -0.531 (-1.150 to -0.031), 21 days |
| B3_diversified_cap3 | all | 6276 | 461 | 0.07345 | 0.0653 | 0.0 | -0.063 (-0.302 to +0.190), 21 days |
| C_balanced_marginal | all | 6276 | 473 | 0.07537 | 0.06556 | 0.4936 | +0.127 (-0.079 to +0.333), 21 days |
| D_uncertainty_adjusted | all | 6276 | 461 | 0.07345 | 0.06535 | 0.3754 | -0.063 (-0.365 to +0.254), 21 days |
| E_v52_calibrated_joint | all | 6276 | 465 | 0.07409 | 0.0657 | 0.3883 | +0.000 (+0.000 to +0.000), 21 days |
| F_bayesian_model_average | all | 6276 | 464 | 0.07393 | 0.06554 | 0.365 | -0.016 (-0.254 to +0.222), 21 days |
| G_scenario_robust | all | 6276 | 440 | 0.07011 | 0.06252 | 0.3456 | -0.394 (-1.254 to +0.400), 21 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 2903 | 194.6 / 213 (1.38) | 194.2 / 213 (1.4) |
| 1-1 | 2903 | 329.7 / 349 (1.13) | 328.4 / 349 (1.21) |
| draw | 2903 | 707.6 / 772 (2.8) | 704.9 / 772 (2.92) |
| under_1_5 | 2903 | 673.7 / 701 (1.22) | 671.7 / 701 (1.31) |
| under_2_5 | 2903 | 1356.7 / 1362 (0.2) | 1356.1 / 1362 (0.23) |
| four_plus | 2903 | 922.7 / 944 (0.86) | 921.1 / 944 (0.93) |
| both_score | 2903 | 1553.8 / 1565 (0.42) | 1552.9 / 1565 (0.46) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 787 | 0.0384 | 0.0382 | 0.0368 |
| 0.05-0.08 | 1358 | 0.0645 | 0.0644 | 0.0729 |
| 0.08-0.11 | 571 | 0.0908 | 0.0915 | 0.1033 |
| 0.11-0.15 | 165 | 0.1269 | 0.1281 | 0.1273 |
| 0.15-1.00 | 22 | 0.1643 | 0.1655 | 0.2273 |

## 6. Terms chosen across the walk-forward days

* pool_dc: 20 of 21 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production_dc_pool | +0.00143 (+0.00074 to +0.00213), 21 days | +0.00159 (+0.00046 to +0.00275), 7 days | -0.012 (-0.064 to +0.037), 21 days | 108 / 106 of 2261 | 0.0036 | yes |
| all_terms_forward_selection | -0.00198 (-0.00719 to +0.00246), 21 days | -0.00215 (-0.00581 to +0.00158), 7 days | +0.016 (-0.232 to +0.266), 21 days | 108 / 125 of 2261 | 0.90538 | no |
| conservative_forward_selection | -0.00162 (-0.00558 to +0.00151), 21 days | +0.00002 (-0.00183 to +0.00155), 7 days | +0.059 (-0.123 to +0.252), 21 days | 108 / 107 of 2261 | 0.96082 | no |
| low_goal_and_draw_fixed | -0.00183 (-0.00497 to +0.00146), 21 days | -0.00277 (-0.00643 to +0.00129), 7 days | -0.144 (-0.428 to +0.129), 21 days | 108 / 95 of 2261 | 0.90538 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

