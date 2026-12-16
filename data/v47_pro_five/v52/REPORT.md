# V52 research: calibration layer, low/high-goal engines and five-line selection

Generated 2026-12-16T19:08:07.484575+00:00. Settled games: 3401 (2026-11-19 to 2026-12-16). Walk-forward test days: 2026-11-27 to 2026-12-16; final segment = last 7 days. Every number below is out of sample: the layer was refitted each day on earlier days only, its terms chosen on an inner split of those days.

**Base in research:** V51's market base. **Base live:** V51's full-evidence grid.

## 1. Layer in force for new predictions

* Fitted 2026-12-16T19:08:07.484575+00:00 on 3401 games through 2026-12-16.
* Terms switched on: pool_dc.
* Parameters: {"w_dc": 0.384993}.
* Inner split gain: 0.001618 nats per game.

## 2. V52 against its base, walk-forward

| Segment | Games | Log loss base / V52 | Brier base / V52 | RPS base / V52 | Top-1 hits | Top-5 hits | W/D/L correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| development | 1989 | 2.93666 / 2.93474 | 0.92946 / 0.92951 | 0.19846 / 0.19849 | 253 / 252 | 982 / 981 | 1034 / 1033 |
| final | 876 | 2.90915 / 2.90773 | 0.92817 / 0.92821 | 0.19739 / 0.19744 | 112 / 112 | 430 / 433 | 447 / 446 |
| all | 2865 | 2.92825 / 2.92648 | 0.92906 / 0.92911 | 0.19814 / 0.19817 | 365 / 364 | 1412 / 1414 | 1481 / 1479 |

Log-loss gain per game (positive = V52 better), mean of daily means with 95% day-bootstrap range:

* development: +0.00127 (+0.00042 to +0.00224), 13 days; big games only (130): +0.00347 (-0.00000 to +0.00732), 13 days
* final: +0.00169 (+0.00055 to +0.00285), 7 days; big games only (93): +0.00170 (-0.00128 to +0.00487), 6 days
* all: +0.00142 (+0.00072 to +0.00215), 20 days; big games only (223): +0.00291 (+0.00037 to +0.00598), 19 days

## 3. Exact five double on every same-day pair (Bet 1 = five most likely lines)

| Segment | Pairs | Hits base / V52 | Expected base / V52 | V52 - base, points per day |
| --- | --- | --- | --- | --- |
| development, all leagues | 207980 | 15249 / 15205 | 13718.1 / 13550.2 | +0.009 (-0.036 to +0.051), 13 days |
| development, big games | 1199 | 74 / 74 | 71.7 / 71.4 | +0.000 (+0.000 to +0.000), 11 days |
| final, all leagues | 68863 | 5055 / 5074 | 4394.3 / 4336.2 | +0.006 (-0.070 to +0.083), 7 days |
| final, big games | 1062 | 34 / 32 | 62.7 / 62.0 | -0.099 (-0.243 to +0.000), 6 days |
| all, all leagues | 276843 | 20304 / 20279 | 18112.4 / 17886.4 | +0.008 (-0.032 to +0.048), 20 days |
| all, big games | 2261 | 108 / 106 | 134.4 / 133.3 | -0.035 (-0.095 to +0.000), 17 days |

## 4. Five-line selection arms (same sampled pairs, V52 grids)

Production arm: E (the five most likely lines of the V52 grid). An arm replaces it only if its daily gain has a 95% range above zero on unseen days.

| Arm | Segment | Pairs | Hits | Hit rate | Mean V52 coverage | Lines leaning 4+ times on one leg score | Arm - E, points per day |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A_v51_max_probability | development | 3900 | 303 | 0.07769 | 0.06467 | 0.3872 | -0.026 (-0.128 to +0.077), 13 days |
| B_v13_diversified_cap2 | development | 3900 | 270 | 0.06923 | 0.06063 | 0.0 | -0.872 (-1.641 to -0.231), 13 days |
| B3_diversified_cap3 | development | 3900 | 306 | 0.07846 | 0.06426 | 0.0 | +0.051 (-0.282 to +0.410), 13 days |
| C_balanced_marginal | development | 3900 | 306 | 0.07846 | 0.06454 | 0.4892 | +0.051 (-0.205 to +0.282), 13 days |
| D_uncertainty_adjusted | development | 3900 | 291 | 0.07462 | 0.0643 | 0.3833 | -0.333 (-0.692 to +0.026), 13 days |
| E_v52_calibrated_joint | development | 3900 | 304 | 0.07795 | 0.06468 | 0.3921 | +0.000 (+0.000 to +0.000), 13 days |
| F_bayesian_model_average | development | 3900 | 299 | 0.07667 | 0.06452 | 0.3731 | -0.128 (-0.436 to +0.205), 13 days |
| G_scenario_robust | development | 3900 | 298 | 0.07641 | 0.06156 | 0.3487 | -0.154 (-1.308 to +0.897), 13 days |
| A_v51_max_probability | final | 2100 | 155 | 0.07381 | 0.06551 | 0.3705 | -0.048 (-0.381 to +0.238), 7 days |
| B_v13_diversified_cap2 | final | 2100 | 145 | 0.06905 | 0.0615 | 0.0 | -0.524 (-1.000 to +0.000), 7 days |
| B3_diversified_cap3 | final | 2100 | 150 | 0.07143 | 0.06517 | 0.0 | -0.286 (-0.571 to -0.095), 7 days |
| C_balanced_marginal | final | 2100 | 158 | 0.07524 | 0.06538 | 0.4971 | +0.095 (-0.143 to +0.286), 7 days |
| D_uncertainty_adjusted | final | 2100 | 164 | 0.0781 | 0.06522 | 0.3552 | +0.381 (-0.095 to +0.905), 7 days |
| E_v52_calibrated_joint | final | 2100 | 156 | 0.07429 | 0.06552 | 0.3824 | +0.000 (+0.000 to +0.000), 7 days |
| F_bayesian_model_average | final | 2100 | 157 | 0.07476 | 0.06537 | 0.3562 | +0.048 (-0.190 to +0.286), 7 days |
| G_scenario_robust | final | 2100 | 131 | 0.06238 | 0.0623 | 0.359 | -1.190 (-2.667 to +0.095), 7 days |
| A_v51_max_probability | all | 6000 | 458 | 0.07633 | 0.06496 | 0.3813 | -0.033 (-0.167 to +0.100), 20 days |
| B_v13_diversified_cap2 | all | 6000 | 415 | 0.06917 | 0.06093 | 0.0 | -0.750 (-1.317 to -0.300), 20 days |
| B3_diversified_cap3 | all | 6000 | 456 | 0.076 | 0.06458 | 0.0 | -0.067 (-0.317 to +0.200), 20 days |
| C_balanced_marginal | all | 6000 | 464 | 0.07733 | 0.06484 | 0.492 | +0.067 (-0.117 to +0.233), 20 days |
| D_uncertainty_adjusted | all | 6000 | 455 | 0.07583 | 0.06462 | 0.3735 | -0.083 (-0.417 to +0.250), 20 days |
| E_v52_calibrated_joint | all | 6000 | 460 | 0.07667 | 0.06497 | 0.3887 | +0.000 (+0.000 to +0.000), 20 days |
| F_bayesian_model_average | all | 6000 | 456 | 0.076 | 0.06482 | 0.3672 | -0.067 (-0.317 to +0.150), 20 days |
| G_scenario_robust | all | 6000 | 429 | 0.0715 | 0.06182 | 0.3523 | -0.517 (-1.433 to +0.367), 20 days |

