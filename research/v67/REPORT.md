# V67 on finished matches, every fact from its own receipt

Made 29 December 2026. `replay.py --study` gives `results.json`, `repair.py` gives `repair.json`, `asof.py` gives `asof.json`. Rules: `protocol.json`. Earlier replays are kept with their faults: [first](first/REPORT.md), [second](second/REPORT.md).

**None of this is a V67 result.** Two kinds of replay, never added up:

| | The engine with its clock set back (`asof.py`) | The long replay (`repair.py`) |
| --- | --- | --- |
| Days | 14, from 15 December | 455 without prices, 41 with prices |
| Results, statistics, prices, fixture lists | Each by its genuine receipt | Prices and statistics by their receipt. Of 181,517 results 3,170 have one, the others count three hours after kickoff, which is an assumption |
| What it can show | What V67 would have done on real days | Small differences between forecasts |

In both, the settings had been chosen by people who had seen some of these days. Only records sealed from 30 December 2026 on are independent evidence.

A gain is the difference in log probability of the real score per match. Above zero is better. Ranges are 95%, draw whole Sydney days again, and are widened where several ideas answered one question.

## In short

1. **The second leak was real and small.** Later shots and expected goals had flattered the football calculation by 0.0005 a match (0.0003 to 0.0008).
2. **The running engine never had it**, and its coefficients do not suffer from it. Fitted again on clean inputs they were no better, so they stay.
3. **V67 is about level with V65:** +0.0035 a match (-0.0007 to +0.0064) and the same 37 hits on 482 separate doubles.
4. **34 or 37 hits is the line rule, not the repair.** V63, V64, V65 and V67 all have 3 more with the protected fifth line than with the five likeliest.
5. **On 14 real days V67 locked 14 pairs and hit 2.** 1.2 were expected. With so few the true rate can be anything from 4% to 40%.
6. **No engine, weight, pair rule or line rule is shown to hit more doubles.** Nothing here moves the forecast.

## 1. Before and after

105,880 matches, 455 days.

| Football calculation | Log loss |
| --- | --- |
| Every fact known with its result, in today's version | 2.91828 |
| **Every fact from its own receipt** | 2.91882 |

* The archive received its first statistic on 12 December 2026. Before that the replay now works with goals alone. 16.7% of the forecasts moved by more than 1%, the largest by 45%.
* On the 2,762 matches since 13 December the difference is 0.0007 (-0.0000 to +0.0015).
* **The live coefficients** were fitted on inputs that held later statistics. The same fit on clean inputs: -0.00003 a match (-0.00005 to -0.00002), and since 13 December -0.0001 (-0.0004 to +0.0001). The goal rates differ by 0.5% at the mean and 2.8% at most. The live ones stay.
* 3 results were corrected later. Each now counts with its first version until the correction arrived.

## 2. All engines on the same matches

972 matches, 13 to 28 December, an hour before kickoff, only prices a lock accepts, 482 separate doubles. V63 to V65 were fitted on many of these matches, which favours them. V65.1 uses V65's grid, so on a fixed list it equals V65.

| Engine | Log loss | Gain on V65 | Five likeliest lines | Protected fifth line |
| --- | --- | --- | --- | --- |
| V63 | 2.9036 | -0.0038 (-0.0057 to -0.0009) | 33 | 36 |
| V64 | 2.8964 | +0.0034 (-0.0022 to +0.0069) | 34 | 37 |
| V65 and V65.1 | 2.8998 | | 34 | 37 |
| V66 | 2.9967 | -0.0969 (-0.1271 to -0.0660) | 25 | 26 |
| V66 + Bookmakers | 2.9125 | -0.0128 (-0.0190 to -0.0065) | 33 | 35 |
| V67 before the repair | 2.8961 | +0.0037 (-0.0006 to +0.0066) | 34 | 37 |
| **V67** | 2.8963 | +0.0035 (-0.0007 to +0.0064) | 34 | 37 |
| V67 football alone | 2.9311 | -0.0313 (-0.0526 to -0.0187) | 32 | 31 |
| V67 bookmakers alone | 2.8958 | +0.0040 (+0.0007 to +0.0066) | 35 | 37 |

