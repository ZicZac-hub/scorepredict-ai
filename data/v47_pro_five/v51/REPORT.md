# V51 full-evidence research (generated)

Written 2026-12-14T05:00:25.357712+00:00. Settled games looked at: 3190 (241 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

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

Games with at least one extra source: 2041 (big games 241). Training days 2026-11-19 to 2026-12-03, test days 2026-12-04 to 2026-12-13; history half-life 90 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 1822 | 0.000 | kept |
| venue | 1818 | 0.050 | kept |
| form | 1822 | 0.022 | kept |
| elo | 1822 | 0.000 | did_not_help_on_test_days |
| h2h | 1520 | 0.031 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 79 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 731 | 0.000 | did_not_help_on_test_days |
| common | 1792 | 0.000 | did_not_help_on_test_days |
| similar | 1492 | 0.000 | did_not_help_on_test_days |
| injuries | 1154 | 0.000 / 0.000 | too_few_training_games |
| lineups | 0 | 0.000 / 0.000 | too_few_training_games |
| players | 482 | 0.000 / 0.000 | too_few_training_games |
| rest | 1862 | 0.000 / 0.000 | did_not_help_on_test_days |
| draw | 2041 | 0.000 | did_not_help_on_test_days |
| temperature | 2041 | 0.027 | kept |

Test-day gain in log probability of the real score over the market alone: 0.00123 (95% range -0.00083 to 0.00326, 1385 games); big games only: -0.00273 (-0.01201 to 0.00625, 128 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9126 | 0.92698 | 0.19603 |
| v51 | 2.9114 | 0.92693 | 0.19599 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 1 | 7.8% | 0.0% |
| 8%-10% | 71 | 9.5% | 7.0% |
| 10%-12% | 444 | 11.1% | 10.8% |
| 12%-14% | 709 | 13.0% | 15.2% |
| 14%-17% | 140 | 14.8% | 12.9% |
| 17%-100% | 20 | 18.1% | 15.0% |

## 4. Walk-forward (fit on all earlier days, score the next day)

10 days: mean daily gain -0.00034 (95% range -0.00531 to 0.00344); better than the market on 6 of 10 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.0006 | -0.00127 to 0.00256 | 1.0 | no | 1e-05 (-9e-05 to 0.00011) |
| venue | 0.00094 | -0.00146 to 0.00324 | 1.0 | no | 0.00012 (-0.0007 to 0.0013) |
| form | 0.00085 | -0.00093 to 0.0023 | 1.0 | no | 1e-05 (-4e-05 to 4e-05) |
| elo | 0.0 | 0.0 to 0.0 | 1.0 | no |  |
| h2h | 0.00012 | 0.0 to 0.00026 | 0.24 | no | -0.0 (-8e-05 to 9e-05) |
| xg | too few training games (12) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | -0.00131 | -0.00309 to 0.00038 | 1.0 | no |  |
| common | 0.0 | 0.0 to 0.0 | 1.0 | no |  |
| similar | 7e-05 | 1e-05 to 0.00015 | 0.088 | no |  |
| injuries | too few training games (113) | | | |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (106) | | | |  |
| rest | -0.00062 | -0.00169 to 0.00039 | 1.0 | no |  |
| draw | -0.00511 | -0.00893 to -0.00163 | 1.0 | no |  |
| temperature | 0.00041 | -0.00037 to 0.00093 | 1.0 | no | 0.00018 (-0.00062 to 0.00102) |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 128 | -0.00273 | -0.0116 to 0.00622 |
| other leagues | 1257 | 0.00163 | -0.00059 to 0.00359 |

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

One double a day, big games (official rule), test days (9): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.653.
One double a day, every league, test days (10): V51 five won 1 (ten 3), market alone five 1 (ten 3); expected five wins by the model 1.197.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 355 | 45 | 43 (market alone 44) |
| Exact score, game in its seven most likely scores | 355 | | 216 |
| Exact five, the very same pairs | 30 | 2 | 2 |
| Exact ten, the very same pairs | 30 | 2 | 3 |
| Its own big-game double each day, five | 20 | | 1 (model expected 1.4) |
| Its own big-game double each day, ten | 20 | | 4 |
| Its own one-game seven scores each day | 23 | | 13 (model expected 14.76) |

