# V51 full-evidence research (generated)

Written 2026-12-22T15:01:11.330361+00:00. Settled games looked at: 3896 (320 big games). Historical research and held-out tests below are NOT genuine predictions; only picks locked before kickoff (section 1) are.

## 1. Genuine pre-kickoff exact five-double records, every version

| Version | Verified | Hits | Hit rate | 95% range | Model expected hits | Note |
| --- | --- | --- | --- | --- | --- | --- |
| V47 pro five (sets) | 16 | 1 | 6% | 1%-28% | 1.79 |  |
| Official daily pair (V48, big games from 11 Dec) | 15 | 0 | 0% | 0%-20% | 1.25 |  |
| V49 challenger | 13 | 0 | 0% | 0%-23% | 1.33 |  |
| V50 big-game double | 11 | 0 | 0% | 0%-26% | 0.75 |  |
| V50 strong-team double | 12 | 1 | 8% | 1%-35% | 0.95 |  |
| V50 Champions League Pro | 1 | 0 | 0% | 0%-79% | 0.06 |  |
| V51 full evidence | 9 | 0 | 0% | 0%-30% | 0.64 |  |
| V8 (original) | 29 | 1 | 3% | 1%-17% |  | matched pairs |
| V25 | 29 | 2 | 7% | 2%-22% |  | matched pairs |
| V45 daily selection | 6 | 1 | 17% | 3%-56% |  |  |
| V47 Exact70 (many lines, a different bet) | 14 | 8 | 57% | 33%-79% | 9.82 | not comparable: covers far more scorelines |

## 2. Sources, weights and the later-days test

Games with at least one extra source: 2699 (big games 320). Training days 2026-11-19 to 2026-12-08, test days 2026-12-09 to 2026-12-22; history half-life 365 days. A source keeps weight only if it was fitted on the training days and made the test days' real scores more likely.

| Source | Settled games with it | Weight / coefficients now | Later-days test |
| --- | --- | --- | --- |
| history | 2596 | 0.000 | kept |
| venue | 2594 | 0.000 | did_not_help_on_test_days |
| form | 2596 | 0.000 | did_not_help_on_test_days |
| elo | 2596 | 0.000 | kept |
| h2h | 2141 | 0.073 | kept |
| xg | 21 | 0.000 | too_few_training_games |
| prediction | 419 | 0.000 | too_few_training_games |
| goal_api | 0 | 0.000 | too_few_training_games |
| xg_provider | 692 | 0.000 | too_few_training_games |
| common | 2541 | 0.000 | did_not_help_on_test_days |
| similar | 2146 | 0.079 | kept |
| injuries | 554 | 0.007 / -0.027 | kept |
| lineups | 9 | 0.000 / 0.000 | too_few_training_games |
| players | 669 | 0.000 / 0.000 | too_few_training_games |
| rest | 2602 | -0.042 / 0.051 | kept |
| draw | 2699 | 0.000 | did_not_help_on_test_days |
| temperature | 2699 | -0.011 | kept |

Test-day gain in log probability of the real score over the market alone: 0.00098 (95% range -0.00043 to 0.00234, 1634 games); big games only: -0.00206 (-0.00844 to 0.00408, 159 games).

## 3. Scoring rules on the test days (lower is better)

| | Log loss | Brier (all scores) | RPS home/draw/away |
| --- | --- | --- | --- |
| market | 2.953 | 0.93228 | 0.20384 |
| v51 | 2.9521 | 0.93221 | 0.20377 |

Most likely score: predicted chance against how often it happened (V51).

| Predicted | Games | Predicted avg | Happened |
| --- | --- | --- | --- |
| 6%-8% | 3 | 7.7% | 0.0% |
| 8%-10% | 108 | 9.5% | 13.0% |
| 10%-12% | 525 | 11.1% | 8.6% |
| 12%-14% | 735 | 13.0% | 12.2% |
| 14%-17% | 223 | 14.8% | 16.1% |
| 17%-100% | 40 | 17.9% | 12.5% |

## 4. Walk-forward (fit on all earlier days, score the next day)

