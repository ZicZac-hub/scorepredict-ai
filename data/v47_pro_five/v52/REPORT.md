# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-28T00:14:55.877484+00:00. Settled games: 4312 (2026-11-19 to 2026-12-27). Walk-forward test days: 2026-11-27 to 2026-12-27; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-28T00:14:55.877484+00:00 on 4312 games through 2026-12-27.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.365111, "w_goals": 0.313721}.
* Inner split gain: 0.001651 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 3074 | 2.95223 / 2.95027 | 0.93126 / 0.93121 | 0.20102 / 0.20102 | 384 / 381 | 1472 / 1468 | 1575 / 1577 |
| final | 704 | 2.86055 / 2.85737 | 0.92181 / 0.92176 | 0.19613 / 0.19575 | 87 / 92 | 371 / 376 | 368 / 363 |
| all | 3778 | 2.93515 / 2.93296 | 0.9295 / 0.92945 | 0.20011 / 0.20004 | 471 / 473 | 1843 / 1844 | 1943 / 1940 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00187 (+0.00070 to +0.00320), 24 days; big games only (262): +0.00356 (-0.00003 to +0.00812), 22 days
* final: +0.00161 (-0.00285 to +0.00501), 7 days; big games only (25): +0.01184 (+0.00605 to +0.02081), 4 days
* all: +0.00181 (+0.00047 to +0.00315), 31 days; big games only (287): +0.00483 (+0.00128 to +0.00885), 26 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 256571 | 17066 / 17060 | 17123.6 / 16728.3 | +0.079 (+0.014 to +0.148), 24 days |
| development, big games | 2556 | 116 / 119 | 153.0 / 151.0 | +0.077 (+0.000 to +0.184), 20 days |
| final, all leagues | 39503 | 2603 / 2688 | 2850.7 / 2743.3 | -0.011 (-0.947 to +0.786), 7 days |
| final, big games | 136 | 2 / 4 | 8.7 / 8.3 | +0.556 (+0.000 to +1.667), 3 days |
| all, all leagues | 296074 | 19669 / 19748 | 19974.3 / 19471.6 | +0.059 (-0.166 to +0.250), 31 days |
| all, big games | 2692 | 118 / 123 | 161.8 / 159.4 | +0.140 (+0.007 to +0.319), 23 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 7200 | 458 | 0.06361 | 0.06605 | 0.3776 | -0.125 (-0.264 to +0.028), 24 days |
| B_v13_diversified_cap2 | development | 7200 | 434 | 0.06028 | 0.06199 | 0.0 | -0.458 (-0.972 to +0.056), 24 days |
| B3_diversified_cap3 | development | 7200 | 466 | 0.06472 | 0.06569 | 0.0 | -0.014 (-0.292 to +0.250), 24 days |
| C_balanced_marginal | development | 7200 | 470 | 0.06528 | 0.06594 | 0.4758 | +0.042 (-0.139 to +0.194), 24 days |
| D_uncertainty_adjusted | development | 7200 | 441 | 0.06125 | 0.0657 | 0.376 | -0.361 (-0.708 to -0.056), 24 days |
| E_v52_calibrated_joint | development | 7200 | 467 | 0.06486 | 0.06609 | 0.3831 | +0.000 (+0.000 to +0.000), 24 days |
| F_bayesian_model_average | development | 7200 | 449 | 0.06236 | 0.06588 | 0.3586 | -0.250 (-0.528 to -0.000), 24 days |
| G_scenario_robust | development | 7200 | 466 | 0.06472 | 0.06301 | 0.3314 | -0.014 (-0.653 to +0.639), 24 days |
| A_v51_max_probability | final | 2100 | 190 | 0.09048 | 0.07516 | 0.3676 | +0.095 (-0.952 to +1.143), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 181 | 0.08619 | 0.07071 | 0.0 | -0.333 (-1.429 to +0.905), 7 days |
| B3_diversified_cap3 | final | 2100 | 189 | 0.09 | 0.07489 | 0.0 | +0.048 (-0.381 to +0.714), 7 days |
| C_balanced_marginal | final | 2100 | 190 | 0.09048 | 0.07508 | 0.4714 | +0.095 (-0.381 to +0.476), 7 days |
| D_uncertainty_adjusted | final | 2100 | 184 | 0.08762 | 0.07495 | 0.3176 | -0.190 (-0.667 to +0.286), 7 days |
| E_v52_calibrated_joint | final | 2100 | 188 | 0.08952 | 0.07528 | 0.371 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 185 | 0.0881 | 0.07499 | 0.3062 | -0.143 (-0.524 to +0.190), 7 days |
| G_scenario_robust | final | 2100 | 194 | 0.09238 | 0.07186 | 0.3676 | +0.286 (-1.190 to +2.000), 7 days |
| A_v51_max_probability | all | 9300 | 648 | 0.06968 | 0.06811 | 0.3754 | -0.075 (-0.333 to +0.194), 31 days |
| B_v13_diversified_cap2 | all | 9300 | 615 | 0.06613 | 0.06396 | 0.0 | -0.430 (-0.892 to +0.054), 31 days |
| B3_diversified_cap3 | all | 9300 | 655 | 0.07043 | 0.06777 | 0.0 | -0.000 (-0.247 to +0.247), 31 days |
| C_balanced_marginal | all | 9300 | 660 | 0.07097 | 0.068 | 0.4748 | +0.054 (-0.108 to +0.204), 31 days |
| D_uncertainty_adjusted | all | 9300 | 625 | 0.0672 | 0.06779 | 0.3628 | -0.323 (-0.602 to -0.065), 31 days |
| E_v52_calibrated_joint | all | 9300 | 655 | 0.07043 | 0.06816 | 0.3803 | +0.000 (+0.000 to +0.000), 31 days |
| F_bayesian_model_average | all | 9300 | 634 | 0.06817 | 0.06793 | 0.3468 | -0.226 (-0.462 to -0.011), 31 days |
| G_scenario_robust | all | 9300 | 660 | 0.07097 | 0.06501 | 0.3396 | +0.054 (-0.581 to +0.688), 31 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3778 | 266.3 / 271 (0.3) | 264.2 / 271 (0.44) |
| 1-1 | 3778 | 438.0 / 438 (0.0) | 431.6 / 438 (0.33) |
| draw | 3778 | 940.0 / 993 (2.01) | 928.0 / 993 (2.47) |
| under_1_5 | 3778 | 900.7 / 908 (0.28) | 891.1 / 908 (0.66) |
| under_2_5 | 3778 | 1800.3 / 1775 (-0.84) | 1789.0 / 1775 (-0.47) |
| four_plus | 3778 | 1172.1 / 1227 (1.98) | 1178.7 / 1227 (1.73) |
| both_score | 3778 | 2003.2 / 2013 (0.32) | 2002.5 / 2013 (0.35) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 998 | 0.0383 | 0.0383 | 0.0411 |
| 0.05-0.08 | 1645 | 0.0639 | 0.0642 | 0.0657 |
| 0.08-0.11 | 781 | 0.0925 | 0.0937 | 0.0832 |
| 0.11-0.15 | 266 | 0.1279 | 0.1293 | 0.1466 |
| 0.15-1.00 | 88 | 0.1666 | 0.1691 | 0.2045 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 17 of 31 days
* pool_dc: 30 of 31 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00181 (+0.00047 to +0.00315), 31 days | +0.00161 (-0.00285 to +0.00501), 7 days | +0.059 (-0.166 to +0.250), 31 days | 118 / 123 of 2692 | 0.01472 | no |
| production_dc_pool | +0.00134 (+0.00043 to +0.00223), 31 days | +0.00126 (-0.00135 to +0.00324), 7 days | -0.016 (-0.279 to +0.180), 31 days | 118 / 120 of 2692 | 0.01472 | no |
| all_terms_forward_selection | -0.00015 (-0.00428 to +0.00359), 31 days | +0.00154 (-0.00739 to +0.00861), 7 days | +0.053 (-0.279 to +0.309), 31 days | 118 / 145 of 2692 | 0.23656 | no |
| conservative_forward_selection | -0.00131 (-0.00470 to +0.00152), 31 days | -0.00014 (-0.01005 to +0.00621), 7 days | +0.038 (-0.157 to +0.231), 31 days | 118 / 120 of 2692 | 0.76344 | no |
| low_goal_and_draw_fixed | -0.00062 (-0.00330 to +0.00218), 31 days | +0.00145 (-0.00163 to +0.00432), 7 days | -0.070 (-0.300 to +0.159), 31 days | 118 / 106 of 2692 | 0.85948 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. After a Holm correction for every layer variant tried, none is significant: the gain is small and could come from having looked at several variants. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

