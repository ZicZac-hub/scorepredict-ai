# V51 full-evidence research (generated)

Written 2026-12-31T07:58:54.779725+00:00. Settled games looked at: 4557 (333 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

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
| V8 (original) | 32 | 1 | 3% | 1%-16% |  | matched pairs |
| V25 | 32 | 2 | 6% | 2%-20% |  | matched pairs |
| V45 daily selection | 8 | 1 | 12% | 2%-47% |  |  |
| V47 Exact70 (many lines, a different bet) | 23 | 14 | 61% | 41%-78% | 16.14 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 3350 (big games 333). Training days 2026-11-19 to 2026-12-13, test days 2026-12-14 to 2026-12-30; history half-life 180 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 3245 | 0.006 | kept |
| venue | 3242 | 0.074 | kept |
| form | 3245 | 0.000 | did_not_help_on_test_days |
| elo | 3245 | 0.000 | did_not_help_on_test_days |
| h2h | 2682 | 0.014 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 800 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 844 | 0.000 | kept |
| common | 3190 | 0.000 | did_not_help_on_test_days |
| similar | 2681 | 0.000 | kept |
| injuries | 622 | 0.034 / -0.068 | kept |
| lineups | 10 | 0.000 / 0.000 | too_few_training_games |
| players | 868 | 0.000 / 0.000 | did_not_help_on_test_days |
| rest | 3252 | 0.000 / 0.000 | did_not_help_on_test_days |
| draw | 3350 | 0.000 | did_not_help_on_test_days |
| temperature | 3350 | -0.020 | kept |

Test-day gain in log probability of the real score over the market alone: 0.00048 (95% range -0.00136 to 0.00228, 1734 games); big games only: -0.01357 (-0.02767 to -0.00042, 92 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9349 | 0.92941 | 0.20515 |
| v51 | 2.9344 | 0.9295 | 0.20513 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 2 | 7.8% | 0.0% |
| 8%-10% | 127 | 9.5% | 11.0% |
| 10%-12% | 511 | 11.1% | 8.4% |
| 12%-14% | 735 | 13.0% | 12.7% |
| 14%-17% | 273 | 15.0% | 19.4% |
| 17%-100% | 86 | 18.1% | 17.4% |

## 4. Walk-forward (fit on all earlier days, score the next day)

17 days: mean daily gain 0.00029 (95% range -0.00249 to 0.003); better than the market on 9 of 17 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00035 | -0.00044 to 0.00116 | 1.0 | no | 9e-05 (-0.00011 to 0.00029) |
| venue | 0.00035 | -0.00113 to 0.00199 | 1.0 | no | 0.00016 (-0.001 to 0.00146) |
| form | 2e-05 | -0.00059 to 0.00059 | 1.0 | no |  |
| elo | 0.0 | 0.0 to 0.0 | 1.0 | no |  |
| h2h | 0.00029 | -0.00043 to 0.0011 | 1.0 | no | 0.00013 (-0.00015 to 0.00042) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (79) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | 0.0 | 0.0 to 0.0 | 1.0 | no | 0.0001 (-9e-05 to 0.00026) |
| common | 0.00015 | -0.00022 to 0.00056 | 1.0 | no |  |
| similar | 0.00014 | -0.00103 to 0.00124 | 1.0 | no | 0.00026 (-0.00024 to 0.00067) |
| injuries | 6e-05 | -0.00125 to 0.00091 | 1.0 | no | 0.00024 (-0.00094 to 0.00102) |
| lineups | too few training games (0) | | | |  |
| players | 0.00016 | -8e-05 to 0.00041 | 1.0 | no |  |
| rest | 0.00039 | -5e-05 to 0.00072 | 0.5135 | no |  |
| draw | -0.00054 | -0.00201 to 0.00091 | 1.0 | no |  |
| temperature | -0.00025 | -0.00078 to 0.00022 | 1.0 | no | 1e-05 (-0.00031 to 0.0003) |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 92 | -0.01357 | -0.02815 to 0.00023 |
| league 41 | 40 | 0.00476 | -0.00958 to 0.01866 |
| other leagues | 1642 | 0.00127 | -0.00062 to 0.00314 |

## 6. Does a later lock help? (market odds only, same games)

1243 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.12069 | +0.0 |
| 12h before | -3.10245 | +0.01824 |
| 6h before | -3.12004 | +0.00065 |
| 2h before | -3.12019 | +0.0005 |
| 60m before | -3.11753 | +0.00316 |
| 40m before | -3.11718 | +0.00351 |

One double a day, big games (official rule), test days (10): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.724.
One double a day, every league, test days (17): V51 five won 0 (ten 3), market alone five 0 (ten 1); expected five wins by the model 2.393.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 1274 | 150 | 151 (market alone 149) |
| Exact score, game in its seven most likely scores | 1274 | | 753 |
| Exact five, the very same pairs | 98 | 6 | 6 |
| Exact ten, the very same pairs | 98 | 8 | 11 |
| Its own big-game double each day, five | 30 | | 2 (model expected 2.18) |
| Its own big-game double each day, ten | 30 | | 4 |
| Its own one-game seven scores each day | 34 | | 18 (model expected 22.12) |

