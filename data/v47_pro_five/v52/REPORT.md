# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-30T20:53:43.728996+00:00. Settled games: 4556 (2026-11-19 to 2026-12-30). Walk-forward test days: 2026-11-27 to 2026-12-30; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-30T20:53:43.728996+00:00 on 4556 games through 2026-12-30.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.397227, "w_goals": 0.305572}.
* Inner split gain: 0.002062 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 3395 | 2.94158 / 2.93972 | 0.93026 / 0.93025 | 0.20072 / 0.20069 | 420 / 415 | 1640 / 1642 | 1734 / 1729 |
| final | 627 | 2.89094 / 2.88615 | 0.92437 / 0.92412 | 0.20416 / 0.20416 | 90 / 89 | 327 / 326 | 320 / 320 |
| all | 4022 | 2.93369 / 2.93137 | 0.92934 / 0.92929 | 0.20125 / 0.20123 | 510 / 504 | 1967 / 1968 | 2054 / 2049 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00135 (-0.00003 to +0.00283), 27 days; big games only (280): +0.00388 (+0.00008 to +0.00800), 24 days
* final: +0.00373 (+0.00085 to +0.00649), 7 days; big games only (13): +0.01795 (-0.01300 to +0.06777), 4 days
* all: +0.00184 (+0.00053 to +0.00316), 34 days; big games only (293): +0.00589 (-0.00001 to +0.01415), 28 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 271530 | 18067 / 18083 | 18252.6 / 17794.8 | -0.065 (-0.342 to +0.100), 27 days |
| development, big games | 2677 | 124 / 122 | 161.2 / 158.6 | +0.034 (-0.085 to +0.227), 22 days |
| final, all leagues | 33583 | 2278 / 2340 | 2394.6 / 2315.0 | +0.277 (-0.177 to +0.772), 7 days |
| final, big games | 21 | 1 / 1 | 1.3 / 1.2 | +0.000 (+0.000 to +0.000), 3 days |
| all, all leagues | 305113 | 20345 / 20423 | 20647.2 / 20109.9 | +0.005 (-0.260 to +0.187), 34 days |
| all, big games | 2698 | 125 / 123 | 162.5 / 159.8 | +0.030 (-0.074 to +0.183), 25 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 8100 | 531 | 0.06556 | 0.0667 | 0.3744 | -0.000 (-0.235 to +0.296), 27 days |
| B_v13_diversified_cap2 | development | 8100 | 491 | 0.06062 | 0.06262 | 0.0 | -0.494 (-0.889 to -0.111), 27 days |
| B3_diversified_cap3 | development | 8100 | 524 | 0.06469 | 0.06635 | 0.0 | -0.086 (-0.358 to +0.173), 27 days |
| C_balanced_marginal | development | 8100 | 535 | 0.06605 | 0.06659 | 0.4779 | +0.049 (-0.136 to +0.222), 27 days |
| D_uncertainty_adjusted | development | 8100 | 514 | 0.06346 | 0.06637 | 0.3659 | -0.210 (-0.506 to +0.049), 27 days |
| E_v52_calibrated_joint | development | 8100 | 531 | 0.06556 | 0.06674 | 0.3822 | +0.000 (+0.000 to +0.000), 27 days |
| F_bayesian_model_average | development | 8100 | 520 | 0.0642 | 0.06652 | 0.349 | -0.136 (-0.407 to +0.123), 27 days |
| G_scenario_robust | development | 8100 | 533 | 0.0658 | 0.06364 | 0.3458 | +0.025 (-0.679 to +0.741), 27 days |
| A_v51_max_probability | final | 2100 | 191 | 0.09095 | 0.0751 | 0.3638 | -0.095 (-0.857 to +0.619), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 174 | 0.08286 | 0.0706 | 0.0 | -0.905 (-1.714 to -0.095), 7 days |
| B3_diversified_cap3 | final | 2100 | 194 | 0.09238 | 0.07481 | 0.0 | +0.048 (-0.571 to +0.810), 7 days |
| C_balanced_marginal | final | 2100 | 190 | 0.09048 | 0.07502 | 0.4743 | -0.143 (-0.476 to +0.238), 7 days |
| D_uncertainty_adjusted | final | 2100 | 185 | 0.0881 | 0.07484 | 0.35 | -0.381 (-0.952 to +0.238), 7 days |
| E_v52_calibrated_joint | final | 2100 | 193 | 0.0919 | 0.0752 | 0.3795 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 187 | 0.08905 | 0.07493 | 0.3376 | -0.286 (-0.762 to +0.238), 7 days |
| G_scenario_robust | final | 2100 | 193 | 0.0919 | 0.07182 | 0.3162 | -0.000 (-1.095 to +1.095), 7 days |
| A_v51_max_probability | all | 10200 | 722 | 0.07078 | 0.06843 | 0.3723 | -0.020 (-0.265 to +0.275), 34 days |
| B_v13_diversified_cap2 | all | 10200 | 665 | 0.0652 | 0.06427 | 0.0 | -0.578 (-0.912 to -0.225), 34 days |
| B3_diversified_cap3 | all | 10200 | 718 | 0.07039 | 0.06809 | 0.0 | -0.059 (-0.314 to +0.196), 34 days |
| C_balanced_marginal | all | 10200 | 725 | 0.07108 | 0.06833 | 0.4772 | +0.010 (-0.157 to +0.167), 34 days |
| D_uncertainty_adjusted | all | 10200 | 699 | 0.06853 | 0.06812 | 0.3626 | -0.245 (-0.490 to -0.020), 34 days |
| E_v52_calibrated_joint | all | 10200 | 724 | 0.07098 | 0.06849 | 0.3817 | +0.000 (+0.000 to +0.000), 34 days |
| F_bayesian_model_average | all | 10200 | 707 | 0.06931 | 0.06826 | 0.3467 | -0.167 (-0.402 to +0.059), 34 days |
| G_scenario_robust | all | 10200 | 726 | 0.07118 | 0.06532 | 0.3397 | +0.020 (-0.598 to +0.637), 34 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 4022 | 285.3 / 291 (0.35) | 283.3 / 291 (0.48) |
| 1-1 | 4022 | 466.1 / 471 (0.24) | 459.5 / 471 (0.57) |
| draw | 4022 | 1001.3 / 1057 (2.04) | 988.8 / 1057 (2.51) |
| under_1_5 | 4022 | 963.7 / 977 (0.5) | 953.1 / 977 (0.9) |
| under_2_5 | 4022 | 1922.2 / 1901 (-0.69) | 1910.1 / 1901 (-0.3) |
| four_plus | 4022 | 1243.0 / 1291 (1.67) | 1250.2 / 1291 (1.42) |
| both_score | 4022 | 2127.1 / 2135 (0.25) | 2126.6 / 2135 (0.27) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 1054 | 0.0383 | 0.0383 | 0.0417 |
| 0.05-0.08 | 1731 | 0.0638 | 0.064 | 0.0659 |
| 0.08-0.11 | 833 | 0.0924 | 0.0937 | 0.084 |
| 0.11-0.15 | 302 | 0.1275 | 0.1288 | 0.149 |
| 0.15-1.00 | 102 | 0.1666 | 0.1688 | 0.1765 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 20 of 34 days
* pool_dc: 33 of 34 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00184 (+0.00053 to +0.00316), 34 days | +0.00373 (+0.00085 to +0.00649), 7 days | +0.005 (-0.260 to +0.187), 34 days | 125 / 123 of 2698 | 0.01215 | no |
| production_dc_pool | +0.00154 (+0.00065 to +0.00241), 34 days | +0.00316 (+0.00140 to +0.00490), 7 days | -0.045 (-0.279 to +0.110), 34 days | 125 / 121 of 2698 | 0.01215 | no |
| all_terms_forward_selection | +0.00021 (-0.00355 to +0.00379), 34 days | +0.00191 (-0.00592 to +0.00866), 7 days | +0.074 (-0.222 to +0.315), 34 days | 125 / 141 of 2698 | 0.19576 | no |
| conservative_forward_selection | -0.00068 (-0.00379 to +0.00200), 34 days | +0.00006 (-0.00854 to +0.00564), 7 days | +0.043 (-0.105 to +0.201), 34 days | 125 / 126 of 2698 | 0.56792 | no |
| low_goal_and_draw_fixed | -0.00042 (-0.00289 to +0.00214), 34 days | +0.00007 (-0.00250 to +0.00269), 7 days | -0.065 (-0.278 to +0.144), 34 days | 125 / 108 of 2698 | 0.80424 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

