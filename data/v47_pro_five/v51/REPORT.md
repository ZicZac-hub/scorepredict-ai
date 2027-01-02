# V51 full-evidence research (generated)

Written 2027-01-02T07:46:44.259339+00:00. Settled games looked at: 4652 (340 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 26 | 3 | 12% | 4%-29% | 3.12 |  |
| Official daily pair (V48, big games from 11 Dec) | 24 | 1 | 4% | 1%-20% | 2.11 |  |
| V49 challenger | 22 | 1 | 4% | 1%-22% | 2.46 |  |
| V50 big-game double | 15 | 0 | 0% | 0%-20% | 1.03 |  |
| V50 strong-team double | 20 | 1 | 5% | 1%-24% | 1.7 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 13 | 0 | 0% | 0%-23% | 0.92 |  |
| V8 (original) | 33 | 1 | 3% | 1%-15% |  | matched pairs |
| V25 | 33 | 2 | 6% | 2%-20% |  | matched pairs |
| V45 daily selection | 8 | 1 | 12% | 2%-47% |  |  |
| V47 Exact70 (many lines, a different bet) | 23 | 14 | 61% | 41%-78% | 16.14 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 3444 (big games 340). Training days 2026-11-19 to 2026-12-14, test days 2026-12-15 to 2027-01-01; history half-life 90 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 3339 | 0.016 | kept |
| venue | 3336 | 0.000 | did_not_help_on_test_days |
| form | 3339 | 0.000 | kept |
| elo | 3339 | 0.000 | did_not_help_on_test_days |
| h2h | 2765 | 0.046 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 871 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 869 | 0.002 | kept |
| common | 3284 | 0.000 | did_not_help_on_test_days |
| similar | 2749 | 0.000 | did_not_help_on_test_days |
| injuries | 633 | 0.058 / -0.078 | kept |
| lineups | 10 | 0.000 / 0.000 | too_few_training_games |
| players | 899 | 0.000 / 0.000 | did_not_help_on_test_days |
| rest | 3346 | -0.074 / 0.032 | kept |
| draw | 3444 | 0.000 | did_not_help_on_test_days |
| temperature | 3444 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00063 (95% range -0.00073 to 0.00191, 1739 games); big games only: 0.00051 (-0.01037 to 0.01053, 81 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9146 | 0.92779 | 0.20433 |
| v51 | 2.9139 | 0.92776 | 0.20435 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 4 | 7.7% | 0.0% |
| 8%-10% | 109 | 9.5% | 10.1% |
| 10%-12% | 521 | 11.1% | 8.2% |
| 12%-14% | 727 | 13.0% | 13.2% |
| 14%-17% | 294 | 15.0% | 21.1% |
| 17%-100% | 84 | 18.1% | 13.1% |

## 4. Walk-forward (fit on all earlier days, score the next day)

18 days: mean daily gain -0.0001 (95% range -0.00199 to 0.0018); better than the market on 9 of 18 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 1e-05 | -0.00088 to 0.00083 | 1.0 | no | -6e-05 (-0.00012 to 2e-05) |
| venue | -0.00035 | -0.00194 to 0.0014 | 1.0 | no |  |
| form | -1e-05 | -0.00045 to 0.0004 | 1.0 | no | 4e-05 (-0.00013 to 0.00026) |
| elo | 0.0 | 0.0 to 0.0 | 1.0 | no |  |
| h2h | 0.00024 | -0.00043 to 0.00098 | 1.0 | no | 0.00015 (-0.00047 to 0.001) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (115) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | 0.0 | 0.0 to 0.0 | 1.0 | no | 5e-05 (-0.00013 to 0.00026) |
| common | 8e-05 | -0.00025 to 0.00048 | 1.0 | no |  |
| similar | -2e-05 | -0.00116 to 0.00113 | 1.0 | no |  |
| injuries | 0.0001 | -0.00022 to 0.00036 | 1.0 | no | 0.00046 (-0.00013 to 0.00082) |
| lineups | too few training games (0) | | | |  |
| players | -0.00017 | -0.00082 to 0.00035 | 1.0 | no |  |
| rest | 0.00023 | -0.00044 to 0.00075 | 1.0 | no | 0.00035 (-0.00036 to 0.00089) |
| draw | -7e-05 | -0.0015 to 0.00148 | 1.0 | no |  |
| temperature | 1e-05 | -5e-05 to 6e-05 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 81 | 0.00051 | -0.01114 to 0.0109 |
| league 41 | 40 | 0.00234 | -0.00645 to 0.01185 |
| league 496 | 46 | 0.00148 | -0.00397 to 0.00775 |
| other leagues | 1658 | 0.00063 | -0.00058 to 0.00186 |

## 6. Does a later lock help? (market odds only, same games)

1284 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.10906 | +0.0 |
| 12h before | -3.09153 | +0.01753 |
| 6h before | -3.1082 | +0.00086 |
| 2h before | -3.10801 | +0.00105 |
| 60m before | -3.10556 | +0.0035 |
| 40m before | -3.10524 | +0.00382 |

One double a day, big games (official rule), test days (10): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.698.
One double a day, every league, test days (18): V51 five won 0 (ten 2), market alone five 0 (ten 1); expected five wins by the model 2.491.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 1308 | 154 | 154 (market alone 153) |
| Exact score, game in its seven most likely scores | 1308 | | 776 |
| Exact five, the very same pairs | 106 | 6 | 6 |
| Exact ten, the very same pairs | 106 | 8 | 10 |
| Its own big-game double each day, five | 31 | | 1 (model expected 2.3) |
| Its own big-game double each day, ten | 31 | | 3 |
| Its own one-game seven scores each day | 35 | | 18 (model expected 22.95) |

