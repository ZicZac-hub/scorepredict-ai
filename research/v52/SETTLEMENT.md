# Settlement and display audit of official predictions

Checked 2026-12-15T00:32:13.125808+00:00. A leg is overdue when it is still pending four hours after kickoff.

## Legs by state

| Series | Verified | Pending | Void |
| --- | --- | --- | --- |
| v48_daily | 16 | 0 | 0 |
| v51_big | 8 | 0 | 0 |
| v52_big | 4 | 0 | 0 |
| v51_world | 8 | 0 | 0 |
| v52_world | 4 | 0 | 0 |
| v51_single | 4 | 0 | 0 |
| v52_single | 2 | 0 | 0 |
| v51_every_game | 423 | 2 | 2 |
| v52_every_game | 156 | 2 | 0 |

## Time from full time to the verified result

| Series | Verified legs | Median minutes | 90th percentile | Within 60 min | Over 4 h |
| --- | --- | --- | --- | --- | --- |
| v48_daily | 16 | 37.5 | 258.5 | 10 | 3 |
| v51_big | 8 | 153.3 | 258.5 | 2 | 3 |
| v52_big | 4 | 152.0 | 152.0 | 2 | 0 |
| v51_world | 8 | 8.8 | 153.3 | 6 | 0 |
| v52_world | 4 | 8.8 | 8.8 | 3 | 0 |
| v51_single | 4 | 255.6 | 255.6 | 1 | 2 |
| v52_single | 2 | 153.3 | 12.2 | 1 | 0 |
| v51_every_game | 423 | 7.0 | 199.9 | 328 | 32 |
| v52_every_game | 156 | 5.7 | 152.1 | 133 | 8 |

## Overdue legs (2)

* v51_every_game Loznica v Metalac GM (2026-12-14T12:00:00+00:00, 12.5 h): awaiting_result; provider status at last check: NS
* v52_every_game Loznica v Metalac GM (2026-12-14T12:00:00+00:00, 12.5 h): awaiting_result; provider status at last check: NS

## Website against the grader

Doubles checked: 4; locked games checked: 575; problems: 1.

* {"kind": "game_final_differs", "fixture_id": "1604098", "site": "0-3", "grader": "void"}

## Registry validation

Registry totals match a fresh recount.

Series without a version number: {"pro_study1_baseline_v8": 3, "pro_study1_market_only": 1, "pro_study1_xg_market": 1, "pro_study1_xg_only": 1, "pro_study2_baseline_v8": 2, "pro_study3_baseline_v8": 4, "pro_study3_market_only": 3, "pro_study3_xg_market": 1, "pro_study3_xg_only": 1, "pro_study4_baseline_v8": 3, "pro_study4_market_only": 3, "pro_study4_xg_market": 2, "pro_study4_xg_only": 2, "professional": 26, "smart_double": 23}.
Identical line sets frozen by more than one series on the same pair and day: 742 (these rows are not independent trials).

| Series | Verified | Hits | Expected | z | Reading |
| --- | --- | --- | --- | --- | --- |
| legacy_v6_balanced | 84 | 2 | 4.57 | -1.24 | consistent with its own probabilities |
| legacy_v6_diversified | 84 | 1 | 3.5 | -1.37 | consistent with its own probabilities |
| legacy_v6_original | 84 | 2 | 4.63 | -1.26 | consistent with its own probabilities |
| professional | 26 | 3 | 1.76 | 0.97 | consistent with its own probabilities |
| smart_double | 23 | 1 | 1.49 | -0.42 | consistent with its own probabilities |
| v14_robust | 10 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v21_baseline_v8 | 26 | 1 | 2.06 | -0.77 | consistent with its own probabilities |
| v21_bivariate_poisson_c012 | 26 | 1 | 2.14 | -0.82 | consistent with its own probabilities |
| v21_negative_binomial_r3 | 26 | 0 | 2.18 | -1.55 | consistent with its own probabilities |
| v21_poisson_marginal | 26 | 1 | 2.05 | -0.76 | consistent with its own probabilities |
| v23_baseline_v8 | 27 | 3 | 1.89 | 0.84 | consistent with its own probabilities |
| v23_v23_market_form | 27 | 3 | 1.82 | 0.91 | consistent with its own probabilities |
| v25_analyst_baseline_five | 26 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_analyst_robust_five | 26 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_anchored | 16 | 1 | 1.26 | -0.24 | consistent with its own probabilities |
| v25_anchored_original_V25_robust | 16 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_original_V8_optimal | 16 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_calibrated | 21 | 1 | 1.62 | -0.51 | consistent with its own probabilities |
| v26_original_V25_robust | 21 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_original_V8 | 21 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_V8_optimal | 18 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_robust | 18 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_quality_selection | 21 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_robustness_control | 21 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v29_distinct_pair | 16 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v35_high_goal_tilt_0_15 | 18 | 1 | 1.09 | -0.09 | consistent with its own probabilities |
| v35_low_goal_tilt_0_15 | 18 | 0 | 1.97 | -1.49 | consistent with its own probabilities |
| v35_temperature_flatten_1_15 | 18 | 1 | 1.18 | -0.17 | consistent with its own probabilities |
| v35_temperature_sharpen_0_85 | 18 | 1 | 1.83 | -0.65 | consistent with its own probabilities |
| v35_v25_anchored_75_25 | 18 | 1 | 1.44 | -0.38 | consistent with its own probabilities |
| v35_v8_original | 18 | 1 | 1.45 | -0.39 | consistent with its own probabilities |
| v36_baseline | 18 | 1 | 1.45 | -0.39 | consistent with its own probabilities |
| v36_tail_shift_0_10 | 18 | 1 | 1.2 | -0.19 | consistent with its own probabilities |
| v36_tail_temperature_1_10 | 18 | 1 | 1.26 | -0.24 | consistent with its own probabilities |
| v38_baseline | 17 | 1 | 1.38 | -0.33 | consistent with its own probabilities |
| v38_conditional_margin_125 | 17 | 1 | 1.37 | -0.33 | consistent with its own probabilities |
| v39_baseline | 17 | 1 | 1.38 | -0.33 | consistent with its own probabilities |
| v39_conditional_margin_125 | 17 | 1 | 1.37 | -0.33 | consistent with its own probabilities |
| v39_poisson_marginal | 17 | 1 | 1.37 | -0.33 | consistent with its own probabilities |
| v47_pro | 11 | 1 | 1.22 | -0.21 | consistent with its own probabilities |
| v8_auto | 26 | 1 | 2.18 | -0.84 | consistent with its own probabilities |

## Data sources of locked V52 predictions (main source: API-Football)

Legs: 163; mean share of evidence items from API-Football: 1.0.

* head_to_head: API-Football 140, none 23
* injuries: API-Football 67, none 96
* lineups: none 163
* odds: API-Football 163
* outside_prediction: API-Football 67, none 96
* players: API-Football 62, none 101
* provider_xg: API-Football 107, none 56
* results_and_settlement: API-Football 163
* team_history: API-Football 150, none 13
