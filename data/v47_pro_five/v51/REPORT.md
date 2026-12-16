# V51 full-evidence research (generated)

Written 2026-12-16T02:58:16.279558+00:00. Settled games looked at: 3336 (263 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 12 | 1 | 8% | 1%-35% | 1.33 |  |
| Official daily pair (V48, big games from 11 Dec) | 9 | 0 | 0% | 0%-30% | 0.81 |  |
| V49 challenger | 8 | 0 | 0% | 0%-32% | 0.83 |  |
| V50 big-game double | 6 | 0 | 0% | 0%-39% | 0.43 |  |
| V50 strong-team double | 7 | 1 | 14% | 3%-51% | 0.58 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 4 | 0 | 0% | 0%-49% | 0.31 |  |
| V8 (original) | 26 | 1 | 4% | 1%-19% |  | matched pairs |
| V25 | 26 | 2 | 8% | 2%-24% |  | matched pairs |
| V45 daily selection | 5 | 1 | 20% | 4%-62% |  |  |
| V47 Exact70 (many lines, a different bet) | 10 | 6 | 60% | 31%-83% | 7.01 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 2614 (big games 263). Training days 2026-11-19 to 2026-12-04, test days 2026-12-05 to 2026-12-15; history half-life 365 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 1890 | 0.000 | kept |
| venue | 1886 | 0.084 | kept |
| form | 1890 | 0.000 | did_not_help_on_test_days |
| elo | 1890 | 0.000 | kept |
| h2h | 1600 | 0.030 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 136 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 518 | 0.000 | too_few_training_games |
| common | 1860 | 0.000 | kept |
| similar | 1541 | 0.000 | did_not_help_on_test_days |
| injuries | 1988 | 0.000 / 0.000 | too_few_training_games |
| lineups | 0 | 0.000 / 0.000 | too_few_training_games |
| players | 398 | 0.000 / 0.000 | too_few_training_games |
| rest | 1946 | -0.026 / 0.097 | kept |
| draw | 2614 | 0.000 | did_not_help_on_test_days |
| temperature | 2614 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.0023 (95% range -0.0001 to 0.0047, 1961 games); big games only: 0.00688 (-0.01016 to 0.02414, 149 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9262 | 0.92855 | 0.19686 |
| v51 | 2.9239 | 0.92847 | 0.1968 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 2 | 7.6% | 0.0% |
| 8%-10% | 125 | 9.4% | 9.6% |
| 10%-12% | 612 | 11.1% | 9.6% |
| 12%-14% | 1036 | 13.0% | 15.4% |
| 14%-17% | 168 | 14.9% | 14.3% |
| 17%-100% | 18 | 18.1% | 11.1% |

## 4. Walk-forward (fit on all earlier days, score the next day)

11 days: mean daily gain 0.00193 (95% range -0.00277 to 0.00605); better than the market on 9 of 11 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 6e-05 | -1e-05 to 0.00012 | 0.352 | no | 0.00016 (-0.00035 to 0.00046) |
| venue | 0.00096 | -0.00015 to 0.00196 | 0.352 | no | 0.001 (-5e-05 to 0.00185) |
| form | 0.00045 | -0.00012 to 0.00089 | 0.352 | no |  |
| elo | 0.0 | 0.0 to 0.0 | 1.0 | no | 0.00014 (-0.00031 to 0.00041) |
| h2h | 0.0 | 0.0 to 0.0 | 1.0 | no | 2e-05 (-0.00036 to 0.00034) |
| xg | too few training games (13) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (120) | | | |  |
| common | 0.0 | 0.0 to 0.0 | 1.0 | no | 0.00013 (-0.00021 to 0.00034) |
| similar | 0.00038 | -2e-05 to 0.00083 | 0.3015 | no |  |
| injuries | too few training games (114) | | | |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (18) | | | |  |
| rest | 0.00129 | 0.00032 to 0.00305 | 0.055 | no | 0.00121 (0.00042 to 0.00263) |
| draw | -0.00311 | -0.00474 to -0.00069 | 1.0 | no |  |
| temperature | 0.00024 | -0.00048 to 0.00066 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 149 | 0.00688 | -0.01075 to 0.02206 |
| other leagues | 1812 | 0.00192 | -0.00051 to 0.00443 |

## 6. Does a later lock help? (market odds only, same games)

520 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.12608 | +0.0 |
| 12h before | -3.12554 | +0.00055 |
| 6h before | -3.12983 | -0.00374 |
| 2h before | -3.12996 | -0.00388 |
| 60m before | -3.12899 | -0.00291 |
| 40m before | -3.12824 | -0.00215 |

One double a day, big games (official rule), test days (11): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.798.
One double a day, every league, test days (11): V51 five won 1 (ten 3), market alone five 1 (ten 3); expected five wins by the model 1.279.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 467 | 54 | 54 (market alone 54) |
| Exact score, game in its seven most likely scores | 467 | | 272 |
| Exact five, the very same pairs | 40 | 2 | 4 |
| Exact ten, the very same pairs | 40 | 3 | 4 |
| Its own big-game double each day, five | 22 | | 1 (model expected 1.56) |
| Its own big-game double each day, ten | 22 | | 3 |
| Its own one-game seven scores each day | 25 | | 13 (model expected 16.12) |

