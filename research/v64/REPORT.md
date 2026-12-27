# V64: tests against V63

Made 2026-12-26 23:39 UTC by `python v64_train.py --study`. Rules, periods and where the work departed from them: `protocol.json`. All numbers: `results.json`. A replay is a test on stored data, not a live result. Nothing here changes V63.

A gain is the difference in log probability of the real score, per match. Above zero is better. The range is 95%, resampling whole days. Everton v Sunderland and Fulham v Brighton are left out everywhere.

## V64 against V63, same matches, same moment

| Period | Matches | V63 log loss | V64 log loss | Gain (range) | Verdict |
| --- | --- | --- | --- | --- | --- |
| 13 to 21 December (walk-forward) | 845 | 2.97327 | 2.9711 | +0.0022 (-0.0049 to +0.0083) | too few days to judge (9) |
| 22 to 26 December (final) | 227 | 2.82796 | 2.82268 | +0.0053 (+0.0037 to +0.0068) | too few days to judge (5) |
| both | 1072 | 2.9425 | 2.93967 | +0.0028 (-0.0024 to +0.0075) | not proven |

**The final period is not an untouched test.** Two comparisons made while building V64 included it, and the study was run three times. Only days after 27 December can prove a gain. The first run held a few postponed matches under their original kick-off. They made the training for 15 and 16 December use far too few matches. Those rows are now left out. No setting was changed. First run: +0.0033 (-0.0032 to +0.0099), final +0.0052 (+0.0035 to +0.0067), both +0.0037 (-0.0012 to +0.0087).

The same matches as doubles (same kick-off, paired by fixture number, each match once):

| Period | Doubles | V63 hits (expected) | V64 hits (expected) | Gained / lost by V64 | Middle rank of the real pair, V63 / V64 |
| --- | --- | --- | --- | --- | --- |
| 13 to 21 December (walk-forward) | 359 | 19 (22.9) | 22 (23.4) | 4 / 1 | 78 / 81 |
| 22 to 26 December (final) | 77 | 6 (6.3) | 6 (6.3) | 0 / 0 | 47 / 47 |
| both | 436 | 25 (29.2) | 28 (29.7) | 4 / 1 | 73 / 72 |

## Are high scores, away wins and blanks underrated?

Expected and real number of matches, both periods. A z beyond 2 either way would be a warning.

| Event | Real | V63 expected (z) | V64 expected (z) |
| --- | --- | --- | --- |
| 0-0 | 59 | 74.7 (-1.9) | 77.4 (-2.2) |
| 1-0 | 113 | 96.3 (+1.8) | 99.3 (+1.4) |
| 1-1 | 115 | 123.0 (-0.8) | 122.2 (-0.7) |
| 4 or more goals | 354 | 336.2 (+1.2) | 330.2 (+1.6) |
| a team scores 3 or more | 347 | 352.2 (-0.3) | 346.7 (+0.0) |
| a team scores 4 or more | 140 | 142.4 (-0.2) | 140.3 (-0.0) |
| away team fails to score | 315 | 325.4 (-0.7) | 332.6 (-1.2) |
| away win | 334 | 339.9 (-0.4) | 336.8 (-0.2) |
| away win without conceding | 173 | 176.0 (-0.3) | 176.5 (-0.3) |
| draw | 261 | 264.7 (-0.3) | 264.8 (-0.3) |
| home team fails to score | 232 | 250.7 (-1.4) | 253.9 (-1.6) |
| home win | 477 | 467.4 (+0.6) | 470.4 (+0.4) |
| won by 3 or more | 176 | 179.2 (-0.3) | 178.2 (-0.2) |

| Matches | V63 | V64 |
| --- | --- | --- |
| away side expected 1.75 or more goals | 269 goals, 261.8 expected; 71 wins, 74.8 expected (126 matches) | 264 goals, 255.6 expected; 70 wins, 73.7 expected (122 matches) |
| away side favourite | 606 goals, 593.9 expected; 171 wins, 174.2 expected (355 matches) | 607 goals, 590.9 expected; 171 wins, 174.9 expected (355 matches) |
| away wins called right | 171 of 354 | 171 of 353 |
| home side expected 2 or more goals | 407 goals, 422.0 expected; 119 wins, 121.4 expected (175 matches) | 414 goals, 434.4 expected; 121 wins, 124.8 expected (178 matches) |
| winner called right | 550 of 1072 | 554 of 1072 |

## Which goal model

Team strengths learned from 178,684 matches (8,237 with measured expected goals). Every model was fitted on March to September 2026 and judged on October to 12 December.

