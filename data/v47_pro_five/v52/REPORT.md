# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-28T23:58:11.063611+00:00. Settled games: 4376 (2026-11-19 to 2026-12-28). Walk-forward test days: 2026-11-27 to 2026-12-28; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-28T23:58:11.063611+00:00 on 4376 games through 2026-12-28.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.359938, "w_goals": 0.290925}.
* Inner split gain: 0.001627 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 3316 | 2.9417 / 2.93967 | 0.93041 / 0.93037 | 0.20067 / 0.20063 | 410 / 409 | 1603 / 1605 | 1696 / 1694 |
| final | 526 | 2.86361 / 2.86146 | 0.92193 / 0.92188 | 0.19695 / 0.19688 | 73 / 75 | 276 / 280 | 274 / 274 |
| all | 3842 | 2.93101 / 2.92897 | 0.92925 / 0.92921 | 0.20016 / 0.20012 | 483 / 484 | 1879 / 1885 | 1970 / 1968 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00195 (+0.00071 to +0.00340), 25 days; big games only (278): +0.00506 (+0.00061 to +0.01032), 23 days
* final: +0.00028 (-0.00420 to +0.00396), 7 days; big games only (12): -0.00759 (-0.01828 to +0.00081), 4 days
* all: +0.00159 (+0.00021 to +0.00301), 32 days; big games only (290): +0.00319 (-0.00119 to +0.00821), 27 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 270266 | 17947 / 17959 | 18160.9 / 17702.7 | +0.070 (+0.009 to +0.134), 25 days |
| development, big games | 2676 | 122 / 122 | 160.9 / 158.4 | +0.051 (-0.064 to +0.231), 21 days |
| final, all leagues | 27440 | 1867 / 1917 | 1942.7 / 1880.7 | -0.167 (-1.336 to +0.676), 7 days |
| final, big games | 19 | 1 / 1 | 1.1 / 1.1 | +0.000 (+0.000 to +0.000), 3 days |
| all, all leagues | 297706 | 19814 / 19876 | 20103.7 / 19583.4 | +0.018 (-0.242 to +0.207), 32 days |
| all, big games | 2695 | 123 / 123 | 162.0 / 159.5 | +0.045 (-0.056 to +0.202), 24 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 7500 | 484 | 0.06453 | 0.06631 | 0.378 | -0.147 (-0.267 to -0.027), 25 days |
| B_v13_diversified_cap2 | development | 7500 | 455 | 0.06067 | 0.06222 | 0.0 | -0.533 (-1.027 to -0.040), 25 days |
| B3_diversified_cap3 | development | 7500 | 489 | 0.0652 | 0.06596 | 0.0 | -0.080 (-0.333 to +0.173), 25 days |
| C_balanced_marginal | development | 7500 | 489 | 0.0652 | 0.06621 | 0.4769 | -0.080 (-0.267 to +0.093), 25 days |
| D_uncertainty_adjusted | development | 7500 | 471 | 0.0628 | 0.06598 | 0.3731 | -0.320 (-0.613 to -0.053), 25 days |
| E_v52_calibrated_joint | development | 7500 | 495 | 0.066 | 0.06635 | 0.3855 | +0.000 (+0.000 to +0.000), 25 days |
| F_bayesian_model_average | development | 7500 | 474 | 0.0632 | 0.06614 | 0.3556 | -0.280 (-0.533 to -0.040), 25 days |
| G_scenario_robust | development | 7500 | 490 | 0.06533 | 0.06328 | 0.3389 | -0.067 (-0.707 to +0.547), 25 days |
| A_v51_max_probability | final | 2100 | 197 | 0.09381 | 0.07635 | 0.3714 | +0.238 (-0.667 to +1.429), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 176 | 0.08381 | 0.07192 | 0.0 | -0.762 (-1.524 to +0.048), 7 days |
| B3_diversified_cap3 | final | 2100 | 195 | 0.09286 | 0.0761 | 0.0 | +0.143 (-0.381 to +0.857), 7 days |
| C_balanced_marginal | final | 2100 | 194 | 0.09238 | 0.07629 | 0.4762 | +0.095 (-0.286 to +0.476), 7 days |
| D_uncertainty_adjusted | final | 2100 | 184 | 0.08762 | 0.07615 | 0.3271 | -0.381 (-0.905 to +0.190), 7 days |
| E_v52_calibrated_joint | final | 2100 | 192 | 0.09143 | 0.07649 | 0.3729 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 194 | 0.09238 | 0.07618 | 0.3205 | +0.095 (-0.476 to +0.667), 7 days |
| G_scenario_robust | final | 2100 | 204 | 0.09714 | 0.07304 | 0.341 | +0.571 (-1.000 to +2.333), 7 days |
| A_v51_max_probability | all | 9600 | 681 | 0.07094 | 0.06851 | 0.3766 | -0.062 (-0.281 to +0.208), 32 days |
| B_v13_diversified_cap2 | all | 9600 | 631 | 0.06573 | 0.06434 | 0.0 | -0.583 (-0.990 to -0.167), 32 days |
| B3_diversified_cap3 | all | 9600 | 684 | 0.07125 | 0.06818 | 0.0 | -0.031 (-0.260 to +0.219), 32 days |
| C_balanced_marginal | all | 9600 | 683 | 0.07115 | 0.06841 | 0.4768 | -0.042 (-0.219 to +0.115), 32 days |
| D_uncertainty_adjusted | all | 9600 | 655 | 0.06823 | 0.06821 | 0.363 | -0.333 (-0.594 to -0.094), 32 days |
| E_v52_calibrated_joint | all | 9600 | 687 | 0.07156 | 0.06857 | 0.3827 | +0.000 (+0.000 to +0.000), 32 days |
| F_bayesian_model_average | all | 9600 | 668 | 0.06958 | 0.06834 | 0.3479 | -0.198 (-0.438 to +0.031), 32 days |
| G_scenario_robust | all | 9600 | 694 | 0.07229 | 0.06541 | 0.3394 | +0.073 (-0.531 to +0.719), 32 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3842 | 271.9 / 276 (0.26) | 269.8 / 276 (0.4) |
| 1-1 | 3842 | 445.4 / 451 (0.28) | 438.9 / 451 (0.62) |
| draw | 3842 | 956.4 / 1013 (2.13) | 944.1 / 1013 (2.6) |
| under_1_5 | 3842 | 918.4 / 928 (0.37) | 908.2 / 928 (0.76) |
| under_2_5 | 3842 | 1833.7 / 1814 (-0.65) | 1821.8 / 1814 (-0.26) |
| four_plus | 3842 | 1189.8 / 1240 (1.79) | 1196.8 / 1240 (1.54) |
| both_score | 3842 | 2034.1 / 2046 (0.39) | 2033.6 / 2046 (0.41) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 1013 | 0.0383 | 0.0383 | 0.0424 |
| 0.05-0.08 | 1662 | 0.0639 | 0.0642 | 0.065 |
| 0.08-0.11 | 791 | 0.0925 | 0.0938 | 0.0834 |
| 0.11-0.15 | 284 | 0.1276 | 0.1291 | 0.1408 |
| 0.15-1.00 | 92 | 0.167 | 0.1693 | 0.2065 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 18 of 32 days
* pool_dc: 31 of 32 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00159 (+0.00021 to +0.00301), 32 days | +0.00028 (-0.00420 to +0.00396), 7 days | +0.018 (-0.242 to +0.207), 32 days | 123 / 123 of 2695 | 0.0035 | yes |
| production_dc_pool | +0.00127 (+0.00040 to +0.00219), 32 days | +0.00054 (-0.00193 to +0.00251), 7 days | -0.039 (-0.273 to +0.111), 32 days | 123 / 121 of 2695 | 0.02505 | no |
| all_terms_forward_selection | -0.00025 (-0.00424 to +0.00359), 32 days | -0.00001 (-0.00835 to +0.00734), 7 days | +0.057 (-0.260 to +0.306), 32 days | 123 / 146 of 2695 | 0.29831 | no |
| conservative_forward_selection | -0.00109 (-0.00442 to +0.00174), 32 days | -0.00048 (-0.01051 to +0.00586), 7 days | +0.075 (-0.111 to +0.288), 32 days | 123 / 123 of 2695 | 0.81146 | no |
| low_goal_and_draw_fixed | -0.00043 (-0.00295 to +0.00229), 32 days | +0.00210 (-0.00108 to +0.00496), 7 days | -0.071 (-0.305 to +0.144), 32 days | 123 / 110 of 2695 | 0.81146 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

