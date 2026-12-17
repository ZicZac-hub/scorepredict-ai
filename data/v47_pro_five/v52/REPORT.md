# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-17T08:50:53.661494+00:00. Settled games: 3409 (2026-11-19 to 2026-12-16). Walk-forward test days: 2026-11-27 to 2026-12-16; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's market base. **Base live:** V51's full-evidence grid.

## 1. Layer in force for new predictions

* Fitted 2026-12-17T08:50:53.661494+00:00 on 3409 games through 2026-12-16.
* Terms switched on: pool_dc.
* Parameters: {"w_dc": 0.384601}.
* Inner split gain: 0.001613 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 1989 | 2.93666 / 2.93474 | 0.92946 / 0.92951 | 0.19846 / 0.19849 | 253 / 252 | 982 / 981 | 1034 / 1033 |
| final | 884 | 2.90412 / 2.90271 | 0.92766 / 0.92771 | 0.1966 / 0.19664 | 115 / 115 | 436 / 439 | 453 / 452 |
| all | 2873 | 2.92665 / 2.92488 | 0.92891 / 0.92895 | 0.19789 / 0.19792 | 368 / 367 | 1418 / 1420 | 1487 / 1485 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00127 (+0.00042 to +0.00224), 13 days; big games only (130): +0.00347 (-0.00000 to +0.00732), 13 days
* final: +0.00168 (+0.00053 to +0.00284), 7 days; big games only (93): +0.00170 (-0.00128 to +0.00487), 6 days
* all: +0.00142 (+0.00072 to +0.00214), 20 days; big games only (223): +0.00291 (+0.00037 to +0.00598), 19 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 207980 | 15249 / 15205 | 13718.1 / 13550.2 | +0.009 (-0.036 to +0.051), 13 days |
| development, big games | 1199 | 74 / 74 | 71.7 / 71.4 | +0.000 (+0.000 to +0.000), 11 days |
| final, all leagues | 69184 | 5125 / 5143 | 4415.9 / 4357.6 | -0.001 (-0.081 to +0.081), 7 days |
| final, big games | 1062 | 34 / 32 | 62.7 / 62.0 | -0.099 (-0.243 to +0.000), 6 days |
| all, all leagues | 277164 | 20374 / 20348 | 18134.0 / 17907.8 | +0.006 (-0.035 to +0.047), 20 days |
| all, big games | 2261 | 108 / 106 | 134.4 / 133.3 | -0.035 (-0.095 to +0.000), 17 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 3900 | 303 | 0.07769 | 0.06467 | 0.3872 | -0.026 (-0.128 to +0.077), 13 days |
| B_v13_diversified_cap2 | development | 3900 | 270 | 0.06923 | 0.06063 | 0.0 | -0.872 (-1.641 to -0.231), 13 days |
| B3_diversified_cap3 | development | 3900 | 306 | 0.07846 | 0.06426 | 0.0 | +0.051 (-0.282 to +0.410), 13 days |
| C_balanced_marginal | development | 3900 | 306 | 0.07846 | 0.06454 | 0.4892 | +0.051 (-0.205 to +0.282), 13 days |
| D_uncertainty_adjusted | development | 3900 | 291 | 0.07462 | 0.0643 | 0.3833 | -0.333 (-0.692 to +0.026), 13 days |
| E_v52_calibrated_joint | development | 3900 | 304 | 0.07795 | 0.06468 | 0.3921 | +0.000 (+0.000 to +0.000), 13 days |
| F_bayesian_model_average | development | 3900 | 299 | 0.07667 | 0.06452 | 0.3731 | -0.128 (-0.436 to +0.205), 13 days |
| G_scenario_robust | development | 3900 | 298 | 0.07641 | 0.06156 | 0.3487 | -0.154 (-1.308 to +0.897), 13 days |
| A_v51_max_probability | final | 2100 | 161 | 0.07667 | 0.06557 | 0.3681 | +0.000 (-0.333 to +0.286), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 155 | 0.07381 | 0.06155 | 0.0 | -0.286 (-0.810 to +0.190), 7 days |
| B3_diversified_cap3 | final | 2100 | 155 | 0.07381 | 0.06523 | 0.0 | -0.286 (-0.571 to -0.095), 7 days |
| C_balanced_marginal | final | 2100 | 167 | 0.07952 | 0.06544 | 0.499 | +0.286 (-0.048 to +0.667), 7 days |
| D_uncertainty_adjusted | final | 2100 | 170 | 0.08095 | 0.06528 | 0.3538 | +0.429 (+0.048 to +0.905), 7 days |
| E_v52_calibrated_joint | final | 2100 | 161 | 0.07667 | 0.06558 | 0.3786 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 165 | 0.07857 | 0.06544 | 0.3452 | +0.190 (-0.143 to +0.524), 7 days |
| G_scenario_robust | final | 2100 | 140 | 0.06667 | 0.06237 | 0.3514 | -1.000 (-2.524 to +0.286), 7 days |
| A_v51_max_probability | all | 6000 | 464 | 0.07733 | 0.06499 | 0.3805 | -0.017 (-0.150 to +0.117), 20 days |
| B_v13_diversified_cap2 | all | 6000 | 425 | 0.07083 | 0.06095 | 0.0 | -0.667 (-1.250 to -0.217), 20 days |
| B3_diversified_cap3 | all | 6000 | 461 | 0.07683 | 0.0646 | 0.0 | -0.067 (-0.317 to +0.200), 20 days |
| C_balanced_marginal | all | 6000 | 473 | 0.07883 | 0.06486 | 0.4927 | +0.133 (-0.067 to +0.350), 20 days |
| D_uncertainty_adjusted | all | 6000 | 461 | 0.07683 | 0.06464 | 0.373 | -0.067 (-0.400 to +0.267), 20 days |
| E_v52_calibrated_joint | all | 6000 | 465 | 0.0775 | 0.06499 | 0.3873 | +0.000 (+0.000 to +0.000), 20 days |
| F_bayesian_model_average | all | 6000 | 464 | 0.07733 | 0.06484 | 0.3633 | -0.017 (-0.283 to +0.233), 20 days |
| G_scenario_robust | all | 6000 | 438 | 0.073 | 0.06184 | 0.3497 | -0.450 (-1.350 to +0.400), 20 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 2873 | 191.9 / 210 (1.36) | 191.6 / 210 (1.38) |
| 1-1 | 2873 | 326.1 / 348 (1.29) | 324.9 / 348 (1.36) |
| draw | 2873 | 699.8 / 767 (2.93) | 697.2 / 767 (3.05) |
| under_1_5 | 2873 | 665.2 / 692 (1.2) | 663.2 / 692 (1.29) |
| under_2_5 | 2873 | 1340.7 / 1349 (0.32) | 1340.1 / 1349 (0.34) |
| four_plus | 2873 | 914.9 / 933 (0.74) | 913.3 / 933 (0.8) |
| both_score | 2873 | 1539.5 / 1553 (0.51) | 1538.6 / 1553 (0.54) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 786 | 0.0384 | 0.0382 | 0.0369 |
| 0.05-0.08 | 1342 | 0.0646 | 0.0644 | 0.073 |
| 0.08-0.11 | 569 | 0.0908 | 0.0915 | 0.1019 |
| 0.11-0.15 | 154 | 0.1267 | 0.1279 | 0.1299 |
| 0.15-1.00 | 22 | 0.1643 | 0.1655 | 0.2273 |

## 6. Terms chosen across the walk-forward days

* pool_dc: 19 of 20 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production_dc_pool | +0.00142 (+0.00072 to +0.00214), 20 days | +0.00168 (+0.00053 to +0.00284), 7 days | +0.006 (-0.035 to +0.047), 20 days | 108 / 106 of 2261 | 0.00591 | yes |
| all_terms_forward_selection | -0.00161 (-0.00704 to +0.00294), 20 days | +0.00061 (-0.00353 to +0.00466), 7 days | +0.035 (-0.219 to +0.301), 20 days | 108 / 125 of 2261 | 0.86841 | no |
| conservative_forward_selection | -0.00147 (-0.00549 to +0.00174), 20 days | +0.00192 (-0.00005 to +0.00440), 7 days | +0.080 (-0.108 to +0.274), 20 days | 108 / 107 of 2261 | 0.94234 | no |
| low_goal_and_draw_fixed | -0.00144 (-0.00489 to +0.00193), 20 days | +0.00103 (-0.00454 to +0.00712), 7 days | -0.169 (-0.459 to +0.131), 20 days | 108 / 95 of 2261 | 0.86841 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