| Goal model | Log loss | Gain over plain Poisson |
| --- | --- | --- |
| Poisson | 2.96729 | +0.00000 (+0.00000 to +0.00000) |
| Dixon-Coles | 2.96699 | +0.00030 (-0.00010 to +0.00068) |
| Bivariate Poisson | 2.96724 | +0.00005 (-0.00003 to +0.00011) |
| Negative binomial | 2.96674 | +0.00055 (+0.00007 to +0.00107) |
| Bayesian (uncertain strength) | 2.96667 | +0.00061 (+0.00008 to +0.00119) |
| Negative binomial with Dixon-Coles | 2.96644 | +0.00085 (+0.00027 to +0.00143) |

Used: negative binomial with Dixon-Coles (size 43.7, rho -0.03471).

## Which football evidence

Alone: added to team strength. Beside prices: added once the bookmakers' prices are in, fitted to 12 December and judged 13 to 21 December. Ranges are widened for 12 features. Kept only when both help.

| Evidence | Alone | Beside prices | Kept |
| --- | --- | --- | --- |
| recent form | +0.0017 (+0.0006 to +0.0027), 20,412 matches | -0.0017 (-0.0038 to -0.0002), 1,327 matches | no |
| form at home and away | +0.0012 (+0.0003 to +0.0020), 20,412 matches | -0.0019 (-0.0039 to -0.0007), 1,327 matches | no |
| rest days | +0.0000 (-0.0000 to +0.0001), 20,412 matches | -0.0008 (-0.0051 to +0.0022), 1,327 matches | no |
| matches in 14 days | +0.0001 (-0.0001 to +0.0002), 20,412 matches | +0.0002 (-0.0006 to +0.0008), 1,327 matches | no |
| head to head | +0.0002 (-0.0000 to +0.0004), 20,412 matches | -0.0001 (-0.0008 to +0.0012), 1,327 matches | no |
| shots on target | +0.0054 (+0.0016 to +0.0096), 4,901 matches | -0.0044 (-0.0107 to +0.0054), 495 matches | no |
| goalkeeper: goals against shots faced | +0.0003 (-0.0005 to +0.0009), 4,901 matches | +0.0004 (-0.0026 to +0.0040), 495 matches | no |
| absent regulars in the line-up | +0.0003 (-0.0014 to +0.0022), 8,393 matches | -0.0014 (-0.0116 to +0.0062), 410 matches | no |
| absent goals in the line-up | -0.0001 (-0.0004 to +0.0003), 8,393 matches | +0.0001 (-0.0007 to +0.0021), 410 matches | no |
| goalkeeper changed | +0.0002 (-0.0003 to +0.0006), 8,393 matches | -0.0040 (-0.0136 to +0.0014), 410 matches | no |
| back five or more | +0.0005 (-0.0001 to +0.0010), 8,393 matches | -0.0002 (-0.0013 to +0.0016), 410 matches | no |
| conceding heavily | -0.0001 (-0.0007 to +0.0006), 20,412 matches | +0.0000 (-0.0006 to +0.0008), 1,327 matches | no |

Expected goals and shots on target are part of the team strengths themselves, where they helped. The provider delivers no big-chance counts, and no verified measure of a replacement player's quality, so neither could be tested.

## Sources and weights

| Source | Log loss alone, to 12 December | First weight |
| --- | --- | --- |
| Goal model at bookmakers' goal prices | 2.93542 | 0.69366 |
| Bookmakers' exact scores | 2.94316 | 0.29823 |
| Goal model at V64's team strengths | 2.97459 | 0.06286 |

| Way to remove the bookmaker's margin | Log loss |
| --- | --- |
| power | 2.95125 |
| proportional | 2.97393 |
| shin | 2.94316 |

## Which five lines

On both periods' doubles, with V64's grids.

| Rule | Doubles | Expected hits | Hits | 95% range of the hit rate |
| --- | --- | --- | --- | --- |
| at least one away win when it is 20% or more | 691 | 47.29 | 39 | 4.2% to 7.6% |
| at least one line with 4 or more goals | 691 | 45.27 | 34 | 3.5% to 6.8% |
| five likeliest pairs | 691 | 48.19 | 39 | 4.2% to 7.6% |
| no score of one match on more than 3 lines | 691 | 47.95 | 39 | 4.2% to 7.6% |
| no score on more than 2 lines | 691 | 45.32 | 36 | 3.8% to 7.1% |

The likeliest five are used. Any other rule gives up expected hits.

## 120, 60 or 30 minutes before kick-off

| Forecast | Prices accepted by the time limits, of 1243 | Log loss on 1477 matches | Against 60 minutes |
| --- | --- | --- | --- |
| 120 minutes | 131 | 2.91719 | -0.0017 (-0.0043 to +0.0005) |
| 30 minutes | 765 | 2.91531 | +0.0001 (-0.0000 to +0.0004) |
| 60 minutes | 828 | 2.91546 |  |
