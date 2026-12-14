# Settlement and display audit of official predictions

Checked 2026-12-14T09:21:46.806588+00:00. A leg is overdue when it is still pending four hours after kickoff.

## Legs by state

| Series | Verified | Pending | Void |
| --- | --- | --- | --- |
| v48_daily | 14 | 0 | 0 |
| v51_big | 6 | 0 | 0 |
| v52_big | 2 | 0 | 0 |
| v51_world | 6 | 0 | 0 |
| v52_world | 2 | 0 | 0 |
| v51_single | 3 | 0 | 0 |
| v52_single | 1 | 0 | 0 |
| v51_every_game | 380 | 1 | 1 |
| v52_every_game | 113 | 0 | 0 |

## Time from full time to the verified result

| Series | Verified legs | Median minutes | 90th percentile | Within 60 min | Over 4 h |
| --- | --- | --- | --- | --- | --- |
| v48_daily | 14 | 37.5 | 153.3 | 9 | 2 |
| v51_big | 6 | 153.3 | 255.6 | 1 | 2 |
| v52_big | 2 | 153.3 | 152.0 | 0 | 0 |
| v51_world | 6 | 25.1 | 153.3 | 4 | 0 |
| v52_world | 2 | 153.3 | 4.1 | 1 | 0 |
| v51_single | 3 | 255.6 | 255.6 | 0 | 2 |
| v52_single | 1 | 153.3 | 153.3 | 0 | 0 |
| v51_every_game | 380 | 7.0 | 199.9 | 288 | 29 |
| v52_every_game | 113 | 6.4 | 153.3 | 91 | 7 |

## Overdue legs (1)

* v51_every_game Al Saqer v Al Zulfi (2026-12-12T14:50:00+00:00, 42.5 h): awaiting_result; provider status at last check: NS

## Website against the grader

Doubles checked: 3; locked games checked: 485; problems: 0.


## Registry validation

Registry totals match a fresh recount.

Series without a version number: {"pro_study1_baseline_v8": 3, "pro_study1_market_only": 1, "pro_study1_xg_market": 1, "pro_study1_xg_only": 1, "pro_study2_baseline_v8": 2, "pro_study3_baseline_v8": 4, "pro_study3_market_only": 3, "pro_study3_xg_market": 1, "pro_study3_xg_only": 1, "pro_study4_baseline_v8": 3, "pro_study4_market_only": 3, "pro_study4_xg_market": 2, "pro_study4_xg_only": 2, "professional": 25, "smart_double": 22}.
Identical line sets frozen by more than one series on the same pair and day: 738 (these rows are not independent trials).

| Series | Verified | Hits | Expected | z | Reading |
| --- | --- | --- | --- | --- | --- |
| legacy_v6_balanced | 83 | 2 | 4.5 | -1.21 | consistent with its own probabilities |
| legacy_v6_diversified | 83 | 1 | 3.45 | -1.35 | consistent with its own probabilities |
| legacy_v6_original | 83 | 2 | 4.56 | -1.23 | consistent with its own probabilities |
| professional | 25 | 3 | 1.68 | 1.05 | consistent with its own probabilities |
| smart_double | 22 | 1 | 1.42 | -0.36 | consistent with its own probabilities |
| v14_robust | 10 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v21_baseline_v8 | 25 | 1 | 1.96 | -0.72 | consistent with its own probabilities |
| v21_bivariate_poisson_c012 | 25 | 1 | 2.05 | -0.76 | consistent with its own probabilities |
| v21_negative_binomial_r3 | 25 | 0 | 2.07 | -1.51 | consistent with its own probabilities |
| v21_poisson_marginal | 25 | 1 | 1.95 | -0.71 | consistent with its own probabilities |
| v23_baseline_v8 | 26 | 3 | 1.82 | 0.91 | consistent with its own probabilities |
| v23_v23_market_form | 26 | 3 | 1.75 | 0.98 | consistent with its own probabilities |
| v25_analyst_baseline_five | 25 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_analyst_robust_five | 25 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_anchored | 15 | 1 | 1.16 | -0.16 | consistent with its own probabilities |
| v25_anchored_original_V25_robust | 15 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_original_V8_optimal | 15 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_calibrated | 20 | 1 | 1.53 | -0.44 | consistent with its own probabilities |
| v26_original_V25_robust | 20 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_original_V8 | 20 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_V8_optimal | 17 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_robust | 17 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_quality_selection | 20 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_robustness_control | 20 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v29_distinct_pair | 15 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v35_high_goal_tilt_0_15 | 17 | 1 | 1.02 | -0.02 | consistent with its own probabilities |
| v35_low_goal_tilt_0_15 | 17 | 0 | 1.84 | -1.44 | consistent with its own probabilities |
| v35_temperature_flatten_1_15 | 17 | 1 | 1.11 | -0.1 | consistent with its own probabilities |
| v35_temperature_sharpen_0_85 | 17 | 1 | 1.72 | -0.58 | consistent with its own probabilities |
| v35_v25_anchored_75_25 | 17 | 1 | 1.35 | -0.31 | consistent with its own probabilities |
| v35_v8_original | 17 | 1 | 1.36 | -0.32 | consistent with its own probabilities |
| v36_baseline | 17 | 1 | 1.36 | -0.32 | consistent with its own probabilities |
| v36_tail_shift_0_10 | 17 | 1 | 1.12 | -0.12 | consistent with its own probabilities |
| v36_tail_temperature_1_10 | 17 | 1 | 1.18 | -0.17 | consistent with its own probabilities |
| v38_baseline | 16 | 1 | 1.28 | -0.26 | consistent with its own probabilities |
| v38_conditional_margin_125 | 16 | 1 | 1.28 | -0.26 | consistent with its own probabilities |
| v39_baseline | 16 | 1 | 1.28 | -0.26 | consistent with its own probabilities |
| v39_conditional_margin_125 | 16 | 1 | 1.28 | -0.26 | consistent with its own probabilities |
| v39_poisson_marginal | 16 | 1 | 1.28 | -0.26 | consistent with its own probabilities |
| v47_pro | 10 | 1 | 1.1 | -0.1 | consistent with its own probabilities |
| v8_auto | 25 | 1 | 2.09 | -0.79 | consistent with its own probabilities |

## Data sources of locked V52 predictions (main source: API-Football)

Legs: 115; mean share of evidence items from API-Football: 1.0.

* head_to_head: API-Football 105, none 10
* injuries: API-Football 42, none 73
* lineups: none 115
* odds: API-Football 115
* outside_prediction: API-Football 42, none 73
* players: API-Football 40, none 75
* provider_xg: API-Football 82, none 33
* results_and_settlement: API-Football 115
* team_history: API-Football 112, none 3
