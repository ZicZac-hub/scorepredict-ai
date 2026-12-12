# V51 full-evidence research (generated)

Written 2026-12-12T10:01:46.049119+00:00. Settled games looked at: 2659 (215 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 7 | 1 | 14% | 3%-51% | 0.8 |  |
| Official daily pair (V48, big games from 11 Dec) | 5 | 0 | 0% | 0%-43% | 0.47 |  |
| V49 challenger | 4 | 0 | 0% | 0%-49% | 0.42 |  |
| V50 big-game double | 3 | 0 | 0% | 0%-56% | 0.2 |  |
| V50 strong-team double | 3 | 1 | 33% | 6%-79% | 0.25 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 1 | 0 | 0% | 0%-79% | 0.07 |  |
| V8 (original) | 23 | 1 | 4% | 1%-21% |  | matched pairs |
| V25 | 23 | 2 | 9% | 2%-27% |  | matched pairs |
| V45 daily selection | 5 | 1 | 20% | 4%-62% |  |  |
| V47 Exact70 (many lines, a different bet) | 5 | 3 | 60% | 23%-88% | 3.51 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 1580 (big games 215). Training days 2026-11-19 to 2026-12-01, test days 2026-12-02 to 2026-12-11; history half-life 90 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 1514 | 0.000 | kept |
| venue | 1509 | 0.101 | kept |
| form | 1514 | 0.000 | did_not_help_on_test_days |
| elo | 1514 | 0.000 | kept |
| h2h | 1194 | 0.000 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 8 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 727 | 0.000 | did_not_help_on_test_days |
| common | 1487 | 0.000 | did_not_help_on_test_days |
| similar | 1208 | 0.114 | kept |
| injuries | 439 | 0.000 / 0.000 | too_few_training_games |
| lineups | 0 | 0.000 / 0.000 | too_few_training_games |
| players | 254 | 0.000 / 0.000 | too_few_training_games |
| rest | 1541 | 0.112 / 0.070 | kept |
| draw | 1580 | 0.000 | did_not_help_on_test_days |
| temperature | 1580 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00224 (95% range -0.00144 to 0.00596, 921 games); big games only: -0.00623 (-0.01959 to 0.00672, 113 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9377 | 0.92896 | 0.19516 |
| v51 | 2.9354 | 0.92886 | 0.1953 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 1 | 7.8% | 0.0% |
| 8%-10% | 59 | 9.4% | 8.5% |
| 10%-12% | 344 | 11.1% | 12.8% |
| 12%-14% | 442 | 13.0% | 16.3% |
| 14%-17% | 68 | 15.0% | 8.8% |
| 17%-100% | 7 | 18.3% | 14.3% |

## 4. Walk-forward (fit on all earlier days, score the next day)

10 days: mean daily gain -0.00077 (95% range -0.01079 to 0.00763); better than the market on 6 of 10 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00094 | -0.00554 to 0.00574 | 1.0 | no | -0.0011 (-0.00224 to -0.00011) |
| venue | 0.00314 | -0.00262 to 0.00731 | 1.0 | no | 0.0011 (-0.00097 to 0.00256) |
| form | 0.00131 | -0.00507 to 0.0063 | 1.0 | no |  |
| elo | 5e-05 | -0.00059 to 0.00047 | 1.0 | no | 0.00061 (0.0004 to 0.00084) |
| h2h | 0.00084 | -0.00119 to 0.00252 | 1.0 | no | 0.00069 (0.00039 to 0.00105) |
| xg | too few training games (5) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | -0.00217 | -0.00482 to -0.00043 | 1.0 | no |  |
| common | 0.00117 | -0.00076 to 0.00251 | 0.985 | no |  |
| similar | 0.00217 | -0.00032 to 0.00423 | 0.4895 | no | 0.00055 (0.0003 to 0.0008) |
| injuries | too few training games (102) | | | |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (94) | | | |  |
| rest | -2e-05 | -0.00258 to 0.00204 | 1.0 | no | 0.00064 (-0.00183 to 0.0026) |
| draw | -0.00959 | -0.01496 to -0.00228 | 1.0 | no |  |
| temperature | -0.00038 | -0.0012 to 0.00022 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 113 | -0.00623 | -0.01939 to 0.00771 |
| other leagues | 808 | 0.00343 | 7e-05 to 0.00666 |

## 6. Does a later lock help? (market odds only, same games)

269 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.17022 | +0.0 |
| 12h before | -3.16873 | +0.0015 |
| 6h before | -3.17569 | -0.00547 |
| 2h before | -3.17827 | -0.00805 |
| 60m before | -3.17637 | -0.00615 |
| 40m before | -3.17593 | -0.00571 |

One double a day, big games (official rule), test days (8): V51 five won 1 (ten 1), market alone five 1 (ten 1); expected five wins by the model 0.567.
One double a day, every league, test days (10): V51 five won 1 (ten 2), market alone five 1 (ten 1); expected five wins by the model 1.161.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 80 | 10 | 9 (market alone 10) |
| Exact score, game in its seven most likely scores | 80 | | 49 |
| Exact five, the very same pairs | 20 | 2 | 1 |
| Exact ten, the very same pairs | 20 | 2 | 1 |
| Its own big-game double each day, five | 18 | | 1 (model expected 1.25) |
| Its own big-game double each day, ten | 18 | | 3 |
| Its own one-game seven scores each day | 21 | | 11 (model expected 13.5) |

