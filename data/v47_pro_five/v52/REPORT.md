# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-20T08:44:06.054441+00:00. Settled games: 3244 (2026-11-19 to 2026-12-19). Walk-forward test days: 2026-11-27 to 2026-12-19; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-20T08:44:06.054441+00:00 on 3244 games through 2026-12-19.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.386263, "w_goals": 0.297379}.
* Inner split gain: 0.001379 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 1939 | 2.94491 / 2.94221 | 0.93007 / 0.93006 | 0.19856 / 0.19859 | 254 / 252 | 954 / 956 | 1002 / 1002 |
| final | 771 | 2.96786 / 2.9658 | 0.93343 / 0.93322 | 0.20147 / 0.20148 | 95 / 95 | 347 / 347 | 401 / 399 |
| all | 2710 | 2.95144 / 2.94892 | 0.93103 / 0.93096 | 0.19939 / 0.19941 | 349 / 347 | 1301 / 1303 | 1403 / 1401 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00272 (+0.00088 to +0.00511), 16 days; big games only (179): +0.00692 (-0.00021 to +0.01502), 16 days
* final: +0.00175 (-0.00111 to +0.00480), 7 days; big games only (66): +0.00551 (-0.01047 to +0.02690), 5 days
* all: +0.00242 (+0.00086 to +0.00439), 23 days; big games only (245): +0.00659 (-0.00031 to +0.01459), 21 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 152891 | 11158 / 11148 | 10577.9 / 10252.5 | -0.064 (-0.167 to +0.026), 16 days |
| development, big games | 1871 | 96 / 95 | 123.4 / 121.0 | -0.053 (-0.215 to +0.055), 14 days |
| final, all leagues | 52209 | 3344 / 3335 | 3385.2 / 3238.6 | +0.094 (-0.043 to +0.250), 7 days |
| final, big games | 549 | 14 / 14 | 32.6 / 31.6 | +0.000 (+0.000 to +0.000), 5 days |
| all, all leagues | 205100 | 14502 / 14483 | 13963.1 / 13491.2 | -0.016 (-0.103 to +0.070), 23 days |
| all, big games | 2420 | 110 / 109 | 156.0 / 152.6 | -0.039 (-0.159 to +0.041), 19 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 4800 | 360 | 0.075 | 0.06523 | 0.3321 | +0.062 (-0.146 to +0.292), 16 days |
| B_v13_diversified_cap2 | development | 4800 | 330 | 0.06875 | 0.06145 | 0.0 | -0.562 (-1.312 to +0.229), 16 days |
| B3_diversified_cap3 | development | 4800 | 349 | 0.07271 | 0.06493 | 0.0 | -0.167 (-0.521 to +0.125), 16 days |
| C_balanced_marginal | development | 4800 | 350 | 0.07292 | 0.0651 | 0.4333 | -0.146 (-0.396 to +0.083), 16 days |
| D_uncertainty_adjusted | development | 4800 | 323 | 0.06729 | 0.06484 | 0.3517 | -0.708 (-1.083 to -0.354), 16 days |
| E_v52_calibrated_joint | development | 4800 | 357 | 0.07437 | 0.06527 | 0.3438 | +0.000 (+0.000 to +0.000), 16 days |
| F_bayesian_model_average | development | 4800 | 324 | 0.0675 | 0.06506 | 0.3394 | -0.688 (-1.146 to -0.292), 16 days |
| G_scenario_robust | development | 4800 | 356 | 0.07417 | 0.06213 | 0.3017 | -0.021 (-0.917 to +0.896), 16 days |
| A_v51_max_probability | final | 2100 | 111 | 0.05286 | 0.06548 | 0.3667 | -0.286 (-0.667 to +0.048), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 100 | 0.04762 | 0.06147 | 0.0 | -0.810 (-1.810 to +0.048), 7 days |
| B3_diversified_cap3 | final | 2100 | 113 | 0.05381 | 0.06523 | 0.0 | -0.190 (-0.714 to +0.286), 7 days |
| C_balanced_marginal | final | 2100 | 118 | 0.05619 | 0.06544 | 0.4843 | +0.048 (-0.190 to +0.286), 7 days |
| D_uncertainty_adjusted | final | 2100 | 110 | 0.05238 | 0.06529 | 0.3524 | -0.333 (-0.810 to +0.095), 7 days |
| E_v52_calibrated_joint | final | 2100 | 117 | 0.05571 | 0.06559 | 0.3843 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 112 | 0.05333 | 0.06535 | 0.3267 | -0.238 (-0.571 to +0.143), 7 days |
| G_scenario_robust | final | 2100 | 102 | 0.04857 | 0.06247 | 0.3238 | -0.714 (-1.762 to +0.381), 7 days |
| A_v51_max_probability | all | 6900 | 471 | 0.06826 | 0.06531 | 0.3426 | -0.043 (-0.246 to +0.159), 23 days |
| B_v13_diversified_cap2 | all | 6900 | 430 | 0.06232 | 0.06145 | 0.0 | -0.638 (-1.232 to -0.029), 23 days |
| B3_diversified_cap3 | all | 6900 | 462 | 0.06696 | 0.06502 | 0.0 | -0.174 (-0.464 to +0.087), 23 days |
| C_balanced_marginal | all | 6900 | 468 | 0.06783 | 0.06521 | 0.4488 | -0.087 (-0.275 to +0.101), 23 days |
| D_uncertainty_adjusted | all | 6900 | 433 | 0.06275 | 0.06498 | 0.3519 | -0.594 (-0.899 to -0.304), 23 days |
| E_v52_calibrated_joint | all | 6900 | 474 | 0.0687 | 0.06537 | 0.3561 | +0.000 (+0.000 to +0.000), 23 days |
| F_bayesian_model_average | all | 6900 | 436 | 0.06319 | 0.06515 | 0.3355 | -0.551 (-0.913 to -0.217), 23 days |
| G_scenario_robust | all | 6900 | 458 | 0.06638 | 0.06223 | 0.3084 | -0.232 (-0.928 to +0.493), 23 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 2710 | 178.8 / 195 (1.26) | 177.7 / 195 (1.35) |
| 1-1 | 2710 | 309.0 / 319 (0.61) | 305.4 / 319 (0.83) |
| draw | 2710 | 656.0 / 714 (2.62) | 650.5 / 714 (2.87) |
| under_1_5 | 2710 | 630.1 / 636 (0.27) | 622.1 / 636 (0.65) |
| under_2_5 | 2710 | 1272.5 / 1256 (-0.65) | 1262.7 / 1256 (-0.26) |
| four_plus | 2710 | 847.7 / 899 (2.17) | 856.4 / 899 (1.79) |
| both_score | 2710 | 1448.1 / 1455 (0.27) | 1450.3 / 1455 (0.18) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 766 | 0.0384 | 0.0382 | 0.0431 |
| 0.05-0.08 | 1281 | 0.0642 | 0.0643 | 0.0742 |
| 0.08-0.11 | 518 | 0.0906 | 0.0921 | 0.0946 |
| 0.11-0.15 | 124 | 0.1277 | 0.1295 | 0.1048 |
| 0.15-1.00 | 21 | 0.1611 | 0.1633 | 0.2381 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 9 of 23 days
* pool_dc: 22 of 23 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00242 (+0.00086 to +0.00439), 23 days | +0.00175 (-0.00111 to +0.00480), 7 days | -0.016 (-0.103 to +0.070), 23 days | 110 / 109 of 2420 | 0.01734 | no |
| production_dc_pool | +0.00190 (+0.00064 to +0.00340), 23 days | +0.00064 (-0.00111 to +0.00263), 7 days | -0.052 (-0.133 to +0.017), 23 days | 110 / 108 of 2420 | 0.04657 | no |
| all_terms_forward_selection | -0.00044 (-0.00603 to +0.00452), 23 days | -0.00078 (-0.00425 to +0.00218), 7 days | +0.103 (-0.089 to +0.294), 23 days | 110 / 123 of 2420 | 0.33882 | no |
| conservative_forward_selection | -0.00103 (-0.00505 to +0.00214), 23 days | -0.00115 (-0.00373 to +0.00097), 7 days | -0.056 (-0.209 to +0.117), 23 days | 110 / 103 of 2420 | 0.79756 | no |
| low_goal_and_draw_fixed | -0.00115 (-0.00509 to +0.00282), 23 days | -0.00142 (-0.00477 to +0.00222), 7 days | -0.265 (-0.574 to +0.042), 23 days | 110 / 95 of 2420 | 0.95343 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

