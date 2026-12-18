# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-18T13:17:16.639905+00:00. Settled games: 3060 (2026-11-19 to 2026-12-18). Walk-forward test days: 2026-11-27 to 2026-12-18; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-18T13:17:16.639905+00:00 on 3060 games through 2026-12-18.
* Terms switched on: pool_dc.
* Parameters: {"w_dc": 0.403972}.
* Inner split gain: 0.00163 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 1816 | 2.94401 / 2.94187 | 0.92989 / 0.92989 | 0.19883 / 0.19883 | 237 / 236 | 885 / 889 | 941 / 940 |
| final | 710 | 2.9219 / 2.92083 | 0.93065 / 0.93059 | 0.1992 / 0.19911 | 90 / 88 | 326 / 329 | 366 / 364 |
| all | 2526 | 2.9378 / 2.93595 | 0.93011 / 0.93009 | 0.19894 / 0.19891 | 327 / 324 | 1211 / 1218 | 1307 / 1304 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00181 (+0.00083 to +0.00277), 15 days; big games only (175): +0.00318 (+0.00023 to +0.00679), 15 days
* final: +0.00042 (-0.00113 to +0.00248), 7 days; big games only (66): +0.00072 (-0.00502 to +0.00760), 5 days
* all: +0.00137 (+0.00046 to +0.00233), 22 days; big games only (241): +0.00257 (-0.00021 to +0.00558), 20 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 145988 | 10688 / 10710 | 9562.1 / 9453.4 | -0.039 (-0.093 to +0.014), 15 days |
| development, big games | 1865 | 93 / 94 | 113.6 / 112.2 | +0.044 (-0.037 to +0.167), 13 days |
| final, all leagues | 48374 | 3237 / 3253 | 3122.1 / 3054.6 | -0.018 (-0.116 to +0.088), 7 days |
| final, big games | 549 | 13 / 13 | 33.0 / 32.3 | +0.000 (+0.000 to +0.000), 5 days |
| all, all leagues | 194362 | 13925 / 13963 | 12684.2 / 12508.0 | -0.033 (-0.081 to +0.016), 22 days |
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
| A_v51_max_probability | final | 2100 | 111 | 0.05286 | 0.06613 | 0.3729 | -0.000 (-0.190 to +0.190), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 119 | 0.05667 | 0.06206 | 0.0 | +0.381 (-0.238 to +1.095), 7 days |
| B3_diversified_cap3 | final | 2100 | 117 | 0.05571 | 0.06579 | 0.0 | +0.286 (-0.048 to +0.619), 7 days |
| C_balanced_marginal | final | 2100 | 114 | 0.05429 | 0.06599 | 0.4829 | +0.143 (-0.190 to +0.524), 7 days |
| D_uncertainty_adjusted | final | 2100 | 112 | 0.05333 | 0.06587 | 0.3486 | +0.048 (-0.333 to +0.381), 7 days |
| E_v52_calibrated_joint | final | 2100 | 111 | 0.05286 | 0.06616 | 0.3738 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 114 | 0.05429 | 0.06599 | 0.3343 | +0.143 (-0.238 to +0.524), 7 days |
| G_scenario_robust | final | 2100 | 111 | 0.05286 | 0.06291 | 0.3071 | +0.000 (-0.810 to +0.952), 7 days |
| A_v51_max_probability | all | 6600 | 457 | 0.06924 | 0.06429 | 0.3455 | +0.106 (-0.030 to +0.273), 22 days |
| B_v13_diversified_cap2 | all | 6600 | 431 | 0.0653 | 0.0605 | 0.0 | -0.288 (-0.879 to +0.303), 22 days |
| B3_diversified_cap3 | all | 6600 | 454 | 0.06879 | 0.06397 | 0.0 | +0.061 (-0.258 to +0.333), 22 days |
| C_balanced_marginal | all | 6600 | 454 | 0.06879 | 0.06416 | 0.4477 | +0.061 (-0.152 to +0.273), 22 days |
| D_uncertainty_adjusted | all | 6600 | 423 | 0.06409 | 0.06395 | 0.3555 | -0.409 (-0.742 to -0.076), 22 days |
| E_v52_calibrated_joint | all | 6600 | 450 | 0.06818 | 0.06431 | 0.3527 | +0.000 (+0.000 to +0.000), 22 days |
| F_bayesian_model_average | all | 6600 | 427 | 0.0647 | 0.06414 | 0.342 | -0.348 (-0.667 to -0.045), 22 days |
| G_scenario_robust | all | 6600 | 453 | 0.06864 | 0.06116 | 0.3086 | +0.045 (-0.621 to +0.788), 22 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 2526 | 164.3 / 182 (1.43) | 164.1 / 182 (1.45) |
| 1-1 | 2526 | 282.3 / 296 (0.87) | 281.4 / 296 (0.93) |
| draw | 2526 | 604.2 / 668 (2.99) | 602.5 / 668 (3.08) |
| under_1_5 | 2526 | 580.1 / 599 (0.91) | 577.9 / 599 (1.01) |
| under_2_5 | 2526 | 1171.3 / 1175 (0.15) | 1169.8 / 1175 (0.21) |
| four_plus | 2526 | 806.8 / 831 (1.05) | 807.2 / 831 (1.04) |
| both_score | 2526 | 1353.8 / 1352 (-0.07) | 1353.8 / 1352 (-0.07) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 735 | 0.0384 | 0.0382 | 0.0435 |
| 0.05-0.08 | 1180 | 0.064 | 0.0638 | 0.0729 |
| 0.08-0.11 | 486 | 0.0903 | 0.0911 | 0.0967 |
| 0.11-0.15 | 110 | 0.1278 | 0.1291 | 0.1182 |
| 0.15-1.00 | 15 | 0.1603 | 0.1617 | 0.2667 |

## 6. Terms chosen across the walk-forward days

* pool_dc: 21 of 22 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production_dc_pool | +0.00137 (+0.00046 to +0.00233), 22 days | +0.00042 (-0.00113 to +0.00248), 7 days | -0.033 (-0.081 to +0.016), 22 days | 106 / 107 of 2414 | 0.14314 | no |
| all_terms_forward_selection | -0.00148 (-0.00755 to +0.00403), 22 days | -0.00006 (-0.00316 to +0.00251), 7 days | +0.049 (-0.173 to +0.267), 22 days | 106 / 107 of 2414 | 0.73827 | no |
| conservative_forward_selection | -0.00108 (-0.00520 to +0.00261), 22 days | -0.00047 (-0.00278 to +0.00139), 7 days | +0.049 (-0.127 to +0.250), 22 days | 106 / 100 of 2414 | 0.85686 | no |
| low_goal_and_draw_fixed | -0.00057 (-0.00445 to +0.00374), 22 days | -0.00014 (-0.00404 to +0.00360), 7 days | -0.289 (-0.619 to +0.021), 22 days | 106 / 94 of 2414 | 0.9331 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

