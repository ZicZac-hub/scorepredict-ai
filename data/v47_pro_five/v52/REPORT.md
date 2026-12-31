# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-31T09:51:38.161147+00:00. Settled games: 4557 (2026-11-19 to 2026-12-30). Walk-forward test days: 2026-11-27 to 2026-12-30; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-31T09:51:38.161147+00:00 on 4557 games through 2026-12-30.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.382632, "w_goals": 0.304368}.
* Inner split gain: 0.001918 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 3395 | 2.94162 / 2.9397 | 0.93028 / 0.93026 | 0.2007 / 0.20067 | 420 / 417 | 1643 / 1645 | 1734 / 1731 |
| final | 627 | 2.8895 / 2.88565 | 0.92427 / 0.92409 | 0.20412 / 0.20414 | 90 / 89 | 324 / 327 | 319 / 320 |
| all | 4022 | 2.9335 / 2.93127 | 0.92934 / 0.92929 | 0.20123 / 0.20121 | 510 / 506 | 1967 / 1972 | 2053 / 2051 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00160 (+0.00011 to +0.00316), 27 days; big games only (280): +0.00489 (+0.00067 to +0.00986), 24 days
* final: +0.00272 (-0.00043 to +0.00574), 7 days; big games only (13): +0.00053 (-0.01827 to +0.02327), 4 days
* all: +0.00183 (+0.00046 to +0.00321), 34 days; big games only (293): +0.00427 (-0.00045 to +0.00956), 28 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 271530 | 18067 / 18061 | 18253.7 / 17793.4 | -0.056 (-0.331 to +0.115), 27 days |
| development, big games | 2677 | 122 / 122 | 160.9 / 158.4 | +0.049 (-0.066 to +0.227), 22 days |
| final, all leagues | 33583 | 2276 / 2342 | 2392.6 / 2313.4 | +0.285 (-0.086 to +0.658), 7 days |
| final, big games | 21 | 1 / 1 | 1.3 / 1.2 | +0.000 (+0.000 to +0.000), 3 days |
| all, all leagues | 305113 | 20343 / 20403 | 20646.3 / 20106.8 | +0.015 (-0.241 to +0.188), 34 days |
| all, big games | 2698 | 123 / 123 | 162.2 / 159.7 | +0.043 (-0.058 to +0.194), 25 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 8100 | 535 | 0.06605 | 0.06676 | 0.3781 | -0.025 (-0.235 to +0.284), 27 days |
| B_v13_diversified_cap2 | development | 8100 | 493 | 0.06086 | 0.06267 | 0.0 | -0.543 (-1.012 to -0.099), 27 days |
| B3_diversified_cap3 | development | 8100 | 531 | 0.06556 | 0.06642 | 0.0 | -0.074 (-0.321 to +0.160), 27 days |
| C_balanced_marginal | development | 8100 | 534 | 0.06593 | 0.06666 | 0.4772 | -0.037 (-0.222 to +0.136), 27 days |
| D_uncertainty_adjusted | development | 8100 | 513 | 0.06333 | 0.06644 | 0.367 | -0.296 (-0.580 to -0.049), 27 days |
| E_v52_calibrated_joint | development | 8100 | 537 | 0.0663 | 0.06681 | 0.3838 | +0.000 (+0.000 to +0.000), 27 days |
| F_bayesian_model_average | development | 8100 | 520 | 0.0642 | 0.06659 | 0.3514 | -0.210 (-0.469 to +0.037), 27 days |
| G_scenario_robust | development | 8100 | 546 | 0.06741 | 0.06371 | 0.3458 | +0.111 (-0.519 to +0.790), 27 days |
| A_v51_max_probability | final | 2100 | 186 | 0.08857 | 0.07519 | 0.3738 | -0.095 (-0.714 to +0.571), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 171 | 0.08143 | 0.07069 | 0.0 | -0.810 (-1.571 to -0.048), 7 days |
| B3_diversified_cap3 | final | 2100 | 192 | 0.09143 | 0.07491 | 0.0 | +0.190 (-0.476 to +0.905), 7 days |
| C_balanced_marginal | final | 2100 | 188 | 0.08952 | 0.07512 | 0.4776 | -0.000 (-0.333 to +0.333), 7 days |
| D_uncertainty_adjusted | final | 2100 | 182 | 0.08667 | 0.07494 | 0.3481 | -0.286 (-0.905 to +0.333), 7 days |
| E_v52_calibrated_joint | final | 2100 | 188 | 0.08952 | 0.07531 | 0.3762 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 189 | 0.09 | 0.075 | 0.3348 | +0.048 (-0.524 to +0.619), 7 days |
| G_scenario_robust | final | 2100 | 191 | 0.09095 | 0.07193 | 0.3129 | +0.143 (-1.095 to +1.429), 7 days |
| A_v51_max_probability | all | 10200 | 721 | 0.07069 | 0.06849 | 0.3773 | -0.039 (-0.265 to +0.245), 34 days |
| B_v13_diversified_cap2 | all | 10200 | 664 | 0.0651 | 0.06432 | 0.0 | -0.598 (-0.980 to -0.206), 34 days |
| B3_diversified_cap3 | all | 10200 | 723 | 0.07088 | 0.06817 | 0.0 | -0.020 (-0.255 to +0.216), 34 days |
| C_balanced_marginal | all | 10200 | 722 | 0.07078 | 0.0684 | 0.4773 | -0.029 (-0.186 to +0.118), 34 days |
| D_uncertainty_adjusted | all | 10200 | 695 | 0.06814 | 0.06819 | 0.3631 | -0.294 (-0.539 to -0.059), 34 days |
| E_v52_calibrated_joint | all | 10200 | 725 | 0.07108 | 0.06856 | 0.3823 | +0.000 (+0.000 to +0.000), 34 days |
| F_bayesian_model_average | all | 10200 | 709 | 0.06951 | 0.06832 | 0.3479 | -0.157 (-0.382 to +0.078), 34 days |
| G_scenario_robust | all | 10200 | 737 | 0.07225 | 0.0654 | 0.339 | +0.118 (-0.461 to +0.725), 34 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 4022 | 285.7 / 291 (0.33) | 283.5 / 291 (0.47) |
| 1-1 | 4022 | 466.4 / 471 (0.23) | 459.6 / 471 (0.57) |
| draw | 4022 | 1001.9 / 1057 (2.02) | 989.1 / 1057 (2.5) |
| under_1_5 | 4022 | 964.5 / 977 (0.47) | 953.3 / 977 (0.89) |
| under_2_5 | 4022 | 1923.5 / 1901 (-0.73) | 1910.6 / 1901 (-0.31) |
| four_plus | 4022 | 1241.8 / 1291 (1.72) | 1249.7 / 1291 (1.44) |
| both_score | 4022 | 2126.9 / 2135 (0.26) | 2126.6 / 2135 (0.27) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 1053 | 0.0383 | 0.0383 | 0.0418 |
| 0.05-0.08 | 1733 | 0.0639 | 0.0642 | 0.0652 |
| 0.08-0.11 | 834 | 0.0925 | 0.0938 | 0.0851 |
| 0.11-0.15 | 300 | 0.1277 | 0.1291 | 0.1467 |
| 0.15-1.00 | 102 | 0.1667 | 0.169 | 0.1863 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 20 of 34 days
* pool_dc: 33 of 34 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00183 (+0.00046 to +0.00321), 34 days | +0.00272 (-0.00043 to +0.00574), 7 days | +0.015 (-0.241 to +0.188), 34 days | 123 / 123 of 2698 | 0.00147 | yes |
| production_dc_pool | +0.00148 (+0.00060 to +0.00236), 34 days | +0.00240 (+0.00062 to +0.00407), 7 days | -0.040 (-0.268 to +0.100), 34 days | 123 / 121 of 2698 | 0.01215 | yes |
| all_terms_forward_selection | +0.00016 (-0.00378 to +0.00388), 34 days | +0.00034 (-0.00796 to +0.00777), 7 days | +0.069 (-0.226 to +0.306), 34 days | 123 / 146 of 2698 | 0.3038 | no |
| conservative_forward_selection | -0.00074 (-0.00400 to +0.00206), 34 days | -0.00110 (-0.01083 to +0.00516), 7 days | +0.088 (-0.086 to +0.296), 34 days | 123 / 123 of 2698 | 0.6962 | no |
| low_goal_and_draw_fixed | -0.00043 (-0.00289 to +0.00213), 34 days | +0.00004 (-0.00252 to +0.00260), 7 days | -0.060 (-0.269 to +0.149), 34 days | 123 / 107 of 2698 | 0.80424 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

