# V51 full-evidence research (generated)

Written 2026-12-30T00:15:24.316448+00:00. Settled games looked at: 4455 (330 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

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
| V8 (original) | 34 | 1 | 3% | 1%-15% |  | matched pairs |
| V25 | 34 | 2 | 6% | 2%-19% |  | matched pairs |
| V45 daily selection | 6 | 1 | 17% | 3%-56% |  |  |
| V47 Exact70 (many lines, a different bet) | 22 | 14 | 64% | 43%-80% | 15.44 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 3249 (big games 330). Training days 2026-11-19 to 2026-12-12, test days 2026-12-13 to 2026-12-29; history half-life 180 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 3145 | 0.000 | kept |
| venue | 3142 | 0.081 | kept |
| form | 3145 | 0.000 | kept |
| elo | 3145 | 0.000 | kept |
| h2h | 2595 | 0.000 | did_not_help_on_test_days |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 736 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 794 | 0.000 | did_not_help_on_test_days |
| common | 3090 | 0.000 | did_not_help_on_test_days |
| similar | 2593 | 0.000 | did_not_help_on_test_days |
| injuries | 594 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 10 | 0.000 / 0.000 | too_few_training_games |
| players | 812 | 0.000 / 0.000 | too_few_training_games |
| rest | 3152 | 0.000 / 0.000 | did_not_help_on_test_days |
| draw | 3249 | 0.000 | did_not_help_on_test_days |
| temperature | 3249 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00049 (95% range -0.00093 to 0.00195, 1940 games); big games only: -0.00471 (-0.01173 to 0.00196, 111 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9238 | 0.92908 | 0.20428 |
| v51 | 2.9233 | 0.92916 | 0.20428 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 2 | 7.8% | 0.0% |
| 8%-10% | 139 | 9.5% | 11.5% |
| 10%-12% | 603 | 11.1% | 9.0% |
| 12%-14% | 812 | 13.0% | 12.1% |
| 14%-17% | 305 | 14.9% | 17.7% |
| 17%-100% | 79 | 18.1% | 17.7% |

## 4. Walk-forward (fit on all earlier days, score the next day)

17 days: mean daily gain 0.00142 (95% range -0.00074 to 0.00352); better than the market on 10 of 17 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00035 | -0.0005 to 0.00129 | 1.0 | no | 5e-05 (-0.00029 to 0.0003) |
| venue | 0.00045 | -0.00087 to 0.00225 | 1.0 | no | 0.00015 (-0.00066 to 0.00113) |
| form | 0.00016 | -0.00024 to 0.00054 | 1.0 | no | 5e-05 (-0.00029 to 0.0003) |
| elo | -5e-05 | -0.00033 to 0.00028 | 1.0 | no | 5e-05 (-0.00028 to 0.00029) |
| h2h | 0.00035 | -0.00027 to 0.00114 | 1.0 | no |  |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (25) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | 0.0 | 0.0 to 0.0 | 1.0 | no |  |
| common | 8e-05 | -0.00031 to 0.00054 | 1.0 | no |  |
| similar | 0.00025 | -0.00089 to 0.00133 | 1.0 | no |  |
| injuries | 0.00021 | -0.0005 to 0.0007 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (124) | | | |  |
| rest | 0.00025 | -0.00064 to 0.00106 | 1.0 | no |  |
| draw | -0.00059 | -0.00219 to 0.00081 | 1.0 | no |  |
| temperature | 0.0 | -5e-05 to 6e-05 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 111 | -0.00471 | -0.01221 to 0.00165 |
| league 51 | 40 | -0.00319 | -0.01267 to 0.00644 |
| other leagues | 1829 | 0.00081 | -0.00076 to 0.00224 |

## 6. Does a later lock help? (market odds only, same games)

1178 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.10938 | +0.0 |
| 12h before | -3.09041 | +0.01896 |
| 6h before | -3.10897 | +0.00041 |
| 2h before | -3.10931 | +7e-05 |
| 60m before | -3.10642 | +0.00296 |
| 40m before | -3.10605 | +0.00332 |

One double a day, big games (official rule), test days (10): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.71.
One double a day, every league, test days (17): V51 five won 0 (ten 3), market alone five 0 (ten 1); expected five wins by the model 2.351.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 1201 | 136 | 136 (market alone 135) |
| Exact score, game in its seven most likely scores | 1201 | | 711 |
| Exact five, the very same pairs | 93 | 6 | 6 |
| Exact ten, the very same pairs | 93 | 8 | 11 |
| Its own big-game double each day, five | 29 | | 1 (model expected 2.09) |
| Its own big-game double each day, ten | 29 | | 4 |
| Its own one-game seven scores each day | 33 | | 17 (model expected 21.38) |

