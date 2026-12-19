# Settlement and display audit of official predictions

Checked 2026-12-19T07:02:05.498903+00:00. A leg is overdue when it is still pending four hours after kickoff.

## Legs by state

| Series | Verified | Pending | Void |
| --- | --- | --- | --- |
| v48_daily | 23 | 1 | 0 |
| v51_big | 11 | 1 | 0 |
| v52_big | 11 | 1 | 0 |
| v51_world | 16 | 0 | 0 |
| v52_world | 12 | 0 | 0 |
| v51_single | 5 | 0 | 0 |
| v52_single | 4 | 0 | 0 |
| v51_every_game | 594 | 9 | 4 |
| v52_every_game | 368 | 11 | 2 |

## Time from full time to the verified result

| Series | Verified legs | Median minutes | 90th percentile | Within 60 min | Over 4 h |
| --- | --- | --- | --- | --- | --- |
| v48_daily | 23 | 8.2 | 37.1 | 23 | 0 |
| v51_big | 11 | 4.1 | 12.2 | 11 | 0 |
| v52_big | 11 | 12.2 | 16.9 | 10 | 0 |
| v51_world | 16 | 7.3 | 15.3 | 15 | 0 |
| v52_world | 12 | 7.3 | 14.5 | 12 | 0 |
| v51_single | 5 | 4.1 | 7.2 | 5 | 0 |
| v52_single | 4 | 12.2 | 12.2 | 3 | 0 |
| v51_every_game | 594 | 6.7 | 27.1 | 542 | 14 |
| v52_every_game | 368 | 5.1 | 14.9 | 343 | 1 |

## Overdue legs (2)

* v51_every_game Norwich City U21 v Ipswich Town U21 (2026-12-18T13:00:00+00:00, 18.0 h): awaiting_result; provider status at last check: NS
* v52_every_game Norwich City U21 v Ipswich Town U21 (2026-12-18T13:00:00+00:00, 18.0 h): awaiting_result; provider status at last check: NS

## Website against the grader

Doubles checked: 8; locked games checked: 978; problems: 3.

* {"kind": "game_final_differs", "fixture_id": "1604098", "site": "0-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}
* {"kind": "game_final_differs", "fixture_id": "1554241", "site": "2-3", "grader": "void"}

## Registry validation

Registry totals match a fresh recount.

Series without a version number: {"pro_study1_baseline_v8": 3, "pro_study1_market_only": 1, "pro_study1_xg_market": 1, "pro_study1_xg_only": 1, "pro_study2_baseline_v8": 2, "pro_study3_baseline_v8": 4, "pro_study3_market_only": 3, "pro_study3_xg_market": 1, "pro_study3_xg_only": 1, "pro_study4_baseline_v8": 3, "pro_study4_market_only": 3, "pro_study4_xg_market": 2, "pro_study4_xg_only": 2, "professional": 28, "smart_double": 24}.
Identical line sets frozen by more than one series on the same pair and day: 852 (these rows are not independent trials).

| Series | Verified | Hits | Expected | z | Reading |
| --- | --- | --- | --- | --- | --- |
| legacy_v6_balanced | 85 | 2 | 4.62 | -1.26 | consistent with its own probabilities |
| legacy_v6_diversified | 85 | 1 | 3.55 | -1.38 | consistent with its own probabilities |
| legacy_v6_original | 85 | 2 | 4.68 | -1.28 | consistent with its own probabilities |
| professional | 28 | 3 | 1.89 | 0.83 | consistent with its own probabilities |
| smart_double | 24 | 1 | 1.56 | -0.47 | consistent with its own probabilities |
| v14_robust | 10 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v15_AI_assisted | 10 | 0 | - | - | no line probabilities stored: calibration cannot be checked |
| v15_baseline_V8 | 10 | 0 | 0.88 | -0.99 | consistent with its own probabilities |
| v21_baseline_v8 | 28 | 1 | 2.2 | -0.84 | consistent with its own probabilities |
| v21_bivariate_poisson_c012 | 28 | 1 | 2.29 | -0.89 | consistent with its own probabilities |
| v21_negative_binomial_r3 | 28 | 0 | 2.33 | -1.6 | consistent with its own probabilities |
| v21_poisson_marginal | 28 | 1 | 2.19 | -0.84 | consistent with its own probabilities |
| v23_baseline_v8 | 29 | 3 | 2.03 | 0.71 | consistent with its own probabilities |
| v23_v23_market_form | 29 | 3 | 1.95 | 0.77 | consistent with its own probabilities |
| v25_analyst_baseline_five | 28 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_analyst_robust_five | 28 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_anchored | 18 | 1 | 1.39 | -0.35 | consistent with its own probabilities |
| v25_anchored_original_V25_robust | 18 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_original_V8_optimal | 18 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_calibrated | 23 | 1 | 1.76 | -0.6 | consistent with its own probabilities |
| v26_original_V25_robust | 23 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_original_V8 | 23 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_V8_optimal | 20 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_robust | 20 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_quality_selection | 23 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_robustness_control | 23 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v29_distinct_pair | 18 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v35_high_goal_tilt_0_15 | 20 | 1 | 1.2 | -0.19 | consistent with its own probabilities |
| v35_low_goal_tilt_0_15 | 20 | 0 | 2.16 | -1.56 | consistent with its own probabilities |
| v35_temperature_flatten_1_15 | 20 | 1 | 1.3 | -0.27 | consistent with its own probabilities |
| v35_temperature_sharpen_0_85 | 20 | 1 | 2.01 | -0.75 | consistent with its own probabilities |
| v35_v25_anchored_75_25 | 20 | 1 | 1.58 | -0.48 | consistent with its own probabilities |
| v35_v8_original | 20 | 1 | 1.59 | -0.49 | consistent with its own probabilities |
| v36_baseline | 20 | 1 | 1.59 | -0.49 | consistent with its own probabilities |
| v36_tail_shift_0_10 | 20 | 1 | 1.31 | -0.28 | consistent with its own probabilities |
| v36_tail_temperature_1_10 | 20 | 1 | 1.39 | -0.34 | consistent with its own probabilities |
| v38_baseline | 19 | 1 | 1.52 | -0.44 | consistent with its own probabilities |
| v38_conditional_margin_125 | 19 | 1 | 1.51 | -0.44 | consistent with its own probabilities |
| v39_baseline | 19 | 1 | 1.52 | -0.44 | consistent with its own probabilities |
| v39_conditional_margin_125 | 19 | 1 | 1.51 | -0.44 | consistent with its own probabilities |
| v39_poisson_marginal | 19 | 1 | 1.51 | -0.43 | consistent with its own probabilities |
| v47_pro | 14 | 1 | 1.58 | -0.49 | consistent with its own probabilities |
| v48_bookmaker | 10 | 0 | 0.9 | -1.0 | consistent with its own probabilities |
| v48_daily | 11 | 0 | 1.0 | -1.05 | consistent with its own probabilities |
| v49 | 11 | 0 | 1.14 | -1.13 | consistent with its own probabilities |
| v8_auto | 28 | 1 | 2.32 | -0.91 | consistent with its own probabilities |

## Data sources of locked V52 predictions (main source: API-Football)

Legs: 396; mean share of evidence items from API-Football: 1.0.

* head_to_head: API-Football 300, none 96
* injuries: API-Football 190, none 206
* lineups: none 396
* odds: API-Football 396
* outside_prediction: API-Football 190, none 206
* players: API-Football 143, none 253
* provider_xg: API-Football 203, none 193
* results_and_settlement: API-Football 396
* team_history: API-Football 356, none 40
