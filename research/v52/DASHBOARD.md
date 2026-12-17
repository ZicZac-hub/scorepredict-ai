# V52 research dashboard

Updated 2026-12-17T19:23:13.309583+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 4; on 2,903 unseen settled games the layer's log-loss gain was 0.001427 nats per game (95% 0.000742 to 0.002132), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 0 won of 4 verified (model expected 0.384), 1 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 0 won of 4 verified (model expected 0.698), 1 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 230 verified, exact top score 23, top seven 125, win/draw/loss 119.

Selection arms on the same verified V52 pairs: A_v51_max_probability 0/4; B3_diversified_cap3 0/4; B_v13_diversified_cap2 0/4; C_balanced_marginal 0/4; D_uncertainty_adjusted 0/4; E_v52_calibrated_joint 0/4; F_bayesian_model_average 0/4; G_scenario_robust 0/4; market_exact_five_v526 0/3

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 497 verified, exact top score 55 (expected 59.37), win/draw/loss 248 (0.499).
* v52_every_game: 230 verified, exact top score 23 (expected 27.45), win/draw/loss 119 (0.5174).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 194.2 / 213 (1.4) |
| 1-1 | 328.4 / 349 (1.21) |
| both_score | 1552.9 / 1565 (0.46) |
| draw | 704.9 / 772 (2.92) |
| four_plus | 921.1 / 944 (0.93) |
| under_1_5 | 671.7 / 701 (1.31) |
| under_2_5 | 1356.1 / 1362 (0.23) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 5114 of 7500 requests used today (whole account).
* api_football: working
* goal_api: working
* V47 live loop: live bucket 23/60, daily 127/600, status ok; finals from the daily bucket today: 0.

## Missing evidence at V51/V52 locks (share of locked legs)

* api_football_prediction: 1.0
* goal_api_matched: 0.9
* head_to_head: 0.8
* history_100_plus_games_each: 0.9
* injuries: 1.0
* legs: 10
* lineups_at_lock: 0.0
* xg: 0.0

## Failure explanations (settled, lost frozen doubles)

* attack_overestimated: 1
* both_scores_predicted_joint_omitted: 4
* combination_outside_selected_lines: 1267
* defence_underestimated: 2
* draw_underestimated: 3
* excessive_score_concentration: 310
* high_scoring_underestimated: 11
* lineups_missing_at_lock: 18
* provider_xg_missing: 8
* score_present_low_probability: 14
* scoring_rate_error: 4

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

