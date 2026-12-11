# V51 full-evidence research (generated)

Written 2026-12-11T23:18:46.262645+00:00. Settled games looked at: 2659 (215 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 7 | 1 | 14% | 3%-51% | 0.8 |  |
| Official daily pair (V48, big games from 11 Dec) | 5 | 0 | 0% | 0%-43% | 0.47 |  |
| V49 challenger | 4 | 0 | 0% | 0%-49% | 0.42 |  |
| V50 big-game double | 3 | 0 | 0% | 0%-56% | 0.2 |  |
| V50 strong-team double | 3 | 1 | 33% | 6%-79% | 0.25 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 1 | 0 | 0% | 0%-79% | 0.07 |  |
| V8 (original) | 22 | 1 | 4% | 1%-22% |  | matched pairs |
| V25 | 22 | 2 | 9% | 3%-28% |  | matched pairs |
| V45 daily selection | 5 | 1 | 20% | 4%-62% |  |  |
| V47 Exact70 (many lines, a different bet) | 5 | 3 | 60% | 23%-88% | 3.51 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 1596 (big games 215). Training days 2026-11-19 to 2026-12-01, test days 2026-12-02 to 2026-12-11; history half-life 365 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 1596 | 0.000 | kept |
| venue | 1591 | 0.205 | kept |
| form | 1596 | 0.000 | did_not_help_on_test_days |
| elo | 1596 | 0.000 | did_not_help_on_test_days |
| h2h | 137 | 0.000 | too_few_training_games |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 8 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| injuries | 186 | 0.000 / 0.000 | too_few_training_games |
| lineups | 0 | 0.000 / 0.000 | too_few_training_games |
| players | 3 | 0.000 / 0.000 | too_few_training_games |
| rest | 1596 | 0.000 / 0.000 | did_not_help_on_test_days |
| draw | 1596 | 0.000 | did_not_help_on_test_days |
| temperature | 1596 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00497 (95% range 0.00144 to 0.00865, 899 games); big games only: 0.00157 (-0.01165 to 0.01417, 113 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9307 | 0.92865 | 0.19485 |
| v51 | 2.9257 | 0.9284 | 0.19428 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 8%-10% | 58 | 9.4% | 8.6% |
| 10%-12% | 325 | 11.1% | 12.9% |
| 12%-14% | 445 | 13.0% | 16.4% |
| 14%-17% | 60 | 14.9% | 10.0% |
| 17%-100% | 11 | 18.0% | 18.2% |

## 4. Walk-forward (fit on all earlier days, score the next day)

10 days: mean daily gain 0.00217 (95% range -0.00838 to 0.00968); better than the market on 6 of 10 days.

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 113 | 0.00157 | -0.01165 to 0.01464 |
| other leagues | 786 | 0.00546 | 0.00152 to 0.0094 |

## 6. Does a later lock help? (market odds only, same games)

269 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.17022 | +0.0 |
| 12h before | -3.16873 | +0.0015 |
| 6h before | -3.17569 | -0.00547 |
| 2h before | -3.17827 | -0.00805 |
| 60m before | -3.17637 | -0.00615 |
| 40m before | -3.17593 | -0.00571 |

One double a day, big games (official rule), test days (8): V51 five won 1 (ten 1), market alone five 1 (ten 1); expected five wins by the model 0.568.
One double a day, every league, test days (10): V51 five won 0 (ten 2), market alone five 1 (ten 1); expected five wins by the model 1.231.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 80 | 10 | 10 (market alone 10) |
| Exact score, game in its seven most likely scores | 80 | | 50 |
| Exact five, the very same pairs | 20 | 2 | 1 |
| Exact ten, the very same pairs | 20 | 2 | 4 |
| Its own big-game double each day, five | 18 | | 1 (model expected 1.26) |
| Its own big-game double each day, ten | 18 | | 3 |
| Its own one-game seven scores each day | 21 | | 11 (model expected 13.5) |

