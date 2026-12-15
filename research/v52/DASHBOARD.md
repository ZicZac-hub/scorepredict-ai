# V52 research dashboard

Updated 2026-12-15T00:25:49.419669+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 2; on 2,736 unseen settled games the layer's log-loss gain was 0.001518 nats per game (95% 0.000701 to 0.002374), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 0 won of 2 verified (model expected 0.164), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 0 won of 2 verified (model expected 0.304), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 156 verified, exact top score 13, top seven 80, win/draw/loss 83.

Selection arms on the same verified V52 pairs: A_v51_max_probability 0/2; B3_diversified_cap3 0/2; B_v13_diversified_cap2 0/2; C_balanced_marginal 0/2; D_uncertainty_adjusted 0/2; E_v52_calibrated_joint 0/2; F_bayesian_model_average 0/2; G_scenario_robust 0/2; market_exact_five_v526 0/1

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 423 verified, exact top score 45 (expected 50.26), win/draw/loss 212 (0.5012).
* v52_every_game: 156 verified, exact top score 13 (expected 18.42), win/draw/loss 83 (0.5321).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 182.0 / 198 (1.23) |
| 1-1 | 309.4 / 334 (1.49) |
| both_score | 1466.9 / 1484 (0.66) |
| draw | 663.8 / 734 (3.15) |
| four_plus | 871.3 / 890 (0.78) |
| under_1_5 | 630.4 / 656 (1.18) |
| under_2_5 | 1274.6 / 1280 (0.21) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 16 of 7500 requests used today (whole account).
* api_football: working
* goal_api: no_requests_today
* V47 live loop: live bucket 0/60, daily 18/600, status ok; finals from the daily bucket today: 0.

## Missing evidence at V51/V52 locks (share of locked legs)

* api_football_prediction: 1.0
* goal_api_matched: 1.0
* head_to_head: 1.0
* history_100_plus_games_each: 0.875
* injuries: 1.0
* legs: 8
* lineups_at_lock: 0.0
* xg: 0.0

## Failure explanations (settled, lost frozen doubles)

* attack_overestimated: 1
* both_scores_predicted_joint_omitted: 4
* combination_outside_selected_lines: 1212
* defence_underestimated: 2
* excessive_score_concentration: 271
* high_scoring_underestimated: 5
* lineups_missing_at_lock: 12
* provider_xg_missing: 5
* score_omitted_from_distribution: 2
* score_present_low_probability: 6
* scoring_rate_error: 1

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

