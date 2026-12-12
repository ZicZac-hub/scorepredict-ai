# V52 research dashboard

Updated 2026-12-12T23:42:41.251009+00:00. Checking happens here in GitHub; the website shows only locked predictions and their verified results.

## Status

| | |
| --- | --- |
| Production designation | **V52** for every game locking from the deployment, and the double and one-game pick from 2026-12-14 (owner's decision, 13 Dec 2026) |
| Research approval | **Not approved**: prospective V52 picks settled so far: 0; on 2,207 unseen settled games the layer's log-loss gain was 0.00115 nats per game (95% 0.000166 to 0.002112), not significant after a Holm correction, and no five-double gain is shown |
| V51 | keeps locking its own picks every day as the shadow comparison |

## V52 live record (locked, verified only)

* Exact five: 0 won of 0 verified (model expected 0), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Exact ten: 0 won of 0 verified (model expected 0), 0 pending, 0 already lost awaiting the second leg, 0 void.
* Every game: 0 verified, exact top score 0, top seven 0, win/draw/loss 0.

## Earlier versions (frozen records)

See `historical_audit.md` (per series) and `version_registry.json` (V1-V52). Every-game records:

* v51_every_game: 267 verified, exact top score 32 (expected 31.66), win/draw/loss 131 (0.4906).
* v52_every_game: 0 verified, exact top score 0 (expected 0.0), win/draw/loss 0 (None).

## Calibration (walk-forward, V52 against its base)

| Outcome | V52 expected / observed (z) |
| --- | --- |
| 0-0 | 147.3 / 165 (1.52) |
| 1-1 | 250.2 / 270 (1.34) |
| both_score | 1182.7 / 1189 (0.27) |
| draw | 536.5 / 596 (2.97) |
| four_plus | 701.2 / 720 (0.88) |
| under_1_5 | 509.7 / 539 (1.5) |
| under_2_5 | 1029.8 / 1046 (0.7) |

## Provider health (V51 collector, last cycle)

* API-Football Pro: 5889 of 7500 requests used today (whole account).
* api_football: working
* goal_api: partial; not working: {'fixtures': 'failing', 'fixtures/predictions': 'not_in_plan'}
* V47 live loop: live bucket 60/60, daily 355/600, status ok; finals from the daily bucket today: 0.

## Missing evidence at V51/V52 locks (share of locked legs)

* api_football_prediction: 1.0
* goal_api_matched: 1.0
* head_to_head: 1.0
* history_100_plus_games_each: 0.75
* injuries: 1.0
* legs: 4
* lineups_at_lock: 0.0
* xg: 0.0

## Failure explanations (settled, lost frozen doubles)

* attack_overestimated: 1
* both_scores_predicted_joint_omitted: 2
* combination_outside_selected_lines: 1110
* defence_underestimated: 2
* excessive_score_concentration: 263
* high_scoring_underestimated: 1
* lineups_missing_at_lock: 4
* provider_xg_missing: 1
* score_present_low_probability: 2
* scoring_rate_error: 1

Regression investigations: `regressions_2026_12_12_13.md`. Bugs: `bug_registry.json`.

