# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2027-01-01T21:28:22.084147+00:00. Settled games: 4651 (2026-11-19 to 2027-01-01). Walk-forward test days: 2026-11-27 to 2027-01-01; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2027-01-01T21:28:22.084147+00:00 on 4651 games through 2027-01-01.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.401827, "w_goals": 0.300017}.
* Inner split gain: 0.002028 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 3497 | 2.94014 / 2.93824 | 0.92992 / 0.92989 | 0.20087 / 0.20084 | 434 / 432 | 1696 / 1698 | 1792 / 1787 |
| final | 619 | 2.86885 / 2.86418 | 0.92411 / 0.92396 | 0.20081 / 0.20079 | 89 / 85 | 321 / 323 | 311 / 310 |
| all | 4116 | 2.92942 / 2.9271 | 0.92904 / 0.929 | 0.20086 / 0.20083 | 523 / 517 | 2017 / 2021 | 2103 / 2097 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00146 (+0.00002 to +0.00293), 29 days; big games only (280): +0.00398 (+0.00014 to +0.00816), 24 days
* final: +0.00381 (+0.00044 to +0.00707), 7 days; big games only (20): +0.01817 (-0.00826 to +0.05462), 5 days
* all: +0.00192 (+0.00055 to +0.00332), 36 days; big games only (300): +0.00643 (+0.00072 to +0.01384), 29 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 273696 | 18291 / 18339 | 18438.3 / 17970.1 | +0.023 (-0.269 to +0.236), 29 days |
| development, big games | 2677 | 124 / 122 | 161.3 / 158.6 | +0.034 (-0.085 to +0.227), 22 days |
| final, all leagues | 33358 | 2226 / 2265 | 2354.6 / 2273.8 | -0.015 (-0.225 to +0.148), 7 days |
| final, big games | 42 | 1 / 1 | 2.7 / 2.5 | +0.000 (+0.000 to +0.000), 4 days |
| all, all leagues | 307054 | 20517 / 20604 | 20792.9 / 20243.9 | +0.016 (-0.224 to +0.194), 36 days |
| all, big games | 2719 | 125 / 123 | 164.0 / 161.1 | +0.029 (-0.072 to +0.192), 26 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 8700 | 614 | 0.07057 | 0.06785 | 0.3711 | -0.046 (-0.299 to +0.253), 29 days |
| B_v13_diversified_cap2 | development | 8700 | 565 | 0.06494 | 0.06372 | 0.0 | -0.609 (-1.034 to -0.195), 29 days |
| B3_diversified_cap3 | development | 8700 | 609 | 0.07 | 0.06751 | 0.0 | -0.103 (-0.356 to +0.126), 29 days |
| C_balanced_marginal | development | 8700 | 614 | 0.07057 | 0.06774 | 0.4749 | -0.046 (-0.218 to +0.103), 29 days |
| D_uncertainty_adjusted | development | 8700 | 597 | 0.06862 | 0.06754 | 0.3614 | -0.241 (-0.529 to +0.011), 29 days |
| E_v52_calibrated_joint | development | 8700 | 618 | 0.07103 | 0.0679 | 0.3809 | +0.000 (+0.000 to +0.000), 29 days |
| F_bayesian_model_average | development | 8700 | 601 | 0.06908 | 0.06768 | 0.3434 | -0.195 (-0.460 to +0.046), 29 days |
| G_scenario_robust | development | 8700 | 622 | 0.07149 | 0.06476 | 0.3472 | +0.046 (-0.667 to +0.759), 29 days |
| A_v51_max_probability | final | 2100 | 162 | 0.07714 | 0.07126 | 0.3652 | +0.190 (-0.286 to +0.714), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 144 | 0.06857 | 0.06696 | 0.0 | -0.667 (-1.286 to -0.000), 7 days |
| B3_diversified_cap3 | final | 2100 | 163 | 0.07762 | 0.07098 | 0.0 | +0.238 (-0.429 to +0.905), 7 days |
| C_balanced_marginal | final | 2100 | 157 | 0.07476 | 0.07119 | 0.4805 | -0.048 (-0.429 to +0.333), 7 days |
| D_uncertainty_adjusted | final | 2100 | 160 | 0.07619 | 0.07098 | 0.3757 | +0.095 (-0.381 to +0.524), 7 days |
| E_v52_calibrated_joint | final | 2100 | 158 | 0.07524 | 0.07137 | 0.3848 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 161 | 0.07667 | 0.0711 | 0.3648 | +0.143 (-0.286 to +0.571), 7 days |
| G_scenario_robust | final | 2100 | 180 | 0.08571 | 0.0682 | 0.3238 | +1.048 (-0.286 to +2.667), 7 days |
| A_v51_max_probability | all | 10800 | 776 | 0.07185 | 0.06851 | 0.37 | -0.000 (-0.241 to +0.269), 36 days |
| B_v13_diversified_cap2 | all | 10800 | 709 | 0.06565 | 0.06435 | 0.0 | -0.620 (-0.972 to -0.269), 36 days |
| B3_diversified_cap3 | all | 10800 | 772 | 0.07148 | 0.06819 | 0.0 | -0.037 (-0.278 to +0.204), 36 days |
| C_balanced_marginal | all | 10800 | 771 | 0.07139 | 0.06842 | 0.476 | -0.046 (-0.204 to +0.093), 36 days |
| D_uncertainty_adjusted | all | 10800 | 757 | 0.07009 | 0.06821 | 0.3642 | -0.176 (-0.417 to +0.065), 36 days |
| E_v52_calibrated_joint | all | 10800 | 776 | 0.07185 | 0.06858 | 0.3817 | +0.000 (+0.000 to +0.000), 36 days |
| F_bayesian_model_average | all | 10800 | 762 | 0.07056 | 0.06834 | 0.3476 | -0.130 (-0.352 to +0.093), 36 days |
| G_scenario_robust | all | 10800 | 802 | 0.07426 | 0.06543 | 0.3427 | +0.241 (-0.407 to +0.898), 36 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 4116 | 292.4 / 297 (0.28) | 290.3 / 297 (0.41) |
| 1-1 | 4116 | 477.2 / 488 (0.53) | 470.4 / 488 (0.87) |
| draw | 4116 | 1025.0 / 1087 (2.25) | 1012.3 / 1087 (2.72) |
| under_1_5 | 4116 | 987.6 / 1001 (0.5) | 976.2 / 1001 (0.92) |
| under_2_5 | 4116 | 1969.1 / 1951 (-0.58) | 1956.1 / 1951 (-0.16) |
| four_plus | 4116 | 1270.2 / 1317 (1.61) | 1278.2 / 1317 (1.34) |
| both_score | 4116 | 2175.3 / 2188 (0.4) | 2175.2 / 2188 (0.41) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 1068 | 0.0382 | 0.0382 | 0.0421 |
| 0.05-0.08 | 1781 | 0.0638 | 0.0641 | 0.0657 |
| 0.08-0.11 | 849 | 0.0925 | 0.0937 | 0.0836 |
| 0.11-0.15 | 314 | 0.1273 | 0.1286 | 0.1433 |
| 0.15-1.00 | 104 | 0.1662 | 0.1684 | 0.1827 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 22 of 36 days
* pool_dc: 35 of 36 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00192 (+0.00055 to +0.00332), 36 days | +0.00381 (+0.00044 to +0.00707), 7 days | +0.016 (-0.224 to +0.194), 36 days | 125 / 123 of 2719 | 0.01441 | no |
| production_dc_pool | +0.00165 (+0.00072 to +0.00263), 36 days | +0.00375 (+0.00144 to +0.00592), 7 days | -0.029 (-0.246 to +0.121), 36 days | 125 / 121 of 2719 | 0.03262 | no |
| all_terms_forward_selection | +0.00067 (-0.00324 to +0.00423), 36 days | +0.00506 (+0.00114 to +0.00930), 7 days | +0.086 (-0.199 to +0.324), 36 days | 125 / 145 of 2719 | 0.20252 | no |
| conservative_forward_selection | -0.00030 (-0.00335 to +0.00236), 36 days | +0.00449 (+0.00204 to +0.00696), 7 days | +0.077 (-0.066 to +0.226), 36 days | 125 / 127 of 2719 | 0.43397 | no |
| low_goal_and_draw_fixed | -0.00009 (-0.00249 to +0.00232), 36 days | +0.00140 (-0.00184 to +0.00434), 7 days | -0.063 (-0.259 to +0.134), 36 days | 125 / 109 of 2719 | 0.69114 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

