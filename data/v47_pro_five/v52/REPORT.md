# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-31T21:02:42.609413+00:00. Settled games: 4613 (2026-11-19 to 2026-12-31). Walk-forward test days: 2026-11-27 to 2026-12-31; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-31T21:02:42.609413+00:00 on 4613 games through 2026-12-31.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.379396, "w_goals": 0.294595}.
* Inner split gain: 0.001763 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 3448 | 2.943 / 2.94116 | 0.93006 / 0.93004 | 0.20104 / 0.20101 | 429 / 425 | 1673 / 1675 | 1764 / 1762 |
| final | 630 | 2.85717 / 2.8534 | 0.92319 / 0.92305 | 0.19829 / 0.19832 | 90 / 89 | 329 / 333 | 320 / 320 |
| all | 4078 | 2.92974 / 2.9276 | 0.929 / 0.92896 | 0.20061 / 0.2006 | 519 / 514 | 2002 / 2008 | 2084 / 2082 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00138 (-0.00006 to +0.00287), 28 days; big games only (280): +0.00513 (+0.00108 to +0.01000), 24 days
* final: +0.00265 (-0.00052 to +0.00564), 7 days; big games only (20): +0.00607 (-0.01309 to +0.02437), 5 days
* all: +0.00163 (+0.00025 to +0.00298), 35 days; big games only (300): +0.00529 (+0.00075 to +0.01040), 29 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 272706 | 18204 / 18204 | 18358.4 / 17896.2 | -0.033 (-0.319 to +0.162), 28 days |
| development, big games | 2677 | 122 / 122 | 160.9 / 158.4 | +0.049 (-0.066 to +0.227), 22 days |
| final, all leagues | 33682 | 2305 / 2370 | 2386.8 / 2308.1 | +0.154 (-0.174 to +0.435), 7 days |
| final, big games | 42 | 1 / 1 | 2.7 / 2.5 | +0.000 (+0.000 to +0.000), 4 days |
| all, all leagues | 306388 | 20509 / 20574 | 20745.2 / 20204.3 | +0.004 (-0.245 to +0.172), 35 days |
| all, big games | 2719 | 123 / 123 | 163.6 / 161.0 | +0.041 (-0.050 to +0.192), 26 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 8400 | 580 | 0.06905 | 0.06754 | 0.3707 | -0.060 (-0.286 to +0.250), 28 days |
| B_v13_diversified_cap2 | development | 8400 | 535 | 0.06369 | 0.06344 | 0.0 | -0.595 (-1.036 to -0.167), 28 days |
| B3_diversified_cap3 | development | 8400 | 580 | 0.06905 | 0.06721 | 0.0 | -0.060 (-0.274 to +0.143), 28 days |
| C_balanced_marginal | development | 8400 | 580 | 0.06905 | 0.06744 | 0.4701 | -0.060 (-0.250 to +0.131), 28 days |
| D_uncertainty_adjusted | development | 8400 | 563 | 0.06702 | 0.06723 | 0.3606 | -0.262 (-0.548 to -0.012), 28 days |
| E_v52_calibrated_joint | development | 8400 | 585 | 0.06964 | 0.0676 | 0.3773 | +0.000 (+0.000 to +0.000), 28 days |
| F_bayesian_model_average | development | 8400 | 566 | 0.06738 | 0.06737 | 0.3435 | -0.226 (-0.476 to +0.012), 28 days |
| G_scenario_robust | development | 8400 | 582 | 0.06929 | 0.06446 | 0.344 | -0.036 (-0.714 to +0.679), 28 days |
| A_v51_max_probability | final | 2100 | 182 | 0.08667 | 0.0731 | 0.3805 | +0.000 (-0.476 to +0.524), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 169 | 0.08048 | 0.06866 | 0.0 | -0.619 (-1.238 to +0.048), 7 days |
| B3_diversified_cap3 | final | 2100 | 187 | 0.08905 | 0.07279 | 0.0 | +0.238 (-0.429 to +1.000), 7 days |
| C_balanced_marginal | final | 2100 | 182 | 0.08667 | 0.07302 | 0.4895 | +0.000 (-0.333 to +0.333), 7 days |
| D_uncertainty_adjusted | final | 2100 | 183 | 0.08714 | 0.07283 | 0.3733 | +0.048 (-0.524 to +0.619), 7 days |
| E_v52_calibrated_joint | final | 2100 | 182 | 0.08667 | 0.0732 | 0.3914 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 187 | 0.08905 | 0.07291 | 0.3567 | +0.238 (-0.238 to +0.714), 7 days |
| G_scenario_robust | final | 2100 | 208 | 0.09905 | 0.06994 | 0.3305 | +1.238 (-0.095 to +2.810), 7 days |
| A_v51_max_probability | all | 10500 | 762 | 0.07257 | 0.06865 | 0.3727 | -0.048 (-0.257 to +0.219), 35 days |
| B_v13_diversified_cap2 | all | 10500 | 704 | 0.06705 | 0.06449 | 0.0 | -0.600 (-0.971 to -0.248), 35 days |
| B3_diversified_cap3 | all | 10500 | 767 | 0.07305 | 0.06833 | 0.0 | -0.000 (-0.219 to +0.238), 35 days |
| C_balanced_marginal | all | 10500 | 762 | 0.07257 | 0.06856 | 0.474 | -0.048 (-0.219 to +0.114), 35 days |
| D_uncertainty_adjusted | all | 10500 | 746 | 0.07105 | 0.06835 | 0.3631 | -0.200 (-0.448 to +0.029), 35 days |
| E_v52_calibrated_joint | all | 10500 | 767 | 0.07305 | 0.06872 | 0.3801 | +0.000 (+0.000 to +0.000), 35 days |
| F_bayesian_model_average | all | 10500 | 753 | 0.07171 | 0.06848 | 0.3461 | -0.133 (-0.352 to +0.086), 35 days |
| G_scenario_robust | all | 10500 | 790 | 0.07524 | 0.06556 | 0.3413 | +0.219 (-0.438 to +0.886), 35 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 4078 | 290.2 / 295 (0.3) | 287.9 / 295 (0.43) |
| 1-1 | 4078 | 472.9 / 483 (0.49) | 466.1 / 483 (0.84) |
| draw | 4078 | 1016.0 / 1077 (2.22) | 1003.2 / 1077 (2.7) |
| under_1_5 | 4078 | 979.3 / 991 (0.44) | 967.9 / 991 (0.87) |
| under_2_5 | 4078 | 1952.0 / 1930 (-0.7) | 1938.8 / 1930 (-0.28) |
| four_plus | 4078 | 1257.6 / 1306 (1.68) | 1265.8 / 1306 (1.39) |
| both_score | 4078 | 2154.7 / 2169 (0.46) | 2154.5 / 2169 (0.46) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 1062 | 0.0383 | 0.0383 | 0.0424 |
| 0.05-0.08 | 1755 | 0.0639 | 0.0642 | 0.065 |
| 0.08-0.11 | 845 | 0.0925 | 0.0938 | 0.0852 |
| 0.11-0.15 | 313 | 0.1275 | 0.1288 | 0.1438 |
| 0.15-1.00 | 103 | 0.1666 | 0.1688 | 0.1845 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 21 of 35 days
* pool_dc: 34 of 35 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00163 (+0.00025 to +0.00298), 35 days | +0.00265 (-0.00052 to +0.00564), 7 days | +0.004 (-0.245 to +0.172), 35 days | 123 / 123 of 2719 | 0.00834 | yes |
| production_dc_pool | +0.00137 (+0.00049 to +0.00225), 35 days | +0.00242 (+0.00077 to +0.00403), 7 days | -0.045 (-0.266 to +0.095), 35 days | 123 / 121 of 2719 | 0.02048 | no |
| all_terms_forward_selection | +0.00037 (-0.00344 to +0.00399), 35 days | +0.00500 (+0.00010 to +0.00986), 7 days | +0.054 (-0.246 to +0.280), 35 days | 123 / 146 of 2719 | 0.24978 | no |
| conservative_forward_selection | -0.00040 (-0.00346 to +0.00230), 35 days | +0.00450 (+0.00185 to +0.00727), 7 days | +0.065 (-0.102 to +0.242), 35 days | 123 / 123 of 2719 | 0.63206 | no |
| low_goal_and_draw_fixed | -0.00022 (-0.00262 to +0.00236), 35 days | +0.00065 (-0.00237 to +0.00369), 7 days | -0.072 (-0.274 to +0.136), 35 days | 123 / 107 of 2719 | 0.75022 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

