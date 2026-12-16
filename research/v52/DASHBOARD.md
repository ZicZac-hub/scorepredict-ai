# V52 research dashboard

Updated 2026-12-16T07:12:38.420688+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 3; on 2,809 unseen settled games the layer's log-loss gain was 0.001453 nats per game (95% 0.000702 to 0.00224), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 0 won of 3 verified (model expected 0.278), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 0 won of 3 verified (model expected 0.505), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 196 verified, exact top score 21, top seven 103, win/draw/loss 99.

Selection arms on the same verified V52 pairs: A_v51_max_probability 0/3; B3_diversified_cap3 0/3; B_v13_diversified_cap2 0/3; C_balanced_marginal 0/3; D_uncertainty_adjusted 0/3; E_v52_calibrated_joint 0/3; F_bayesian_model_average 0/3; G_scenario_robust 0/3; market_exact_five_v526 0/2

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 463 verified, exact top score 53 (expected 55.04), win/draw/loss 228 (0.4924).
* v52_every_game: 196 verified, exact top score 21 (expected 23.15), win/draw/loss 99 (0.5051).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 187.2 / 207 (1.51) |
| 1-1 | 317.7 / 341 (1.39) |
| both_score | 1504.9 / 1521 (0.61) |
| draw | 681.8 / 753 (3.15) |
| four_plus | 893.3 / 917 (0.98) |
| under_1_5 | 648.1 / 675 (1.22) |
| under_2_5 | 1309.8 / 1314 (0.16) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 2087 of 7500 requests used today (whole account).
* api_football: working
* goal_api: no_requests_today
* V47 live loop: live bucket 14/60, daily 65/600, status ok; finals from the daily bucket today: 0.

## Missing evidence at V51/V52 locks (share of locked legs)

* api_football_prediction: 1.0
* goal_api_matched: 1.0
* head_to_head: 1.0
* history_100_plus_games_each: 0.875
* injuries: 1.0
* legs: 8
* lineups_at_lock: 0.0
* xg: 0.0

## Failure explanations (settled, lost frozen doubles)

* attack_overestimated: 1
* both_scores_predicted_joint_omitted: 4
* combination_outside_selected_lines: 1261
* defence_underestimated: 2
* draw_underestimated: 3
* excessive_score_concentration: 306
* high_scoring_underestimated: 8
* lineups_missing_at_lock: 15
* provider_xg_missing: 8
* score_omitted_from_distribution: 5
* score_present_low_probability: 6
* scoring_rate_error: 1

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

