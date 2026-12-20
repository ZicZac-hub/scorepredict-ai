# V52 research dashboard

Updated 2026-12-20T08:53:02.016540+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 7; on 2,710 unseen settled games the layer's log-loss gain was 0.002423 nats per game (95% 0.000857 to 0.004388), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 0 won of 7 verified (model expected 0.649), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 0 won of 7 verified (model expected 1.173), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 671 verified, exact top score 73, top seven 382, win/draw/loss 345.

Selection arms on the same verified V52 pairs: A_v51_max_probability 0/7; B3_diversified_cap3 0/7; B_v13_diversified_cap2 0/7; C_balanced_marginal 0/7; D_uncertainty_adjusted 0/7; E_v52_calibrated_joint 0/7; F_bayesian_model_average 0/7; G_scenario_robust 0/7; J_double_eligible_strength_v1 0/3; K_xg_totals_v1 0/2; market_exact_five_v526 0/6

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 807 verified, exact top score 89 (expected 96.94), win/draw/loss 412 (0.5105).
* v52_every_game: 671 verified, exact top score 73 (expected 80.28), win/draw/loss 345 (0.5142).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 177.7 / 195 (1.35) |
| 1-1 | 305.4 / 319 (0.83) |
| both_score | 1450.3 / 1455 (0.18) |
| draw | 650.5 / 714 (2.87) |
| four_plus | 856.4 / 899 (1.79) |
| under_1_5 | 622.1 / 636 (0.65) |
| under_2_5 | 1262.7 / 1256 (-0.26) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 4906 of 7500 requests used today (whole account).
* api_football: working
* goal_api: no_requests_today
* V47 live loop: live bucket 33/60, daily 161/600, status ok; finals from the daily bucket today: 0.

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
* combination_outside_selected_lines: 1425
* defence_underestimated: 4
* draw_underestimated: 3
* excessive_score_concentration: 321
* high_scoring_underestimated: 13
* lineups_missing_at_lock: 30
* provider_xg_missing: 13
* score_present_low_probability: 25
* scoring_rate_error: 12
* stale_market: 1

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

