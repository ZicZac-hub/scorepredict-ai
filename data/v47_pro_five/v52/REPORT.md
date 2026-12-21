# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-21T22:14:07.191874+00:00. Settled games: 3847 (2026-11-19 to 2026-12-21). Walk-forward test days: 2026-11-27 to 2026-12-21; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-21T22:14:07.191874+00:00 on 3847 games through 2026-12-21.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.361896, "w_goals": 0.316787}.
* Inner split gain: 0.001883 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2337 | 2.94278 / 2.94056 | 0.93022 / 0.93019 | 0.19884 / 0.19882 | 301 / 300 | 1137 / 1138 | 1211 / 1209 |
| final | 976 | 2.94368 / 2.94106 | 0.93122 / 0.93111 | 0.20549 / 0.20532 | 117 / 113 | 457 / 455 | 483 / 481 |
| all | 3313 | 2.94305 / 2.94071 | 0.93051 / 0.93046 | 0.2008 / 0.20073 | 418 / 413 | 1594 / 1593 | 1694 / 1690 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00221 (+0.00062 to +0.00414), 18 days; big games only (219): +0.00275 (+0.00005 to +0.00594), 18 days
* final: +0.00200 (-0.00031 to +0.00365), 7 days; big games only (59): +0.01471 (-0.00323 to +0.03789), 5 days
* all: +0.00215 (+0.00084 to +0.00368), 25 days; big games only (278): +0.00535 (+0.00087 to +0.01132), 23 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 190737 | 13738 / 13711 | 12538.6 / 12332.2 | +0.043 (-0.035 to +0.123), 18 days |
| development, big games | 2255 | 105 / 108 | 135.1 / 133.4 | +0.030 (+0.000 to +0.089), 16 days |
| final, all leagues | 79732 | 4325 / 4319 | 5348.7 / 5110.5 | +0.038 (-0.108 to +0.151), 7 days |
| final, big games | 421 | 12 / 15 | 25.2 / 24.4 | +0.480 (+0.000 to +1.147), 5 days |
| all, all leagues | 270469 | 18063 / 18030 | 17887.3 / 17442.6 | +0.042 (-0.024 to +0.114), 25 days |
| all, big games | 2676 | 117 / 123 | 160.3 / 157.7 | +0.137 (+0.000 to +0.318), 21 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 5400 | 361 | 0.06685 | 0.06392 | 0.3663 | -0.037 (-0.185 to +0.074), 18 days |
| B_v13_diversified_cap2 | development | 5400 | 346 | 0.06407 | 0.06004 | 0.0 | -0.315 (-0.981 to +0.333), 18 days |
| B3_diversified_cap3 | development | 5400 | 362 | 0.06704 | 0.06357 | 0.0 | -0.019 (-0.389 to +0.333), 18 days |
| C_balanced_marginal | development | 5400 | 362 | 0.06704 | 0.0638 | 0.4772 | -0.019 (-0.241 to +0.185), 18 days |
| D_uncertainty_adjusted | development | 5400 | 340 | 0.06296 | 0.06355 | 0.3672 | -0.426 (-0.815 to -0.074), 18 days |
| E_v52_calibrated_joint | development | 5400 | 363 | 0.06722 | 0.06394 | 0.3765 | +0.000 (+0.000 to +0.000), 18 days |
| F_bayesian_model_average | development | 5400 | 345 | 0.06389 | 0.06376 | 0.3548 | -0.333 (-0.685 to +0.019), 18 days |
| G_scenario_robust | development | 5400 | 362 | 0.06704 | 0.06087 | 0.3311 | -0.019 (-0.796 to +0.759), 18 days |
| A_v51_max_probability | final | 2100 | 125 | 0.05952 | 0.06744 | 0.4119 | -0.190 (-0.476 to +0.095), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 127 | 0.06048 | 0.06316 | 0.0 | -0.095 (-1.238 to +1.143), 7 days |
| B3_diversified_cap3 | final | 2100 | 128 | 0.06095 | 0.06714 | 0.0 | -0.048 (-0.333 to +0.286), 7 days |
| C_balanced_marginal | final | 2100 | 130 | 0.0619 | 0.06741 | 0.5005 | +0.048 (-0.381 to +0.429), 7 days |
| D_uncertainty_adjusted | final | 2100 | 125 | 0.05952 | 0.06729 | 0.3895 | -0.190 (-0.429 to +0.048), 7 days |
| E_v52_calibrated_joint | final | 2100 | 129 | 0.06143 | 0.06755 | 0.4143 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 127 | 0.06048 | 0.0673 | 0.3614 | -0.095 (-0.524 to +0.286), 7 days |
| G_scenario_robust | final | 2100 | 105 | 0.05 | 0.06444 | 0.3533 | -1.143 (-1.857 to -0.524), 7 days |
| A_v51_max_probability | all | 7500 | 486 | 0.0648 | 0.0649 | 0.3791 | -0.080 (-0.213 to +0.040), 25 days |
| B_v13_diversified_cap2 | all | 7500 | 473 | 0.06307 | 0.06091 | 0.0 | -0.253 (-0.827 to +0.347), 25 days |
| B3_diversified_cap3 | all | 7500 | 490 | 0.06533 | 0.06457 | 0.0 | -0.027 (-0.307 to +0.240), 25 days |
| C_balanced_marginal | all | 7500 | 492 | 0.0656 | 0.06481 | 0.4837 | +0.000 (-0.200 to +0.187), 25 days |
| D_uncertainty_adjusted | all | 7500 | 465 | 0.062 | 0.0646 | 0.3735 | -0.360 (-0.653 to -0.093), 25 days |
| E_v52_calibrated_joint | all | 7500 | 492 | 0.0656 | 0.06495 | 0.3871 | +0.000 (+0.000 to +0.000), 25 days |
| F_bayesian_model_average | all | 7500 | 472 | 0.06293 | 0.06475 | 0.3567 | -0.267 (-0.560 to +0.013), 25 days |
| G_scenario_robust | all | 7500 | 467 | 0.06227 | 0.06187 | 0.3373 | -0.333 (-0.973 to +0.307), 25 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3313 | 225.1 / 233 (0.55) | 222.8 / 233 (0.71) |
| 1-1 | 3313 | 382.1 / 384 (0.1) | 376.9 / 384 (0.39) |
| draw | 3313 | 818.5 / 872 (2.17) | 807.8 / 872 (2.61) |
| under_1_5 | 3313 | 770.5 / 790 (0.81) | 762.5 / 790 (1.15) |
| under_2_5 | 3313 | 1555.0 / 1545 (-0.35) | 1545.6 / 1545 (-0.02) |
| four_plus | 3313 | 1046.8 / 1090 (1.65) | 1051.8 / 1090 (1.45) |
| both_score | 3313 | 1777.4 / 1783 (0.2) | 1777.3 / 1783 (0.2) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 890 | 0.0383 | 0.0384 | 0.0404 |
| 0.05-0.08 | 1529 | 0.0644 | 0.0649 | 0.07 |
| 0.08-0.11 | 684 | 0.0909 | 0.0925 | 0.0906 |
| 0.11-0.15 | 173 | 0.1275 | 0.1292 | 0.1214 |
| 0.15-1.00 | 37 | 0.1618 | 0.1647 | 0.1892 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 11 of 25 days
* pool_dc: 24 of 25 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00215 (+0.00084 to +0.00368), 25 days | +0.00200 (-0.00031 to +0.00365), 7 days | +0.042 (-0.024 to +0.114), 25 days | 117 / 123 of 2676 | 0.00732 | yes |
| production_dc_pool | +0.00153 (+0.00052 to +0.00267), 25 days | +0.00107 (-0.00038 to +0.00244), 7 days | +0.027 (-0.022 to +0.088), 25 days | 117 / 121 of 2676 | 0.02164 | no |
| all_terms_forward_selection | -0.00034 (-0.00585 to +0.00451), 25 days | +0.00059 (-0.00283 to +0.00364), 7 days | +0.129 (-0.019 to +0.287), 25 days | 117 / 126 of 2676 | 0.34502 | no |
| conservative_forward_selection | -0.00163 (-0.00511 to +0.00141), 25 days | -0.00038 (-0.00261 to +0.00177), 7 days | +0.145 (-0.005 to +0.315), 25 days | 117 / 123 of 2676 | 0.94612 | no |
| low_goal_and_draw_fixed | -0.00084 (-0.00426 to +0.00288), 25 days | -0.00034 (-0.00342 to +0.00302), 7 days | -0.144 (-0.415 to +0.101), 25 days | 117 / 106 of 2676 | 0.94612 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

