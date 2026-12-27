# V52 research dashboard

Updated 2026-12-27T00:13:57.877928+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 13; on 3,567 unseen settled games the layer's log-loss gain was 0.00169 nats per game (95% 0.00032 to 0.00301), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 2 won of 13 verified (model expected 1.401), 1 pending, 1 already lost awaiting the second leg, 0 void.
* Exact ten: 2 won of 13 verified (model expected 2.509), 1 pending, 1 already lost awaiting the second leg, 0 void.
* Every game: 1338 verified, exact top score 155, top seven 802, win/draw/loss 690.

Selection arms on the same verified V52 pairs: A_v51_max_probability 2/13; B3_diversified_cap3 2/13; B_v13_diversified_cap2 3/13; C_balanced_marginal 2/13; D_uncertainty_adjusted 2/13; E_v52_calibrated_joint 2/13; F_bayesian_model_average 2/13; G_scenario_robust 2/13; H_conditional_score_shape_v1 1/2; J_double_eligible_strength_v1 2/9; K_xg_totals_v1 2/6; market_exact_five_v526 2/12

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 1134 verified, exact top score 127 (expected 136.77), win/draw/loss 588 (0.5185).
* v52_every_game: 1338 verified, exact top score 155 (expected 164.43), win/draw/loss 690 (0.5157).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 250.0 / 252 (0.13) |
| 1-1 | 408.1 / 415 (0.37) |
| both_score | 1888.9 / 1902 (0.45) |
| draw | 877.0 / 938 (2.39) |
| four_plus | 1110.7 / 1161 (1.86) |
| under_1_5 | 843.0 / 868 (1.0) |
| under_2_5 | 1691.5 / 1682 (-0.33) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 5448 of 7500 requests used today (whole account).
* api_football: working
* goal_api: working
* V47 live loop: live bucket 60/60, daily 274/600, status daily_request_budget_used; finals from the daily bucket today: 0.

## Missing evidence at V51/V52 locks (share of locked legs)

* api_football_prediction: 1.0
* goal_api_matched: 0.85
* head_to_head: 0.9
* history_100_plus_games_each: 0.95
* injuries: 1.0
* legs: 20
* lineups_at_lock: 0.05
* xg: 0.0

## Failure explanations (settled, lost frozen doubles)

* attack_overestimated: 2
* both_scores_predicted_joint_omitted: 11
* combination_outside_selected_lines: 1708
* defence_underestimated: 4
* draw_underestimated: 3
* excessive_score_concentration: 376
* high_scoring_underestimated: 17
* incomplete_evidence: 1
* lineups_missing_at_lock: 45
* provider_xg_missing: 23
* score_present_low_probability: 34
* scoring_rate_error: 19
* stale_market: 2

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

