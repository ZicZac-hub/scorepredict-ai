# Settlement and display audit of official predictions

Checked 2027-01-01T10:42:20.592833+00:00. A leg is overdue when it is still pending four hours after kickoff.

## Legs by state

| Series | Verified | Pending | Void |
| --- | --- | --- | --- |
| v48_daily | 47 | 2 | 1 |
| v51_big | 26 | 0 | 0 |
| v52_big | 38 | 0 | 0 |
| v51_world | 38 | 0 | 2 |
| v52_world | 34 | 0 | 2 |
| v51_single | 14 | 0 | 0 |
| v52_single | 17 | 0 | 0 |
| v51_every_game | 1335 | 0 | 21 |
| v52_every_game | 1659 | 6 | 24 |

## Time from full time to the verified result

| Series | Verified legs | Median minutes | 90th percentile | Within 60 min | Over 4 h |
| --- | --- | --- | --- | --- | --- |
| v48_daily | 47 | 8.0 | 37.1 | 46 | 1 |
| v51_big | 26 | 4.1 | 12.2 | 25 | 1 |
| v52_big | 38 | 8.4 | 20.2 | 36 | 0 |
| v51_world | 38 | 8.0 | 20.8 | 37 | 0 |
| v52_world | 34 | 8.8 | 16.9 | 34 | 0 |
| v51_single | 14 | 3.4 | 9.6 | 14 | 0 |
| v52_single | 17 | 8.9 | 15.3 | 16 | 0 |
| v51_every_game | 1335 | 6.7 | 245.0 | 1118 | 142 |
| v52_every_game | 1659 | 6.1 | 263.5 | 1385 | 175 |

## Overdue legs (0)


## Website against the grader

Doubles checked: 10; locked games checked: 3035; problems: 7.

