# Settlement and display audit of official predictions

Checked 2026-12-12T23:09:50.309761+00:00. A leg is overdue when it is still pending four hours after kickoff.

## Legs by state

| Series | Verified | Pending | Void |
| --- | --- | --- | --- |
| v48_daily | 12 | 0 | 0 |
| v51_big | 4 | 0 | 0 |
| v52_big | 0 | 0 | 0 |
| v51_world | 4 | 0 | 0 |
| v52_world | 0 | 0 | 0 |
| v51_single | 2 | 0 | 0 |
| v52_single | 0 | 0 | 0 |
| v51_every_game | 259 | 9 | 1 |
| v52_every_game | 0 | 0 | 0 |

## Time from full time to the verified result

| Series | Verified legs | Median minutes | 90th percentile | Within 60 min | Over 4 h |
| --- | --- | --- | --- | --- | --- |
| v48_daily | 12 | 37.1 | 38.6 | 10 | 2 |
| v51_big | 4 | 255.6 | 255.6 | 2 | 2 |
| v51_world | 4 | 25.1 | 25.1 | 3 | 0 |
| v51_single | 2 | 258.5 | 255.6 | 0 | 2 |
| v51_every_game | 259 | 7.0 | 198.5 | 203 | 14 |

## Overdue legs (9)

* v51_every_game Al Saqer v Al Zulfi (2026-12-12T14:50:00+00:00, 8.3 h): awaiting_result; provider status at last check: not recorded yet
* v51_every_game Podbrezová v Žilina (2026-12-12T17:00:00+00:00, 6.2 h): awaiting_result; provider status at last check: not recorded yet
* v51_every_game FC Winterthur v SC Kriens (2026-12-12T17:00:00+00:00, 6.2 h): awaiting_result; provider status at last check: not recorded yet
* v51_every_game FC ST. Gallen v FC Vaduz (2026-12-12T17:00:00+00:00, 6.2 h): awaiting_result; provider status at last check: not recorded yet
* v51_every_game FC Zurich v Grasshoppers (2026-12-12T17:00:00+00:00, 6.2 h): awaiting_result; provider status at last check: not recorded yet
* v51_every_game Maccabi Tel Aviv v Hapoel Katamon (2026-12-12T17:00:00+00:00, 6.2 h): awaiting_result; provider status at last check: not recorded yet
* v51_every_game Apoel Nicosia v AEK Larnaca (2026-12-12T17:00:00+00:00, 6.2 h): awaiting_result; provider status at last check: not recorded yet
* v51_every_game Glentoran v Portadown (2026-12-12T18:00:00+00:00, 5.2 h): awaiting_result; provider status at last check: not recorded yet
* v51_every_game FCSB v Sepsi OSK Sfantu Gheorghe (2026-12-12T18:00:00+00:00, 5.2 h): awaiting_result; provider status at last check: not recorded yet

## Website against the grader

Doubles checked: 2; locked games checked: 259; problems: 0.


## Registry validation

4 versions differ from a fresh recount (new settlements since the registry was written are the usual cause).

Series without a version number: {"pro_study1_baseline_v8": 3, "pro_study1_market_only": 1, "pro_study1_xg_market": 1, "pro_study1_xg_only": 1, "pro_study2_baseline_v8": 2, "pro_study3_baseline_v8": 4, "pro_study3_market_only": 3, "pro_study3_xg_market": 1, "pro_study3_xg_only": 1, "pro_study4_baseline_v8": 3, "pro_study4_market_only": 3, "pro_study4_xg_market": 2, "pro_study4_xg_only": 2, "professional": 24, "smart_double": 22}.
Identical line sets frozen by more than one series on the same pair and day: 700 (these rows are not independent trials).

| Series | Verified | Hits | Expected | z | Reading |
| --- | --- | --- | --- | --- | --- |
| legacy_v6_balanced | 81 | 2 | 4.4 | -1.18 | consistent with its own probabilities |
| legacy_v6_diversified | 81 | 1 | 3.38 | -1.32 | consistent with its own probabilities |
| legacy_v6_original | 81 | 2 | 4.46 | -1.2 | consistent with its own probabilities |
| professional | 24 | 3 | 1.65 | 1.09 | consistent with its own probabilities |
| smart_double | 22 | 1 | 1.42 | -0.36 | consistent with its own probabilities |
| v14_robust | 10 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v21_baseline_v8 | 24 | 1 | 1.88 | -0.67 | consistent with its own probabilities |
| v21_bivariate_poisson_c012 | 24 | 1 | 1.96 | -0.71 | consistent with its own probabilities |
| v21_negative_binomial_r3 | 24 | 0 | 1.97 | -1.47 | consistent with its own probabilities |
| v21_poisson_marginal | 24 | 1 | 1.87 | -0.66 | consistent with its own probabilities |
| v23_baseline_v8 | 25 | 3 | 1.76 | 0.97 | consistent with its own probabilities |
| v23_v23_market_form | 25 | 3 | 1.68 | 1.06 | consistent with its own probabilities |
| v25_analyst_baseline_five | 24 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_analyst_robust_five | 24 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_anchored | 14 | 1 | 1.07 | -0.07 | consistent with its own probabilities |
| v25_anchored_original_V25_robust | 14 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v25_anchored_original_V8_optimal | 14 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_calibrated | 19 | 1 | 1.44 | -0.38 | consistent with its own probabilities |
| v26_original_V25_robust | 19 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v26_original_V8 | 19 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_V8_optimal | 16 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v27_robust | 16 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_quality_selection | 19 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v28_robustness_control | 19 | 1 | - | - | no line probabilities stored: calibration cannot be checked |
| v29_distinct_pair | 14 | 2 | - | - | no line probabilities stored: calibration cannot be checked |
| v35_high_goal_tilt_0_15 | 16 | 1 | 0.95 | 0.05 | consistent with its own probabilities |
| v35_low_goal_tilt_0_15 | 16 | 0 | 1.72 | -1.39 | consistent with its own probabilities |
| v35_temperature_flatten_1_15 | 16 | 1 | 1.03 | -0.03 | consistent with its own probabilities |
| v35_temperature_sharpen_0_85 | 16 | 1 | 1.61 | -0.51 | consistent with its own probabilities |
| v35_v25_anchored_75_25 | 16 | 1 | 1.26 | -0.24 | consistent with its own probabilities |
| v35_v8_original | 16 | 1 | 1.27 | -0.25 | consistent with its own probabilities |
| v36_baseline | 16 | 1 | 1.27 | -0.25 | consistent with its own probabilities |
| v36_tail_shift_0_10 | 16 | 1 | 1.05 | -0.05 | consistent with its own probabilities |
| v36_tail_temperature_1_10 | 16 | 1 | 1.11 | -0.1 | consistent with its own probabilities |
| v38_baseline | 15 | 1 | 1.19 | -0.19 | consistent with its own probabilities |
| v38_conditional_margin_125 | 15 | 1 | 1.19 | -0.18 | consistent with its own probabilities |
| v39_baseline | 15 | 1 | 1.19 | -0.19 | consistent with its own probabilities |
| v39_conditional_margin_125 | 15 | 1 | 1.19 | -0.18 | consistent with its own probabilities |
| v39_poisson_marginal | 15 | 1 | 1.19 | -0.18 | consistent with its own probabilities |
| v8_auto | 25 | 1 | 2.09 | -0.79 | consistent with its own probabilities |

## Data sources of locked V52 predictions (main source: API-Football)

Legs: 0; mean share of evidence items from API-Football: None.

