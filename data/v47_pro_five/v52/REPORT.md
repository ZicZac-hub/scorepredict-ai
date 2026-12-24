# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-24T00:47:12.206447+00:00. Settled games: 3931 (2026-11-19 to 2026-12-23). Walk-forward test days: 2026-11-27 to 2026-12-23; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-24T00:47:12.206447+00:00 on 3931 games through 2026-12-23.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.348138, "w_goals": 0.275426}.
* Inner split gain: 0.001638 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2442 | 2.93918 / 2.9372 | 0.93009 / 0.93007 | 0.19919 / 0.1992 | 312 / 312 | 1186 / 1189 | 1260 / 1259 |
| final | 955 | 2.94669 / 2.94489 | 0.93069 / 0.93066 | 0.20453 / 0.20436 | 109 / 105 | 459 / 456 | 474 / 472 |
| all | 3397 | 2.94129 / 2.93936 | 0.93026 / 0.93023 | 0.20069 / 0.20065 | 421 / 417 | 1645 / 1645 | 1734 / 1731 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00197 (+0.00046 to +0.00357), 20 days; big games only (223): +0.00244 (+0.00063 to +0.00449), 19 days
* final: +0.00017 (-0.00382 to +0.00265), 7 days; big games only (57): +0.00957 (-0.00702 to +0.03112), 5 days
* all: +0.00151 (+0.00002 to +0.00300), 27 days; big games only (280): +0.00393 (+0.00021 to +0.00898), 24 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 192736 | 13894 / 13884 | 12861.7 / 12669.6 | +0.062 (-0.008 to +0.138), 20 days |
| development, big games | 2261 | 103 / 106 | 135.8 / 134.3 | +0.057 (+0.000 to +0.152), 17 days |
| final, all leagues | 79292 | 4248 / 4254 | 5430.0 / 5171.2 | -0.417 (-1.462 to +0.225), 7 days |
| final, big games | 416 | 13 / 16 | 25.1 / 24.2 | +0.480 (+0.000 to +1.147), 5 days |
| all, all leagues | 272028 | 18142 / 18138 | 18291.7 / 17840.8 | -0.062 (-0.340 to +0.117), 27 days |
| all, big games | 2677 | 116 / 122 | 160.8 / 158.5 | +0.153 (+0.014 to +0.338), 22 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 6000 | 393 | 0.0655 | 0.06561 | 0.3627 | -0.183 (-0.333 to -0.050), 20 days |
| B_v13_diversified_cap2 | development | 6000 | 389 | 0.06483 | 0.06163 | 0.0 | -0.250 (-0.767 to +0.217), 20 days |
| B3_diversified_cap3 | development | 6000 | 404 | 0.06733 | 0.06526 | 0.0 | -0.000 (-0.300 to +0.283), 20 days |
| C_balanced_marginal | development | 6000 | 409 | 0.06817 | 0.06548 | 0.4697 | +0.083 (-0.133 to +0.333), 20 days |
| D_uncertainty_adjusted | development | 6000 | 384 | 0.064 | 0.06522 | 0.3613 | -0.333 (-0.700 to -0.000), 20 days |
| E_v52_calibrated_joint | development | 6000 | 404 | 0.06733 | 0.06563 | 0.3727 | +0.000 (+0.000 to +0.000), 20 days |
| F_bayesian_model_average | development | 6000 | 391 | 0.06517 | 0.06543 | 0.3493 | -0.217 (-0.533 to +0.083), 20 days |
| G_scenario_robust | development | 6000 | 400 | 0.06667 | 0.06254 | 0.3372 | -0.067 (-0.900 to +0.750), 20 days |
| A_v51_max_probability | final | 2100 | 130 | 0.0619 | 0.06977 | 0.4157 | +0.095 (-0.667 to +1.238), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 107 | 0.05095 | 0.06546 | 0.0 | -1.000 (-1.714 to -0.381), 7 days |
| B3_diversified_cap3 | final | 2100 | 125 | 0.05952 | 0.06946 | 0.0 | -0.143 (-0.381 to +0.095), 7 days |
| C_balanced_marginal | final | 2100 | 133 | 0.06333 | 0.06973 | 0.4933 | +0.238 (+0.048 to +0.476), 7 days |
| D_uncertainty_adjusted | final | 2100 | 120 | 0.05714 | 0.0696 | 0.3633 | -0.381 (-0.905 to +0.048), 7 days |
| E_v52_calibrated_joint | final | 2100 | 128 | 0.06095 | 0.06989 | 0.4005 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 128 | 0.06095 | 0.06961 | 0.3371 | -0.000 (-0.476 to +0.476), 7 days |
| G_scenario_robust | final | 2100 | 130 | 0.0619 | 0.06665 | 0.3719 | +0.095 (-1.190 to +1.810), 7 days |
| A_v51_max_probability | all | 8100 | 523 | 0.06457 | 0.06669 | 0.3764 | -0.111 (-0.346 to +0.198), 27 days |
| B_v13_diversified_cap2 | all | 8100 | 496 | 0.06123 | 0.06262 | 0.0 | -0.444 (-0.864 to -0.025), 27 days |
| B3_diversified_cap3 | all | 8100 | 529 | 0.06531 | 0.06635 | 0.0 | -0.037 (-0.272 to +0.173), 27 days |
| C_balanced_marginal | all | 8100 | 542 | 0.06691 | 0.06658 | 0.4758 | +0.123 (-0.062 to +0.321), 27 days |
| D_uncertainty_adjusted | all | 8100 | 504 | 0.06222 | 0.06635 | 0.3619 | -0.346 (-0.642 to -0.074), 27 days |
| E_v52_calibrated_joint | all | 8100 | 532 | 0.06568 | 0.06673 | 0.3799 | +0.000 (+0.000 to +0.000), 27 days |
| F_bayesian_model_average | all | 8100 | 519 | 0.06407 | 0.06651 | 0.3462 | -0.160 (-0.432 to +0.086), 27 days |
| G_scenario_robust | all | 8100 | 530 | 0.06543 | 0.06361 | 0.3462 | -0.025 (-0.704 to +0.679), 27 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3397 | 236.8 / 241 (0.29) | 234.9 / 241 (0.41) |
| 1-1 | 3397 | 393.5 / 398 (0.24) | 388.0 / 398 (0.54) |
| draw | 3397 | 843.4 / 900 (2.26) | 832.9 / 900 (2.69) |
| under_1_5 | 3397 | 804.2 / 815 (0.44) | 796.3 / 815 (0.77) |
| under_2_5 | 3397 | 1612.0 / 1591 (-0.74) | 1602.7 / 1591 (-0.41) |
| four_plus | 3397 | 1059.0 / 1117 (2.19) | 1064.3 / 1117 (1.99) |
| both_score | 3397 | 1807.6 / 1827 (0.67) | 1806.8 / 1827 (0.7) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 908 | 0.0382 | 0.0383 | 0.0407 |
| 0.05-0.08 | 1485 | 0.064 | 0.0643 | 0.0687 |
| 0.08-0.11 | 717 | 0.0921 | 0.0933 | 0.0837 |
| 0.11-0.15 | 217 | 0.1269 | 0.1283 | 0.1382 |
| 0.15-1.00 | 70 | 0.1657 | 0.168 | 0.1714 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 13 of 27 days
* pool_dc: 26 of 27 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00151 (+0.00002 to +0.00300), 27 days | +0.00017 (-0.00382 to +0.00265), 7 days | -0.062 (-0.340 to +0.117), 27 days | 116 / 122 of 2677 | 0.00958 | yes |
| production_dc_pool | +0.00118 (+0.00022 to +0.00216), 27 days | +0.00046 (-0.00199 to +0.00230), 7 days | -0.092 (-0.352 to +0.081), 27 days | 116 / 120 of 2677 | 0.02612 | no |
| all_terms_forward_selection | +0.00015 (-0.00426 to +0.00421), 27 days | +0.00216 (-0.00193 to +0.00675), 7 days | +0.029 (-0.325 to +0.308), 27 days | 116 / 145 of 2677 | 0.35055 | no |
| conservative_forward_selection | -0.00086 (-0.00412 to +0.00185), 27 days | +0.00073 (-0.00244 to +0.00406), 7 days | +0.046 (-0.179 to +0.268), 27 days | 116 / 121 of 2677 | 0.87611 | no |
| low_goal_and_draw_fixed | -0.00059 (-0.00364 to +0.00256), 27 days | +0.00135 (-0.00227 to +0.00501), 7 days | -0.027 (-0.277 to +0.214), 27 days | 116 / 106 of 2677 | 0.87611 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

