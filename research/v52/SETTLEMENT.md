# Settlement and display audit of official predictions

Checked 2026-12-30T21:20:42.558923+00:00. A leg is overdue when it is still pending four hours after kickoff.

## Legs by state

| Series | Verified | Pending | Void |
| --- | --- | --- | --- |
| v48_daily | 45 | 2 | 1 |
| v51_big | 24 | 2 | 0 |
| v52_big | 35 | 1 | 0 |
| v51_world | 36 | 2 | 2 |
| v52_world | 32 | 2 | 2 |
| v51_single | 13 | 1 | 0 |
| v52_single | 16 | 0 | 0 |
| v51_every_game | 1309 | 17 | 21 |
| v52_every_game | 1607 | 21 | 24 |

## Time from full time to the verified result

| Series | Verified legs | Median minutes | 90th percentile | Within 60 min | Over 4 h |
| --- | --- | --- | --- | --- | --- |
| v48_daily | 45 | 8.2 | 37.1 | 44 | 1 |
| v51_big | 24 | 4.1 | 12.2 | 23 | 1 |
| v52_big | 35 | 8.8 | 20.2 | 33 | 0 |
| v51_world | 36 | 8.8 | 20.8 | 35 | 0 |
| v52_world | 32 | 8.9 | 16.9 | 32 | 0 |
| v51_single | 13 | 3.4 | 9.6 | 13 | 0 |
| v52_single | 16 | 9.6 | 15.3 | 15 | 0 |
| v51_every_game | 1309 | 6.8 | 263.5 | 1092 | 142 |
| v52_every_game | 1607 | 6.1 | 278.5 | 1334 | 174 |

## Overdue legs (0)


## Website against the grader

Doubles checked: 10; locked games checked: 2989; problems: 5.

