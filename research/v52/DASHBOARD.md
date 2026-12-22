# V52 research dashboard

Updated 2026-12-22T20:42:49.032242+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 9; on 3,362 unseen settled games the layer's log-loss gain was 0.001997 nats per game (95% 0.000825 to 0.003305), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 0 won of 9 verified (model expected 0.879), 1 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 0 won of 9 verified (model expected 1.588), 1 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 978 verified, exact top score 105, top seven 573, win/draw/loss 502.

Selection arms on the same verified V52 pairs: A_v51_max_probability 0/9; B3_diversified_cap3 0/9; B_v13_diversified_cap2 0/9; C_balanced_marginal 0/9; D_uncertainty_adjusted 0/9; E_v52_calibrated_joint 0/9; F_bayesian_model_average 0/9; G_scenario_robust 0/9; J_double_eligible_strength_v1 0/5; K_xg_totals_v1 0/3; market_exact_five_v526 0/8

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 919 verified, exact top score 101 (expected 110.35), win/draw/loss 475 (0.5169).
* v52_every_game: 978 verified, exact top score 105 (expected 118.52), win/draw/loss 502 (0.5133).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 231.9 / 237 (0.35) |
| 1-1 | 383.8 / 390 (0.34) |
| both_score | 1789.9 / 1808 (0.63) |
| draw | 823.9 / 885 (2.46) |
| four_plus | 1054.9 / 1108 (2.02) |
| under_1_5 | 786.8 / 806 (0.79) |
| under_2_5 | 1584.4 / 1570 (-0.51) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 5302 of 7500 requests used today (whole account).
* api_football: working
* goal_api: working
* V47 live loop: live bucket 60/60, daily 186/600, status live_request_budget_used; finals from the daily bucket today: 1.

## Missing evidence at V51/V52 locks (share of locked legs)

* api_football_prediction: 1.0
* goal_api_matched: 0.833
* head_to_head: 0.889
* history_100_plus_games_each: 0.944
* injuries: 1.0
* legs: 18
* lineups_at_lock: 0.056
* xg: 0.0

## Failure explanations (settled, lost frozen doubles)

* attack_overestimated: 2
* both_scores_predicted_joint_omitted: 6
* combination_outside_selected_lines: 1514
* defence_underestimated: 4
* draw_underestimated: 3
* excessive_score_concentration: 345
* high_scoring_underestimated: 13
* incomplete_evidence: 1
* lineups_missing_at_lock: 36
* provider_xg_missing: 15
* score_present_low_probability: 30
* scoring_rate_error: 15
* stale_market: 2

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

