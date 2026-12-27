# Settlement and display audit of official predictions

Checked 2026-12-27T19:37:13.068799+00:00. A leg is overdue when it is still pending four hours after kickoff.

## Legs by state

| Series | Verified | Pending | Void |
| --- | --- | --- | --- |
| v48_daily | 41 | 0 | 1 |
| v51_big | 22 | 0 | 0 |
| v52_big | 30 | 0 | 0 |
| v51_world | 32 | 0 | 2 |
| v52_world | 28 | 0 | 2 |
| v51_single | 12 | 0 | 0 |
| v52_single | 13 | 0 | 0 |
| v51_every_game | 1163 | 6 | 19 |
| v52_every_game | 1400 | 13 | 22 |

## Time from full time to the verified result

| Series | Verified legs | Median minutes | 90th percentile | Within 60 min | Over 4 h |
| --- | --- | --- | --- | --- | --- |
| v48_daily | 41 | 8.9 | 37.5 | 40 | 1 |
| v51_big | 22 | 4.1 | 12.2 | 21 | 1 |
| v52_big | 30 | 8.9 | 27.6 | 28 | 0 |
| v51_world | 32 | 8.9 | 20.8 | 31 | 0 |
| v52_world | 28 | 8.9 | 20.2 | 28 | 0 |
| v51_single | 12 | 3.4 | 9.6 | 12 | 0 |
| v52_single | 13 | 9.6 | 15.3 | 12 | 0 |
| v51_every_game | 1163 | 7.0 | 308.5 | 947 | 142 |
| v52_every_game | 1400 | 6.2 | 338.5 | 1131 | 174 |

## Overdue legs (0)


## Website against the grader

Doubles checked: 10; locked games checked: 2613; problems: 4.

* {"kind": "game_final_differs", "fixture_id": "1604098", "site": "0-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1641385", "site": "0-0", "grader": "void"}

## Registry validation

Registry totals match a fresh recount.

Series without a version number: {"pro_study1_baseline_v8": 3, "pro_study1_market_only": 1, "pro_study1_xg_market": 1, "pro_study1_xg_only": 1, "pro_study2_baseline_v8": 2, "pro_study3_baseline_v8": 4, "pro_study3_market_only": 3, "pro_study3_xg_market": 1, "pro_study3_xg_only": 1, "pro_study4_baseline_v8": 6, "pro_study4_market_only": 5, "pro_study4_xg_market": 4, "pro_study4_xg_only": 4, "professional": 33, "smart_double": 29}.
Identical line sets frozen by more than one series on the same pair and day: 1065 (these rows are not independent trials).

