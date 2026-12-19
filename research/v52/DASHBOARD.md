# V52 research dashboard

Updated 2026-12-19T00:02:32.773145+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 5; on 2,538 unseen settled games the layer's log-loss gain was 0.001391 nats per game (95% 0.0005 to 0.002338), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 0 won of 5 verified (model expected 0.475), 1 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 0 won of 5 verified (model expected 0.858), 1 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 344 verified, exact top score 39, top seven 198, win/draw/loss 186.

Selection arms on the same verified V52 pairs: A_v51_max_probability 0/5; B3_diversified_cap3 0/5; B_v13_diversified_cap2 0/5; C_balanced_marginal 0/5; D_uncertainty_adjusted 0/5; E_v52_calibrated_joint 0/5; F_bayesian_model_average 0/5; G_scenario_robust 0/5; J_double_eligible_strength_v1 0/1; K_xg_totals_v1 0/1; market_exact_five_v526 0/4

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 574 verified, exact top score 66 (expected 68.76), win/draw/loss 294 (0.5122).
* v52_every_game: 344 verified, exact top score 39 (expected 41.19), win/draw/loss 186 (0.5407).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 165.2 / 182 (1.36) |
| 1-1 | 282.8 / 298 (0.96) |
| both_score | 1359.6 / 1358 (-0.06) |
| draw | 605.6 / 670 (3.02) |
| four_plus | 810.3 / 833 (0.98) |
| under_1_5 | 581.3 / 602 (0.99) |
| under_2_5 | 1176.2 / 1182 (0.24) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 6237 of 7500 requests used today (whole account).
* api_football: working
* goal_api: working
* V47 live loop: live bucket 60/60, daily 316/600, status daily_request_budget_used; finals from the daily bucket today: 0.

## Missing evidence at V51/V52 locks (share of locked legs)

* api_football_prediction: 1.0
* goal_api_matched: 0.833
* head_to_head: 0.833
* history_100_plus_games_each: 0.917
* injuries: 1.0
* legs: 12
* lineups_at_lock: 0.0
* xg: 0.0

## Failure explanations (settled, lost frozen doubles)

* attack_overestimated: 1
* both_scores_predicted_joint_omitted: 5
* combination_outside_selected_lines: 1283
* defence_underestimated: 4
* draw_underestimated: 3
* excessive_score_concentration: 311
* high_scoring_underestimated: 13
* lineups_missing_at_lock: 24
* provider_xg_missing: 10
* score_present_low_probability: 19
* scoring_rate_error: 10
* stale_market: 1

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

