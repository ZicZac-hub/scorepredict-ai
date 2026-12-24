# V52 research dashboard

Updated 2026-12-24T09:35:25.141483+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 11; on 3,396 unseen settled games the layer's log-loss gain was 0.001649 nats per game (95% 0.000141 to 0.003153), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 1 won of 11 verified (model expected 1.151), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 1 won of 11 verified (model expected 2.058), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 1033 verified, exact top score 113, top seven 612, win/draw/loss 527.

Selection arms on the same verified V52 pairs: A_v51_max_probability 1/11; B3_diversified_cap3 1/11; B_v13_diversified_cap2 2/11; C_balanced_marginal 1/11; D_uncertainty_adjusted 1/11; E_v52_calibrated_joint 1/11; F_bayesian_model_average 1/11; G_scenario_robust 1/11; J_double_eligible_strength_v1 1/7; K_xg_totals_v1 1/4; market_exact_five_v526 1/10

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 944 verified, exact top score 106 (expected 113.61), win/draw/loss 486 (0.5148).
* v52_every_game: 1033 verified, exact top score 113 (expected 125.78), win/draw/loss 527 (0.5102).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 234.8 / 241 (0.42) |
| 1-1 | 387.8 / 397 (0.5) |
| both_score | 1806.3 / 1826 (0.69) |
| draw | 832.5 / 899 (2.67) |
| four_plus | 1064.2 / 1117 (2.0) |
| under_1_5 | 795.9 / 815 (0.78) |
| under_2_5 | 1602.0 / 1590 (-0.42) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 1735 of 7500 requests used today (whole account).
* api_football: working
* goal_api: working
* V47 live loop: live bucket 17/60, daily 73/600, status ok; finals from the daily bucket today: 0.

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

