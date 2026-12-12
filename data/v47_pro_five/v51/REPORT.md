# V51 full-evidence research (generated)

Written 2026-12-12T23:39:13.783807+00:00. Settled games looked at: 2743 (219 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 8 | 1 | 12% | 2%-47% | 0.91 |  |
| Official daily pair (V48, big games from 11 Dec) | 6 | 0 | 0% | 0%-39% | 0.54 |  |
| V49 challenger | 5 | 0 | 0% | 0%-43% | 0.5 |  |
| V50 big-game double | 4 | 0 | 0% | 0%-49% | 0.27 |  |
| V50 strong-team double | 3 | 1 | 33% | 6%-79% | 0.25 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 2 | 0 | 0% | 0%-66% | 0.14 |  |
| V8 (original) | 24 | 1 | 4% | 1%-20% |  | matched pairs |
| V25 | 24 | 2 | 8% | 2%-26% |  | matched pairs |
| V45 daily selection | 5 | 1 | 20% | 4%-62% |  |  |
| V47 Exact70 (many lines, a different bet) | 7 | 5 | 71% | 36%-92% | 4.91 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 1657 (big games 219). Training days 2026-11-19 to 2026-12-02, test days 2026-12-03 to 2026-12-12; history half-life 90 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 1591 | 0.000 | kept |
| venue | 1586 | 0.122 | kept |
| form | 1591 | 0.000 | did_not_help_on_test_days |
| elo | 1591 | 0.000 | did_not_help_on_test_days |
| h2h | 1259 | 0.034 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 25 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 762 | 0.000 | did_not_help_on_test_days |
| common | 1564 | 0.000 | did_not_help_on_test_days |
| similar | 1278 | 0.000 | did_not_help_on_test_days |
| injuries | 456 | 0.000 / 0.000 | too_few_training_games |
| lineups | 0 | 0.000 / 0.000 | too_few_training_games |
| players | 268 | 0.000 / 0.000 | too_few_training_games |
| rest | 1618 | 0.083 / 0.056 | kept |
| draw | 1657 | 0.000 | did_not_help_on_test_days |
| temperature | 1657 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00167 (95% range -0.00257 to 0.00597, 956 games); big games only: -0.00882 (-0.02517 to 0.00796, 116 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9494 | 0.92965 | 0.1952 |
| v51 | 2.9477 | 0.92951 | 0.1953 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 1 | 7.7% | 0.0% |
| 8%-10% | 62 | 9.4% | 8.1% |
| 10%-12% | 353 | 11.1% | 12.5% |
| 12%-14% | 460 | 13.0% | 15.9% |
| 14%-17% | 72 | 14.9% | 11.1% |
| 17%-100% | 8 | 18.2% | 12.5% |

## 4. Walk-forward (fit on all earlier days, score the next day)

10 days: mean daily gain -0.00308 (95% range -0.01222 to 0.00522); better than the market on 4 of 10 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00055 | -0.00648 to 0.00549 | 1.0 | no | -0.00101 (-0.00209 to 0.00028) |
| venue | 0.00268 | -0.00436 to 0.00752 | 1.0 | no | 0.00096 (-0.00062 to 0.00208) |
| form | 0.00088 | -0.00566 to 0.00588 | 1.0 | no |  |
| elo | 3e-05 | -0.00018 to 0.00017 | 1.0 | no |  |
| h2h | 0.00106 | -0.00224 to 0.00359 | 1.0 | no | 0.0 (-0.0 to 1e-05) |
| xg | too few training games (6) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | -0.00213 | -0.00503 to -0.00028 | 1.0 | no |  |
| common | 0.00092 | -0.00048 to 0.00197 | 0.915 | no |  |
| similar | 0.00249 | -0.00043 to 0.00499 | 0.594 | no |  |
| injuries | too few training games (103) | | | |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (95) | | | |  |
| rest | -1e-05 | -0.00255 to 0.00217 | 1.0 | no | 0.00014 (-0.00204 to 0.00208) |
| draw | -0.00838 | -0.01289 to -0.00243 | 1.0 | no |  |
| temperature | 1e-05 | -0.00016 to 0.00022 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 116 | -0.00882 | -0.02492 to 0.0067 |
| other leagues | 840 | 0.00311 | -0.00104 to 0.00762 |

## 6. Does a later lock help? (market odds only, same games)

293 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.15686 | +0.0 |
| 12h before | -3.15591 | +0.00095 |
| 6h before | -3.16291 | -0.00604 |
| 2h before | -3.16482 | -0.00796 |
| 60m before | -3.1634 | -0.00654 |
| 40m before | -3.16312 | -0.00626 |

One double a day, big games (official rule), test days (9): V51 five won 1 (ten 1), market alone five 1 (ten 1); expected five wins by the model 0.632.
One double a day, every league, test days (10): V51 five won 0 (ten 3), market alone five 1 (ten 1); expected five wins by the model 1.169.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 160 | 24 | 21 (market alone 23) |
| Exact score, game in its seven most likely scores | 160 | | 101 |
| Exact five, the very same pairs | 25 | 2 | 2 |
| Exact ten, the very same pairs | 25 | 2 | 2 |
| Its own big-game double each day, five | 19 | | 1 (model expected 1.33) |
| Its own big-game double each day, ten | 19 | | 3 |
| Its own one-game seven scores each day | 22 | | 12 (model expected 14.15) |

