# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-29T21:32:21.447523+00:00. Settled games: 4455 (2026-11-19 to 2026-12-29). Walk-forward test days: 2026-11-27 to 2026-12-29; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's full-evidence grid, rebuilt with evidence weights from earlier days and prices usable 60 minutes before kickoff, as at the live lock. **Base live:** the same grid. (Until 18 Dec 2026 research used the market base and prices 20 minutes before kickoff.)

## 1. Layer in force for new predictions

* Fitted 2026-12-29T21:32:21.447523+00:00 on 4455 games through 2026-12-29.
* Terms switched on: pool_dc, goal_lines.
* Parameters: {"w_dc": 0.369529, "w_goals": 0.280077}.
* Inner split gain: 0.00172 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 3359 | 2.94394 / 2.94189 | 0.93052 / 0.93048 | 0.20066 / 0.20061 | 414 / 413 | 1621 / 1623 | 1721 / 1718 |
| final | 562 | 2.8543 / 2.85236 | 0.92189 / 0.92185 | 0.20325 / 0.20336 | 77 / 77 | 299 / 303 | 285 / 286 |
| all | 3921 | 2.93109 / 2.92906 | 0.92929 / 0.92924 | 0.20103 / 0.20101 | 491 / 490 | 1920 / 1926 | 2006 / 2004 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00206 (+0.00082 to +0.00343), 26 days; big games only (280): +0.00489 (+0.00067 to +0.00987), 24 days
* final: -0.00012 (-0.00410 to +0.00359), 7 days; big games only (10): -0.01045 (-0.02458 to +0.00063), 3 days
* all: +0.00160 (+0.00028 to +0.00297), 33 days; big games only (290): +0.00319 (-0.00119 to +0.00821), 27 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 270969 | 18001 / 18014 | 18209.1 / 17749.8 | +0.073 (+0.012 to +0.134), 26 days |
| development, big games | 2677 | 122 / 122 | 160.9 / 158.4 | +0.049 (-0.066 to +0.227), 22 days |
| final, all leagues | 29293 | 1940 / 1987 | 2055.5 / 1990.0 | -0.199 (-1.343 to +0.645), 7 days |
| final, big games | 18 | 1 / 1 | 1.1 / 1.1 | +0.000 (+0.000 to +0.000), 2 days |
| all, all leagues | 300262 | 19941 / 20001 | 20264.6 / 19739.9 | +0.015 (-0.245 to +0.197), 33 days |
| all, big games | 2695 | 123 / 123 | 162.0 / 159.5 | +0.045 (-0.056 to +0.202), 24 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 7800 | 501 | 0.06423 | 0.06634 | 0.3754 | -0.154 (-0.269 to -0.038), 26 days |
| B_v13_diversified_cap2 | development | 7800 | 473 | 0.06064 | 0.06227 | 0.0 | -0.513 (-0.987 to -0.064), 26 days |
| B3_diversified_cap3 | development | 7800 | 507 | 0.065 | 0.066 | 0.0 | -0.077 (-0.333 to +0.154), 26 days |
| C_balanced_marginal | development | 7800 | 508 | 0.06513 | 0.06624 | 0.4758 | -0.064 (-0.256 to +0.115), 26 days |
| D_uncertainty_adjusted | development | 7800 | 488 | 0.06256 | 0.06602 | 0.3655 | -0.321 (-0.615 to -0.064), 26 days |
| E_v52_calibrated_joint | development | 7800 | 513 | 0.06577 | 0.06639 | 0.3821 | +0.000 (+0.000 to +0.000), 26 days |
| F_bayesian_model_average | development | 7800 | 493 | 0.06321 | 0.06618 | 0.349 | -0.256 (-0.513 to -0.013), 26 days |
| G_scenario_robust | development | 7800 | 508 | 0.06513 | 0.06331 | 0.3372 | -0.064 (-0.667 to +0.526), 26 days |
| A_v51_max_probability | final | 2100 | 193 | 0.0919 | 0.07554 | 0.3943 | +0.190 (-0.714 to +1.333), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 169 | 0.08048 | 0.071 | 0.0 | -0.952 (-1.714 to -0.143), 7 days |
| B3_diversified_cap3 | final | 2100 | 190 | 0.09048 | 0.07523 | 0.0 | +0.048 (-0.524 to +0.810), 7 days |
| C_balanced_marginal | final | 2100 | 190 | 0.09048 | 0.07548 | 0.4838 | +0.048 (-0.333 to +0.381), 7 days |
| D_uncertainty_adjusted | final | 2100 | 181 | 0.08619 | 0.07533 | 0.3657 | -0.381 (-0.905 to +0.190), 7 days |
| E_v52_calibrated_joint | final | 2100 | 189 | 0.09 | 0.07567 | 0.3929 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 190 | 0.09048 | 0.07536 | 0.3557 | +0.048 (-0.524 to +0.619), 7 days |
| G_scenario_robust | final | 2100 | 208 | 0.09905 | 0.07229 | 0.3562 | +0.905 (-0.857 to +2.571), 7 days |
| A_v51_max_probability | all | 9900 | 694 | 0.0701 | 0.06829 | 0.3794 | -0.081 (-0.293 to +0.202), 33 days |
| B_v13_diversified_cap2 | all | 9900 | 642 | 0.06485 | 0.06412 | 0.0 | -0.606 (-1.010 to -0.182), 33 days |
| B3_diversified_cap3 | all | 9900 | 697 | 0.0704 | 0.06796 | 0.0 | -0.051 (-0.293 to +0.202), 33 days |
| C_balanced_marginal | all | 9900 | 698 | 0.07051 | 0.0682 | 0.4775 | -0.040 (-0.212 to +0.111), 33 days |
| D_uncertainty_adjusted | all | 9900 | 669 | 0.06758 | 0.06799 | 0.3656 | -0.333 (-0.576 to -0.101), 33 days |
| E_v52_calibrated_joint | all | 9900 | 702 | 0.07091 | 0.06836 | 0.3843 | +0.000 (+0.000 to +0.000), 33 days |
| F_bayesian_model_average | all | 9900 | 683 | 0.06899 | 0.06812 | 0.3504 | -0.192 (-0.414 to +0.040), 33 days |
| G_scenario_robust | all | 9900 | 716 | 0.07232 | 0.06521 | 0.3412 | +0.141 (-0.434 to +0.758), 33 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 3921 | 277.2 / 280 (0.18) | 275.0 / 280 (0.31) |
| 1-1 | 3921 | 454.4 / 460 (0.28) | 447.8 / 460 (0.61) |
| draw | 3921 | 975.9 / 1029 (1.97) | 963.4 / 1029 (2.45) |
| under_1_5 | 3921 | 936.7 / 946 (0.35) | 926.1 / 946 (0.76) |
| under_2_5 | 3921 | 1870.5 / 1851 (-0.64) | 1858.3 / 1851 (-0.24) |
| four_plus | 3921 | 1214.9 / 1259 (1.56) | 1222.2 / 1259 (1.3) |
| both_score | 3921 | 2077.1 / 2087 (0.32) | 2076.7 / 2087 (0.33) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 1037 | 0.0382 | 0.0383 | 0.0415 |
| 0.05-0.08 | 1696 | 0.0639 | 0.0642 | 0.0643 |
| 0.08-0.11 | 806 | 0.0925 | 0.0938 | 0.0844 |
| 0.11-0.15 | 288 | 0.1276 | 0.129 | 0.1424 |
| 0.15-1.00 | 94 | 0.1667 | 0.1691 | 0.2021 |

