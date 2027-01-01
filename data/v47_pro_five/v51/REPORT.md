# V51 full-evidence research (generated)

Written 2027-01-01T08:23:01.777360+00:00. Settled games looked at: 4613 (340 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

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

Games with at least one extra source: 3405 (big games 340). Training days 2026-11-19 to 2026-12-13, test days 2026-12-14 to 2026-12-31; history half-life 180 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 3300 | 0.009 | kept |
| venue | 3297 | 0.000 | did_not_help_on_test_days |
| form | 3300 | 0.000 | did_not_help_on_test_days |
| elo | 3300 | 0.000 | kept |
| h2h | 2732 | 0.053 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 844 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 862 | 0.000 | kept |
| common | 3245 | 0.074 | kept |
| similar | 2719 | 0.000 | did_not_help_on_test_days |
| injuries | 630 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 10 | 0.000 / 0.000 | too_few_training_games |
| players | 891 | 0.000 / 0.000 | did_not_help_on_test_days |
| rest | 3307 | -0.068 / 0.022 | kept |
| draw | 3405 | 0.000 | did_not_help_on_test_days |
| temperature | 3405 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00067 (95% range -0.00017 to 0.00152, 1789 games); big games only: 0.00211 (-0.00316 to 0.00683, 99 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9267 | 0.92866 | 0.20367 |
| v51 | 2.926 | 0.92867 | 0.20374 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 4 | 7.8% | 0.0% |
| 8%-10% | 117 | 9.5% | 12.0% |
| 10%-12% | 543 | 11.1% | 8.1% |
| 12%-14% | 740 | 13.0% | 12.8% |
| 14%-17% | 299 | 15.0% | 20.4% |
| 17%-100% | 86 | 18.0% | 15.1% |

## 4. Walk-forward (fit on all earlier days, score the next day)

18 days: mean daily gain 0.00038 (95% range -0.00152 to 0.00228); better than the market on 9 of 18 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00029 | -0.00051 to 0.00107 | 1.0 | no | 0.0001 (-1e-05 to 0.00018) |
| venue | 0.00012 | -0.00135 to 0.00174 | 1.0 | no |  |
| form | -3e-05 | -0.00062 to 0.00054 | 1.0 | no |  |
| elo | 0.0 | 0.0 to 0.0 | 1.0 | no | -6e-05 (-0.00032 to 0.00025) |
| h2h | 0.00026 | -0.00037 to 0.00102 | 1.0 | no | 0.00014 (-0.00044 to 0.00079) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (79) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | 0.0 | 0.0 to 0.0 | 1.0 | no | 0.00024 (-6e-05 to 0.00045) |
| common | 0.00014 | -0.00022 to 0.00057 | 1.0 | no | 0.0003 (-0.00017 to 0.00064) |
| similar | 2e-05 | -0.00118 to 0.00114 | 1.0 | no |  |
| injuries | 2e-05 | -0.00124 to 0.00087 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | 6e-05 | -0.00029 to 0.00036 | 1.0 | no |  |
| rest | 0.00041 | -1e-05 to 0.00074 | 0.3575 | no | 0.00034 (-0.0002 to 0.00085) |
| draw | -0.00024 | -0.0017 to 0.00156 | 1.0 | no |  |
| temperature | -0.00019 | -0.00068 to 0.00031 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 99 | 0.00211 | -0.00317 to 0.00683 |
| league 41 | 40 | -0.00026 | -0.00459 to 0.00426 |
| other leagues | 1690 | 0.00059 | -0.00023 to 0.00137 |

## 6. Does a later lock help? (market odds only, same games)

1273 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.11174 | +0.0 |
| 12h before | -3.094 | +0.01774 |
| 6h before | -3.11098 | +0.00076 |
| 2h before | -3.11075 | +0.00099 |
| 60m before | -3.10837 | +0.00337 |
| 40m before | -3.10803 | +0.00371 |

One double a day, big games (official rule), test days (11): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.779.
One double a day, every league, test days (18): V51 five won 0 (ten 2), market alone five 0 (ten 1); expected five wins by the model 2.488.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 1300 | 154 | 153 (market alone 153) |
| Exact score, game in its seven most likely scores | 1300 | | 771 |
| Exact five, the very same pairs | 103 | 6 | 6 |
| Exact ten, the very same pairs | 103 | 8 | 10 |
| Its own big-game double each day, five | 31 | | 1 (model expected 2.23) |
| Its own big-game double each day, ten | 31 | | 3 |
| Its own one-game seven scores each day | 35 | | 18 (model expected 22.72) |

