# V52 research dashboard

Updated 2026-12-20T19:01:15.524726+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 8; on 3,059 unseen settled games the layer's log-loss gain was 0.002466 nats per game (95% 0.000988 to 0.004257), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 0 won of 8 verified (model expected 0.773), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 0 won of 8 verified (model expected 1.402), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 833 verified, exact top score 90, top seven 486, win/draw/loss 431.

Selection arms on the same verified V52 pairs: A_v51_max_probability 0/8; B3_diversified_cap3 0/8; B_v13_diversified_cap2 0/8; C_balanced_marginal 0/8; D_uncertainty_adjusted 0/8; E_v52_calibrated_joint 0/8; F_bayesian_model_average 0/8; G_scenario_robust 0/8; J_double_eligible_strength_v1 0/4; K_xg_totals_v1 0/2; market_exact_five_v526 0/7

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 848 verified, exact top score 92 (expected 101.99), win/draw/loss 440 (0.5189).
* v52_every_game: 833 verified, exact top score 90 (expected 100.6), win/draw/loss 431 (0.5174).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 201.5 / 210 (0.62) |
| 1-1 | 346.1 / 358 (0.68) |
| both_score | 1642.5 / 1652 (0.35) |
| draw | 738.4 / 803 (2.74) |
| four_plus | 969.2 / 1020 (2.01) |
| under_1_5 | 700.7 / 715 (0.62) |
| under_2_5 | 1424.0 / 1416 (-0.29) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 6487 of 7500 requests used today (whole account).
* api_football: paused_daily_limit
* goal_api: working
* V47 live loop: live bucket 60/60, daily 320/600, status daily_request_budget_used; finals from the daily bucket today: 0.

## Missing evidence at V51/V52 locks (share of locked legs)

* api_football_prediction: 1.0
* goal_api_matched: 0.812
* head_to_head: 0.875
* history_100_plus_games_each: 0.938
* injuries: 1.0
* legs: 16
* lineups_at_lock: 0.062
* xg: 0.0

## Failure explanations (settled, lost frozen doubles)

* attack_overestimated: 1
* both_scores_predicted_joint_omitted: 5
* combination_outside_selected_lines: 1455
* defence_underestimated: 4
* draw_underestimated: 3
* excessive_score_concentration: 328
* high_scoring_underestimated: 13
* lineups_missing_at_lock: 31
* provider_xg_missing: 14
* score_present_low_probability: 26
* scoring_rate_error: 12
* stale_market: 1

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

