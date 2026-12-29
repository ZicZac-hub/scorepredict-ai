# Settlement and display audit of official predictions

Checked 2026-12-29T21:52:11.192095+00:00. A leg is overdue when it is still pending four hours after kickoff.

## Legs by state

| Series | Verified | Pending | Void |
| --- | --- | --- | --- |
| v48_daily | 44 | 1 | 1 |
| v51_big | 23 | 1 | 0 |
| v52_big | 34 | 0 | 0 |
| v51_world | 36 | 0 | 2 |
| v52_world | 32 | 0 | 2 |
| v51_single | 12 | 1 | 0 |
| v52_single | 15 | 0 | 0 |
| v51_every_game | 1247 | 47 | 19 |
| v52_every_game | 1520 | 48 | 22 |

## Time from full time to the verified result

| Series | Verified legs | Median minutes | 90th percentile | Within 60 min | Over 4 h |
| --- | --- | --- | --- | --- | --- |
| v48_daily | 44 | 8.2 | 37.1 | 43 | 1 |
| v51_big | 23 | 4.1 | 12.2 | 22 | 1 |
| v52_big | 34 | 8.9 | 20.2 | 32 | 0 |
| v51_world | 36 | 8.8 | 20.8 | 35 | 0 |
| v52_world | 32 | 8.9 | 16.9 | 32 | 0 |
| v51_single | 12 | 3.4 | 9.6 | 12 | 0 |
| v52_single | 15 | 9.6 | 15.3 | 14 | 0 |
| v51_every_game | 1247 | 7.0 | 278.5 | 1030 | 142 |
| v52_every_game | 1520 | 6.2 | 293.5 | 1247 | 174 |

## Overdue legs (0)


## Website against the grader

Doubles checked: 10; locked games checked: 2893; problems: 4.

* {"kind": "game_final_differs", "fixture_id": "1604098", "site": "0-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1641385", "site": "0-0", "grader": "void"}

## Registry validation

Registry totals match a fresh recount.

Series without a version number: {"pro_study1_baseline_v8": 3, "pro_study1_market_only": 1, "pro_study1_xg_market": 1, "pro_study1_xg_only": 1, "pro_study2_baseline_v8": 2, "pro_study3_baseline_v8": 4, "pro_study3_market_only": 3, "pro_study3_xg_market": 1, "pro_study3_xg_only": 1, "pro_study4_baseline_v8": 6, "pro_study4_market_only": 5, "pro_study4_xg_market": 4, "pro_study4_xg_only": 4, "professional": 34, "smart_double": 30}.
Identical line sets frozen by more than one series on the same pair and day: 1147 (these rows are not independent trials).

