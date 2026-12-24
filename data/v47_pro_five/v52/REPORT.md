# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-24T09:19:02.663799+00:00. Settled games: 3930 (2026-11-19 to 2026-12-23). Walk-forward test days: 2026-11-27 to 2026-12-23; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-24T09:19:02.663799+00:00 on 3930 games through 2026-12-23.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.350675, "w_goals": 0.280824}.
* Inner split gain: 0.001683 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2441 | 2.93953 / 2.93754 | 0.93013 / 0.93011 | 0.19921 / 0.19921 | 311 / 311 | 1185 / 1188 | 1260 / 1259 |
| final | 955 | 2.94691 / 2.94494 | 0.93072 / 0.93067 | 0.20457 / 0.20438 | 109 / 106 | 459 / 456 | 474 / 472 |
| all | 3396 | 2.9416 / 2.93962 | 0.9303 / 0.93027 | 0.20072 / 0.20067 | 420 / 417 | 1644 / 1644 | 1734 / 1731 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00197 (+0.00048 to +0.00357), 20 days; big games only (223): +0.00252 (+0.00068 to +0.00458), 19 days
* final: +0.00072 (-0.00347 to +0.00349), 7 days; big games only (57): +0.01121 (-0.00413 to +0.03247), 5 days
* all: +0.00165 (+0.00014 to +0.00315), 27 days; big games only (280): +0.00433 (+0.00067 to +0.00939), 24 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 192380 | 13790 / 13782 | 12837.6 / 12644.8 | +0.067 (-0.002 to +0.142), 20 days |
| development, big games | 2261 | 103 / 106 | 135.8 / 134.2 | +0.057 (+0.000 to +0.152), 17 days |
| final, all leagues | 79292 | 4246 / 4255 | 5428.9 / 5167.3 | -0.374 (-1.397 to +0.197), 7 days |
| final, big games | 416 | 13 / 16 | 25.0 / 24.2 | +0.480 (+0.000 to +1.147), 5 days |
| all, all leagues | 271672 | 18036 / 18037 | 18266.5 / 17812.1 | -0.047 (-0.323 to +0.124), 27 days |
| all, big games | 2677 | 116 / 122 | 160.8 / 158.5 | +0.153 (+0.014 to +0.338), 22 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 6000 | 397 | 0.06617 | 0.06559 | 0.3665 | -0.117 (-0.267 to +0.017), 20 days |
| B_v13_diversified_cap2 | development | 6000 | 384 | 0.064 | 0.0616 | 0.0 | -0.333 (-0.933 to +0.217), 20 days |
| B3_diversified_cap3 | development | 6000 | 407 | 0.06783 | 0.06524 | 0.0 | +0.050 (-0.267 to +0.333), 20 days |
| C_balanced_marginal | development | 6000 | 408 | 0.068 | 0.06547 | 0.4715 | +0.067 (-0.133 to +0.250), 20 days |
| D_uncertainty_adjusted | development | 6000 | 385 | 0.06417 | 0.06521 | 0.3667 | -0.317 (-0.683 to +0.017), 20 days |
| E_v52_calibrated_joint | development | 6000 | 404 | 0.06733 | 0.06562 | 0.374 | +0.000 (+0.000 to +0.000), 20 days |
| F_bayesian_model_average | development | 6000 | 391 | 0.06517 | 0.06542 | 0.3545 | -0.217 (-0.533 to +0.083), 20 days |
| G_scenario_robust | development | 6000 | 408 | 0.068 | 0.06254 | 0.3358 | +0.067 (-0.683 to +0.833), 20 days |
| A_v51_max_probability | final | 2100 | 135 | 0.06429 | 0.07004 | 0.4162 | +0.286 (-0.381 to +1.333), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 110 | 0.05238 | 0.06569 | 0.0 | -0.905 (-1.524 to -0.286), 7 days |
| B3_diversified_cap3 | final | 2100 | 127 | 0.06048 | 0.06972 | 0.0 | -0.095 (-0.333 to +0.143), 7 days |
| C_balanced_marginal | final | 2100 | 134 | 0.06381 | 0.06999 | 0.4933 | +0.238 (-0.238 to +0.571), 7 days |
| D_uncertainty_adjusted | final | 2100 | 124 | 0.05905 | 0.06987 | 0.361 | -0.238 (-0.667 to +0.095), 7 days |
| E_v52_calibrated_joint | final | 2100 | 129 | 0.06143 | 0.07016 | 0.4081 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 130 | 0.0619 | 0.06989 | 0.3429 | +0.048 (-0.286 to +0.476), 7 days |
| G_scenario_robust | final | 2100 | 135 | 0.06429 | 0.06695 | 0.3733 | +0.286 (-0.952 to +1.952), 7 days |
| A_v51_max_probability | all | 8100 | 532 | 0.06568 | 0.06675 | 0.3794 | -0.012 (-0.235 to +0.296), 27 days |
| B_v13_diversified_cap2 | all | 8100 | 494 | 0.06099 | 0.06266 | 0.0 | -0.481 (-0.963 to -0.012), 27 days |
| B3_diversified_cap3 | all | 8100 | 534 | 0.06593 | 0.0664 | 0.0 | +0.012 (-0.235 to +0.247), 27 days |
| C_balanced_marginal | all | 8100 | 542 | 0.06691 | 0.06664 | 0.4772 | +0.111 (-0.074 to +0.284), 27 days |
| D_uncertainty_adjusted | all | 8100 | 509 | 0.06284 | 0.06642 | 0.3652 | -0.296 (-0.605 to -0.025), 27 days |
| E_v52_calibrated_joint | all | 8100 | 533 | 0.0658 | 0.06679 | 0.3828 | +0.000 (+0.000 to +0.000), 27 days |
| F_bayesian_model_average | all | 8100 | 521 | 0.06432 | 0.06658 | 0.3515 | -0.148 (-0.407 to +0.099), 27 days |
| G_scenario_robust | all | 8100 | 543 | 0.06704 | 0.06368 | 0.3456 | +0.123 (-0.506 to +0.802), 27 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3396 | 236.7 / 241 (0.29) | 234.8 / 241 (0.42) |
| 1-1 | 3396 | 393.4 / 397 (0.2) | 387.8 / 397 (0.5) |
| draw | 3396 | 843.0 / 899 (2.24) | 832.5 / 899 (2.67) |
| under_1_5 | 3396 | 804.0 / 815 (0.45) | 795.9 / 815 (0.78) |
| under_2_5 | 3396 | 1611.5 / 1590 (-0.76) | 1602.0 / 1590 (-0.42) |
| four_plus | 3396 | 1058.7 / 1117 (2.21) | 1064.2 / 1117 (2.0) |
| both_score | 3396 | 1807.0 / 1826 (0.66) | 1806.3 / 1826 (0.69) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 909 | 0.0383 | 0.0383 | 0.0407 |
| 0.05-0.08 | 1483 | 0.064 | 0.0643 | 0.0688 |
| 0.08-0.11 | 718 | 0.0921 | 0.0934 | 0.0836 |
| 0.11-0.15 | 216 | 0.1269 | 0.1284 | 0.1389 |
| 0.15-1.00 | 70 | 0.1656 | 0.168 | 0.1714 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 13 of 27 days
* pool_dc: 26 of 27 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00165 (+0.00014 to +0.00315), 27 days | +0.00072 (-0.00347 to +0.00349), 7 days | -0.047 (-0.323 to +0.124), 27 days | 116 / 122 of 2677 | 0.00958 | yes |
| production_dc_pool | +0.00125 (+0.00028 to +0.00223), 27 days | +0.00074 (-0.00178 to +0.00271), 7 days | -0.063 (-0.324 to +0.101), 27 days | 116 / 121 of 2677 | 0.02612 | no |
| all_terms_forward_selection | +0.00012 (-0.00435 to +0.00418), 27 days | +0.00240 (-0.00184 to +0.00723), 7 days | +0.030 (-0.326 to +0.317), 27 days | 116 / 145 of 2677 | 0.35055 | no |
| conservative_forward_selection | -0.00081 (-0.00407 to +0.00192), 27 days | +0.00090 (-0.00240 to +0.00438), 7 days | +0.058 (-0.175 to +0.308), 27 days | 116 / 121 of 2677 | 0.87611 | no |
| low_goal_and_draw_fixed | -0.00060 (-0.00364 to +0.00254), 27 days | +0.00135 (-0.00223 to +0.00495), 7 days | +0.007 (-0.247 to +0.248), 27 days | 116 / 107 of 2677 | 0.87611 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

