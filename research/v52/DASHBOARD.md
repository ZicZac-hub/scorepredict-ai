# V52 research dashboard

Updated 2026-12-18T08:49:48.841232+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 5; on 2,919 unseen settled games the layer's log-loss gain was 0.001364 nats per game (95% 0.000686 to 0.002065), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 0 won of 5 verified (model expected 0.475), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 0 won of 5 verified (model expected 0.858), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 251 verified, exact top score 26, top seven 139, win/draw/loss 132.

Selection arms on the same verified V52 pairs: A_v51_max_probability 0/5; B3_diversified_cap3 0/5; B_v13_diversified_cap2 0/5; C_balanced_marginal 0/5; D_uncertainty_adjusted 0/5; E_v52_calibrated_joint 0/5; F_bayesian_model_average 0/5; G_scenario_robust 0/5; J_double_eligible_strength_v1 0/1; K_xg_totals_v1 0/1; market_exact_five_v526 0/4

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 518 verified, exact top score 58 (expected 61.97), win/draw/loss 261 (0.5039).
* v52_every_game: 251 verified, exact top score 26 (expected 30.0), win/draw/loss 132 (0.5259).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 195.4 / 214 (1.39) |
| 1-1 | 330.1 / 350 (1.16) |
| both_score | 1561.0 / 1574 (0.49) |
| draw | 708.6 / 776 (2.92) |
| four_plus | 926.2 / 953 (1.09) |
| under_1_5 | 675.5 / 705 (1.31) |
| under_2_5 | 1363.6 / 1368 (0.17) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 3385 of 7500 requests used today (whole account).
* api_football: working
* goal_api: no_requests_today
* V47 live loop: live bucket 8/60, daily 72/600, status ok; finals from the daily bucket today: 0.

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
* both_scores_predicted_joint_omitted: 5
* combination_outside_selected_lines: 1276
* defence_underestimated: 4
* draw_underestimated: 3
* excessive_score_concentration: 310
* high_scoring_underestimated: 11
* lineups_missing_at_lock: 22
* provider_xg_missing: 8
* score_present_low_probability: 17
* scoring_rate_error: 8
* stale_market: 1

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

