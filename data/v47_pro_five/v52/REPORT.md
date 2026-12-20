# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-20T18:49:22.020773+00:00. Settled games: 3593 (2026-11-19 to 2026-12-20). Walk-forward test days: 2026-11-27 to 2026-12-20; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-20T18:49:22.020773+00:00 on 3593 games through 2026-12-20.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.415598, "w_goals": 0.269148}.
* Inner split gain: 0.001768 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2247 | 2.93743 / 2.93473 | 0.9297 / 0.92967 | 0.19885 / 0.19889 | 294 / 293 | 1107 / 1111 | 1162 / 1160 |
| final | 812 | 2.9987 / 2.9966 | 0.93623 / 0.93606 | 0.2068 / 0.20678 | 93 / 93 | 351 / 350 | 408 / 410 |
| all | 3059 | 2.9537 / 2.95115 | 0.93144 / 0.93137 | 0.20096 / 0.20098 | 387 / 386 | 1458 / 1461 | 1570 / 1570 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00270 (+0.00099 to +0.00496), 17 days; big games only (201): +0.00546 (-0.00061 to +0.01282), 17 days
* final: +0.00191 (-0.00107 to +0.00487), 7 days; big games only (61): +0.00916 (-0.00652 to +0.02839), 5 days
* all: +0.00247 (+0.00099 to +0.00426), 24 days; big games only (262): +0.00630 (+0.00001 to +0.01316), 22 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 186821 | 13533 / 13537 | 12769.9 / 12343.7 | -0.024 (-0.134 to +0.077), 17 days |
| development, big games | 2102 | 99 / 98 | 136.3 / 133.3 | -0.050 (-0.201 to +0.062), 15 days |
| final, all leagues | 68365 | 3586 / 3561 | 4433.3 / 4238.0 | +0.072 (-0.050 to +0.202), 7 days |
| final, big games | 454 | 20 / 20 | 27.1 / 26.4 | +0.000 (+0.000 to +0.000), 5 days |
| all, all leagues | 255186 | 17119 / 17098 | 17203.2 / 16581.7 | +0.004 (-0.089 to +0.086), 24 days |
| all, big games | 2556 | 119 / 118 | 163.4 / 159.7 | -0.037 (-0.151 to +0.046), 20 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 5100 | 374 | 0.07333 | 0.06505 | 0.3325 | +0.059 (-0.118 to +0.275), 17 days |
| B_v13_diversified_cap2 | development | 5100 | 345 | 0.06765 | 0.06125 | 0.0 | -0.510 (-1.235 to +0.235), 17 days |
| B3_diversified_cap3 | development | 5100 | 365 | 0.07157 | 0.06475 | 0.0 | -0.118 (-0.451 to +0.176), 17 days |
| C_balanced_marginal | development | 5100 | 363 | 0.07118 | 0.06493 | 0.4353 | -0.157 (-0.392 to +0.078), 17 days |
| D_uncertainty_adjusted | development | 5100 | 336 | 0.06588 | 0.06467 | 0.3506 | -0.686 (-1.059 to -0.333), 17 days |
| E_v52_calibrated_joint | development | 5100 | 371 | 0.07275 | 0.06509 | 0.3445 | +0.000 (+0.000 to +0.000), 17 days |
| F_bayesian_model_average | development | 5100 | 342 | 0.06706 | 0.06488 | 0.3373 | -0.569 (-1.020 to -0.157), 17 days |
| G_scenario_robust | development | 5100 | 375 | 0.07353 | 0.06195 | 0.3031 | +0.078 (-0.784 to +0.941), 17 days |
| A_v51_max_probability | final | 2100 | 113 | 0.05381 | 0.06534 | 0.3948 | -0.190 (-0.429 to +0.048), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 97 | 0.04619 | 0.06127 | 0.0 | -0.952 (-1.619 to -0.286), 7 days |
| B3_diversified_cap3 | final | 2100 | 112 | 0.05333 | 0.06506 | 0.0 | -0.238 (-0.571 to +0.048), 7 days |
| C_balanced_marginal | final | 2100 | 121 | 0.05762 | 0.06532 | 0.4952 | +0.190 (-0.048 to +0.429), 7 days |
| D_uncertainty_adjusted | final | 2100 | 111 | 0.05286 | 0.06517 | 0.3686 | -0.286 (-0.571 to +0.000), 7 days |
| E_v52_calibrated_joint | final | 2100 | 117 | 0.05571 | 0.06546 | 0.4005 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 115 | 0.05476 | 0.06522 | 0.3438 | -0.095 (-0.476 to +0.238), 7 days |
| G_scenario_robust | final | 2100 | 99 | 0.04714 | 0.06241 | 0.339 | -0.857 (-1.714 to -0.048), 7 days |
| A_v51_max_probability | all | 7200 | 487 | 0.06764 | 0.06513 | 0.3507 | -0.014 (-0.167 to +0.153), 24 days |
| B_v13_diversified_cap2 | all | 7200 | 442 | 0.06139 | 0.06126 | 0.0 | -0.639 (-1.194 to -0.069), 24 days |
| B3_diversified_cap3 | all | 7200 | 477 | 0.06625 | 0.06484 | 0.0 | -0.153 (-0.417 to +0.083), 24 days |
| C_balanced_marginal | all | 7200 | 484 | 0.06722 | 0.06504 | 0.4528 | -0.056 (-0.236 to +0.125), 24 days |
| D_uncertainty_adjusted | all | 7200 | 447 | 0.06208 | 0.06481 | 0.3558 | -0.569 (-0.875 to -0.292), 24 days |
| E_v52_calibrated_joint | all | 7200 | 488 | 0.06778 | 0.0652 | 0.3608 | +0.000 (+0.000 to +0.000), 24 days |
| F_bayesian_model_average | all | 7200 | 457 | 0.06347 | 0.06498 | 0.3392 | -0.431 (-0.778 to -0.111), 24 days |
| G_scenario_robust | all | 7200 | 474 | 0.06583 | 0.06208 | 0.3136 | -0.194 (-0.847 to +0.472), 24 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3059 | 203.2 / 210 (0.5) | 201.5 / 210 (0.62) |
| 1-1 | 3059 | 351.4 / 358 (0.38) | 346.1 / 358 (0.68) |
| draw | 3059 | 747.3 / 803 (2.36) | 738.4 / 803 (2.74) |
| under_1_5 | 3059 | 710.2 / 715 (0.21) | 700.7 / 715 (0.62) |
| under_2_5 | 3059 | 1435.8 / 1416 (-0.73) | 1424.0 / 1416 (-0.29) |
| four_plus | 3059 | 959.8 / 1020 (2.39) | 969.2 / 1020 (2.01) |
| both_score | 3059 | 1640.9 / 1652 (0.41) | 1642.5 / 1652 (0.35) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 863 | 0.0385 | 0.0384 | 0.0417 |
| 0.05-0.08 | 1437 | 0.0643 | 0.0645 | 0.0696 |
| 0.08-0.11 | 589 | 0.0906 | 0.0923 | 0.0934 |
| 0.11-0.15 | 143 | 0.1278 | 0.1298 | 0.0979 |
| 0.15-1.00 | 27 | 0.1609 | 0.1634 | 0.1852 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 10 of 24 days
* pool_dc: 23 of 24 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00247 (+0.00099 to +0.00426), 24 days | +0.00191 (-0.00107 to +0.00487), 7 days | +0.004 (-0.089 to +0.086), 24 days | 119 / 118 of 2556 | 0.01133 | no |
| production_dc_pool | +0.00197 (+0.00078 to +0.00334), 24 days | +0.00093 (-0.00103 to +0.00290), 7 days | -0.023 (-0.112 to +0.056), 24 days | 119 / 117 of 2556 | 0.03196 | no |
| all_terms_forward_selection | -0.00029 (-0.00563 to +0.00457), 24 days | -0.00067 (-0.00413 to +0.00256), 7 days | +0.106 (-0.074 to +0.299), 24 days | 119 / 134 of 2556 | 0.27063 | no |
| conservative_forward_selection | -0.00088 (-0.00462 to +0.00222), 24 days | -0.00114 (-0.00368 to +0.00085), 7 days | -0.033 (-0.177 to +0.142), 24 days | 119 / 112 of 2556 | 0.41941 | no |
| low_goal_and_draw_fixed | -0.00116 (-0.00490 to +0.00270), 24 days | -0.00161 (-0.00487 to +0.00223), 7 days | -0.231 (-0.543 to +0.068), 24 days | 119 / 105 of 2556 | 0.96804 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

