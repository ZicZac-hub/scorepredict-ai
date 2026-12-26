# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-26T19:05:34.306765+00:00. Settled games: 4100 (2026-11-19 to 2026-12-26). Walk-forward test days: 2026-11-27 to 2026-12-26; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-26T19:05:34.306765+00:00 on 4100 games through 2026-12-26.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.349931, "w_goals": 0.275907}.
* Inner split gain: 0.001465 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2708 | 2.94936 / 2.94755 | 0.93092 / 0.93086 | 0.19924 / 0.19924 | 340 / 341 | 1304 / 1302 | 1403 / 1402 |
| final | 858 | 2.89076 / 2.88841 | 0.92467 / 0.92472 | 0.20451 / 0.20428 | 108 / 105 | 439 / 441 | 429 / 427 |
| all | 3566 | 2.93526 / 2.93332 | 0.92941 / 0.92939 | 0.20051 / 0.20046 | 448 / 446 | 1743 / 1743 | 1832 / 1829 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00183 (+0.00062 to +0.00320), 23 days; big games only (245): +0.00336 (-0.00032 to +0.00787), 21 days
* final: +0.00136 (-0.00303 to +0.00432), 7 days; big games only (36): +0.01095 (+0.00299 to +0.02118), 4 days
* all: +0.00172 (+0.00033 to +0.00305), 30 days; big games only (281): +0.00458 (+0.00087 to +0.00889), 25 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 204387 | 14387 / 14391 | 13651.2 / 13422.0 | +0.083 (+0.017 to +0.158), 23 days |
| development, big games | 2420 | 108 / 110 | 145.6 / 143.9 | +0.043 (+0.000 to +0.120), 19 days |
| final, all leagues | 71596 | 4119 / 4131 | 4971.3 / 4741.1 | -0.140 (-1.335 to +0.710), 7 days |
| final, big games | 257 | 9 / 12 | 15.3 / 14.6 | +0.801 (+0.000 to +1.667), 3 days |
| all, all leagues | 275983 | 18506 / 18522 | 18622.5 / 18163.0 | +0.031 (-0.264 to +0.247), 30 days |
| all, big games | 2677 | 117 / 122 | 160.8 / 158.5 | +0.146 (+0.007 to +0.331), 22 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 6900 | 447 | 0.06478 | 0.06615 | 0.3703 | -0.188 (-0.333 to -0.043), 23 days |
| B_v13_diversified_cap2 | development | 6900 | 425 | 0.06159 | 0.06211 | 0.0 | -0.507 (-1.043 to +0.014), 23 days |
| B3_diversified_cap3 | development | 6900 | 459 | 0.06652 | 0.0658 | 0.0 | -0.014 (-0.304 to +0.246), 23 days |
| C_balanced_marginal | development | 6900 | 465 | 0.06739 | 0.06603 | 0.4696 | +0.072 (-0.116 to +0.232), 23 days |
| D_uncertainty_adjusted | development | 6900 | 431 | 0.06246 | 0.06579 | 0.3678 | -0.420 (-0.768 to -0.087), 23 days |
| E_v52_calibrated_joint | development | 6900 | 460 | 0.06667 | 0.06618 | 0.3755 | +0.000 (+0.000 to +0.000), 23 days |
| F_bayesian_model_average | development | 6900 | 441 | 0.06391 | 0.06597 | 0.352 | -0.275 (-0.565 to -0.000), 23 days |
| G_scenario_robust | development | 6900 | 452 | 0.06551 | 0.0631 | 0.3294 | -0.116 (-0.826 to +0.609), 23 days |
| A_v51_max_probability | final | 2100 | 188 | 0.08952 | 0.07441 | 0.3914 | +0.190 (-0.905 to +1.381), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 165 | 0.07857 | 0.06992 | 0.0 | -0.905 (-1.524 to -0.286), 7 days |
| B3_diversified_cap3 | final | 2100 | 187 | 0.08905 | 0.07412 | 0.0 | +0.143 (-0.190 to +0.571), 7 days |
| C_balanced_marginal | final | 2100 | 185 | 0.0881 | 0.07436 | 0.4871 | +0.048 (-0.429 to +0.476), 7 days |
| D_uncertainty_adjusted | final | 2100 | 183 | 0.08714 | 0.07424 | 0.3386 | -0.048 (-0.571 to +0.381), 7 days |
| E_v52_calibrated_joint | final | 2100 | 184 | 0.08762 | 0.07454 | 0.3943 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 182 | 0.08667 | 0.07425 | 0.3238 | -0.095 (-0.619 to +0.429), 7 days |
| G_scenario_robust | final | 2100 | 194 | 0.09238 | 0.07111 | 0.3948 | +0.476 (-1.143 to +2.190), 7 days |
| A_v51_max_probability | all | 9000 | 635 | 0.07056 | 0.06808 | 0.3752 | -0.100 (-0.378 to +0.222), 30 days |
| B_v13_diversified_cap2 | all | 9000 | 590 | 0.06556 | 0.06394 | 0.0 | -0.600 (-1.022 to -0.156), 30 days |
| B3_diversified_cap3 | all | 9000 | 646 | 0.07178 | 0.06774 | 0.0 | +0.022 (-0.211 to +0.244), 30 days |
| C_balanced_marginal | all | 9000 | 650 | 0.07222 | 0.06797 | 0.4737 | +0.067 (-0.100 to +0.233), 30 days |
| D_uncertainty_adjusted | all | 9000 | 614 | 0.06822 | 0.06776 | 0.361 | -0.333 (-0.633 to -0.056), 30 days |
| E_v52_calibrated_joint | all | 9000 | 644 | 0.07156 | 0.06813 | 0.3799 | +0.000 (+0.000 to +0.000), 30 days |
| F_bayesian_model_average | all | 9000 | 623 | 0.06922 | 0.0679 | 0.3454 | -0.233 (-0.489 to +0.011), 30 days |
| G_scenario_robust | all | 9000 | 646 | 0.07178 | 0.06497 | 0.3447 | +0.022 (-0.644 to +0.711), 30 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3566 | 252.0 / 252 (-0.0) | 249.9 / 252 (0.14) |
| 1-1 | 3566 | 413.9 / 415 (0.06) | 407.9 / 415 (0.37) |
| draw | 3566 | 888.1 / 938 (1.94) | 876.7 / 938 (2.4) |
| under_1_5 | 3566 | 851.3 / 867 (0.63) | 842.7 / 867 (0.98) |
| under_2_5 | 3566 | 1701.0 / 1681 (-0.69) | 1690.9 / 1681 (-0.34) |
| four_plus | 3566 | 1104.9 / 1161 (2.08) | 1110.5 / 1161 (1.87) |
| both_score | 3566 | 1889.2 / 1902 (0.43) | 1888.4 / 1902 (0.46) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 933 | 0.0382 | 0.0382 | 0.0407 |
| 0.05-0.08 | 1543 | 0.064 | 0.0643 | 0.0661 |
| 0.08-0.11 | 759 | 0.0924 | 0.0937 | 0.083 |
| 0.11-0.15 | 248 | 0.1276 | 0.1291 | 0.1371 |
| 0.15-1.00 | 83 | 0.1665 | 0.1691 | 0.1807 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 16 of 30 days
* pool_dc: 29 of 30 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00172 (+0.00033 to +0.00305), 30 days | +0.00136 (-0.00303 to +0.00432), 7 days | +0.031 (-0.264 to +0.247), 30 days | 117 / 122 of 2677 | 0.00806 | yes |
| production_dc_pool | +0.00130 (+0.00038 to +0.00221), 30 days | +0.00134 (-0.00135 to +0.00319), 7 days | -0.021 (-0.286 to +0.163), 30 days | 117 / 119 of 2677 | 0.00806 | yes |
| all_terms_forward_selection | -0.00021 (-0.00445 to +0.00370), 30 days | +0.00184 (-0.00690 to +0.00887), 7 days | +0.074 (-0.271 to +0.348), 30 days | 117 / 145 of 2677 | 0.29233 | no |
| conservative_forward_selection | -0.00140 (-0.00499 to +0.00159), 30 days | +0.00003 (-0.01005 to +0.00613), 7 days | +0.041 (-0.180 to +0.277), 30 days | 117 / 119 of 2677 | 0.8192 | no |
| low_goal_and_draw_fixed | -0.00047 (-0.00318 to +0.00236), 30 days | +0.00203 (-0.00016 to +0.00447), 7 days | -0.055 (-0.295 to +0.179), 30 days | 117 / 106 of 2677 | 0.8192 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

