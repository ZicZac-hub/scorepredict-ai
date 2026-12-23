# V51 full-evidence research (generated)

Written 2026-12-23T14:59:20.357479+00:00. Settled games looked at: 3931 (320 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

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

Games with at least one extra source: 2733 (big games 320). Training days 2026-11-19 to 2026-12-09, test days 2026-12-10 to 2026-12-23; history half-life 365 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 2630 | 0.069 | kept |
| venue | 2628 | 0.000 | did_not_help_on_test_days |
| form | 2630 | 0.000 | kept |
| elo | 2630 | 0.000 | did_not_help_on_test_days |
| h2h | 2169 | 0.000 | did_not_help_on_test_days |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 452 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 700 | 0.000 | too_few_training_games |
| common | 2575 | 0.000 | did_not_help_on_test_days |
| similar | 2169 | 0.000 | did_not_help_on_test_days |
| injuries | 555 | -0.000 / -0.040 | kept |
| lineups | 10 | 0.000 / 0.000 | too_few_training_games |
| players | 684 | 0.000 / 0.000 | too_few_training_games |
| rest | 2636 | -0.103 / 0.016 | kept |
| draw | 2733 | 0.087 | kept |
| temperature | 2733 | -0.024 | kept |

Test-day gain in log probability of the real score over the market alone: 0.00145 (95% range -0.00109 to 0.00392, 1613 games); big games only: -0.00518 (-0.01416 to 0.00442, 150 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9463 | 0.9318 | 0.20331 |
| v51 | 2.9449 | 0.93177 | 0.20329 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 1 | 7.6% | 0.0% |
| 8%-10% | 90 | 9.4% | 10.0% |
| 10%-12% | 364 | 11.1% | 9.1% |
| 12%-14% | 682 | 13.0% | 11.0% |
| 14%-17% | 441 | 14.8% | 16.6% |
| 17%-100% | 35 | 18.1% | 11.4% |

## 4. Walk-forward (fit on all earlier days, score the next day)

14 days: mean daily gain 0.00022 (95% range -0.00448 to 0.00471); better than the market on 8 of 14 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00035 | -0.00099 to 0.00156 | 1.0 | no | 0.00027 (-0.00047 to 0.00117) |
| venue | -0.00035 | -0.0033 to 0.00217 | 1.0 | no |  |
| form | -4e-05 | -0.00106 to 0.00063 | 1.0 | no | 0.0 (-0.0 to 1e-05) |
| elo | -0.00018 | -0.00099 to 0.00064 | 1.0 | no |  |
| h2h | 0.00044 | -8e-05 to 0.00114 | 0.5995 | no |  |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (109) | | | |  |
| common | 8e-05 | -0.00035 to 0.00046 | 1.0 | no |  |
| similar | 0.00059 | -0.00019 to 0.00132 | 0.625 | no |  |
| injuries | 3e-05 | -0.00133 to 0.0009 | 1.0 | no | 0.0001 (-0.00101 to 0.0008) |
| lineups | too few training games (0) | | | |  |
| players | too few training games (57) | | | |  |
| rest | 0.00059 | -0.00086 to 0.00176 | 1.0 | no | 0.00064 (-0.00048 to 0.00158) |
| draw | 0.00024 | -0.00109 to 0.00191 | 1.0 | no | 0.00041 (-0.00063 to 0.00198) |
| temperature | -3e-05 | -0.00012 to 4e-05 | 1.0 | no | 0.00026 (-0.00023 to 0.00096) |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 150 | -0.00518 | -0.01416 to 0.00483 |
| other leagues | 1463 | 0.00212 | 0.0 to 0.00466 |

## 6. Does a later lock help? (market odds only, same games)

947 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.15697 | +0.0 |
| 12h before | -3.13271 | +0.02426 |
| 6h before | -3.13457 | +0.0224 |
| 2h before | -3.13572 | +0.02125 |
| 60m before | -3.13244 | +0.02453 |
| 40m before | -3.13199 | +0.02498 |

One double a day, big games (official rule), test days (11): V51 five won 0 (ten 1), market alone five 0 (ten 0); expected five wins by the model 0.825.
One double a day, every league, test days (14): V51 five won 0 (ten 1), market alone five 0 (ten 1); expected five wins by the model 1.839.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 910 | 98 | 105 (market alone 97) |
| Exact score, game in its seven most likely scores | 910 | | 527 |
| Exact five, the very same pairs | 72 | 2 | 3 |
| Exact ten, the very same pairs | 72 | 4 | 10 |
| Its own big-game double each day, five | 27 | | 1 (model expected 2.03) |
| Its own big-game double each day, ten | 27 | | 4 |
| Its own one-game seven scores each day | 30 | | 16 (model expected 19.56) |

