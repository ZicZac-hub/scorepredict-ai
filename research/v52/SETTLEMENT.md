# Settlement and display audit of official predictions

Checked 2026-12-18T13:30:31.559247+00:00. A leg is overdue when it is still pending four hours after kickoff.

## Legs by state

| Series | Verified | Pending | Void |
| --- | --- | --- | --- |
| v48_daily | 22 | 2 | 0 |
| v51_big | 10 | 0 | 0 |
| v52_big | 10 | 0 | 0 |
| v51_world | 14 | 0 | 0 |
| v52_world | 10 | 2 | 0 |
| v51_single | 5 | 0 | 0 |
| v52_single | 3 | 0 | 0 |
| v51_every_game | 518 | 13 | 3 |
| v52_every_game | 263 | 24 | 1 |

## Time from full time to the verified result

| Series | Verified legs | Median minutes | 90th percentile | Within 60 min | Over 4 h |
| --- | --- | --- | --- | --- | --- |
| v48_daily | 22 | 37.5 | 258.5 | 14 | 4 |
| v51_big | 10 | 159.4 | 5230.7 | 2 | 4 |
| v52_big | 10 | 16.9 | 159.4 | 6 | 1 |
| v51_world | 14 | 8.8 | 25.1 | 12 | 0 |
| v52_world | 10 | 14.0 | 16.9 | 9 | 0 |
| v51_single | 5 | 255.6 | 258.5 | 1 | 3 |
| v52_single | 3 | 153.3 | 153.3 | 1 | 1 |
| v51_every_game | 518 | 7.0 | 198.5 | 414 | 34 |
| v52_every_game | 263 | 5.6 | 122.1 | 230 | 10 |

## Overdue legs (0)


## Website against the grader

Doubles checked: 7; locked games checked: 812; problems: 3.

* {"kind": "game_final_differs", "fixture_id": "1604098", "site": "0-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}

## Registry validation

Registry totals match a fresh recount.

Series without a version number: {"pro_study1_baseline_v8": 3, "pro_study1_market_only": 1, "pro_study1_xg_market": 1, "pro_study1_xg_only": 1, "pro_study2_baseline_v8": 2, "pro_study3_baseline_v8": 4, "pro_study3_market_only": 3, "pro_study3_xg_market": 1, "pro_study3_xg_only": 1, "pro_study4_baseline_v8": 3, "pro_study4_market_only": 3, "pro_study4_xg_market": 2, "pro_study4_xg_only": 2, "professional": 27, "smart_double": 24}.
Identical line sets frozen by more than one series on the same pair and day: 825 (these rows are not independent trials).

| Series | Verified | Hits | Expected | z | Reading |
| --- | --- | --- | --- | --- | --- |
| legacy_v6_balanced | 85 | 2 | 4.62 | -1.26 | consistent with its own probabilities |
| legacy_v6_diversified | 85 | 1 | 3.55 | -1.38 | consistent with its own probabilities |
| legacy_v6_original | 85 | 2 | 4.68 | -1.28 | consistent with its own probabilities |
| professional | 27 | 3 | 1.83 | 0.9 | consistent with its own probabilities |
| smart_double | 24 | 1 | 1.56 | -0.47 | consistent with its own probabilities |
| v14_robust | 10 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v21_baseline_v8 | 27 | 1 | 2.13 | -0.81 | consistent with its own probabilities |
| v21_bivariate_poisson_c012 | 27 | 1 | 2.22 | -0.86 | consistent with its own probabilities |
| v21_negative_binomial_r3 | 27 | 0 | 2.26 | -1.57 | consistent with its own probabilities |
| v21_poisson_marginal | 27 | 1 | 2.12 | -0.8 | consistent with its own probabilities |
| v23_baseline_v8 | 28 | 3 | 1.96 | 0.77 | consistent with its own probabilities |
| v23_v23_market_form | 28 | 3 | 1.88 | 0.85 | consistent with its own probabilities |
| v25_analyst_baseline_five | 27 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_analyst_robust_five | 27 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_anchored | 17 | 1 | 1.33 | -0.3 | consistent with its own probabilities |
| v25_anchored_original_V25_robust | 17 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_original_V8_optimal | 17 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_calibrated | 22 | 1 | 1.69 | -0.55 | consistent with its own probabilities |
| v26_original_V25_robust | 22 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_original_V8 | 22 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_V8_optimal | 19 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_robust | 19 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_quality_selection | 22 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_robustness_control | 22 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v29_distinct_pair | 17 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v35_high_goal_tilt_0_15 | 19 | 1 | 1.14 | -0.14 | consistent with its own probabilities |
| v35_low_goal_tilt_0_15 | 19 | 0 | 2.07 | -1.53 | consistent with its own probabilities |
| v35_temperature_flatten_1_15 | 19 | 1 | 1.24 | -0.22 | consistent with its own probabilities |
| v35_temperature_sharpen_0_85 | 19 | 1 | 1.93 | -0.71 | consistent with its own probabilities |
| v35_v25_anchored_75_25 | 19 | 1 | 1.51 | -0.43 | consistent with its own probabilities |
| v35_v8_original | 19 | 1 | 1.53 | -0.44 | consistent with its own probabilities |
| v36_baseline | 19 | 1 | 1.53 | -0.44 | consistent with its own probabilities |
| v36_tail_shift_0_10 | 19 | 1 | 1.26 | -0.24 | consistent with its own probabilities |
| v36_tail_temperature_1_10 | 19 | 1 | 1.33 | -0.29 | consistent with its own probabilities |
| v38_baseline | 18 | 1 | 1.45 | -0.39 | consistent with its own probabilities |
| v38_conditional_margin_125 | 18 | 1 | 1.45 | -0.39 | consistent with its own probabilities |
| v39_baseline | 18 | 1 | 1.45 | -0.39 | consistent with its own probabilities |
| v39_conditional_margin_125 | 18 | 1 | 1.45 | -0.39 | consistent with its own probabilities |
| v39_poisson_marginal | 18 | 1 | 1.44 | -0.39 | consistent with its own probabilities |
| v47_pro | 12 | 1 | 1.33 | -0.31 | consistent with its own probabilities |
| v48_bookmaker | 10 | 0 | 0.9 | -1.0 | consistent with its own probabilities |
| v48_daily | 11 | 0 | 1.0 | -1.05 | consistent with its own probabilities |
| v49 | 10 | 0 | 1.01 | -1.06 | consistent with its own probabilities |
| v8_auto | 27 | 1 | 2.25 | -0.87 | consistent with its own probabilities |

## Data sources of locked V52 predictions (main source: API-Football)

Legs: 300; mean share of evidence items from API-Football: 1.0.

* head_to_head: API-Football 223, none 77
* injuries: API-Football 152, none 148
* lineups: none 300
* odds: API-Football 300
* outside_prediction: API-Football 152, none 148
* players: API-Football 115, none 185
* provider_xg: API-Football 159, none 141
* results_and_settlement: API-Football 300
* team_history: API-Football 266, none 34
