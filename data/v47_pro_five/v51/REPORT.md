# V51 full-evidence research (generated)

Written 2026-12-15T00:55:53.725012+00:00. Settled games looked at: 3272 (259 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 11 | 1 | 9% | 2%-38% | 1.22 |  |
| Official daily pair (V48, big games from 11 Dec) | 8 | 0 | 0% | 0%-32% | 0.7 |  |
| V49 challenger | 7 | 0 | 0% | 0%-35% | 0.71 |  |
| V50 big-game double | 6 | 0 | 0% | 0%-39% | 0.43 |  |
| V50 strong-team double | 6 | 1 | 17% | 3%-56% | 0.49 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 4 | 0 | 0% | 0%-49% | 0.31 |  |
| V8 (original) | 25 | 1 | 4% | 1%-20% |  | matched pairs |
| V25 | 25 | 2 | 8% | 2%-25% |  | matched pairs |
| V45 daily selection | 5 | 1 | 20% | 4%-62% |  |  |
| V47 Exact70 (many lines, a different bet) | 9 | 6 | 67% | 35%-88% | 6.31 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 2338 (big games 259). Training days 2026-11-19 to 2026-12-03, test days 2026-12-04 to 2026-12-14; history half-life 90 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 1852 | 0.000 | kept |
| venue | 1848 | 0.054 | kept |
| form | 1852 | 0.000 | kept |
| elo | 1852 | 0.000 | did_not_help_on_test_days |
| h2h | 1562 | 0.023 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 115 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 650 | 0.000 | did_not_help_on_test_days |
| common | 1822 | 0.000 | did_not_help_on_test_days |
| similar | 1520 | 0.052 | kept |
| injuries | 1570 | 0.000 / 0.000 | too_few_training_games |
| lineups | 0 | 0.000 / 0.000 | too_few_training_games |
| players | 466 | 0.000 / 0.000 | too_few_training_games |
| rest | 1896 | -0.028 / 0.091 | kept |
| draw | 2338 | 0.000 | did_not_help_on_test_days |
| temperature | 2338 | 0.019 | kept |

Test-day gain in log probability of the real score over the market alone: 0.00203 (95% range -1e-05 to 0.00398, 1706 games); big games only: 0.00116 (-0.01058 to 0.01315, 146 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9241 | 0.92796 | 0.19631 |
| v51 | 2.9221 | 0.92788 | 0.19622 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 2 | 7.7% | 0.0% |
| 8%-10% | 83 | 9.4% | 13.2% |
| 10%-12% | 502 | 11.1% | 9.0% |
| 12%-14% | 910 | 13.1% | 15.2% |
| 14%-17% | 187 | 14.9% | 14.4% |
| 17%-100% | 22 | 18.1% | 13.6% |

## 4. Walk-forward (fit on all earlier days, score the next day)

11 days: mean daily gain 4e-05 (95% range -0.00401 to 0.00338); better than the market on 8 of 11 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00019 | -0.00012 to 0.00053 | 0.88 | no | 9e-05 (-0.00054 to 0.00052) |
| venue | 0.00077 | -0.00048 to 0.00203 | 0.88 | no | 0.00054 (-0.00057 to 0.00155) |
| form | 0.0002 | -0.00013 to 0.00047 | 0.8505 | no | -1e-05 (-0.00084 to 0.00069) |
| elo | 0.0 | 0.0 to 0.0 | 1.0 | no |  |
| h2h | 0.0 | 0.0 to 0.0 | 1.0 | no | 0.00014 (-0.00081 to 0.00097) |
| xg | too few training games (12) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | -0.0004 | -0.0015 to 0.00077 | 1.0 | no |  |
| common | 0.0 | 0.0 to 0.0 | 1.0 | no |  |
| similar | 5e-05 | 0.0 to 0.00011 | 0.198 | no | 6e-05 (-0.00029 to 0.00032) |
| injuries | too few training games (113) | | | |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (75) | | | |  |
| rest | 0.00106 | 8e-05 to 0.00218 | 0.205 | no | 0.00139 (8e-05 to 0.00288) |
| draw | -0.00485 | -0.0078 to -0.00184 | 1.0 | no |  |
| temperature | 0.00019 | -0.00046 to 0.00064 | 1.0 | no | 0.00017 (-0.0008 to 0.00085) |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 146 | 0.00116 | -0.01041 to 0.01318 |
| other leagues | 1560 | 0.00211 | 0.00024 to 0.00399 |

## 6. Does a later lock help? (market odds only, same games)

502 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.12693 | +0.0 |
| 12h before | -3.12647 | +0.00046 |
| 6h before | -3.13091 | -0.00398 |
| 2h before | -3.13121 | -0.00428 |
| 60m before | -3.13001 | -0.00308 |
| 40m before | -3.12934 | -0.0024 |

One double a day, big games (official rule), test days (10): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.749.
One double a day, every league, test days (11): V51 five won 1 (ten 3), market alone five 1 (ten 3); expected five wins by the model 1.29.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 437 | 52 | 51 (market alone 52) |
| Exact score, game in its seven most likely scores | 437 | | 260 |
| Exact five, the very same pairs | 35 | 2 | 3 |
| Exact ten, the very same pairs | 35 | 2 | 3 |
| Its own big-game double each day, five | 21 | | 1 (model expected 1.48) |
| Its own big-game double each day, ten | 21 | | 3 |
| Its own one-game seven scores each day | 24 | | 14 (model expected 15.44) |

