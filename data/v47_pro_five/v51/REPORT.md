# V51 full-evidence research (generated)

Written 2026-12-19T14:28:05.904405+00:00. Settled games looked at: 3210 (284 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 14 | 1 | 7% | 1%-31% | 1.58 |  |
| Official daily pair (V48, big games from 11 Dec) | 11 | 0 | 0% | 0%-26% | 1.0 |  |
| V49 challenger | 11 | 0 | 0% | 0%-26% | 1.14 |  |
| V50 big-game double | 8 | 0 | 0% | 0%-32% | 0.55 |  |
| V50 strong-team double | 9 | 1 | 11% | 2%-43% | 0.74 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 5 | 0 | 0% | 0%-43% | 0.38 |  |
| V8 (original) | 27 | 1 | 4% | 1%-18% |  | matched pairs |
| V25 | 27 | 2 | 7% | 2%-23% |  | matched pairs |
| V45 daily selection | 6 | 1 | 17% | 3%-56% |  |  |
| V47 Exact70 (many lines, a different bet) | 13 | 7 | 54% | 29%-77% | 9.12 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 3104 (big games 284). Training days 2026-11-19 to 2026-12-06, test days 2026-12-07 to 2026-12-19; history half-life 365 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 1980 | 0.000 | did_not_help_on_test_days |
| venue | 1979 | 0.000 | did_not_help_on_test_days |
| form | 1980 | 0.000 | did_not_help_on_test_days |
| elo | 1980 | 0.000 | did_not_help_on_test_days |
| h2h | 1666 | 0.070 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 257 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 506 | 0.000 | too_few_training_games |
| common | 1925 | 0.000 | did_not_help_on_test_days |
| similar | 1612 | 0.000 | did_not_help_on_test_days |
| injuries | 2926 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 0 | 0.000 / 0.000 | too_few_training_games |
| players | 464 | 0.000 / 0.000 | too_few_training_games |
| rest | 2083 | 0.000 / 0.000 | did_not_help_on_test_days |
| draw | 3104 | 0.072 | kept |
| temperature | 3104 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00096 (95% range -0.00065 to 0.00259, 1433 games); big games only: 0.00087 (-0.00402 to 0.00588, 141 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9556 | 0.93042 | 0.19914 |
| v51 | 2.9546 | 0.93031 | 0.19911 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 8%-10% | 89 | 9.4% | 9.0% |
| 10%-12% | 337 | 11.1% | 10.1% |
| 12%-14% | 745 | 13.1% | 13.2% |
| 14%-17% | 249 | 14.6% | 18.1% |
| 17%-100% | 13 | 18.0% | 15.4% |

## 4. Walk-forward (fit on all earlier days, score the next day)

13 days: mean daily gain 0.00059 (95% range -0.00139 to 0.00247); better than the market on 8 of 13 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | -0.00013 | -0.0015 to 0.00125 | 1.0 | no |  |
| venue | -0.00022 | -0.00334 to 0.00241 | 1.0 | no |  |
| form | -0.00035 | -0.002 to 0.00069 | 1.0 | no |  |
| elo | -0.00055 | -0.00148 to 0.00049 | 1.0 | no |  |
| h2h | 0.00042 | -4e-05 to 0.00094 | 0.4235 | no | 0.00033 (-6e-05 to 0.00076) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (84) | | | |  |
| common | -5e-05 | -0.00035 to 0.00022 | 1.0 | no |  |
| similar | -0.0004 | -0.00162 to 0.00076 | 1.0 | no |  |
| injuries | -0.00128 | -0.00381 to 0.00079 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (60) | | | |  |
| rest | -0.00047 | -0.00119 to 0.00022 | 1.0 | no |  |
| draw | 0.00064 | -0.00078 to 0.00179 | 1.0 | no | 0.00055 (-0.00081 to 0.00166) |
| temperature | -0.00129 | -0.00351 to 0.0004 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 141 | 0.00087 | -0.0036 to 0.00577 |
| other leagues | 1292 | 0.00097 | -0.00072 to 0.00267 |

## 6. Does a later lock help? (market odds only, same games)

623 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.18663 | +0.0 |
| 12h before | -3.15106 | +0.03557 |
| 6h before | -3.15522 | +0.03142 |
| 2h before | -3.15528 | +0.03136 |
| 60m before | -3.15477 | +0.03187 |
| 40m before | -3.15414 | +0.0325 |

One double a day, big games (official rule), test days (11): V51 five won 0 (ten 1), market alone five 0 (ten 0); expected five wins by the model 0.785.
One double a day, every league, test days (13): V51 five won 0 (ten 1), market alone five 0 (ten 3); expected five wins by the model 1.503.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 619 | 73 | 74 (market alone 73) |
| Exact score, game in its seven most likely scores | 619 | | 358 |
| Exact five, the very same pairs | 54 | 2 | 3 |
| Exact ten, the very same pairs | 54 | 3 | 7 |
| Its own big-game double each day, five | 24 | | 1 (model expected 1.69) |
| Its own big-game double each day, ten | 24 | | 5 |
| Its own one-game seven scores each day | 27 | | 13 (model expected 17.25) |

