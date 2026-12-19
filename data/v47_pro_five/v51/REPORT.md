# V51 full-evidence research (generated)

Written 2026-12-19T06:46:54.472659+00:00. Settled games looked at: 3080 (281 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 14 | 1 | 7% | 1%-31% | 1.58 |  |
| Official daily pair (V48, big games from 11 Dec) | 11 | 0 | 0% | 0%-26% | 1.0 |  |
| V49 challenger | 11 | 0 | 0% | 0%-26% | 1.14 |  |
| V50 big-game double | 8 | 0 | 0% | 0%-32% | 0.55 |  |
| V50 strong-team double | 9 | 1 | 11% | 2%-43% | 0.74 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 5 | 0 | 0% | 0%-43% | 0.38 |  |
| V8 (original) | 27 | 1 | 4% | 1%-18% |  | matched pairs |
| V25 | 27 | 2 | 7% | 2%-23% |  | matched pairs |
| V45 daily selection | 6 | 1 | 17% | 3%-56% |  |  |
| V47 Exact70 (many lines, a different bet) | 13 | 7 | 54% | 29%-77% | 9.12 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 2975 (big games 281). Training days 2026-11-19 to 2026-12-06, test days 2026-12-07 to 2026-12-18; history half-life 180 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 1851 | 0.000 | kept |
| venue | 1850 | 0.077 | kept |
| form | 1851 | 0.000 | kept |
| elo | 1851 | 0.000 | did_not_help_on_test_days |
| h2h | 1563 | 0.010 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 208 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 457 | 0.000 | too_few_training_games |
| common | 1796 | 0.000 | did_not_help_on_test_days |
| similar | 1504 | 0.000 | did_not_help_on_test_days |
| injuries | 2877 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 0 | 0.000 / 0.000 | too_few_training_games |
| players | 434 | 0.000 / 0.000 | too_few_training_games |
| rest | 1954 | 0.000 / 0.000 | did_not_help_on_test_days |
| draw | 2975 | 0.074 | kept |
| temperature | 2975 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00106 (95% range -0.00141 to 0.00363, 1304 games); big games only: -0.00197 (-0.0149 to 0.01045, 138 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9426 | 0.92947 | 0.19766 |
| v51 | 2.9415 | 0.92935 | 0.19756 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 8%-10% | 79 | 9.4% | 8.9% |
| 10%-12% | 296 | 11.1% | 10.5% |
| 12%-14% | 675 | 13.1% | 13.3% |
| 14%-17% | 242 | 14.6% | 17.8% |
| 17%-100% | 12 | 18.1% | 16.7% |

## 4. Walk-forward (fit on all earlier days, score the next day)

12 days: mean daily gain -0.00053 (95% range -0.00631 to 0.00421); better than the market on 7 of 12 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00023 | -0.00122 to 0.00161 | 1.0 | no | 3e-05 (-0.00012 to 0.00022) |
| venue | 0.00023 | -0.00327 to 0.00314 | 1.0 | no | 9e-05 (-0.00171 to 0.00171) |
| form | -0.0 | -0.00149 to 0.00095 | 1.0 | no | 5e-05 (-0.00023 to 0.00041) |
| elo | -0.00057 | -0.00158 to 0.00052 | 1.0 | no |  |
| h2h | 0.00045 | -9e-05 to 0.001 | 0.5115 | no | 4e-05 (-0.00019 to 0.00032) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (84) | | | |  |
| common | -4e-05 | -0.00033 to 0.0002 | 1.0 | no |  |
| similar | -0.00012 | -0.00127 to 0.00107 | 1.0 | no |  |
| injuries | -0.00138 | -0.00401 to 0.00112 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (60) | | | |  |
| rest | -0.0003 | -0.00058 to -2e-05 | 1.0 | no |  |
| draw | 0.00087 | -0.00049 to 0.0021 | 1.0 | no | 0.00082 (-0.00027 to 0.00188) |
| temperature | -0.00087 | -0.00292 to 0.00088 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 138 | -0.00197 | -0.01457 to 0.01114 |
| other leagues | 1166 | 0.00142 | -0.00096 to 0.00367 |

## 6. Does a later lock help? (market odds only, same games)

571 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.15048 | +0.0 |
| 12h before | -3.14978 | +0.00069 |
| 6h before | -3.15445 | -0.00398 |
| 2h before | -3.15448 | -0.00401 |
| 60m before | -3.15442 | -0.00394 |
| 40m before | -3.15373 | -0.00325 |

One double a day, big games (official rule), test days (10): V51 five won 0 (ten 1), market alone five 0 (ten 0); expected five wins by the model 0.746.
One double a day, every league, test days (12): V51 five won 0 (ten 1), market alone five 0 (ten 3); expected five wins by the model 1.382.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 543 | 62 | 63 (market alone 62) |
| Exact score, game in its seven most likely scores | 543 | | 314 |
| Exact five, the very same pairs | 51 | 2 | 3 |
| Exact ten, the very same pairs | 51 | 3 | 7 |
| Its own big-game double each day, five | 23 | | 1 (model expected 1.65) |
| Its own big-game double each day, ten | 23 | | 5 |
| Its own one-game seven scores each day | 26 | | 14 (model expected 16.76) |

