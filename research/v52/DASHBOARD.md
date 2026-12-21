# V52 research dashboard

Updated 2026-12-21T09:52:55.168057+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 8; on 3,076 unseen settled games the layer's log-loss gain was 0.00208 nats per game (95% 0.000798 to 0.003601), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 0 won of 8 verified (model expected 0.773), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 0 won of 8 verified (model expected 1.402), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 890 verified, exact top score 96, top seven 525, win/draw/loss 456.

Selection arms on the same verified V52 pairs: A_v51_max_probability 0/8; B3_diversified_cap3 0/8; B_v13_diversified_cap2 0/8; C_balanced_marginal 0/8; D_uncertainty_adjusted 0/8; E_v52_calibrated_joint 0/8; F_bayesian_model_average 0/8; G_scenario_robust 0/8; J_double_eligible_strength_v1 0/4; K_xg_totals_v1 0/2; market_exact_five_v526 0/7

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 873 verified, exact top score 96 (expected 105.04), win/draw/loss 449 (0.5143).
* v52_every_game: 890 verified, exact top score 96 (expected 107.63), win/draw/loss 456 (0.5124).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 203.0 / 211 (0.59) |
| 1-1 | 347.7 / 361 (0.76) |
| both_score | 1657.7 / 1665 (0.27) |
| draw | 745.3 / 808 (2.65) |
| four_plus | 986.0 / 1023 (1.46) |
| under_1_5 | 700.3 / 718 (0.77) |
| under_2_5 | 1424.0 / 1423 (-0.04) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 2987 of 7500 requests used today (whole account).
* api_football: working
* goal_api: no_requests_today
* V47 live loop: live bucket 17/60, daily 120/600, status ok; finals from the daily bucket today: 0.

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
* combination_outside_selected_lines: 1471
* defence_underestimated: 4
* draw_underestimated: 3
* excessive_score_concentration: 330
* high_scoring_underestimated: 13
* lineups_missing_at_lock: 32
* provider_xg_missing: 14
* score_present_low_probability: 27
* scoring_rate_error: 12
* stale_market: 1

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

