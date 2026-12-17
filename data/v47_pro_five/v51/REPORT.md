# V51 full-evidence research (generated)

Written 2026-12-17T00:58:03.943741+00:00. Settled games looked at: 3401 (263 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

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
| V8 (original) | 27 | 1 | 4% | 1%-18% |  | matched pairs |
| V25 | 27 | 2 | 7% | 2%-23% |  | matched pairs |
| V45 daily selection | 5 | 1 | 20% | 4%-62% |  |  |
| V47 Exact70 (many lines, a different bet) | 11 | 6 | 55% | 28%-79% | 7.72 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 2921 (big games 263). Training days 2026-11-19 to 2026-12-04, test days 2026-12-05 to 2026-12-16; history half-life 365 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 1955 | 0.000 | kept |
| venue | 1951 | 0.099 | kept |
| form | 1955 | 0.000 | did_not_help_on_test_days |
| elo | 1955 | 0.000 | kept |
| h2h | 1645 | 0.009 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 162 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 541 | 0.000 | too_few_training_games |
| common | 1925 | 0.000 | kept |
| similar | 1594 | 0.000 | did_not_help_on_test_days |
| injuries | 2422 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 0 | 0.000 / 0.000 | too_few_training_games |
| players | 425 | 0.000 / 0.000 | too_few_training_games |
| rest | 2018 | -0.044 / 0.078 | kept |
| draw | 2921 | 0.000 | did_not_help_on_test_days |
| temperature | 2921 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00189 (95% range 0.0001 to 0.00382, 2210 games); big games only: 0.00637 (-0.00813 to 0.02106, 149 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9292 | 0.92907 | 0.19867 |
| v51 | 2.9273 | 0.92901 | 0.19861 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 2 | 7.6% | 0.0% |
| 8%-10% | 144 | 9.4% | 10.4% |
| 10%-12% | 687 | 11.1% | 9.3% |
| 12%-14% | 1157 | 13.0% | 14.9% |
| 14%-17% | 201 | 15.0% | 15.4% |
| 17%-100% | 19 | 18.1% | 10.5% |

## 4. Walk-forward (fit on all earlier days, score the next day)

12 days: mean daily gain 0.00139 (95% range -0.00332 to 0.00558); better than the market on 8 of 12 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 5e-05 | -0.0 to 0.0001 | 0.24 | no | 7e-05 (-4e-05 to 0.00016) |
| venue | 0.00094 | 2e-05 to 0.00166 | 0.24 | no | 0.00081 (-3e-05 to 0.00145) |
| form | 0.00039 | -0.00017 to 0.00068 | 0.4655 | no |  |
| elo | 0.0 | 0.0 to 0.0 | 1.0 | no | 4e-05 (-0.00017 to 0.00015) |
| h2h | 0.0 | 0.0 to 0.0 | 1.0 | no | 0.00013 (-0.00027 to 0.00037) |
| xg | too few training games (13) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (123) | | | |  |
| common | 0.0 | 0.0 to 0.0 | 1.0 | no | -0.00012 (-0.00046 to 0.00021) |
| similar | 0.00037 | 1e-05 to 0.00065 | 0.2255 | no |  |
| injuries | -0.00116 | -0.00445 to 0.00103 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (19) | | | |  |
| rest | 0.00099 | -0.00014 to 0.00241 | 0.312 | no | 0.00083 (-0.00024 to 0.00216) |
| draw | -0.00255 | -0.00384 to -0.001 | 1.0 | no |  |
| temperature | 0.00022 | -0.00146 to 0.00141 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 149 | 0.00637 | -0.00833 to 0.01916 |
| other leagues | 2061 | 0.00157 | -3e-05 to 0.00326 |

## 6. Does a later lock help? (market odds only, same games)

540 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.1265 | +0.0 |
| 12h before | -3.12584 | +0.00066 |
| 6h before | -3.13065 | -0.00415 |
| 2h before | -3.13085 | -0.00435 |
| 60m before | -3.13111 | -0.00461 |
| 40m before | -3.13038 | -0.00388 |

One double a day, big games (official rule), test days (11): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.798.
One double a day, every league, test days (12): V51 five won 1 (ten 3), market alone five 1 (ten 3); expected five wins by the model 1.414.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 498 | 57 | 57 (market alone 57) |
| Exact score, game in its seven most likely scores | 498 | | 290 |
| Exact five, the very same pairs | 44 | 2 | 4 |
| Exact ten, the very same pairs | 44 | 3 | 4 |
| Its own big-game double each day, five | 22 | | 1 (model expected 1.56) |
| Its own big-game double each day, ten | 22 | | 3 |
| Its own one-game seven scores each day | 25 | | 13 (model expected 16.11) |

