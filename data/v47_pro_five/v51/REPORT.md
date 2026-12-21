# V51 full-evidence research (generated)

Written 2026-12-21T01:17:34.473094+00:00. Settled games looked at: 3593 (302 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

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
| V8 (original) | 30 | 1 | 3% | 1%-17% |  | matched pairs |
| V25 | 30 | 2 | 7% | 2%-21% |  | matched pairs |
| V45 daily selection | 5 | 1 | 20% | 4%-62% |  |  |
| V47 Exact70 (many lines, a different bet) | 14 | 8 | 57% | 33%-79% | 9.82 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 2424 (big games 302). Training days 2026-11-19 to 2026-12-07, test days 2026-12-08 to 2026-12-20; history half-life 180 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 2321 | 0.000 | did_not_help_on_test_days |
| venue | 2320 | 0.000 | did_not_help_on_test_days |
| form | 2321 | 0.000 | did_not_help_on_test_days |
| elo | 2321 | 0.000 | did_not_help_on_test_days |
| h2h | 1943 | 0.036 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 328 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 616 | 0.000 | too_few_training_games |
| common | 2266 | 0.000 | kept |
| similar | 1915 | 0.064 | kept |
| injuries | 527 | 0.000 / 0.000 | did_not_help_on_test_days |
| lineups | 9 | 0.000 / 0.000 | too_few_training_games |
| players | 586 | 0.000 / 0.000 | too_few_training_games |
| rest | 2327 | 0.000 / 0.000 | did_not_help_on_test_days |
| draw | 2424 | 0.000 | did_not_help_on_test_days |
| temperature | 2424 | 0.000 | did_not_help_on_test_days |

Test-day gain in log probability of the real score over the market alone: 0.00039 (95% range -0.00085 to 0.00165, 1390 games); big games only: -0.00153 (-0.00713 to 0.00417, 144 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.9775 | 0.9345 | 0.20381 |
| v51 | 2.9771 | 0.93449 | 0.20378 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 2 | 7.7% | 0.0% |
| 8%-10% | 103 | 9.5% | 13.6% |
| 10%-12% | 483 | 11.1% | 8.3% |
| 12%-14% | 695 | 12.9% | 13.2% |
| 14%-17% | 93 | 15.0% | 17.2% |
| 17%-100% | 14 | 17.6% | 14.3% |

## 4. Walk-forward (fit on all earlier days, score the next day)

13 days: mean daily gain -0.00012 (95% range -0.00207 to 0.00162); better than the market on 7 of 13 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | -1e-05 | -0.00171 to 0.00157 | 1.0 | no |  |
| venue | -0.00118 | -0.00464 to 0.00217 | 1.0 | no |  |
| form | -0.00039 | -0.00237 to 0.00077 | 1.0 | no |  |
| elo | -0.0003 | -0.00099 to 0.00036 | 1.0 | no |  |
| h2h | 0.00038 | -0.00028 to 0.00117 | 1.0 | no | 3e-05 (-5e-05 to 0.00012) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (0) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (92) | | | |  |
| common | -3e-05 | -0.00029 to 0.0002 | 1.0 | no | -0.0 (-1e-05 to 0.0) |
| similar | 0.00036 | -0.00143 to 0.00166 | 1.0 | no | 1e-05 (-0.00166 to 0.00129) |
| injuries | -0.0001 | -0.00241 to 0.00132 | 1.0 | no |  |
| lineups | too few training games (0) | | | |  |
| players | too few training games (47) | | | |  |
| rest | -2e-05 | -0.00118 to 0.00116 | 1.0 | no |  |
| draw | -0.00011 | -0.00212 to 0.00176 | 1.0 | no |  |
| temperature | -0.00091 | -0.00294 to 0.00044 | 1.0 | no |  |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 144 | -0.00153 | -0.00683 to 0.00388 |
| other leagues | 1246 | 0.00061 | -0.00071 to 0.00188 |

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

One double a day, big games (official rule), test days (11): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.745.
One double a day, every league, test days (13): V51 five won 0 (ten 2), market alone five 0 (ten 3); expected five wins by the model 1.468.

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

