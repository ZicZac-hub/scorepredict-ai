# The balanced five: what it gives up and what it takes away

Made on 31 December 2026 with `research/v68/balanced.py`, before V68's first lock. Every number is a **replay** of finished matches, not a live result. The rule and the expected numbers came from the owner before this table was made.

## The rule

The probabilities are not touched. Only the choice among the likeliest pairs of scores changes:

1. In neither match may all five lines need the same result.
2. In neither match may one team stand on zero goals in all five lines.
3. The likeliest five that meet both, with at most two of the five likeliest replaced by pairs ranked 6 to 40.
4. Only if it keeps at least 92.5% of the chance of the five likeliest lines, and at least 5%. Otherwise only point 1, with the same limits. Otherwise rule B as before.
5. A line that "10 or more goals" could outrank is never used. Always five different lines.

## What the replay says

3,432 matches of 43 Sydney days (19 November to 31 December 2026), V67's grid, prices as they stood before each kickoff.

| The best pair of each day (43) | Rule B | Balanced |
| --- | ---: | ---: |
| All five leave one team without a goal | 83.7% | 20.9% |
| All five need one result | 53.5% | 14.0% |
| Stated chance of the five lines | 11.56% | 11.22% |
| Won | 4 | 5 |
| Expected from the stated chances | 5.0 | 4.8 |

The rule could be met in full on 34 of the 43 days, for the result alone on 3, and not at all on 6.

| More doubles, for a larger count | Doubles | Rule B won | Balanced won | Gained | Lost |
| --- | ---: | ---: | ---: | ---: | ---: |
| Five best pairs of each day | 214 | 19 | 20 | 4 | 3 |
| All matches paired by kickoff | 1,702 | 101 | 100 | 4 | 5 |

**The hits are level.** The rule makes the lines less one-sided. It is not shown to win more often, and it states a slightly lower chance, 0.34 points on the day's best pair. This agrees with what the owner expected (84% to 21%, 11.6% to 11.2%, hits about level).

## What V68 does with it

From its first locked day, 1 January 2027, V68 issues this rule (`v68-protocol-2`). Rule B and rule H are worked out on the same pair, saved inside the same sealed decision and counted apart. The numbers above are never added to the live record.
