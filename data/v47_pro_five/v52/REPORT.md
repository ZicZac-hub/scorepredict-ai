# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-19T18:47:43.301945+00:00. Settled games: 3224 (2026-11-19 to 2026-12-19). Walk-forward test days: 2026-11-27 to 2026-12-19; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-19T18:47:43.301945+00:00 on 3224 games through 2026-12-19.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.351523, "w_goals": 0.28886}.
* Inner split gain: 0.00116 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 1939 | 2.94367 / 2.9415 | 0.92996 / 0.92996 | 0.19856 / 0.19858 | 252 / 254 | 954 / 955 | 1000 / 1001 |
| final | 751 | 2.96557 / 2.96352 | 0.93303 / 0.93284 | 0.2021 / 0.20213 | 94 / 93 | 340 / 340 | 388 / 388 |
| all | 2690 | 2.94978 / 2.94765 | 0.93082 / 0.93076 | 0.19955 / 0.19957 | 346 / 347 | 1294 / 1295 | 1388 / 1389 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00209 (+0.00050 to +0.00417), 16 days; big games only (179): +0.00439 (-0.00093 to +0.01048), 16 days
* final: +0.00200 (-0.00093 to +0.00515), 7 days; big games only (66): +0.01130 (-0.00668 to +0.03744), 5 days
* all: +0.00206 (+0.00061 to +0.00381), 23 days; big games only (245): +0.00604 (-0.00030 to +0.01372), 21 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 152891 | 11142 / 11179 | 10488.8 / 10238.3 | +0.023 (-0.058 to +0.105), 16 days |
| development, big games | 1871 | 101 / 103 | 118.9 / 117.0 | -0.110 (-0.454 to +0.100), 14 days |
| final, all leagues | 51236 | 3298 / 3298 | 3316.8 / 3185.3 | +0.034 (-0.143 to +0.161), 7 days |
| final, big games | 549 | 13 / 14 | 32.6 / 31.7 | +0.131 (+0.000 to +0.392), 5 days |
| all, all leagues | 204127 | 14440 / 14477 | 13805.5 / 13423.6 | +0.026 (-0.049 to +0.101), 23 days |
| all, big games | 2420 | 114 / 117 | 151.5 / 148.7 | -0.047 (-0.332 to +0.139), 19 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 4800 | 352 | 0.07333 | 0.06444 | 0.3242 | +0.125 (-0.062 to +0.312), 16 days |
| B_v13_diversified_cap2 | development | 4800 | 327 | 0.06813 | 0.06073 | 0.0 | -0.396 (-1.021 to +0.229), 16 days |
| B3_diversified_cap3 | development | 4800 | 344 | 0.07167 | 0.06414 | 0.0 | -0.042 (-0.396 to +0.271), 16 days |
| C_balanced_marginal | development | 4800 | 348 | 0.0725 | 0.06431 | 0.4265 | +0.042 (-0.292 to +0.354), 16 days |
| D_uncertainty_adjusted | development | 4800 | 308 | 0.06417 | 0.06403 | 0.3485 | -0.792 (-1.167 to -0.458), 16 days |
| E_v52_calibrated_joint | development | 4800 | 346 | 0.07208 | 0.06447 | 0.3375 | +0.000 (+0.000 to +0.000), 16 days |
| F_bayesian_model_average | development | 4800 | 320 | 0.06667 | 0.06427 | 0.3381 | -0.542 (-0.938 to -0.188), 16 days |
| G_scenario_robust | development | 4800 | 345 | 0.07187 | 0.06136 | 0.3052 | -0.021 (-0.938 to +0.958), 16 days |
| A_v51_max_probability | final | 2100 | 115 | 0.05476 | 0.06568 | 0.359 | -0.095 (-0.333 to +0.143), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 112 | 0.05333 | 0.06164 | 0.0 | -0.238 (-1.095 to +0.714), 7 days |
| B3_diversified_cap3 | final | 2100 | 115 | 0.05476 | 0.06542 | 0.0 | -0.095 (-0.429 to +0.238), 7 days |
| C_balanced_marginal | final | 2100 | 122 | 0.0581 | 0.06562 | 0.4867 | +0.238 (-0.000 to +0.476), 7 days |
| D_uncertainty_adjusted | final | 2100 | 116 | 0.05524 | 0.06546 | 0.3548 | -0.048 (-0.476 to +0.381), 7 days |
| E_v52_calibrated_joint | final | 2100 | 117 | 0.05571 | 0.06578 | 0.3795 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 119 | 0.05667 | 0.06553 | 0.3252 | +0.095 (-0.143 to +0.333), 7 days |
| G_scenario_robust | final | 2100 | 103 | 0.04905 | 0.06267 | 0.3229 | -0.667 (-1.905 to +0.524), 7 days |
| A_v51_max_probability | all | 6900 | 467 | 0.06768 | 0.06482 | 0.3348 | +0.058 (-0.101 to +0.217), 23 days |
| B_v13_diversified_cap2 | all | 6900 | 439 | 0.06362 | 0.06101 | 0.0 | -0.348 (-0.855 to +0.174), 23 days |
| B3_diversified_cap3 | all | 6900 | 459 | 0.06652 | 0.06453 | 0.0 | -0.058 (-0.333 to +0.174), 23 days |
| C_balanced_marginal | all | 6900 | 470 | 0.06812 | 0.06471 | 0.4448 | +0.101 (-0.130 to +0.348), 23 days |
| D_uncertainty_adjusted | all | 6900 | 424 | 0.06145 | 0.06447 | 0.3504 | -0.565 (-0.899 to -0.261), 23 days |
| E_v52_calibrated_joint | all | 6900 | 463 | 0.0671 | 0.06487 | 0.3503 | +0.000 (+0.000 to +0.000), 23 days |
| F_bayesian_model_average | all | 6900 | 439 | 0.06362 | 0.06465 | 0.3342 | -0.348 (-0.681 to -0.058), 23 days |
| G_scenario_robust | all | 6900 | 448 | 0.06493 | 0.06176 | 0.3106 | -0.217 (-0.971 to +0.565), 23 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 2690 | 176.6 / 192 (1.21) | 175.7 / 192 (1.28) |
| 1-1 | 2690 | 305.2 / 317 (0.72) | 302.2 / 317 (0.91) |
| draw | 2690 | 649.1 / 709 (2.71) | 644.4 / 709 (2.93) |
| under_1_5 | 2690 | 623.0 / 632 (0.42) | 616.2 / 632 (0.74) |
| under_2_5 | 2690 | 1258.4 / 1248 (-0.41) | 1250.4 / 1248 (-0.09) |
| four_plus | 2690 | 846.4 / 891 (1.89) | 853.2 / 891 (1.59) |
| both_score | 2690 | 1440.3 / 1445 (0.18) | 1441.9 / 1445 (0.12) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 780 | 0.0383 | 0.0382 | 0.0436 |
| 0.05-0.08 | 1247 | 0.064 | 0.0641 | 0.073 |
| 0.08-0.11 | 518 | 0.0904 | 0.0917 | 0.0946 |
| 0.11-0.15 | 122 | 0.1271 | 0.1283 | 0.1066 |
| 0.15-1.00 | 23 | 0.1602 | 0.1621 | 0.2174 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 9 of 23 days
* pool_dc: 22 of 23 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00206 (+0.00061 to +0.00381), 23 days | +0.00200 (-0.00093 to +0.00515), 7 days | +0.026 (-0.049 to +0.101), 23 days | 114 / 117 of 2420 | 0.04657 | no |
| production_dc_pool | +0.00158 (+0.00049 to +0.00285), 23 days | +0.00096 (-0.00074 to +0.00284), 7 days | +0.006 (-0.054 to +0.071), 23 days | 114 / 117 of 2420 | 0.04657 | no |
| all_terms_forward_selection | -0.00121 (-0.00707 to +0.00384), 23 days | -0.00050 (-0.00395 to +0.00250), 7 days | -0.024 (-0.198 to +0.152), 23 days | 114 / 111 of 2420 | 0.33882 | no |
| conservative_forward_selection | -0.00117 (-0.00517 to +0.00204), 23 days | -0.00033 (-0.00268 to +0.00224), 7 days | +0.021 (-0.115 to +0.189), 23 days | 114 / 113 of 2420 | 0.5 | no |
| low_goal_and_draw_fixed | -0.00088 (-0.00489 to +0.00323), 23 days | -0.00168 (-0.00531 to +0.00221), 7 days | -0.294 (-0.619 to +0.035), 23 days | 114 / 103 of 2420 | 0.95343 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

