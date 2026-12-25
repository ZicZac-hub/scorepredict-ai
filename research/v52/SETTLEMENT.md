# Settlement and display audit of official predictions

Checked 2026-12-25T20:20:45.423053+00:00. A leg is overdue when it is still pending four hours after kickoff.

## Legs by state

| Series | Verified | Pending | Void |
| --- | --- | --- | --- |
| v48_daily | 37 | 0 | 1 |
| v51_big | 18 | 0 | 0 |
| v52_big | 26 | 0 | 0 |
| v51_world | 28 | 0 | 2 |
| v52_world | 24 | 0 | 2 |
| v51_single | 9 | 0 | 0 |
| v52_single | 11 | 0 | 0 |
| v51_every_game | 968 | 0 | 13 |
| v52_every_game | 1118 | 2 | 16 |

## Time from full time to the verified result

| Series | Verified legs | Median minutes | 90th percentile | Within 60 min | Over 4 h |
| --- | --- | --- | --- | --- | --- |
| v48_daily | 37 | 9.6 | 37.5 | 36 | 1 |
| v51_big | 18 | 4.9 | 25.3 | 17 | 1 |
| v52_big | 26 | 8.9 | 18.2 | 25 | 0 |
| v51_world | 28 | 7.4 | 15.3 | 27 | 0 |
| v52_world | 24 | 8.8 | 15.3 | 24 | 0 |
| v51_single | 9 | 4.1 | 12.2 | 9 | 0 |
| v52_single | 11 | 9.6 | 26.4 | 10 | 0 |
| v51_every_game | 968 | 7.0 | 428.5 | 767 | 142 |
| v52_every_game | 1118 | 6.4 | 428.5 | 876 | 172 |

## Overdue legs (1)

* v52_every_game Dhaka Wanderers v Bangladesh Police (2026-12-25T08:30:00+00:00, 11.8 h): awaiting_result; provider status at last check: NS

## Website against the grader

Doubles checked: 10; locked games checked: 2107; problems: 4.

* {"kind": "game_final_differs", "fixture_id": "1604098", "site": "0-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1641385", "site": "0-0", "grader": "void"}

## Registry validation

Registry totals match a fresh recount.

Series without a version number: {"pro_study1_baseline_v8": 3, "pro_study1_market_only": 1, "pro_study1_xg_market": 1, "pro_study1_xg_only": 1, "pro_study2_baseline_v8": 2, "pro_study3_baseline_v8": 4, "pro_study3_market_only": 3, "pro_study3_xg_market": 1, "pro_study3_xg_only": 1, "pro_study4_baseline_v8": 5, "pro_study4_market_only": 4, "pro_study4_xg_market": 3, "pro_study4_xg_only": 3, "professional": 31, "smart_double": 28}.
Identical line sets frozen by more than one series on the same pair and day: 1002 (these rows are not independent trials).

