# V52 research dashboard

Updated 2026-12-29T10:20:44.321178+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 16; on 3,842 unseen settled games the layer's log-loss gain was 0.001585 nats per game (95% 0.000213 to 0.003009), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 2 won of 16 verified (model expected 1.808), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 3 won of 16 verified (model expected 3.231), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 1481 verified, exact top score 174, top seven 902, win/draw/loss 757.

Selection arms on the same verified V52 pairs: A_v51_max_probability 2/16; B3_diversified_cap3 2/16; B_v13_diversified_cap2 4/16; C_balanced_marginal 2/16; D_uncertainty_adjusted 2/16; E_v52_calibrated_joint 2/16; F_bayesian_model_average 2/16; G_scenario_robust 2/16; H_conditional_score_shape_v1 1/3; J_double_eligible_strength_v1 2/12; K_xg_totals_v1 2/8; market_exact_five_v526 2/15

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 1228 verified, exact top score 140 (expected 148.2), win/draw/loss 630 (0.513).
* v52_every_game: 1481 verified, exact top score 174 (expected 182.4), win/draw/loss 757 (0.5111).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 269.8 / 276 (0.4) |
| 1-1 | 438.9 / 451 (0.62) |
| both_score | 2033.6 / 2046 (0.41) |
| draw | 944.1 / 1013 (2.6) |
| four_plus | 1196.8 / 1240 (1.54) |
| under_1_5 | 908.2 / 928 (0.76) |
| under_2_5 | 1821.8 / 1814 (-0.26) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 2154 of 7500 requests used today (whole account).
* api_football: working
* goal_api: no_requests_today
* V47 live loop: live bucket 10/60, daily 74/600, status ok; finals from the daily bucket today: 0.

## Missing evidence at V51/V52 locks (share of locked legs)

* api_football_prediction: 1.0
* goal_api_matched: 0.818
* head_to_head: 0.864
* history_100_plus_games_each: 0.955
* injuries: 1.0
* legs: 22
* lineups_at_lock: 0.045
* xg: 0.0

## Failure explanations (settled, lost frozen doubles)

* attack_overestimated: 2
* both_scores_predicted_joint_omitted: 15
* combination_outside_selected_lines: 1772
* defence_underestimated: 4
* draw_underestimated: 6
* excessive_score_concentration: 380
* high_scoring_underestimated: 18
* incomplete_evidence: 2
* lineups_missing_at_lock: 53
* provider_xg_missing: 27
* score_present_low_probability: 38
* scoring_rate_error: 20
* stale_market: 2

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

