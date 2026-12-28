# V51 full-evidence research (generated)

Written 2026-12-28T08:02:31.376807+00:00. Settled games looked at: 4313 (327 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 22 | 2 | 9% | 3%-28% | 2.66 |  |
| Official daily pair (V48, big games from 11 Dec) | 20 | 1 | 5% | 1%-24% | 1.78 |  |
| V49 challenger | 18 | 1 | 6% | 1%-26% | 2.02 |  |
| V50 big-game double | 13 | 0 | 0% | 0%-23% | 0.89 |  |
| V50 strong-team double | 16 | 1 | 6% | 1%-28% | 1.31 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 11 | 0 | 0% | 0%-26% | 0.77 |  |
| V8 (original) | 34 | 1 | 3% | 1%-15% |  | matched pairs |
| V25 | 34 | 2 | 6% | 2%-19% |  | matched pairs |
| V45 daily selection | 7 | 1 | 14% | 3%-51% |  |  |
| V47 Exact70 (many lines, a different bet) | 20 | 13 | 65% | 43%-82% | 14.04 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 3112 (big games 327). Training days 2026-11-19 to 2026-12-11, test days 2026-12-12 to 2026-12-27; history half-life 365 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 3009 | 0.047 | kept |
| venue | 3007 | 0.000 | did_not_help_on_test_days |
| form | 3009 | 0.000 | did_not_help_on_test_days |
| elo | 3009 | 0.000 | did_not_help_on_test_days |
| h2h | 2475 | 0.020 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 648 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 768 | 0.000 | too_few_training_games |
| common | 2954 | 0.000 | did_not_help_on_test_days |
| similar | 2481 | 0.000 | did_not_help_on_test_days |
| injuries | 589 | 0.025 / -0.068 | kept |
| lineups | 10 | 0.000 / 0.000 | too_few_training_games |
| players | 783 | 0.000 / 0.000 | too_few_training_games |
| rest | 3015 | 0.000 / 0.000 | did_not_help_on_test_days |
| draw | 3112 | 0.000 | did_not_help_on_test_days |
| temperature | 3112 | -0.014 | kept |

Test-day gain in log probability of the real score over the market alone: 0.00046 (95% range -0.00025 to 0.0012, 1916 games); big games only: -0.00203 (-0.00732 to 0.00355, 112 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9339 | 0.92974 | 0.20204 |
| v51 | 2.9334 | 0.92974 | 0.20218 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 4 | 7.7% | 0.0% |
| 8%-10% | 122 | 9.5% | 12.3% |
| 10%-12% | 624 | 11.1% | 8.0% |
| 12%-14% | 818 | 13.0% | 12.8% |
| 14%-17% | 282 | 14.9% | 18.1% |
| 17%-100% | 66 | 18.0% | 15.2% |

## 4. Walk-forward (fit on all earlier days, score the next day)

16 days: mean daily gain 0.00018 (95% range -0.00199 to 0.00222); better than the market on 9 of 16 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00029 | -0.00027 to 0.00093 | 1.0 | no | 7e-05 (-0.00025 to 0.00038) |
| venue | 0.00019 | -0.00113 to 0.00154 | 1.0 | no |  |
| form | 8e-05 | -4e-05 to 0.00019 | 0.979 | no |  |
| elo | -4e-05 | -0.00021 to 0.00015 | 1.0 | no |  |
| h2h | 0.00023 | -0.00028 to 0.00083 | 1.0 | no | 1e-05 (-0.0002 to 0.00025) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (8) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (142) | | | |  |
| common | 2e-05 | -0.00042 to 0.00049 | 1.0 | no |  |
| similar | 0.00018 | -0.00072 to 0.00099 | 1.0 | no |  |
| injuries | 0.00015 | -0.00081 to 0.0007 | 1.0 | no | 0.00016 (-0.00072 to 0.00066) |
| lineups | too few training games (0) | | | |  |
| players | too few training games (73) | | | |  |
| rest | -0.00054 | -0.00254 to 0.00122 | 1.0 | no |  |
| draw | 6e-05 | -0.00125 to 0.00138 | 1.0 | no |  |
| temperature | -2e-05 | -0.00011 to 5e-05 | 1.0 | no | 5e-05 (-8e-05 to 0.00019) |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 112 | -0.00203 | -0.00739 to 0.0034 |
| other leagues | 1804 | 0.00061 | -9e-05 to 0.00138 |

## 6. Does a later lock help? (market odds only, same games)

1129 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.124 | +0.0 |
| 12h before | -3.10415 | +0.01985 |
| 6h before | -3.12367 | +0.00033 |
| 2h before | -3.12399 | +1e-05 |
| 60m before | -3.12158 | +0.00242 |
| 40m before | -3.1212 | +0.0028 |

One double a day, big games (official rule), test days (10): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.72.
One double a day, every league, test days (16): V51 five won 0 (ten 1), market alone five 0 (ten 1); expected five wins by the model 2.163.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 1115 | 124 | 124 (market alone 123) |
| Exact score, game in its seven most likely scores | 1115 | | 652 |
| Exact five, the very same pairs | 84 | 5 | 6 |
| Exact ten, the very same pairs | 84 | 6 | 8 |
| Its own big-game double each day, five | 28 | | 1 (model expected 2.07) |
| Its own big-game double each day, ten | 28 | | 4 |
| Its own one-game seven scores each day | 32 | | 16 (model expected 20.88) |

