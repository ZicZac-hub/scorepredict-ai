# V65: tests of the combined engine

Made 2026-12-28 01:32 UTC by `python v65_train.py --study`. Rules: `protocol.json`, written before any combination was scored. Numbers: `results.json`. Training matches: `manifest.json`.

**All of this is exploratory.** The days had been looked at when V64 was built, and two forms of the combination were tried. A replay is not a live result. Better accuracy than V63 is **not proven**. It needs fresh days after 28 December 2026.

A gain is the difference in log probability of the real score per match. Above zero is better. Ranges are 95% and resample whole days.

## The combination

1039 matches on 9 days, 2026-12-19 to 2026-12-27. Every day used weights fitted on earlier days.

| Form, in the protocol's order | Gain on V63 | Allowed |
| --- | --- | --- |
| log-linear | -0.0012 (-0.0031 to +0.0019) | no |
| linear | +0.0009 (+0.0004 to +0.0016) | yes |

**Used: linear, 65% V63 and 35% V64.** Drawing whole days again moves V64's share between 10% and 70%, so the exact share is uncertain. On average the combination moves 0.6% of V63's chance mass to other scores.

| Engine | Log loss | Brier | Real score among its five likeliest (expected) |
| --- | --- | --- | --- |
| V63 | 2.92554 | 0.92827 | 514 (508.0) |
| V64 | 2.92265 | 0.92828 | 514 (512.8) |
| V65 | 2.92466 | 0.92826 | 513 (508.7) |
| Exact-score prices alone | 2.92702 | 0.92825 | 514 (509.3) |

| V65 against | Gain | Chance of no gain, corrected for three looks |
| --- | --- | --- |
| V63 | +0.0009 (+0.0004 to +0.0016) | 0.0015 |
| V64 | -0.0020 (-0.0044 to +0.0012) | 0.9042 |
| Exact-score prices alone | +0.0024 (-0.0001 to +0.0044) | 0.0575 |

V64 alone had the lowest log loss on these days, not V65.

### Doubles: same kick-off, paired by fixture number, each match once

| Engine | Hits of 440 | Expected | 95% range of the hit rate |
| --- | --- | --- | --- |
| V63 | 25 | 29.51 | 3.9% to 8.2% |
| V64 | 28 | 29.79 | 4.4% to 9.0% |
| V65 | 27 | 29.53 | 4.2% to 8.8% |
| Prices alone | 28 | 29.58 | 4.4% to 9.0% |

V65 gained 2 and lost 0 hits against V63 and shares 4.91 of 5 lines with it.

Dependence between the two matches: a shared goal climate, fitted on earlier days, changed the joint log probability by -0.0111 (-0.0181 to -0.0047) per pair on 381 later pairs. Strength on all days: -0.02, where 0 is independence. It is not used. The two matches are treated as independent.

### Rejected ideas again

| Rule for the five lines | Hits | Expected |
| --- | --- | --- |
| five likeliest pairs | 27 of 440 | 29.53 |
| no score of one match on more than 3 lines | 31 of 440 | 29.35 |
| at least one away win when it is 20% or more | 26 of 440 | 28.91 |
| at least one line with 4 or more goals | 18 of 440 | 27.86 |
| no score on more than 2 lines | 24 of 440 | 27.65 |

The likeliest five stay: every other rule expects fewer hits. Hit more often in this sample: no score of one match on more than 3 lines. Differences of a few hits are what chance alone produces.

### Low scores, away wins, underdogs, heavy wins

| Event | Real | V63 expected (z) | V65 expected (z) |
| --- | --- | --- | --- |
| home win | 439 | 449.3 (-0.7) | 449.8 (-0.7) |
| draw | 264 | 258.5 (+0.4) | 258.6 (+0.4) |
| away win | 336 | 331.1 (+0.3) | 330.6 (+0.4) |
| away win without conceding | 174 | 171.1 (+0.2) | 171.1 (+0.2) |
| home team fails to score | 239 | 244.0 (-0.4) | 244.4 (-0.4) |
| away team fails to score | 304 | 312.8 (-0.6) | 313.8 (-0.7) |
| 0-0 | 65 | 72.9 (-1.0) | 73.3 (-1.0) |
| 1-0 | 97 | 93.3 (+0.4) | 93.8 (+0.3) |
| 1-1 | 119 | 120.2 (-0.1) | 119.9 (-0.1) |
| a team scores 3 or more | 329 | 338.1 (-0.6) | 337.4 (-0.6) |
| a team scores 4 or more | 131 | 135.0 (-0.4) | 134.8 (-0.4) |
| 4 or more goals | 333 | 323.9 (+0.6) | 323.2 (+0.7) |
| won by 3 or more | 166 | 169.7 (-0.3) | 169.6 (-0.3) |
| 0-1 | 83 | 77.6 (+0.7) | 77.9 (+0.6) |
| either team scores 3 or more | 329 | 338.1 (-0.6) | 337.4 (-0.6) |
| either team scores 4 or more | 131 | 135.0 (-0.4) | 134.8 (-0.4) |
| 5 or more goals | 177 | 165.6 (+1.0) | 165.3 (+1.0) |

* **clear favourites (60% or more)** (218 matches): underdog scores 118 against 122.4 expected, favourite keeps a clean sheet 100 against 95.6 expected, favourite wins 156 against 150.8 expected, underdog goals 187 against 183.8 expected.
* **all matches** (1039 matches): underdog scores 688 against 679.5 expected, favourite keeps a clean sheet 351 against 359.5 expected, favourite wins 532 against 529.4 expected, underdog goals 1146 against 1131.6 expected.

