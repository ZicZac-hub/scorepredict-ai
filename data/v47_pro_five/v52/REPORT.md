# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-22T20:32:48.518566+00:00. Settled games: 3896 (2026-11-19 to 2026-12-22). Walk-forward test days: 2026-11-27 to 2026-12-22; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-22T20:32:48.518566+00:00 on 3896 games through 2026-12-22.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.354926, "w_goals": 0.294374}.
* Inner split gain: 0.001667 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2387 | 2.94133 / 2.93921 | 0.93028 / 0.93024 | 0.19862 / 0.19861 | 302 / 302 | 1160 / 1163 | 1236 / 1235 |
| final | 975 | 2.9497 / 2.94774 | 0.93114 / 0.93107 | 0.20607 / 0.20591 | 113 / 111 | 463 / 460 | 485 / 483 |
| all | 3362 | 2.94375 / 2.94168 | 0.93053 / 0.93048 | 0.20078 / 0.20073 | 415 / 413 | 1623 / 1623 | 1721 / 1718 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00229 (+0.00090 to +0.00395), 19 days; big games only (223): +0.00244 (+0.00063 to +0.00449), 19 days
* final: +0.00120 (-0.00069 to +0.00266), 7 days; big games only (57): +0.00957 (-0.00702 to +0.03112), 5 days
* all: +0.00200 (+0.00082 to +0.00331), 26 days; big games only (280): +0.00393 (+0.00021 to +0.00898), 24 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 191818 | 13761 / 13749 | 12797.1 / 12607.7 | +0.057 (-0.013 to +0.136), 19 days |
| development, big games | 2261 | 103 / 106 | 135.8 / 134.3 | +0.057 (+0.000 to +0.152), 17 days |
| final, all leagues | 80006 | 4315 / 4342 | 5474.4 / 5214.1 | +0.089 (-0.111 to +0.257), 7 days |
| final, big games | 416 | 13 / 16 | 25.1 / 24.2 | +0.480 (+0.000 to +1.147), 5 days |
| all, all leagues | 271824 | 18076 / 18091 | 18271.5 / 17821.8 | +0.066 (-0.008 to +0.141), 26 days |
| all, big games | 2677 | 116 / 122 | 160.8 / 158.5 | +0.153 (+0.014 to +0.338), 22 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 5700 | 356 | 0.06246 | 0.06556 | 0.3632 | -0.140 (-0.281 to +0.000), 19 days |
| B_v13_diversified_cap2 | development | 5700 | 342 | 0.06 | 0.06159 | 0.0 | -0.386 (-0.860 to +0.105), 19 days |
| B3_diversified_cap3 | development | 5700 | 365 | 0.06404 | 0.06521 | 0.0 | +0.018 (-0.298 to +0.316), 19 days |
| C_balanced_marginal | development | 5700 | 369 | 0.06474 | 0.06543 | 0.4646 | +0.088 (-0.140 to +0.368), 19 days |
| D_uncertainty_adjusted | development | 5700 | 344 | 0.06035 | 0.06517 | 0.3582 | -0.351 (-0.719 to +0.000), 19 days |
| E_v52_calibrated_joint | development | 5700 | 364 | 0.06386 | 0.06558 | 0.3718 | +0.000 (+0.000 to +0.000), 19 days |
| F_bayesian_model_average | development | 5700 | 351 | 0.06158 | 0.06539 | 0.3486 | -0.228 (-0.561 to +0.088), 19 days |
| G_scenario_robust | development | 5700 | 367 | 0.06439 | 0.06251 | 0.3346 | +0.053 (-0.632 to +0.789), 19 days |
| A_v51_max_probability | final | 2100 | 130 | 0.0619 | 0.06818 | 0.4043 | -0.476 (-0.714 to -0.238), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 128 | 0.06095 | 0.06392 | 0.0 | -0.571 (-1.524 to +0.333), 7 days |
| B3_diversified_cap3 | final | 2100 | 137 | 0.06524 | 0.06788 | 0.0 | -0.143 (-0.381 to +0.095), 7 days |
| C_balanced_marginal | final | 2100 | 143 | 0.0681 | 0.06813 | 0.4933 | +0.143 (+0.000 to +0.333), 7 days |
| D_uncertainty_adjusted | final | 2100 | 131 | 0.06238 | 0.06797 | 0.3705 | -0.429 (-0.952 to +0.000), 7 days |
| E_v52_calibrated_joint | final | 2100 | 140 | 0.06667 | 0.06828 | 0.3976 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 138 | 0.06571 | 0.06801 | 0.3338 | -0.095 (-0.476 to +0.238), 7 days |
| G_scenario_robust | final | 2100 | 115 | 0.05476 | 0.06507 | 0.3438 | -1.190 (-2.381 to -0.238), 7 days |
| A_v51_max_probability | all | 7800 | 486 | 0.06231 | 0.06627 | 0.3742 | -0.231 (-0.372 to -0.090), 26 days |
| B_v13_diversified_cap2 | all | 7800 | 470 | 0.06026 | 0.06222 | 0.0 | -0.436 (-0.872 to -0.013), 26 days |
| B3_diversified_cap3 | all | 7800 | 502 | 0.06436 | 0.06593 | 0.0 | -0.026 (-0.269 to +0.192), 26 days |
| C_balanced_marginal | all | 7800 | 512 | 0.06564 | 0.06616 | 0.4723 | +0.103 (-0.090 to +0.295), 26 days |
| D_uncertainty_adjusted | all | 7800 | 475 | 0.0609 | 0.06593 | 0.3615 | -0.372 (-0.679 to -0.077), 26 days |
| E_v52_calibrated_joint | all | 7800 | 504 | 0.06462 | 0.06631 | 0.3787 | +0.000 (+0.000 to +0.000), 26 days |
| F_bayesian_model_average | all | 7800 | 489 | 0.06269 | 0.06609 | 0.3446 | -0.192 (-0.474 to +0.064), 26 days |
| G_scenario_robust | all | 7800 | 482 | 0.06179 | 0.0632 | 0.3371 | -0.282 (-0.962 to +0.359), 26 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3362 | 233.6 / 237 (0.23) | 231.9 / 237 (0.35) |
| 1-1 | 3362 | 389.2 / 390 (0.04) | 383.8 / 390 (0.34) |
| draw | 3362 | 834.0 / 885 (2.05) | 823.9 / 885 (2.46) |
| under_1_5 | 3362 | 794.6 / 806 (0.47) | 786.8 / 806 (0.79) |
| under_2_5 | 3362 | 1593.7 / 1570 (-0.84) | 1584.4 / 1570 (-0.51) |
| four_plus | 3362 | 1049.5 / 1108 (2.22) | 1054.9 / 1108 (2.02) |
| both_score | 3362 | 1790.6 / 1808 (0.61) | 1789.9 / 1808 (0.63) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 904 | 0.0382 | 0.0383 | 0.0398 |
| 0.05-0.08 | 1474 | 0.064 | 0.0643 | 0.0685 |
| 0.08-0.11 | 706 | 0.0921 | 0.0933 | 0.085 |
| 0.11-0.15 | 210 | 0.1267 | 0.1281 | 0.1333 |
| 0.15-1.00 | 68 | 0.1661 | 0.1683 | 0.1765 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 12 of 26 days
* pool_dc: 25 of 26 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00200 (+0.00082 to +0.00331), 26 days | +0.00120 (-0.00069 to +0.00266), 7 days | +0.066 (-0.008 to +0.141), 26 days | 116 / 122 of 2677 | 0.00468 | yes |
| production_dc_pool | +0.00146 (+0.00062 to +0.00239), 26 days | +0.00107 (-0.00025 to +0.00225), 7 days | +0.028 (-0.047 to +0.102), 26 days | 116 / 120 of 2677 | 0.01448 | no |
| all_terms_forward_selection | +0.00031 (-0.00425 to +0.00442), 26 days | +0.00246 (-0.00155 to +0.00693), 7 days | +0.174 (+0.010 to +0.351), 26 days | 116 / 145 of 2677 | 0.2786 | no |
| conservative_forward_selection | -0.00097 (-0.00431 to +0.00175), 26 days | +0.00053 (-0.00268 to +0.00392), 7 days | +0.116 (-0.052 to +0.297), 26 days | 116 / 121 of 2677 | 0.91568 | no |
| low_goal_and_draw_fixed | -0.00091 (-0.00400 to +0.00226), 26 days | -0.00004 (-0.00316 to +0.00316), 7 days | -0.069 (-0.315 to +0.154), 26 days | 116 / 106 of 2677 | 0.91568 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