14 days: mean daily gain -0.00025 (95% range -0.00367 to 0.00248); better than the market on 9 of 14 days.

## 4b. Each source on its own and inside the selected set (v5 ablation)

Fitted on the training days, scored on the unseen test days; 95% ranges resample whole days; p-values Holm-corrected over every source tested. 'Meaningful' = range above zero and corrected p below 0.05.

| Source | Alone vs market: gain | 95% range | Holm p | Meaningful | Contribution in selected set |
| --- | --- | --- | --- | --- | --- |
| history | 0.00032 | -0.00062 to 0.00116 | 1.0 | no | 3e-05 (-0.00053 to 0.00067) |
| venue | -1e-05 | -0.00259 to 0.00219 | 1.0 | no |  |
| form | -0.0 | -0.00094 to 0.00058 | 1.0 | no |  |
| elo | -0.0 | -0.00032 to 0.00032 | 1.0 | no | 7e-05 (-0.0003 to 0.00049) |
| h2h | 0.00037 | -1e-05 to 0.00092 | 0.319 | no | 0.00015 (-4e-05 to 0.00046) |
| xg | too few training games (21) | | | |  |
| prediction | too few training games (1) | | | |  |
| goal_api | too few training games (0) | | | |  |
| xg_provider | too few training games (93) | | | |  |
| common | 6e-05 | -0.00014 to 0.00024 | 1.0 | no |  |
| similar | 0.00045 | -0.00025 to 0.001 | 0.99 | no | 0.00012 (-0.00018 to 0.00062) |
| injuries | 2e-05 | -0.0015 to 0.00099 | 1.0 | no | 0.00028 (-0.00085 to 0.00113) |
| lineups | too few training games (0) | | | |  |
| players | too few training games (48) | | | |  |
| rest | 0.00045 | -0.00102 to 0.00175 | 1.0 | no | 0.00048 (-0.00045 to 0.00129) |
| draw | 0.00014 | -0.00095 to 0.00139 | 1.0 | no |  |
| temperature | -0.00011 | -0.00043 to 0.00011 | 1.0 | no | 0.00015 (-0.00033 to 0.00077) |

## 5. By competition (test days, gain over the market)

| Group | Games | Gain | 95% range |
| --- | --- | --- | --- |
| big games | 159 | -0.00206 | -0.00792 to 0.00401 |
| other leagues | 1475 | 0.0013 | 0.0001 to 0.00261 |

## 6. Does a later lock help? (market odds only, same games)

930 games (games whose prices changed between 24h and 40m before kickoff).

| Odds known | Mean log prob of real score | vs 24h |
| --- | --- | --- |
| 24h before | -3.16171 | +0.0 |
| 12h before | -3.13714 | +0.02457 |
| 6h before | -3.13899 | +0.02272 |
| 2h before | -3.13974 | +0.02197 |
| 60m before | -3.13676 | +0.02495 |
| 40m before | -3.1363 | +0.02541 |

One double a day, big games (official rule), test days (12): V51 five won 0 (ten 0), market alone five 0 (ten 0); expected five wins by the model 0.849.
One double a day, every league, test days (14): V51 five won 0 (ten 1), market alone five 0 (ten 1); expected five wins by the model 1.789.

Overlapping pairs are never counted twice: one pick per day.

## 7. Re-check: the newest model on games and doubles already predicted

Re-run after the matches with the newest model: odds and team history only from before each kickoff, weights fitted only on earlier days. Not a locked prediction; never counted in the live hit rates.

| What | Settled | Earlier prediction won | Newest model won |
| --- | --- | --- | --- |
| Exact score, most likely score of each game | 894 | 96 | 97 (market alone 95) |
| Exact score, game in its seven most likely scores | 894 | | 518 |
| Exact five, the very same pairs | 69 | 2 | 3 |
| Exact ten, the very same pairs | 69 | 4 | 5 |
| Its own big-game double each day, five | 27 | | 1 (model expected 1.98) |
| Its own big-game double each day, ten | 27 | | 3 |
| Its own one-game seven scores each day | 30 | | 14 (model expected 19.53) |

