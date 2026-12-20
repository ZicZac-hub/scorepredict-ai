# V51 full-evidence research (generated)

Written 2026-12-20T13:21:41.265007+00:00. Settled games looked at: 3562 (301 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 15 | 1 | 7% | 1%-30% | 1.7 |  |
| Official daily pair (V48, big games from 11 Dec) | 13 | 0 | 0% | 0%-23% | 1.12 |  |
| V49 challenger | 12 | 0 | 0% | 0%-24% | 1.26 |  |
| V50 big-game double | 9 | 0 | 0% | 0%-30% | 0.63 |  |
| V50 strong-team double | 10 | 1 | 10% | 2%-40% | 0.81 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 7 | 0 | 0% | 0%-35% | 0.51 |  |
| V8 (original) | 28 | 1 | 4% | 1%-18% |  | matched pairs |
| V25 | 28 | 2 | 7% | 2%-23% |  | matched pairs |
| V45 daily selection | 6 | 1 | 17% | 3%-56% |  |  |
| V47 Exact70 (many lines, a different bet) | 14 | 8 | 57% | 33%-79% | 9.82 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 3531 (big games 301). Training days 2026-11-19 to 2026-12-07, test days 2026-12-08 to 2026-12-20; history half-life 180 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 2290 | 0.000 | did_not_help_on_test_days |
| venue | 2289 | 0.000 | did_not_help_on_test_days |
| form | 2290 | 0.000 | did_not_help_on_test_days |
| elo | 2290 | 0.000 | did_not_help_on_test_days |
| h2h | 1922 | 0.022 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 319 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 607 | 0.000 | too_few_training_games |
| common | 2235 | 0.000 | kept |
| similar | 1887 | 0.060 | kept |
| injuries | 3226 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 9 | 0.000 / 0.000 | too_few_training_games |
| players | 510 | 0.000 / 0.000 | too_few_training_games |
| rest | 2402 | 0.000 / 0.000 | did_not_help_on_test_days |
| draw | 3531 | 0.072 | kept |
| temperature | 3531 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00075 (95% range -0.00123 to 0.00279, 1489 games); big games only: -0.00028 (-0.0076 to 0.00755, 143 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9737 | 0.93312 | 0.20238 |
| v51 | 2.9729 | 0.93311 | 0.20234 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 1 | 8.0% | 100.0% |
| 8%-10% | 95 | 9.5% | 10.5% |
| 10%-12% | 367 | 11.1% | 10.1% |
| 12%-14% | 767 | 13.1% | 12.1% |
| 14%-17% | 249 | 14.7% | 17.7% |
| 17%-100% | 10 | 18.0% | 20.0% |

## 4. Walk-forward (fit on all earlier days, score the next day)

13 days: mean daily gain 0.00028 (95% range -0.00188 to 0.00234); better than the market on 7 of 13 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | -3e-05 | -0.00147 to 0.00137 | 1.0 | no |  |
| venue | -0.00111 | -0.00407 to 0.00193 | 1.0 | no |  |
| form | -0.00041 | -0.00201 to 0.00067 | 1.0 | no |  |
| elo | -0.00033 | -0.00088 to 0.00028 | 1.0 | no |  |
| h2h | 0.00027 | -0.00039 to 0.00105 | 1.0 | no | 0.0 (-0.0 to 0.0) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (92) | | | |  |
| common | -4e-05 | -0.00027 to 0.00017 | 1.0 | no | -0.0 (-0.0 to 0.0) |
| similar | 0.0003 | -0.00125 to 0.00149 | 1.0 | no | 3e-05 (-0.00135 to 0.00122) |
| injuries | -0.0003 | -0.00217 to 0.00105 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (49) | | | |  |
| rest | -9e-05 | -0.00215 to 0.00228 | 1.0 | no |  |
| draw | 0.00052 | -0.00079 to 0.00199 | 1.0 | no | 0.00043 (-0.00079 to 0.00177) |
| temperature | -0.00117 | -0.00336 to 0.00052 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 143 | -0.00028 | -0.00731 to 0.00755 |
| other leagues | 1346 | 0.00086 | -0.00114 to 0.00293 |

## 6. Does a later lock help? (market odds only, same games)

812 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.20054 | +0.0 |
| 12h before | -3.1732 | +0.02735 |
| 6h before | -3.17566 | +0.02488 |
| 2h before | -3.17597 | +0.02457 |
| 60m before | -3.1728 | +0.02774 |
| 40m before | -3.17227 | +0.02827 |

One double a day, big games (official rule), test days (11): V51 five won 0 (ten 1), market alone five 0 (ten 0); expected five wins by the model 0.779.
One double a day, every league, test days (13): V51 five won 0 (ten 1), market alone five 0 (ten 3); expected five wins by the model 1.503.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 812 | 88 | 93 (market alone 90) |
| Exact score, game in its seven most likely scores | 812 | | 466 |
| Exact five, the very same pairs | 61 | 2 | 3 |
| Exact ten, the very same pairs | 61 | 3 | 7 |
| Its own big-game double each day, five | 25 | | 1 (model expected 1.77) |
| Its own big-game double each day, ten | 25 | | 5 |
| Its own one-game seven scores each day | 28 | | 13 (model expected 17.97) |