| Series | Verified | Hits | Expected | z | Reading |
| --- | --- | --- | --- | --- | --- |
| legacy_v6_balanced | 112 | 3 | 6.16 | -1.31 | consistent with its own probabilities |
| legacy_v6_diversified | 112 | 2 | 4.72 | -1.28 | consistent with its own probabilities |
| legacy_v6_original | 112 | 3 | 6.24 | -1.34 | consistent with its own probabilities |
| professional | 31 | 3 | 2.08 | 0.66 | consistent with its own probabilities |
| smart_double | 28 | 1 | 1.82 | -0.63 | consistent with its own probabilities |
| v14_robust | 11 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v15_AI_assisted | 13 | 0 | - | - | no line probabilities stored: calibration cannot be checked |
| v15_baseline_V8 | 13 | 0 | 1.09 | -1.1 | consistent with its own probabilities |
| v21_baseline_v8 | 31 | 1 | 2.42 | -0.95 | consistent with its own probabilities |
| v21_bivariate_poisson_c012 | 31 | 1 | 2.53 | -1.0 | consistent with its own probabilities |
| v21_negative_binomial_r3 | 31 | 0 | 2.57 | -1.68 | consistent with its own probabilities |
| v21_poisson_marginal | 31 | 1 | 2.41 | -0.95 | consistent with its own probabilities |
| v23_baseline_v8 | 33 | 3 | 2.28 | 0.49 | consistent with its own probabilities |
| v23_v23_market_form | 33 | 3 | 2.22 | 0.54 | consistent with its own probabilities |
| v25_analyst_baseline_five | 32 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_analyst_robust_five | 32 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_anchored | 20 | 1 | 1.51 | -0.44 | consistent with its own probabilities |
| v25_anchored_original_V25_robust | 20 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_original_V8_optimal | 20 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_calibrated | 27 | 1 | 2.0 | -0.74 | consistent with its own probabilities |
| v26_original_V25_robust | 27 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_original_V8 | 27 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_V8_optimal | 22 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_robust | 22 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_quality_selection | 25 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_robustness_control | 25 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v29_distinct_pair | 20 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v35_high_goal_tilt_0_15 | 22 | 1 | 1.29 | -0.26 | consistent with its own probabilities |
| v35_low_goal_tilt_0_15 | 22 | 0 | 2.32 | -1.62 | consistent with its own probabilities |
| v35_temperature_flatten_1_15 | 22 | 1 | 1.4 | -0.35 | consistent with its own probabilities |
| v35_temperature_sharpen_0_85 | 22 | 1 | 2.17 | -0.84 | consistent with its own probabilities |
| v35_v25_anchored_75_25 | 22 | 1 | 1.7 | -0.56 | consistent with its own probabilities |
| v35_v8_original | 22 | 1 | 1.72 | -0.57 | consistent with its own probabilities |
| v36_baseline | 22 | 1 | 1.72 | -0.57 | consistent with its own probabilities |
| v36_tail_shift_0_10 | 22 | 1 | 1.42 | -0.36 | consistent with its own probabilities |
| v36_tail_temperature_1_10 | 22 | 1 | 1.49 | -0.42 | consistent with its own probabilities |
| v38_baseline | 21 | 1 | 1.64 | -0.52 | consistent with its own probabilities |
| v38_conditional_margin_125 | 21 | 1 | 1.63 | -0.52 | consistent with its own probabilities |
| v39_baseline | 21 | 1 | 1.64 | -0.52 | consistent with its own probabilities |
| v39_conditional_margin_125 | 21 | 1 | 1.63 | -0.52 | consistent with its own probabilities |
| v39_poisson_marginal | 21 | 1 | 1.64 | -0.52 | consistent with its own probabilities |
| v47_pro | 20 | 2 | 2.37 | -0.26 | consistent with its own probabilities |
| v48_bookmaker | 17 | 1 | 1.55 | -0.46 | consistent with its own probabilities |
| v48_daily | 18 | 1 | 1.64 | -0.53 | consistent with its own probabilities |
| v49 | 16 | 1 | 1.73 | -0.59 | consistent with its own probabilities |
| v50_big | 11 | 0 | 0.75 | -0.9 | consistent with its own probabilities |
| v50_strong | 13 | 1 | 1.01 | -0.01 | consistent with its own probabilities |
| v51_world | 13 | 1 | 1.45 | -0.4 | consistent with its own probabilities |
| v52_big | 13 | 2 | 1.4 | 0.54 | consistent with its own probabilities |
| v52_world | 11 | 1 | 1.24 | -0.23 | consistent with its own probabilities |
| v8_auto | 31 | 1 | 2.53 | -1.01 | consistent with its own probabilities |

## Data sources of locked V52 predictions (main source: API-Football)

Legs: 1172; mean share of evidence items from API-Football: 0.9991.

* head_to_head: API-Football 889, none 283
* injuries: API-Football 525, none 647
* lineups: API-Football 1, GOAL API (fallback) 10, none 1161
* odds: API-Football 1172
* outside_prediction: API-Football 522, none 650
* players: API-Football 292, none 880
* provider_xg: API-Football 436, none 736
* results_and_settlement: API-Football 1172
* team_history: API-Football 1108, none 64
