# V52 research dashboard

Updated 2026-12-29T21:44:06.910001+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 17; on 3,921 unseen settled games the layer's log-loss gain was 0.001599 nats per game (95% 0.00028 to 0.002971), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 2 won of 17 verified (model expected 1.948), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 3 won of 17 verified (model expected 3.472), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 1520 verified, exact top score 180, top seven 925, win/draw/loss 777.

Selection arms on the same verified V52 pairs: A_v51_max_probability 2/17; B3_diversified_cap3 2/17; B_v13_diversified_cap2 4/17; C_balanced_marginal 2/17; D_uncertainty_adjusted 2/17; E_v52_calibrated_joint 2/17; F_bayesian_model_average 2/17; G_scenario_robust 2/17; H_conditional_score_shape_v1 1/3; J_double_eligible_strength_v1 2/13; K_xg_totals_v1 2/9; market_exact_five_v526 2/16

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 1247 verified, exact top score 144 (expected 150.93), win/draw/loss 638 (0.5116).
* v52_every_game: 1520 verified, exact top score 180 (expected 187.91), win/draw/loss 777 (0.5112).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 275.0 / 280 (0.31) |
| 1-1 | 447.8 / 460 (0.61) |
| both_score | 2076.7 / 2087 (0.33) |
| draw | 963.4 / 1029 (2.45) |
| four_plus | 1222.2 / 1259 (1.3) |
| under_1_5 | 926.1 / 946 (0.76) |
| under_2_5 | 1858.3 / 1851 (-0.24) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 5252 of 7500 requests used today (whole account).
* api_football: working
* goal_api: working
* V47 live loop: live bucket 60/60, daily 214/600, status live_request_budget_used; finals from the daily bucket today: 3.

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
* combination_outside_selected_lines: 1783
* defence_underestimated: 4
* draw_underestimated: 9
* excessive_score_concentration: 380
* high_scoring_underestimated: 21
* incomplete_evidence: 2
* lineups_missing_at_lock: 56
* provider_xg_missing: 30
* score_present_low_probability: 41
* scoring_rate_error: 23
* stale_market: 2

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

