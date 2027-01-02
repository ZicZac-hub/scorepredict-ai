# V52 research dashboard

Updated 2027-01-02T10:00:26.373153+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 20; on 4,117 unseen settled games the layer's log-loss gain was 0.001838 nats per game (95% 0.000476 to 0.003235), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 2 won of 20 verified (model expected 2.3), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 3 won of 20 verified (model expected 4.097), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 1724 verified, exact top score 210, top seven 1062, win/draw/loss 885.

Selection arms on the same verified V52 pairs: A_v51_max_probability 2/20; B3_diversified_cap3 2/20; B_v13_diversified_cap2 4/20; C_balanced_marginal 2/20; D_uncertainty_adjusted 2/20; E_v52_calibrated_joint 2/20; F_bayesian_model_average 2/20; G_scenario_robust 2/20; H_conditional_score_shape_v1 1/3; J_double_eligible_strength_v1 2/16; K_xg_totals_v1 2/10; market_exact_five_v526 2/19

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 1381 verified, exact top score 165 (expected 167.67), win/draw/loss 713 (0.5163).
* v52_every_game: 1724 verified, exact top score 210 (expected 213.59), win/draw/loss 885 (0.5133).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 290.3 / 297 (0.41) |
| 1-1 | 470.4 / 488 (0.86) |
| both_score | 2175.6 / 2188 (0.39) |
| draw | 1012.3 / 1087 (2.72) |
| four_plus | 1278.8 / 1318 (1.35) |
| under_1_5 | 976.2 / 1001 (0.92) |
| under_2_5 | 1956.2 / 1951 (-0.17) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 2828 of 7500 requests used today (whole account).
* api_football: working
* goal_api: no_requests_today
* V47 live loop: live bucket 18/60, daily 131/600, status ok; finals from the daily bucket today: 0.

## Missing evidence at V51/V52 locks (share of locked legs)

* api_football_prediction: 1.0
* goal_api_matched: 0.821
* head_to_head: 0.893
* history_100_plus_games_each: 0.893
* injuries: 1.0
* legs: 28
* lineups_at_lock: 0.036
* xg: 0.0

## Failure explanations (settled, lost frozen doubles)

* attack_overestimated: 3
* both_scores_predicted_joint_omitted: 15
* combination_outside_selected_lines: 1954
* defence_underestimated: 4
* draw_underestimated: 12
* excessive_score_concentration: 396
* high_scoring_underestimated: 24
* incomplete_evidence: 6
* lineups_missing_at_lock: 65
* provider_xg_missing: 35
* score_present_low_probability: 50
* scoring_rate_error: 26
* stale_market: 2

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

