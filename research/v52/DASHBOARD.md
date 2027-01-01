# V52 research dashboard

Updated 2027-01-01T10:29:53.887582+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 19; on 4,078 unseen settled games the layer's log-loss gain was 0.001765 nats per game (95% 0.000304 to 0.003193), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 2 won of 19 verified (model expected 2.193), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 3 won of 19 verified (model expected 3.907), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 1659 verified, exact top score 202, top seven 1017, win/draw/loss 851.

Selection arms on the same verified V52 pairs: A_v51_max_probability 2/19; B3_diversified_cap3 2/19; B_v13_diversified_cap2 4/19; C_balanced_marginal 2/19; D_uncertainty_adjusted 2/19; E_v52_calibrated_joint 2/19; F_bayesian_model_average 2/19; G_scenario_robust 2/19; H_conditional_score_shape_v1 1/3; J_double_eligible_strength_v1 2/15; K_xg_totals_v1 2/10; market_exact_five_v526 2/18

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 1335 verified, exact top score 159 (expected 162.07), win/draw/loss 684 (0.5124).
* v52_every_game: 1659 verified, exact top score 202 (expected 205.63), win/draw/loss 851 (0.513).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 287.9 / 295 (0.44) |
| 1-1 | 466.0 / 483 (0.84) |
| both_score | 2154.7 / 2169 (0.45) |
| draw | 1003.0 / 1077 (2.71) |
| four_plus | 1266.2 / 1306 (1.38) |
| under_1_5 | 967.5 / 991 (0.88) |
| under_2_5 | 1938.3 / 1930 (-0.27) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 3057 of 7500 requests used today (whole account).
* api_football: working
* goal_api: no_requests_today
* V47 live loop: live bucket 22/60, daily 111/600, status ok; finals from the daily bucket today: 0.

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
* combination_outside_selected_lines: 1908
* defence_underestimated: 4
* draw_underestimated: 12
* excessive_score_concentration: 395
* high_scoring_underestimated: 23
* incomplete_evidence: 5
* lineups_missing_at_lock: 62
* provider_xg_missing: 34
* score_present_low_probability: 47
* scoring_rate_error: 24
* stale_market: 2

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

