# V51 full-evidence research (generated)

Written 2026-12-13T20:27:39.148381+00:00. Settled games looked at: 3190 (241 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 10 | 1 | 10% | 2%-40% | 1.1 |  |
| Official daily pair (V48, big games from 11 Dec) | 7 | 0 | 0% | 0%-35% | 0.63 |  |
| V49 challenger | 6 | 0 | 0% | 0%-39% | 0.6 |  |
| V50 big-game double | 5 | 0 | 0% | 0%-43% | 0.35 |  |
| V50 strong-team double | 5 | 1 | 20% | 4%-62% | 0.43 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 3 | 0 | 0% | 0%-56% | 0.23 |  |
| V8 (original) | 25 | 1 | 4% | 1%-20% |  | matched pairs |
| V25 | 25 | 2 | 8% | 2%-25% |  | matched pairs |
| V45 daily selection | 5 | 1 | 20% | 4%-62% |  |  |
| V47 Exact70 (many lines, a different bet) | 8 | 5 | 62% | 31%-86% | 5.61 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 2136 (big games 241). Training days 2026-11-19 to 2026-12-03, test days 2026-12-04 to 2026-12-13; history half-life 90 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 1944 | 0.000 | kept |
| venue | 1938 | 0.072 | kept |
| form | 1944 | 0.022 | kept |
| elo | 1944 | 0.000 | did_not_help_on_test_days |
| h2h | 1569 | 0.007 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 79 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 870 | 0.000 | kept |
| common | 1914 | 0.000 | did_not_help_on_test_days |
| similar | 1585 | 0.111 | kept |
| injuries | 838 | 0.000 / 0.000 | too_few_training_games |
| lineups | 0 | 0.000 / 0.000 | too_few_training_games |
| players | 408 | 0.000 / 0.000 | too_few_training_games |
| rest | 1979 | 0.000 / 0.000 | did_not_help_on_test_days |
| draw | 2136 | 0.000 | did_not_help_on_test_days |
| temperature | 2136 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00123 (95% range -0.00265 to 0.00495, 1431 games); big games only: -0.00439 (-0.02099 to 0.01202, 128 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9208 | 0.92775 | 0.19604 |
| v51 | 2.9195 | 0.92772 | 0.19635 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 2 | 7.7% | 0.0% |
| 8%-10% | 104 | 9.5% | 9.6% |
| 10%-12% | 463 | 11.1% | 10.6% |
| 12%-14% | 695 | 13.0% | 15.0% |
| 14%-17% | 147 | 14.9% | 9.5% |
| 17%-100% | 20 | 18.3% | 25.0% |

## 4. Walk-forward (fit on all earlier days, score the next day)

10 days: mean daily gain -0.0006 (95% range -0.00786 to 0.00581); better than the market on 5 of 10 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00019 | -0.00506 to 0.00518 | 1.0 | no | -0.00015 (-0.00026 to -0.0) |
| venue | 0.00134 | -0.00393 to 0.00659 | 1.0 | no | 0.00059 (-0.00047 to 0.00157) |
| form | 0.00058 | -0.00435 to 0.00448 | 1.0 | no | 0.00028 (-0.00056 to 0.00094) |
| elo | -2e-05 | -0.00049 to 0.00042 | 1.0 | no |  |
| h2h | 0.00113 | -0.0007 to 0.00297 | 0.981 | no | 0.00018 (-9e-05 to 0.0004) |
| xg | too few training games (12) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | -0.00149 | -0.00303 to -2e-05 | 1.0 | no | 0.00017 (-8e-05 to 0.00037) |
| common | 0.00072 | -0.00029 to 0.002 | 0.865 | no |  |
| similar | 0.00208 | -0.00075 to 0.0053 | 0.8525 | no | 0.00038 (0.00013 to 0.0006) |
| injuries | too few training games (113) | | | |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (106) | | | |  |
| rest | -0.00013 | -0.00167 to 0.00131 | 1.0 | no |  |
| draw | -0.00548 | -0.00891 to -0.00228 | 1.0 | no |  |
| temperature | 0.00031 | -0.00034 to 0.00077 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 128 | -0.00439 | -0.02062 to 0.01202 |
| other leagues | 1303 | 0.00178 | -0.00239 to 0.00569 |

## 6. Does a later lock help? (market odds only, same games)

437 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.08019 | +0.0 |
| 12h before | -3.07951 | +0.00068 |
| 6h before | -3.08467 | -0.00448 |
| 2h before | -3.08543 | -0.00524 |
| 60m before | -3.08376 | -0.00356 |
| 40m before | -3.08338 | -0.00319 |

One double a day, big games (official rule), test days (9): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.638.
One double a day, every league, test days (10): V51 five won 1 (ten 3), market alone five 1 (ten 3); expected five wins by the model 1.245.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 355 | 45 | 42 (market alone 44) |
| Exact score, game in its seven most likely scores | 355 | | 215 |
| Exact five, the very same pairs | 30 | 2 | 2 |
| Exact ten, the very same pairs | 30 | 2 | 3 |
| Its own big-game double each day, five | 20 | | 1 (model expected 1.39) |
| Its own big-game double each day, ten | 20 | | 3 |
| Its own one-game seven scores each day | 23 | | 13 (model expected 14.77) |