None is more than two standard errors away, so no score is raised or lowered by hand.

## Football ideas

Ranges are widened for 18 ideas. Alone: added to team strength, fitted March to September, judged from October. Beside V65: fitted before 2026-12-23 and judged from that day.

| Idea | Alone | Beside V65 | Used |
| --- | --- | --- | --- |
| attack over the last 5 | +0.0008 (+0.0002 to +0.0013) | -0.0009 (-0.0012 to +0.0001) | no |
| attack over the last 10 | +0.0009 (+0.0005 to +0.0013) | -0.0007 (-0.0091 to +0.0053) | no |
| attack over the last 20 | +0.0004 (+0.0002 to +0.0006) | +0.0003 (-0.0059 to +0.0029) | no |
| attack over the last 50 | -0.0001 (-0.0003 to +0.0001) | +0.0005 (-0.0054 to +0.0031) | no |
| defence over the last 5 | +0.0008 (-0.0002 to +0.0018) | -0.0006 (-0.0057 to +0.0016) | no |
| defence over the last 10 | +0.0009 (-0.0000 to +0.0018) | -0.0027 (-0.0086 to +0.0025) | no |
| defence over the last 20 | +0.0001 (-0.0008 to +0.0010) | -0.0009 (-0.0157 to +0.0032) | no |
| defence over the last 50 | -0.0003 (-0.0011 to +0.0004) | -0.0011 (-0.0053 to +0.0008) | no |
| attack at this venue, last 10 | +0.0003 (+0.0001 to +0.0005) | -0.0003 (-0.0045 to +0.0034) | no |
| defence at this venue, last 10 | -0.0000 (-0.0010 to +0.0008) | +0.0016 (-0.0093 to +0.0037) | no |
| against similar opponents | -0.0001 (-0.0006 to +0.0005) | +0.0009 (-0.0027 to +0.0058) | no |
| finishing: goals against measured xG | -0.0018 (-0.0034 to -0.0002) | too few matches with this input | no |
| corners for and against | +0.0022 (-0.0011 to +0.0055) | -0.0015 (-0.0112 to +0.0022) | no |
| new to this competition | +0.0000 (-0.0005 to +0.0005) | -0.0000 (-0.0000 to -0.0000) | no |
| 4 days' rest or less | -0.0001 (-0.0002 to -0.0000) | -0.0003 (-0.0019 to +0.0014) | no |
| 4 or more matches in 14 days | +0.0001 (-0.0001 to +0.0002) | -0.0003 (-0.0013 to +0.0009) | no |
| head to head | +0.0002 (-0.0000 to +0.0003) | +0.0005 (-0.0100 to +0.0065) | no |
| goals conceded late in the half-time split | -0.0000 (-0.0002 to +0.0001) | -0.0035 (-0.0140 to +0.0001) | no |

## Game states

Second-half goals of 151,740 sides, each compared with what its strength and its own first half led one to expect.

| At half-time a side is | Goals against expectation | Standard error | Before strength is separated | Sides |
| --- | --- | --- | --- | --- |
| behind by 2 or more | 1.045 | 0.0116 | 1.019 | 12,154 |
| behind by 1 | 1.059 | 0.007 | 1.034 | 31,690 |
| level | 0.972 | 0.0046 | 0.954 | 64,052 |
| ahead by 1 | 0.977 | 0.0062 | 1.001 | 31,690 |
| ahead by 2 or more | 1.023 | 0.0093 | 1.112 | 12,154 |

Against its own strength a side that is one behind scores +5.9%, a level side -2.8% and a side two or more ahead +2.3%. The fourth column shows the same numbers when strength is not separated first: they mix the effect of the score with which side is better.

| Model on 22,446 later matches | Log loss |
| --- | --- |
| static goal model | 2.96618 |
| half-time model with score effects | 2.96731 |
| half-time model without them | 2.96789 |
| static model corrected for score effects | 2.96593 |

* Score effects against none: +0.0006 (+0.0002 to +0.0009).
* Correcting the static goal model by them: +0.0003 (-0.0001 to +0.0006).
* Correcting V65's grid by them: +0.0002 (-0.0005 to +0.0014). Live weight: 0.
* Goal minutes: 523 goals from 260 matches with stored events, and 58 red cards. Too few to measure windows after 60 or 75 minutes, first goals or red cards by themselves.
* Simulation against the exact calculation: 40,000 draws, largest difference 0.00223, largest standard error 0.00169.

## Price movement

The move from an earlier moment to one hour before kick-off, by the same bookmakers, added to V65's grid. Judged from 2026-12-23.

| From | Fitted strength | Gain | Matches |
| --- | --- | --- | --- |
| 120 minutes | 0.05 | -0.0000 (-0.0004 to +0.0006) | 391 |
| 360 minutes | 0.05 | -0.0003 (-0.0008 to +0.0009) | 367 |
| 720 minutes | 0.05 | -0.0001 (-0.0007 to +0.0015) | 332 |

Live weight: 0.

## Not available

* **set-piece goals and expected goals from set pieces**: the provider's match statistics have no split by phase of play. Corners are tested instead.
* **counterattacks**: no provider in this project reports them.
* **big chances**: not in the provider's statistics.
* **tactical and manager changes**: coaches are not collected. A change of formation is tested from stored line-ups.
* **substitutions and bench strength**: the bench is not collected. Minutes played show substitutions only after a match.
* **replacement quality**: no verified measure of a replacement player exists here.
* **travel and weather**: not collected.
