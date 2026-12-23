# V51 full-evidence research (generated)

Written 2026-12-23T07:17:27.603443+00:00. Settled games looked at: 3895 (320 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 17 | 1 | 6% | 1%-27% | 1.94 |  |
| Official daily pair (V48, big games from 11 Dec) | 16 | 0 | 0% | 0%-19% | 1.38 |  |
| V49 challenger | 14 | 0 | 0% | 0%-22% | 1.47 |  |
| V50 big-game double | 11 | 0 | 0% | 0%-26% | 0.75 |  |
| V50 strong-team double | 12 | 1 | 8% | 1%-35% | 0.95 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 9 | 0 | 0% | 0%-30% | 0.64 |  |
| V8 (original) | 29 | 1 | 3% | 1%-17% |  | matched pairs |
| V25 | 29 | 2 | 7% | 2%-22% |  | matched pairs |
| V45 daily selection | 6 | 1 | 17% | 3%-56% |  |  |
| V47 Exact70 (many lines, a different bet) | 15 | 9 | 60% | 36%-80% | 10.53 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 2698 (big games 320). Training days 2026-11-19 to 2026-12-08, test days 2026-12-09 to 2026-12-22; history half-life 365 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 2595 | 0.017 | kept |
| venue | 2593 | 0.000 | did_not_help_on_test_days |
| form | 2595 | 0.000 | did_not_help_on_test_days |
| elo | 2595 | 0.000 | did_not_help_on_test_days |
| h2h | 2140 | 0.000 | did_not_help_on_test_days |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 418 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 692 | 0.000 | too_few_training_games |
| common | 2540 | 0.000 | did_not_help_on_test_days |
| similar | 2145 | 0.063 | kept |
| injuries | 554 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 9 | 0.000 / 0.000 | too_few_training_games |
| players | 669 | 0.000 / 0.000 | too_few_training_games |
| rest | 2601 | -0.118 / 0.006 | kept |
| draw | 2698 | 0.077 | kept |
| temperature | 2698 | -0.019 | kept |

Test-day gain in log probability of the real score over the market alone: 0.00094 (95% range -0.00142 to 0.00328, 1634 games); big games only: 0.00197 (-0.00542 to 0.00908, 159 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.953 | 0.93228 | 0.20384 |
| v51 | 2.9521 | 0.93231 | 0.20369 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 1 | 7.7% | 0.0% |
| 8%-10% | 100 | 9.5% | 12.0% |
| 10%-12% | 370 | 11.2% | 9.2% |
| 12%-14% | 677 | 13.0% | 10.8% |
| 14%-17% | 451 | 14.8% | 16.2% |
| 17%-100% | 35 | 18.1% | 8.6% |

## 4. Walk-forward (fit on all earlier days, score the next day)

14 days: mean daily gain -0.00042 (95% range -0.00327 to 0.00214); better than the market on 8 of 14 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00031 | -0.00058 to 0.00111 | 1.0 | no | 0.0 (-0.00031 to 0.00032) |
| venue | 0.0 | -0.00254 to 0.00217 | 1.0 | no |  |
| form | 1e-05 | -0.00088 to 0.00055 | 1.0 | no |  |
| elo | -0.0 | -0.00029 to 0.0003 | 1.0 | no |  |
| h2h | 0.00032 | 0.0 to 0.00079 | 0.275 | no |  |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (93) | | | |  |
| common | 5e-05 | -0.00012 to 0.00021 | 1.0 | no |  |
| similar | 0.00043 | -0.00022 to 0.00094 | 0.955 | no | 6e-05 (-0.00015 to 0.00027) |
| injuries | 2e-05 | -0.0015 to 0.00099 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (48) | | | |  |
| rest | 0.00035 | -0.00118 to 0.00171 | 1.0 | no | 0.00039 (-0.00101 to 0.00167) |
| draw | 0.00014 | -0.00097 to 0.0014 | 1.0 | no | 0.00031 (-0.00063 to 0.00156) |
| temperature | -0.00012 | -0.00048 to 0.00011 | 1.0 | no | 9e-05 (-6e-05 to 0.0003) |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 159 | 0.00197 | -0.0052 to 0.00889 |
| other leagues | 1475 | 0.00082 | -0.00152 to 0.00318 |

## 6. Does a later lock help? (market odds only, same games)

930 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.16171 | +0.0 |
| 12h before | -3.13714 | +0.02457 |
| 6h before | -3.13899 | +0.02272 |
| 2h before | -3.13974 | +0.02197 |
| 60m before | -3.13676 | +0.02495 |
| 40m before | -3.1363 | +0.02541 |

One double a day, big games (official rule), test days (12): V51 five won 0 (ten 1), market alone five 0 (ten 0); expected five wins by the model 0.874.
One double a day, every league, test days (14): V51 five won 0 (ten 1), market alone five 0 (ten 1); expected five wins by the model 1.836.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 893 | 96 | 99 (market alone 95) |
| Exact score, game in its seven most likely scores | 893 | | 515 |
| Exact five, the very same pairs | 69 | 2 | 3 |
| Exact ten, the very same pairs | 69 | 4 | 10 |
| Its own big-game double each day, five | 27 | | 1 (model expected 1.98) |
| Its own big-game double each day, ten | 27 | | 4 |
| Its own one-game seven scores each day | 30 | | 15 (model expected 19.39) |

