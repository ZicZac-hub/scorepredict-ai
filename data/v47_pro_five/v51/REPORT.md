# V51 full-evidence research (generated)

Written 2026-12-18T22:49:48.603048+00:00. Settled games looked at: 3072 (281 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 14 | 1 | 7% | 1%-31% | 1.58 |  |
| Official daily pair (V48, big games from 11 Dec) | 11 | 0 | 0% | 0%-26% | 1.0 |  |
| V49 challenger | 11 | 0 | 0% | 0%-26% | 1.14 |  |
| V50 big-game double | 8 | 0 | 0% | 0%-32% | 0.55 |  |
| V50 strong-team double | 8 | 1 | 12% | 2%-47% | 0.66 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 5 | 0 | 0% | 0%-43% | 0.38 |  |
| V8 (original) | 27 | 1 | 4% | 1%-18% |  | matched pairs |
| V25 | 27 | 2 | 7% | 2%-23% |  | matched pairs |
| V45 daily selection | 6 | 1 | 17% | 3%-56% |  |  |
| V47 Exact70 (many lines, a different bet) | 13 | 7 | 54% | 29%-77% | 9.12 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 2784 (big games 281). Training days 2026-11-19 to 2026-12-06, test days 2026-12-07 to 2026-12-18; history half-life 365 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 1858 | 0.000 | kept |
| venue | 1857 | 0.064 | kept |
| form | 1858 | 0.000 | did_not_help_on_test_days |
| elo | 1858 | 0.000 | did_not_help_on_test_days |
| h2h | 1572 | 0.017 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 207 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 542 | 0.000 | too_few_training_games |
| common | 1819 | 0.000 | did_not_help_on_test_days |
| similar | 1511 | 0.000 | did_not_help_on_test_days |
| injuries | 2464 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 0 | 0.000 / 0.000 | too_few_training_games |
| players | 461 | 0.000 / 0.000 | too_few_training_games |
| rest | 1930 | -0.029 / 0.074 | kept |
| draw | 2784 | 0.089 | kept |
| temperature | 2784 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00183 (95% range -0.00111 to 0.00512, 1297 games); big games only: 0.00092 (-0.01358 to 0.0147, 138 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9384 | 0.92923 | 0.19767 |
| v51 | 2.9365 | 0.92905 | 0.19765 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 8%-10% | 76 | 9.4% | 10.5% |
| 10%-12% | 258 | 11.1% | 10.8% |
| 12%-14% | 645 | 13.1% | 12.1% |
| 14%-17% | 308 | 14.6% | 18.2% |
| 17%-100% | 10 | 18.3% | 20.0% |

## 4. Walk-forward (fit on all earlier days, score the next day)

12 days: mean daily gain -1e-05 (95% range -0.0052 to 0.00449); better than the market on 8 of 12 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 7e-05 | -0.00145 to 0.00145 | 1.0 | no | 6e-05 (-0.00017 to 0.00031) |
| venue | 0.00021 | -0.0026 to 0.00257 | 1.0 | no | 0.00011 (-0.00131 to 0.00121) |
| form | -0.00027 | -0.00277 to 0.0013 | 1.0 | no |  |
| elo | -9e-05 | -0.00026 to 0.0001 | 1.0 | no |  |
| h2h | 0.00038 | -0.00011 to 0.00089 | 0.57 | no | -1e-05 (-9e-05 to 8e-05) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (141) | | | |  |
| common | -0.00021 | -0.00075 to 0.00017 | 1.0 | no |  |
| similar | -0.00033 | -0.00162 to 0.00091 | 1.0 | no |  |
| injuries | -0.00158 | -0.00431 to 0.00105 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (66) | | | |  |
| rest | 0.0009 | 0.00016 to 0.00178 | 0.1595 | no | 0.00096 (0.00024 to 0.00187) |
| draw | 0.00072 | -0.00126 to 0.00229 | 1.0 | no | 0.0008 (-0.00093 to 0.00213) |
| temperature | -0.00049 | -0.00232 to 0.00119 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 138 | 0.00092 | -0.01281 to 0.01526 |
| other leagues | 1159 | 0.00194 | -0.00116 to 0.00482 |

## 6. Does a later lock help? (market odds only, same games)

570 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.15229 | +0.0 |
| 12h before | -3.15166 | +0.00063 |
| 6h before | -3.15628 | -0.00399 |
| 2h before | -3.15631 | -0.00402 |
| 60m before | -3.15612 | -0.00383 |
| 40m before | -3.15542 | -0.00314 |

One double a day, big games (official rule), test days (10): V51 five won 0 (ten 1), market alone five 0 (ten 0); expected five wins by the model 0.758.
One double a day, every league, test days (12): V51 five won 0 (ten 2), market alone five 0 (ten 3); expected five wins by the model 1.395.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 543 | 62 | 61 (market alone 62) |
| Exact score, game in its seven most likely scores | 543 | | 316 |
| Exact five, the very same pairs | 51 | 2 | 3 |
| Exact ten, the very same pairs | 51 | 3 | 7 |
| Its own big-game double each day, five | 23 | | 1 (model expected 1.66) |
| Its own big-game double each day, ten | 23 | | 4 |
| Its own one-game seven scores each day | 26 | | 14 (model expected 16.76) |

