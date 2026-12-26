# V51 full-evidence research (generated)

Written 2026-12-26T22:48:56.828735+00:00. Settled games looked at: 4101 (321 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 21 | 2 | 10% | 3%-29% | 2.52 |  |
| Official daily pair (V48, big games from 11 Dec) | 19 | 1 | 5% | 1%-25% | 1.72 |  |
| V49 challenger | 17 | 1 | 6% | 1%-27% | 1.87 |  |
| V50 big-game double | 12 | 0 | 0% | 0%-24% | 0.83 |  |
| V50 strong-team double | 15 | 1 | 7% | 1%-30% | 1.16 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 10 | 0 | 0% | 0%-28% | 0.72 |  |
| V8 (original) | 31 | 1 | 3% | 1%-16% |  | matched pairs |
| V25 | 31 | 2 | 6% | 2%-21% |  | matched pairs |
| V45 daily selection | 7 | 1 | 14% | 3%-51% |  |  |
| V47 Exact70 (many lines, a different bet) | 19 | 12 | 63% | 41%-81% | 13.33 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 2902 (big games 321). Training days 2026-11-19 to 2026-12-10, test days 2026-12-11 to 2026-12-26; history half-life 365 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 2799 | 0.030 | kept |
| venue | 2797 | 0.000 | did_not_help_on_test_days |
| form | 2799 | 0.000 | kept |
| elo | 2799 | 0.000 | did_not_help_on_test_days |
| h2h | 2297 | 0.026 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 579 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 713 | 0.000 | too_few_training_games |
| common | 2744 | 0.000 | kept |
| similar | 2303 | 0.043 | kept |
| injuries | 559 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 10 | 0.000 / 0.000 | too_few_training_games |
| players | 717 | 0.000 / 0.000 | too_few_training_games |
| rest | 2805 | 0.000 / 0.000 | did_not_help_on_test_days |
| draw | 2902 | 0.000 | did_not_help_on_test_days |
| temperature | 2902 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00043 (95% range -0.00055 to 0.00143, 1760 games); big games only: -0.0055 (-0.01072 to -0.0008, 142 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9328 | 0.92959 | 0.202 |
| v51 | 2.9323 | 0.92962 | 0.20209 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 4 | 7.8% | 0.0% |
| 8%-10% | 115 | 9.5% | 10.4% |
| 10%-12% | 535 | 11.1% | 7.8% |
| 12%-14% | 774 | 13.0% | 13.2% |
| 14%-17% | 275 | 14.9% | 16.4% |
| 17%-100% | 57 | 18.1% | 19.3% |

## 4. Walk-forward (fit on all earlier days, score the next day)

16 days: mean daily gain 0.00019 (95% range -0.00156 to 0.0021); better than the market on 10 of 16 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00041 | -0.00082 to 0.00145 | 1.0 | no | -9e-05 (-0.00071 to 0.00046) |
| venue | -0.00061 | -0.00339 to 0.00158 | 1.0 | no |  |
| form | 0.00016 | -0.00052 to 0.00069 | 1.0 | no | 2e-05 (-0.00015 to 0.00024) |
| elo | -0.00018 | -0.00086 to 0.00044 | 1.0 | no |  |
| h2h | 0.00037 | -0.00019 to 0.00107 | 1.0 | no | 2e-05 (-0.00013 to 0.00021) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (119) | | | |  |
| common | 0.00015 | -0.00024 to 0.00059 | 1.0 | no | 3e-05 (-0.00012 to 0.00023) |
| similar | 0.00048 | -0.00025 to 0.00116 | 1.0 | no | 0.0 (-3e-05 to 5e-05) |
| injuries | -0.00029 | -0.00222 to 0.00082 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (62) | | | |  |
| rest | 0.00029 | -0.00138 to 0.0016 | 1.0 | no |  |
| draw | -0.00036 | -0.00191 to 0.00126 | 1.0 | no |  |
| temperature | -3e-05 | -0.00017 to 7e-05 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 142 | -0.0055 | -0.01066 to -0.00086 |
| other leagues | 1618 | 0.00095 | -0.0001 to 0.00198 |

## 6. Does a later lock help? (market odds only, same games)

1009 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.15156 | +0.0 |
| 12h before | -3.12909 | +0.02247 |
| 6h before | -3.15095 | +0.00062 |
| 2h before | -3.15147 | +0.0001 |
| 60m before | -3.1485 | +0.00306 |
| 40m before | -3.14808 | +0.00349 |

One double a day, big games (official rule), test days (10): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.715.
One double a day, every league, test days (16): V51 five won 0 (ten 1), market alone five 0 (ten 1); expected five wins by the model 2.19.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 960 | 104 | 105 (market alone 104) |
| Exact score, game in its seven most likely scores | 960 | | 568 |
| Exact five, the very same pairs | 81 | 5 | 6 |
| Exact ten, the very same pairs | 81 | 6 | 8 |
| Its own big-game double each day, five | 27 | | 1 (model expected 1.95) |
| Its own big-game double each day, ten | 27 | | 4 |
| Its own one-game seven scores each day | 31 | | 16 (model expected 20.04) |

