# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-23T20:10:57.496733+00:00. Settled games: 3931 (2026-11-19 to 2026-12-23). Walk-forward test days: 2026-11-27 to 2026-12-23; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-23T20:10:57.496733+00:00 on 3931 games through 2026-12-23.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.349733, "w_goals": 0.281132}.
* Inner split gain: 0.001679 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2442 | 2.93917 / 2.93719 | 0.93009 / 0.93007 | 0.19919 / 0.1992 | 312 / 312 | 1186 / 1189 | 1260 / 1259 |
| final | 955 | 2.94691 / 2.94494 | 0.93072 / 0.93067 | 0.20457 / 0.20438 | 109 / 106 | 459 / 456 | 474 / 472 |
| all | 3397 | 2.94135 / 2.93937 | 0.93027 / 0.93024 | 0.2007 / 0.20065 | 421 / 418 | 1645 / 1645 | 1734 / 1731 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00197 (+0.00047 to +0.00356), 20 days; big games only (223): +0.00252 (+0.00068 to +0.00457), 19 days
* final: +0.00072 (-0.00347 to +0.00349), 7 days; big games only (57): +0.01121 (-0.00411 to +0.03245), 5 days
* all: +0.00165 (+0.00014 to +0.00315), 27 days; big games only (280): +0.00433 (+0.00066 to +0.00938), 24 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 192736 | 13893 / 13884 | 12861.9 / 12669.1 | +0.067 (-0.002 to +0.142), 20 days |
| development, big games | 2261 | 103 / 106 | 135.8 / 134.2 | +0.057 (+0.000 to +0.152), 17 days |
| final, all leagues | 79292 | 4246 / 4250 | 5428.9 / 5167.6 | -0.375 (-1.397 to +0.197), 7 days |
| final, big games | 416 | 13 / 16 | 25.0 / 24.2 | +0.480 (+0.000 to +1.147), 5 days |
| all, all leagues | 272028 | 18139 / 18134 | 18290.8 / 17836.7 | -0.048 (-0.323 to +0.124), 27 days |
| all, big games | 2677 | 116 / 122 | 160.8 / 158.5 | +0.153 (+0.014 to +0.338), 22 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 6000 | 396 | 0.066 | 0.06559 | 0.368 | -0.150 (-0.283 to -0.017), 20 days |
| B_v13_diversified_cap2 | development | 6000 | 386 | 0.06433 | 0.06161 | 0.0 | -0.317 (-0.917 to +0.233), 20 days |
| B3_diversified_cap3 | development | 6000 | 405 | 0.0675 | 0.06524 | 0.0 | -0.000 (-0.300 to +0.267), 20 days |
| C_balanced_marginal | development | 6000 | 408 | 0.068 | 0.06547 | 0.4738 | +0.050 (-0.150 to +0.233), 20 days |
| D_uncertainty_adjusted | development | 6000 | 386 | 0.06433 | 0.06521 | 0.3648 | -0.317 (-0.683 to +0.017), 20 days |
| E_v52_calibrated_joint | development | 6000 | 405 | 0.0675 | 0.06562 | 0.3747 | +0.000 (+0.000 to +0.000), 20 days |
| F_bayesian_model_average | development | 6000 | 390 | 0.065 | 0.06542 | 0.3543 | -0.250 (-0.567 to +0.033), 20 days |
| G_scenario_robust | development | 6000 | 407 | 0.06783 | 0.06254 | 0.3367 | +0.033 (-0.717 to +0.800), 20 days |
| A_v51_max_probability | final | 2100 | 135 | 0.06429 | 0.07005 | 0.4162 | +0.286 (-0.381 to +1.333), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 110 | 0.05238 | 0.06569 | 0.0 | -0.905 (-1.524 to -0.286), 7 days |
| B3_diversified_cap3 | final | 2100 | 127 | 0.06048 | 0.06972 | 0.0 | -0.095 (-0.333 to +0.143), 7 days |
| C_balanced_marginal | final | 2100 | 134 | 0.06381 | 0.07 | 0.4933 | +0.238 (-0.238 to +0.571), 7 days |
| D_uncertainty_adjusted | final | 2100 | 124 | 0.05905 | 0.06987 | 0.361 | -0.238 (-0.667 to +0.095), 7 days |
| E_v52_calibrated_joint | final | 2100 | 129 | 0.06143 | 0.07016 | 0.4076 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 130 | 0.0619 | 0.06989 | 0.3429 | +0.048 (-0.286 to +0.476), 7 days |
| G_scenario_robust | final | 2100 | 135 | 0.06429 | 0.06695 | 0.3733 | +0.286 (-0.952 to +1.952), 7 days |
| A_v51_max_probability | all | 8100 | 531 | 0.06556 | 0.06675 | 0.3805 | -0.037 (-0.247 to +0.272), 27 days |
| B_v13_diversified_cap2 | all | 8100 | 496 | 0.06123 | 0.06266 | 0.0 | -0.469 (-0.951 to -0.000), 27 days |
| B3_diversified_cap3 | all | 8100 | 532 | 0.06568 | 0.06641 | 0.0 | -0.025 (-0.259 to +0.185), 27 days |
| C_balanced_marginal | all | 8100 | 542 | 0.06691 | 0.06664 | 0.4789 | +0.099 (-0.086 to +0.272), 27 days |
| D_uncertainty_adjusted | all | 8100 | 510 | 0.06296 | 0.06642 | 0.3638 | -0.296 (-0.605 to -0.025), 27 days |
| E_v52_calibrated_joint | all | 8100 | 534 | 0.06593 | 0.0668 | 0.3832 | +0.000 (+0.000 to +0.000), 27 days |
| F_bayesian_model_average | all | 8100 | 520 | 0.0642 | 0.06658 | 0.3514 | -0.173 (-0.432 to +0.062), 27 days |
| G_scenario_robust | all | 8100 | 542 | 0.06691 | 0.06368 | 0.3462 | +0.099 (-0.531 to +0.778), 27 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3397 | 236.7 / 241 (0.29) | 234.9 / 241 (0.42) |
| 1-1 | 3397 | 393.5 / 398 (0.24) | 387.9 / 398 (0.55) |
| draw | 3397 | 843.3 / 900 (2.27) | 832.8 / 900 (2.7) |
| under_1_5 | 3397 | 804.2 / 815 (0.44) | 796.2 / 815 (0.77) |
| under_2_5 | 3397 | 1612.0 / 1591 (-0.74) | 1602.5 / 1591 (-0.4) |
| four_plus | 3397 | 1059.0 / 1117 (2.19) | 1064.5 / 1117 (1.99) |
| both_score | 3397 | 1807.5 / 1827 (0.68) | 1806.8 / 1827 (0.7) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 909 | 0.0383 | 0.0383 | 0.0407 |
| 0.05-0.08 | 1484 | 0.064 | 0.0643 | 0.0687 |
| 0.08-0.11 | 718 | 0.0921 | 0.0934 | 0.0836 |
| 0.11-0.15 | 216 | 0.1269 | 0.1284 | 0.1389 |
| 0.15-1.00 | 70 | 0.1656 | 0.168 | 0.1714 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 13 of 27 days
* pool_dc: 26 of 27 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00165 (+0.00014 to +0.00315), 27 days | +0.00072 (-0.00347 to +0.00349), 7 days | -0.048 (-0.323 to +0.124), 27 days | 116 / 122 of 2677 | 0.00958 | yes |
| production_dc_pool | +0.00125 (+0.00028 to +0.00222), 27 days | +0.00074 (-0.00177 to +0.00271), 7 days | -0.063 (-0.324 to +0.101), 27 days | 116 / 121 of 2677 | 0.02612 | no |
| all_terms_forward_selection | +0.00022 (-0.00424 to +0.00430), 27 days | +0.00240 (-0.00185 to +0.00723), 7 days | +0.039 (-0.320 to +0.326), 27 days | 116 / 145 of 2677 | 0.35055 | no |
| conservative_forward_selection | -0.00081 (-0.00406 to +0.00193), 27 days | +0.00089 (-0.00240 to +0.00439), 7 days | +0.061 (-0.173 to +0.311), 27 days | 116 / 121 of 2677 | 0.87611 | no |
| low_goal_and_draw_fixed | -0.00059 (-0.00364 to +0.00255), 27 days | +0.00135 (-0.00226 to +0.00501), 7 days | -0.007 (-0.258 to +0.234), 27 days | 116 / 106 of 2677 | 0.87611 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

