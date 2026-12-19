# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-18T23:54:08.783302+00:00. Settled games: 3072 (2026-11-19 to 2026-12-18). Walk-forward test days: 2026-11-27 to 2026-12-18; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-18T23:54:08.783302+00:00 on 3072 games through 2026-12-18.
* Terms switched on: pool_dc.
* Parameters: {"w_dc": 0.40361}.
* Inner split gain: 0.001616 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 1816 | 2.94401 / 2.94187 | 0.92989 / 0.92989 | 0.19883 / 0.19883 | 237 / 236 | 885 / 889 | 941 / 940 |
| final | 722 | 2.91583 / 2.91477 | 0.93017 / 0.9301 | 0.19906 / 0.19896 | 91 / 89 | 333 / 336 | 374 / 372 |
| all | 2538 | 2.93599 / 2.93416 | 0.92997 / 0.92995 | 0.1989 / 0.19886 | 328 / 325 | 1218 / 1225 | 1315 / 1312 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00181 (+0.00083 to +0.00277), 15 days; big games only (175): +0.00318 (+0.00023 to +0.00679), 15 days
* final: +0.00049 (-0.00097 to +0.00248), 7 days; big games only (66): +0.00072 (-0.00502 to +0.00760), 5 days
* all: +0.00139 (+0.00050 to +0.00234), 22 days; big games only (241): +0.00257 (-0.00021 to +0.00558), 20 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 145988 | 10688 / 10710 | 9562.1 / 9453.4 | -0.039 (-0.093 to +0.014), 15 days |
| development, big games | 1865 | 93 / 94 | 113.6 / 112.2 | +0.044 (-0.037 to +0.167), 13 days |
| final, all leagues | 48908 | 3283 / 3298 | 3160.8 / 3092.7 | -0.021 (-0.120 to +0.087), 7 days |
| final, big games | 549 | 13 / 13 | 33.0 / 32.3 | +0.000 (+0.000 to +0.000), 5 days |
| all, all leagues | 194896 | 13971 / 14008 | 12722.9 / 12546.1 | -0.034 (-0.082 to +0.015), 22 days |
| all, big games | 2414 | 106 / 107 | 146.5 / 144.5 | +0.031 (-0.026 to +0.121), 18 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 4500 | 346 | 0.07689 | 0.06343 | 0.3327 | +0.156 (-0.022 to +0.356), 15 days |
| B_v13_diversified_cap2 | development | 4500 | 312 | 0.06933 | 0.05977 | 0.0 | -0.600 (-1.333 to +0.178), 15 days |
| B3_diversified_cap3 | development | 4500 | 337 | 0.07489 | 0.06312 | 0.0 | -0.044 (-0.467 to +0.311), 15 days |
| C_balanced_marginal | development | 4500 | 340 | 0.07556 | 0.0633 | 0.4313 | +0.022 (-0.267 to +0.267), 15 days |
| D_uncertainty_adjusted | development | 4500 | 311 | 0.06911 | 0.06305 | 0.3587 | -0.622 (-1.022 to -0.200), 15 days |
| E_v52_calibrated_joint | development | 4500 | 339 | 0.07533 | 0.06344 | 0.3429 | +0.000 (+0.000 to +0.000), 15 days |
| F_bayesian_model_average | development | 4500 | 313 | 0.06956 | 0.06328 | 0.3456 | -0.578 (-0.933 to -0.244), 15 days |
| G_scenario_robust | development | 4500 | 342 | 0.076 | 0.06035 | 0.3093 | +0.067 (-0.844 to +1.044), 15 days |
| A_v51_max_probability | final | 2100 | 123 | 0.05857 | 0.06679 | 0.3662 | -0.000 (-0.190 to +0.190), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 124 | 0.05905 | 0.06269 | 0.0 | +0.048 (-0.857 to +0.952), 7 days |
| B3_diversified_cap3 | final | 2100 | 132 | 0.06286 | 0.06646 | 0.0 | +0.429 (+0.000 to +0.952), 7 days |
| C_balanced_marginal | final | 2100 | 128 | 0.06095 | 0.06665 | 0.48 | +0.238 (-0.048 to +0.571), 7 days |
| D_uncertainty_adjusted | final | 2100 | 125 | 0.05952 | 0.06652 | 0.341 | +0.095 (-0.333 to +0.476), 7 days |
| E_v52_calibrated_joint | final | 2100 | 123 | 0.05857 | 0.06682 | 0.3705 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 126 | 0.06 | 0.06665 | 0.3271 | +0.143 (-0.238 to +0.524), 7 days |
| G_scenario_robust | final | 2100 | 118 | 0.05619 | 0.06354 | 0.3124 | -0.238 (-1.190 to +0.857), 7 days |
| A_v51_max_probability | all | 6600 | 469 | 0.07106 | 0.0645 | 0.3433 | +0.106 (-0.030 to +0.273), 22 days |
| B_v13_diversified_cap2 | all | 6600 | 436 | 0.06606 | 0.0607 | 0.0 | -0.394 (-1.000 to +0.212), 22 days |
| B3_diversified_cap3 | all | 6600 | 469 | 0.07106 | 0.06418 | 0.0 | +0.106 (-0.227 to +0.409), 22 days |
| C_balanced_marginal | all | 6600 | 468 | 0.07091 | 0.06437 | 0.4468 | +0.091 (-0.136 to +0.303), 22 days |
| D_uncertainty_adjusted | all | 6600 | 436 | 0.06606 | 0.06416 | 0.353 | -0.394 (-0.742 to -0.045), 22 days |
| E_v52_calibrated_joint | all | 6600 | 462 | 0.07 | 0.06452 | 0.3517 | +0.000 (+0.000 to +0.000), 22 days |
| F_bayesian_model_average | all | 6600 | 439 | 0.06652 | 0.06435 | 0.3397 | -0.348 (-0.667 to -0.045), 22 days |
| G_scenario_robust | all | 6600 | 460 | 0.0697 | 0.06136 | 0.3103 | -0.030 (-0.712 to +0.742), 22 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 2538 | 165.4 / 182 (1.34) | 165.2 / 182 (1.36) |
| 1-1 | 2538 | 283.7 / 298 (0.9) | 282.8 / 298 (0.96) |
| draw | 2538 | 607.3 / 670 (2.93) | 605.6 / 670 (3.02) |
| under_1_5 | 2538 | 583.5 / 602 (0.88) | 581.3 / 602 (0.99) |
| under_2_5 | 2538 | 1177.7 / 1182 (0.17) | 1176.2 / 1182 (0.24) |
| four_plus | 2538 | 809.9 / 833 (1.0) | 810.3 / 833 (0.98) |
| both_score | 2538 | 1359.6 / 1358 (-0.06) | 1359.6 / 1358 (-0.06) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 736 | 0.0384 | 0.0382 | 0.0435 |
| 0.05-0.08 | 1185 | 0.064 | 0.0639 | 0.0726 |
| 0.08-0.11 | 488 | 0.0903 | 0.0911 | 0.0963 |
| 0.11-0.15 | 114 | 0.128 | 0.1293 | 0.114 |
| 0.15-1.00 | 15 | 0.1603 | 0.1617 | 0.2667 |

## 6. Terms chosen across the walk-forward days

* pool_dc: 21 of 22 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production_dc_pool | +0.00139 (+0.00050 to +0.00234), 22 days | +0.00049 (-0.00097 to +0.00248), 7 days | -0.034 (-0.082 to +0.015), 22 days | 106 / 107 of 2414 | 0.14314 | no |
| all_terms_forward_selection | -0.00153 (-0.00760 to +0.00402), 22 days | -0.00019 (-0.00331 to +0.00251), 7 days | +0.060 (-0.161 to +0.277), 22 days | 106 / 107 of 2414 | 0.73827 | no |
| conservative_forward_selection | -0.00113 (-0.00523 to +0.00255), 22 days | -0.00064 (-0.00295 to +0.00123), 7 days | +0.061 (-0.112 to +0.256), 22 days | 106 / 100 of 2414 | 0.85686 | no |
| low_goal_and_draw_fixed | -0.00074 (-0.00459 to +0.00352), 22 days | -0.00069 (-0.00425 to +0.00268), 7 days | -0.280 (-0.611 to +0.033), 22 days | 106 / 94 of 2414 | 0.9331 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

