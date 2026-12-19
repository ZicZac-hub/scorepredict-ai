# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-19T14:37:21.738990+00:00. Settled games: 3222 (2026-11-19 to 2026-12-19). Walk-forward test days: 2026-11-27 to 2026-12-19; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-19T14:37:21.738990+00:00 on 3222 games through 2026-12-19.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.348955, "w_goals": 0.294067}.
* Inner split gain: 0.001132 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 1939 | 2.94367 / 2.9415 | 0.92996 / 0.92996 | 0.19856 / 0.19858 | 252 / 254 | 954 / 955 | 1000 / 1001 |
| final | 749 | 2.96343 / 2.96137 | 0.93282 / 0.93262 | 0.20191 / 0.20199 | 94 / 92 | 340 / 340 | 388 / 387 |
| all | 2688 | 2.94917 / 2.94704 | 0.93076 / 0.9307 | 0.1995 / 0.19953 | 346 / 346 | 1294 / 1295 | 1388 / 1388 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00210 (+0.00050 to +0.00418), 16 days; big games only (179): +0.00440 (-0.00093 to +0.01048), 16 days
* final: +0.00219 (-0.00076 to +0.00523), 7 days; big games only (66): +0.01230 (-0.00669 to +0.04012), 5 days
* all: +0.00212 (+0.00068 to +0.00387), 23 days; big games only (245): +0.00628 (-0.00023 to +0.01432), 21 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 152891 | 11142 / 11179 | 10488.8 / 10238.3 | +0.023 (-0.058 to +0.105), 16 days |
| development, big games | 1871 | 101 / 103 | 118.9 / 117.0 | -0.110 (-0.454 to +0.100), 14 days |
| final, all leagues | 50967 | 3293 / 3286 | 3299.0 / 3168.5 | +0.036 (-0.081 to +0.131), 7 days |
| final, big games | 549 | 13 / 14 | 32.6 / 31.7 | +0.131 (+0.000 to +0.392), 5 days |
| all, all leagues | 203858 | 14435 / 14465 | 13787.8 / 13406.8 | +0.027 (-0.038 to +0.094), 23 days |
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
| A_v51_max_probability | final | 2100 | 109 | 0.0519 | 0.06573 | 0.369 | -0.048 (-0.286 to +0.190), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 103 | 0.04905 | 0.06168 | 0.0 | -0.333 (-1.048 to +0.333), 7 days |
| B3_diversified_cap3 | final | 2100 | 115 | 0.05476 | 0.06547 | 0.0 | +0.238 (-0.190 to +0.667), 7 days |
| C_balanced_marginal | final | 2100 | 116 | 0.05524 | 0.06567 | 0.4852 | +0.286 (+0.048 to +0.524), 7 days |
| D_uncertainty_adjusted | final | 2100 | 115 | 0.05476 | 0.0655 | 0.3505 | +0.238 (-0.333 to +0.905), 7 days |
| E_v52_calibrated_joint | final | 2100 | 110 | 0.05238 | 0.06582 | 0.3862 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 116 | 0.05524 | 0.06557 | 0.3243 | +0.286 (-0.048 to +0.619), 7 days |
| G_scenario_robust | final | 2100 | 106 | 0.05048 | 0.06271 | 0.3276 | -0.190 (-0.952 to +0.667), 7 days |
| A_v51_max_probability | all | 6900 | 471 | 0.06826 | 0.06483 | 0.3407 | +0.087 (-0.072 to +0.246), 23 days |
| B_v13_diversified_cap2 | all | 6900 | 435 | 0.06304 | 0.06101 | 0.0 | -0.435 (-0.942 to +0.087), 23 days |
| B3_diversified_cap3 | all | 6900 | 468 | 0.06783 | 0.06454 | 0.0 | +0.043 (-0.246 to +0.304), 23 days |
| C_balanced_marginal | all | 6900 | 467 | 0.06768 | 0.06472 | 0.4465 | +0.029 (-0.174 to +0.217), 23 days |
| D_uncertainty_adjusted | all | 6900 | 433 | 0.06275 | 0.06447 | 0.3506 | -0.464 (-0.841 to -0.087), 23 days |
| E_v52_calibrated_joint | all | 6900 | 465 | 0.06739 | 0.06488 | 0.3536 | +0.000 (+0.000 to +0.000), 23 days |
| F_bayesian_model_average | all | 6900 | 444 | 0.06435 | 0.06466 | 0.3362 | -0.304 (-0.652 to +0.014), 23 days |
| G_scenario_robust | all | 6900 | 459 | 0.06652 | 0.06178 | 0.313 | -0.087 (-0.783 to +0.667), 23 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 2688 | 176.5 / 192 (1.22) | 175.6 / 192 (1.29) |
| 1-1 | 2688 | 304.9 / 317 (0.74) | 301.9 / 317 (0.92) |
| draw | 2688 | 648.5 / 709 (2.74) | 643.8 / 709 (2.96) |
| under_1_5 | 2688 | 622.6 / 632 (0.43) | 615.7 / 632 (0.76) |
| under_2_5 | 2688 | 1257.5 / 1248 (-0.38) | 1249.4 / 1248 (-0.06) |
| four_plus | 2688 | 845.7 / 890 (1.88) | 852.6 / 890 (1.58) |
| both_score | 2688 | 1439.1 / 1444 (0.19) | 1440.7 / 1444 (0.13) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 779 | 0.0383 | 0.0382 | 0.0436 |
| 0.05-0.08 | 1246 | 0.064 | 0.0641 | 0.073 |
| 0.08-0.11 | 518 | 0.0904 | 0.0917 | 0.0946 |
| 0.11-0.15 | 122 | 0.1271 | 0.1283 | 0.1066 |
| 0.15-1.00 | 23 | 0.1602 | 0.1622 | 0.2174 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 9 of 23 days
* pool_dc: 22 of 23 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00212 (+0.00068 to +0.00387), 23 days | +0.00219 (-0.00076 to +0.00523), 7 days | +0.027 (-0.038 to +0.094), 23 days | 114 / 117 of 2420 | 0.04657 | no |
| production_dc_pool | +0.00156 (+0.00048 to +0.00285), 23 days | +0.00092 (-0.00079 to +0.00283), 7 days | +0.016 (-0.037 to +0.077), 23 days | 114 / 117 of 2420 | 0.04657 | no |
| all_terms_forward_selection | -0.00118 (-0.00705 to +0.00386), 23 days | -0.00039 (-0.00372 to +0.00252), 7 days | -0.016 (-0.194 to +0.163), 23 days | 114 / 111 of 2420 | 0.33882 | no |
| conservative_forward_selection | -0.00116 (-0.00516 to +0.00205), 23 days | -0.00030 (-0.00265 to +0.00226), 7 days | +0.035 (-0.100 to +0.202), 23 days | 114 / 113 of 2420 | 0.5 | no |
| low_goal_and_draw_fixed | -0.00086 (-0.00488 to +0.00327), 23 days | -0.00160 (-0.00516 to +0.00225), 7 days | -0.283 (-0.613 to +0.052), 23 days | 114 / 103 of 2420 | 0.95343 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

