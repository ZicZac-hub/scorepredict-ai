# V52 research dashboard

Updated 2026-12-19T06:55:53.513752+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 5; on 2,546 unseen settled games the layer's log-loss gain was 0.00227 nats per game (95% 0.000853 to 0.003907), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 0 won of 5 verified (model expected 0.475), 1 pending, 1 already lost awaiting the second leg, 0 void.
* Exact ten: 0 won of 5 verified (model expected 0.858), 1 pending, 1 already lost awaiting the second leg, 0 void.
* Every game: 368 verified, exact top score 40, top seven 212, win/draw/loss 203.

Selection arms on the same verified V52 pairs: A_v51_max_probability 0/5; B3_diversified_cap3 0/5; B_v13_diversified_cap2 0/5; C_balanced_marginal 0/5; D_uncertainty_adjusted 0/5; E_v52_calibrated_joint 0/5; F_bayesian_model_average 0/5; G_scenario_robust 0/5; J_double_eligible_strength_v1 0/1; K_xg_totals_v1 0/1; market_exact_five_v526 0/4

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 594 verified, exact top score 67 (expected 71.15), win/draw/loss 309 (0.5202).
* v52_every_game: 368 verified, exact top score 40 (expected 44.0), win/draw/loss 203 (0.5516).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 166.1 / 185 (1.53) |
| 1-1 | 285.5 / 299 (0.85) |
| both_score | 1362.3 / 1362 (-0.01) |
| draw | 608.3 / 676 (3.16) |
| four_plus | 806.3 / 836 (1.29) |
| under_1_5 | 584.2 / 605 (0.99) |
| under_2_5 | 1184.4 / 1186 (0.06) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 3691 of 7500 requests used today (whole account).
* api_football: working
* goal_api: working
* V47 live loop: live bucket 23/60, daily 112/600, status ok; finals from the daily bucket today: 0.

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
* combination_outside_selected_lines: 1319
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

