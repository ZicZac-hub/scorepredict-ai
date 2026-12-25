# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-25T09:29:52.313600+00:00. Settled games: 3983 (2026-11-19 to 2026-12-24). Walk-forward test days: 2026-11-27 to 2026-12-24; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-25T09:29:52.313600+00:00 on 3983 games through 2026-12-24.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.339054, "w_goals": 0.264438}.
* Inner split gain: 0.001477 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2481 | 2.93916 / 2.93721 | 0.93023 / 0.93022 | 0.19895 / 0.19895 | 311 / 313 | 1202 / 1205 | 1284 / 1283 |
| final | 968 | 2.95221 / 2.95077 | 0.92964 / 0.92961 | 0.20641 / 0.20631 | 117 / 114 | 471 / 468 | 482 / 480 |
| all | 3449 | 2.94282 / 2.94102 | 0.93007 / 0.93005 | 0.20104 / 0.20101 | 428 / 427 | 1673 / 1673 | 1766 / 1763 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00190 (+0.00054 to +0.00337), 21 days; big games only (223): +0.00225 (+0.00052 to +0.00425), 19 days
* final: -0.00008 (-0.00354 to +0.00273), 7 days; big games only (57): +0.00861 (-0.00583 to +0.02599), 5 days
* all: +0.00140 (+0.00005 to +0.00281), 28 days; big games only (280): +0.00357 (+0.00026 to +0.00774), 24 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 192908 | 13810 / 13821 | 12874.4 / 12682.8 | +0.062 (-0.000 to +0.129), 21 days |
| development, big games | 2261 | 107 / 106 | 135.8 / 134.2 | +0.004 (-0.079 to +0.106), 17 days |
| final, all leagues | 79940 | 4372 / 4384 | 5492.5 / 5234.9 | -0.191 (-1.354 to +0.630), 7 days |
| final, big games | 416 | 14 / 16 | 25.1 / 24.2 | +0.333 (+0.000 to +1.000), 5 days |
| all, all leagues | 272848 | 18182 / 18205 | 18367.0 / 17917.7 | -0.001 (-0.303 to +0.224), 28 days |
| all, big games | 2677 | 121 / 122 | 160.8 / 158.5 | +0.079 (-0.047 to +0.267), 22 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 6300 | 409 | 0.06492 | 0.06614 | 0.3663 | -0.111 (-0.238 to +0.032), 21 days |
| B_v13_diversified_cap2 | development | 6300 | 391 | 0.06206 | 0.06213 | 0.0 | -0.397 (-0.952 to +0.111), 21 days |
| B3_diversified_cap3 | development | 6300 | 414 | 0.06571 | 0.0658 | 0.0 | -0.032 (-0.333 to +0.254), 21 days |
| C_balanced_marginal | development | 6300 | 418 | 0.06635 | 0.06602 | 0.4717 | +0.032 (-0.159 to +0.190), 21 days |
| D_uncertainty_adjusted | development | 6300 | 398 | 0.06317 | 0.06578 | 0.3659 | -0.286 (-0.619 to +0.016), 21 days |
| E_v52_calibrated_joint | development | 6300 | 416 | 0.06603 | 0.06617 | 0.3754 | +0.000 (+0.000 to +0.000), 21 days |
| F_bayesian_model_average | development | 6300 | 401 | 0.06365 | 0.06597 | 0.3541 | -0.238 (-0.540 to +0.048), 21 days |
| G_scenario_robust | development | 6300 | 416 | 0.06603 | 0.06307 | 0.3346 | -0.000 (-0.714 to +0.762), 21 days |
| A_v51_max_probability | final | 2100 | 165 | 0.07857 | 0.07165 | 0.3938 | -0.048 (-0.952 to +1.190), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 139 | 0.06619 | 0.06725 | 0.0 | -1.286 (-1.952 to -0.571), 7 days |
| B3_diversified_cap3 | final | 2100 | 165 | 0.07857 | 0.07135 | 0.0 | -0.048 (-0.190 to +0.095), 7 days |
| C_balanced_marginal | final | 2100 | 168 | 0.08 | 0.0716 | 0.4743 | +0.095 (-0.381 to +0.524), 7 days |
| D_uncertainty_adjusted | final | 2100 | 155 | 0.07381 | 0.07149 | 0.3348 | -0.524 (-0.952 to -0.095), 7 days |
| E_v52_calibrated_joint | final | 2100 | 166 | 0.07905 | 0.07177 | 0.3824 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 162 | 0.07714 | 0.07149 | 0.3148 | -0.190 (-0.667 to +0.286), 7 days |
| G_scenario_robust | final | 2100 | 162 | 0.07714 | 0.0685 | 0.3724 | -0.190 (-1.619 to +1.571), 7 days |
| A_v51_max_probability | all | 8400 | 574 | 0.06833 | 0.06752 | 0.3732 | -0.095 (-0.369 to +0.238), 28 days |
| B_v13_diversified_cap2 | all | 8400 | 530 | 0.0631 | 0.06341 | 0.0 | -0.619 (-1.095 to -0.155), 28 days |
| B3_diversified_cap3 | all | 8400 | 579 | 0.06893 | 0.06719 | 0.0 | -0.036 (-0.262 to +0.179), 28 days |
| C_balanced_marginal | all | 8400 | 586 | 0.06976 | 0.06741 | 0.4724 | +0.048 (-0.131 to +0.226), 28 days |
| D_uncertainty_adjusted | all | 8400 | 553 | 0.06583 | 0.06721 | 0.3581 | -0.345 (-0.619 to -0.083), 28 days |
| E_v52_calibrated_joint | all | 8400 | 582 | 0.06929 | 0.06757 | 0.3771 | +0.000 (+0.000 to +0.000), 28 days |
| F_bayesian_model_average | all | 8400 | 563 | 0.06702 | 0.06735 | 0.3443 | -0.226 (-0.488 to +0.012), 28 days |
| G_scenario_robust | all | 8400 | 578 | 0.06881 | 0.06443 | 0.344 | -0.048 (-0.714 to +0.667), 28 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3449 | 241.6 / 244 (0.16) | 239.8 / 244 (0.28) |
| 1-1 | 3449 | 399.7 / 402 (0.12) | 394.1 / 402 (0.43) |
| draw | 3449 | 857.1 / 909 (2.06) | 846.5 / 909 (2.49) |
| under_1_5 | 3449 | 818.8 / 835 (0.66) | 811.0 / 835 (0.98) |
| under_2_5 | 3449 | 1639.3 / 1620 (-0.67) | 1630.2 / 1620 (-0.36) |
| four_plus | 3449 | 1073.7 / 1134 (2.27) | 1078.5 / 1134 (2.08) |
| both_score | 3449 | 1832.2 / 1846 (0.48) | 1831.1 / 1846 (0.51) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 915 | 0.0381 | 0.0382 | 0.0415 |
| 0.05-0.08 | 1498 | 0.064 | 0.0642 | 0.0674 |
| 0.08-0.11 | 736 | 0.0923 | 0.0936 | 0.0842 |
| 0.11-0.15 | 224 | 0.1274 | 0.129 | 0.1339 |
| 0.15-1.00 | 76 | 0.1659 | 0.1683 | 0.1711 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 14 of 28 days
* pool_dc: 27 of 28 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00140 (+0.00005 to +0.00281), 28 days | -0.00008 (-0.00354 to +0.00273), 7 days | -0.001 (-0.303 to +0.224), 28 days | 121 / 122 of 2677 | 0.01785 | no |
| production_dc_pool | +0.00108 (+0.00016 to +0.00204), 28 days | +0.00027 (-0.00189 to +0.00214), 7 days | -0.037 (-0.312 to +0.160), 28 days | 121 / 120 of 2677 | 0.09247 | no |
| all_terms_forward_selection | -0.00091 (-0.00547 to +0.00328), 28 days | -0.00089 (-0.00995 to +0.00684), 7 days | +0.048 (-0.298 to +0.324), 28 days | 121 / 145 of 2677 | 0.42528 | no |
| conservative_forward_selection | -0.00147 (-0.00526 to +0.00167), 28 days | -0.00206 (-0.01193 to +0.00490), 7 days | +0.104 (-0.107 to +0.336), 28 days | 121 / 121 of 2677 | 0.82754 | no |
| low_goal_and_draw_fixed | -0.00045 (-0.00339 to +0.00261), 28 days | +0.00237 (-0.00117 to +0.00541), 7 days | -0.010 (-0.265 to +0.231), 28 days | 121 / 106 of 2677 | 0.82754 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

