# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-25T00:42:55.593227+00:00. Settled games: 3981 (2026-11-19 to 2026-12-24). Walk-forward test days: 2026-11-27 to 2026-12-24; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-25T00:42:55.593227+00:00 on 3981 games through 2026-12-24.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.338831, "w_goals": 0.258789}.
* Inner split gain: 0.001464 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2481 | 2.93915 / 2.93723 | 0.93023 / 0.93022 | 0.19896 / 0.19895 | 311 / 313 | 1202 / 1205 | 1283 / 1283 |
| final | 966 | 2.95299 / 2.95156 | 0.92967 / 0.92962 | 0.20673 / 0.20665 | 115 / 114 | 469 / 467 | 482 / 478 |
| all | 3447 | 2.94303 / 2.94125 | 0.93007 / 0.93005 | 0.20113 / 0.20111 | 426 / 427 | 1671 / 1672 | 1765 / 1761 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00181 (+0.00043 to +0.00330), 21 days; big games only (223): +0.00218 (+0.00045 to +0.00417), 19 days
* final: -0.00034 (-0.00376 to +0.00229), 7 days; big games only (57): +0.00828 (-0.00569 to +0.02533), 5 days
* all: +0.00128 (-0.00009 to +0.00270), 28 days; big games only (280): +0.00345 (+0.00022 to +0.00751), 24 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 192908 | 13813 / 13825 | 12874.8 / 12683.7 | +0.061 (+0.000 to +0.126), 21 days |
| development, big games | 2261 | 107 / 106 | 135.4 / 134.0 | +0.004 (-0.079 to +0.106), 17 days |
| final, all leagues | 79845 | 4362 / 4376 | 5481.5 / 5228.9 | -0.098 (-0.948 to +0.502), 7 days |
| final, big games | 416 | 14 / 16 | 25.1 / 24.2 | +0.333 (+0.000 to +1.000), 5 days |
| all, all leagues | 272753 | 18175 / 18201 | 18356.3 / 17912.6 | +0.021 (-0.205 to +0.190), 28 days |
| all, big games | 2677 | 121 / 122 | 160.5 / 158.3 | +0.079 (-0.047 to +0.267), 22 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 6300 | 406 | 0.06444 | 0.06616 | 0.3614 | -0.143 (-0.270 to -0.016), 21 days |
| B_v13_diversified_cap2 | development | 6300 | 394 | 0.06254 | 0.06217 | 0.0 | -0.333 (-0.794 to +0.095), 21 days |
| B3_diversified_cap3 | development | 6300 | 414 | 0.06571 | 0.06582 | 0.0 | -0.016 (-0.317 to +0.286), 21 days |
| C_balanced_marginal | development | 6300 | 419 | 0.06651 | 0.06603 | 0.4679 | +0.063 (-0.159 to +0.286), 21 days |
| D_uncertainty_adjusted | development | 6300 | 397 | 0.06302 | 0.06579 | 0.3635 | -0.286 (-0.619 to +0.016), 21 days |
| E_v52_calibrated_joint | development | 6300 | 415 | 0.06587 | 0.06619 | 0.3721 | +0.000 (+0.000 to +0.000), 21 days |
| F_bayesian_model_average | development | 6300 | 401 | 0.06365 | 0.06598 | 0.3502 | -0.222 (-0.524 to +0.063), 21 days |
| G_scenario_robust | development | 6300 | 409 | 0.06492 | 0.06308 | 0.3344 | -0.095 (-0.889 to +0.698), 21 days |
| A_v51_max_probability | final | 2100 | 152 | 0.07238 | 0.07109 | 0.3967 | +0.095 (-0.571 to +1.000), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 135 | 0.06429 | 0.06674 | 0.0 | -0.714 (-1.571 to +0.286), 7 days |
| B3_diversified_cap3 | final | 2100 | 153 | 0.07286 | 0.07079 | 0.0 | +0.143 (-0.190 to +0.571), 7 days |
| C_balanced_marginal | final | 2100 | 160 | 0.07619 | 0.07103 | 0.4795 | +0.476 (+0.190 to +0.714), 7 days |
| D_uncertainty_adjusted | final | 2100 | 146 | 0.06952 | 0.07092 | 0.341 | -0.190 (-0.619 to +0.286), 7 days |
| E_v52_calibrated_joint | final | 2100 | 150 | 0.07143 | 0.0712 | 0.3814 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 153 | 0.07286 | 0.07092 | 0.3195 | +0.143 (-0.143 to +0.476), 7 days |
| G_scenario_robust | final | 2100 | 152 | 0.07238 | 0.06795 | 0.3724 | +0.095 (-1.095 to +1.571), 7 days |
| A_v51_max_probability | all | 8400 | 558 | 0.06643 | 0.06739 | 0.3702 | -0.083 (-0.274 to +0.179), 28 days |
| B_v13_diversified_cap2 | all | 8400 | 529 | 0.06298 | 0.06331 | 0.0 | -0.429 (-0.845 to -0.012), 28 days |
| B3_diversified_cap3 | all | 8400 | 567 | 0.0675 | 0.06706 | 0.0 | +0.024 (-0.226 to +0.250), 28 days |
| C_balanced_marginal | all | 8400 | 579 | 0.06893 | 0.06728 | 0.4708 | +0.167 (-0.024 to +0.357), 28 days |
| D_uncertainty_adjusted | all | 8400 | 543 | 0.06464 | 0.06707 | 0.3579 | -0.262 (-0.536 to -0.012), 28 days |
| E_v52_calibrated_joint | all | 8400 | 565 | 0.06726 | 0.06744 | 0.3744 | +0.000 (+0.000 to +0.000), 28 days |
| F_bayesian_model_average | all | 8400 | 554 | 0.06595 | 0.06722 | 0.3425 | -0.131 (-0.393 to +0.107), 28 days |
| G_scenario_robust | all | 8400 | 561 | 0.06679 | 0.0643 | 0.3439 | -0.048 (-0.714 to +0.643), 28 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3447 | 241.5 / 244 (0.17) | 239.7 / 244 (0.29) |
| 1-1 | 3447 | 399.5 / 402 (0.13) | 394.0 / 402 (0.43) |
| draw | 3447 | 856.7 / 909 (2.07) | 846.2 / 909 (2.5) |
| under_1_5 | 3447 | 818.4 / 835 (0.67) | 810.9 / 835 (0.98) |
| under_2_5 | 3447 | 1638.6 / 1620 (-0.65) | 1629.7 / 1620 (-0.34) |
| four_plus | 3447 | 1072.7 / 1133 (2.27) | 1077.4 / 1133 (2.09) |
| both_score | 3447 | 1831.4 / 1845 (0.47) | 1830.3 / 1845 (0.51) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 914 | 0.0382 | 0.0382 | 0.0416 |
| 0.05-0.08 | 1497 | 0.064 | 0.0642 | 0.0681 |
| 0.08-0.11 | 736 | 0.0923 | 0.0935 | 0.0829 |
| 0.11-0.15 | 225 | 0.1275 | 0.129 | 0.1378 |
| 0.15-1.00 | 75 | 0.166 | 0.1683 | 0.16 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 14 of 28 days
* pool_dc: 27 of 28 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00128 (-0.00009 to +0.00270), 28 days | -0.00034 (-0.00376 to +0.00229), 7 days | +0.021 (-0.205 to +0.190), 28 days | 121 / 122 of 2677 | 0.04358 | no |
| production_dc_pool | +0.00103 (+0.00010 to +0.00199), 28 days | +0.00008 (-0.00210 to +0.00193), 7 days | -0.024 (-0.305 to +0.179), 28 days | 121 / 120 of 2677 | 0.09247 | no |
| all_terms_forward_selection | -0.00130 (-0.00591 to +0.00290), 28 days | -0.00150 (-0.01112 to +0.00636), 7 days | +0.068 (-0.289 to +0.347), 28 days | 121 / 143 of 2677 | 0.42528 | no |
| conservative_forward_selection | -0.00186 (-0.00568 to +0.00143), 28 days | -0.00248 (-0.01284 to +0.00471), 7 days | +0.104 (-0.108 to +0.350), 28 days | 121 / 121 of 2677 | 0.90753 | no |
| low_goal_and_draw_fixed | -0.00042 (-0.00337 to +0.00265), 28 days | +0.00250 (-0.00109 to +0.00557), 7 days | -0.015 (-0.269 to +0.220), 28 days | 121 / 110 of 2677 | 0.82754 | no |

## 8. Reading

The V52 layer lowers the log loss on average on unseen days, but the 95% range includes zero. Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