* {"kind": "game_final_differs", "fixture_id": "1604098", "site": "0-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1594964", "site": "3-2", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1641385", "site": "0-0", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1613451", "site": "1-1", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1594964", "site": "3-2", "grader": "void"}

## Registry validation

Registry totals match a fresh recount.

Series without a version number: {"pro_study1_baseline_v8": 3, "pro_study1_market_only": 1, "pro_study1_xg_market": 1, "pro_study1_xg_only": 1, "pro_study2_baseline_v8": 2, "pro_study3_baseline_v8": 4, "pro_study3_market_only": 3, "pro_study3_xg_market": 1, "pro_study3_xg_only": 1, "pro_study4_baseline_v8": 6, "pro_study4_market_only": 5, "pro_study4_xg_market": 4, "pro_study4_xg_only": 4, "professional": 36, "smart_double": 31}.
Identical line sets frozen by more than one series on the same pair and day: 1184 (these rows are not independent trials).

| Series | Verified | Hits | Expected | z | Reading |
| --- | --- | --- | --- | --- | --- |
| legacy_v6_balanced | 142 | 5 | 8.0 | -1.09 | consistent with its own probabilities |
| legacy_v6_diversified | 142 | 3 | 6.12 | -1.29 | consistent with its own probabilities |
| legacy_v6_original | 142 | 5 | 8.1 | -1.12 | consistent with its own probabilities |
| professional | 36 | 3 | 2.46 | 0.36 | consistent with its own probabilities |
| smart_double | 31 | 2 | 2.04 | -0.03 | consistent with its own probabilities |
| v14_robust | 11 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v15_AI_assisted | 15 | 0 | - | - | no line probabilities stored: calibration cannot be checked |
| v15_baseline_V8 | 15 | 0 | 1.26 | -1.18 | consistent with its own probabilities |
| v21_baseline_v8 | 36 | 1 | 2.8 | -1.12 | consistent with its own probabilities |
| v21_bivariate_poisson_c012 | 36 | 1 | 2.92 | -1.18 | consistent with its own probabilities |
| v21_negative_binomial_r3 | 36 | 0 | 2.98 | -1.81 | consistent with its own probabilities |
| v21_poisson_marginal | 36 | 1 | 2.79 | -1.12 | consistent with its own probabilities |
| v22_baseline_v8 | 11 | 2 | 0.72 | 1.55 | consistent with its own probabilities |
| v22_v22_research | 11 | 2 | 0.73 | 1.53 | consistent with its own probabilities |
| v23_baseline_v8 | 38 | 3 | 2.63 | 0.24 | consistent with its own probabilities |
| v23_v23_market_form | 38 | 3 | 2.57 | 0.28 | consistent with its own probabilities |
| v25_analyst_baseline_five | 37 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_analyst_robust_five | 37 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_anchored | 25 | 1 | 1.89 | -0.68 | consistent with its own probabilities |
| v25_anchored_original_V25_robust | 25 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_original_V8_optimal | 25 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_calibrated | 32 | 1 | 2.35 | -0.92 | consistent with its own probabilities |
| v26_original_V25_robust | 32 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_original_V8 | 32 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_V8_optimal | 25 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_robust | 25 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_quality_selection | 30 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_robustness_control | 30 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v29_distinct_pair | 25 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v35_high_goal_tilt_0_15 | 27 | 1 | 1.58 | -0.48 | consistent with its own probabilities |
| v35_low_goal_tilt_0_15 | 27 | 0 | 2.84 | -1.79 | consistent with its own probabilities |
| v35_temperature_flatten_1_15 | 27 | 1 | 1.71 | -0.56 | consistent with its own probabilities |
| v35_temperature_sharpen_0_85 | 27 | 1 | 2.65 | -1.07 | consistent with its own probabilities |
| v35_v25_anchored_75_25 | 27 | 1 | 2.08 | -0.78 | consistent with its own probabilities |
| v35_v8_original | 27 | 1 | 2.1 | -0.79 | consistent with its own probabilities |
| v36_baseline | 27 | 1 | 2.1 | -0.79 | consistent with its own probabilities |
| v36_tail_shift_0_10 | 27 | 1 | 1.74 | -0.58 | consistent with its own probabilities |
| v36_tail_temperature_1_10 | 27 | 1 | 1.83 | -0.63 | consistent with its own probabilities |
| v38_baseline | 26 | 1 | 2.02 | -0.75 | consistent with its own probabilities |
| v38_conditional_margin_125 | 26 | 1 | 2.02 | -0.75 | consistent with its own probabilities |
| v39_baseline | 26 | 1 | 2.02 | -0.75 | consistent with its own probabilities |
| v39_conditional_margin_125 | 26 | 1 | 2.02 | -0.75 | consistent with its own probabilities |
| v39_poisson_marginal | 26 | 1 | 2.02 | -0.75 | consistent with its own probabilities |
| v47_pro | 25 | 3 | 3.05 | -0.03 | consistent with its own probabilities |
| v48_bookmaker | 22 | 2 | 1.94 | 0.04 | consistent with its own probabilities |
| v48_daily | 23 | 1 | 2.04 | -0.77 | consistent with its own probabilities |
| v49 | 21 | 1 | 2.4 | -0.96 | consistent with its own probabilities |
| v50_big | 15 | 0 | 1.03 | -1.05 | consistent with its own probabilities |
| v50_strong | 19 | 1 | 1.64 | -0.53 | consistent with its own probabilities |
| v51_big | 13 | 0 | 0.92 | -1.0 | consistent with its own probabilities |
| v51_world | 18 | 1 | 2.12 | -0.82 | consistent with its own probabilities |
| v52_big | 19 | 2 | 2.19 | -0.14 | consistent with its own probabilities |
| v52_world | 16 | 1 | 1.87 | -0.68 | consistent with its own probabilities |
| v8_auto | 36 | 1 | 2.93 | -1.18 | consistent with its own probabilities |

## Data sources of locked V52 predictions (main source: API-Football)

Legs: 1743; mean share of evidence items from API-Football: 0.9994.

* head_to_head: API-Football 1381, none 362
* injuries: API-Football 569, none 1174
* lineups: API-Football 1, GOAL API (fallback) 10, none 1732
* odds: API-Football 1743
* outside_prediction: API-Football 856, none 887
* players: API-Football 430, none 1313
* provider_xg: API-Football 600, none 1143
* results_and_settlement: API-Football 1743
* team_history: API-Football 1679, none 64
