# V51 full-evidence research (generated)

Written 2026-12-18T14:28:15.900061+00:00. Settled games looked at: 3065 (281 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 12 | 1 | 8% | 1%-35% | 1.33 |  |
| Official daily pair (V48, big games from 11 Dec) | 11 | 0 | 0% | 0%-26% | 1.0 |  |
| V49 challenger | 10 | 0 | 0% | 0%-28% | 1.01 |  |
| V50 big-game double | 7 | 0 | 0% | 0%-35% | 0.51 |  |
| V50 strong-team double | 8 | 1 | 12% | 2%-47% | 0.66 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 5 | 0 | 0% | 0%-43% | 0.38 |  |
| V8 (original) | 27 | 1 | 4% | 1%-18% |  | matched pairs |
| V25 | 27 | 2 | 7% | 2%-23% |  | matched pairs |
| V45 daily selection | 5 | 1 | 20% | 4%-62% |  |  |
| V47 Exact70 (many lines, a different bet) | 11 | 6 | 55% | 28%-79% | 7.72 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 2777 (big games 281). Training days 2026-11-19 to 2026-12-06, test days 2026-12-07 to 2026-12-18; history half-life 365 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 1851 | 0.000 | kept |
| venue | 1850 | 0.058 | kept |
| form | 1851 | 0.000 | did_not_help_on_test_days |
| elo | 1851 | 0.000 | did_not_help_on_test_days |
| h2h | 1568 | 0.030 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 203 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 542 | 0.000 | too_few_training_games |
| common | 1812 | 0.000 | did_not_help_on_test_days |
| similar | 1506 | 0.000 | did_not_help_on_test_days |
| injuries | 2460 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 0 | 0.000 / 0.000 | too_few_training_games |
| players | 461 | 0.000 / 0.000 | too_few_training_games |
| rest | 1923 | -0.033 / 0.075 | kept |
| draw | 2777 | 0.095 | kept |
| temperature | 2777 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00187 (95% range -0.00143 to 0.00511, 1290 games); big games only: 0.00092 (-0.01358 to 0.0147, 138 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9403 | 0.92936 | 0.19765 |
| v51 | 2.9384 | 0.92917 | 0.19761 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 8%-10% | 76 | 9.4% | 10.5% |
| 10%-12% | 258 | 11.1% | 10.8% |
| 12%-14% | 643 | 13.1% | 12.1% |
| 14%-17% | 303 | 14.6% | 18.1% |
| 17%-100% | 10 | 18.3% | 20.0% |

## 4. Walk-forward (fit on all earlier days, score the next day)

12 days: mean daily gain -0.00024 (95% range -0.0055 to 0.00431); better than the market on 8 of 12 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 7e-05 | -0.00146 to 0.00146 | 1.0 | no | 4e-05 (-0.00021 to 0.00028) |
| venue | 0.00019 | -0.00269 to 0.00254 | 1.0 | no | 6e-05 (-0.00139 to 0.00117) |
| form | -0.00035 | -0.00297 to 0.00126 | 1.0 | no |  |
| elo | -9e-05 | -0.00026 to 0.0001 | 1.0 | no |  |
| h2h | 0.00041 | -5e-05 to 0.00093 | 0.4 | no | -2e-05 (-0.0001 to 6e-05) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (141) | | | |  |
| common | -0.00021 | -0.00073 to 0.00017 | 1.0 | no |  |
| similar | -0.00032 | -0.00157 to 0.00092 | 1.0 | no |  |
| injuries | -0.00159 | -0.00432 to 0.00105 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (66) | | | |  |
| rest | 0.0009 | 0.00013 to 0.00182 | 0.165 | no | 0.00095 (0.00021 to 0.00187) |
| draw | 0.0008 | -0.00117 to 0.0024 | 1.0 | no | 0.00091 (-0.00076 to 0.00229) |
| temperature | -0.00053 | -0.00234 to 0.00112 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 138 | 0.00092 | -0.01281 to 0.01526 |
| other leagues | 1152 | 0.00199 | -0.00076 to 0.00509 |

## 6. Does a later lock help? (market odds only, same games)

571 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.15048 | +0.0 |
| 12h before | -3.14978 | +0.00069 |
| 6h before | -3.15445 | -0.00398 |
| 2h before | -3.15448 | -0.00401 |
| 60m before | -3.15442 | -0.00394 |
| 40m before | -3.15373 | -0.00325 |

One double a day, big games (official rule), test days (10): V51 five won 0 (ten 1), market alone five 0 (ten 0); expected five wins by the model 0.758.
One double a day, every league, test days (12): V51 five won 0 (ten 2), market alone five 0 (ten 2); expected five wins by the model 1.37.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 538 | 61 | 60 (market alone 61) |
| Exact score, game in its seven most likely scores | 538 | | 311 |
| Exact five, the very same pairs | 50 | 2 | 3 |
| Exact ten, the very same pairs | 50 | 3 | 7 |
| Its own big-game double each day, five | 23 | | 1 (model expected 1.66) |
| Its own big-game double each day, ten | 23 | | 4 |
| Its own one-game seven scores each day | 26 | | 14 (model expected 16.76) |

