# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-15T11:41:20.592891+00:00. Settled games: 3287 (2026-11-19 to 2026-12-14). Walk-forward test days: 2026-11-27 to 2026-12-14; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's market base. **Base live:** V51's full-evidence grid.

## 1. Layer in force for new predictions

* Fitted 2026-12-15T11:41:20.592891+00:00 on 3287 games through 2026-12-14.
* Terms switched on: pool_dc.
* Parameters: {"w_dc": 0.383512}.
* Inner split gain: 0.001731 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 1822 | 2.92913 / 2.92706 | 0.92905 / 0.92909 | 0.1993 / 0.19933 | 231 / 230 | 905 / 904 | 941 / 941 |
| final | 929 | 2.93216 / 2.93087 | 0.92895 / 0.92901 | 0.19396 / 0.19402 | 120 / 120 | 458 / 461 | 486 / 484 |
| all | 2751 | 2.93015 / 2.92835 | 0.92901 / 0.92906 | 0.1975 / 0.19754 | 351 / 350 | 1363 / 1365 | 1427 / 1425 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00147 (+0.00059 to +0.00251), 11 days; big games only (118): +0.00187 (-0.00105 to +0.00545), 11 days
* final: +0.00149 (+0.00010 to +0.00279), 7 days; big games only (101): +0.00372 (-0.00046 to +0.00951), 7 days
* all: +0.00148 (+0.00069 to +0.00232), 18 days; big games only (219): +0.00259 (+0.00005 to +0.00576), 18 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 201737 | 14785 / 14745 | 13319.1 / 13156.1 | +0.022 (-0.030 to +0.067), 11 days |
| development, big games | 1160 | 68 / 68 | 69.9 / 69.6 | +0.000 (+0.000 to +0.000), 9 days |
| final, all leagues | 72346 | 5362 / 5378 | 4603.5 / 4543.1 | -0.000 (-0.074 to +0.083), 7 days |
| final, big games | 1095 | 40 / 38 | 64.1 / 63.4 | -0.085 (-0.208 to +0.000), 7 days |
| all, all leagues | 274083 | 20147 / 20123 | 17922.6 / 17699.2 | +0.013 (-0.030 to +0.055), 18 days |
| all, big games | 2255 | 108 / 106 | 134.0 / 132.9 | -0.037 (-0.101 to +0.000), 16 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 3300 | 244 | 0.07394 | 0.06501 | 0.3882 | -0.030 (-0.121 to +0.061), 11 days |
| B_v13_diversified_cap2 | development | 3300 | 222 | 0.06727 | 0.06094 | 0.0 | -0.697 (-1.364 to -0.212), 11 days |
| B3_diversified_cap3 | development | 3300 | 248 | 0.07515 | 0.0646 | 0.0 | +0.091 (-0.303 to +0.515), 11 days |
| C_balanced_marginal | development | 3300 | 247 | 0.07485 | 0.06488 | 0.4927 | +0.061 (-0.212 to +0.333), 11 days |
| D_uncertainty_adjusted | development | 3300 | 232 | 0.0703 | 0.06463 | 0.3858 | -0.394 (-0.788 to +0.030), 11 days |
| E_v52_calibrated_joint | development | 3300 | 245 | 0.07424 | 0.06502 | 0.3924 | +0.000 (+0.000 to +0.000), 11 days |
| F_bayesian_model_average | development | 3300 | 237 | 0.07182 | 0.06486 | 0.3767 | -0.242 (-0.576 to +0.091), 11 days |
| G_scenario_robust | development | 3300 | 243 | 0.07364 | 0.06186 | 0.337 | -0.061 (-1.303 to +1.061), 11 days |
| A_v51_max_probability | final | 2100 | 171 | 0.08143 | 0.06407 | 0.3805 | -0.048 (-0.381 to +0.238), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 156 | 0.07429 | 0.06013 | 0.0 | -0.762 (-1.952 to +0.095), 7 days |
| B3_diversified_cap3 | final | 2100 | 165 | 0.07857 | 0.0637 | 0.0 | -0.333 (-0.571 to -0.143), 7 days |
| C_balanced_marginal | final | 2100 | 175 | 0.08333 | 0.06395 | 0.4967 | +0.143 (-0.143 to +0.333), 7 days |
| D_uncertainty_adjusted | final | 2100 | 181 | 0.08619 | 0.06377 | 0.3624 | +0.429 (+0.048 to +0.905), 7 days |
| E_v52_calibrated_joint | final | 2100 | 172 | 0.0819 | 0.06408 | 0.3895 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 176 | 0.08381 | 0.06394 | 0.3529 | +0.190 (-0.143 to +0.524), 7 days |
| G_scenario_robust | final | 2100 | 151 | 0.0719 | 0.061 | 0.3695 | -1.000 (-2.571 to +0.333), 7 days |
| A_v51_max_probability | all | 5400 | 415 | 0.07685 | 0.06465 | 0.3852 | -0.037 (-0.185 to +0.093), 18 days |
| B_v13_diversified_cap2 | all | 5400 | 378 | 0.07 | 0.06062 | 0.0 | -0.722 (-1.333 to -0.222), 18 days |
| B3_diversified_cap3 | all | 5400 | 413 | 0.07648 | 0.06425 | 0.0 | -0.074 (-0.352 to +0.222), 18 days |
| C_balanced_marginal | all | 5400 | 422 | 0.07815 | 0.06452 | 0.4943 | +0.093 (-0.111 to +0.259), 18 days |
| D_uncertainty_adjusted | all | 5400 | 413 | 0.07648 | 0.0643 | 0.3767 | -0.074 (-0.444 to +0.296), 18 days |
| E_v52_calibrated_joint | all | 5400 | 417 | 0.07722 | 0.06466 | 0.3913 | +0.000 (+0.000 to +0.000), 18 days |
| F_bayesian_model_average | all | 5400 | 413 | 0.07648 | 0.0645 | 0.3674 | -0.074 (-0.333 to +0.185), 18 days |
| G_scenario_robust | all | 5400 | 394 | 0.07296 | 0.06153 | 0.3496 | -0.426 (-1.389 to +0.500), 18 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 2751 | 183.5 / 200 (1.27) | 183.2 / 200 (1.3) |
| 1-1 | 2751 | 312.3 / 335 (1.36) | 311.2 / 335 (1.44) |
| draw | 2751 | 670.2 / 737 (2.98) | 667.7 / 737 (3.1) |
| under_1_5 | 2751 | 636.1 / 660 (1.09) | 634.3 / 660 (1.18) |
| under_2_5 | 2751 | 1282.7 / 1286 (0.13) | 1282.1 / 1286 (0.15) |
| four_plus | 2751 | 877.1 / 896 (0.79) | 875.5 / 896 (0.85) |
| both_score | 2751 | 1475.5 / 1493 (0.68) | 1474.7 / 1493 (0.71) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 750 | 0.0384 | 0.0382 | 0.0373 |
| 0.05-0.08 | 1298 | 0.0646 | 0.0645 | 0.0724 |
| 0.08-0.11 | 538 | 0.0908 | 0.0915 | 0.1022 |
| 0.11-0.15 | 144 | 0.1267 | 0.1279 | 0.1319 |
| 0.15-1.00 | 21 | 0.1648 | 0.1661 | 0.1905 |

## 6. Terms chosen across the walk-forward days

* pool_dc: 17 of 18 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production_dc_pool | +0.00148 (+0.00069 to +0.00232), 18 days | +0.00149 (+0.00010 to +0.00279), 7 days | +0.013 (-0.030 to +0.055), 18 days | 108 / 106 of 2255 | 0.01544 | no |
| all_terms_forward_selection | -0.00173 (-0.00791 to +0.00340), 18 days | -0.00037 (-0.00445 to +0.00425), 7 days | +0.073 (-0.206 to +0.366), 18 days | 108 / 125 of 2255 | 0.88106 | no |
| conservative_forward_selection | -0.00184 (-0.00640 to +0.00177), 18 days | +0.00019 (-0.00268 to +0.00342), 7 days | +0.099 (-0.108 to +0.312), 18 days | 108 / 107 of 2255 | 0.98456 | no |
| low_goal_and_draw_fixed | -0.00164 (-0.00540 to +0.00215), 18 days | -0.00073 (-0.00635 to +0.00623), 7 days | -0.191 (-0.510 to +0.114), 18 days | 108 / 95 of 2255 | 0.88106 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

