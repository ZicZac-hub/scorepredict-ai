# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-15T00:22:35.018475+00:00. Settled games: 3272 (2026-11-19 to 2026-12-14). Walk-forward test days: 2026-11-27 to 2026-12-14; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's market base. **Base live:** V51's full-evidence grid.

## 1. Layer in force for new predictions

* Fitted 2026-12-15T00:22:35.018475+00:00 on 3272 games through 2026-12-14.
* Terms switched on: pool_dc.
* Parameters: {"w_dc": 0.384226}.
* Inner split gain: 0.001739 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 1822 | 2.92913 / 2.92706 | 0.92905 / 0.92909 | 0.1993 / 0.19933 | 231 / 230 | 905 / 904 | 941 / 941 |
| final | 914 | 2.93205 / 2.93074 | 0.92871 / 0.92877 | 0.19364 / 0.19371 | 119 / 119 | 452 / 455 | 478 / 476 |
| all | 2736 | 2.9301 / 2.92829 | 0.92894 / 0.92898 | 0.19741 / 0.19745 | 350 / 349 | 1357 / 1359 | 1419 / 1417 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00147 (+0.00059 to +0.00251), 11 days; big games only (118): +0.00187 (-0.00105 to +0.00545), 11 days
* final: +0.00159 (+0.00013 to +0.00306), 7 days; big games only (101): +0.00372 (-0.00046 to +0.00951), 7 days
* all: +0.00152 (+0.00070 to +0.00237), 18 days; big games only (219): +0.00259 (+0.00005 to +0.00576), 18 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 201737 | 14785 / 14745 | 13319.1 / 13156.1 | +0.022 (-0.030 to +0.067), 11 days |
| development, big games | 1160 | 68 / 68 | 69.9 / 69.6 | +0.000 (+0.000 to +0.000), 9 days |
| final, all leagues | 71026 | 5308 / 5325 | 4515.8 / 4456.7 | -0.005 (-0.088 to +0.083), 7 days |
| final, big games | 1095 | 40 / 38 | 64.1 / 63.4 | -0.085 (-0.208 to +0.000), 7 days |
| all, all leagues | 272763 | 20093 / 20070 | 17835.0 / 17612.8 | +0.012 (-0.034 to +0.054), 18 days |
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
| A_v51_max_probability | final | 2100 | 166 | 0.07905 | 0.06374 | 0.3686 | -0.048 (-0.381 to +0.238), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 149 | 0.07095 | 0.05984 | 0.0 | -0.857 (-1.952 to +0.048), 7 days |
| B3_diversified_cap3 | final | 2100 | 160 | 0.07619 | 0.06339 | 0.0 | -0.333 (-0.571 to -0.143), 7 days |
| C_balanced_marginal | final | 2100 | 170 | 0.08095 | 0.06361 | 0.4871 | +0.143 (-0.143 to +0.333), 7 days |
| D_uncertainty_adjusted | final | 2100 | 175 | 0.08333 | 0.06343 | 0.351 | +0.381 (-0.000 to +0.857), 7 days |
| E_v52_calibrated_joint | final | 2100 | 167 | 0.07952 | 0.06375 | 0.3805 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 172 | 0.0819 | 0.06361 | 0.339 | +0.238 (-0.048 to +0.571), 7 days |
| G_scenario_robust | final | 2100 | 144 | 0.06857 | 0.06066 | 0.3624 | -1.095 (-2.571 to +0.095), 7 days |
| A_v51_max_probability | all | 5400 | 410 | 0.07593 | 0.06452 | 0.3806 | -0.037 (-0.185 to +0.093), 18 days |
| B_v13_diversified_cap2 | all | 5400 | 371 | 0.0687 | 0.06051 | 0.0 | -0.759 (-1.370 to -0.259), 18 days |
| B3_diversified_cap3 | all | 5400 | 408 | 0.07556 | 0.06413 | 0.0 | -0.074 (-0.352 to +0.222), 18 days |
| C_balanced_marginal | all | 5400 | 417 | 0.07722 | 0.06439 | 0.4906 | +0.093 (-0.111 to +0.259), 18 days |
| D_uncertainty_adjusted | all | 5400 | 407 | 0.07537 | 0.06417 | 0.3722 | -0.093 (-0.463 to +0.278), 18 days |
| E_v52_calibrated_joint | all | 5400 | 412 | 0.0763 | 0.06453 | 0.3878 | +0.000 (+0.000 to +0.000), 18 days |
| F_bayesian_model_average | all | 5400 | 409 | 0.07574 | 0.06437 | 0.362 | -0.056 (-0.315 to +0.204), 18 days |
| G_scenario_robust | all | 5400 | 387 | 0.07167 | 0.0614 | 0.3469 | -0.463 (-1.426 to +0.444), 18 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 2736 | 182.3 / 198 (1.21) | 182.0 / 198 (1.23) |
| 1-1 | 2736 | 310.5 / 334 (1.42) | 309.4 / 334 (1.49) |
| draw | 2736 | 666.3 / 734 (3.03) | 663.8 / 734 (3.15) |
| under_1_5 | 2736 | 632.3 / 656 (1.09) | 630.4 / 656 (1.18) |
| under_2_5 | 2736 | 1275.2 / 1280 (0.19) | 1274.6 / 1280 (0.21) |
| four_plus | 2736 | 872.8 / 890 (0.72) | 871.3 / 890 (0.78) |
| both_score | 2736 | 1467.6 / 1484 (0.63) | 1466.9 / 1484 (0.66) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 748 | 0.0384 | 0.0382 | 0.0374 |
| 0.05-0.08 | 1291 | 0.0646 | 0.0645 | 0.0728 |
| 0.08-0.11 | 534 | 0.0908 | 0.0915 | 0.1011 |
| 0.11-0.15 | 142 | 0.1266 | 0.1278 | 0.1268 |
| 0.15-1.00 | 21 | 0.1648 | 0.1661 | 0.1905 |

## 6. Terms chosen across the walk-forward days

* pool_dc: 17 of 18 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production_dc_pool | +0.00152 (+0.00070 to +0.00237), 18 days | +0.00159 (+0.00013 to +0.00306), 7 days | +0.012 (-0.034 to +0.054), 18 days | 108 / 106 of 2255 | 0.01544 | no |
| all_terms_forward_selection | -0.00167 (-0.00785 to +0.00346), 18 days | -0.00022 (-0.00429 to +0.00434), 7 days | +0.072 (-0.207 to +0.364), 18 days | 108 / 125 of 2255 | 0.88106 | no |
| conservative_forward_selection | -0.00181 (-0.00639 to +0.00179), 18 days | +0.00026 (-0.00266 to +0.00347), 7 days | +0.100 (-0.107 to +0.312), 18 days | 108 / 107 of 2255 | 0.98456 | no |
| low_goal_and_draw_fixed | -0.00160 (-0.00537 to +0.00217), 18 days | -0.00064 (-0.00625 to +0.00629), 7 days | -0.208 (-0.525 to +0.096), 18 days | 108 / 95 of 2255 | 0.88106 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

