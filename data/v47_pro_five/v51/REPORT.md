# V51 full-evidence research (generated)

Written 2026-12-25T19:20:54.455455+00:00. Settled games looked at: 4029 (320 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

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
| V8 (original) | 32 | 1 | 3% | 1%-16% |  | matched pairs |
| V25 | 32 | 2 | 6% | 2%-20% |  | matched pairs |
| V45 daily selection | 6 | 1 | 17% | 3%-56% |  |  |
| V47 Exact70 (many lines, a different bet) | 18 | 11 | 61% | 39%-80% | 12.63 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 2830 (big games 320). Training days 2026-11-19 to 2026-12-10, test days 2026-12-11 to 2026-12-25; history half-life 365 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 2727 | 0.029 | kept |
| venue | 2725 | 0.000 | did_not_help_on_test_days |
| form | 2727 | 0.000 | kept |
| elo | 2727 | 0.000 | did_not_help_on_test_days |
| h2h | 2243 | 0.004 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 530 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 707 | 0.000 | too_few_training_games |
| common | 2672 | 0.000 | kept |
| similar | 2243 | 0.065 | kept |
| injuries | 555 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 10 | 0.000 / 0.000 | too_few_training_games |
| players | 705 | 0.000 / 0.000 | too_few_training_games |
| rest | 2733 | 0.000 / 0.000 | did_not_help_on_test_days |
| draw | 2830 | 0.000 | did_not_help_on_test_days |
| temperature | 2830 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00039 (95% range -0.00066 to 0.00143, 1688 games); big games only: -0.0055 (-0.0108 to -0.00083, 141 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9444 | 0.93097 | 0.20305 |
| v51 | 2.944 | 0.93098 | 0.20311 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 4 | 7.8% | 0.0% |
| 8%-10% | 111 | 9.5% | 10.8% |
| 10%-12% | 514 | 11.1% | 7.6% |
| 12%-14% | 754 | 13.0% | 13.4% |
| 14%-17% | 256 | 14.9% | 15.2% |
| 17%-100% | 49 | 18.0% | 14.3% |

## 4. Walk-forward (fit on all earlier days, score the next day)

15 days: mean daily gain 0.00019 (95% range -0.00174 to 0.00221); better than the market on 9 of 15 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00037 | -0.00098 to 0.0015 | 1.0 | no | -0.00013 (-0.00083 to 0.00045) |
| venue | -0.00049 | -0.00344 to 0.00187 | 1.0 | no |  |
| form | 0.00011 | -0.00058 to 0.00066 | 1.0 | no | 2e-05 (-0.00015 to 0.00026) |
| elo | -0.00018 | -0.00093 to 0.00047 | 1.0 | no |  |
| h2h | 0.00033 | -0.00025 to 0.00101 | 1.0 | no | 1e-05 (-0.00014 to 0.00021) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (119) | | | |  |
| common | 0.00014 | -0.00026 to 0.00057 | 1.0 | no | 3e-05 (-0.00012 to 0.00024) |
| similar | 0.00052 | -0.00023 to 0.00117 | 1.0 | no | 1e-05 (-3e-05 to 5e-05) |
| injuries | -0.00027 | -0.00222 to 0.00089 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (62) | | | |  |
| rest | 0.00028 | -0.00137 to 0.00159 | 1.0 | no |  |
| draw | -0.0004 | -0.00201 to 0.0012 | 1.0 | no |  |
| temperature | -5e-05 | -0.0002 to 5e-05 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 141 | -0.0055 | -0.01118 to -0.0008 |
| other leagues | 1547 | 0.00093 | -0.00012 to 0.00194 |

## 6. Does a later lock help? (market odds only, same games)

981 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.15625 | +0.0 |
| 12h before | -3.13267 | +0.02358 |
| 6h before | -3.13482 | +0.02144 |
| 2h before | -3.13567 | +0.02058 |
| 60m before | -3.13245 | +0.02381 |
| 40m before | -3.13201 | +0.02425 |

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
| Its own one-game seven scores each day | 30 | | 15 (model expected 19.43) |

