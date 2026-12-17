# V51 full-evidence research (generated)

Written 2026-12-17T16:38:12.676458+00:00. Settled games looked at: 3439 (263 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 12 | 1 | 8% | 1%-35% | 1.33 |  |
| Official daily pair (V48, big games from 11 Dec) | 10 | 0 | 0% | 0%-28% | 0.92 |  |
| V49 challenger | 9 | 0 | 0% | 0%-30% | 0.93 |  |
| V50 big-game double | 6 | 0 | 0% | 0%-39% | 0.43 |  |
| V50 strong-team double | 7 | 1 | 14% | 3%-51% | 0.58 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 4 | 0 | 0% | 0%-49% | 0.31 |  |
| V8 (original) | 26 | 1 | 4% | 1%-19% |  | matched pairs |
| V25 | 26 | 2 | 8% | 2%-24% |  | matched pairs |
| V45 daily selection | 5 | 1 | 20% | 4%-62% |  |  |
| V47 Exact70 (many lines, a different bet) | 11 | 6 | 55% | 28%-79% | 7.72 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 2954 (big games 263). Training days 2026-11-19 to 2026-12-05, test days 2026-12-06 to 2026-12-17; history half-life 365 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 1987 | 0.000 | kept |
| venue | 1983 | 0.088 | kept |
| form | 1987 | 0.019 | kept |
| elo | 1987 | 0.000 | did_not_help_on_test_days |
| h2h | 1675 | 0.000 | did_not_help_on_test_days |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 178 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 549 | 0.000 | too_few_training_games |
| common | 1957 | 0.000 | did_not_help_on_test_days |
| similar | 1619 | 0.000 | did_not_help_on_test_days |
| injuries | 2438 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 0 | 0.000 / 0.000 | too_few_training_games |
| players | 431 | 0.000 / 0.000 | too_few_training_games |
| rest | 2050 | -0.025 / 0.087 | kept |
| draw | 2954 | 0.000 | did_not_help_on_test_days |
| temperature | 2954 | 0.024 | kept |

Test-day gain in log probability of the real score over the market alone: 0.00181 (95% range 0.00024 to 0.00341, 1993 games); big games only: 0.00125 (-0.00813 to 0.01083, 144 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9188 | 0.92797 | 0.19692 |
| v51 | 2.917 | 0.92787 | 0.19672 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 2 | 7.8% | 0.0% |
| 8%-10% | 106 | 9.5% | 11.3% |
| 10%-12% | 562 | 11.1% | 9.8% |
| 12%-14% | 1049 | 13.1% | 15.0% |
| 14%-17% | 248 | 14.9% | 15.7% |
| 17%-100% | 26 | 18.1% | 15.4% |

## 4. Walk-forward (fit on all earlier days, score the next day)

12 days: mean daily gain -0.00093 (95% range -0.00589 to 0.00343); better than the market on 8 of 12 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00046 | -0.00068 to 0.0013 | 1.0 | no | -5e-05 (-9e-05 to -1e-05) |
| venue | 0.00097 | -0.001 to 0.00233 | 1.0 | no | 0.00027 (-0.00056 to 0.00164) |
| form | 0.0006 | -0.00113 to 0.00156 | 1.0 | no | -3e-05 (-0.00027 to 8e-05) |
| elo | 0.0 | 0.0 to 0.0 | 1.0 | no |  |
| h2h | 0.00019 | 2e-05 to 0.00034 | 0.13 | no |  |
| xg | too few training games (17) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (131) | | | |  |
| common | 7e-05 | -0.00045 to 0.0005 | 1.0 | no |  |
| similar | 0.00054 | -0.00076 to 0.00141 | 1.0 | no |  |
| injuries | -0.00077 | -0.00258 to 0.00054 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (27) | | | |  |
| rest | 0.00065 | 0.00036 to 0.00101 | 0.0 | yes | 0.00055 (0.00037 to 0.0009) |
| draw | -0.00131 | -0.00201 to -0.00041 | 1.0 | no |  |
| temperature | 0.00038 | -0.00071 to 0.00106 | 1.0 | no | 0.00023 (-0.00065 to 0.00077) |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 144 | 0.00125 | -0.00669 to 0.01089 |
| other leagues | 1849 | 0.00186 | 0.00041 to 0.0033 |

## 6. Does a later lock help? (market odds only, same games)

548 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.12158 | +0.0 |
| 12h before | -3.12085 | +0.00072 |
| 6h before | -3.12573 | -0.00415 |
| 2h before | -3.12592 | -0.00434 |
| 60m before | -3.1263 | -0.00473 |
| 40m before | -3.12558 | -0.00401 |

One double a day, big games (official rule), test days (10): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.748.
One double a day, every league, test days (12): V51 five won 1 (ten 3), market alone five 1 (ten 3); expected five wins by the model 1.486.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 514 | 57 | 57 (market alone 57) |
| Exact score, game in its seven most likely scores | 514 | | 300 |
| Exact five, the very same pairs | 46 | 2 | 4 |
| Exact ten, the very same pairs | 46 | 3 | 4 |
| Its own big-game double each day, five | 22 | | 1 (model expected 1.57) |
| Its own big-game double each day, ten | 22 | | 3 |
| Its own one-game seven scores each day | 25 | | 14 (model expected 16.09) |

