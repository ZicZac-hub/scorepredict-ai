# Settlement and display audit of official predictions

Checked 2026-12-17T01:42:20.229202+00:00. A leg is overdue when it is still pending four hours after kickoff.

## Legs by state

| Series | Verified | Pending | Void |
| --- | --- | --- | --- |
| v48_daily | 20 | 0 | 0 |
| v51_big | 8 | 0 | 0 |
| v52_big | 8 | 0 | 0 |
| v51_world | 12 | 0 | 0 |
| v52_world | 8 | 0 | 0 |
| v51_single | 4 | 0 | 0 |
| v52_single | 2 | 0 | 0 |
| v51_every_game | 490 | 0 | 3 |
| v52_every_game | 223 | 0 | 1 |

## Time from full time to the verified result

| Series | Verified legs | Median minutes | 90th percentile | Within 60 min | Over 4 h |
| --- | --- | --- | --- | --- | --- |
| v48_daily | 20 | 37.5 | 401.2 | 12 | 4 |
| v51_big | 8 | 255.6 | 3029.7 | 0 | 4 |
| v52_big | 8 | 152.0 | 159.4 | 4 | 1 |
| v51_world | 12 | 14.0 | 25.1 | 10 | 0 |
| v52_world | 8 | 14.5 | 16.9 | 7 | 0 |
| v51_single | 4 | 258.5 | 258.5 | 0 | 3 |
| v52_single | 2 | 3029.7 | 153.3 | 0 | 1 |
| v51_every_game | 490 | 7.0 | 198.5 | 386 | 34 |
| v52_every_game | 223 | 5.4 | 152.1 | 191 | 10 |

## Overdue legs (0)


## Website against the grader

Doubles checked: 6; locked games checked: 707; problems: 3.

* {"kind": "game_final_differs", "fixture_id": "1604098", "site": "0-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}

## Registry validation

Registry totals match a fresh recount.

Series without a version number: {"pro_study1_baseline_v8": 3, "pro_study1_market_only": 1, "pro_study1_xg_market": 1, "pro_study1_xg_only": 1, "pro_study2_baseline_v8": 2, "pro_study3_baseline_v8": 4, "pro_study3_market_only": 3, "pro_study3_xg_market": 1, "pro_study3_xg_only": 1, "pro_study4_baseline_v8": 3, "pro_study4_market_only": 3, "pro_study4_xg_market": 2, "pro_study4_xg_only": 2, "professional": 27, "smart_double": 24}.
Identical line sets frozen by more than one series on the same pair and day: 787 (these rows are not independent trials).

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
| v48_daily | 10 | 0 | 0.92 | -1.01 | consistent with its own probabilities |
| v8_auto | 27 | 1 | 2.25 | -0.87 | consistent with its own probabilities |

## Data sources of locked V52 predictions (main source: API-Football)

Legs: 233; mean share of evidence items from API-Football: 1.0.

* head_to_head: API-Football 183, none 50
* injuries: API-Football 111, none 122
* lineups: none 233
* odds: API-Football 233
* outside_prediction: API-Football 111, none 122
* players: API-Football 86, none 147
* provider_xg: API-Football 131, none 102
* results_and_settlement: API-Football 233
* team_history: API-Football 200, none 33
