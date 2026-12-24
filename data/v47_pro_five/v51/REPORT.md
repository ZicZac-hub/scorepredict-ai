# V51 full-evidence research (generated)

Written 2026-12-24T19:31:59.035563+00:00. Settled games looked at: 3981 (320 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 18 | 1 | 6% | 1%-26% | 2.08 |  |
| Official daily pair (V48, big games from 11 Dec) | 17 | 0 | 0% | 0%-18% | 1.49 |  |
| V49 challenger | 15 | 0 | 0% | 0%-20% | 1.58 |  |
| V50 big-game double | 11 | 0 | 0% | 0%-26% | 0.75 |  |
| V50 strong-team double | 13 | 1 | 8% | 1%-33% | 1.01 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 9 | 0 | 0% | 0%-30% | 0.64 |  |
| V8 (original) | 32 | 1 | 3% | 1%-16% |  | matched pairs |
| V25 | 32 | 2 | 6% | 2%-20% |  | matched pairs |
| V45 daily selection | 6 | 1 | 17% | 3%-56% |  |  |
| V47 Exact70 (many lines, a different bet) | 17 | 10 | 59% | 36%-78% | 11.93 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 2783 (big games 320). Training days 2026-11-19 to 2026-12-09, test days 2026-12-10 to 2026-12-24; history half-life 180 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 2680 | 0.072 | kept |
| venue | 2678 | 0.000 | did_not_help_on_test_days |
| form | 2680 | 0.000 | did_not_help_on_test_days |
| elo | 2680 | 0.000 | kept |
| h2h | 2209 | 0.000 | did_not_help_on_test_days |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 494 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 704 | 0.000 | too_few_training_games |
| common | 2625 | 0.001 | kept |
| similar | 2207 | 0.000 | did_not_help_on_test_days |
| injuries | 555 | -0.008 / -0.024 | kept |
| lineups | 10 | 0.000 / 0.000 | too_few_training_games |
| players | 698 | 0.000 / 0.000 | too_few_training_games |
| rest | 2686 | -0.088 / 0.028 | kept |
| draw | 2783 | 0.085 | kept |
| temperature | 2783 | -0.029 | kept |

Test-day gain in log probability of the real score over the market alone: 0.00119 (95% range -0.0011 to 0.00359, 1664 games); big games only: -0.0047 (-0.01351 to 0.00455, 150 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9495 | 0.93127 | 0.20417 |
| v51 | 2.9483 | 0.9313 | 0.20416 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 2 | 7.5% | 0.0% |
| 8%-10% | 95 | 9.4% | 9.5% |
| 10%-12% | 372 | 11.2% | 8.9% |
| 12%-14% | 690 | 13.0% | 11.5% |
| 14%-17% | 464 | 14.8% | 16.6% |
| 17%-100% | 41 | 18.1% | 12.2% |

## 4. Walk-forward (fit on all earlier days, score the next day)

15 days: mean daily gain 0.00049 (95% range -0.00367 to 0.00494); better than the market on 8 of 15 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00038 | -0.00081 to 0.00161 | 1.0 | no | 0.00042 (-0.00019 to 0.00122) |
| venue | -0.00049 | -0.00313 to 0.00202 | 1.0 | no |  |
| form | 0.0 | -0.00085 to 0.00069 | 1.0 | no |  |
| elo | -0.00018 | -0.00103 to 0.00065 | 1.0 | no | -2e-05 (-0.00021 to 0.00023) |
| h2h | 0.00052 | 0.00013 to 0.0011 | 0.022 | yes |  |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (109) | | | |  |
| common | 0.00013 | -0.00027 to 0.0006 | 1.0 | no | -1e-05 (-0.00031 to 0.00035) |
| similar | 0.00053 | -0.00016 to 0.00123 | 0.66 | no |  |
| injuries | 3e-05 | -0.00136 to 0.00087 | 1.0 | no | 0.00011 (-0.00085 to 0.00095) |
| lineups | too few training games (0) | | | |  |
| players | too few training games (58) | | | |  |
| rest | 0.00043 | -0.00125 to 0.00177 | 1.0 | no | 0.00046 (-0.00059 to 0.00125) |
| draw | -2e-05 | -0.00151 to 0.00167 | 1.0 | no | 0.00021 (-0.001 to 0.00191) |
| temperature | -3e-05 | -0.0001 to 2e-05 | 1.0 | no | 0.00034 (-0.00034 to 0.00128) |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 150 | -0.0047 | -0.01428 to 0.00508 |
| other leagues | 1514 | 0.00177 | -0.00085 to 0.00424 |

## 6. Does a later lock help? (market odds only, same games)

971 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.1569 | +0.0 |
| 12h before | -3.1326 | +0.02429 |
| 6h before | -3.13473 | +0.02216 |
| 2h before | -3.13584 | +0.02106 |
| 60m before | -3.13264 | +0.02425 |
| 40m before | -3.1322 | +0.02469 |

One double a day, big games (official rule), test days (11): V51 five won 0 (ten 1), market alone five 0 (ten 0); expected five wins by the model 0.826.
One double a day, every league, test days (15): V51 five won 0 (ten 2), market alone five 0 (ten 1); expected five wins by the model 1.999.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 926 | 100 | 107 (market alone 100) |
| Exact score, game in its seven most likely scores | 926 | | 538 |
| Exact five, the very same pairs | 74 | 2 | 3 |
| Exact ten, the very same pairs | 74 | 4 | 10 |
| Its own big-game double each day, five | 27 | | 1 (model expected 2.03) |
| Its own big-game double each day, ten | 27 | | 4 |
| Its own one-game seven scores each day | 30 | | 16 (model expected 19.56) |

