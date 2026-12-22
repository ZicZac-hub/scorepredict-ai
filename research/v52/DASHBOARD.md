# V52 research dashboard

Updated 2026-12-22T09:40:33.224923+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 9; on 3,319 unseen settled games the layer's log-loss gain was 0.002008 nats per game (95% 0.000817 to 0.003332), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 0 won of 9 verified (model expected 0.879), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 0 won of 9 verified (model expected 1.588), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 935 verified, exact top score 102, top seven 547, win/draw/loss 481.

Selection arms on the same verified V52 pairs: A_v51_max_probability 0/9; B3_diversified_cap3 0/9; B_v13_diversified_cap2 0/9; C_balanced_marginal 0/9; D_uncertainty_adjusted 0/9; E_v52_calibrated_joint 0/9; F_bayesian_model_average 0/9; G_scenario_robust 0/9; J_double_eligible_strength_v1 0/5; K_xg_totals_v1 0/3; market_exact_five_v526 0/8

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 896 verified, exact top score 99 (expected 107.65), win/draw/loss 463 (0.5167).
* v52_every_game: 935 verified, exact top score 102 (expected 113.18), win/draw/loss 481 (0.5144).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 228.9 / 235 (0.42) |
| 1-1 | 379.2 / 385 (0.32) |
| both_score | 1767.7 / 1784 (0.57) |
| draw | 813.8 / 875 (2.48) |
| four_plus | 1040.9 / 1091 (1.91) |
| under_1_5 | 777.0 / 794 (0.71) |
| under_2_5 | 1564.5 / 1550 (-0.52) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 2132 of 7500 requests used today (whole account).
* api_football: working
* goal_api: no_requests_today
* V47 live loop: live bucket 17/60, daily 70/600, status ok; finals from the daily bucket today: 0.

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
* both_scores_predicted_joint_omitted: 6
* combination_outside_selected_lines: 1513
* defence_underestimated: 4
* draw_underestimated: 3
* excessive_score_concentration: 345
* high_scoring_underestimated: 13
* incomplete_evidence: 1
* lineups_missing_at_lock: 36
* provider_xg_missing: 15
* score_present_low_probability: 30
* scoring_rate_error: 15
* stale_market: 2

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

