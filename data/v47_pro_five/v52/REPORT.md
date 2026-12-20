# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-20T06:17:44.693974+00:00. Settled games: 3244 (2026-11-19 to 2026-12-19). Walk-forward test days: 2026-11-27 to 2026-12-19; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-20T06:17:44.693974+00:00 on 3244 games through 2026-12-19.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.388335, "w_goals": 0.289331}.
* Inner split gain: 0.001384 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 1939 | 2.9449 / 2.94221 | 0.93007 / 0.93006 | 0.19856 / 0.19859 | 254 / 252 | 954 / 956 | 1002 / 1002 |
| final | 771 | 2.96789 / 2.96591 | 0.93342 / 0.93323 | 0.20147 / 0.20149 | 95 / 95 | 347 / 347 | 401 / 399 |
| all | 2710 | 2.95144 / 2.94895 | 0.93102 / 0.93096 | 0.19939 / 0.19941 | 349 / 347 | 1301 / 1303 | 1403 / 1401 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00271 (+0.00088 to +0.00510), 16 days; big games only (179): +0.00692 (-0.00022 to +0.01500), 16 days
* final: +0.00149 (-0.00155 to +0.00471), 7 days; big games only (66): +0.00562 (-0.01039 to +0.02714), 5 days
* all: +0.00234 (+0.00072 to +0.00431), 23 days; big games only (245): +0.00661 (-0.00030 to +0.01463), 21 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 152891 | 11158 / 11148 | 10577.9 / 10252.6 | -0.064 (-0.167 to +0.026), 16 days |
| development, big games | 1871 | 96 / 95 | 123.4 / 121.0 | -0.053 (-0.215 to +0.055), 14 days |
| final, all leagues | 52209 | 3348 / 3335 | 3384.5 / 3239.3 | +0.091 (-0.044 to +0.232), 7 days |
| final, big games | 549 | 14 / 14 | 32.6 / 31.7 | +0.000 (+0.000 to +0.000), 5 days |
| all, all leagues | 205100 | 14506 / 14483 | 13962.5 / 13491.9 | -0.017 (-0.103 to +0.065), 23 days |
| all, big games | 2420 | 110 / 109 | 156.0 / 152.6 | -0.039 (-0.159 to +0.041), 19 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 4800 | 350 | 0.07292 | 0.06523 | 0.329 | +0.042 (-0.146 to +0.250), 16 days |
| B_v13_diversified_cap2 | development | 4800 | 325 | 0.06771 | 0.06146 | 0.0 | -0.479 (-1.188 to +0.271), 16 days |
| B3_diversified_cap3 | development | 4800 | 340 | 0.07083 | 0.06493 | 0.0 | -0.167 (-0.521 to +0.125), 16 days |
| C_balanced_marginal | development | 4800 | 346 | 0.07208 | 0.06511 | 0.431 | -0.042 (-0.354 to +0.250), 16 days |
| D_uncertainty_adjusted | development | 4800 | 312 | 0.065 | 0.06485 | 0.3517 | -0.750 (-1.125 to -0.417), 16 days |
| E_v52_calibrated_joint | development | 4800 | 348 | 0.0725 | 0.06527 | 0.3423 | +0.000 (+0.000 to +0.000), 16 days |
| F_bayesian_model_average | development | 4800 | 318 | 0.06625 | 0.06506 | 0.336 | -0.625 (-1.104 to -0.208), 16 days |
| G_scenario_robust | development | 4800 | 347 | 0.07229 | 0.06213 | 0.3017 | -0.021 (-0.896 to +0.875), 16 days |
| A_v51_max_probability | final | 2100 | 116 | 0.05524 | 0.06552 | 0.3619 | -0.381 (-0.667 to -0.095), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 111 | 0.05286 | 0.06152 | 0.0 | -0.619 (-1.619 to +0.333), 7 days |
| B3_diversified_cap3 | final | 2100 | 119 | 0.05667 | 0.06527 | 0.0 | -0.238 (-0.667 to +0.143), 7 days |
| C_balanced_marginal | final | 2100 | 127 | 0.06048 | 0.06547 | 0.481 | +0.143 (-0.048 to +0.381), 7 days |
| D_uncertainty_adjusted | final | 2100 | 119 | 0.05667 | 0.06533 | 0.3514 | -0.238 (-0.667 to +0.143), 7 days |
| E_v52_calibrated_joint | final | 2100 | 124 | 0.05905 | 0.06563 | 0.3786 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 120 | 0.05714 | 0.06539 | 0.3248 | -0.190 (-0.524 to +0.143), 7 days |
| G_scenario_robust | final | 2100 | 104 | 0.04952 | 0.06252 | 0.3257 | -0.952 (-2.333 to +0.381), 7 days |
| A_v51_max_probability | all | 6900 | 466 | 0.06754 | 0.06532 | 0.339 | -0.087 (-0.261 to +0.087), 23 days |
| B_v13_diversified_cap2 | all | 6900 | 436 | 0.06319 | 0.06148 | 0.0 | -0.522 (-1.101 to +0.072), 23 days |
| B3_diversified_cap3 | all | 6900 | 459 | 0.06652 | 0.06504 | 0.0 | -0.188 (-0.464 to +0.058), 23 days |
| C_balanced_marginal | all | 6900 | 473 | 0.06855 | 0.06522 | 0.4462 | +0.014 (-0.217 to +0.246), 23 days |
| D_uncertainty_adjusted | all | 6900 | 431 | 0.06246 | 0.06499 | 0.3516 | -0.594 (-0.899 to -0.304), 23 days |
| E_v52_calibrated_joint | all | 6900 | 472 | 0.06841 | 0.06538 | 0.3533 | +0.000 (+0.000 to +0.000), 23 days |
| F_bayesian_model_average | all | 6900 | 438 | 0.06348 | 0.06516 | 0.3326 | -0.493 (-0.855 to -0.159), 23 days |
| G_scenario_robust | all | 6900 | 451 | 0.06536 | 0.06225 | 0.309 | -0.304 (-1.072 to +0.464), 23 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 2710 | 178.8 / 195 (1.26) | 177.7 / 195 (1.35) |
| 1-1 | 2710 | 309.0 / 319 (0.61) | 305.4 / 319 (0.83) |
| draw | 2710 | 655.9 / 714 (2.62) | 650.5 / 714 (2.87) |
| under_1_5 | 2710 | 630.1 / 636 (0.27) | 622.1 / 636 (0.64) |
| under_2_5 | 2710 | 1272.5 / 1256 (-0.65) | 1262.8 / 1256 (-0.27) |
| four_plus | 2710 | 847.7 / 899 (2.17) | 856.3 / 899 (1.8) |
| both_score | 2710 | 1448.1 / 1455 (0.27) | 1450.3 / 1455 (0.18) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 767 | 0.0384 | 0.0382 | 0.043 |
| 0.05-0.08 | 1280 | 0.0642 | 0.0643 | 0.0742 |
| 0.08-0.11 | 518 | 0.0906 | 0.0921 | 0.0946 |
| 0.11-0.15 | 124 | 0.1277 | 0.1294 | 0.1048 |
| 0.15-1.00 | 21 | 0.1611 | 0.1633 | 0.2381 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 9 of 23 days
* pool_dc: 22 of 23 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00234 (+0.00072 to +0.00431), 23 days | +0.00149 (-0.00155 to +0.00471), 7 days | -0.017 (-0.103 to +0.065), 23 days | 110 / 109 of 2420 | 0.04657 | no |
| production_dc_pool | +0.00190 (+0.00064 to +0.00339), 23 days | +0.00063 (-0.00112 to +0.00263), 7 days | -0.053 (-0.137 to +0.019), 23 days | 110 / 108 of 2420 | 0.04657 | no |
| all_terms_forward_selection | -0.00045 (-0.00603 to +0.00451), 23 days | -0.00079 (-0.00425 to +0.00215), 7 days | +0.094 (-0.100 to +0.289), 23 days | 110 / 121 of 2420 | 0.33882 | no |
| conservative_forward_selection | -0.00104 (-0.00505 to +0.00215), 23 days | -0.00115 (-0.00371 to +0.00096), 7 days | -0.058 (-0.209 to +0.115), 23 days | 110 / 103 of 2420 | 0.79756 | no |
| low_goal_and_draw_fixed | -0.00115 (-0.00509 to +0.00282), 23 days | -0.00141 (-0.00475 to +0.00222), 7 days | -0.266 (-0.574 to +0.040), 23 days | 110 / 95 of 2420 | 0.95343 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

