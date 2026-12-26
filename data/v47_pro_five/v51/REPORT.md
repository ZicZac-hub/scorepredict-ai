# V51 full-evidence research (generated)

Written 2026-12-26T07:18:13.394161+00:00. Settled games looked at: 4032 (320 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 20 | 2 | 10% | 3%-30% | 2.37 |  |
| Official daily pair (V48, big games from 11 Dec) | 18 | 1 | 6% | 1%-26% | 1.64 |  |
| V49 challenger | 16 | 1 | 6% | 1%-28% | 1.73 |  |
| V50 big-game double | 11 | 0 | 0% | 0%-26% | 0.75 |  |
| V50 strong-team double | 13 | 1 | 8% | 1%-33% | 1.01 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 9 | 0 | 0% | 0%-30% | 0.64 |  |
| V8 (original) | 29 | 1 | 3% | 1%-17% |  | matched pairs |
| V25 | 29 | 2 | 7% | 2%-22% |  | matched pairs |
| V45 daily selection | 5 | 1 | 20% | 4%-62% |  |  |
| V47 Exact70 (many lines, a different bet) | 18 | 11 | 61% | 39%-80% | 12.63 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 2833 (big games 320). Training days 2026-11-19 to 2026-12-10, test days 2026-12-11 to 2026-12-25; history half-life 365 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 2730 | 0.017 | kept |
| venue | 2728 | 0.000 | did_not_help_on_test_days |
| form | 2730 | 0.000 | kept |
| elo | 2730 | 0.000 | did_not_help_on_test_days |
| h2h | 2246 | 0.022 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 530 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 707 | 0.000 | too_few_training_games |
| common | 2675 | 0.000 | kept |
| similar | 2245 | 0.062 | kept |
| injuries | 555 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 10 | 0.000 / 0.000 | too_few_training_games |
| players | 705 | 0.000 / 0.000 | too_few_training_games |
| rest | 2736 | 0.000 / 0.000 | did_not_help_on_test_days |
| draw | 2833 | 0.000 | did_not_help_on_test_days |
| temperature | 2833 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00037 (95% range -0.00061 to 0.00136, 1691 games); big games only: -0.00552 (-0.01082 to -0.00083, 141 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9428 | 0.93077 | 0.20278 |
| v51 | 2.9424 | 0.93079 | 0.20285 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 4 | 7.8% | 0.0% |
| 8%-10% | 111 | 9.5% | 10.8% |
| 10%-12% | 514 | 11.1% | 7.6% |
| 12%-14% | 755 | 13.0% | 13.5% |
| 14%-17% | 258 | 14.9% | 15.1% |
| 17%-100% | 49 | 18.0% | 14.3% |

## 4. Walk-forward (fit on all earlier days, score the next day)

15 days: mean daily gain 9e-05 (95% range -0.00191 to 0.00217); better than the market on 9 of 15 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00035 | -0.00099 to 0.00148 | 1.0 | no | -0.00014 (-0.00085 to 0.00044) |
| venue | -0.00051 | -0.00351 to 0.00187 | 1.0 | no |  |
| form | 0.00013 | -0.00055 to 0.00068 | 1.0 | no | 2e-05 (-0.00014 to 0.00026) |
| elo | -0.0002 | -0.00094 to 0.00045 | 1.0 | no |  |
| h2h | 0.00032 | -0.00028 to 0.00101 | 1.0 | no | 1e-05 (-0.00014 to 0.00021) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (119) | | | |  |
| common | 0.00013 | -0.00027 to 0.00057 | 1.0 | no | 3e-05 (-0.00012 to 0.00024) |
| similar | 0.00051 | -0.00025 to 0.00117 | 1.0 | no | 0.0 (-3e-05 to 5e-05) |
| injuries | -0.00027 | -0.00222 to 0.00088 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (62) | | | |  |
| rest | 0.0002 | -0.00145 to 0.00151 | 1.0 | no |  |
| draw | -0.00037 | -0.00194 to 0.00123 | 1.0 | no |  |
| temperature | -5e-05 | -0.0002 to 6e-05 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 141 | -0.00552 | -0.0112 to -0.00081 |
| other leagues | 1550 | 0.00091 | -0.00014 to 0.00201 |

## 6. Does a later lock help? (market odds only, same games)

980 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.15731 | +0.0 |
| 12h before | -3.13375 | +0.02356 |
| 6h before | -3.13586 | +0.02146 |
| 2h before | -3.13671 | +0.0206 |
| 60m before | -3.13341 | +0.0239 |
| 40m before | -3.13297 | +0.02434 |

One double a day, big games (official rule), test days (10): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.715.
One double a day, every league, test days (15): V51 five won 0 (ten 1), market alone five 0 (ten 1); expected five wins by the model 2.034.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 937 | 101 | 102 (market alone 101) |
| Exact score, game in its seven most likely scores | 937 | | 550 |
| Exact five, the very same pairs | 77 | 2 | 3 |
| Exact ten, the very same pairs | 77 | 4 | 5 |
| Its own big-game double each day, five | 27 | | 1 (model expected 1.95) |
| Its own big-game double each day, ten | 27 | | 4 |
| Its own one-game seven scores each day | 30 | | 15 (model expected 19.44) |

