# What the past says about combining V65, V66 and V67

Made on 30 December 2026 with `research/v68/engines_study.py`. Every number is a **replay** of finished matches with only what had been received one hour before each kickoff. None of it is a live result. Earlier studies had already looked at most of these days, so it is weaker evidence than fresh days. The plan was written before the tables (`protocol.json`). One change came after a first look and is named there: the strength of the prior is chosen on earlier days instead of being fixed.

The whole table is in `results.json`.

## In one paragraph

A double with five exact-score lines wins about one day in ten with any of these engines. V67 forecasts single matches a little better than V65. Combining the three engines is about level with V65 and slightly behind V67. No way of writing the five lines, no agreement rule and no evidence rule has been shown to win more often. What helped most was comparing more matches. Nothing here comes near 70%.

## The engines on the same matches

1,120 matches of 18 days had all three forecasts. 717 matches on 10 later days were used for the test. Lower log loss is better.

| Forecast | Log loss | Real score in its five | Better than V65 by (whole days redrawn) |
| --- | ---: | ---: | --- |
| V64 | 2.8635 | 52.4% | +0.0058 (+0.0031 to +0.0093) |
| Bookmakers alone | 2.8637 | 53.0% | +0.0057 (+0.0032 to +0.0092) |
| V67 | 2.8637 | 52.6% | +0.0056 (+0.0034 to +0.0087) |
| **V68, the combination** | 2.8667 | 52.3% | +0.0027 (-0.0008 to +0.0060) |
| V65 | 2.8693 | 52.3% | |
| V63 | 2.8739 | 52.2% | -0.0046 (-0.0070 to -0.0029) |
| V66 + Bookmakers | 2.8790 | 52.0% | -0.0097 (-0.0202 to +0.0024) |
| V66 | 2.9444 | 49.2% | -0.0750 (-0.1052 to -0.0276) |

V68 was worse than V67 by 0.0029 (0.0006 to 0.0062). Its shares were still moving from their start to V67 during those days. With the shares now in use, 92.1% V67, 7.5% V65 and 0.4% V66, V68 is nearly V67 with a choice from every match.

**The engines are not three opinions.** The errors of V65 and V67 go together at 0.998, because both read the same bookmakers. The three are worth about 1.1 separate opinions.

**V66 costs accuracy.** On 3,372 matches a tenth of V66 made the forecast worse by 0.0015 (0.0001 to 0.0029).

## Doubles

355 separate doubles of two matches of the same day, five lines with the protected fifth:

| | Won | Expected |
| --- | ---: | ---: |
| V65 | 31 | 25.2 |
| V67 | 31 | 24.2 |
| V68 | 30 | 24.4 |

One pair decides between them, so nobody is ahead. The best pair of each day won 1 of 10 for V68 and V67 and 0 of 10 for V65, with 1.3 expected for each. That is far too little to compare.

On the longer history, with V67's grid, the best pair of the day won 4 of 42 (4.8 expected), and the five best pairs 18 of 209 (20.1 expected). **A realistic rate is 8 to 12 in 100 days.**

## What helped, what did not

| Question | Finding | What V68 does |
| --- | --- | --- |
| A shortlist of 14 matches | The best pair says 9.0% from 14 matches and 10.6% from 48. It won 9.6% and 11.5% | Compares every pair of every match |
| Less trust without an injury list | 1,779 such matches came in 1.01 times as often as said (0.96 to 1.06) | Takes nothing off |
| Less trust with 3 or 4 bookmakers | 1.01 times as often as said | Takes nothing off |
| Less trust when football and prices differ by 10 to 25 points | 1.02 times | Takes nothing off |
| Prices less than an hour old | 1.17 times (1.03 to 1.30), 228 matches | Asks for old prices again just before the lock |
| Forecast in the last hour instead of six hours before | +0.0011 a match (-0.0003 to +0.0024) | Keeps later moments as separate tracks |
| Shares that change with the evidence | -0.00002 a match | One set of shares, worked out again when an engine is missing |
| Leaving artificial highest prices out | +0.0003 a match (-0.0012 to +0.0016), 96 hits instead of 99 of 1,672 | Names them, changes nothing |
| Lines shared by all three engines | No clear pattern. Few doubles in each group | Counts it, gives it no weight |

