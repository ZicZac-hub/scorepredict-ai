# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-26T01:19:13.611681+00:00. Settled games: 4029 (2026-11-19 to 2026-12-25). Walk-forward test days: 2026-11-27 to 2026-12-25; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-26T01:19:13.611681+00:00 on 4029 games through 2026-12-25.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.339706, "w_goals": 0.279985}.
* Inner split gain: 0.001535 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2544 | 2.93644 / 2.9345 | 0.93001 / 0.92997 | 0.19862 / 0.19861 | 320 / 320 | 1234 / 1234 | 1316 / 1316 |
| final | 951 | 2.95207 / 2.95029 | 0.93009 / 0.93008 | 0.20728 / 0.20715 | 114 / 112 | 464 / 463 | 474 / 472 |
| all | 3495 | 2.94069 / 2.93879 | 0.93003 / 0.93 | 0.20097 / 0.20093 | 434 / 432 | 1698 / 1697 | 1790 / 1788 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00192 (+0.00066 to +0.00331), 22 days; big games only (241): +0.00153 (-0.00101 to +0.00396), 20 days
* final: +0.00076 (-0.00331 to +0.00385), 7 days; big games only (39): +0.01453 (+0.00299 to +0.03191), 4 days
* all: +0.00164 (+0.00030 to +0.00299), 29 days; big games only (280): +0.00369 (+0.00034 to +0.00784), 24 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 194234 | 13918 / 13930 | 12972.5 / 12777.5 | +0.091 (+0.024 to +0.162), 22 days |
| development, big games | 2414 | 108 / 110 | 145.3 / 143.6 | +0.045 (+0.000 to +0.127), 18 days |
| final, all leagues | 79517 | 4344 / 4351 | 5474.9 / 5215.3 | -0.120 (-1.328 to +0.777), 7 days |
| final, big games | 263 | 9 / 12 | 15.6 / 14.9 | +0.600 (+0.000 to +1.250), 4 days |
| all, all leagues | 273751 | 18262 / 18281 | 18447.4 / 17992.9 | +0.040 (-0.255 to +0.264), 29 days |
| all, big games | 2677 | 117 / 122 | 160.8 / 158.5 | +0.146 (+0.007 to +0.331), 22 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 6600 | 431 | 0.0653 | 0.06629 | 0.3638 | -0.167 (-0.303 to -0.030), 22 days |
| B_v13_diversified_cap2 | development | 6600 | 412 | 0.06242 | 0.06227 | 0.0 | -0.455 (-1.000 to +0.106), 22 days |
| B3_diversified_cap3 | development | 6600 | 440 | 0.06667 | 0.06595 | 0.0 | -0.030 (-0.318 to +0.242), 22 days |
| C_balanced_marginal | development | 6600 | 445 | 0.06742 | 0.06617 | 0.4661 | +0.045 (-0.136 to +0.212), 22 days |
| D_uncertainty_adjusted | development | 6600 | 416 | 0.06303 | 0.06592 | 0.3638 | -0.394 (-0.742 to -0.045), 22 days |
| E_v52_calibrated_joint | development | 6600 | 442 | 0.06697 | 0.06632 | 0.3718 | +0.000 (+0.000 to +0.000), 22 days |
| F_bayesian_model_average | development | 6600 | 424 | 0.06424 | 0.06611 | 0.3489 | -0.273 (-0.561 to +0.015), 22 days |
| G_scenario_robust | development | 6600 | 441 | 0.06682 | 0.06322 | 0.3276 | -0.015 (-0.697 to +0.727), 22 days |
| A_v51_max_probability | final | 2100 | 173 | 0.08238 | 0.07287 | 0.4114 | -0.143 (-1.190 to +1.190), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 160 | 0.07619 | 0.06835 | 0.0 | -0.762 (-1.524 to +0.048), 7 days |
| B3_diversified_cap3 | final | 2100 | 176 | 0.08381 | 0.07254 | 0.0 | +0.000 (-0.190 to +0.190), 7 days |
| C_balanced_marginal | final | 2100 | 174 | 0.08286 | 0.07282 | 0.4957 | -0.095 (-0.619 to +0.429), 7 days |
| D_uncertainty_adjusted | final | 2100 | 166 | 0.07905 | 0.07274 | 0.3467 | -0.476 (-0.952 to +0.000), 7 days |
| E_v52_calibrated_joint | final | 2100 | 176 | 0.08381 | 0.073 | 0.4019 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 169 | 0.08048 | 0.07271 | 0.3257 | -0.333 (-1.095 to +0.381), 7 days |
| G_scenario_robust | final | 2100 | 179 | 0.08524 | 0.06963 | 0.4071 | +0.143 (-1.476 to +1.952), 7 days |
| A_v51_max_probability | all | 8700 | 604 | 0.06943 | 0.06788 | 0.3753 | -0.161 (-0.437 to +0.149), 29 days |
| B_v13_diversified_cap2 | all | 8700 | 572 | 0.06575 | 0.06374 | 0.0 | -0.529 (-1.000 to -0.057), 29 days |
| B3_diversified_cap3 | all | 8700 | 616 | 0.0708 | 0.06754 | 0.0 | -0.023 (-0.241 to +0.195), 29 days |
| C_balanced_marginal | all | 8700 | 619 | 0.07115 | 0.06778 | 0.4732 | +0.011 (-0.184 to +0.195), 29 days |
| D_uncertainty_adjusted | all | 8700 | 582 | 0.0669 | 0.06757 | 0.3597 | -0.414 (-0.701 to -0.138), 29 days |
| E_v52_calibrated_joint | all | 8700 | 618 | 0.07103 | 0.06793 | 0.3791 | +0.000 (+0.000 to +0.000), 29 days |
| F_bayesian_model_average | all | 8700 | 593 | 0.06816 | 0.0677 | 0.3433 | -0.287 (-0.575 to -0.011), 29 days |
| G_scenario_robust | all | 8700 | 620 | 0.07126 | 0.06477 | 0.3468 | +0.023 (-0.655 to +0.701), 29 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3495 | 246.2 / 245 (-0.08) | 244.1 / 245 (0.06) |
| 1-1 | 3495 | 405.8 / 408 (0.12) | 399.9 / 408 (0.43) |
| draw | 3495 | 870.3 / 919 (1.92) | 859.0 / 919 (2.37) |
| under_1_5 | 3495 | 832.4 / 845 (0.51) | 824.1 / 845 (0.84) |
| under_2_5 | 3495 | 1664.8 / 1643 (-0.76) | 1655.1 / 1643 (-0.42) |
| four_plus | 3495 | 1084.9 / 1145 (2.25) | 1090.2 / 1145 (2.05) |
| both_score | 3495 | 1854.5 / 1870 (0.53) | 1853.6 / 1870 (0.56) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 920 | 0.0382 | 0.0382 | 0.0413 |
| 0.05-0.08 | 1514 | 0.064 | 0.0643 | 0.0667 |
| 0.08-0.11 | 746 | 0.0924 | 0.0936 | 0.0831 |
| 0.11-0.15 | 235 | 0.1273 | 0.1289 | 0.1319 |
| 0.15-1.00 | 80 | 0.1661 | 0.1688 | 0.1625 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 15 of 29 days
* pool_dc: 28 of 29 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00164 (+0.00030 to +0.00299), 29 days | +0.00076 (-0.00331 to +0.00385), 7 days | +0.040 (-0.255 to +0.264), 29 days | 117 / 122 of 2677 | 0.01206 | no |
| production_dc_pool | +0.00120 (+0.00028 to +0.00208), 29 days | +0.00049 (-0.00192 to +0.00244), 7 days | -0.018 (-0.286 to +0.170), 29 days | 117 / 119 of 2677 | 0.01206 | no |
| all_terms_forward_selection | -0.00041 (-0.00474 to +0.00363), 29 days | +0.00068 (-0.00730 to +0.00771), 7 days | +0.078 (-0.266 to +0.354), 29 days | 117 / 145 of 2677 | 0.35554 | no |
| conservative_forward_selection | -0.00160 (-0.00524 to +0.00139), 29 days | -0.00110 (-0.01081 to +0.00566), 7 days | +0.057 (-0.161 to +0.301), 29 days | 117 / 119 of 2677 | 0.86753 | no |
| low_goal_and_draw_fixed | -0.00061 (-0.00333 to +0.00224), 29 days | +0.00067 (-0.00256 to +0.00409), 7 days | -0.029 (-0.274 to +0.204), 29 days | 117 / 106 of 2677 | 0.86753 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