* 37 of 482 is 7.7% (5.6% to 10.4%).
* **Compare within one column.** The step from 34 to 37 is another way to write the fifth line on the same forecasts.
* 995 matches had all older engines. 23 (2.3%) had a team with too little football history for V67 and are left out for everybody.

## 3. The weight

3,279 matches with prices, 41 days.

| Bookmakers | Log loss | Gain on 90% |
| --- | --- | --- |
| 0% | 2.9762 | -0.0335 (-0.0446 to -0.0244) |
| 40% | 2.9549 | -0.0122 (-0.0172 to -0.0080) |
| 50% | 2.9514 | -0.0087 (-0.0126 to -0.0053) |
| 60% | 2.9484 | -0.0057 (-0.0086 to -0.0032) |
| 70% | 2.9460 | -0.0033 (-0.0052 to -0.0016) |
| 80% | 2.9441 | -0.0014 (-0.0023 to -0.0005) |
| **90%, in use** | 2.9427 | |
| 95% | 2.9422 | +0.0005 (+0.0000 to +0.0010) |
| 100%, the bookmakers' own grid | 2.9422 | +0.0006 (-0.0013 to +0.0023) |

95% touches the edge before the range is widened for eight weights tried, and it hit one double fewer (36). That is no proof.

**A weight for each match** from seven signals, fitted each day on earlier days: +0.0002 (-0.0000 to +0.0004) on 2,813 matches. It chose between 0.90 and 0.94. It stays a private trial, now with numbers fitted on clean inputs. Confirmed line-ups and complete absence lists could not be tested, because no old forecast had them.

## 4. Whole days with the engine's own clock

`asof.py` runs the worker itself in a throwaway folder. Each pass sees what had been received by its moment. The naming uses the football of that evening, the lock that of midnight. Coefficients are fitted on the 117,130 matches known before the first day.

| 14 match days, 15 to 28 December | |
| --- | --- |
| Pair named | 14 |
| Locked as named | 12 |
| Withdrawn, then locked by the automatic route | 2: one match was called off, one pair could not be locked before its deadline |
| Days without a pick | 0 |
| Hits | **2 of 14**, 1.2 expected (95% range 4% to 40%) |

**The three tracks on these days**

| Track | Finished | Hits | Expected |
| --- | --- | --- | --- |
| Football alone, its own pairs | 13 | 0 | 1.5 |
| Bookmakers alone, its own pairs | 13 | 1 | 1.5 |
| Combined | 14 | 2 | 1.2 |
| Football alone **on the combined pairs** | 14 | 3 | |
| Bookmakers alone **on the combined pairs** | 14 | 2 | |

* Football alone and bookmakers alone chose the same pair on 4 of 14 days, all three never.
* Nothing can be concluded from 14 days. The table shows that the machinery works and how the comparison will look.
* **What it cannot give back:** the refresh before a naming did not exist. The middle day had 7 matches with prices that counted at midnight and 30 that football alone could work out. In reality there are more.

This replaces the earlier table of whole days (17 locks, no hit), which had chosen with football rates of midnight, used one moment for every match and no automatic route.

## 5. Which two matches

41 days. The third column takes five pairs a day without a common match, which says more than one.

| Rule | The day's pair | Five pairs a day | Same pair as in use |
| --- | --- | --- | --- |
| A coverage | 3 of 41 | 17 of 204 | 17 days |
| **B coverage times both discounts, in use** | 5 of 41 | 18 of 204 | 41 |
| C times the chance that the prices last | 1 of 41 | 12 of 205 | 14 |
| D times the stability without any one bookmaker | 3 of 41 | 15 of 205 | 26 |
| E corrected grids | 3 of 41 | 17 of 204 | 17 |

All ranges overlap. Every pair of the day is compared, without a shortlist.

## 6. Which five lines

1,626 separate doubles.

