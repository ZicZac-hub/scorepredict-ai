# V51 full-evidence research (generated)

Written 2026-12-31T20:34:14.642019+00:00. Settled games looked at: 4613 (340 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 25 | 3 | 12% | 4%-30% | 3.05 |  |
| Official daily pair (V48, big games from 11 Dec) | 23 | 1 | 4% | 1%-21% | 2.04 |  |
| V49 challenger | 21 | 1 | 5% | 1%-23% | 2.4 |  |
| V50 big-game double | 15 | 0 | 0% | 0%-20% | 1.03 |  |
| V50 strong-team double | 19 | 1 | 5% | 1%-25% | 1.64 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 13 | 0 | 0% | 0%-23% | 0.92 |  |
| V8 (original) | 36 | 1 | 3% | 0%-14% |  | matched pairs |
| V25 | 36 | 2 | 6% | 2%-18% |  | matched pairs |
| V45 daily selection | 8 | 1 | 12% | 2%-47% |  |  |
| V47 Exact70 (many lines, a different bet) | 23 | 14 | 61% | 41%-78% | 16.14 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 3405 (big games 340). Training days 2026-11-19 to 2026-12-13, test days 2026-12-14 to 2026-12-31; history half-life 180 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 3300 | 0.023 | kept |
| venue | 3297 | 0.000 | did_not_help_on_test_days |
| form | 3300 | 0.000 | did_not_help_on_test_days |
| elo | 3300 | 0.001 | kept |
| h2h | 2732 | 0.065 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 843 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 862 | 0.000 | did_not_help_on_test_days |
| common | 3245 | 0.014 | kept |
| similar | 2720 | 0.000 | did_not_help_on_test_days |
| injuries | 630 | 0.075 / -0.101 | kept |
| lineups | 10 | 0.000 / 0.000 | too_few_training_games |
| players | 892 | -0.193 / 0.264 | kept |
| rest | 3307 | -0.095 / 0.020 | kept |
| draw | 3405 | 0.000 | did_not_help_on_test_days |
| temperature | 3405 | -0.015 | kept |

Test-day gain in log probability of the real score over the market alone: 0.00096 (95% range -8e-05 to 0.00205, 1789 games); big games only: 0.00291 (-0.00737 to 0.01265, 99 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9267 | 0.92866 | 0.20367 |
| v51 | 2.9257 | 0.92865 | 0.20365 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 4 | 7.8% | 0.0% |
| 8%-10% | 114 | 9.5% | 12.3% |
| 10%-12% | 532 | 11.1% | 7.9% |
| 12%-14% | 749 | 13.0% | 13.4% |
| 14%-17% | 304 | 15.0% | 20.4% |
| 17%-100% | 86 | 18.0% | 15.1% |

## 4. Walk-forward (fit on all earlier days, score the next day)

18 days: mean daily gain -5e-05 (95% range -0.00209 to 0.00195); better than the market on 11 of 18 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00029 | -0.00052 to 0.00108 | 1.0 | no | 0.00017 (-0.00023 to 0.00052) |
| venue | 0.00012 | -0.00136 to 0.00176 | 1.0 | no |  |
| form | -2e-05 | -0.00062 to 0.00056 | 1.0 | no |  |
| elo | 0.0 | 0.0 to 0.0 | 1.0 | no | 1e-05 (-0.00014 to 0.00016) |
| h2h | 0.00026 | -0.00037 to 0.00103 | 1.0 | no | 0.00046 (-0.0001 to 0.00095) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (79) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | 0.0 | 0.0 to 0.0 | 1.0 | no |  |
| common | 0.00014 | -0.00022 to 0.00056 | 1.0 | no | 6e-05 (-0.00015 to 0.00025) |
| similar | 3e-05 | -0.00113 to 0.00113 | 1.0 | no |  |
| injuries | 2e-05 | -0.00124 to 0.00087 | 1.0 | no | 0.00036 (-0.00071 to 0.00107) |
| lineups | too few training games (0) | | | |  |
| players | 6e-05 | -0.00029 to 0.00036 | 1.0 | no | 0.00069 (-0.0002 to 0.00143) |
| rest | 0.00039 | -2e-05 to 0.00072 | 0.3835 | no | 0.00053 (0.0 to 0.00097) |
| draw | -0.00024 | -0.0017 to 0.00156 | 1.0 | no |  |
| temperature | -0.00019 | -0.00068 to 0.00031 | 1.0 | no | 0.0001 (-0.00028 to 0.00041) |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 99 | 0.00291 | -0.00737 to 0.01206 |
| league 41 | 40 | 0.0034 | -0.01196 to 0.01726 |
| other leagues | 1690 | 0.00084 | -0.0001 to 0.00175 |

## 6. Does a later lock help? (market odds only, same games)

1273 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.11162 | +0.0 |
| 12h before | -3.09391 | +0.01771 |
| 6h before | -3.11085 | +0.00077 |
| 2h before | -3.11062 | +0.001 |
| 60m before | -3.10818 | +0.00344 |
| 40m before | -3.10784 | +0.00377 |

One double a day, big games (official rule), test days (11): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.814.
One double a day, every league, test days (18): V51 five won 0 (ten 2), market alone five 0 (ten 1); expected five wins by the model 2.499.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 1300 | 154 | 155 (market alone 153) |
| Exact score, game in its seven most likely scores | 1300 | | 771 |
| Exact five, the very same pairs | 103 | 6 | 6 |
| Exact ten, the very same pairs | 103 | 8 | 10 |
| Its own big-game double each day, five | 31 | | 2 (model expected 2.29) |
| Its own big-game double each day, ten | 31 | | 3 |
| Its own one-game seven scores each day | 35 | | 17 (model expected 22.9) |

