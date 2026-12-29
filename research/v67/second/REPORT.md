# V67 on finished matches: the second replay

> **Kept as it was, with two known faults.** Every old forecast read today's version of the shots and expected goals, and the replay of whole days chose the pair of the evening before with the football rates of midnight. The repaired replay is in [../REPORT.md](../REPORT.md). The first fault flattered the football calculation by 0.0005 a match. No conclusion below changes because of it, except section 4, "Whole days", which is replaced.

Made 29 December 2026. `replay.py --study` gives `results.json`, `repair.py` gives `repair.json`. Rules: `protocol.json`. The first replay is kept with its fault in [../first/REPORT.md](../first/REPORT.md).

**Everything here is a reconstructed replay, not a V67 result.** The days had been looked at by earlier versions. Of 181,517 results only 3,167 have a genuine time of arrival. The others count as known three hours after kickoff, which is an assumption. Prices carry their genuine receipts. Only records sealed from 30 December 2026 on are independent evidence.

A gain is the difference in log probability of the real score per match. Above zero is better. Ranges are 95%, draw whole Sydney days again, and are widened where several ideas answered one question.

## In short

1. **The leak was real and very small.** It flattered the football calculation by 0.00008 a match (0.00002 to 0.00013) on 105,999 matches. On the 482 doubles nothing changes.
2. **Expired prices were the larger fault.** They changed the named pair of 30 December, and in a replay of whole days only 6 of 24 pairs chosen that way could have been locked.
3. **V67 is about level with V65.** +0.0037 a match (-0.0006 to +0.0066) and the same 37 hits on 482 separate doubles.
4. **No engine, weight, pair rule or line rule is shown to hit more doubles.** The differences are far inside chance.
5. **Nothing tried here moves the forecast.** One new football fact and one correction passed on the long history, but not where V67 chooses its pairs.

## 1. Before and after

| Football calculation, 105,999 matches, 455 days | Log loss |
| --- | --- |
| First replay, with the leak | 2.91812 |
| Repaired | 2.91820 |

* Every forecast moved a little, 5.6% of them by more than 1%, the largest by 23%.
* **The running engine never had this fault.** It learns only what had arrived. Its coefficients had been fitted on leaky inputs, so they were fitted again on clean ones. That was no better (-0.00002, -0.00004 to -0.00001), so the live coefficients stay. The two sets differ by 0.1% in the goal rates at the mean and 1.3% at most.
* Without any measured shots and expected goals the football side would lose 0.0005 a match. Their time of arrival is assumed, so that is the most this assumption can be worth.

## 2. All engines on the same matches

972 matches, 13 to 28 December, an hour before kickoff, only prices a lock accepts, 482 separate doubles. V63 to V65 were fitted on many of these matches, which favours them. V65.1 uses V65's grid, so on a fixed list it equals V65.

| Engine | Log loss | Gain on V65 | Brier | Exact | In five | Doubles hit (line rule in use) |
| --- | --- | --- | --- | --- | --- | --- |
| V63 | 2.9036 | -0.0038 (-0.0058 to -0.0009) | 0.9271 | 12.7% | 48.5% | 36 |
| V64 | 2.8964 | +0.0034 (-0.0021 to +0.0069) | 0.9271 | 13.0% | 48.8% | 37 |
| V65 and V65.1 | 2.8998 | | 0.9271 | 12.7% | 48.5% | 37 |
| V66 | 2.9964 | -0.0966 (-0.1267 to -0.0652) | 0.9354 | 12.4% | 46.0% | 26 |
| V66 + Bookmakers | 2.9125 | -0.0127 (-0.0190 to -0.0064) | 0.9274 | 12.6% | 48.8% | 35 |
| Existing V67 | 2.8961 | +0.0037 (-0.0006 to +0.0067) | 0.9271 | 12.9% | 49.0% | 37 |
| **Repaired V67** | 2.8961 | +0.0037 (-0.0006 to +0.0066) | 0.9271 | 12.9% | 49.0% | 37 |
| V67 football alone | 2.9297 | -0.0299 (-0.0518 to -0.0170) | 0.9300 | 13.1% | 47.5% | 30 |
| V67 bookmakers alone | 2.8958 | +0.0040 (+0.0007 to +0.0065) | 0.9270 | 13.1% | 49.2% | 37 |

