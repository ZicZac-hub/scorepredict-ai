# V51 full-evidence research (generated)

Written 2026-12-11T06:29:21.809734+00:00. Settled games looked at: 2584 (179 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 7 | 1 | 14% | 3%-51% | 0.8 |  |
| Official daily pair (V48, big games from 11 Dec) | 4 | 0 | 0% | 0%-49% | 0.4 |  |
| V49 challenger | 3 | 0 | 0% | 0%-56% | 0.32 |  |
| V50 big-game double | 2 | 0 | 0% | 0%-66% | 0.13 |  |
| V50 strong-team double | 2 | 1 | 50% | 9%-91% | 0.17 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V8 (original) | 22 | 1 | 4% | 1%-22% |  | matched pairs |
| V25 | 22 | 2 | 9% | 3%-28% |  | matched pairs |
| V45 daily selection | 5 | 1 | 20% | 4%-62% |  |  |
| V47 Exact70 (many lines, a different bet) | 5 | 3 | 60% | 23%-88% | 3.51 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 1387 (big games 179). Training days 2026-11-19 to 2026-12-01, test days 2026-12-02 to 2026-12-10; history half-life 90 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 1387 | 0.000 | kept |
| venue | 1381 | 0.201 | kept |
| form | 1387 | 0.000 | did_not_help_on_test_days |
| elo | 1387 | 0.000 | kept |
| h2h | 130 | 0.000 | too_few_training_games |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 0 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| injuries | 178 | 0.000 / 0.000 | too_few_training_games |
| lineups | 177 | 0.000 / 0.000 | too_few_training_games |
| players | 0 | 0.000 / 0.000 | too_few_training_games |
| rest | 1387 | 0.000 / 0.000 | did_not_help_on_test_days |
| draw | 1387 | 0.000 | did_not_help_on_test_days |
| temperature | 1387 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00632 (95% range 0.00096 to 0.01186, 769 games); big games only: 0.0176 (-0.00013 to 0.0395, 77 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.956 | 0.93017 | 0.19576 |
| v51 | 2.9497 | 0.92982 | 0.19524 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 1 | 7.7% | 0.0% |
| 8%-10% | 57 | 9.4% | 10.5% |
| 10%-12% | 278 | 11.0% | 11.9% |
| 12%-14% | 374 | 13.0% | 15.0% |
| 14%-17% | 51 | 14.8% | 5.9% |
| 17%-100% | 8 | 17.8% | 25.0% |

## 4. Walk-forward (fit on all earlier days, score the next day)

9 days: mean daily gain 0.00678 (95% range -0.00021 to 0.01381); better than the market on 6 of 9 days.

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 77 | 0.0176 | 0.00065 to 0.03721 |
| other leagues | 692 | 0.00506 | -0.0005 to 0.01082 |

## 6. Does a later lock help? (market odds only, same games)

241 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.18389 | +0.0 |
| 12h before | -3.18385 | +4e-05 |
| 6h before | -3.19224 | -0.00836 |
| 2h before | -3.195 | -0.01112 |
| 60m before | -3.19275 | -0.00886 |
| 40m before | -3.19226 | -0.00837 |

One double a day, big games (official rule), test days (7): V51 five won 1 (ten 1), market alone five 1 (ten 1); expected five wins by the model 0.491.
One double a day, every league, test days (9): V51 five won 1 (ten 2), market alone five 1 (ten 1); expected five wins by the model 1.042.

Overlapping pairs are never counted twice: one pick per day.

