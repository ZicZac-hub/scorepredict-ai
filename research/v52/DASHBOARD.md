# V52 research dashboard

Updated 2026-12-19T23:42:39.731462+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 7; on 2,690 unseen settled games the layer's log-loss gain was 0.002152 nats per game (95% 0.000727 to 0.003883), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 0 won of 7 verified (model expected 0.649), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 0 won of 7 verified (model expected 1.173), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 489 verified, exact top score 58, top seven 274, win/draw/loss 257.

Selection arms on the same verified V52 pairs: A_v51_max_probability 0/7; B3_diversified_cap3 0/7; B_v13_diversified_cap2 0/7; C_balanced_marginal 0/7; D_uncertainty_adjusted 0/7; E_v52_calibrated_joint 0/7; F_bayesian_model_average 0/7; G_scenario_robust 0/7; J_double_eligible_strength_v1 0/3; K_xg_totals_v1 0/2; market_exact_five_v526 0/6

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 669 verified, exact top score 79 (expected 80.58), win/draw/loss 344 (0.5142).
* v52_every_game: 489 verified, exact top score 58 (expected 58.79), win/draw/loss 257 (0.5256).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 175.7 / 192 (1.28) |
| 1-1 | 302.2 / 317 (0.91) |
| both_score | 1441.9 / 1445 (0.12) |
| draw | 644.3 / 709 (2.94) |
| four_plus | 853.3 / 891 (1.59) |
| under_1_5 | 616.1 / 632 (0.74) |
| under_2_5 | 1250.3 / 1248 (-0.09) |

## Provider health (V51 collector, last cycle)

* API-Football None: None of None requests used today (whole account).
* api_football: quota_refused
* goal_api: working
* V47 live loop: live bucket 60/60, daily 382/600, status daily_request_budget_used; finals from the daily bucket today: 0.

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
* combination_outside_selected_lines: 1413
* defence_underestimated: 4
* draw_underestimated: 3
* excessive_score_concentration: 320
* high_scoring_underestimated: 13
* lineups_missing_at_lock: 29
* provider_xg_missing: 13
* score_present_low_probability: 24
* scoring_rate_error: 12
* stale_market: 1

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

