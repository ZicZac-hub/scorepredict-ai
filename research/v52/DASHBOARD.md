# V52 research dashboard

Updated 2026-12-24T00:57:26.043521+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 11; on 3,397 unseen settled games the layer's log-loss gain was 0.001505 nats per game (95% 2e-05 to 0.003004), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 1 won of 11 verified (model expected 1.151), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 1 won of 11 verified (model expected 2.058), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 1032 verified, exact top score 113, top seven 611, win/draw/loss 526.

Selection arms on the same verified V52 pairs: A_v51_max_probability 1/11; B3_diversified_cap3 1/11; B_v13_diversified_cap2 2/11; C_balanced_marginal 1/11; D_uncertainty_adjusted 1/11; E_v52_calibrated_joint 1/11; F_bayesian_model_average 1/11; G_scenario_robust 1/11; J_double_eligible_strength_v1 1/7; K_xg_totals_v1 1/4; market_exact_five_v526 1/10

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 944 verified, exact top score 106 (expected 113.61), win/draw/loss 486 (0.5148).
* v52_every_game: 1032 verified, exact top score 113 (expected 125.63), win/draw/loss 526 (0.5097).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 234.9 / 241 (0.41) |
| 1-1 | 388.0 / 398 (0.54) |
| both_score | 1806.8 / 1827 (0.7) |
| draw | 832.9 / 900 (2.69) |
| four_plus | 1064.3 / 1117 (1.99) |
| under_1_5 | 796.3 / 815 (0.77) |
| under_2_5 | 1602.7 / 1591 (-0.41) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 109 of 7500 requests used today (whole account).
* api_football: working
* goal_api: no_requests_today
* V47 live loop: live bucket 1/60, daily 18/600, status ok; finals from the daily bucket today: 0.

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
* combination_outside_selected_lines: 1560
* defence_underestimated: 4
* draw_underestimated: 3
* excessive_score_concentration: 357
* high_scoring_underestimated: 13
* incomplete_evidence: 1
* lineups_missing_at_lock: 39
* provider_xg_missing: 18
* score_present_low_probability: 30
* scoring_rate_error: 15
* stale_market: 2

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

