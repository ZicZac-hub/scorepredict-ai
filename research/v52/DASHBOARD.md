# V52 research dashboard

Updated 2026-12-23T00:56:18.844841+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 10; on 3,362 unseen settled games the layer's log-loss gain was 0.002143 nats per game (95% 0.000989 to 0.003449), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 0 won of 10 verified (model expected 1.014), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 0 won of 10 verified (model expected 1.822), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 986 verified, exact top score 106, top seven 580, win/draw/loss 505.

Selection arms on the same verified V52 pairs: A_v51_max_probability 0/10; B3_diversified_cap3 0/10; B_v13_diversified_cap2 1/10; C_balanced_marginal 0/10; D_uncertainty_adjusted 0/10; E_v52_calibrated_joint 0/10; F_bayesian_model_average 0/10; G_scenario_robust 0/10; J_double_eligible_strength_v1 0/6; K_xg_totals_v1 0/3; market_exact_five_v526 0/9

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 927 verified, exact top score 102 (expected 111.26), win/draw/loss 478 (0.5156).
* v52_every_game: 986 verified, exact top score 106 (expected 119.42), win/draw/loss 505 (0.5122).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 231.8 / 237 (0.35) |
| 1-1 | 383.7 / 390 (0.34) |
| both_score | 1789.9 / 1808 (0.63) |
| draw | 823.8 / 885 (2.47) |
| four_plus | 1055.0 / 1108 (2.01) |
| under_1_5 | 786.7 / 806 (0.8) |
| under_2_5 | 1584.2 / 1570 (-0.5) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 58 of 7500 requests used today (whole account).
* api_football: working
* goal_api: no_requests_today
* V47 live loop: live bucket 0/60, daily 11/600, status ok; finals from the daily bucket today: 0.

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

