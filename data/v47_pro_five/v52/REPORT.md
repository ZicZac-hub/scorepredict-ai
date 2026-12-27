# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-27T09:25:23.612203+00:00. Settled games: 4102 (2026-11-19 to 2026-12-26). Walk-forward test days: 2026-11-27 to 2026-12-26; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-27T09:25:23.612203+00:00 on 4102 games through 2026-12-26.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.346591, "w_goals": 0.267555}.
* Inner split gain: 0.001373 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 2707 | 2.9495 / 2.9477 | 0.9309 / 0.93085 | 0.19926 / 0.19926 | 339 / 341 | 1305 / 1302 | 1402 / 1401 |
| final | 861 | 2.88895 / 2.88684 | 0.9245 / 0.92459 | 0.20438 / 0.2042 | 109 / 104 | 440 / 444 | 430 / 429 |
| all | 3568 | 2.93488 / 2.93302 | 0.92936 / 0.92934 | 0.2005 / 0.20045 | 448 / 445 | 1745 / 1746 | 1832 / 1830 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00178 (+0.00051 to +0.00324), 23 days; big games only (245): +0.00325 (-0.00048 to +0.00781), 21 days
* final: +0.00061 (-0.00366 to +0.00351), 7 days; big games only (36): +0.01199 (+0.00589 to +0.02137), 4 days
* all: +0.00151 (+0.00011 to +0.00287), 30 days; big games only (281): +0.00465 (+0.00088 to +0.00890), 25 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 204245 | 14386 / 14391 | 13636.5 / 13407.4 | +0.087 (+0.019 to +0.165), 23 days |
| development, big games | 2420 | 107 / 110 | 145.6 / 143.9 | +0.051 (+0.000 to +0.137), 19 days |
| final, all leagues | 71729 | 4138 / 4133 | 4984.5 / 4753.5 | -0.208 (-1.374 to +0.638), 7 days |
| final, big games | 257 | 9 / 12 | 15.3 / 14.6 | +0.801 (+0.000 to +1.667), 3 days |
| all, all leagues | 275974 | 18524 / 18524 | 18621.0 / 18160.9 | +0.018 (-0.271 to +0.235), 30 days |
| all, big games | 2677 | 116 / 122 | 160.9 / 158.5 | +0.153 (+0.014 to +0.338), 22 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 6900 | 444 | 0.06435 | 0.06618 | 0.3662 | -0.159 (-0.333 to +0.000), 23 days |
| B_v13_diversified_cap2 | development | 6900 | 426 | 0.06174 | 0.06215 | 0.0 | -0.420 (-0.884 to +0.029), 23 days |
| B3_diversified_cap3 | development | 6900 | 454 | 0.0658 | 0.06584 | 0.0 | -0.014 (-0.304 to +0.261), 23 days |
| C_balanced_marginal | development | 6900 | 460 | 0.06667 | 0.06606 | 0.468 | +0.072 (-0.130 to +0.290), 23 days |
| D_uncertainty_adjusted | development | 6900 | 429 | 0.06217 | 0.06582 | 0.3672 | -0.377 (-0.710 to -0.072), 23 days |
| E_v52_calibrated_joint | development | 6900 | 455 | 0.06594 | 0.06621 | 0.3749 | +0.000 (+0.000 to +0.000), 23 days |
| F_bayesian_model_average | development | 6900 | 439 | 0.06362 | 0.06601 | 0.3501 | -0.232 (-0.522 to +0.043), 23 days |
| G_scenario_robust | development | 6900 | 448 | 0.06493 | 0.06312 | 0.3294 | -0.101 (-0.870 to +0.638), 23 days |
| A_v51_max_probability | final | 2100 | 178 | 0.08476 | 0.07447 | 0.3843 | +0.143 (-0.905 to +1.333), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 164 | 0.0781 | 0.06999 | 0.0 | -0.524 (-1.333 to +0.286), 7 days |
| B3_diversified_cap3 | final | 2100 | 180 | 0.08571 | 0.07417 | 0.0 | +0.238 (-0.095 to +0.857), 7 days |
| C_balanced_marginal | final | 2100 | 179 | 0.08524 | 0.07441 | 0.4838 | +0.190 (-0.143 to +0.476), 7 days |
| D_uncertainty_adjusted | final | 2100 | 174 | 0.08286 | 0.07429 | 0.3348 | -0.048 (-0.571 to +0.429), 7 days |
| E_v52_calibrated_joint | final | 2100 | 175 | 0.08333 | 0.07459 | 0.38 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 176 | 0.08381 | 0.07429 | 0.3129 | +0.048 (-0.429 to +0.476), 7 days |
| G_scenario_robust | final | 2100 | 187 | 0.08905 | 0.07121 | 0.391 | +0.571 (-0.905 to +2.286), 7 days |
| A_v51_max_probability | all | 9000 | 622 | 0.06911 | 0.06811 | 0.3704 | -0.089 (-0.367 to +0.244), 30 days |
| B_v13_diversified_cap2 | all | 9000 | 590 | 0.06556 | 0.06398 | 0.0 | -0.444 (-0.833 to -0.044), 30 days |
| B3_diversified_cap3 | all | 9000 | 634 | 0.07044 | 0.06778 | 0.0 | +0.044 (-0.200 to +0.300), 30 days |
| C_balanced_marginal | all | 9000 | 639 | 0.071 | 0.06801 | 0.4717 | +0.100 (-0.067 to +0.289), 30 days |
| D_uncertainty_adjusted | all | 9000 | 603 | 0.067 | 0.0678 | 0.3597 | -0.300 (-0.600 to -0.033), 30 days |
| E_v52_calibrated_joint | all | 9000 | 630 | 0.07 | 0.06817 | 0.3761 | +0.000 (+0.000 to +0.000), 30 days |
| F_bayesian_model_average | all | 9000 | 615 | 0.06833 | 0.06794 | 0.3414 | -0.167 (-0.433 to +0.078), 30 days |
| G_scenario_robust | all | 9000 | 635 | 0.07056 | 0.06501 | 0.3438 | +0.056 (-0.656 to +0.756), 30 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3568 | 252.1 / 252 (-0.0) | 250.0 / 252 (0.14) |
| 1-1 | 3568 | 414.2 / 415 (0.04) | 408.1 / 415 (0.36) |
| draw | 3568 | 888.6 / 938 (1.93) | 877.1 / 938 (2.38) |
| under_1_5 | 3568 | 851.5 / 868 (0.66) | 842.9 / 868 (1.01) |
| under_2_5 | 3568 | 1701.6 / 1682 (-0.67) | 1691.5 / 1682 (-0.33) |
| four_plus | 3568 | 1105.9 / 1162 (2.08) | 1111.5 / 1162 (1.87) |
| both_score | 3568 | 1890.5 / 1903 (0.42) | 1889.6 / 1903 (0.45) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 934 | 0.0381 | 0.0382 | 0.0407 |
| 0.05-0.08 | 1542 | 0.064 | 0.0643 | 0.0661 |
| 0.08-0.11 | 761 | 0.0924 | 0.0937 | 0.0828 |
| 0.11-0.15 | 250 | 0.1276 | 0.1291 | 0.136 |
| 0.15-1.00 | 81 | 0.1666 | 0.169 | 0.1852 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 16 of 30 days
* pool_dc: 29 of 30 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00151 (+0.00011 to +0.00287), 30 days | +0.00061 (-0.00366 to +0.00351), 7 days | +0.018 (-0.271 to +0.235), 30 days | 116 / 122 of 2677 | 0.02139 | no |
| production_dc_pool | +0.00118 (+0.00025 to +0.00213), 30 days | +0.00078 (-0.00192 to +0.00278), 7 days | -0.035 (-0.307 to +0.165), 30 days | 116 / 119 of 2677 | 0.02139 | no |
| all_terms_forward_selection | -0.00056 (-0.00482 to +0.00332), 30 days | +0.00123 (-0.00770 to +0.00812), 7 days | +0.071 (-0.269 to +0.344), 30 days | 116 / 143 of 2677 | 0.29233 | no |
| conservative_forward_selection | -0.00128 (-0.00487 to +0.00177), 30 days | +0.00023 (-0.00998 to +0.00652), 7 days | +0.044 (-0.167 to +0.250), 30 days | 116 / 121 of 2677 | 0.8192 | no |
| low_goal_and_draw_fixed | -0.00046 (-0.00315 to +0.00238), 30 days | +0.00202 (-0.00015 to +0.00446), 7 days | -0.044 (-0.291 to +0.197), 30 days | 116 / 106 of 2677 | 0.8192 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

