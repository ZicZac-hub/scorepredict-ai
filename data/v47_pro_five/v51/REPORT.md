# V51 full-evidence research (generated)

Written 2026-12-16T23:52:46.587122+00:00. Settled games looked at: 3401 (263 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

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

Games with at least one extra source: 2679 (big games 263). Training days 2026-11-19 to 2026-12-04, test days 2026-12-05 to 2026-12-16; history half-life 365 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 1955 | 0.000 | kept |
| venue | 1951 | 0.096 | kept |
| form | 1955 | 0.000 | did_not_help_on_test_days |
| elo | 1955 | 0.000 | kept |
| h2h | 1645 | 0.029 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 163 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 537 | 0.000 | too_few_training_games |
| common | 1925 | 0.000 | kept |
| similar | 1594 | 0.000 | did_not_help_on_test_days |
| injuries | 2015 | 0.000 / 0.000 | too_few_training_games |
| lineups | 0 | 0.000 / 0.000 | too_few_training_games |
| players | 409 | 0.000 / 0.000 | too_few_training_games |
| rest | 2011 | -0.040 / 0.094 | kept |
| draw | 2679 | 0.000 | did_not_help_on_test_days |
| temperature | 2679 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00233 (95% range 7e-05 to 0.00478, 2026 games); big games only: 0.00688 (-0.01016 to 0.02414, 149 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9248 | 0.92859 | 0.19809 |
| v51 | 2.9225 | 0.92851 | 0.19802 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 2 | 7.6% | 0.0% |
| 8%-10% | 132 | 9.4% | 9.8% |
| 10%-12% | 631 | 11.1% | 9.7% |
| 12%-14% | 1065 | 13.0% | 15.3% |
| 14%-17% | 177 | 15.0% | 15.2% |
| 17%-100% | 19 | 18.1% | 10.5% |

## 4. Walk-forward (fit on all earlier days, score the next day)

12 days: mean daily gain 0.00232 (95% range -0.00222 to 0.00636); better than the market on 10 of 12 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 6e-05 | -0.0 to 0.00013 | 0.196 | no | 0.0001 (-0.0004 to 0.0004) |
| venue | 0.00102 | 1e-05 to 0.00198 | 0.196 | no | 0.001 (2e-05 to 0.00183) |
| form | 0.00041 | -0.0002 to 0.00081 | 0.42 | no |  |
| elo | 0.0 | 0.0 to 0.0 | 1.0 | no | 9e-05 (-0.00035 to 0.00035) |
| h2h | 0.0 | 0.0 to 0.0 | 1.0 | no | -1e-05 (-0.00038 to 0.00028) |
| xg | too few training games (13) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (121) | | | |  |
| common | 0.0 | 0.0 to 0.0 | 1.0 | no | 0.0001 (-0.00024 to 0.0003) |
| similar | 0.0004 | 1e-05 to 0.00081 | 0.189 | no |  |
| injuries | too few training games (114) | | | |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (18) | | | |  |
| rest | 0.00132 | 0.00035 to 0.00291 | 0.035 | yes | 0.00117 (0.00039 to 0.00247) |
| draw | -0.00302 | -0.00467 to -0.00071 | 1.0 | no |  |
| temperature | 0.00025 | -0.00042 to 0.00067 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 149 | 0.00688 | -0.01075 to 0.02206 |
| other leagues | 1877 | 0.00197 | -0.00034 to 0.00415 |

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

One double a day, big games (official rule), test days (11): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.798.
One double a day, every league, test days (12): V51 five won 1 (ten 3), market alone five 1 (ten 3); expected five wins by the model 1.415.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 498 | 57 | 57 (market alone 57) |
| Exact score, game in its seven most likely scores | 498 | | 291 |
| Exact five, the very same pairs | 44 | 2 | 4 |
| Exact ten, the very same pairs | 44 | 3 | 4 |
| Its own big-game double each day, five | 22 | | 1 (model expected 1.56) |
| Its own big-game double each day, ten | 22 | | 3 |
| Its own one-game seven scores each day | 25 | | 14 (model expected 16.13) |

