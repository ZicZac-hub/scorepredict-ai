# V52 research dashboard

Updated 2026-12-31T10:15:24.980363+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 18; on 4,022 unseen settled games the layer's log-loss gain was 0.001831 nats per game (95% 0.000463 to 0.003206), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 2 won of 18 verified (model expected 2.073), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 3 won of 18 verified (model expected 3.692), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 1628 verified, exact top score 198, top seven 996, win/draw/loss 829.

Selection arms on the same verified V52 pairs: A_v51_max_probability 2/18; B3_diversified_cap3 2/18; B_v13_diversified_cap2 4/18; C_balanced_marginal 2/18; D_uncertainty_adjusted 2/18; E_v52_calibrated_joint 2/18; F_bayesian_model_average 2/18; G_scenario_robust 2/18; H_conditional_score_shape_v1 1/3; J_double_eligible_strength_v1 2/14; K_xg_totals_v1 2/10; market_exact_five_v526 2/17

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 1326 verified, exact top score 159 (expected 160.92), win/draw/loss 677 (0.5106).
* v52_every_game: 1628 verified, exact top score 198 (expected 201.69), win/draw/loss 829 (0.5092).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 283.5 / 291 (0.47) |
| 1-1 | 459.6 / 471 (0.57) |
| both_score | 2126.6 / 2135 (0.27) |
| draw | 989.1 / 1057 (2.5) |
| four_plus | 1249.7 / 1291 (1.44) |
| under_1_5 | 953.3 / 977 (0.89) |
| under_2_5 | 1910.6 / 1901 (-0.31) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 2337 of 7500 requests used today (whole account).
* api_football: working
* goal_api: no_requests_today
* V47 live loop: live bucket 26/60, daily 80/600, status ok; finals from the daily bucket today: 0.

## Missing evidence at V51/V52 locks (share of locked legs)

* api_football_prediction: 1.0
* goal_api_matched: 0.846
* head_to_head: 0.885
* history_100_plus_games_each: 0.962
* injuries: 1.0
* legs: 26
* lineups_at_lock: 0.038
* xg: 0.0

## Failure explanations (settled, lost frozen doubles)

* attack_overestimated: 2
* both_scores_predicted_joint_omitted: 15
* combination_outside_selected_lines: 1905
* defence_underestimated: 4
* draw_underestimated: 10
* excessive_score_concentration: 395
* high_scoring_underestimated: 23
* incomplete_evidence: 2
* lineups_missing_at_lock: 59
* provider_xg_missing: 31
* score_present_low_probability: 44
* scoring_rate_error: 24
* stale_market: 2

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