37 of 482 is 7.7% (5.6% to 10.4%). The stated chance was 6.6%.

**High scores.** 31.9% of these matches had four goals or more. V67 said 31.5%, V66 26.9%. No engine except V64, V67's bookmakers alone and V67 with 95% bookmakers named the exact score of even one of those 310 matches as its likeliest: a high score is hardly ever the single likeliest one. V67 had it among its five likeliest in 6.8% of them. No high score is forced into a pick, and none is kept out.

**Missing.** 995 matches had all older engines. 23 of them (2.3%) had a team with too little football history for V67.

## 3. The weight

3,279 matches with prices, 41 days, about three hours before kickoff.

| Bookmakers | Log loss | Gain on 90% |
| --- | --- | --- |
| 0% | 2.9739 | -0.0318 (-0.0431 to -0.0227) |
| 40% | 2.9537 | -0.0116 (-0.0167 to -0.0072) |
| 50% | 2.9503 | -0.0082 (-0.0123 to -0.0047) |
| 60% | 2.9475 | -0.0054 (-0.0084 to -0.0028) |
| 70% | 2.9452 | -0.0031 (-0.0051 to -0.0013) |
| 80% | 2.9434 | -0.0013 (-0.0023 to -0.0004) |
| **90%, in use** | 2.9421 | |
| 95% | 2.9417 | +0.0004 (-0.0000 to +0.0009) |
| 100%, the bookmakers' own grid | 2.9421 | -0.0001 (-0.0021 to +0.0017) |

