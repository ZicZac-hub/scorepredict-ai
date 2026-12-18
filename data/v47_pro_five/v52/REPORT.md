# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-18T08:45:03.245220+00:00. Settled games: 3455 (2026-11-19 to 2026-12-17). Walk-forward test days: 2026-11-27 to 2026-12-17; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's market base. **Base live:** V51's full-evidence grid.

## 1. Layer in force for new predictions

* Fitted 2026-12-18T08:45:03.245220+00:00 on 3455 games through 2026-12-17.
* Terms switched on: pool_dc.
* Parameters: {"w_dc": 0.383792}.
* Inner split gain: 0.001585 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2048 | 2.93328 / 2.93135 | 0.92917 / 0.92922 | 0.19882 / 0.19885 | 263 / 262 | 1014 / 1013 | 1056 / 1055 |
| final | 871 | 2.91388 / 2.91259 | 0.92891 / 0.92896 | 0.19512 / 0.19516 | 106 / 106 | 424 / 427 | 457 / 456 |
| all | 2919 | 2.92749 / 2.92575 | 0.92909 / 0.92914 | 0.19772 / 0.19775 | 369 / 368 | 1438 / 1440 | 1513 / 1511 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00135 (+0.00053 to +0.00223), 14 days; big games only (139): +0.00354 (+0.00029 to +0.00741), 14 days
* final: +0.00140 (+0.00023 to +0.00261), 7 days; big games only (84): +0.00115 (-0.00174 to +0.00528), 5 days
* all: +0.00136 (+0.00069 to +0.00206), 21 days; big games only (223): +0.00291 (+0.00037 to +0.00598), 19 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 209576 | 15373 / 15332 | 13825.7 / 13656.6 | +0.022 (-0.025 to +0.067), 14 days |
| development, big games | 1235 | 75 / 75 | 73.5 / 73.2 | +0.000 (+0.000 to +0.000), 12 days |
| final, all leagues | 68291 | 5014 / 5028 | 4362.6 / 4304.9 | -0.048 (-0.110 to +0.021), 7 days |
| final, big games | 1026 | 33 / 31 | 60.9 / 60.2 | -0.118 (-0.291 to +0.000), 5 days |
| all, all leagues | 277867 | 20387 / 20360 | 18188.4 / 17961.5 | -0.001 (-0.042 to +0.040), 21 days |
| all, big games | 2261 | 108 / 106 | 134.4 / 133.3 | -0.035 (-0.095 to +0.000), 17 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 4200 | 318 | 0.07571 | 0.06483 | 0.3919 | -0.024 (-0.119 to +0.071), 14 days |
| B_v13_diversified_cap2 | development | 4200 | 284 | 0.06762 | 0.06077 | 0.0 | -0.833 (-1.571 to -0.238), 14 days |
| B3_diversified_cap3 | development | 4200 | 324 | 0.07714 | 0.06442 | 0.0 | +0.119 (-0.214 to +0.476), 14 days |
| C_balanced_marginal | development | 4200 | 323 | 0.0769 | 0.06471 | 0.4938 | +0.095 (-0.119 to +0.310), 14 days |
| D_uncertainty_adjusted | development | 4200 | 310 | 0.07381 | 0.06447 | 0.3907 | -0.214 (-0.595 to +0.143), 14 days |
| E_v52_calibrated_joint | development | 4200 | 319 | 0.07595 | 0.06484 | 0.3962 | +0.000 (+0.000 to +0.000), 14 days |
| F_bayesian_model_average | development | 4200 | 320 | 0.07619 | 0.06468 | 0.38 | +0.024 (-0.357 to +0.381), 14 days |
| G_scenario_robust | development | 4200 | 308 | 0.07333 | 0.06172 | 0.3555 | -0.262 (-1.333 to +0.762), 14 days |
| A_v51_max_probability | final | 2100 | 142 | 0.06762 | 0.06696 | 0.3648 | +0.143 (-0.143 to +0.333), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 139 | 0.06619 | 0.06293 | 0.0 | +0.000 (-0.429 to +0.381), 7 days |
| B3_diversified_cap3 | final | 2100 | 132 | 0.06286 | 0.06661 | 0.0 | -0.333 (-0.619 to -0.095), 7 days |
| C_balanced_marginal | final | 2100 | 144 | 0.06857 | 0.06681 | 0.4967 | +0.238 (-0.095 to +0.619), 7 days |
| D_uncertainty_adjusted | final | 2100 | 148 | 0.07048 | 0.06667 | 0.35 | +0.429 (+0.048 to +0.857), 7 days |
| E_v52_calibrated_joint | final | 2100 | 139 | 0.06619 | 0.06697 | 0.3733 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 143 | 0.0681 | 0.06682 | 0.3371 | +0.190 (-0.143 to +0.524), 7 days |
| G_scenario_robust | final | 2100 | 134 | 0.06381 | 0.06367 | 0.3314 | -0.238 (-0.810 to +0.476), 7 days |
| A_v51_max_probability | all | 6300 | 460 | 0.07302 | 0.06554 | 0.3829 | +0.032 (-0.079 to +0.143), 21 days |
| B_v13_diversified_cap2 | all | 6300 | 423 | 0.06714 | 0.06149 | 0.0 | -0.556 (-1.127 to -0.127), 21 days |
| B3_diversified_cap3 | all | 6300 | 456 | 0.07238 | 0.06515 | 0.0 | -0.032 (-0.286 to +0.238), 21 days |
| C_balanced_marginal | all | 6300 | 467 | 0.07413 | 0.06541 | 0.4948 | +0.143 (-0.063 to +0.349), 21 days |
| D_uncertainty_adjusted | all | 6300 | 458 | 0.0727 | 0.0652 | 0.3771 | -0.000 (-0.317 to +0.317), 21 days |
| E_v52_calibrated_joint | all | 6300 | 458 | 0.0727 | 0.06555 | 0.3886 | +0.000 (+0.000 to +0.000), 21 days |
| F_bayesian_model_average | all | 6300 | 463 | 0.07349 | 0.0654 | 0.3657 | +0.079 (-0.190 to +0.349), 21 days |
| G_scenario_robust | all | 6300 | 442 | 0.07016 | 0.06237 | 0.3475 | -0.254 (-1.016 to +0.444), 21 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 2919 | 195.7 / 214 (1.36) | 195.4 / 214 (1.39) |
| 1-1 | 2919 | 331.4 / 350 (1.09) | 330.1 / 350 (1.16) |
| draw | 2919 | 711.3 / 776 (2.81) | 708.6 / 776 (2.92) |
| under_1_5 | 2919 | 677.4 / 705 (1.22) | 675.5 / 705 (1.31) |
| under_2_5 | 2919 | 1364.2 / 1368 (0.14) | 1363.6 / 1368 (0.17) |
| four_plus | 2919 | 927.8 / 953 (1.02) | 926.2 / 953 (1.09) |
| both_score | 2919 | 1561.9 / 1574 (0.45) | 1561.0 / 1574 (0.49) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 791 | 0.0384 | 0.0382 | 0.0379 |
| 0.05-0.08 | 1365 | 0.0645 | 0.0644 | 0.0725 |
| 0.08-0.11 | 574 | 0.0908 | 0.0915 | 0.1028 |
| 0.11-0.15 | 167 | 0.1271 | 0.1283 | 0.1257 |
| 0.15-1.00 | 22 | 0.1643 | 0.1655 | 0.2273 |

## 6. Terms chosen across the walk-forward days

* pool_dc: 20 of 21 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production_dc_pool | +0.00136 (+0.00069 to +0.00206), 21 days | +0.00140 (+0.00023 to +0.00261), 7 days | -0.001 (-0.042 to +0.040), 21 days | 108 / 106 of 2261 | 0.0036 | yes |
| all_terms_forward_selection | -0.00209 (-0.00731 to +0.00238), 21 days | -0.00247 (-0.00660 to +0.00157), 7 days | +0.033 (-0.216 to +0.283), 21 days | 108 / 125 of 2261 | 0.90538 | no |
| conservative_forward_selection | -0.00170 (-0.00567 to +0.00144), 21 days | -0.00021 (-0.00247 to +0.00155), 7 days | +0.076 (-0.109 to +0.263), 21 days | 108 / 107 of 2261 | 0.96082 | no |
| low_goal_and_draw_fixed | -0.00163 (-0.00473 to +0.00159), 21 days | -0.00218 (-0.00553 to +0.00145), 7 days | -0.148 (-0.432 to +0.122), 21 days | 108 / 95 of 2261 | 0.90538 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

