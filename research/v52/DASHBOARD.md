# V52 research dashboard

Updated 2026-12-30T10:06:45.404890+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 17; on 3,921 unseen settled games the layer's log-loss gain was 0.001456 nats per game (95% 0.000137 to 0.002842), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 2 won of 17 verified (model expected 1.948), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 3 won of 17 verified (model expected 3.472), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 1568 verified, exact top score 186, top seven 950, win/draw/loss 799.

Selection arms on the same verified V52 pairs: A_v51_max_probability 2/17; B3_diversified_cap3 2/17; B_v13_diversified_cap2 4/17; C_balanced_marginal 2/17; D_uncertainty_adjusted 2/17; E_v52_calibrated_joint 2/17; F_bayesian_model_average 2/17; G_scenario_robust 2/17; H_conditional_score_shape_v1 1/3; J_double_eligible_strength_v1 2/13; K_xg_totals_v1 2/9; market_exact_five_v526 2/16

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 1294 verified, exact top score 151 (expected 156.58), win/draw/loss 658 (0.5085).
* v52_every_game: 1568 verified, exact top score 186 (expected 193.59), win/draw/loss 799 (0.5096).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 275.1 / 280 (0.31) |
| 1-1 | 447.9 / 460 (0.61) |
| both_score | 2076.6 / 2087 (0.34) |
| draw | 963.6 / 1029 (2.44) |
| four_plus | 1221.9 / 1259 (1.31) |
| under_1_5 | 926.4 / 946 (0.75) |
| under_2_5 | 1858.6 / 1851 (-0.25) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 1385 of 7500 requests used today (whole account).
* api_football: working
* goal_api: no_requests_today
* V47 live loop: live bucket 10/60, daily 77/600, status ok; finals from the daily bucket today: 0.

## Missing evidence at V51/V52 locks (share of locked legs)

* api_football_prediction: 1.0
* goal_api_matched: 0.833
* head_to_head: 0.875
* history_100_plus_games_each: 0.958
* injuries: 1.0
* legs: 24
* lineups_at_lock: 0.042
* xg: 0.0

## Failure explanations (settled, lost frozen doubles)

* attack_overestimated: 2
* both_scores_predicted_joint_omitted: 15
* combination_outside_selected_lines: 1856
* defence_underestimated: 4
* draw_underestimated: 9
* excessive_score_concentration: 387
* high_scoring_underestimated: 22
* incomplete_evidence: 2
* lineups_missing_at_lock: 57
* provider_xg_missing: 30
* score_present_low_probability: 42
* scoring_rate_error: 24
* stale_market: 2

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

