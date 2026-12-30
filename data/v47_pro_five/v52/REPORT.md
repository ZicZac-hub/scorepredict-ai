# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-30T09:52:13.887103+00:00. Settled games: 4455 (2026-11-19 to 2026-12-29). Walk-forward test days: 2026-11-27 to 2026-12-29; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-30T09:52:13.887103+00:00 on 4455 games through 2026-12-29.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.368328, "w_goals": 0.272713}.
* Inner split gain: 0.00167 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 3359 | 2.94389 / 2.94188 | 0.93051 / 0.93048 | 0.20064 / 0.20061 | 415 / 412 | 1621 / 1623 | 1720 / 1718 |
| final | 562 | 2.85423 / 2.85237 | 0.92189 / 0.92186 | 0.20322 / 0.20335 | 76 / 77 | 299 / 303 | 285 / 286 |
| all | 3921 | 2.93104 / 2.92905 | 0.92928 / 0.92924 | 0.20101 / 0.201 | 491 / 489 | 1920 / 1926 | 2005 / 2004 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00190 (+0.00066 to +0.00328), 26 days; big games only (280): +0.00511 (+0.00107 to +0.00998), 24 days
* final: -0.00018 (-0.00418 to +0.00346), 7 days; big games only (10): -0.00972 (-0.02464 to +0.00044), 3 days
* all: +0.00146 (+0.00014 to +0.00284), 33 days; big games only (290): +0.00347 (-0.00079 to +0.00836), 27 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 270969 | 18008 / 18024 | 18208.1 / 17752.5 | +0.057 (+0.001 to +0.115), 26 days |
| development, big games | 2677 | 122 / 122 | 160.9 / 158.4 | +0.049 (-0.066 to +0.227), 22 days |
| final, all leagues | 29293 | 1929 / 1977 | 2057.9 / 1991.8 | -0.228 (-1.348 to +0.620), 7 days |
| final, big games | 18 | 1 / 1 | 1.1 / 1.1 | +0.000 (+0.000 to +0.000), 2 days |
| all, all leagues | 300262 | 19937 / 20001 | 20266.0 / 19744.2 | -0.003 (-0.263 to +0.177), 33 days |
| all, big games | 2695 | 123 / 123 | 162.0 / 159.5 | +0.045 (-0.056 to +0.202), 24 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 7800 | 493 | 0.06321 | 0.06628 | 0.3714 | -0.192 (-0.346 to -0.051), 26 days |
| B_v13_diversified_cap2 | development | 7800 | 473 | 0.06064 | 0.06223 | 0.0 | -0.449 (-0.846 to -0.064), 26 days |
| B3_diversified_cap3 | development | 7800 | 504 | 0.06462 | 0.06594 | 0.0 | -0.051 (-0.308 to +0.179), 26 days |
| C_balanced_marginal | development | 7800 | 508 | 0.06513 | 0.06617 | 0.4733 | -0.000 (-0.205 to +0.205), 26 days |
| D_uncertainty_adjusted | development | 7800 | 486 | 0.06231 | 0.06595 | 0.3637 | -0.282 (-0.577 to -0.026), 26 days |
| E_v52_calibrated_joint | development | 7800 | 508 | 0.06513 | 0.06632 | 0.3776 | +0.000 (+0.000 to +0.000), 26 days |
| F_bayesian_model_average | development | 7800 | 490 | 0.06282 | 0.06611 | 0.3454 | -0.231 (-0.487 to -0.000), 26 days |
| G_scenario_robust | development | 7800 | 495 | 0.06346 | 0.06324 | 0.3363 | -0.167 (-0.859 to +0.474), 26 days |
| A_v51_max_probability | final | 2100 | 195 | 0.09286 | 0.07554 | 0.3905 | +0.143 (-0.762 to +1.333), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 172 | 0.0819 | 0.07099 | 0.0 | -0.952 (-1.714 to -0.143), 7 days |
| B3_diversified_cap3 | final | 2100 | 192 | 0.09143 | 0.07522 | 0.0 | +0.000 (-0.524 to +0.714), 7 days |
| C_balanced_marginal | final | 2100 | 192 | 0.09143 | 0.07547 | 0.4829 | -0.000 (-0.381 to +0.381), 7 days |
| D_uncertainty_adjusted | final | 2100 | 185 | 0.0881 | 0.07532 | 0.3657 | -0.333 (-0.857 to +0.238), 7 days |
| E_v52_calibrated_joint | final | 2100 | 192 | 0.09143 | 0.07566 | 0.3938 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 193 | 0.0919 | 0.07535 | 0.3567 | +0.048 (-0.524 to +0.619), 7 days |
| G_scenario_robust | final | 2100 | 210 | 0.1 | 0.07227 | 0.361 | +0.857 (-0.810 to +2.524), 7 days |
| A_v51_max_probability | all | 9900 | 688 | 0.06949 | 0.06824 | 0.3755 | -0.121 (-0.354 to +0.162), 33 days |
| B_v13_diversified_cap2 | all | 9900 | 645 | 0.06515 | 0.06409 | 0.0 | -0.556 (-0.909 to -0.182), 33 days |
| B3_diversified_cap3 | all | 9900 | 696 | 0.0703 | 0.06791 | 0.0 | -0.040 (-0.283 to +0.212), 33 days |
| C_balanced_marginal | all | 9900 | 700 | 0.07071 | 0.06815 | 0.4754 | -0.000 (-0.192 to +0.182), 33 days |
| D_uncertainty_adjusted | all | 9900 | 671 | 0.06778 | 0.06794 | 0.3641 | -0.293 (-0.535 to -0.061), 33 days |
| E_v52_calibrated_joint | all | 9900 | 700 | 0.07071 | 0.0683 | 0.381 | +0.000 (+0.000 to +0.000), 33 days |
| F_bayesian_model_average | all | 9900 | 683 | 0.06899 | 0.06807 | 0.3478 | -0.172 (-0.394 to +0.051), 33 days |
| G_scenario_robust | all | 9900 | 705 | 0.07121 | 0.06515 | 0.3415 | +0.051 (-0.576 to +0.687), 33 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3921 | 277.2 / 280 (0.17) | 275.1 / 280 (0.31) |
| 1-1 | 3921 | 454.5 / 460 (0.27) | 447.9 / 460 (0.61) |
| draw | 3921 | 976.0 / 1029 (1.97) | 963.6 / 1029 (2.44) |
| under_1_5 | 3921 | 936.8 / 946 (0.35) | 926.4 / 946 (0.75) |
| under_2_5 | 3921 | 1870.8 / 1851 (-0.65) | 1858.6 / 1851 (-0.25) |
| four_plus | 3921 | 1214.6 / 1259 (1.57) | 1221.9 / 1259 (1.31) |
| both_score | 3921 | 2077.1 / 2087 (0.32) | 2076.6 / 2087 (0.34) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 1037 | 0.0382 | 0.0383 | 0.0415 |
| 0.05-0.08 | 1695 | 0.0639 | 0.0642 | 0.0643 |
| 0.08-0.11 | 805 | 0.0925 | 0.0937 | 0.0845 |
| 0.11-0.15 | 290 | 0.1275 | 0.1289 | 0.1414 |
| 0.15-1.00 | 94 | 0.1668 | 0.169 | 0.2021 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 19 of 33 days
* pool_dc: 32 of 33 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00146 (+0.00014 to +0.00284), 33 days | -0.00018 (-0.00418 to +0.00346), 7 days | -0.003 (-0.263 to +0.177), 33 days | 123 / 123 of 2695 | 0.00677 | yes |
| production_dc_pool | +0.00127 (+0.00040 to +0.00216), 33 days | +0.00066 (-0.00182 to +0.00269), 7 days | -0.060 (-0.283 to +0.087), 33 days | 123 / 121 of 2695 | 0.01754 | no |
| all_terms_forward_selection | -0.00061 (-0.00438 to +0.00309), 33 days | -0.00257 (-0.01053 to +0.00355), 7 days | +0.045 (-0.243 to +0.287), 33 days | 123 / 143 of 2695 | 0.36417 | no |
| conservative_forward_selection | -0.00101 (-0.00419 to +0.00178), 33 days | -0.00174 (-0.01151 to +0.00402), 7 days | +0.054 (-0.111 to +0.242), 33 days | 123 / 123 of 2695 | 0.75657 | no |
| low_goal_and_draw_fixed | -0.00052 (-0.00306 to +0.00211), 33 days | +0.00095 (-0.00222 to +0.00407), 7 days | -0.065 (-0.289 to +0.155), 33 days | 123 / 110 of 2695 | 0.8519 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

