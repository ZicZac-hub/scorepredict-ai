# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-13T16:39:07.153964+00:00. Settled games: 3190 (2026-11-19 to 2026-12-13). Walk-forward test days: 2026-11-27 to 2026-12-13; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's market base. **Base live:** V51's full-evidence grid.

## 1. Layer in force for new predictions

* Fitted 2026-12-13T16:39:07.153964+00:00 on 3190 games through 2026-12-13.
* Terms switched on: pool_dc.
* Parameters: {"w_dc": 0.366123}.
* Inner split gain: 0.001623 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 1455 | 2.92926 / 2.92655 | 0.93023 / 0.93025 | 0.20087 / 0.20089 | 176 / 175 | 719 / 720 | 757 / 757 |
| final | 1199 | 2.91728 / 2.91679 | 0.92618 / 0.92626 | 0.19331 / 0.19337 | 165 / 165 | 607 / 607 | 616 / 614 |
| all | 2654 | 2.92385 / 2.92214 | 0.9284 / 0.92845 | 0.19745 / 0.19749 | 341 / 340 | 1326 / 1327 | 1373 / 1371 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00167 (+0.00077 to +0.00273), 10 days; big games only (103): +0.00042 (-0.00132 to +0.00263), 10 days
* final: +0.00080 (-0.00039 to +0.00196), 7 days; big games only (98): +0.00580 (+0.00021 to +0.01194), 7 days
* all: +0.00131 (+0.00058 to +0.00213), 17 days; big games only (201): +0.00264 (-0.00007 to +0.00587), 17 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 152282 | 10874 / 10825 | 9851.3 / 9744.6 | +0.022 (-0.035 to +0.069), 10 days |
| development, big games | 1055 | 63 / 63 | 63.0 / 62.8 | +0.000 (+0.000 to +0.000), 8 days |
| final, all leagues | 117241 | 9082 / 9114 | 7784.5 / 7671.5 | +0.024 (-0.035 to +0.091), 7 days |
| final, big games | 1047 | 39 / 37 | 61.3 / 60.6 | -0.085 (-0.208 to +0.000), 7 days |
| all, all leagues | 269523 | 19956 / 19939 | 17635.8 / 17416.2 | +0.023 (-0.018 to +0.061), 17 days |
| all, big games | 2102 | 102 / 100 | 124.3 / 123.3 | -0.039 (-0.108 to +0.000), 15 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 3000 | 212 | 0.07067 | 0.06466 | 0.389 | -0.067 (-0.167 to +0.000), 10 days |
| B_v13_diversified_cap2 | development | 3000 | 202 | 0.06733 | 0.0606 | 0.0 | -0.400 (-0.667 to -0.133), 10 days |
| B3_diversified_cap3 | development | 3000 | 219 | 0.073 | 0.06424 | 0.0 | +0.167 (-0.267 to +0.600), 10 days |
| C_balanced_marginal | development | 3000 | 214 | 0.07133 | 0.06452 | 0.4933 | +0.000 (-0.267 to +0.267), 10 days |
| D_uncertainty_adjusted | development | 3000 | 204 | 0.068 | 0.06426 | 0.388 | -0.333 (-0.767 to +0.100), 10 days |
| E_v52_calibrated_joint | development | 3000 | 214 | 0.07133 | 0.06466 | 0.394 | +0.000 (+0.000 to +0.000), 10 days |
| F_bayesian_model_average | development | 3000 | 207 | 0.069 | 0.06449 | 0.3783 | -0.233 (-0.600 to +0.133), 10 days |
| G_scenario_robust | development | 3000 | 210 | 0.07 | 0.0615 | 0.3263 | -0.133 (-1.600 to +1.133), 10 days |
| A_v51_max_probability | final | 2100 | 190 | 0.09048 | 0.065 | 0.3819 | -0.048 (-0.381 to +0.238), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 164 | 0.0781 | 0.06098 | 0.0 | -1.286 (-2.667 to -0.095), 7 days |
| B3_diversified_cap3 | final | 2100 | 182 | 0.08667 | 0.06463 | 0.0 | -0.429 (-0.667 to -0.238), 7 days |
| C_balanced_marginal | final | 2100 | 195 | 0.09286 | 0.06489 | 0.4871 | +0.190 (-0.095 to +0.429), 7 days |
| D_uncertainty_adjusted | final | 2100 | 196 | 0.09333 | 0.06471 | 0.3676 | +0.238 (-0.286 to +0.810), 7 days |
| E_v52_calibrated_joint | final | 2100 | 191 | 0.09095 | 0.06501 | 0.3914 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 195 | 0.09286 | 0.06487 | 0.3581 | +0.190 (-0.143 to +0.571), 7 days |
| G_scenario_robust | final | 2100 | 167 | 0.07952 | 0.06191 | 0.3738 | -1.143 (-2.571 to +0.048), 7 days |
| A_v51_max_probability | all | 5100 | 402 | 0.07882 | 0.0648 | 0.3861 | -0.059 (-0.216 to +0.078), 17 days |
| B_v13_diversified_cap2 | all | 5100 | 366 | 0.07176 | 0.06076 | 0.0 | -0.765 (-1.392 to -0.235), 17 days |
| B3_diversified_cap3 | all | 5100 | 401 | 0.07863 | 0.0644 | 0.0 | -0.078 (-0.373 to +0.235), 17 days |
| C_balanced_marginal | all | 5100 | 409 | 0.0802 | 0.06467 | 0.4908 | +0.078 (-0.118 to +0.275), 17 days |
| D_uncertainty_adjusted | all | 5100 | 400 | 0.07843 | 0.06444 | 0.3796 | -0.098 (-0.471 to +0.294), 17 days |
| E_v52_calibrated_joint | all | 5100 | 405 | 0.07941 | 0.06481 | 0.3929 | +0.000 (+0.000 to +0.000), 17 days |
| F_bayesian_model_average | all | 5100 | 402 | 0.07882 | 0.06465 | 0.37 | -0.059 (-0.333 to +0.216), 17 days |
| G_scenario_robust | all | 5100 | 377 | 0.07392 | 0.06167 | 0.3459 | -0.549 (-1.608 to +0.412), 17 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 2654 | 177.5 / 196 (1.44) | 177.2 / 196 (1.47) |
| 1-1 | 2654 | 301.8 / 329 (1.67) | 300.7 / 329 (1.74) |
| draw | 2654 | 647.5 / 715 (3.07) | 645.2 / 715 (3.18) |
| under_1_5 | 2654 | 615.1 / 645 (1.39) | 613.2 / 645 (1.48) |
| under_2_5 | 2654 | 1239.5 / 1255 (0.61) | 1238.9 / 1255 (0.64) |
| four_plus | 2654 | 844.2 / 854 (0.42) | 842.7 / 854 (0.48) |
| both_score | 2654 | 1422.7 / 1433 (0.41) | 1422.1 / 1433 (0.43) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 719 | 0.0386 | 0.0384 | 0.0389 |
| 0.05-0.08 | 1251 | 0.0646 | 0.0645 | 0.0735 |
| 0.08-0.11 | 522 | 0.0908 | 0.0915 | 0.1034 |
| 0.11-0.15 | 141 | 0.1267 | 0.1279 | 0.1277 |
| 0.15-1.00 | 21 | 0.1648 | 0.1661 | 0.1905 |

## 6. Terms chosen across the walk-forward days

* pool_dc: 16 of 17 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production_dc_pool | +0.00131 (+0.00058 to +0.00213), 17 days | +0.00080 (-0.00039 to +0.00196), 7 days | +0.023 (-0.018 to +0.061), 17 days | 102 / 100 of 2102 | 0.02452 | no |
| all_terms_forward_selection | -0.00140 (-0.00772 to +0.00388), 17 days | -0.00014 (-0.00439 to +0.00430), 7 days | +0.082 (-0.215 to +0.378), 17 days | 102 / 119 of 2102 | 0.83385 | no |
| conservative_forward_selection | -0.00200 (-0.00662 to +0.00186), 17 days | -0.00004 (-0.00272 to +0.00321), 7 days | +0.107 (-0.117 to +0.322), 17 days | 102 / 101 of 2102 | 0.99364 | no |
| low_goal_and_draw_fixed | -0.00128 (-0.00519 to +0.00266), 17 days | +0.00018 (-0.00525 to +0.00670), 7 days | -0.201 (-0.520 to +0.109), 17 days | 102 / 90 of 2102 | 0.83385 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

