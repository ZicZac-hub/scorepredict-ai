# V52 research dashboard

Updated 2026-12-25T00:54:21.585424+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 12; on 3,447 unseen settled games the layer's log-loss gain was 0.001277 nats per game (95% -8.9e-05 to 0.002699), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 1 won of 12 verified (model expected 1.257), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 1 won of 12 verified (model expected 2.254), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 1067 verified, exact top score 118, top seven 634, win/draw/loss 545.

Selection arms on the same verified V52 pairs: A_v51_max_probability 1/12; B3_diversified_cap3 1/12; B_v13_diversified_cap2 2/12; C_balanced_marginal 1/12; D_uncertainty_adjusted 1/12; E_v52_calibrated_joint 1/12; F_bayesian_model_average 1/12; G_scenario_robust 1/12; H_conditional_score_shape_v1 0/1; J_double_eligible_strength_v1 1/8; K_xg_totals_v1 1/5; market_exact_five_v526 1/11

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 958 verified, exact top score 107 (expected 115.63), win/draw/loss 494 (0.5157).
* v52_every_game: 1067 verified, exact top score 118 (expected 130.38), win/draw/loss 545 (0.5108).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 239.7 / 244 (0.29) |
| 1-1 | 394.0 / 402 (0.43) |
| both_score | 1830.3 / 1845 (0.51) |
| draw | 846.2 / 909 (2.5) |
| four_plus | 1077.4 / 1133 (2.09) |
| under_1_5 | 810.9 / 835 (0.98) |
| under_2_5 | 1629.7 / 1620 (-0.34) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 136 of 7500 requests used today (whole account).
* api_football: working
* goal_api: no_requests_today
* V47 live loop: live bucket 1/60, daily 17/600, status ok; finals from the daily bucket today: 0.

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
* both_scores_predicted_joint_omitted: 9
* combination_outside_selected_lines: 1569
* defence_underestimated: 4
* draw_underestimated: 3
* excessive_score_concentration: 358
* high_scoring_underestimated: 16
* incomplete_evidence: 1
* lineups_missing_at_lock: 42
* provider_xg_missing: 21
* score_present_low_probability: 33
* scoring_rate_error: 18
* stale_market: 2

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

