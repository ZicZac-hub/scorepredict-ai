# V51 full-evidence research (generated)

Written 2026-12-28T20:43:22.423895+00:00. Settled games looked at: 4376 (330 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 23 | 3 | 13% | 5%-32% | 2.78 |  |
| Official daily pair (V48, big games from 11 Dec) | 21 | 1 | 5% | 1%-23% | 1.89 |  |
| V49 challenger | 19 | 1 | 5% | 1%-25% | 2.14 |  |
| V50 big-game double | 13 | 0 | 0% | 0%-23% | 0.89 |  |
| V50 strong-team double | 16 | 1 | 6% | 1%-28% | 1.31 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 11 | 0 | 0% | 0%-26% | 0.77 |  |
| V8 (original) | 31 | 1 | 3% | 1%-16% |  | matched pairs |
| V25 | 31 | 2 | 6% | 2%-21% |  | matched pairs |
| V45 daily selection | 7 | 1 | 14% | 3%-51% |  |  |
| V47 Exact70 (many lines, a different bet) | 21 | 14 | 67% | 45%-83% | 14.74 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 3173 (big games 330). Training days 2026-11-19 to 2026-12-12, test days 2026-12-13 to 2026-12-28; history half-life 180 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 3070 | 0.043 | kept |
| venue | 3067 | 0.041 | kept |
| form | 3070 | 0.000 | kept |
| elo | 3070 | 0.000 | kept |
| h2h | 2530 | 0.000 | did_not_help_on_test_days |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 695 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 786 | 0.000 | did_not_help_on_test_days |
| common | 3015 | 0.000 | did_not_help_on_test_days |
| similar | 2529 | 0.000 | did_not_help_on_test_days |
| injuries | 593 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 10 | 0.000 / 0.000 | too_few_training_games |
| players | 801 | 0.000 / 0.000 | too_few_training_games |
| rest | 3076 | 0.000 / 0.000 | did_not_help_on_test_days |
| draw | 3173 | 0.000 | did_not_help_on_test_days |
| temperature | 3173 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.0004 (95% range -0.00117 to 0.00183, 1864 games); big games only: -0.00471 (-0.01174 to 0.00197, 111 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9246 | 0.92913 | 0.20274 |
| v51 | 2.9242 | 0.9292 | 0.20274 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 2 | 7.8% | 0.0% |
| 8%-10% | 128 | 9.5% | 11.7% |
| 10%-12% | 584 | 11.1% | 9.2% |
| 12%-14% | 779 | 13.0% | 11.8% |
| 14%-17% | 293 | 14.9% | 18.4% |
| 17%-100% | 78 | 18.1% | 17.9% |

## 4. Walk-forward (fit on all earlier days, score the next day)

16 days: mean daily gain 0.001 (95% range -0.00116 to 0.00333); better than the market on 8 of 16 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00033 | -0.00049 to 0.00125 | 1.0 | no | 7e-05 (-0.00027 to 0.00034) |
| venue | 0.00033 | -0.00107 to 0.00221 | 1.0 | no | 7e-05 (-0.0008 to 0.00113) |
| form | 0.00013 | -0.00028 to 0.00053 | 1.0 | no | 7e-05 (-0.00027 to 0.00034) |
| elo | -6e-05 | -0.00034 to 0.00025 | 1.0 | no | 7e-05 (-0.00027 to 0.00033) |
| h2h | 0.00031 | -0.00033 to 0.00108 | 1.0 | no |  |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (25) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | 0.0 | 0.0 to 0.0 | 1.0 | no |  |
| common | 5e-05 | -0.00033 to 0.00053 | 1.0 | no |  |
| similar | 0.00016 | -0.00099 to 0.00118 | 1.0 | no |  |
| injuries | 0.00022 | -0.00057 to 0.0007 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (124) | | | |  |
| rest | 0.00021 | -0.00077 to 0.00106 | 1.0 | no |  |
| draw | -0.00037 | -0.00186 to 0.00115 | 1.0 | no |  |
| temperature | 0.0 | -5e-05 to 7e-05 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 111 | -0.00471 | -0.01222 to 0.00165 |
| other leagues | 1753 | 0.00072 | -0.00081 to 0.00211 |

## 6. Does a later lock help? (market odds only, same games)

1158 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.11441 | +0.0 |
| 12h before | -3.09505 | +0.01936 |
| 6h before | -3.11366 | +0.00076 |
| 2h before | -3.11406 | +0.00035 |
| 60m before | -3.11117 | +0.00325 |
| 40m before | -3.1108 | +0.00362 |

One double a day, big games (official rule), test days (10): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.71.
One double a day, every league, test days (16): V51 five won 0 (ten 2), market alone five 0 (ten 0); expected five wins by the model 2.232.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 1145 | 129 | 128 (market alone 128) |
| Exact score, game in its seven most likely scores | 1145 | | 674 |
| Exact five, the very same pairs | 89 | 5 | 6 |
| Exact ten, the very same pairs | 89 | 6 | 8 |
| Its own big-game double each day, five | 29 | | 1 (model expected 2.09) |
| Its own big-game double each day, ten | 29 | | 4 |
| Its own one-game seven scores each day | 33 | | 17 (model expected 21.38) |

