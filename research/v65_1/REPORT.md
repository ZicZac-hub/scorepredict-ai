# V65.1: tests on finished matches

Made 2026-12-28 12:39 UTC by `python v65_1_research.py --study`. Rules and departures from them: `protocol.json`. Numbers: `results.json`.

**Every number here is a replay of days that had been looked at before. None of it is a V65.1 result, and none proves a better hit rate.**

2384 matches had prices that a lock accepts. 943 of them had both engines' grids; 528 on 7 days were judged with everything fitted on earlier days. Beside V64's grid alone 1599 matches on 19 days could be judged. A result counted from the moment it was received; for 1165 archive matches without a stored time it was taken as known 135 minutes after kickoff. For 1175 archive matches only the bookmaker's own time could be checked.

Statistics and line-ups of earlier matches count as known once those matches were over, also where the project fetched them later. A match's own line-up is the published eleven, which is out about an hour before kickoff, so any gain of block C would be an upper limit for the last stage.

A gain is the difference in log probability of the real score per match. Above zero is better. Ranges draw whole days again and are widened for 13 ideas.

## Ideas for the grid

| Idea | Beside V65 | Beside V64, more matches | Adopted |
| --- | --- | --- | --- |
| A team strength | -0.0051 (-0.0231 to +0.0265) | -0.0056 (-0.0158 to +0.0038) | no |
| B expected goals | -0.0021 (-0.0092 to +0.0018) | -0.0015 (-0.0037 to +0.0003) | no |
| C players | -0.0029 (-0.0121 to +0.0049) | -0.0040 (-0.0104 to +0.0032) | no |
| D tactics | -0.0087 (-0.0324 to +0.0069) | -0.0027 (-0.0106 to +0.0040) | no |
| E fatigue | -0.0060 (-0.0190 to +0.0016) | -0.0060 (-0.0186 to +0.0043) | no |
| F importance | -0.0033 (-0.0066 to +0.0032) | -0.0020 (-0.0071 to +0.0023) | no |
| A to F together | -0.0232 (-0.0478 to -0.0050) | -0.0234 (-0.0471 to -0.0095) | no |
| 40% V63, 60% V64 | +0.0024 (+0.0002 to +0.0054) | cannot be tried | no |
| A to F, coefficients from the long history | +0.0001 (-0.0010 to +0.0005) | +0.0005 (-0.0003 to +0.0014) | no |
| each competition's goal level, pooled | +0.0018 (-0.0052 to +0.0147) | -0.0008 (-0.0057 to +0.0028) | no |
| fitted pool of four parts | +0.0000 (-0.0031 to +0.0019) | cannot be tried | no |
| one fitted sharpness | -0.0008 (-0.0032 to +0.0007) | -0.0012 (-0.0040 to +0.0018) | no |
| capped prices left out | +0.0006 (+0.0001 to +0.0015) | +0.0003 (-0.0017 to +0.0015) | no |

Adopted into the main arm: none.

### Does the football intelligence know anything?

Each block added to V64's team strengths, without any price. Fitted March to September, judged from October. Ranges are widened for seven looks.

| Block | Gain | Matches |
| --- | --- | --- |
| A team strength | +0.0033 (+0.0017 to +0.0049) | 23,030 |
| B expected goals | +0.0016 (-0.0020 to +0.0051) | 5,552 |
| C players | +0.0003 (-0.0022 to +0.0025) | 8,901 |
| D tactics | +0.0006 (-0.0002 to +0.0014) | 21,838 |
| E fatigue | -0.0000 (-0.0007 to +0.0006) | 23,030 |
| F importance | +0.0002 (-0.0002 to +0.0007) | 23,022 |
| A to F together | +0.0032 (+0.0013 to +0.0053) | 23,030 |

Beside the prices the best common strength of all blocks was 4% to 15% on V64's grid and 1% to 6% on V65's. Zero means the prices already hold all of it, 100% none of it.

Share of values that were known:

| Block | Matches of both engines | All priced matches |
| --- | --- | --- |
| A team strength | 99% | 98% |
| B expected goals | 36% | 26% |
| C players | 21% | 22% |
| D tactics | 63% | 61% |
| E fatigue | 100% | 100% |
| F importance | 61% | 60% |

## Five lines on the same doubles

