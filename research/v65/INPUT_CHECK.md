# V65: input check and six new ideas, evening of 28 December 2026

All of this is exploratory: these days had been looked at before. A replay is not a live result. A gain is the difference in log probability of the real score per match, above zero is better, ranges are 95% and resample whole days.

## 1. The fit and the register read other prices than the lock

`v65_train` and the register took the price grid of the frozen match forecast (`v50.smoothed`). A lock takes the plain consensus of the accepted lists (`v62_prices.consensus`). They differ by about 4% of the chance mass on locked matches.

| On the lock's own prices, 528 matches, 21 to 27 December | Log loss | Real score among its five likeliest |
| --- | --- | --- |
| V63 | 2.86263 | 275 |
| V65, 65% V63 and 35% V64 | 2.85807 | 276 |
| 50% and 50% | 2.85644 | 276 |
| 35% and 65% | 2.85497 | 276 |
| V64 alone | 2.85213 | 276 |

V65's own fit gives a linear V64 share of 60% (range 20% to 95%). The gain of a larger share comes from rare scores, to which the plain price consensus gives almost no chance when few bookmakers list them. Such scores are never among five lines. On 1,039 matches from 19 December on, 35/65 was +0.0025 on 65/35 with a range of -0.0005 to +0.0047. On 440 replayed doubles 65/35 had 28 hits and V64 alone 28.

**Decision:** weights unchanged. The register's rule for new weights is 28 fresh days with a range above zero. A 40/60 challenger is compared from now on.

## 2. Six ideas, rules written before the first result

An idea needed a range above zero, corrected for six ideas, on V65 (1,039 matches from 19 December) and on V64 (3,405 matches from 1 December).

| Idea | V64, 3,405 matches | V65, 1,039 matches | Used |
| --- | --- | --- | --- |
| bookmakers weighted by their earlier accuracy | -0.0005 (-0.0016 to +0.0006) | -0.0007 (-0.0013 to -0.0005) | no |
| mean of the bookmakers' lists | -0.0002 (-0.0013 to +0.0008) | -0.0005 (-0.0011 to -0.0003) | no |
| geometric mean of the lists | +0.0003 (-0.0004 to +0.0009) | -0.0003 (-0.0008 to -0.0000) | no |
| each league's own goal level | -0.0003 (-0.0022 to +0.0008) | 0.0000 | no |
| 0-0, 1-0, 0-1 and 1-1 raised or lowered | -0.0007 (-0.0014 to +0.0002) | -0.0009 (-0.0021 to +0.0012) | no |
| tight matches sharper or flatter | -0.0003 (-0.0012 to +0.0007) | -0.0002 (-0.0013 to +0.0014) | no |

The table shows uncorrected ranges. These were run on the smoothed inputs, before section 1 was found.

## 3. Capped prices, found while testing the first idea

1xbet, BetVictor and William Hill give many unlikely scores one same highest price (1xbet: 121 scores, at most 100). That is a limit, not an estimate. Leaving such prices out made V64's exact-score consensus better where few bookmakers price a match: +0.0277 (+0.0206 to +0.0372) with three and +0.0239 (+0.0153 to +0.0341) with four, on 1,142 matches. V64's whole forecast gained +0.0007 (-0.0006 to +0.0019) and V65 nothing measurable with either half corrected. This idea came after the results were seen. **Not used**, worth a fresh test.

## 4. Are V65's estimates right on the matches it likes?

V64 on the matches of 27 days, the most concentrated of each day paired, five lines each:

| Pairs a day | Hits | Expected | Average estimate |
| --- | --- | --- | --- |
| the best one | 4 of 27 | 3.8 | 14.1% |
| three | 9 of 81 | 10.2 | 12.6% |
| six | 18 of 162 | 18.5 | 11.4% |

V65 on nine days: 0 of 9 (1.2 expected), 4 of 27 (3.3) and 8 of 54 (6.0). In the tightest tenth of 3,405 matches 0-0 came 46 times against 45.2 expected. The estimates are honest on low-scoring matches. They need no correction, and they also say how often such a pair loses.
