# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-21T09:38:36.095825+00:00. Settled games: 3610 (2026-11-19 to 2026-12-20). Walk-forward test days: 2026-11-27 to 2026-12-20; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-21T09:38:36.095825+00:00 on 3610 games through 2026-12-20.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.361289, "w_goals": 0.293764}.
* Inner split gain: 0.001733 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2247 | 2.93603 / 2.93396 | 0.92957 / 0.92957 | 0.19892 / 0.19891 | 293 / 292 | 1103 / 1106 | 1162 / 1160 |
| final | 829 | 2.99876 / 2.9962 | 0.93578 / 0.93562 | 0.20698 / 0.20696 | 99 / 94 | 360 / 358 | 415 / 417 |
| all | 3076 | 2.95294 / 2.95074 | 0.93125 / 0.9312 | 0.20109 / 0.20108 | 392 / 386 | 1463 / 1464 | 1577 / 1577 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00203 (+0.00064 to +0.00394), 17 days; big games only (201): +0.00461 (+0.00038 to +0.01006), 17 days
* final: +0.00221 (-0.00064 to +0.00491), 7 days; big games only (61): +0.00996 (-0.00473 to +0.02907), 5 days
* all: +0.00208 (+0.00080 to +0.00360), 24 days; big games only (262): +0.00583 (+0.00075 to +0.01183), 22 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 186821 | 13578 / 13576 | 12282.2 / 12084.5 | +0.008 (-0.050 to +0.061), 17 days |
| development, big games | 2102 | 103 / 101 | 125.7 / 124.0 | -0.039 (-0.108 to +0.000), 15 days |
| final, all leagues | 70282 | 3692 / 3638 | 4589.7 / 4396.9 | +0.037 (-0.071 to +0.139), 7 days |
| final, big games | 454 | 20 / 20 | 27.1 / 26.5 | +0.000 (+0.000 to +0.000), 5 days |
| all, all leagues | 257103 | 17270 / 17214 | 16871.9 / 16481.4 | +0.016 (-0.035 to +0.067), 24 days |
| all, big games | 2556 | 123 / 121 | 152.8 / 150.5 | -0.030 (-0.081 to +0.000), 20 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 5100 | 362 | 0.07098 | 0.06412 | 0.3649 | -0.000 (-0.098 to +0.118), 17 days |
| B_v13_diversified_cap2 | development | 5100 | 342 | 0.06706 | 0.06024 | 0.0 | -0.392 (-1.078 to +0.275), 17 days |
| B3_diversified_cap3 | development | 5100 | 359 | 0.07039 | 0.06377 | 0.0 | -0.059 (-0.471 to +0.314), 17 days |
| C_balanced_marginal | development | 5100 | 360 | 0.07059 | 0.064 | 0.4684 | -0.039 (-0.235 to +0.157), 17 days |
| D_uncertainty_adjusted | development | 5100 | 339 | 0.06647 | 0.06376 | 0.3702 | -0.451 (-0.843 to -0.098), 17 days |
| E_v52_calibrated_joint | development | 5100 | 362 | 0.07098 | 0.06414 | 0.3733 | +0.000 (+0.000 to +0.000), 17 days |
| F_bayesian_model_average | development | 5100 | 343 | 0.06725 | 0.06396 | 0.3531 | -0.373 (-0.745 to -0.020), 17 days |
| G_scenario_robust | development | 5100 | 353 | 0.06922 | 0.06108 | 0.3276 | -0.176 (-1.000 to +0.647), 17 days |
| A_v51_max_probability | final | 2100 | 110 | 0.05238 | 0.06567 | 0.3995 | -0.190 (-0.429 to +0.048), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 100 | 0.04762 | 0.06156 | 0.0 | -0.667 (-1.381 to +0.000), 7 days |
| B3_diversified_cap3 | final | 2100 | 110 | 0.05238 | 0.06539 | 0.0 | -0.190 (-0.429 to +0.048), 7 days |
| C_balanced_marginal | final | 2100 | 116 | 0.05524 | 0.06564 | 0.5067 | +0.095 (-0.095 to +0.333), 7 days |
| D_uncertainty_adjusted | final | 2100 | 107 | 0.05095 | 0.06549 | 0.3786 | -0.333 (-0.619 to -0.048), 7 days |
| E_v52_calibrated_joint | final | 2100 | 114 | 0.05429 | 0.06578 | 0.4081 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 113 | 0.05381 | 0.06554 | 0.3529 | -0.048 (-0.286 to +0.238), 7 days |
| G_scenario_robust | final | 2100 | 96 | 0.04571 | 0.06272 | 0.3362 | -0.857 (-1.619 to -0.095), 7 days |
| A_v51_max_probability | all | 7200 | 472 | 0.06556 | 0.06458 | 0.375 | -0.056 (-0.167 to +0.056), 24 days |
| B_v13_diversified_cap2 | all | 7200 | 442 | 0.06139 | 0.06063 | 0.0 | -0.472 (-1.014 to +0.056), 24 days |
| B3_diversified_cap3 | all | 7200 | 469 | 0.06514 | 0.06424 | 0.0 | -0.097 (-0.403 to +0.181), 24 days |
| C_balanced_marginal | all | 7200 | 476 | 0.06611 | 0.06448 | 0.4796 | +0.000 (-0.167 to +0.153), 24 days |
| D_uncertainty_adjusted | all | 7200 | 446 | 0.06194 | 0.06426 | 0.3726 | -0.417 (-0.708 to -0.153), 24 days |
| E_v52_calibrated_joint | all | 7200 | 476 | 0.06611 | 0.06462 | 0.3835 | +0.000 (+0.000 to +0.000), 24 days |
| F_bayesian_model_average | all | 7200 | 456 | 0.06333 | 0.06442 | 0.3531 | -0.278 (-0.556 to -0.000), 24 days |
| G_scenario_robust | all | 7200 | 449 | 0.06236 | 0.06156 | 0.3301 | -0.375 (-1.000 to +0.264), 24 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3076 | 204.4 / 211 (0.48) | 203.0 / 211 (0.59) |
| 1-1 | 3076 | 351.7 / 361 (0.53) | 347.7 / 361 (0.76) |
| draw | 3076 | 753.1 / 808 (2.32) | 745.3 / 808 (2.65) |
| under_1_5 | 3076 | 706.8 / 718 (0.48) | 700.3 / 718 (0.77) |
| under_2_5 | 3076 | 1431.3 / 1423 (-0.31) | 1424.0 / 1423 (-0.04) |
| four_plus | 3076 | 981.9 / 1023 (1.62) | 986.0 / 1023 (1.46) |
| both_score | 3076 | 1657.7 / 1665 (0.27) | 1657.7 / 1665 (0.27) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 861 | 0.0383 | 0.0384 | 0.0407 |
| 0.05-0.08 | 1457 | 0.0643 | 0.0646 | 0.07 |
| 0.08-0.11 | 583 | 0.0908 | 0.0921 | 0.0943 |
| 0.11-0.15 | 146 | 0.1277 | 0.1289 | 0.0959 |
| 0.15-1.00 | 29 | 0.1613 | 0.1633 | 0.1724 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 10 of 24 days
* pool_dc: 23 of 24 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00208 (+0.00080 to +0.00360), 24 days | +0.00221 (-0.00064 to +0.00491), 7 days | +0.016 (-0.035 to +0.067), 24 days | 123 / 121 of 2556 | 0.01133 | no |
| production_dc_pool | +0.00153 (+0.00055 to +0.00264), 24 days | +0.00104 (-0.00069 to +0.00276), 7 days | -0.012 (-0.059 to +0.034), 24 days | 123 / 121 of 2556 | 0.03196 | no |
| all_terms_forward_selection | -0.00057 (-0.00605 to +0.00433), 24 days | -0.00017 (-0.00333 to +0.00272), 7 days | +0.097 (-0.069 to +0.281), 24 days | 123 / 124 of 2556 | 0.41941 | no |
| conservative_forward_selection | -0.00197 (-0.00554 to +0.00112), 24 days | -0.00129 (-0.00372 to +0.00080), 7 days | +0.098 (-0.047 to +0.270), 24 days | 123 / 120 of 2556 | 0.96804 | no |
| low_goal_and_draw_fixed | -0.00093 (-0.00456 to +0.00292), 24 days | -0.00175 (-0.00537 to +0.00238), 7 days | -0.165 (-0.433 to +0.100), 24 days | 123 / 108 of 2556 | 0.96804 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

