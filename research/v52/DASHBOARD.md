# V52 research dashboard

Updated 2026-12-13T16:41:52.035427+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 1; on 2,654 unseen settled games the layer's log-loss gain was 0.001311 nats per game (95% 0.000579 to 0.002125), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 0 won of 1 verified (model expected 0.087), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 0 won of 1 verified (model expected 0.164), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 59 verified, exact top score 4, top seven 31, win/draw/loss 25.

Selection arms on the same verified V52 pairs: A_v51_max_probability 0/1; B3_diversified_cap3 0/1; B_v13_diversified_cap2 0/1; C_balanced_marginal 0/1; D_uncertainty_adjusted 0/1; E_v52_calibrated_joint 0/1; F_bayesian_model_average 0/1; G_scenario_robust 0/1

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 326 verified, exact top score 36 (expected 38.95), win/draw/loss 155 (0.4755).
* v52_every_game: 59 verified, exact top score 4 (expected 7.23), win/draw/loss 25 (0.4237).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 177.2 / 196 (1.47) |
| 1-1 | 300.7 / 329 (1.74) |
| both_score | 1422.1 / 1433 (0.43) |
| draw | 645.2 / 715 (3.18) |
| four_plus | 842.7 / 854 (0.48) |
| under_1_5 | 613.2 / 645 (1.48) |
| under_2_5 | 1238.9 / 1255 (0.64) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 3948 of 7500 requests used today (whole account).
* api_football: working
* goal_api: working
* V47 live loop: live bucket 60/60, daily 337/600, status live_request_budget_used; finals from the daily bucket today: 1.

## Missing evidence at V51/V52 locks (share of locked legs)

* api_football_prediction: 1.0
* goal_api_matched: 1.0
* head_to_head: 1.0
* history_100_plus_games_each: 0.833
* injuries: 1.0
* legs: 6
* lineups_at_lock: 0.0
* xg: 0.0

## Failure explanations (settled, lost frozen doubles)

* attack_overestimated: 1
* both_scores_predicted_joint_omitted: 2
* combination_outside_selected_lines: 1157
* defence_underestimated: 2
* excessive_score_concentration: 270
* high_scoring_underestimated: 5
* lineups_missing_at_lock: 8
* provider_xg_missing: 3
* score_present_low_probability: 6
* scoring_rate_error: 1

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

