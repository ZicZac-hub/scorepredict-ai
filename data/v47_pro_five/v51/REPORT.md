# V51 full-evidence research (generated)

Written 2026-12-19T20:00:28.791292+00:00. Settled games looked at: 3224 (285 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 15 | 1 | 7% | 1%-30% | 1.7 |  |
| Official daily pair (V48, big games from 11 Dec) | 12 | 0 | 0% | 0%-24% | 1.04 |  |
| V49 challenger | 12 | 0 | 0% | 0%-24% | 1.26 |  |
| V50 big-game double | 9 | 0 | 0% | 0%-30% | 0.63 |  |
| V50 strong-team double | 9 | 1 | 11% | 2%-43% | 0.74 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 6 | 0 | 0% | 0%-39% | 0.43 |  |
| V8 (original) | 29 | 1 | 3% | 1%-17% |  | matched pairs |
| V25 | 29 | 2 | 7% | 2%-22% |  | matched pairs |
| V45 daily selection | 6 | 1 | 17% | 3%-56% |  |  |
| V47 Exact70 (many lines, a different bet) | 14 | 8 | 57% | 33%-79% | 9.82 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 3118 (big games 285). Training days 2026-11-19 to 2026-12-06, test days 2026-12-07 to 2026-12-19; history half-life 365 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 1994 | 0.000 | did_not_help_on_test_days |
| venue | 1993 | 0.000 | did_not_help_on_test_days |
| form | 1994 | 0.000 | did_not_help_on_test_days |
| elo | 1994 | 0.000 | did_not_help_on_test_days |
| h2h | 1680 | 0.073 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 268 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 512 | 0.000 | too_few_training_games |
| common | 1939 | 0.000 | did_not_help_on_test_days |
| similar | 1625 | 0.000 | did_not_help_on_test_days |
| injuries | 2937 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 1 | 0.000 / 0.000 | too_few_training_games |
| players | 470 | 0.000 / 0.000 | too_few_training_games |
| rest | 2097 | 0.000 / 0.000 | did_not_help_on_test_days |
| draw | 3118 | 0.072 | kept |
| temperature | 3118 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.001 (95% range -0.00055 to 0.00274, 1447 games); big games only: 0.0009 (-0.00404 to 0.00574, 142 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9597 | 0.93084 | 0.19936 |
| v51 | 2.9587 | 0.93071 | 0.19932 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 8%-10% | 89 | 9.4% | 9.0% |
| 10%-12% | 341 | 11.1% | 10.3% |
| 12%-14% | 755 | 13.1% | 13.1% |
| 14%-17% | 249 | 14.6% | 18.1% |
| 17%-100% | 13 | 18.0% | 15.4% |

## 4. Walk-forward (fit on all earlier days, score the next day)

13 days: mean daily gain 0.00066 (95% range -0.00132 to 0.00254); better than the market on 8 of 13 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | -7e-05 | -0.00138 to 0.00127 | 1.0 | no |  |
| venue | -0.00013 | -0.00316 to 0.00247 | 1.0 | no |  |
| form | -0.00031 | -0.00193 to 0.0007 | 1.0 | no |  |
| elo | -0.00059 | -0.00152 to 0.00042 | 1.0 | no |  |
| h2h | 0.00045 | -2e-05 to 0.00097 | 0.33 | no | 0.00035 (-3e-05 to 0.00078) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (84) | | | |  |
| common | -1e-05 | -0.00032 to 0.00025 | 1.0 | no |  |
| similar | -0.00046 | -0.00174 to 0.00074 | 1.0 | no |  |
| injuries | -0.0016 | -0.00408 to 0.00056 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (60) | | | |  |
| rest | -0.0005 | -0.00119 to 0.00017 | 1.0 | no |  |
| draw | 0.00065 | -0.00073 to 0.00179 | 1.0 | no | 0.00055 (-0.00077 to 0.00165) |
| temperature | -0.00145 | -0.00382 to 0.00035 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 142 | 0.0009 | -0.00417 to 0.0059 |
| other leagues | 1305 | 0.00101 | -0.00082 to 0.00282 |

## 6. Does a later lock help? (market odds only, same games)

634 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.18986 | +0.0 |
| 12h before | -3.15484 | +0.03502 |
| 6h before | -3.15919 | +0.03067 |
| 2h before | -3.15932 | +0.03054 |
| 60m before | -3.15912 | +0.03075 |
| 40m before | -3.15849 | +0.03137 |

One double a day, big games (official rule), test days (11): V51 five won 0 (ten 1), market alone five 0 (ten 0); expected five wins by the model 0.794.
One double a day, every league, test days (13): V51 five won 0 (ten 1), market alone five 0 (ten 3); expected five wins by the model 1.503.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 631 | 74 | 76 (market alone 74) |
| Exact score, game in its seven most likely scores | 631 | | 362 |
| Exact five, the very same pairs | 56 | 2 | 3 |
| Exact ten, the very same pairs | 56 | 3 | 7 |
| Its own big-game double each day, five | 24 | | 1 (model expected 1.7) |
| Its own big-game double each day, ten | 24 | | 5 |
| Its own one-game seven scores each day | 27 | | 13 (model expected 17.29) |