**The five lines**, 1,672 separate doubles:

| Way | Won | Gained | Lost | p after correction |
| --- | ---: | ---: | ---: | ---: |
| A: the five likeliest | 96 | | | |
| B: V65's protected fifth line, 95% kept | 99 | 3 | 0 | 1.00 |
| B with 92.5% or 90% kept | 100 | 4 | 0 | 1.00 |
| H: all five chosen together without one shared result | 102 | 6 | 0 | 0.37 |

H looks best on separate doubles, but on the five best pairs of each day it won 6 of 50 and A won 8. Nothing is proven. V68 issues B with 95% and shows H as the "alternative five", counted apart.

**Where the real pair stood** in the 355 doubles: 28 in the first five, 24 at 6 to 10, 41 at 11 to 20, 262 later. Ten misses had both scores on different lines.

## Every finished day, one by one

Added on 31 December 2026. V68's first rule (`v68-protocol-1`, line rule B) on each day: the best pair of all matches, five lines, graded. Since the same day V68 writes its lines by the balanced rule (`BALANCED.md`), so these are not the lines it would issue now. For 13 to 30 December each match is frozen one hour before its own kickoff, not at midnight. 31 December is the released V68, whole, at its real lock time. The shares were fitted on these same days, so this flatters V68 a little. With shares fitted only on earlier days it won 1 of 18 instead of 2 of 18.

