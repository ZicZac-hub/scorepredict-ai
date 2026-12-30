# V51 full-evidence research (generated)

Written 2026-12-30T20:16:59.311106+00:00. Settled games looked at: 4556 (333 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 24 | 3 | 12% | 4%-31% | 2.94 |  |
| Official daily pair (V48, big games from 11 Dec) | 22 | 1 | 4% | 1%-22% | 1.97 |  |
| V49 challenger | 20 | 1 | 5% | 1%-24% | 2.28 |  |
| V50 big-game double | 14 | 0 | 0% | 0%-22% | 0.96 |  |
| V50 strong-team double | 18 | 1 | 6% | 1%-26% | 1.53 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 12 | 0 | 0% | 0%-24% | 0.85 |  |
| V8 (original) | 35 | 1 | 3% | 1%-15% |  | matched pairs |
| V25 | 35 | 2 | 6% | 2%-19% |  | matched pairs |
| V45 daily selection | 7 | 1 | 14% | 3%-51% |  |  |
| V47 Exact70 (many lines, a different bet) | 23 | 14 | 61% | 41%-78% | 16.14 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 3350 (big games 333). Training days 2026-11-19 to 2026-12-13, test days 2026-12-14 to 2026-12-30; history half-life 90 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 3245 | 0.005 | kept |
| venue | 3242 | 0.000 | did_not_help_on_test_days |
| form | 3245 | 0.000 | did_not_help_on_test_days |
| elo | 3245 | 0.000 | did_not_help_on_test_days |
| h2h | 2682 | 0.062 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 800 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 844 | 0.000 | did_not_help_on_test_days |
| common | 3190 | 0.003 | kept |
| similar | 2681 | 0.000 | did_not_help_on_test_days |
| injuries | 622 | 0.079 / -0.097 | kept |
| lineups | 10 | 0.000 / 0.000 | too_few_training_games |
| players | 868 | -0.359 / 0.225 | kept |
| rest | 3252 | -0.108 / 0.014 | kept |
| draw | 3350 | 0.000 | did_not_help_on_test_days |
| temperature | 3350 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00101 (95% range -4e-05 to 0.00211, 1734 games); big games only: 0.00407 (-0.0069 to 0.015, 92 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9349 | 0.92941 | 0.20515 |
| v51 | 2.9339 | 0.92938 | 0.20512 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 3 | 7.7% | 0.0% |
| 8%-10% | 113 | 9.5% | 12.4% |
| 10%-12% | 529 | 11.1% | 8.1% |
| 12%-14% | 726 | 13.0% | 13.0% |
| 14%-17% | 278 | 15.0% | 20.5% |
| 17%-100% | 85 | 18.0% | 14.1% |

## 4. Walk-forward (fit on all earlier days, score the next day)

17 days: mean daily gain 0.00046 (95% range -0.00149 to 0.00238); better than the market on 10 of 17 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00013 | -0.00058 to 0.00079 | 1.0 | no | -3e-05 (-0.00018 to 8e-05) |
| venue | 0.00012 | -0.00133 to 0.00174 | 1.0 | no |  |
| form | -4e-05 | -0.00057 to 0.00044 | 1.0 | no |  |
| elo | 0.0 | 0.0 to 0.0 | 1.0 | no |  |
| h2h | 0.00027 | -0.00032 to 0.00089 | 1.0 | no | 0.00018 (-0.00019 to 0.00065) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (79) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | 0.0 | 0.0 to 0.0 | 1.0 | no |  |
| common | 8e-05 | -0.00024 to 0.00044 | 1.0 | no | 0.0 (-0.0 to 1e-05) |
| similar | 6e-05 | -0.00104 to 0.00113 | 1.0 | no |  |
| injuries | 6e-05 | -0.00125 to 0.00091 | 1.0 | no | 5e-05 (-0.0009 to 0.00068) |
| lineups | too few training games (0) | | | |  |
| players | 0.00016 | -8e-05 to 0.00041 | 1.0 | no | 0.00032 (-0.00022 to 0.00078) |
| rest | 0.0004 | -4e-05 to 0.00073 | 0.455 | no | 0.00055 (-0.0 to 0.00099) |
| draw | -0.00054 | -0.00201 to 0.00091 | 1.0 | no |  |
| temperature | -0.00025 | -0.00078 to 0.00022 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 92 | 0.00407 | -0.00792 to 0.0144 |
| league 41 | 40 | 0.00289 | -0.01113 to 0.01623 |
| other leagues | 1642 | 0.00084 | -6e-05 to 0.00182 |

## 6. Does a later lock help? (market odds only, same games)

1243 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.12081 | +0.0 |
| 12h before | -3.10255 | +0.01827 |
| 6h before | -3.12018 | +0.00064 |
| 2h before | -3.12032 | +0.0005 |
| 60m before | -3.11772 | +0.0031 |
| 40m before | -3.11737 | +0.00344 |

One double a day, big games (official rule), test days (10): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.731.
One double a day, every league, test days (17): V51 five won 0 (ten 2), market alone five 0 (ten 1); expected five wins by the model 2.367.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 1274 | 150 | 148 (market alone 149) |
| Exact score, game in its seven most likely scores | 1274 | | 753 |
| Exact five, the very same pairs | 98 | 6 | 6 |
| Exact ten, the very same pairs | 98 | 8 | 10 |
| Its own big-game double each day, five | 30 | | 1 (model expected 2.24) |
| Its own big-game double each day, ten | 30 | | 3 |
| Its own one-game seven scores each day | 34 | | 15 (model expected 22.35) |

