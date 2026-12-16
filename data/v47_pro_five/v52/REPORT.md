# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-16T07:10:28.831038+00:00. Settled games: 3345 (2026-11-19 to 2026-12-15). Walk-forward test days: 2026-11-27 to 2026-12-15; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's market base. **Base live:** V51's full-evidence grid.

## 1. Layer in force for new predictions

* Fitted 2026-12-16T07:10:28.831038+00:00 on 3345 games through 2026-12-15.
* Terms switched on: pool_dc.
* Parameters: {"w_dc": 0.384528}.
* Inner split gain: 0.001702 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 1897 | 2.9311 / 2.92917 | 0.9291 / 0.92914 | 0.19831 / 0.19834 | 242 / 241 | 943 / 941 | 989 / 989 |
| final | 912 | 2.92581 / 2.92432 | 0.92911 / 0.92916 | 0.19522 / 0.19527 | 116 / 116 | 442 / 446 | 468 / 466 |
| all | 2809 | 2.92939 / 2.9276 | 0.9291 / 0.92915 | 0.19731 / 0.19735 | 358 / 357 | 1385 / 1387 | 1457 / 1455 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00124 (+0.00031 to +0.00230), 12 days; big games only (121): +0.00214 (-0.00050 to +0.00546), 12 days
* final: +0.00182 (+0.00070 to +0.00289), 7 days; big games only (102): +0.00425 (-0.00049 to +0.00983), 7 days
* all: +0.00145 (+0.00070 to +0.00224), 19 days; big games only (223): +0.00291 (+0.00037 to +0.00598), 19 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 204152 | 15010 / 14969 | 13475.4 / 13310.4 | +0.017 (-0.032 to +0.058), 12 days |
| development, big games | 1163 | 68 / 68 | 70.1 / 69.8 | +0.000 (+0.000 to +0.000), 10 days |
| final, all leagues | 71416 | 5207 / 5224 | 4550.5 / 4490.6 | +0.006 (-0.067 to +0.088), 7 days |
| final, big games | 1098 | 40 / 38 | 64.3 / 63.6 | -0.085 (-0.208 to +0.000), 7 days |
| all, all leagues | 275568 | 20217 / 20193 | 18026.0 / 17801.1 | +0.013 (-0.030 to +0.051), 19 days |
| all, big games | 2261 | 108 / 106 | 134.4 / 133.3 | -0.035 (-0.095 to +0.000), 17 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 3600 | 278 | 0.07722 | 0.06493 | 0.3914 | +0.000 (-0.111 to +0.111), 12 days |
| B_v13_diversified_cap2 | development | 3600 | 243 | 0.0675 | 0.06085 | 0.0 | -0.972 (-1.806 to -0.278), 12 days |
| B3_diversified_cap3 | development | 3600 | 280 | 0.07778 | 0.0645 | 0.0 | +0.056 (-0.306 to +0.444), 12 days |
| C_balanced_marginal | development | 3600 | 281 | 0.07806 | 0.0648 | 0.4919 | +0.083 (-0.167 to +0.333), 12 days |
| D_uncertainty_adjusted | development | 3600 | 266 | 0.07389 | 0.06455 | 0.3836 | -0.333 (-0.722 to +0.056), 12 days |
| E_v52_calibrated_joint | development | 3600 | 278 | 0.07722 | 0.06493 | 0.3964 | +0.000 (+0.000 to +0.000), 12 days |
| F_bayesian_model_average | development | 3600 | 273 | 0.07583 | 0.06477 | 0.3767 | -0.139 (-0.472 to +0.222), 12 days |
| G_scenario_robust | development | 3600 | 278 | 0.07722 | 0.06179 | 0.3447 | -0.000 (-1.167 to +1.028), 12 days |
| A_v51_max_probability | final | 2100 | 154 | 0.07333 | 0.06479 | 0.3605 | -0.095 (-0.429 to +0.190), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 150 | 0.07143 | 0.06082 | 0.0 | -0.286 (-0.810 to +0.143), 7 days |
| B3_diversified_cap3 | final | 2100 | 150 | 0.07143 | 0.06445 | 0.0 | -0.286 (-0.571 to -0.095), 7 days |
| C_balanced_marginal | final | 2100 | 157 | 0.07476 | 0.06466 | 0.4852 | +0.048 (-0.238 to +0.238), 7 days |
| D_uncertainty_adjusted | final | 2100 | 165 | 0.07857 | 0.06449 | 0.3505 | +0.429 (+0.048 to +0.905), 7 days |
| E_v52_calibrated_joint | final | 2100 | 156 | 0.07429 | 0.0648 | 0.369 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 157 | 0.07476 | 0.06465 | 0.34 | +0.048 (-0.190 to +0.333), 7 days |
| G_scenario_robust | final | 2100 | 132 | 0.06286 | 0.06167 | 0.3586 | -1.143 (-2.667 to +0.095), 7 days |
| A_v51_max_probability | all | 5700 | 432 | 0.07579 | 0.06488 | 0.38 | -0.035 (-0.175 to +0.088), 19 days |
| B_v13_diversified_cap2 | all | 5700 | 393 | 0.06895 | 0.06084 | 0.0 | -0.719 (-1.316 to -0.246), 19 days |
| B3_diversified_cap3 | all | 5700 | 430 | 0.07544 | 0.06448 | 0.0 | -0.070 (-0.333 to +0.193), 19 days |
| C_balanced_marginal | all | 5700 | 438 | 0.07684 | 0.06475 | 0.4895 | +0.070 (-0.123 to +0.246), 19 days |
| D_uncertainty_adjusted | all | 5700 | 431 | 0.07561 | 0.06453 | 0.3714 | -0.053 (-0.386 to +0.298), 19 days |
| E_v52_calibrated_joint | all | 5700 | 434 | 0.07614 | 0.06488 | 0.3863 | +0.000 (+0.000 to +0.000), 19 days |
| F_bayesian_model_average | all | 5700 | 430 | 0.07544 | 0.06473 | 0.3632 | -0.070 (-0.316 to +0.175), 19 days |
| G_scenario_robust | all | 5700 | 410 | 0.07193 | 0.06175 | 0.3498 | -0.421 (-1.351 to +0.439), 19 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 2809 | 187.5 / 207 (1.48) | 187.2 / 207 (1.51) |
| 1-1 | 2809 | 318.9 / 341 (1.32) | 317.7 / 341 (1.39) |
| draw | 2809 | 684.3 / 753 (3.04) | 681.8 / 753 (3.15) |
| under_1_5 | 2809 | 650.0 / 675 (1.13) | 648.1 / 675 (1.22) |
| under_2_5 | 2809 | 1310.4 / 1314 (0.14) | 1309.8 / 1314 (0.16) |
| four_plus | 2809 | 894.9 / 917 (0.91) | 893.3 / 917 (0.98) |
| both_score | 2809 | 1505.8 / 1521 (0.58) | 1504.9 / 1521 (0.61) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 764 | 0.0383 | 0.0381 | 0.038 |
| 0.05-0.08 | 1321 | 0.0646 | 0.0645 | 0.0734 |
| 0.08-0.11 | 556 | 0.0908 | 0.0915 | 0.1025 |
| 0.11-0.15 | 146 | 0.1269 | 0.1281 | 0.1301 |
| 0.15-1.00 | 22 | 0.1643 | 0.1655 | 0.2273 |

## 6. Terms chosen across the walk-forward days

* pool_dc: 18 of 19 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production_dc_pool | +0.00145 (+0.00070 to +0.00224), 19 days | +0.00182 (+0.00070 to +0.00289), 7 days | +0.013 (-0.030 to +0.051), 19 days | 108 / 106 of 2261 | 0.00961 | yes |
| all_terms_forward_selection | -0.00173 (-0.00726 to +0.00277), 19 days | +0.00032 (-0.00368 to +0.00454), 7 days | +0.076 (-0.195 to +0.343), 19 days | 108 / 125 of 2261 | 0.91647 | no |
| conservative_forward_selection | -0.00167 (-0.00581 to +0.00159), 19 days | +0.00088 (-0.00171 to +0.00400), 7 days | +0.101 (-0.105 to +0.290), 19 days | 108 / 107 of 2261 | 0.96822 | no |
| low_goal_and_draw_fixed | -0.00151 (-0.00513 to +0.00186), 19 days | +0.00043 (-0.00500 to +0.00706), 7 days | -0.145 (-0.448 to +0.140), 19 days | 108 / 95 of 2261 | 0.82036 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

