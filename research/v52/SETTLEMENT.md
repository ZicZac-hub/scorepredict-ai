# Settlement and display audit of official predictions

Checked 2027-01-02T10:21:23.694806+00:00. A leg is overdue when it is still pending four hours after kickoff.

## Legs by state

| Series | Verified | Pending | Void |
| --- | --- | --- | --- |
| v48_daily | 50 | 1 | 1 |
| v51_big | 27 | 1 | 0 |
| v52_big | 40 | 0 | 0 |
| v51_world | 41 | 1 | 2 |
| v52_world | 37 | 1 | 2 |
| v51_single | 14 | 0 | 0 |
| v52_single | 18 | 0 | 0 |
| v51_every_game | 1381 | 0 | 23 |
| v52_every_game | 1724 | 2 | 26 |

## Time from full time to the verified result

| Series | Verified legs | Median minutes | 90th percentile | Within 60 min | Over 4 h |
| --- | --- | --- | --- | --- | --- |
| v48_daily | 50 | 8.0 | 37.1 | 49 | 1 |
| v51_big | 27 | 4.1 | 12.2 | 26 | 1 |
| v52_big | 40 | 8.0 | 20.2 | 38 | 0 |
| v51_world | 41 | 7.4 | 20.8 | 40 | 0 |
| v52_world | 37 | 8.0 | 16.9 | 37 | 0 |
| v51_single | 14 | 3.4 | 9.6 | 14 | 0 |
| v52_single | 18 | 8.9 | 15.3 | 17 | 0 |
| v51_every_game | 1381 | 6.6 | 242.2 | 1164 | 142 |
| v52_every_game | 1724 | 5.8 | 248.5 | 1450 | 175 |

## Overdue legs (0)


## Website against the grader

Doubles checked: 10; locked games checked: 3146; problems: 7.