Same kickoff, paired by fixture number, each match once.

| Rule | Hits | Expected | Won against V65 | Lost | Chance of such a split | Lines shared | Joint log loss |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A team strength | 9 of 210 | 15.09 | 3 | 4 | 1.0 | 4.01 | 5.67494 |
| B expected goals | 10 of 210 | 14.82 | 0 | 0 | 1.0 | 4.886 | 5.67216 |
| C players | 10 of 210 | 14.68 | 1 | 1 | 1.0 | 4.81 | 5.67509 |
| D tactics | 9 of 210 | 14.72 | 1 | 2 | 1.0 | 4.2 | 5.67552 |
| E fatigue | 11 of 210 | 14.64 | 3 | 2 | 1.0 | 4.414 | 5.68481 |
| F importance | 8 of 210 | 14.33 | 0 | 2 | 0.5 | 4.605 | 5.68038 |
| A to F together | 10 of 210 | 14.91 | 4 | 4 | 1.0 | 3.5 | 5.70858 |
| 40% V63, 60% V64 | 11 of 210 | 14.91 | 1 | 0 | 1.0 | 4.9 | 5.66605 |
| A to F, coefficients from the long history | 10 of 210 | 14.82 | 0 | 0 | 1.0 | 4.952 | 5.66938 |
| V65, no score on more than three lines | 13 of 210 | 14.75 | 3 | 0 | 0.25 | 4.581 | 5.66959 |
| V65: 65% V63, 35% V64 | 10 of 210 | 14.84 | 0 | 0 | 1.0 | 5.0 | 5.66959 |
| each competition's goal level, pooled | 12 of 210 | 14.86 | 2 | 0 | 0.5 | 4.652 | 5.67045 |
| exact-score prices alone | 9 of 210 | 14.49 | 0 | 1 | 1.0 | 4.59 | 5.79075 |
| fitted pool of four parts | 11 of 210 | 14.97 | 1 | 0 | 1.0 | 4.938 | 5.66907 |
| one fitted sharpness | 10 of 210 | 14.9 | 0 | 0 | 1.0 | 5.0 | 5.67098 |
| capped prices left out | 10 of 210 | 14.86 | 0 | 0 | 1.0 | 4.938 | 5.66891 |
| V63 | 10 of 210 | 14.75 | 0 | 0 | 1.0 | 4.876 | 5.67587 |
| V64 | 11 of 210 | 15.03 | 1 | 0 | 1.0 | 4.781 | 5.66178 |

More doubles, with V64's grid as the base:

| Rule | Hits | Expected | Won against V64 | Lost | Chance of such a split | Lines shared | Joint log loss |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A team strength | 34 of 663 | 46.41 | 4 | 6 | 0.7539 | 4.204 | 5.80896 |
| B expected goals | 36 of 663 | 46.79 | 1 | 1 | 1.0 | 4.869 | 5.8023 |
| C players | 39 of 663 | 46.94 | 5 | 2 | 0.4531 | 4.641 | 5.80843 |
| D tactics | 38 of 663 | 46.89 | 5 | 3 | 0.7266 | 4.46 | 5.80451 |
| E fatigue | 39 of 663 | 43.66 | 7 | 4 | 0.5488 | 4.16 | 5.81079 |
| F importance | 34 of 663 | 45.9 | 2 | 4 | 0.6875 | 4.688 | 5.80401 |
| A to F together | 43 of 663 | 43.85 | 13 | 6 | 0.1671 | 3.647 | 5.84706 |
| A to F, coefficients from the long history | 36 of 663 | 46.53 | 2 | 2 | 1.0 | 4.863 | 5.79763 |
| V64, no score on more than three lines | 39 of 663 | 46.5 | 5 | 2 | 0.4531 | 4.602 | 5.79877 |
| V64, fitted on earlier days | 36 of 663 | 46.76 | 0 | 0 | 1.0 | 5.0 | 5.79877 |
| each competition's goal level, pooled | 36 of 663 | 46.5 | 4 | 4 | 1.0 | 4.594 | 5.80055 |
| one fitted sharpness | 36 of 663 | 44.22 | 0 | 0 | 1.0 | 5.0 | 5.80203 |
| capped prices left out | 38 of 663 | 46.95 | 2 | 0 | 0.5 | 4.857 | 5.79864 |