## 6. Terms chosen across the walk-forward days

* goal_lines: 19 of 33 days
* pool_dc: 32 of 33 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production | +0.00160 (+0.00028 to +0.00297), 33 days | -0.00012 (-0.00410 to +0.00359), 7 days | +0.015 (-0.245 to +0.197), 33 days | 123 / 123 of 2695 | 0.00228 | yes |
| production_dc_pool | +0.00134 (+0.00046 to +0.00222), 33 days | +0.00070 (-0.00178 to +0.00275), 7 days | -0.044 (-0.270 to +0.103), 33 days | 123 / 121 of 2695 | 0.01754 | no |
| all_terms_forward_selection | -0.00032 (-0.00417 to +0.00346), 33 days | -0.00242 (-0.01038 to +0.00372), 7 days | +0.058 (-0.235 to +0.304), 33 days | 123 / 146 of 2695 | 0.36417 | no |
| conservative_forward_selection | -0.00103 (-0.00420 to +0.00175), 33 days | -0.00165 (-0.01133 to +0.00404), 7 days | +0.075 (-0.099 to +0.288), 33 days | 123 / 123 of 2695 | 0.75657 | no |
| low_goal_and_draw_fixed | -0.00051 (-0.00305 to +0.00211), 33 days | +0.00097 (-0.00219 to +0.00410), 7 days | -0.068 (-0.287 to +0.144), 33 days | 123 / 110 of 2695 | 0.8519 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

