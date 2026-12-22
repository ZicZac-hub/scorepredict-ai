# Settlement and display audit of official predictions

Checked 2026-12-22T09:46:08.964370+00:00. A leg is overdue when it is still pending four hours after kickoff.

## Legs by state

| Series | Verified | Pending | Void |
| --- | --- | --- | --- |
| v48_daily | 30 | 0 | 0 |
| v51_big | 18 | 0 | 0 |
| v52_big | 18 | 0 | 0 |
| v51_world | 21 | 0 | 1 |
| v52_world | 17 | 0 | 1 |
| v51_single | 9 | 0 | 0 |
| v52_single | 7 | 0 | 0 |
| v51_every_game | 896 | 0 | 11 |
| v52_every_game | 935 | 4 | 13 |

## Time from full time to the verified result

| Series | Verified legs | Median minutes | 90th percentile | Within 60 min | Over 4 h |
| --- | --- | --- | --- | --- | --- |
| v48_daily | 30 | 9.6 | 37.5 | 29 | 1 |
| v51_big | 18 | 4.9 | 25.3 | 17 | 1 |
| v52_big | 18 | 7.0 | 18.2 | 17 | 0 |
| v51_world | 21 | 6.6 | 15.3 | 20 | 0 |
| v52_world | 17 | 6.9 | 14.9 | 17 | 0 |
| v51_single | 9 | 4.1 | 12.2 | 9 | 0 |
| v52_single | 7 | 9.6 | 26.4 | 6 | 0 |
| v51_every_game | 896 | 7.0 | 428.5 | 696 | 142 |
| v52_every_game | 935 | 6.9 | 428.5 | 694 | 172 |

## Overdue legs (0)


## Website against the grader

Doubles checked: 10; locked games checked: 1849; problems: 4.

* {"kind": "game_final_differs", "fixture_id": "1604098", "site": "0-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1641385", "site": "0-0", "grader": "void"}

## Registry validation

Registry totals match a fresh recount.

Series without a version number: {"pro_study1_baseline_v8": 3, "pro_study1_market_only": 1, "pro_study1_xg_market": 1, "pro_study1_xg_only": 1, "pro_study2_baseline_v8": 2, "pro_study3_baseline_v8": 4, "pro_study3_market_only": 3, "pro_study3_xg_market": 1, "pro_study3_xg_only": 1, "pro_study4_baseline_v8": 5, "pro_study4_market_only": 4, "pro_study4_xg_market": 3, "pro_study4_xg_only": 3, "professional": 30, "smart_double": 27}.
Identical line sets frozen by more than one series on the same pair and day: 934 (these rows are not independent trials).

| Series | Verified | Hits | Expected | z | Reading |
| --- | --- | --- | --- | --- | --- |
| legacy_v6_balanced | 111 | 3 | 6.11 | -1.29 | consistent with its own probabilities |
| legacy_v6_diversified | 111 | 2 | 4.67 | -1.26 | consistent with its own probabilities |
| legacy_v6_original | 111 | 3 | 6.18 | -1.32 | consistent with its own probabilities |
| professional | 30 | 3 | 2.03 | 0.71 | consistent with its own probabilities |
| smart_double | 27 | 1 | 1.77 | -0.6 | consistent with its own probabilities |
| v14_robust | 11 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v15_AI_assisted | 12 | 0 | - | - | no line probabilities stored: calibration cannot be checked |
| v15_baseline_V8 | 12 | 0 | 1.03 | -1.06 | consistent with its own probabilities |
| v21_baseline_v8 | 30 | 1 | 2.36 | -0.92 | consistent with its own probabilities |
| v21_bivariate_poisson_c012 | 30 | 1 | 2.46 | -0.97 | consistent with its own probabilities |
| v21_negative_binomial_r3 | 30 | 0 | 2.5 | -1.66 | consistent with its own probabilities |
| v21_poisson_marginal | 30 | 1 | 2.35 | -0.92 | consistent with its own probabilities |
| v23_baseline_v8 | 32 | 3 | 2.22 | 0.55 | consistent with its own probabilities |
| v23_v23_market_form | 32 | 3 | 2.15 | 0.6 | consistent with its own probabilities |
| v25_analyst_baseline_five | 31 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_analyst_robust_five | 31 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_anchored | 19 | 1 | 1.45 | -0.39 | consistent with its own probabilities |
| v25_anchored_original_V25_robust | 19 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_original_V8_optimal | 19 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_calibrated | 26 | 1 | 1.93 | -0.7 | consistent with its own probabilities |
| v26_original_V25_robust | 26 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_original_V8 | 26 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_V8_optimal | 22 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_robust | 22 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_quality_selection | 24 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_robustness_control | 24 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v29_distinct_pair | 19 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v35_high_goal_tilt_0_15 | 21 | 1 | 1.24 | -0.22 | consistent with its own probabilities |
| v35_low_goal_tilt_0_15 | 21 | 0 | 2.23 | -1.59 | consistent with its own probabilities |
| v35_temperature_flatten_1_15 | 21 | 1 | 1.34 | -0.31 | consistent with its own probabilities |
| v35_temperature_sharpen_0_85 | 21 | 1 | 2.08 | -0.79 | consistent with its own probabilities |
| v35_v25_anchored_75_25 | 21 | 1 | 1.63 | -0.52 | consistent with its own probabilities |
| v35_v8_original | 21 | 1 | 1.65 | -0.53 | consistent with its own probabilities |
| v36_baseline | 21 | 1 | 1.65 | -0.53 | consistent with its own probabilities |
| v36_tail_shift_0_10 | 21 | 1 | 1.36 | -0.32 | consistent with its own probabilities |
| v36_tail_temperature_1_10 | 21 | 1 | 1.43 | -0.38 | consistent with its own probabilities |
| v38_baseline | 20 | 1 | 1.57 | -0.48 | consistent with its own probabilities |
| v38_conditional_margin_125 | 20 | 1 | 1.57 | -0.47 | consistent with its own probabilities |
| v39_baseline | 20 | 1 | 1.57 | -0.48 | consistent with its own probabilities |
| v39_conditional_margin_125 | 20 | 1 | 1.57 | -0.47 | consistent with its own probabilities |
| v39_poisson_marginal | 20 | 1 | 1.57 | -0.47 | consistent with its own probabilities |
| v47_pro | 16 | 1 | 1.79 | -0.63 | consistent with its own probabilities |
| v48_bookmaker | 14 | 0 | 1.15 | -1.12 | consistent with its own probabilities |
| v48_daily | 15 | 0 | 1.25 | -1.17 | consistent with its own probabilities |
| v49 | 13 | 0 | 1.33 | -1.22 | consistent with its own probabilities |
| v50_big | 11 | 0 | 0.75 | -0.9 | consistent with its own probabilities |
| v50_strong | 12 | 1 | 0.95 | 0.05 | consistent with its own probabilities |
| v51_world | 10 | 0 | 1.06 | -1.09 | consistent with its own probabilities |
| v8_auto | 30 | 1 | 2.47 | -0.98 | consistent with its own probabilities |

## Data sources of locked V52 predictions (main source: API-Football)

Legs: 976; mean share of evidence items from API-Football: 0.9989.

* head_to_head: API-Football 745, none 231
* injuries: API-Football 370, none 606
* lineups: GOAL API (fallback) 10, none 966
* odds: API-Football 976
* outside_prediction: API-Football 367, none 609
* players: API-Football 246, none 730
* provider_xg: API-Football 415, none 561
* results_and_settlement: API-Football 976
* team_history: API-Football 927, none 49