| Series | Verified | Hits | Expected | z | Reading |
| --- | --- | --- | --- | --- | --- |
| legacy_v6_balanced | 129 | 4 | 7.19 | -1.23 | consistent with its own probabilities |
| legacy_v6_diversified | 129 | 2 | 5.5 | -1.53 | consistent with its own probabilities |
| legacy_v6_original | 129 | 4 | 7.28 | -1.25 | consistent with its own probabilities |
| professional | 34 | 3 | 2.3 | 0.48 | consistent with its own probabilities |
| smart_double | 30 | 2 | 1.95 | 0.03 | consistent with its own probabilities |
| v14_robust | 11 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v15_AI_assisted | 13 | 0 | - | - | no line probabilities stored: calibration cannot be checked |
| v15_baseline_V8 | 13 | 0 | 1.09 | -1.1 | consistent with its own probabilities |
| v21_baseline_v8 | 34 | 1 | 2.64 | -1.05 | consistent with its own probabilities |
| v21_bivariate_poisson_c012 | 34 | 1 | 2.76 | -1.1 | consistent with its own probabilities |
| v21_negative_binomial_r3 | 34 | 0 | 2.8 | -1.75 | consistent with its own probabilities |
| v21_poisson_marginal | 34 | 1 | 2.63 | -1.05 | consistent with its own probabilities |
| v23_baseline_v8 | 36 | 3 | 2.49 | 0.34 | consistent with its own probabilities |
| v23_v23_market_form | 36 | 3 | 2.43 | 0.38 | consistent with its own probabilities |
| v25_analyst_baseline_five | 36 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_analyst_robust_five | 36 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_anchored | 23 | 1 | 1.74 | -0.58 | consistent with its own probabilities |
| v25_anchored_original_V25_robust | 23 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_original_V8_optimal | 23 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_calibrated | 31 | 1 | 2.28 | -0.88 | consistent with its own probabilities |
| v26_original_V25_robust | 31 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_original_V8 | 31 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_V8_optimal | 24 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_robust | 24 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_quality_selection | 28 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_robustness_control | 28 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v29_distinct_pair | 23 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v35_high_goal_tilt_0_15 | 25 | 1 | 1.46 | -0.39 | consistent with its own probabilities |
| v35_low_goal_tilt_0_15 | 25 | 0 | 2.63 | -1.72 | consistent with its own probabilities |
| v35_temperature_flatten_1_15 | 25 | 1 | 1.58 | -0.48 | consistent with its own probabilities |
| v35_temperature_sharpen_0_85 | 25 | 1 | 2.46 | -0.98 | consistent with its own probabilities |
| v35_v25_anchored_75_25 | 25 | 1 | 1.92 | -0.69 | consistent with its own probabilities |
| v35_v8_original | 25 | 1 | 1.94 | -0.71 | consistent with its own probabilities |
| v36_baseline | 25 | 1 | 1.94 | -0.71 | consistent with its own probabilities |
| v36_tail_shift_0_10 | 25 | 1 | 1.61 | -0.49 | consistent with its own probabilities |
| v36_tail_temperature_1_10 | 25 | 1 | 1.69 | -0.55 | consistent with its own probabilities |
| v38_baseline | 24 | 1 | 1.87 | -0.66 | consistent with its own probabilities |
| v38_conditional_margin_125 | 24 | 1 | 1.86 | -0.66 | consistent with its own probabilities |
| v39_baseline | 24 | 1 | 1.87 | -0.66 | consistent with its own probabilities |
| v39_conditional_margin_125 | 24 | 1 | 1.86 | -0.66 | consistent with its own probabilities |
| v39_poisson_marginal | 24 | 1 | 1.86 | -0.66 | consistent with its own probabilities |
| v47_pro | 24 | 3 | 2.94 | 0.04 | consistent with its own probabilities |
| v48_bookmaker | 20 | 2 | 1.8 | 0.16 | consistent with its own probabilities |
| v48_daily | 21 | 1 | 1.89 | -0.68 | consistent with its own probabilities |
| v49 | 20 | 1 | 2.28 | -0.91 | consistent with its own probabilities |
| v50_big | 13 | 0 | 0.89 | -0.98 | consistent with its own probabilities |
| v50_strong | 18 | 1 | 1.53 | -0.45 | consistent with its own probabilities |
| v51_big | 11 | 0 | 0.77 | -0.91 | consistent with its own probabilities |
| v51_world | 17 | 1 | 2.01 | -0.76 | consistent with its own probabilities |
| v52_big | 17 | 2 | 1.95 | 0.04 | consistent with its own probabilities |
| v52_world | 15 | 1 | 1.77 | -0.62 | consistent with its own probabilities |
| v8_auto | 34 | 1 | 2.76 | -1.11 | consistent with its own probabilities |

## Data sources of locked V52 predictions (main source: API-Football)

Legs: 1638; mean share of evidence items from API-Football: 0.9993.

* head_to_head: API-Football 1289, none 349
* injuries: API-Football 558, none 1080
* lineups: API-Football 1, GOAL API (fallback) 10, none 1627
* odds: API-Football 1638
* outside_prediction: API-Football 767, none 871
* players: API-Football 397, none 1241
* provider_xg: API-Football 577, none 1061
* results_and_settlement: API-Football 1638
* team_history: API-Football 1574, none 64