The limit of three gives up 0.045 percentage points of chance per double.

## Where the real pair of scores stood

V65's grid, 210 of them:

| Rank | Real | Expected | z |
| --- | --- | --- | --- |
| 1 to 5 | 10 | 14.8 | -1.3 |
| 6 to 10 | 19 | 12.0 | +2.1 |
| 11 to 20 | 21 | 19.7 | +0.3 |
| 21 to 50 | 45 | 40.8 | +0.7 |
| 51 to 100 | 48 | 39.6 | +1.5 |
| 101 to 10000 | 67 | 82.9 | -2.2 |

Of 200 misses 87 had neither real score on any line, 104 had one, and 9 had both but not on the same line.

V64's grid, more doubles, 663 of them:

| Rank | Real | Expected | z |
| --- | --- | --- | --- |
| 1 to 5 | 36 | 46.8 | -1.6 |
| 6 to 10 | 40 | 37.8 | +0.4 |
| 11 to 20 | 65 | 62.4 | +0.3 |
| 21 to 50 | 142 | 131.0 | +1.1 |
| 51 to 100 | 128 | 127.9 | +0.0 |
| 101 to 10000 | 252 | 256.8 | -0.4 |

Of 627 misses 308 had neither real score on any line, 301 had one, and 18 had both but not on the same line.

## Which two matches

| Rule | Best pair a day | Best three | Best six | Average chance of the best | Days with another best pair |
| --- | --- | --- | --- | --- | --- |
| the 14 most concentrated, ranked with the reliability discounts (V65) | 1 of 15 (1.85 expected) | 4 of 45 (4.94 expected) | 8 of 87 (8.6 expected) | 12.35% | 0 |
| every match, same ranking | 1 of 15 (1.85 expected) | 3 of 45 (4.93 expected) | 7 of 87 (8.56 expected) | 12.35% | 0 |
| every match, coverage alone | 1 of 15 (1.86 expected) | 4 of 45 (4.98 expected) | 9 of 86 (8.58 expected) | 12.42% | 3 |

Adopted for V65.1's own pair: every match, same ranking, every match, coverage alone.

## When the forecast is made

188 matches on 15 days had accepted prices at all three moments.

| Moment | Log loss | Hits | Expected |
| --- | --- | --- | --- |
| 25 minutes | 2.82026 | 7 of 66 | 4.9 |
| 60 minutes | 2.82026 | 7 of 66 | 4.9 |
| midnight | 2.81981 | 6 of 66 | 4.89 |

60 minutes against midnight: -0.0005 (-0.0042 to +0.0053). 25 against 60 minutes: +0.0000 (+0.0000 to +0.0000). Refused or impossible: 25 minutes: prices refused 259, midnight: kickoff too soon after midnight 107, midnight: prices refused 870.

The 25-minute grid equals the 60-minute one wherever both exist: the collector stores no newer prices in the last hour except for the official pair. A later stage can only help when fresh prices or line-ups reach it.

## Possible elevens

Each older eleven counts 0.6 times the next newer one: the smallest squared error of 374,438 chances to start before October. On 386,257 later ones the best was close to it, not the same.

## Not collected, so not used

* **big chances, set-piece goals and counterattacks**: not in the provider's statistics.
* **coach changes and bench strength**: kept from 28 December 2026 on (v51_sources._match_context). Too few matches to test yet.
* **defensive errors leading to shots**: not in the provider's statistics.
* **expected playing minutes**: no source publishes them. Regular starters stand in.
* **international duty**: national-team call-ups are not collected.
* **neutral venues and derbies**: not marked by the provider. Club friendlies are treated as neutral.
* **non-penalty expected goals**: the provider gives one expected-goals total per side, penalties included.
* **penalty and set-piece takers**: not named by the provider before a match.
* **pressing, defensive depth, width, passing tempo and aerial duels**: not in the provider's statistics.
* **red-card effects**: minutes of red cards exist for a few hundred matches only (research/v65/REPORT.md).
* **travel distance, time zones, altitude and pitch**: the ground's name and city are kept from 28 December 2026 on. No coordinates are stored.
* **weather**: no archive of forecasts made before kickoff exists here, and a later weather report would be hindsight.