| Day | Matches | Match A | Match B | Five lines | Said | Real scores | Result | Rank of the real pair |
| --- | ---: | --- | --- | --- | ---: | --- | --- | ---: |
| 13 Dec | 14 | Montedio Yamagata v Vanraure Hachinohe | Pyunik Yerevan v Syunik | 1-1 & 2-0, 1-1 & 3-0, 1-0 & 2-0, 1-1 & 1-0, 1-0 & 3-0 | 7.4% | 0-1 & 4-1 | lost | 69 |
| 14 Dec | 34 | Sunderland v Nottingham Forest | Gandzasar v FC Noah | 0-1 & 0-3, 1-1 & 0-3, 0-1 & 0-2, 1-1 & 0-2, 0-1 & 0-4 | 8.9% | 2-2 & 1-3 | lost | 110 |
| 15 Dec | 18 | Ben Aknoun v MC Alger | Smouha SC v Zamalek SC | 0-1 & 0-1, 0-1 & 0-0, 0-1 & 1-1, 0-0 & 0-1, 0-0 & 0-0 | 12.2% | 0-0 & 1-0 | lost | 11 |
| 16 Dec | 11 | El Gouna FC v Abu Qair Semad | Omonia Aradippou v Omonia Nicosia | 1-1 & 0-2, 1-0 & 0-2, 0-0 & 0-2, 1-1 & 0-3, 0-1 & 0-2 | 8.5% | 1-1 & 2-2 | lost | 72 |
| 17 Dec | 7 | Kahraba Ismailia v Dayrout | Pharco v Tanta SC | 2-0 & 1-0, 1-0 & 1-0, 2-0 & 0-0, 1-0 & 0-0, 3-0 & 1-0 | 13.0% | 3-0 & 0-0 | lost | 7 |
| 18 Dec | 30 | Kauno Žalgiris v SC Freiburg | Tersana v Ismaily SC | 0-2 & 1-0, 0-2 & 0-0, 0-1 & 1-0, 0-3 & 1-0, 0-1 & 0-0 | 12.2% | 0-3 & 1-0 | **won** | 4 |
| 19 Dec | 60 | Konyaspor v Eyüpspor | Sidama Bunna v Mebrat Hayl | 2-0 & 0-0, 1-0 & 0-0, 2-0 & 1-0, 1-0 & 1-0, 3-0 & 0-0 | 11.9% | 1-0 & 1-1 | lost | 10 |
| 20 Dec | 229 | ES Metlaoui v CA Bizertin | JS El Biar v US Biskra | 0-0 & 1-0, 1-0 & 1-0, 1-1 & 1-0, 0-1 & 1-0, 0-0 & 0-0 | 12.7% | 0-1 & 0-1 | lost | 27 |
| 21 Dec | 105 | Progrès Sakiet Eddaïer v US Ben Guerdane | Ethiopia Nigd Bank v Hadiya Hosaena | 0-0 & 0-0, 0-0 & 1-0, 1-0 & 0-0, 1-0 & 1-0, 1-1 & 0-0 | 13.6% | 0-1 & 0-0 | lost | 9 |
| 22 Dec | 32 | Negelle Arsi v Welwalo Adigrat Uni | Universitatea Craiova v Oţelul | 1-0 & 2-0, 0-0 & 2-0, 1-0 & 1-0, 1-0 & 3-0, 1-1 & 2-0 | 10.9% | 2-0 & 6-0 | lost | 141 |
| 23 Dec | 31 | ES Tunis v ES Zarzis | CR Belouizdad v JS Kabylie | 2-0 & 1-0, 1-0 & 1-0, 2-0 & 0-0, 1-0 & 0-0, 3-0 & 1-0 | 12.5% | 3-0 & 1-1 | lost | 12 |
| 24 Dec | 45 | AS Marsa v Club Africain | Haras El Hodood v Maleyet Kafr El Zayiat | 0-0 & 0-0, 0-0 & 1-0, 0-1 & 0-0, 0-1 & 1-0, 1-1 & 0-0 | 14.2% | 0-1 & 0-1 | lost | 12 |
| 25 Dec | 41 | SONABEL v Douanes | Dayrout v Tersana | 0-0 & 0-1, 1-0 & 0-1, 1-1 & 0-1, 0-1 & 0-1, 0-0 & 0-2 | 13.4% | 2-0 & 1-2 | lost | 51 |
| 26 Dec | 64 | CA Bizertin v Progrès Sakiet Eddaïer | Khroub v Nrb Beni Oulbene | 0-0 & 1-0, 1-0 & 1-0, 1-1 & 1-0, 0-1 & 1-0, 0-0 & 0-0 | 14.6% | 0-0 & 3-1 | lost | 43 |
| 27 Dec | 199 | Derby Academie v Onze Créateurs | Ethiopia Nigd Bank v Welayta Dicha | 1-0 & 0-0, 1-0 & 0-1, 0-0 & 0-0, 0-0 & 0-1, 1-0 & 1-1 | 14.2% | 3-1 & 1-0 | lost | 80 |
| 28 Dec | 52 | Club Africain v CS Hammam-Lif | Jaraaf v Génération Foot | 1-0 & 0-0, 1-0 & 1-0, 2-0 & 0-0, 2-0 & 1-0, 1-0 & 0-1 | 14.4% | 2-1 & 1-0 | lost | 19 |
| 29 Dec | 67 | El Gouna FC v Ghazl El Mehalla | El Mokawloon v Abu Qair Semad | 0-0 & 1-0, 1-1 & 1-0, 0-0 & 0-0, 0-0 & 1-1, 0-1 & 1-0 | 10.8% | 0-1 & 1-0 | **won** | 5 |
| 30 Dec | 81 | Masr v Smouha SC | MC Alger v JS Saoura | 1-0 & 1-0, 0-0 & 1-0, 1-1 & 1-0, 1-0 & 2-0, 0-0 & 2-0 | 13.5% | 1-0 & 3-3 | lost | 240 |
| 31 Dec | 54 | Naft v Al Zawra'a | CR Belouizdad v CS Constantine | 0-0 & 1-0, 0-1 & 1-0, 0-0 & 2-0, 1-1 & 1-0, 0-1 & 2-0 | 12.1% | 1-2 & 1-1 | lost | 41 |

**2 of 19 won, 2.3 expected.** Under the same rule on the first 18 days: V67, V64 and the bookmakers alone 2 each, V65 and V63 1 each, V66 none. Such small numbers rank nobody.

The released V68 was also run whole at the real lock of 30 December: the same pair as in the table, and it lost. V65's real official double won that day, and lost on 29 and 31 December.

## What this cannot say

- 18 days with all three engines are little. The ranges are wide and most include no difference.
- V65 cannot be rebuilt before 13 December 2026, because its inputs were not stored.
- To show 12% against 10% takes about 3,800 days. To show 20% against 10% takes about 200.
- A chance that is stated right does not make a win likely. Most days lose.
