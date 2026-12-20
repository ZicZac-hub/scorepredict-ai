# V51 full-evidence research (generated)

Written 2026-12-20T22:25:56.930975+00:00. Settled games looked at: 3593 (302 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 15 | 1 | 7% | 1%-30% | 1.7 |  |
| Official daily pair (V48, big games from 11 Dec) | 14 | 0 | 0% | 0%-22% | 1.19 |  |
| V49 challenger | 12 | 0 | 0% | 0%-24% | 1.26 |  |
| V50 big-game double | 10 | 0 | 0% | 0%-28% | 0.7 |  |
| V50 strong-team double | 11 | 1 | 9% | 2%-38% | 0.87 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 8 | 0 | 0% | 0%-32% | 0.59 |  |
| V8 (original) | 30 | 1 | 3% | 1%-17% |  | matched pairs |
| V25 | 30 | 2 | 7% | 2%-21% |  | matched pairs |
| V45 daily selection | 5 | 1 | 20% | 4%-62% |  |  |
| V47 Exact70 (many lines, a different bet) | 14 | 8 | 57% | 33%-79% | 9.82 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 3562 (big games 302). Training days 2026-11-19 to 2026-12-07, test days 2026-12-08 to 2026-12-20; history half-life 180 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 2321 | 0.000 | did_not_help_on_test_days |
| venue | 2320 | 0.000 | did_not_help_on_test_days |
| form | 2321 | 0.000 | did_not_help_on_test_days |
| elo | 2321 | 0.000 | did_not_help_on_test_days |
| h2h | 1943 | 0.032 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 328 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 616 | 0.000 | too_few_training_games |
| common | 2266 | 0.000 | kept |
| similar | 1915 | 0.057 | kept |
| injuries | 3235 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 9 | 0.000 / 0.000 | too_few_training_games |
| players | 515 | 0.000 / 0.000 | too_few_training_games |
| rest | 2433 | 0.000 / 0.000 | did_not_help_on_test_days |
| draw | 3562 | 0.069 | kept |
| temperature | 3562 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00068 (95% range -0.00129 to 0.0026, 1520 games); big games only: -0.00033 (-0.00775 to 0.00727, 144 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9713 | 0.93314 | 0.20239 |
| v51 | 2.9706 | 0.93313 | 0.20235 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 1 | 8.0% | 100.0% |
| 8%-10% | 98 | 9.5% | 11.2% |
| 10%-12% | 375 | 11.1% | 9.9% |
| 12%-14% | 783 | 13.1% | 11.9% |
| 14%-17% | 253 | 14.7% | 17.8% |
| 17%-100% | 10 | 18.0% | 20.0% |

## 4. Walk-forward (fit on all earlier days, score the next day)

13 days: mean daily gain 0.00029 (95% range -0.00187 to 0.00236); better than the market on 7 of 13 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | -0.0 | -0.00145 to 0.00137 | 1.0 | no |  |
| venue | -0.00107 | -0.00404 to 0.00191 | 1.0 | no |  |
| form | -0.00034 | -0.00196 to 0.00073 | 1.0 | no |  |
| elo | -0.00028 | -0.00088 to 0.00031 | 1.0 | no |  |
| h2h | 0.00034 | -0.00024 to 0.00106 | 1.0 | no | 0.0 (-0.0 to 0.0) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (92) | | | |  |
| common | -3e-05 | -0.00027 to 0.00018 | 1.0 | no | -0.0 (-0.0 to 0.0) |
| similar | 0.00033 | -0.00124 to 0.00151 | 1.0 | no | -1e-05 (-0.00135 to 0.00107) |
| injuries | -0.00031 | -0.00216 to 0.00102 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (49) | | | |  |
| rest | -0.00018 | -0.00215 to 0.00193 | 1.0 | no |  |
| draw | 0.00041 | -0.00087 to 0.0019 | 1.0 | no | 0.00032 (-0.00082 to 0.0017) |
| temperature | -0.00108 | -0.00327 to 0.00058 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 144 | -0.00033 | -0.00689 to 0.00719 |
| other leagues | 1376 | 0.00078 | -0.00137 to 0.00273 |

## 6. Does a later lock help? (market odds only, same games)

824 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.19444 | +0.0 |
| 12h before | -3.16748 | +0.02697 |
| 6h before | -3.17031 | +0.02413 |
| 2h before | -3.17073 | +0.02371 |
| 60m before | -3.16762 | +0.02683 |
| 40m before | -3.16709 | +0.02735 |

One double a day, big games (official rule), test days (11): V51 five won 0 (ten 1), market alone five 0 (ten 0); expected five wins by the model 0.779.
One double a day, every league, test days (13): V51 five won 0 (ten 1), market alone five 0 (ten 3); expected five wins by the model 1.503.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 820 | 89 | 93 (market alone 90) |
| Exact score, game in its seven most likely scores | 820 | | 472 |
| Exact five, the very same pairs | 61 | 2 | 3 |
| Exact ten, the very same pairs | 61 | 3 | 7 |
| Its own big-game double each day, five | 25 | | 1 (model expected 1.77) |
| Its own big-game double each day, ten | 25 | | 5 |
| Its own one-game seven scores each day | 28 | | 13 (model expected 17.97) |

