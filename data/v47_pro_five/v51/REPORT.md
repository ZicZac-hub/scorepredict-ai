# V51 full-evidence research (generated)

Written 2026-12-17T07:20:15.917562+00:00. Settled games looked at: 3409 (263 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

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

Games with at least one extra source: 2925 (big games 263). Training days 2026-11-19 to 2026-12-04, test days 2026-12-05 to 2026-12-16; history half-life 365 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 1959 | 0.000 | kept |
| venue | 1955 | 0.095 | kept |
| form | 1959 | 0.018 | kept |
| elo | 1959 | 0.000 | did_not_help_on_test_days |
| h2h | 1648 | 0.000 | did_not_help_on_test_days |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 163 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 542 | 0.000 | too_few_training_games |
| common | 1929 | 0.000 | did_not_help_on_test_days |
| similar | 1597 | 0.000 | did_not_help_on_test_days |
| injuries | 2423 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 0 | 0.000 / 0.000 | too_few_training_games |
| players | 425 | 0.000 / 0.000 | too_few_training_games |
| rest | 2022 | -0.011 / 0.095 | kept |
| draw | 2925 | 0.000 | did_not_help_on_test_days |
| temperature | 2925 | 0.026 | kept |

Test-day gain in log probability of the real score over the market alone: 0.00199 (95% range -0.00037 to 0.00445, 2213 games); big games only: -0.0013 (-0.01615 to 0.01273, 149 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9281 | 0.92894 | 0.19845 |
| v51 | 2.9261 | 0.92892 | 0.19837 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 2 | 7.8% | 0.0% |
| 8%-10% | 98 | 9.5% | 11.2% |
| 10%-12% | 590 | 11.2% | 10.0% |
| 12%-14% | 1158 | 13.1% | 14.1% |
| 14%-17% | 335 | 14.8% | 14.6% |
| 17%-100% | 30 | 18.1% | 16.7% |

## 4. Walk-forward (fit on all earlier days, score the next day)

12 days: mean daily gain 0.00015 (95% range -0.00435 to 0.00394); better than the market on 8 of 12 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 6e-05 | 0.0 to 0.00011 | 0.24 | no | 3e-05 (-6e-05 to 0.00011) |
| venue | 0.00094 | 2e-05 to 0.00165 | 0.24 | no | 0.00052 (-7e-05 to 0.00117) |
| form | 0.00039 | -0.00019 to 0.00069 | 0.49 | no | 3e-05 (-5e-05 to 0.00011) |
| elo | 0.0 | 0.0 to 0.0 | 1.0 | no |  |
| h2h | 0.0 | 0.0 to 0.0 | 1.0 | no |  |
| xg | too few training games (13) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (123) | | | |  |
| common | 0.0 | 0.0 to 0.0 | 1.0 | no |  |
| similar | 0.00036 | 1e-05 to 0.00065 | 0.2255 | no |  |
| injuries | -0.00115 | -0.00444 to 0.00103 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (19) | | | |  |
| rest | 0.00096 | -0.00016 to 0.00237 | 0.348 | no | 0.00111 (-5e-05 to 0.00277) |
| draw | -0.0023 | -0.00349 to -0.00087 | 1.0 | no |  |
| temperature | 0.00025 | -0.0015 to 0.00148 | 1.0 | no | 0.00028 (-0.00145 to 0.00144) |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 149 | -0.0013 | -0.01677 to 0.01133 |
| other leagues | 2064 | 0.00223 | 0.00017 to 0.00458 |

## 6. Does a later lock help? (market odds only, same games)

541 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.12463 | +0.0 |
| 12h before | -3.1239 | +0.00073 |
| 6h before | -3.12877 | -0.00414 |
| 2h before | -3.12897 | -0.00434 |
| 60m before | -3.12936 | -0.00472 |
| 40m before | -3.12863 | -0.004 |

One double a day, big games (official rule), test days (11): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.839.
One double a day, every league, test days (12): V51 five won 1 (ten 3), market alone five 1 (ten 3); expected five wins by the model 1.482.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 498 | 57 | 57 (market alone 57) |
| Exact score, game in its seven most likely scores | 498 | | 290 |
| Exact five, the very same pairs | 44 | 2 | 4 |
| Exact ten, the very same pairs | 44 | 3 | 4 |
| Its own big-game double each day, five | 22 | | 1 (model expected 1.57) |
| Its own big-game double each day, ten | 22 | | 4 |
| Its own one-game seven scores each day | 25 | | 14 (model expected 16.09) |