| Series | Verified | Hits | Expected | z | Reading |
| --- | --- | --- | --- | --- | --- |
| legacy_v6_balanced | 127 | 4 | 7.07 | -1.19 | consistent with its own probabilities |
| legacy_v6_diversified | 127 | 2 | 5.41 | -1.5 | consistent with its own probabilities |
| legacy_v6_original | 127 | 4 | 7.15 | -1.22 | consistent with its own probabilities |
| professional | 33 | 3 | 2.24 | 0.53 | consistent with its own probabilities |
| smart_double | 29 | 2 | 1.88 | 0.09 | consistent with its own probabilities |
| v14_robust | 11 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v15_AI_assisted | 13 | 0 | - | - | no line probabilities stored: calibration cannot be checked |
| v15_baseline_V8 | 13 | 0 | 1.09 | -1.1 | consistent with its own probabilities |
| v21_baseline_v8 | 33 | 1 | 2.58 | -1.02 | consistent with its own probabilities |
| v21_bivariate_poisson_c012 | 33 | 1 | 2.69 | -1.08 | consistent with its own probabilities |
| v21_negative_binomial_r3 | 33 | 0 | 2.73 | -1.73 | consistent with its own probabilities |
| v21_poisson_marginal | 33 | 1 | 2.57 | -1.02 | consistent with its own probabilities |
| v23_baseline_v8 | 35 | 3 | 2.42 | 0.39 | consistent with its own probabilities |
| v23_v23_market_form | 35 | 3 | 2.35 | 0.44 | consistent with its own probabilities |
| v25_analyst_baseline_five | 34 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_analyst_robust_five | 34 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_anchored | 22 | 1 | 1.66 | -0.54 | consistent with its own probabilities |
| v25_anchored_original_V25_robust | 22 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_original_V8_optimal | 22 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_calibrated | 29 | 1 | 2.15 | -0.82 | consistent with its own probabilities |
| v26_original_V25_robust | 29 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_original_V8 | 29 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_V8_optimal | 24 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_robust | 24 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_quality_selection | 27 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_robustness_control | 27 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v29_distinct_pair | 22 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v35_high_goal_tilt_0_15 | 24 | 1 | 1.41 | -0.35 | consistent with its own probabilities |
| v35_low_goal_tilt_0_15 | 24 | 0 | 2.52 | -1.68 | consistent with its own probabilities |
| v35_temperature_flatten_1_15 | 24 | 1 | 1.52 | -0.44 | consistent with its own probabilities |
| v35_temperature_sharpen_0_85 | 24 | 1 | 2.36 | -0.93 | consistent with its own probabilities |
| v35_v25_anchored_75_25 | 24 | 1 | 1.85 | -0.65 | consistent with its own probabilities |
| v35_v8_original | 24 | 1 | 1.87 | -0.66 | consistent with its own probabilities |
| v36_baseline | 24 | 1 | 1.87 | -0.66 | consistent with its own probabilities |
| v36_tail_shift_0_10 | 24 | 1 | 1.54 | -0.45 | consistent with its own probabilities |
| v36_tail_temperature_1_10 | 24 | 1 | 1.62 | -0.51 | consistent with its own probabilities |
| v38_baseline | 23 | 1 | 1.79 | -0.62 | consistent with its own probabilities |
| v38_conditional_margin_125 | 23 | 1 | 1.79 | -0.61 | consistent with its own probabilities |
| v39_baseline | 23 | 1 | 1.79 | -0.62 | consistent with its own probabilities |
| v39_conditional_margin_125 | 23 | 1 | 1.79 | -0.61 | consistent with its own probabilities |
| v39_poisson_marginal | 23 | 1 | 1.79 | -0.61 | consistent with its own probabilities |
| v47_pro | 22 | 2 | 2.66 | -0.43 | consistent with its own probabilities |
| v48_bookmaker | 19 | 1 | 1.68 | -0.55 | consistent with its own probabilities |
| v48_daily | 20 | 1 | 1.78 | -0.61 | consistent with its own probabilities |
| v49 | 18 | 1 | 2.02 | -0.76 | consistent with its own probabilities |
| v50_big | 13 | 0 | 0.89 | -0.98 | consistent with its own probabilities |
| v50_strong | 16 | 1 | 1.31 | -0.28 | consistent with its own probabilities |
| v51_big | 11 | 0 | 0.77 | -0.91 | consistent with its own probabilities |
| v51_world | 15 | 1 | 1.74 | -0.6 | consistent with its own probabilities |
| v52_big | 15 | 2 | 1.7 | 0.25 | consistent with its own probabilities |
| v52_world | 13 | 1 | 1.52 | -0.45 | consistent with its own probabilities |
| v8_auto | 33 | 1 | 2.69 | -1.08 | consistent with its own probabilities |

## Data sources of locked V52 predictions (main source: API-Football)

Legs: 1477; mean share of evidence items from API-Football: 0.9992.

* head_to_head: API-Football 1148, none 329
* injuries: API-Football 544, none 933
* lineups: API-Football 1, GOAL API (fallback) 10, none 1466
* odds: API-Football 1477
* outside_prediction: API-Football 671, none 806
* players: API-Football 351, none 1126
* provider_xg: API-Football 514, none 963
* results_and_settlement: API-Football 1477
* team_history: API-Football 1413, none 64