**A weight for each match** from seven signals (number of bookmakers, age of the prices, their disagreement, football history, its uncertainty, disagreement of both sides, the league's own record), fitted each day on earlier days: +0.0001 (-0.0001 to +0.0004) on 2,813 matches. The weights it chose lay between 0.90 and 0.94, and no single signal did better. It now runs as a private trial. Confirmed line-ups and complete absence lists could not be tested, because no old forecast had them.

## 4. Which two matches

41 days. The second column takes five pairs a day without a common match, which says more than one.

| Rule | The day's pair | Five pairs a day | Same pair as in use |
| --- | --- | --- | --- |
| A coverage | 2 of 41 | 16 of 204 | 21 days |
| **B coverage times both discounts, in use** | 4 of 41 | 19 of 204 | 41 |
| C times the chance that the prices last | 1 of 41 | 11 of 205 | 18 |
| D times the stability without any one bookmaker | 1 of 41 | 16 of 204 | 26 |
| E corrected grids | 2 of 41 | 16 of 204 | 22 |

The rule in use did best, and all ranges overlap. When a match was asked for again 30 minutes to 30 hours later, 94.5% of its price lists still counted (4,843 answers). All five rules now name their pair in private each day.

**Whole days at moments that were possible.** 24 days from 6 December, one pair at midnight Sydney from what the archive held then. The archive refreshed prices for other engines, not for V67, and it holds no league names, so cups are in it.

| | Days with a pair | Could be locked | Hits | Expected |
| --- | --- | --- | --- | --- |
| Before: each price at its own receipt | 24 | 6 | 0 | 0.8 |
| Repaired: every price at the cutoff | 17 | 17 | **0** | 1.7 |

At the usual time of the naming, 9 pm two days before, the archive held hardly any price that still counted: the repaired rule had a pair on 6 of 24 days and the earlier one on 12, of which 0 and 3 could be locked (one hit). That is what the new refresh before the naming is for, and only coming days can show how well it works.

**The repaired rule hit none of 17.** With 1.7 expected that happens about one time in six, so it proves nothing either way. It is the most realistic replay there is, and it shows no gain in hits. The repair makes a named pair lockable. It does not make it win more often.

## 5. Which five lines

1,626 separate doubles.

| Rule | Hits | Gained | Lost | Coverage given up |
| --- | --- | --- | --- | --- |
| A five likeliest | 92 (5.7%) | | | |
| **B protected fifth line, in use** | 94 | 2 | 0 | 0.002 points |
| C no score on more than three lines | 98 | 7 | 1 | 0.034 points |
| D underdog win | 92 | 1 | 1 | 0.001 points |
| E best over other weights and bookmakers left out | 92 | 2 | 2 | under 0.001 |
| F best over uncertain goal rates | 93 | 1 | 0 | under 0.001 |

* Rule C is the one to watch. Seven gained against one lost is not enough with five ideas tried.
* The real pair stood 1st to 5th 92 times, 6th to 10th 102, 11th to 20th 141, 21st to 50th 310, later 981.
* Of 1,532 misses 46 had both scores right on different lines, 709 had one score right, 777 none. In 464 one team's goals alone kept a line from winning.
* One score on all five lines happened 28 times and never hit. 1.7 hits were expected, so this is no finding.

## 6. Bias

**The mixture V67 uses shows none.** On 3,279 matches no score or event was off by more than 2.7 standard errors in any of 16 groups: favourites of each strength, home and away, few or many goals, number of bookmakers, age of the prices, time to kickoff. With some 220 comparisons a few beyond two are expected.

**The football calculation alone** has small, certain ones on 105,999 matches:

| | Said | Seen |
| --- | --- | --- |
| Strong home favourites win | 66.0% | 67.8% |
| Strong away favourites win | 61.3% | 63.9% |
| Three goals or more | 49.4% | 50.6% |
| Four goals or more | 28.6% | 29.3% |
| Clean sheet of the away side | 25.3% | 24.3% |
| Draw | 25.3% | 25.6% |
| 0-1 | 8.3% | 7.7% |
| 1-0 | 10.0% | 10.3% |
| Away wins where few goals are expected | 31.0% | 28.2% |

So it does underrate strong favourites, three or more goals and goals against the run, a little. It does not overrate draws, 1-0 or 1-1.

**Corrections**, each fitted on earlier months and tested on later ones, ranges widened for seven ideas:

| | Football alone, 97,785 matches | The mixture in use, 2,304 matches |
| --- | --- | --- |
| Clean sheets | +0.0002 (+0.0001 to +0.0004) | -0.0005 (-0.0015 to +0.0003) |
| All six together | +0.0004 (+0.0001 to +0.0007) | -0.0014 (-0.0036 to +0.0006) |
| Favourites, draws, home, four goals, one goal | none certain | none certain |

The football side has a tenth of the weight, and the mixture got no better. **No correction is applied.**

## 7. New football facts

Each group was added to the equation and walked forward month by month. Ranges are widened for five ideas.

| Group | Known for | Gain, 105,999 matches | Gain where a pair can come from |
| --- | --- | --- | --- |
| Strength of the league a team comes from | 10.6% | +0.0011 (+0.0006 to +0.0016) | +0.0013 (-0.0005 to +0.0039) |
| Last 50 matches | 87.2% | -0.0000 (-0.0002 to +0.0002) | -0.0001 (-0.0008 to +0.0006) |
| Goals after half-time when behind, level or ahead | 95.2% | -0.0000 (-0.0002 to +0.0001) | -0.0002 (-0.0009 to +0.0004) |
| Finishing and goalkeeping against expected goals | 8.7% | -0.0008 (-0.0015 to -0.0002) | -0.0006 (-0.0019 to +0.0007) |

The strength of the league helps where teams of different leagues meet, mostly in cups and after a promotion. Among the 3,279 matches with prices it was known for 5.6%, and the gain there is not certain. V67 chooses league matches only. So it is a candidate and has no weight. The others stay out.

Not tested, because the provider's answers do not hold them or hold too few: set pieces, pressing, coach changes (kept since 28 December), single players' expected goals. Formations, line-ups and absences were tested in the first replay and in `results.json` (+0.0010, -0.0005 to +0.0026 with the real elevens).

## 8. What was carried over unchanged

`results.json` repeats every table of the first report on clean inputs: score distributions, margin removal, half-lives, players, calibration. No conclusion changed. Shin's method on both readings is still the best of the seven ways to read the prices.

## Limits

* Two weeks of matches carry the comparison with the older engines, 41 days the weight.
* At a hit rate near 7% to 10% it takes years to prove one or two points more on doubles.
* The numbers of ideas tried are written beside each table. Together they are more than thirty.
