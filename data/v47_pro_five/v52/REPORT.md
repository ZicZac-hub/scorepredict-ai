# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-19T23:29:19.689733+00:00. Settled games: 3224 (2026-11-19 to 2026-12-19). Walk-forward test days: 2026-11-27 to 2026-12-19; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-19T23:29:19.689733+00:00 on 3224 games through 2026-12-19.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.350249, "w_goals": 0.29769}.
* Inner split gain: 0.001168 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 1939 | 2.94367 / 2.9415 | 0.92996 / 0.92996 | 0.19856 / 0.19858 | 252 / 254 | 954 / 955 | 1000 / 1001 |
| final | 751 | 2.9656 / 2.96343 | 0.93305 / 0.93283 | 0.20204 / 0.2021 | 94 / 92 | 340 / 340 | 389 / 388 |
| all | 2690 | 2.94979 / 2.94762 | 0.93082 / 0.93076 | 0.19953 / 0.19956 | 346 / 346 | 1294 / 1295 | 1389 / 1389 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00210 (+0.00050 to +0.00418), 16 days; big games only (179): +0.00440 (-0.00093 to +0.01048), 16 days
* final: +0.00228 (-0.00059 to +0.00524), 7 days; big games only (66): +0.01230 (-0.00669 to +0.04012), 5 days
* all: +0.00215 (+0.00073 to +0.00388), 23 days; big games only (245): +0.00628 (-0.00023 to +0.01432), 21 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 152891 | 11142 / 11179 | 10488.8 / 10238.3 | +0.023 (-0.058 to +0.105), 16 days |
| development, big games | 1871 | 101 / 103 | 118.9 / 117.0 | -0.110 (-0.454 to +0.100), 14 days |
| final, all leagues | 51236 | 3293 / 3286 | 3315.7 / 3184.2 | +0.036 (-0.081 to +0.131), 7 days |
| final, big games | 549 | 13 / 14 | 32.6 / 31.7 | +0.131 (+0.000 to +0.392), 5 days |
| all, all leagues | 204127 | 14435 / 14465 | 13804.5 / 13422.5 | +0.027 (-0.038 to +0.094), 23 days |
| all, big games | 2420 | 114 / 117 | 151.5 / 148.7 | -0.047 (-0.332 to +0.139), 19 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 4800 | 362 | 0.07542 | 0.06444 | 0.3283 | +0.146 (-0.042 to +0.333), 16 days |
| B_v13_diversified_cap2 | development | 4800 | 332 | 0.06917 | 0.06072 | 0.0 | -0.479 (-1.146 to +0.208), 16 days |
| B3_diversified_cap3 | development | 4800 | 353 | 0.07354 | 0.06414 | 0.0 | -0.042 (-0.396 to +0.271), 16 days |
| C_balanced_marginal | development | 4800 | 351 | 0.07312 | 0.06431 | 0.4296 | -0.083 (-0.354 to +0.167), 16 days |
| D_uncertainty_adjusted | development | 4800 | 318 | 0.06625 | 0.06403 | 0.3506 | -0.771 (-1.167 to -0.417), 16 days |
| E_v52_calibrated_joint | development | 4800 | 355 | 0.07396 | 0.06447 | 0.3394 | +0.000 (+0.000 to +0.000), 16 days |
| F_bayesian_model_average | development | 4800 | 328 | 0.06833 | 0.06426 | 0.3415 | -0.562 (-0.958 to -0.208), 16 days |
| G_scenario_robust | development | 4800 | 353 | 0.07354 | 0.06137 | 0.3067 | -0.042 (-1.000 to +0.958), 16 days |
| A_v51_max_probability | final | 2100 | 109 | 0.0519 | 0.06564 | 0.3652 | +0.048 (-0.095 to +0.190), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 101 | 0.0481 | 0.06158 | 0.0 | -0.333 (-1.048 to +0.333), 7 days |
| B3_diversified_cap3 | final | 2100 | 108 | 0.05143 | 0.06537 | 0.0 | +0.000 (-0.381 to +0.429), 7 days |
| C_balanced_marginal | final | 2100 | 113 | 0.05381 | 0.06558 | 0.4871 | +0.238 (+0.000 to +0.476), 7 days |
| D_uncertainty_adjusted | final | 2100 | 107 | 0.05095 | 0.06542 | 0.3538 | -0.048 (-0.381 to +0.286), 7 days |
| E_v52_calibrated_joint | final | 2100 | 108 | 0.05143 | 0.06573 | 0.3819 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 111 | 0.05286 | 0.06549 | 0.3257 | +0.143 (-0.143 to +0.381), 7 days |
| G_scenario_robust | final | 2100 | 101 | 0.0481 | 0.06263 | 0.3224 | -0.333 (-1.190 to +0.619), 7 days |
| A_v51_max_probability | all | 6900 | 471 | 0.06826 | 0.0648 | 0.3396 | +0.116 (-0.029 to +0.261), 23 days |
| B_v13_diversified_cap2 | all | 6900 | 433 | 0.06275 | 0.06098 | 0.0 | -0.435 (-0.942 to +0.087), 23 days |
| B3_diversified_cap3 | all | 6900 | 461 | 0.06681 | 0.06451 | 0.0 | -0.029 (-0.319 to +0.217), 23 days |
| C_balanced_marginal | all | 6900 | 464 | 0.06725 | 0.0647 | 0.4471 | +0.014 (-0.188 to +0.203), 23 days |
| D_uncertainty_adjusted | all | 6900 | 425 | 0.06159 | 0.06445 | 0.3516 | -0.551 (-0.884 to -0.261), 23 days |
| E_v52_calibrated_joint | all | 6900 | 463 | 0.0671 | 0.06485 | 0.3523 | +0.000 (+0.000 to +0.000), 23 days |
| F_bayesian_model_average | all | 6900 | 439 | 0.06362 | 0.06463 | 0.3367 | -0.348 (-0.681 to -0.043), 23 days |
| G_scenario_robust | all | 6900 | 454 | 0.0658 | 0.06175 | 0.3114 | -0.130 (-0.826 to +0.652), 23 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 2690 | 176.6 / 192 (1.21) | 175.7 / 192 (1.28) |
| 1-1 | 2690 | 305.1 / 317 (0.72) | 302.2 / 317 (0.91) |
| draw | 2690 | 649.1 / 709 (2.72) | 644.3 / 709 (2.94) |
| under_1_5 | 2690 | 623.0 / 632 (0.42) | 616.1 / 632 (0.74) |
| under_2_5 | 2690 | 1258.4 / 1248 (-0.41) | 1250.3 / 1248 (-0.09) |
| four_plus | 2690 | 846.4 / 891 (1.89) | 853.3 / 891 (1.59) |
| both_score | 2690 | 1440.3 / 1445 (0.18) | 1441.9 / 1445 (0.12) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 780 | 0.0383 | 0.0382 | 0.0436 |
| 0.05-0.08 | 1247 | 0.064 | 0.0641 | 0.073 |
| 0.08-0.11 | 518 | 0.0904 | 0.0917 | 0.0946 |
| 0.11-0.15 | 122 | 0.1271 | 0.1283 | 0.1066 |
| 0.15-1.00 | 23 | 0.1602 | 0.1622 | 0.2174 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 9 of 23 days
* pool_dc: 22 of 23 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00215 (+0.00073 to +0.00388), 23 days | +0.00228 (-0.00059 to +0.00524), 7 days | +0.027 (-0.038 to +0.094), 23 days | 114 / 117 of 2420 | 0.04657 | no |
| production_dc_pool | +0.00158 (+0.00051 to +0.00285), 23 days | +0.00098 (-0.00070 to +0.00284), 7 days | +0.016 (-0.037 to +0.077), 23 days | 114 / 117 of 2420 | 0.04657 | no |
| all_terms_forward_selection | -0.00119 (-0.00706 to +0.00385), 23 days | -0.00045 (-0.00385 to +0.00252), 7 days | -0.016 (-0.194 to +0.162), 23 days | 114 / 111 of 2420 | 0.33882 | no |
| conservative_forward_selection | -0.00117 (-0.00517 to +0.00204), 23 days | -0.00031 (-0.00266 to +0.00226), 7 days | +0.035 (-0.100 to +0.202), 23 days | 114 / 113 of 2420 | 0.5 | no |
| low_goal_and_draw_fixed | -0.00088 (-0.00489 to +0.00324), 23 days | -0.00167 (-0.00530 to +0.00221), 7 days | -0.284 (-0.615 to +0.051), 23 days | 114 / 103 of 2420 | 0.95343 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

