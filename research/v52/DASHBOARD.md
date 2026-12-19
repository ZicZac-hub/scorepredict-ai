# V52 research dashboard

Updated 2026-12-19T14:46:25.459721+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 6; on 2,688 unseen settled games the layer's log-loss gain was 0.002123 nats per game (95% 0.000679 to 0.003873), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 0 won of 6 verified (model expected 0.53), 1 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 0 won of 6 verified (model expected 0.957), 1 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 424 verified, exact top score 49, top seven 240, win/draw/loss 226.

Selection arms on the same verified V52 pairs: A_v51_max_probability 0/6; B3_diversified_cap3 0/6; B_v13_diversified_cap2 0/6; C_balanced_marginal 0/6; D_uncertainty_adjusted 0/6; E_v52_calibrated_joint 0/6; F_bayesian_model_average 0/6; G_scenario_robust 0/6; J_double_eligible_strength_v1 0/2; K_xg_totals_v1 0/2; market_exact_five_v526 0/5

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 625 verified, exact top score 73 (expected 75.13), win/draw/loss 322 (0.5152).
* v52_every_game: 424 verified, exact top score 49 (expected 50.91), win/draw/loss 226 (0.533).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 175.6 / 192 (1.29) |
| 1-1 | 301.9 / 317 (0.92) |
| both_score | 1440.7 / 1444 (0.13) |
| draw | 643.8 / 709 (2.96) |
| four_plus | 852.6 / 890 (1.58) |
| under_1_5 | 615.7 / 632 (0.76) |
| under_2_5 | 1249.4 / 1248 (-0.06) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 6228 of 7500 requests used today (whole account).
* api_football: working
* goal_api: working
* V47 live loop: live bucket 60/60, daily 256/600, status live_request_budget_used; finals from the daily bucket today: 1.

## Missing evidence at V51/V52 locks (share of locked legs)

* api_football_prediction: 1.0
* goal_api_matched: 0.857
* head_to_head: 0.857
* history_100_plus_games_each: 0.929
* injuries: 1.0
* legs: 14
* lineups_at_lock: 0.071
* xg: 0.0

## Failure explanations (settled, lost frozen doubles)

* attack_overestimated: 1
* both_scores_predicted_joint_omitted: 5
* combination_outside_selected_lines: 1332
* defence_underestimated: 4
* draw_underestimated: 3
* excessive_score_concentration: 312
* high_scoring_underestimated: 13
* lineups_missing_at_lock: 26
* provider_xg_missing: 10
* score_present_low_probability: 21
* scoring_rate_error: 12
* stale_market: 1

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

