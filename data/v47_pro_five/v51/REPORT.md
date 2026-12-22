# V51 full-evidence research (generated)

Written 2026-12-22T10:37:59.537820+00:00. Settled games looked at: 3853 (318 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 16 | 1 | 6% | 1%-28% | 1.79 |  |
| Official daily pair (V48, big games from 11 Dec) | 15 | 0 | 0% | 0%-20% | 1.25 |  |
| V49 challenger | 13 | 0 | 0% | 0%-23% | 1.33 |  |
| V50 big-game double | 11 | 0 | 0% | 0%-26% | 0.75 |  |
| V50 strong-team double | 12 | 1 | 8% | 1%-35% | 0.95 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 9 | 0 | 0% | 0%-30% | 0.64 |  |
| V8 (original) | 29 | 1 | 3% | 1%-17% |  | matched pairs |
| V25 | 29 | 2 | 7% | 2%-22% |  | matched pairs |
| V45 daily selection | 6 | 1 | 17% | 3%-56% |  |  |
| V47 Exact70 (many lines, a different bet) | 14 | 8 | 57% | 33%-79% | 9.82 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 2658 (big games 318). Training days 2026-11-19 to 2026-12-07, test days 2026-12-08 to 2026-12-21; history half-life 180 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 2555 | 0.000 | kept |
| venue | 2553 | 0.000 | did_not_help_on_test_days |
| form | 2555 | 0.000 | did_not_help_on_test_days |
| elo | 2555 | 0.000 | kept |
| h2h | 2104 | 0.056 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 383 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 677 | 0.000 | too_few_training_games |
| common | 2500 | 0.000 | did_not_help_on_test_days |
| similar | 2115 | 0.050 | kept |
| injuries | 550 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 9 | 0.000 / 0.000 | too_few_training_games |
| players | 650 | 0.000 / 0.000 | too_few_training_games |
| rest | 2561 | 0.000 / 0.000 | did_not_help_on_test_days |
| draw | 2658 | 0.000 | did_not_help_on_test_days |
| temperature | 2658 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00038 (95% range -0.00072 to 0.00148, 1632 games); big games only: -0.00223 (-0.00727 to 0.00253, 160 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9543 | 0.93247 | 0.20291 |
| v51 | 2.9539 | 0.93246 | 0.20289 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 3 | 7.8% | 0.0% |
| 8%-10% | 112 | 9.5% | 12.5% |
| 10%-12% | 526 | 11.1% | 8.2% |
| 12%-14% | 728 | 13.0% | 12.1% |
| 14%-17% | 226 | 14.8% | 15.9% |
| 17%-100% | 37 | 18.0% | 13.5% |

## 4. Walk-forward (fit on all earlier days, score the next day)

14 days: mean daily gain -0.00044 (95% range -0.00246 to 0.00144); better than the market on 9 of 14 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00026 | -0.00104 to 0.00142 | 1.0 | no | -1e-05 (-0.00022 to 0.00019) |
| venue | -0.00048 | -0.00345 to 0.00223 | 1.0 | no |  |
| form | -0.00028 | -0.0016 to 0.00059 | 1.0 | no |  |
| elo | -0.00023 | -0.00108 to 0.0005 | 1.0 | no | 0.0 (-4e-05 to 4e-05) |
| h2h | 0.00046 | -5e-05 to 0.00113 | 0.4455 | no | 0.0 (-4e-05 to 4e-05) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (1) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (91) | | | |  |
| common | 2e-05 | -0.00027 to 0.00027 | 1.0 | no |  |
| similar | 0.00038 | -0.00087 to 0.00139 | 1.0 | no | 0.00012 (-0.00071 to 0.00083) |
| injuries | -0.00012 | -0.00194 to 0.00104 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (47) | | | |  |
| rest | 0.00031 | -0.0014 to 0.00181 | 1.0 | no |  |
| draw | -0.0002 | -0.00168 to 0.00135 | 1.0 | no |  |
| temperature | -0.00049 | -0.00154 to 0.00023 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 160 | -0.00223 | -0.00724 to 0.00251 |
| other leagues | 1472 | 0.00066 | -0.00032 to 0.0017 |

## 6. Does a later lock help? (market odds only, same games)

908 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.15915 | +0.0 |
| 12h before | -3.13436 | +0.02479 |
| 6h before | -3.13658 | +0.02257 |
| 2h before | -3.13706 | +0.02209 |
| 60m before | -3.13452 | +0.02463 |
| 40m before | -3.13405 | +0.0251 |

One double a day, big games (official rule), test days (12): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.85.
One double a day, every league, test days (14): V51 five won 0 (ten 1), market alone five 0 (ten 1); expected five wins by the model 1.765.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 875 | 95 | 96 (market alone 94) |
| Exact score, game in its seven most likely scores | 875 | | 508 |
| Exact five, the very same pairs | 64 | 2 | 3 |
| Exact ten, the very same pairs | 64 | 3 | 4 |
| Its own big-game double each day, five | 26 | | 1 (model expected 1.9) |
| Its own big-game double each day, ten | 26 | | 4 |
| Its own one-game seven scores each day | 29 | | 15 (model expected 18.9) |

