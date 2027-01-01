# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2027-01-01T10:12:18.835295+00:00. Settled games: 4613 (2026-11-19 to 2026-12-31). Walk-forward test days: 2026-11-27 to 2026-12-31; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2027-01-01T10:12:18.835295+00:00 on 4613 games through 2026-12-31.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.39144, "w_goals": 0.309645}.
* Inner split gain: 0.001984 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 3448 | 2.94312 / 2.94121 | 0.93006 / 0.93004 | 0.20104 / 0.20102 | 429 / 427 | 1671 / 1675 | 1765 / 1762 |
| final | 630 | 2.85804 / 2.85365 | 0.92326 / 0.92308 | 0.19849 / 0.19839 | 91 / 89 | 330 / 332 | 321 / 320 |
| all | 4078 | 2.92998 / 2.92768 | 0.92901 / 0.92896 | 0.20065 / 0.20061 | 520 / 516 | 2001 / 2007 | 2086 / 2082 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00141 (-0.00003 to +0.00290), 28 days; big games only (280): +0.00564 (+0.00116 to +0.01134), 24 days
* final: +0.00319 (-0.00061 to +0.00698), 7 days; big games only (20): +0.00670 (-0.01041 to +0.02577), 5 days
* all: +0.00177 (+0.00030 to +0.00319), 35 days; big games only (300): +0.00582 (+0.00109 to +0.01145), 29 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 272706 | 18198 / 18212 | 18358.8 / 17892.3 | -0.006 (-0.309 to +0.228), 28 days |
| development, big games | 2677 | 122 / 122 | 160.9 / 158.4 | +0.049 (-0.066 to +0.227), 22 days |
| final, all leagues | 33682 | 2310 / 2367 | 2379.7 / 2302.3 | +0.106 (-0.221 to +0.442), 7 days |
| final, big games | 42 | 1 / 1 | 2.6 / 2.5 | +0.000 (+0.000 to +0.000), 4 days |
| all, all leagues | 306388 | 20508 / 20579 | 20738.5 / 20194.7 | +0.016 (-0.240 to +0.209), 35 days |
| all, big games | 2719 | 123 / 123 | 163.5 / 160.9 | +0.041 (-0.050 to +0.192), 26 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 8400 | 578 | 0.06881 | 0.06753 | 0.3705 | -0.107 (-0.393 to +0.226), 28 days |
| B_v13_diversified_cap2 | development | 8400 | 535 | 0.06369 | 0.06343 | 0.0 | -0.619 (-1.060 to -0.190), 28 days |
| B3_diversified_cap3 | development | 8400 | 581 | 0.06917 | 0.0672 | 0.0 | -0.071 (-0.286 to +0.131), 28 days |
| C_balanced_marginal | development | 8400 | 580 | 0.06905 | 0.06743 | 0.4713 | -0.083 (-0.274 to +0.107), 28 days |
| D_uncertainty_adjusted | development | 8400 | 562 | 0.0669 | 0.06722 | 0.3606 | -0.298 (-0.583 to -0.036), 28 days |
| E_v52_calibrated_joint | development | 8400 | 587 | 0.06988 | 0.06759 | 0.377 | +0.000 (+0.000 to +0.000), 28 days |
| F_bayesian_model_average | development | 8400 | 565 | 0.06726 | 0.06736 | 0.3437 | -0.262 (-0.524 to -0.024), 28 days |
| G_scenario_robust | development | 8400 | 582 | 0.06929 | 0.06445 | 0.3436 | -0.060 (-0.750 to +0.667), 28 days |
| A_v51_max_probability | final | 2100 | 183 | 0.08714 | 0.07284 | 0.3857 | +0.048 (-0.429 to +0.571), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 169 | 0.08048 | 0.06843 | 0.0 | -0.619 (-1.238 to +0.048), 7 days |
| B3_diversified_cap3 | final | 2100 | 187 | 0.08905 | 0.07254 | 0.0 | +0.238 (-0.429 to +0.952), 7 days |
| C_balanced_marginal | final | 2100 | 184 | 0.08762 | 0.07277 | 0.4905 | +0.095 (-0.190 to +0.381), 7 days |
| D_uncertainty_adjusted | final | 2100 | 187 | 0.08905 | 0.07257 | 0.379 | +0.238 (-0.381 to +0.952), 7 days |
| E_v52_calibrated_joint | final | 2100 | 182 | 0.08667 | 0.07295 | 0.3924 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 184 | 0.08762 | 0.07269 | 0.3576 | +0.095 (-0.429 to +0.619), 7 days |
| G_scenario_robust | final | 2100 | 207 | 0.09857 | 0.06968 | 0.3281 | +1.190 (-0.143 to +2.714), 7 days |
| A_v51_max_probability | all | 10500 | 761 | 0.07248 | 0.06859 | 0.3735 | -0.076 (-0.324 to +0.200), 35 days |
| B_v13_diversified_cap2 | all | 10500 | 704 | 0.06705 | 0.06443 | 0.0 | -0.619 (-1.000 to -0.248), 35 days |
| B3_diversified_cap3 | all | 10500 | 768 | 0.07314 | 0.06827 | 0.0 | -0.010 (-0.229 to +0.219), 35 days |
| C_balanced_marginal | all | 10500 | 764 | 0.07276 | 0.0685 | 0.4751 | -0.048 (-0.219 to +0.114), 35 days |
| D_uncertainty_adjusted | all | 10500 | 749 | 0.07133 | 0.06829 | 0.3643 | -0.190 (-0.448 to +0.076), 35 days |
| E_v52_calibrated_joint | all | 10500 | 769 | 0.07324 | 0.06866 | 0.3801 | +0.000 (+0.000 to +0.000), 35 days |
| F_bayesian_model_average | all | 10500 | 749 | 0.07133 | 0.06842 | 0.3465 | -0.190 (-0.419 to +0.038), 35 days |
| G_scenario_robust | all | 10500 | 789 | 0.07514 | 0.0655 | 0.3405 | +0.190 (-0.476 to +0.867), 35 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 4078 | 290.1 / 295 (0.3) | 287.9 / 295 (0.44) |
| 1-1 | 4078 | 472.9 / 483 (0.49) | 466.0 / 483 (0.84) |
| draw | 4078 | 1016.0 / 1077 (2.22) | 1003.0 / 1077 (2.71) |
| under_1_5 | 4078 | 978.9 / 991 (0.45) | 967.5 / 991 (0.88) |
| under_2_5 | 4078 | 1951.5 / 1930 (-0.69) | 1938.3 / 1930 (-0.27) |
| four_plus | 4078 | 1258.1 / 1306 (1.66) | 1266.2 / 1306 (1.38) |
| both_score | 4078 | 2155.2 / 2169 (0.44) | 2154.7 / 2169 (0.45) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 1063 | 0.0383 | 0.0383 | 0.0423 |
| 0.05-0.08 | 1755 | 0.0639 | 0.0642 | 0.0655 |
| 0.08-0.11 | 844 | 0.0925 | 0.0938 | 0.0841 |
| 0.11-0.15 | 312 | 0.1274 | 0.1286 | 0.1442 |
| 0.15-1.00 | 104 | 0.1662 | 0.1684 | 0.1827 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 21 of 35 days
* pool_dc: 34 of 35 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00177 (+0.00030 to +0.00319), 35 days | +0.00319 (-0.00061 to +0.00698), 7 days | +0.016 (-0.240 to +0.209), 35 days | 123 / 123 of 2719 | 0.00834 | yes |
| production_dc_pool | +0.00147 (+0.00053 to +0.00239), 35 days | +0.00282 (+0.00056 to +0.00487), 7 days | -0.018 (-0.251 to +0.153), 35 days | 123 / 121 of 2719 | 0.02048 | no |
| all_terms_forward_selection | +0.00052 (-0.00330 to +0.00417), 35 days | +0.00562 (+0.00073 to +0.01066), 7 days | +0.057 (-0.245 to +0.295), 35 days | 123 / 147 of 2719 | 0.24978 | no |
| conservative_forward_selection | -0.00033 (-0.00341 to +0.00238), 35 days | +0.00480 (+0.00228 to +0.00715), 7 days | +0.076 (-0.093 to +0.256), 35 days | 123 / 123 of 2719 | 0.5 | no |
| low_goal_and_draw_fixed | -0.00022 (-0.00262 to +0.00236), 35 days | +0.00067 (-0.00236 to +0.00369), 7 days | -0.042 (-0.254 to +0.169), 35 days | 123 / 107 of 2719 | 0.75022 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

