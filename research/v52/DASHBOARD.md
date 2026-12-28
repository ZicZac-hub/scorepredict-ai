# V52 research dashboard

Updated 2026-12-28T00:29:32.439298+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 15; on 3,778 unseen settled games the layer's log-loss gain was 0.001813 nats per game (95% 0.000473 to 0.003147), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 2 won of 15 verified (model expected 1.695), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 2 won of 15 verified (model expected 3.016), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 1414 verified, exact top score 167, top seven 858, win/draw/loss 727.

Selection arms on the same verified V52 pairs: A_v51_max_probability 2/15; B3_diversified_cap3 2/15; B_v13_diversified_cap2 3/15; C_balanced_marginal 2/15; D_uncertainty_adjusted 2/15; E_v52_calibrated_joint 2/15; F_bayesian_model_average 2/15; G_scenario_robust 2/15; H_conditional_score_shape_v1 1/3; J_double_eligible_strength_v1 2/11; K_xg_totals_v1 2/7; market_exact_five_v526 2/14

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 1170 verified, exact top score 133 (expected 141.43), win/draw/loss 603 (0.5154).
* v52_every_game: 1414 verified, exact top score 167 (expected 174.46), win/draw/loss 727 (0.5141).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 264.2 / 271 (0.44) |
| 1-1 | 431.6 / 438 (0.33) |
| both_score | 2002.5 / 2013 (0.35) |
| draw | 928.0 / 993 (2.47) |
| four_plus | 1178.7 / 1227 (1.73) |
| under_1_5 | 891.1 / 908 (0.66) |
| under_2_5 | 1789.0 / 1775 (-0.47) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 53 of 7500 requests used today (whole account).
* api_football: working
* goal_api: no_requests_today
* V47 live loop: live bucket 1/60, daily 13/600, status ok; finals from the daily bucket today: 0.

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
* both_scores_predicted_joint_omitted: 12
* combination_outside_selected_lines: 1723
* defence_underestimated: 4
* draw_underestimated: 6
* excessive_score_concentration: 380
* high_scoring_underestimated: 18
* incomplete_evidence: 2
* lineups_missing_at_lock: 50
* provider_xg_missing: 27
* score_present_low_probability: 38
* scoring_rate_error: 20
* stale_market: 2

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

