# Settlement and display audit of official predictions

Checked 2026-12-20T06:32:28.742564+00:00. A leg is overdue when it is still pending four hours after kickoff.

## Legs by state

| Series | Verified | Pending | Void |
| --- | --- | --- | --- |
| v48_daily | 26 | 0 | 0 |
| v51_big | 14 | 0 | 0 |
| v52_big | 14 | 0 | 0 |
| v51_world | 18 | 0 | 0 |
| v52_world | 14 | 0 | 0 |
| v51_single | 7 | 0 | 0 |
| v52_single | 5 | 0 | 0 |
| v51_every_game | 807 | 1 | 7 |
| v52_every_game | 671 | 3 | 7 |

## Time from full time to the verified result

| Series | Verified legs | Median minutes | 90th percentile | Within 60 min | Over 4 h |
| --- | --- | --- | --- | --- | --- |
| v48_daily | 26 | 12.2 | 37.5 | 25 | 1 |
| v51_big | 14 | 4.1 | 25.3 | 13 | 1 |
| v52_big | 14 | 7.0 | 15.3 | 13 | 0 |
| v51_world | 18 | 7.3 | 15.3 | 17 | 0 |
| v52_world | 14 | 7.3 | 14.9 | 14 | 0 |
| v51_single | 7 | 4.1 | 12.2 | 7 | 0 |
| v52_single | 5 | 12.2 | 26.4 | 4 | 0 |
| v51_every_game | 807 | 7.0 | 428.5 | 617 | 142 |
| v52_every_game | 671 | 6.5 | 428.6 | 465 | 171 |

## Overdue legs (3)

* v52_every_game Ethiopia Nigd Bank v Hadiya Hosaena (2026-12-19T12:30:00+00:00, 18.0 h): awaiting_result; provider status at last check: NS
* v51_every_game Amazulu v Kruger United (2026-12-19T16:00:00+00:00, 14.5 h): awaiting_result; provider status at last check: NS
* v52_every_game Amazulu v Kruger United (2026-12-19T16:00:00+00:00, 14.5 h): awaiting_result; provider status at last check: NS

## Website against the grader

Doubles checked: 9; locked games checked: 1486; problems: 3.

* {"kind": "game_final_differs", "fixture_id": "1604098", "site": "0-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}

## Registry validation

Registry totals match a fresh recount.

Series without a version number: {"pro_study1_baseline_v8": 3, "pro_study1_market_only": 1, "pro_study1_xg_market": 1, "pro_study1_xg_only": 1, "pro_study2_baseline_v8": 2, "pro_study3_baseline_v8": 4, "pro_study3_market_only": 3, "pro_study3_xg_market": 1, "pro_study3_xg_only": 1, "pro_study4_baseline_v8": 4, "pro_study4_market_only": 3, "pro_study4_xg_market": 2, "pro_study4_xg_only": 2, "professional": 29, "smart_double": 26}.
Identical line sets frozen by more than one series on the same pair and day: 874 (these rows are not independent trials).

| Series | Verified | Hits | Expected | z | Reading |
| --- | --- | --- | --- | --- | --- |
| legacy_v6_balanced | 100 | 3 | 5.51 | -1.1 | consistent with its own probabilities |
| legacy_v6_diversified | 100 | 2 | 4.22 | -1.11 | consistent with its own probabilities |
| legacy_v6_original | 100 | 3 | 5.58 | -1.13 | consistent with its own probabilities |
| professional | 29 | 3 | 1.99 | 0.74 | consistent with its own probabilities |
| smart_double | 26 | 1 | 1.72 | -0.57 | consistent with its own probabilities |
| v14_robust | 11 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v15_AI_assisted | 11 | 0 | - | - | no line probabilities stored: calibration cannot be checked |
| v15_baseline_V8 | 11 | 0 | 0.97 | -1.04 | consistent with its own probabilities |
| v21_baseline_v8 | 29 | 1 | 2.29 | -0.89 | consistent with its own probabilities |
| v21_bivariate_poisson_c012 | 29 | 1 | 2.39 | -0.94 | consistent with its own probabilities |
| v21_negative_binomial_r3 | 29 | 0 | 2.43 | -1.63 | consistent with its own probabilities |
| v21_poisson_marginal | 29 | 1 | 2.28 | -0.88 | consistent with its own probabilities |
| v23_baseline_v8 | 30 | 3 | 2.1 | 0.64 | consistent with its own probabilities |
| v23_v23_market_form | 30 | 3 | 2.02 | 0.72 | consistent with its own probabilities |
| v25_analyst_baseline_five | 29 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_analyst_robust_five | 29 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_anchored | 19 | 1 | 1.45 | -0.39 | consistent with its own probabilities |
| v25_anchored_original_V25_robust | 19 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_original_V8_optimal | 19 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_calibrated | 24 | 1 | 1.82 | -0.63 | consistent with its own probabilities |
| v26_original_V25_robust | 24 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_original_V8 | 24 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_V8_optimal | 21 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_robust | 21 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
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
| v47_pro | 15 | 1 | 1.7 | -0.57 | consistent with its own probabilities |
| v48_bookmaker | 12 | 0 | 1.02 | -1.06 | consistent with its own probabilities |
| v48_daily | 13 | 0 | 1.12 | -1.11 | consistent with its own probabilities |
| v49 | 12 | 0 | 1.26 | -1.19 | consistent with its own probabilities |
| v50_strong | 10 | 1 | 0.81 | 0.22 | consistent with its own probabilities |
| v8_auto | 29 | 1 | 2.41 | -0.95 | consistent with its own probabilities |

## Data sources of locked V52 predictions (main source: API-Football)

Legs: 699; mean share of evidence items from API-Football: 0.9984.

* head_to_head: API-Football 544, none 155
* injuries: API-Football 261, none 438
* lineups: GOAL API (fallback) 10, none 689
* odds: API-Football 699
* outside_prediction: API-Football 260, none 439
* players: API-Football 188, none 511
* provider_xg: API-Football 321, none 378
* results_and_settlement: API-Football 699
* team_history: API-Football 657, none 42
