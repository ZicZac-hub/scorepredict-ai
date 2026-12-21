# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-20T23:50:16.297796+00:00. Settled games: 3593 (2026-11-19 to 2026-12-20). Walk-forward test days: 2026-11-27 to 2026-12-20; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-20T23:50:16.297796+00:00 on 3593 games through 2026-12-20.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.418381, "w_goals": 0.262067}.
* Inner split gain: 0.001788 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2247 | 2.93744 / 2.93474 | 0.9297 / 0.92967 | 0.19885 / 0.19889 | 294 / 293 | 1107 / 1111 | 1162 / 1160 |
| final | 812 | 2.99876 / 2.9967 | 0.93624 / 0.93607 | 0.20685 / 0.2068 | 93 / 92 | 351 / 350 | 408 / 410 |
| all | 3059 | 2.95372 / 2.95118 | 0.93144 / 0.93137 | 0.20098 / 0.20099 | 387 / 385 | 1458 / 1461 | 1570 / 1570 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00270 (+0.00099 to +0.00497), 17 days; big games only (201): +0.00547 (-0.00061 to +0.01282), 17 days
* final: +0.00180 (-0.00137 to +0.00485), 7 days; big games only (61): +0.00907 (-0.00635 to +0.02797), 5 days
* all: +0.00244 (+0.00094 to +0.00424), 24 days; big games only (262): +0.00629 (+0.00007 to +0.01312), 22 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 186821 | 13533 / 13535 | 12769.9 / 12344.1 | -0.024 (-0.134 to +0.077), 17 days |
| development, big games | 2102 | 99 / 98 | 136.3 / 133.3 | -0.050 (-0.201 to +0.062), 15 days |
| final, all leagues | 68365 | 3587 / 3564 | 4433.2 / 4238.8 | +0.035 (-0.063 to +0.130), 7 days |
| final, big games | 454 | 20 / 20 | 27.1 / 26.4 | +0.000 (+0.000 to +0.000), 5 days |
| all, all leagues | 255186 | 17120 / 17099 | 17203.1 / 16582.9 | -0.007 (-0.094 to +0.070), 24 days |
| all, big games | 2556 | 119 / 118 | 163.4 / 159.7 | -0.037 (-0.151 to +0.046), 20 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 5100 | 363 | 0.07118 | 0.06505 | 0.3292 | +0.020 (-0.157 to +0.235), 17 days |
| B_v13_diversified_cap2 | development | 5100 | 340 | 0.06667 | 0.06126 | 0.0 | -0.431 (-1.098 to +0.275), 17 days |
| B3_diversified_cap3 | development | 5100 | 356 | 0.0698 | 0.06475 | 0.0 | -0.118 (-0.451 to +0.176), 17 days |
| C_balanced_marginal | development | 5100 | 358 | 0.0702 | 0.06493 | 0.4331 | -0.078 (-0.353 to +0.196), 17 days |
| D_uncertainty_adjusted | development | 5100 | 326 | 0.06392 | 0.06467 | 0.3494 | -0.706 (-1.078 to -0.353), 17 days |
| E_v52_calibrated_joint | development | 5100 | 362 | 0.07098 | 0.06509 | 0.3427 | +0.000 (+0.000 to +0.000), 17 days |
| F_bayesian_model_average | development | 5100 | 333 | 0.06529 | 0.06489 | 0.3343 | -0.569 (-1.020 to -0.157), 17 days |
| G_scenario_robust | development | 5100 | 366 | 0.07176 | 0.06195 | 0.3025 | +0.078 (-0.765 to +0.941), 17 days |
| A_v51_max_probability | final | 2100 | 119 | 0.05667 | 0.06537 | 0.39 | -0.238 (-0.476 to -0.048), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 108 | 0.05143 | 0.06132 | 0.0 | -0.762 (-1.524 to +0.095), 7 days |
| B3_diversified_cap3 | final | 2100 | 118 | 0.05619 | 0.0651 | 0.0 | -0.286 (-0.571 to -0.095), 7 days |
| C_balanced_marginal | final | 2100 | 130 | 0.0619 | 0.06535 | 0.4962 | +0.286 (+0.048 to +0.524), 7 days |
| D_uncertainty_adjusted | final | 2100 | 120 | 0.05714 | 0.0652 | 0.3714 | -0.190 (-0.476 to +0.095), 7 days |
| E_v52_calibrated_joint | final | 2100 | 124 | 0.05905 | 0.06549 | 0.401 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 123 | 0.05857 | 0.06525 | 0.3443 | -0.048 (-0.429 to +0.333), 7 days |
| G_scenario_robust | final | 2100 | 101 | 0.0481 | 0.06245 | 0.3424 | -1.095 (-2.381 to +0.000), 7 days |
| A_v51_max_probability | all | 7200 | 482 | 0.06694 | 0.06515 | 0.3469 | -0.056 (-0.208 to +0.111), 24 days |
| B_v13_diversified_cap2 | all | 7200 | 448 | 0.06222 | 0.06128 | 0.0 | -0.528 (-1.069 to +0.042), 24 days |
| B3_diversified_cap3 | all | 7200 | 474 | 0.06583 | 0.06485 | 0.0 | -0.167 (-0.417 to +0.056), 24 days |
| C_balanced_marginal | all | 7200 | 488 | 0.06778 | 0.06505 | 0.4515 | +0.028 (-0.194 to +0.250), 24 days |
| D_uncertainty_adjusted | all | 7200 | 446 | 0.06194 | 0.06483 | 0.3558 | -0.556 (-0.847 to -0.278), 24 days |
| E_v52_calibrated_joint | all | 7200 | 486 | 0.0675 | 0.06521 | 0.3597 | +0.000 (+0.000 to +0.000), 24 days |
| F_bayesian_model_average | all | 7200 | 456 | 0.06333 | 0.06499 | 0.3372 | -0.417 (-0.764 to -0.097), 24 days |
| G_scenario_robust | all | 7200 | 467 | 0.06486 | 0.0621 | 0.3142 | -0.264 (-0.986 to +0.458), 24 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3059 | 203.2 / 210 (0.5) | 201.5 / 210 (0.62) |
| 1-1 | 3059 | 351.4 / 358 (0.38) | 346.2 / 358 (0.68) |
| draw | 3059 | 747.3 / 803 (2.36) | 738.4 / 803 (2.74) |
| under_1_5 | 3059 | 710.2 / 715 (0.21) | 700.8 / 715 (0.62) |
| under_2_5 | 3059 | 1435.8 / 1416 (-0.73) | 1424.1 / 1416 (-0.3) |
| four_plus | 3059 | 959.8 / 1020 (2.39) | 969.1 / 1020 (2.02) |
| both_score | 3059 | 1640.9 / 1652 (0.41) | 1642.5 / 1652 (0.35) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 863 | 0.0385 | 0.0384 | 0.0417 |
| 0.05-0.08 | 1437 | 0.0642 | 0.0645 | 0.0696 |
| 0.08-0.11 | 589 | 0.0906 | 0.0923 | 0.0934 |
| 0.11-0.15 | 143 | 0.1278 | 0.1298 | 0.0979 |
| 0.15-1.00 | 27 | 0.1609 | 0.1634 | 0.1852 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 10 of 24 days
* pool_dc: 23 of 24 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00244 (+0.00094 to +0.00424), 24 days | +0.00180 (-0.00137 to +0.00485), 7 days | -0.007 (-0.094 to +0.070), 24 days | 119 / 118 of 2556 | 0.01133 | no |
| production_dc_pool | +0.00200 (+0.00082 to +0.00338), 24 days | +0.00103 (-0.00090 to +0.00292), 7 days | -0.031 (-0.119 to +0.049), 24 days | 119 / 117 of 2556 | 0.03196 | no |
| all_terms_forward_selection | -0.00027 (-0.00562 to +0.00459), 24 days | -0.00063 (-0.00407 to +0.00260), 7 days | +0.118 (-0.071 to +0.321), 24 days | 119 / 134 of 2556 | 0.27063 | no |
| conservative_forward_selection | -0.00094 (-0.00465 to +0.00210), 24 days | -0.00107 (-0.00345 to +0.00086), 7 days | -0.038 (-0.181 to +0.133), 24 days | 119 / 114 of 2556 | 0.58059 | no |
| low_goal_and_draw_fixed | -0.00116 (-0.00490 to +0.00270), 24 days | -0.00160 (-0.00486 to +0.00223), 7 days | -0.235 (-0.550 to +0.064), 24 days | 119 / 105 of 2556 | 0.96804 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

