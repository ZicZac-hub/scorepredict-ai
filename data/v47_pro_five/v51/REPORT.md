# V51 full-evidence research (generated)

Written 2026-12-21T07:17:43.583355+00:00. Settled games looked at: 3610 (302 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 15 | 1 | 7% | 1%-30% | 1.7 |  |
| Official daily pair (V48, big games from 11 Dec) | 14 | 0 | 0% | 0%-22% | 1.19 |  |
| V49 challenger | 12 | 0 | 0% | 0%-24% | 1.26 |  |
| V50 big-game double | 10 | 0 | 0% | 0%-28% | 0.7 |  |
| V50 strong-team double | 11 | 1 | 9% | 2%-38% | 0.87 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 8 | 0 | 0% | 0%-32% | 0.59 |  |
| V8 (original) | 29 | 1 | 3% | 1%-17% |  | matched pairs |
| V25 | 29 | 2 | 7% | 2%-22% |  | matched pairs |
| V45 daily selection | 5 | 1 | 20% | 4%-62% |  |  |
| V47 Exact70 (many lines, a different bet) | 14 | 8 | 57% | 33%-79% | 9.82 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 2440 (big games 302). Training days 2026-11-19 to 2026-12-07, test days 2026-12-08 to 2026-12-20; history half-life 180 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 2337 | 0.000 | kept |
| venue | 2335 | 0.000 | did_not_help_on_test_days |
| form | 2337 | 0.000 | did_not_help_on_test_days |
| elo | 2337 | 0.000 | did_not_help_on_test_days |
| h2h | 1950 | 0.039 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 328 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 616 | 0.000 | too_few_training_games |
| common | 2282 | 0.000 | did_not_help_on_test_days |
| similar | 1927 | 0.062 | kept |
| injuries | 527 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 9 | 0.000 / 0.000 | too_few_training_games |
| players | 586 | 0.000 / 0.000 | too_few_training_games |
| rest | 2343 | 0.000 / 0.000 | did_not_help_on_test_days |
| draw | 2440 | 0.000 | did_not_help_on_test_days |
| temperature | 2440 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00032 (95% range -0.00103 to 0.00156, 1406 games); big games only: -0.00222 (-0.00793 to 0.00382, 144 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9784 | 0.93433 | 0.20406 |
| v51 | 2.9781 | 0.93435 | 0.20402 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 2 | 7.7% | 0.0% |
| 8%-10% | 105 | 9.5% | 13.3% |
| 10%-12% | 488 | 11.1% | 8.2% |
| 12%-14% | 699 | 12.9% | 13.3% |
| 14%-17% | 98 | 15.0% | 16.3% |
| 17%-100% | 14 | 17.6% | 14.3% |

## 4. Walk-forward (fit on all earlier days, score the next day)

13 days: mean daily gain -0.00089 (95% range -0.00341 to 0.00134); better than the market on 7 of 13 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 9e-05 | -0.0017 to 0.00163 | 1.0 | no | -7e-05 (-0.00035 to 0.00021) |
| venue | -0.0011 | -0.00458 to 0.00221 | 1.0 | no |  |
| form | -0.00034 | -0.00237 to 0.00084 | 1.0 | no |  |
| elo | -0.00026 | -0.00099 to 0.0004 | 1.0 | no |  |
| h2h | 0.0004 | -0.00022 to 0.00118 | 1.0 | no | -0.0 (-0.0 to 0.0) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (92) | | | |  |
| common | -2e-05 | -0.00029 to 0.00021 | 1.0 | no |  |
| similar | 0.00037 | -0.00143 to 0.00164 | 1.0 | no | 0.00022 (-0.00082 to 0.00098) |
| injuries | -0.0001 | -0.00241 to 0.0013 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (47) | | | |  |
| rest | 1e-05 | -0.00118 to 0.00122 | 1.0 | no |  |
| draw | -4e-05 | -0.00211 to 0.0018 | 1.0 | no |  |
| temperature | -0.00095 | -0.00296 to 0.00042 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 144 | -0.00222 | -0.00764 to 0.00324 |
| other leagues | 1262 | 0.00061 | -0.00075 to 0.0019 |

## 6. Does a later lock help? (market odds only, same games)

824 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.19444 | +0.0 |
| 12h before | -3.16748 | +0.02697 |
| 6h before | -3.17031 | +0.02413 |
| 2h before | -3.17073 | +0.02371 |
| 60m before | -3.16762 | +0.02683 |
| 40m before | -3.16709 | +0.02735 |

One double a day, big games (official rule), test days (11): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.746.
One double a day, every league, test days (13): V51 five won 0 (ten 2), market alone five 0 (ten 3); expected five wins by the model 1.47.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 820 | 89 | 91 (market alone 90) |
| Exact score, game in its seven most likely scores | 820 | | 478 |
| Exact five, the very same pairs | 61 | 2 | 3 |
| Exact ten, the very same pairs | 61 | 3 | 4 |
| Its own big-game double each day, five | 25 | | 1 (model expected 1.75) |
| Its own big-game double each day, ten | 25 | | 4 |
| Its own one-game seven scores each day | 28 | | 13 (model expected 17.97) |