* {"kind": "game_final_differs", "fixture_id": "1604098", "site": "0-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1594964", "site": "3-2", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1641385", "site": "0-0", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1613451", "site": "1-1", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1594964", "site": "3-2", "grader": "void"}

## Registry validation

Registry totals match a fresh recount.

Series without a version number: {"pro_study1_baseline_v8": 3, "pro_study1_market_only": 1, "pro_study1_xg_market": 1, "pro_study1_xg_only": 1, "pro_study2_baseline_v8": 2, "pro_study3_baseline_v8": 4, "pro_study3_market_only": 3, "pro_study3_xg_market": 1, "pro_study3_xg_only": 1, "pro_study4_baseline_v8": 6, "pro_study4_market_only": 5, "pro_study4_xg_market": 4, "pro_study4_xg_only": 4, "professional": 37, "smart_double": 31}.
Identical line sets frozen by more than one series on the same pair and day: 1218 (these rows are not independent trials).

| Series | Verified | Hits | Expected | z | Reading |
| --- | --- | --- | --- | --- | --- |
| legacy_v6_balanced | 143 | 5 | 8.06 | -1.11 | consistent with its own probabilities |
| legacy_v6_diversified | 143 | 3 | 6.16 | -1.3 | consistent with its own probabilities |
| legacy_v6_original | 143 | 5 | 8.16 | -1.14 | consistent with its own probabilities |
| professional | 37 | 4 | 2.55 | 0.94 | consistent with its own probabilities |
| smart_double | 31 | 2 | 2.04 | -0.03 | consistent with its own probabilities |
| v14_robust | 11 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v15_AI_assisted | 15 | 0 | - | - | no line probabilities stored: calibration cannot be checked |
| v15_baseline_V8 | 15 | 0 | 1.26 | -1.18 | consistent with its own probabilities |
| v21_baseline_v8 | 37 | 1 | 2.89 | -1.16 | consistent with its own probabilities |
| v21_bivariate_poisson_c012 | 37 | 1 | 3.01 | -1.21 | consistent with its own probabilities |
| v21_negative_binomial_r3 | 37 | 0 | 3.08 | -1.84 | consistent with its own probabilities |
| v21_poisson_marginal | 37 | 1 | 2.88 | -1.16 | consistent with its own probabilities |
| v22_baseline_v8 | 12 | 2 | 0.78 | 1.43 | consistent with its own probabilities |
| v22_v22_research | 12 | 2 | 0.79 | 1.4 | consistent with its own probabilities |
| v23_baseline_v8 | 39 | 3 | 2.68 | 0.2 | consistent with its own probabilities |
| v23_v23_market_form | 39 | 3 | 2.63 | 0.23 | consistent with its own probabilities |
| v25_analyst_baseline_five | 38 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_analyst_robust_five | 38 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_anchored | 26 | 1 | 1.98 | -0.73 | consistent with its own probabilities |
| v25_anchored_original_V25_robust | 26 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_original_V8_optimal | 26 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_calibrated | 33 | 1 | 2.43 | -0.96 | consistent with its own probabilities |
| v26_original_V25_robust | 33 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_original_V8 | 33 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_V8_optimal | 26 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_robust | 26 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_quality_selection | 31 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_robustness_control | 31 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v29_distinct_pair | 26 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v35_high_goal_tilt_0_15 | 28 | 2 | 1.65 | 0.28 | consistent with its own probabilities |
| v35_low_goal_tilt_0_15 | 28 | 0 | 2.96 | -1.82 | consistent with its own probabilities |
| v35_temperature_flatten_1_15 | 28 | 1 | 1.78 | -0.61 | consistent with its own probabilities |
| v35_temperature_sharpen_0_85 | 28 | 1 | 2.76 | -1.12 | consistent with its own probabilities |
| v35_v25_anchored_75_25 | 28 | 1 | 2.16 | -0.82 | consistent with its own probabilities |
| v35_v8_original | 28 | 1 | 2.19 | -0.84 | consistent with its own probabilities |
| v36_baseline | 28 | 1 | 2.19 | -0.84 | consistent with its own probabilities |
| v36_tail_shift_0_10 | 28 | 1 | 1.81 | -0.62 | consistent with its own probabilities |
| v36_tail_temperature_1_10 | 28 | 1 | 1.9 | -0.68 | consistent with its own probabilities |
| v38_baseline | 27 | 1 | 2.11 | -0.8 | consistent with its own probabilities |
| v38_conditional_margin_125 | 27 | 1 | 2.11 | -0.79 | consistent with its own probabilities |
| v39_baseline | 27 | 1 | 2.11 | -0.8 | consistent with its own probabilities |
| v39_conditional_margin_125 | 27 | 1 | 2.11 | -0.79 | consistent with its own probabilities |
| v39_poisson_marginal | 27 | 1 | 2.11 | -0.8 | consistent with its own probabilities |
| v47_pro | 26 | 3 | 3.12 | -0.07 | consistent with its own probabilities |
| v48_bookmaker | 23 | 2 | 2.01 | -0.01 | consistent with its own probabilities |
| v48_daily | 24 | 1 | 2.11 | -0.8 | consistent with its own probabilities |
| v49 | 22 | 1 | 2.46 | -0.99 | consistent with its own probabilities |
| v50_big | 15 | 0 | 1.03 | -1.05 | consistent with its own probabilities |
| v50_strong | 20 | 1 | 1.7 | -0.56 | consistent with its own probabilities |
| v51_big | 13 | 0 | 0.92 | -1.0 | consistent with its own probabilities |
| v51_world | 19 | 1 | 2.18 | -0.85 | consistent with its own probabilities |
| v52_big | 20 | 2 | 2.3 | -0.21 | consistent with its own probabilities |
| v52_world | 17 | 1 | 1.94 | -0.72 | consistent with its own probabilities |
| v56_five | 10 | 3 | 0.99 | 2.14 | more hits than its probabilities claimed |
| v8_auto | 36 | 1 | 2.93 | -1.18 | consistent with its own probabilities |

## Data sources of locked V52 predictions (main source: API-Football)

Legs: 1809; mean share of evidence items from API-Football: 0.9994.

* head_to_head: API-Football 1438, none 371
* injuries: API-Football 582, none 1227
* lineups: API-Football 1, GOAL API (fallback) 10, none 1798
* odds: API-Football 1809
* outside_prediction: API-Football 893, none 916
* players: API-Football 448, none 1361
* provider_xg: API-Football 637, none 1172
* results_and_settlement: API-Football 1809
* team_history: API-Football 1745, none 64
