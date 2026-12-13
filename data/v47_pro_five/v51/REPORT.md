# V51 full-evidence research (generated)

Written 2026-12-13T07:59:17.058356+00:00. Settled games looked at: 2821 (219 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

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

Games with at least one extra source: 1771 (big games 219). Training days 2026-11-19 to 2026-12-02, test days 2026-12-03 to 2026-12-12; history half-life 90 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 1579 | 0.044 | kept |
| venue | 1573 | 0.112 | kept |
| form | 1579 | 0.000 | did_not_help_on_test_days |
| elo | 1579 | 0.000 | kept |
| h2h | 1285 | 0.000 | did_not_help_on_test_days |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 25 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 735 | 0.000 | did_not_help_on_test_days |
| common | 1549 | 0.000 | did_not_help_on_test_days |
| similar | 1276 | 0.000 | did_not_help_on_test_days |
| injuries | 784 | 0.000 / 0.000 | too_few_training_games |
| lineups | 0 | 0.000 / 0.000 | too_few_training_games |
| players | 359 | 0.000 / 0.000 | too_few_training_games |
| rest | 1614 | 0.090 / 0.040 | kept |
| draw | 1771 | 0.000 | did_not_help_on_test_days |
| temperature | 1771 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.001 (95% range -0.00372 to 0.00595, 1103 games); big games only: -0.00921 (-0.03079 to 0.01236, 116 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9285 | 0.92831 | 0.19317 |
| v51 | 2.9275 | 0.92824 | 0.19341 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 1 | 7.6% | 0.0% |
| 8%-10% | 74 | 9.4% | 9.5% |
| 10%-12% | 372 | 11.1% | 11.3% |
| 12%-14% | 542 | 13.0% | 16.1% |
| 14%-17% | 100 | 15.0% | 10.0% |
| 17%-100% | 14 | 18.0% | 14.3% |

## 4. Walk-forward (fit on all earlier days, score the next day)

10 days: mean daily gain -0.00313 (95% range -0.01335 to 0.0056); better than the market on 4 of 10 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 2e-05 | -0.00839 to 0.00643 | 1.0 | no | -0.00107 (-0.00356 to 0.00146) |
| venue | 0.00197 | -0.00528 to 0.00785 | 1.0 | no | 0.00076 (-0.00085 to 0.00229) |
| form | 0.00027 | -0.00696 to 0.00518 | 1.0 | no |  |
| elo | 7e-05 | -0.00084 to 0.00067 | 1.0 | no | 0.00011 (-0.00025 to 0.00047) |
| h2h | 0.00093 | -0.00272 to 0.00405 | 1.0 | no |  |
| xg | too few training games (6) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | -0.00184 | -0.00502 to 0.00033 | 1.0 | no |  |
| common | 0.00116 | -0.00056 to 0.00275 | 0.93 | no |  |
| similar | 0.00279 | -0.00073 to 0.00619 | 0.737 | no |  |
| injuries | too few training games (103) | | | |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (96) | | | |  |
| rest | 0.0001 | -0.00183 to 0.00184 | 1.0 | no | 0.00021 (-0.00188 to 0.00218) |
| draw | -0.00732 | -0.01187 to -0.00222 | 1.0 | no |  |
| temperature | -6e-05 | -0.00019 to 4e-05 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 116 | -0.00921 | -0.02971 to 0.01086 |
| other leagues | 987 | 0.0022 | -0.00271 to 0.00764 |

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

One double a day, big games (official rule), test days (9): V51 five won 1 (ten 1), market alone five 1 (ten 1); expected five wins by the model 0.631.
One double a day, every league, test days (10): V51 five won 0 (ten 2), market alone five 1 (ten 2); expected five wins by the model 1.216.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 160 | 24 | 21 (market alone 23) |
| Exact score, game in its seven most likely scores | 160 | | 101 |
| Exact five, the very same pairs | 25 | 2 | 1 |
| Exact ten, the very same pairs | 25 | 2 | 2 |
| Its own big-game double each day, five | 19 | | 1 (model expected 1.32) |
| Its own big-game double each day, ten | 19 | | 3 |
| Its own one-game seven scores each day | 22 | | 13 (model expected 14.13) |

