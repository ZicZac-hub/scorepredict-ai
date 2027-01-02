# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2027-01-02T09:34:52.357544+00:00. Settled games: 4652 (2026-11-19 to 2027-01-01). Walk-forward test days: 2026-11-27 to 2027-01-01; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2027-01-02T09:34:52.357544+00:00 on 4652 games through 2027-01-01.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.398897, "w_goals": 0.296723}.
* Inner split gain: 0.002005 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 3497 | 2.9401 / 2.93822 | 0.92991 / 0.92989 | 0.20085 / 0.20083 | 434 / 432 | 1698 / 1698 | 1792 / 1787 |
| final | 620 | 2.86836 / 2.86379 | 0.92411 / 0.92396 | 0.20075 / 0.20056 | 90 / 86 | 321 / 324 | 311 / 311 |
| all | 4117 | 2.9293 / 2.92701 | 0.92904 / 0.929 | 0.20084 / 0.20079 | 524 / 518 | 2019 / 2022 | 2103 / 2098 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00143 (+0.00007 to +0.00284), 29 days; big games only (280): +0.00423 (+0.00067 to +0.00833), 24 days
* final: +0.00351 (-0.00014 to +0.00724), 7 days; big games only (20): +0.00834 (-0.01093 to +0.02922), 5 days
* all: +0.00184 (+0.00048 to +0.00324), 36 days; big games only (300): +0.00494 (+0.00049 to +0.01003), 29 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 273696 | 18314 / 18338 | 18435.5 / 17969.6 | +0.004 (-0.284 to +0.211), 29 days |
| development, big games | 2677 | 124 / 122 | 161.2 / 158.6 | +0.034 (-0.085 to +0.227), 22 days |
| final, all leagues | 33358 | 2248 / 2267 | 2356.3 / 2275.3 | -0.102 (-0.319 to +0.091), 7 days |
| final, big games | 42 | 1 / 1 | 2.7 / 2.5 | +0.000 (+0.000 to +0.000), 4 days |
| all, all leagues | 307054 | 20562 / 20605 | 20791.8 / 20244.9 | -0.017 (-0.255 to +0.162), 36 days |
| all, big games | 2719 | 125 / 123 | 163.9 / 161.1 | +0.029 (-0.072 to +0.192), 26 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 8700 | 615 | 0.07069 | 0.06784 | 0.3706 | -0.034 (-0.287 to +0.264), 29 days |
| B_v13_diversified_cap2 | development | 8700 | 565 | 0.06494 | 0.06372 | 0.0 | -0.609 (-1.034 to -0.195), 29 days |
| B3_diversified_cap3 | development | 8700 | 611 | 0.07023 | 0.06751 | 0.0 | -0.080 (-0.322 to +0.138), 29 days |
| C_balanced_marginal | development | 8700 | 614 | 0.07057 | 0.06774 | 0.4752 | -0.046 (-0.218 to +0.103), 29 days |
| D_uncertainty_adjusted | development | 8700 | 595 | 0.06839 | 0.06754 | 0.3608 | -0.264 (-0.552 to -0.011), 29 days |
| E_v52_calibrated_joint | development | 8700 | 618 | 0.07103 | 0.0679 | 0.3814 | +0.000 (+0.000 to +0.000), 29 days |
| F_bayesian_model_average | development | 8700 | 601 | 0.06908 | 0.06767 | 0.342 | -0.195 (-0.460 to +0.046), 29 days |
| G_scenario_robust | development | 8700 | 621 | 0.07138 | 0.06476 | 0.3469 | +0.034 (-0.667 to +0.747), 29 days |
| A_v51_max_probability | final | 2100 | 163 | 0.07762 | 0.07137 | 0.3643 | +0.238 (-0.238 to +0.905), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 143 | 0.0681 | 0.06706 | 0.0 | -0.714 (-1.333 to -0.095), 7 days |
| B3_diversified_cap3 | final | 2100 | 163 | 0.07762 | 0.07109 | 0.0 | +0.238 (-0.381 to +0.857), 7 days |
| C_balanced_marginal | final | 2100 | 159 | 0.07571 | 0.07131 | 0.4781 | +0.048 (-0.429 to +0.571), 7 days |
| D_uncertainty_adjusted | final | 2100 | 160 | 0.07619 | 0.07109 | 0.3724 | +0.095 (-0.524 to +0.667), 7 days |
| E_v52_calibrated_joint | final | 2100 | 158 | 0.07524 | 0.07148 | 0.3805 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 165 | 0.07857 | 0.0712 | 0.3581 | +0.333 (-0.143 to +0.762), 7 days |
| G_scenario_robust | final | 2100 | 183 | 0.08714 | 0.06831 | 0.3233 | +1.190 (-0.238 to +2.810), 7 days |
| A_v51_max_probability | all | 10800 | 778 | 0.07204 | 0.06853 | 0.3694 | +0.019 (-0.222 to +0.296), 36 days |
| B_v13_diversified_cap2 | all | 10800 | 708 | 0.06556 | 0.06436 | 0.0 | -0.630 (-0.981 to -0.278), 36 days |
| B3_diversified_cap3 | all | 10800 | 774 | 0.07167 | 0.06821 | 0.0 | -0.019 (-0.241 to +0.204), 36 days |
| C_balanced_marginal | all | 10800 | 773 | 0.07157 | 0.06844 | 0.4757 | -0.028 (-0.194 to +0.130), 36 days |
| D_uncertainty_adjusted | all | 10800 | 755 | 0.06991 | 0.06823 | 0.3631 | -0.194 (-0.463 to +0.056), 36 days |
| E_v52_calibrated_joint | all | 10800 | 776 | 0.07185 | 0.0686 | 0.3812 | +0.000 (+0.000 to +0.000), 36 days |
| F_bayesian_model_average | all | 10800 | 766 | 0.07093 | 0.06836 | 0.3451 | -0.093 (-0.324 to +0.130), 36 days |
| G_scenario_robust | all | 10800 | 804 | 0.07444 | 0.06545 | 0.3423 | +0.259 (-0.389 to +0.917), 36 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 4117 | 292.3 / 297 (0.29) | 290.3 / 297 (0.41) |
| 1-1 | 4117 | 477.2 / 488 (0.53) | 470.4 / 488 (0.86) |
| draw | 4117 | 1024.9 / 1087 (2.25) | 1012.3 / 1087 (2.72) |
| under_1_5 | 4117 | 987.4 / 1001 (0.51) | 976.2 / 1001 (0.92) |
| under_2_5 | 4117 | 1968.9 / 1951 (-0.57) | 1956.2 / 1951 (-0.17) |
| four_plus | 4117 | 1271.1 / 1318 (1.62) | 1278.8 / 1318 (1.35) |
| both_score | 4117 | 2175.8 / 2188 (0.38) | 2175.6 / 2188 (0.39) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 1071 | 0.0382 | 0.0382 | 0.042 |
| 0.05-0.08 | 1780 | 0.0638 | 0.064 | 0.0657 |
| 0.08-0.11 | 845 | 0.0925 | 0.0936 | 0.0828 |
| 0.11-0.15 | 318 | 0.1273 | 0.1286 | 0.1447 |
| 0.15-1.00 | 103 | 0.1664 | 0.1686 | 0.1845 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 22 of 36 days
* pool_dc: 35 of 36 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00184 (+0.00048 to +0.00324), 36 days | +0.00351 (-0.00014 to +0.00724), 7 days | -0.017 (-0.255 to +0.162), 36 days | 125 / 123 of 2719 | 0.00567 | yes |
| production_dc_pool | +0.00160 (+0.00067 to +0.00256), 36 days | +0.00356 (+0.00112 to +0.00605), 7 days | -0.055 (-0.269 to +0.097), 36 days | 125 / 122 of 2719 | 0.03262 | no |
| all_terms_forward_selection | +0.00061 (-0.00324 to +0.00414), 36 days | +0.00488 (+0.00034 to +0.00984), 7 days | +0.020 (-0.257 to +0.248), 36 days | 125 / 145 of 2719 | 0.20252 | no |
| conservative_forward_selection | -0.00043 (-0.00347 to +0.00223), 36 days | +0.00445 (+0.00178 to +0.00716), 7 days | +0.019 (-0.123 to +0.170), 36 days | 125 / 126 of 2719 | 0.43397 | no |
| low_goal_and_draw_fixed | -0.00010 (-0.00249 to +0.00232), 36 days | +0.00136 (-0.00181 to +0.00426), 7 days | -0.088 (-0.281 to +0.108), 36 days | 125 / 110 of 2719 | 0.69114 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