## 5. Low-goal and high-goal engines: predicted against observed (walk-forward)

| Outcome | Games | Base expected / observed (z) | V52 expected / observed (z) |
| --- | --- | --- | --- |
| 0-0 | 2865 | 191.5 / 210 (1.39) | 191.2 / 210 (1.42) |
| 1-1 | 2865 | 325.4 / 347 (1.28) | 324.1 / 347 (1.35) |
| draw | 2865 | 698.2 / 766 (2.97) | 695.6 / 766 (3.08) |
| under_1_5 | 2865 | 663.6 / 690 (1.19) | 661.6 / 690 (1.27) |
| under_2_5 | 2865 | 1337.3 / 1343 (0.22) | 1336.7 / 1343 (0.24) |
| four_plus | 2865 | 912.1 / 932 (0.81) | 910.5 / 932 (0.88) |
| both_score | 2865 | 1535.4 / 1550 (0.55) | 1534.5 / 1550 (0.59) |

0-0 by V52's predicted chance:

| Band | Games | V52 mean | Base mean | Observed |
| --- | --- | --- | --- | --- |
| 0.00-0.05 | 781 | 0.0384 | 0.0382 | 0.0371 |
| 0.05-0.08 | 1340 | 0.0646 | 0.0644 | 0.0731 |
| 0.08-0.11 | 568 | 0.0908 | 0.0915 | 0.1021 |
| 0.11-0.15 | 154 | 0.1267 | 0.1279 | 0.1299 |
| 0.15-1.00 | 22 | 0.1643 | 0.1655 | 0.2273 |

## 6. Terms chosen across the walk-forward days

* pool_dc: 19 of 20 days

## 7. Every layer variant tried (Holm correction over all of them)

| Variant | Log-loss gain per game, all test days | Final 7 days | Five-double points per day | Big-pair hits base / variant | Sign-test p | Significant after Holm |
| --- | --- | --- | --- | --- | --- | --- |
| production_dc_pool | +0.00142 (+0.00072 to +0.00215), 20 days | +0.00169 (+0.00055 to +0.00285), 7 days | +0.008 (-0.032 to +0.048), 20 days | 108 / 106 of 2261 | 0.00591 | yes |
| all_terms_forward_selection | -0.00140 (-0.00689 to +0.00317), 20 days | +0.00120 (-0.00333 to +0.00530), 7 days | +0.033 (-0.222 to +0.300), 20 days | 108 / 125 of 2261 | 0.86841 | no |
| conservative_forward_selection | -0.00147 (-0.00550 to +0.00173), 20 days | +0.00190 (-0.00006 to +0.00438), 7 days | +0.080 (-0.108 to +0.274), 20 days | 108 / 107 of 2261 | 0.94234 | no |
| low_goal_and_draw_fixed | -0.00143 (-0.00487 to +0.00194), 20 days | +0.00108 (-0.00450 to +0.00712), 7 days | -0.173 (-0.461 to +0.129), 20 days | 108 / 95 of 2261 | 0.74828 | no |

## 8. Reading

The V52 layer lowers the log loss of the real score on unseen days (95% range above zero). Its effect on the five-double hit rate is not distinguishable from zero on these days. At least one layer variant stays significant after a Holm correction for every variant tried. No 70% five-double rate is implied: five exact-score lines on two games cover about 6-12% of outcomes by the model's own numbers. V52 is not research-approved until its prospective locked picks beat V51 and the market on predeclared metrics with an adequate sample.

