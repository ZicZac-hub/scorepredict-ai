# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-27T00:00:45.603183+00:00. Settled games: 4101 (2026-11-19 to 2026-12-26). Walk-forward test days: 2026-11-27 to 2026-12-26; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-27T00:00:45.603183+00:00 on 4101 games through 2026-12-26.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.34862, "w_goals": 0.274504}.
* Inner split gain: 0.001447 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2708 | 2.94936 / 2.94755 | 0.93092 / 0.93086 | 0.19924 / 0.19924 | 340 / 341 | 1304 / 1302 | 1403 / 1402 |
| final | 859 | 2.88986 / 2.88757 | 0.92457 / 0.92463 | 0.20454 / 0.20431 | 108 / 105 | 440 / 442 | 430 / 428 |
| all | 3567 | 2.93503 / 2.93311 | 0.92939 / 0.92936 | 0.20052 / 0.20046 | 448 / 446 | 1744 / 1744 | 1833 / 1830 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00183 (+0.00062 to +0.00320), 23 days; big games only (245): +0.00336 (-0.00032 to +0.00787), 21 days
* final: +0.00124 (-0.00306 to +0.00424), 7 days; big games only (36): +0.01095 (+0.00299 to +0.02118), 4 days
* all: +0.00169 (+0.00032 to +0.00301), 30 days; big games only (281): +0.00458 (+0.00087 to +0.00889), 25 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 204387 | 14387 / 14391 | 13651.2 / 13422.0 | +0.083 (+0.017 to +0.158), 23 days |
| development, big games | 2420 | 108 / 110 | 145.6 / 143.9 | +0.043 (+0.000 to +0.120), 19 days |
| final, all leagues | 71662 | 4137 / 4145 | 4976.6 / 4746.1 | -0.165 (-1.360 to +0.689), 7 days |
| final, big games | 257 | 9 / 12 | 15.3 / 14.6 | +0.801 (+0.000 to +1.667), 3 days |
| all, all leagues | 276049 | 18524 / 18536 | 18627.7 / 18168.1 | +0.025 (-0.269 to +0.241), 30 days |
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
| A_v51_max_probability | final | 2100 | 187 | 0.08905 | 0.07465 | 0.3895 | -0.000 (-1.048 to +1.286), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 171 | 0.08143 | 0.07015 | 0.0 | -0.762 (-1.476 to -0.190), 7 days |
| B3_diversified_cap3 | final | 2100 | 185 | 0.0881 | 0.07435 | 0.0 | -0.095 (-0.238 to +0.095), 7 days |
| C_balanced_marginal | final | 2100 | 186 | 0.08857 | 0.0746 | 0.4914 | -0.048 (-0.524 to +0.381), 7 days |
| D_uncertainty_adjusted | final | 2100 | 184 | 0.08762 | 0.07448 | 0.3386 | -0.143 (-0.571 to +0.190), 7 days |
| E_v52_calibrated_joint | final | 2100 | 187 | 0.08905 | 0.07478 | 0.3948 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 185 | 0.0881 | 0.07448 | 0.3219 | -0.095 (-0.619 to +0.429), 7 days |
| G_scenario_robust | final | 2100 | 194 | 0.09238 | 0.07136 | 0.3952 | +0.333 (-1.381 to +2.143), 7 days |
| A_v51_max_probability | all | 9000 | 634 | 0.07044 | 0.06813 | 0.3748 | -0.144 (-0.400 to +0.189), 30 days |
| B_v13_diversified_cap2 | all | 9000 | 596 | 0.06622 | 0.06399 | 0.0 | -0.567 (-1.000 to -0.133), 30 days |
| B3_diversified_cap3 | all | 9000 | 644 | 0.07156 | 0.0678 | 0.0 | -0.033 (-0.256 to +0.178), 30 days |
| C_balanced_marginal | all | 9000 | 651 | 0.07233 | 0.06803 | 0.4747 | +0.044 (-0.133 to +0.211), 30 days |
| D_uncertainty_adjusted | all | 9000 | 615 | 0.06833 | 0.06782 | 0.361 | -0.356 (-0.644 to -0.078), 30 days |
| E_v52_calibrated_joint | all | 9000 | 647 | 0.07189 | 0.06819 | 0.38 | +0.000 (+0.000 to +0.000), 30 days |
| F_bayesian_model_average | all | 9000 | 626 | 0.06956 | 0.06796 | 0.345 | -0.233 (-0.489 to +0.011), 30 days |
| G_scenario_robust | all | 9000 | 646 | 0.07178 | 0.06503 | 0.3448 | -0.011 (-0.678 to +0.689), 30 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3567 | 252.1 / 252 (-0.01) | 250.0 / 252 (0.13) |
| 1-1 | 3567 | 414.1 / 415 (0.05) | 408.1 / 415 (0.37) |
| draw | 3567 | 888.4 / 938 (1.93) | 877.0 / 938 (2.39) |
| under_1_5 | 3567 | 851.6 / 868 (0.66) | 843.0 / 868 (1.0) |
| under_2_5 | 3567 | 1701.6 / 1682 (-0.67) | 1691.5 / 1682 (-0.33) |
| four_plus | 3567 | 1105.1 / 1161 (2.07) | 1110.7 / 1161 (1.86) |
| both_score | 3567 | 1889.7 / 1902 (0.42) | 1888.9 / 1902 (0.45) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 933 | 0.0382 | 0.0382 | 0.0407 |
| 0.05-0.08 | 1543 | 0.064 | 0.0643 | 0.0661 |
| 0.08-0.11 | 760 | 0.0924 | 0.0937 | 0.0829 |
| 0.11-0.15 | 248 | 0.1276 | 0.1291 | 0.1371 |
| 0.15-1.00 | 83 | 0.1665 | 0.1691 | 0.1807 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 16 of 30 days
* pool_dc: 29 of 30 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00169 (+0.00032 to +0.00301), 30 days | +0.00124 (-0.00306 to +0.00424), 7 days | +0.025 (-0.269 to +0.241), 30 days | 117 / 122 of 2677 | 0.00806 | yes |
| production_dc_pool | +0.00128 (+0.00038 to +0.00218), 30 days | +0.00126 (-0.00138 to +0.00304), 7 days | -0.024 (-0.290 to +0.161), 30 days | 117 / 119 of 2677 | 0.00806 | yes |
| all_terms_forward_selection | -0.00023 (-0.00447 to +0.00367), 30 days | +0.00176 (-0.00695 to +0.00881), 7 days | +0.071 (-0.273 to +0.346), 30 days | 117 / 145 of 2677 | 0.29233 | no |
| conservative_forward_selection | -0.00140 (-0.00500 to +0.00159), 30 days | +0.00001 (-0.01007 to +0.00613), 7 days | +0.040 (-0.181 to +0.277), 30 days | 117 / 119 of 2677 | 0.8192 | no |
| low_goal_and_draw_fixed | -0.00044 (-0.00313 to +0.00239), 30 days | +0.00212 (-0.00006 to +0.00453), 7 days | -0.057 (-0.297 to +0.178), 30 days | 117 / 106 of 2677 | 0.8192 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

