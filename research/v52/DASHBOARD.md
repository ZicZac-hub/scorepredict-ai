# V52 research dashboard

Updated 2026-12-26T19:23:39.565011+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 13; on 3,566 unseen settled games the layer's log-loss gain was 0.001717 nats per game (95% 0.000334 to 0.00305), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 2 won of 13 verified (model expected 1.401), 1 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 2 won of 13 verified (model expected 2.509), 1 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 1305 verified, exact top score 152, top seven 781, win/draw/loss 671.

Selection arms on the same verified V52 pairs: A_v51_max_probability 2/13; B3_diversified_cap3 2/13; B_v13_diversified_cap2 3/13; C_balanced_marginal 2/13; D_uncertainty_adjusted 2/13; E_v52_calibrated_joint 2/13; F_bayesian_model_average 2/13; G_scenario_robust 2/13; H_conditional_score_shape_v1 1/2; J_double_eligible_strength_v1 2/9; K_xg_totals_v1 2/6; market_exact_five_v526 2/12

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 1114 verified, exact top score 126 (expected 134.44), win/draw/loss 575 (0.5162).
* v52_every_game: 1305 verified, exact top score 152 (expected 160.23), win/draw/loss 671 (0.5142).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 249.9 / 252 (0.14) |
| 1-1 | 407.9 / 415 (0.37) |
| both_score | 1888.4 / 1902 (0.46) |
| draw | 876.7 / 938 (2.4) |
| four_plus | 1110.5 / 1161 (1.87) |
| under_1_5 | 842.7 / 867 (0.98) |
| under_2_5 | 1690.9 / 1681 (-0.34) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 4236 of 7500 requests used today (whole account).
* api_football: working
* goal_api: working
* V47 live loop: live bucket 60/60, daily 259/600, status daily_request_budget_used; finals from the daily bucket today: 0.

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
* both_scores_predicted_joint_omitted: 9
* combination_outside_selected_lines: 1703
* defence_underestimated: 4
* draw_underestimated: 3
* excessive_score_concentration: 375
* high_scoring_underestimated: 17
* incomplete_evidence: 1
* lineups_missing_at_lock: 43
* provider_xg_missing: 21
* score_present_low_probability: 34
* scoring_rate_error: 19
* stale_market: 2

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