* {"kind": "game_final_differs", "fixture_id": "1604098", "site": "0-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1641385", "site": "0-0", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1613451", "site": null, "grader": "void"}

## Registry validation

Registry totals match a fresh recount.

Series without a version number: {"pro_study1_baseline_v8": 3, "pro_study1_market_only": 1, "pro_study1_xg_market": 1, "pro_study1_xg_only": 1, "pro_study2_baseline_v8": 2, "pro_study3_baseline_v8": 4, "pro_study3_market_only": 3, "pro_study3_xg_market": 1, "pro_study3_xg_only": 1, "pro_study4_baseline_v8": 6, "pro_study4_market_only": 5, "pro_study4_xg_market": 4, "pro_study4_xg_only": 4, "professional": 35, "smart_double": 31}.
Identical line sets frozen by more than one series on the same pair and day: 1154 (these rows are not independent trials).

| Series | Verified | Hits | Expected | z | Reading |
| --- | --- | --- | --- | --- | --- |
| legacy_v6_balanced | 142 | 5 | 8.0 | -1.09 | consistent with its own probabilities |
| legacy_v6_diversified | 142 | 3 | 6.12 | -1.29 | consistent with its own probabilities |
| legacy_v6_original | 142 | 5 | 8.1 | -1.12 | consistent with its own probabilities |
| professional | 35 | 3 | 2.39 | 0.41 | consistent with its own probabilities |
| smart_double | 31 | 2 | 2.04 | -0.03 | consistent with its own probabilities |
| v14_robust | 11 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v15_AI_assisted | 14 | 0 | - | - | no line probabilities stored: calibration cannot be checked |
| v15_baseline_V8 | 14 | 0 | 1.19 | -1.14 | consistent with its own probabilities |
| v21_baseline_v8 | 35 | 1 | 2.73 | -1.09 | consistent with its own probabilities |
| v21_bivariate_poisson_c012 | 35 | 1 | 2.85 | -1.15 | consistent with its own probabilities |
| v21_negative_binomial_r3 | 35 | 0 | 2.91 | -1.79 | consistent with its own probabilities |
| v21_poisson_marginal | 35 | 1 | 2.73 | -1.09 | consistent with its own probabilities |
| v22_baseline_v8 | 10 | 2 | 0.66 | 1.71 | consistent with its own probabilities |
| v22_v22_research | 10 | 2 | 0.67 | 1.69 | consistent with its own probabilities |
| v23_baseline_v8 | 37 | 3 | 2.56 | 0.28 | consistent with its own probabilities |
| v23_v23_market_form | 37 | 3 | 2.5 | 0.33 | consistent with its own probabilities |
| v25_analyst_baseline_five | 36 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_analyst_robust_five | 36 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_anchored | 24 | 1 | 1.83 | -0.64 | consistent with its own probabilities |
| v25_anchored_original_V25_robust | 24 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_original_V8_optimal | 24 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_calibrated | 31 | 1 | 2.28 | -0.88 | consistent with its own probabilities |
| v26_original_V25_robust | 31 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_original_V8 | 31 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_V8_optimal | 24 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_robust | 24 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_quality_selection | 29 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_robustness_control | 29 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v29_distinct_pair | 24 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v35_high_goal_tilt_0_15 | 26 | 1 | 1.53 | -0.44 | consistent with its own probabilities |
| v35_low_goal_tilt_0_15 | 26 | 0 | 2.75 | -1.76 | consistent with its own probabilities |
| v35_temperature_flatten_1_15 | 26 | 1 | 1.65 | -0.53 | consistent with its own probabilities |
| v35_temperature_sharpen_0_85 | 26 | 1 | 2.57 | -1.03 | consistent with its own probabilities |
| v35_v25_anchored_75_25 | 26 | 1 | 2.01 | -0.74 | consistent with its own probabilities |
| v35_v8_original | 26 | 1 | 2.03 | -0.76 | consistent with its own probabilities |
| v36_baseline | 26 | 1 | 2.03 | -0.76 | consistent with its own probabilities |
| v36_tail_shift_0_10 | 26 | 1 | 1.68 | -0.54 | consistent with its own probabilities |
| v36_tail_temperature_1_10 | 26 | 1 | 1.77 | -0.6 | consistent with its own probabilities |
| v38_baseline | 25 | 1 | 1.96 | -0.71 | consistent with its own probabilities |
| v38_conditional_margin_125 | 25 | 1 | 1.95 | -0.71 | consistent with its own probabilities |
| v39_baseline | 25 | 1 | 1.96 | -0.71 | consistent with its own probabilities |
| v39_conditional_margin_125 | 25 | 1 | 1.95 | -0.71 | consistent with its own probabilities |
| v39_poisson_marginal | 25 | 1 | 1.95 | -0.71 | consistent with its own probabilities |
| v47_pro | 24 | 3 | 2.94 | 0.04 | consistent with its own probabilities |
| v48_bookmaker | 21 | 2 | 1.87 | 0.1 | consistent with its own probabilities |
| v48_daily | 22 | 1 | 1.97 | -0.73 | consistent with its own probabilities |
| v49 | 20 | 1 | 2.28 | -0.91 | consistent with its own probabilities |
| v50_big | 14 | 0 | 0.96 | -1.02 | consistent with its own probabilities |
| v50_strong | 18 | 1 | 1.53 | -0.45 | consistent with its own probabilities |
| v51_big | 12 | 0 | 0.85 | -0.96 | consistent with its own probabilities |
| v51_world | 17 | 1 | 2.01 | -0.76 | consistent with its own probabilities |
| v52_big | 17 | 2 | 1.95 | 0.04 | consistent with its own probabilities |
| v52_world | 15 | 1 | 1.77 | -0.62 | consistent with its own probabilities |
| v8_auto | 35 | 1 | 2.86 | -1.15 | consistent with its own probabilities |

## Data sources of locked V52 predictions (main source: API-Football)

Legs: 1703; mean share of evidence items from API-Football: 0.9993.

* head_to_head: API-Football 1345, none 358
* injuries: API-Football 566, none 1137
* lineups: API-Football 1, GOAL API (fallback) 10, none 1692
* odds: API-Football 1703
* outside_prediction: API-Football 824, none 879
* players: API-Football 423, none 1280
* provider_xg: API-Football 595, none 1108
* results_and_settlement: API-Football 1703
* team_history: API-Football 1639, none 64