| Rule | Hits | Gained | Lost | Coverage given up |
| --- | --- | --- | --- | --- |
| A five likeliest | 93 (5.7%) | | | |
| **B protected fifth line, in use** | 96 | 3 | 0 | 0.001 points |
| C no score on more than three lines | 97 | 6 | 2 | 0.034 points |
| D underdog win | 93 | 1 | 1 | 0.001 points |
| E best over other weights and bookmakers left out | 94 | 3 | 2 | under 0.001 |
| F best over uncertain goal rates | 93 | 0 | 0 | under 0.001 |

* The real pair stood 1st to 5th 93 times, 6th to 10th 98, 11th to 20th 143, 21st to 50th 314, later 978.
* Of the misses 47 had both scores right on different lines, 704 one score right, 779 none. In 458 one team's goals alone kept a line from winning.
* One score on all five lines happened 26 times and never hit. 1.6 hits were expected, so this is no finding.

## 7. Bias and corrections

**The mixture V67 uses shows none.** In 16 groups by favourite, venue, expected goals, number and age of the prices and time to kickoff nothing was off by more than 3.1 standard errors in some 220 comparisons.

**The football calculation alone** has small, certain ones on 105,880 matches: three goals or more said 49.4%, seen 50.7%. Away clean sheet 25.4% and 24.3%. 0-1 8.3% and 7.8%. Strong home favourites win 66.1% and 67.7%. It does not overrate draws, 1-0 or 1-1.

| Correction, tested on later months | Football alone, 97,728 matches | The mixture in use, 2,304 matches |
| --- | --- | --- |
| Clean sheets | +0.0003 (+0.0001 to +0.0004) | -0.0005 (-0.0014 to +0.0003) |
| All six together | +0.0004 (+0.0001 to +0.0007) | -0.0014 (-0.0035 to +0.0007) |
| Favourites, draws, home, four goals, one goal | none certain | none certain |

**No correction is applied**, and no score is forced or banned.

## 8. New football facts

Each group was added to the equation and walked forward month by month. Ranges are widened for five ideas.

| Group | Known for | Gain, 105,880 matches | Gain where a pair can come from |
| --- | --- | --- | --- |
| Strength of the league a team comes from | 10.6% | +0.0011 (+0.0007 to +0.0016) | +0.0014 (-0.0005 to +0.0040) |
| Last 50 matches | 87.2% | +0.0000 (-0.0001 to +0.0002) | -0.0001 (-0.0008 to +0.0006) |
| Goals after half-time when behind, level or ahead | 95.2% | -0.0000 (-0.0002 to +0.0001) | -0.0002 (-0.0009 to +0.0005) |
| Finishing and goalkeeping against expected goals | 0.7% | too few | too few |

The league's strength helps where teams of different leagues meet, mostly in cups. V67 chooses league matches only, and there the gain is not certain. It is a candidate with no weight. Finishing and goalkeeping can only be judged once statistics with genuine receipts have piled up.

**Players and real elevens** need line-ups that nobody had received an hour before kickoff, so that study is a reconstruction and is named so in `results.json`: +0.0010 a match (-0.0005 to +0.0026) with the real elevens of 14,799 matches.

**The groups in use, left out one at a time** (what the football side would lose a match): the team filter 0.0138, the half-life tables 0.0011, form 0.0007 (0.0003 to 0.0011), what is at stake 0.0002 (-0.0000 to +0.0004), rest and congestion 0.0001 (-0.0002 to +0.0003). Shin's method on both readings is still the best of the seven ways to read the prices, and the score distribution in use the best of six.

Not tested, because the provider's answers do not hold them or hold too few: set pieces, pressing, coach changes (kept since 28 December), single players' expected goals.

## Limits

* Two weeks of matches carry the comparison with the older engines, 41 days the weight, 14 days the whole-day replay.
* At a hit rate near 7% to 10% it takes years to prove one or two points more on doubles.
* The numbers of ideas tried are written beside each table. Together they are more than thirty.
