# V67, the testing engine beside the official one

V67 makes one test pick a day: two matches, five exact-score lines. V65 stays the official engine. V67 reads no pick, forecast or shortlist of another engine and writes only below `data/v67`.

**It is not shown to hit more often than V65.** On finished matches the mixture it uses, 10% football and 90% bookmakers, was about level with V65: 37 hits each on 482 separate doubles. The numbers are in [research/v67/REPORT.md](research/v67/REPORT.md).

```mermaid
flowchart TD
  R[Results, fixture lists, statistics] --> F[Football calculation]
  P[Raw bookmaker prices] --> M[Bookmaker calculation]
  F --> C[One combined grid per match]
  M --> C
  C --> A[Every pair of the day]
  A --> N[Two matches named, two days before]
  N --> L[Midnight Sydney: both calculations again, five lines locked]
  L --> V[Checked by separate code]
  V --> D[One V67 card]
  D --> G[Verified 90-minute results]
  G --> S[Grade, review, running record]
  L -.-> T[120, 60, 30 and 25 minutes before: research only]
```

## The two calculations

| | Football (`v67_football.py`) | Bookmakers (`v67_market.py`) |
| --- | --- | --- |
| Reads | Verified results, half-time scores, measured shots and expected goals, fixture lists | Exact-score, win/draw/win, goal-line and both-teams-to-score prices |
| Never reads | A price, or anything of another engine | A team name, result, player or model |
| Method | A Bayesian attack and defence for every team, rates with 90-day, 365-day and no forgetting, form against expectation, rest, what is at stake. One fitted equation for both sides | Shin's margin removal on every list. The middle of the exact-score lists and the goal rates of the other markets, mixed half and half |
| Gives | Every score's chance | Every score's chance, including scores nobody quotes |
| Refuses a match when | A team has fewer than 8 known matches | Fewer than three different lists pass: updated at most 6 hours and received at most 90 minutes before |

`tests/test_v67_isolation.py` watches which files and modules each one really opens.

## The mixture

For a score that at least three bookmakers quote: `P = (1 - w) F + w q M / M(Q)`. `Q` is the set of quoted scores and `q` the football chance on it. A score nobody quotes keeps its football chance. `w` is the bookmakers' weight in `data/v67/weights.json`.

`w` is 0.9 by the owner's decision of 29 December 2026, made before the first pick was locked. It started at 0.5, which the replays showed to be worse. The earlier file is in `data/v67/versions`. The scoreboard compares 0.4 to 0.95 on every match sealed before kickoff. Nothing changes the weight by itself.

A match is also refused when the two calculations differ by more than 25 points about win, draw and loss.

## A day

| Sydney time | What happens |
| --- | --- |
| Up to 7 days before | Fixture lists, results and prices arrive |
| From 6 pm two days before, normally by 9 pm | Prices that ran out are asked for again first, for at most 25 minutes. Then every listed match is worked out or refused with its reason, all at one moment, with the prices that count at that moment. Every possible pair is compared. Two matches are named, without scores. With too little data it is tried again every ten minutes until midnight |
| 24 minutes before the lock | Fresh prices and absences of the two matches |
| Midnight | Both calculations start again. The five lines lock once. Right before the file is written, both matches and every single price list are looked at again. A list that ran out meanwhile is left out and everything is worked out again, also when three others remain |
| Midnight | Two private research tracks freeze their own pair and five lines: football alone and bookmakers alone. See "Three tracks" |
| Midnight | Every match of the day is sealed for the comparison of the calculations. An hour before the first kickoff when that comes sooner, so a match at midnight is in it |
| If that fails | Tried again until 20 minutes before the first kickoff |
| If a match is called off or moved | The name is withdrawn. Between 25 and 20 minutes before a kickoff two matches at most 20 minutes apart can take its place |
| 120, 60, 30 and 25 minutes before | The same calculation again, saved for research. It never changes the pick. For a kickoff soon after midnight the first of these comes before the lock: it works on the named pair, says so, and is no pick. A moment without fresh prices is tried again for a few minutes and then marked as missed |
| After the matches | Verified 90-minute scores, the grade and a review |

A first kickoff before 1 am locks an hour before it. The pair needs four different teams and at least 5% for five lines, at the naming and at the lock.

**The five lines.** The four likeliest, and the fifth. If all five need the same result in a match, line five moves to the likeliest line that breaks this. It must keep 95% of the old line's chance. Five other rules are saved in private and never shown as picks.

**The ranking.** Five-line coverage times V65's two reliability discounts. It is a ranking value, not a chance. Below 20 named days the chance of a successful lock is only counted, not used.

## Private trials

`v67_trials.py` runs three ideas beside the engine. They are written down before kickoff, graded on the same matches and have no say in any pick. `data/v67/trials.json` holds their fitted numbers. Without that file, or with a damaged one, the trials stop and nothing else changes.

| Trial | What it does | In the replay |
| --- | --- | --- |
| A weight for each match | More or less trust in the bookmakers by the number of lists, their age and disagreement, the football history and its uncertainty, the gap of both sides and the league's record | +0.0001 a match (-0.0001 to +0.0004) |
| Five ways to choose the pair | Coverage alone, the rule in use, the chance that the prices last, stability without any one bookmaker, corrected grids | The rule in use did best, all ranges overlap |
| Corrected grids | Each grid a little sharper or flatter | Under 0.0001 |

Confirmed line-ups and complete absence lists are not among the signals: no old forecast had them, so nothing could be fitted. Asian handicap prices are compared with the grid beside each decision and have no weight.

## Three tracks

`v67_tracks.py`, from the matches of 31 December 2026. Each has its own number and is graded on its own two matches.

| Track | Chooses from | Public |
| --- | --- | --- |
| `football` | Every senior match the football calculation answers. It is given no price and no folder to look for one | No |
| `bookmakers` | Every senior match with accepted prices. It is given no football calculation | No |
| `combined` | Nothing. It is a reference to the day's one decision, or to the note that there is none | The decision itself |

* All use the same line rule, the same 5%, four different teams and the 20 minutes before kickoff. A track without a valid pair is tried every ten minutes until 4 am and then records its no-pick.
* `zz-scores` makes them after the lock had its turn. A track that breaks off is written down and costs nothing else.
* **Two questions, kept apart.** The tracks show what the choice of the matches is worth. The same three sources on the one locked pair, from the grids of the sealed decision, at its cutoff and under its line rule, show what the chances of the scores are worth.
* The scoreboard shows their counts. No page shows their picks.

## Players, line-ups, absences

`v67_players.py` keeps both squads: who started, minutes, goals, assists, chance to start, absences with their state. Before the line-ups are out it uses the team's own earlier elevens without the listed absentees and calls them predicted. An empty absence list is never read as a fit squad.

**None of this moves the pick.** Even with the real elevens the gain on 14,788 later matches was +0.0010 a match (95% range -0.0005 to +0.0025). The rates with the effect are saved beside each decision, so it can prove itself.

## Ten workers

| Worker | Does |
| --- | --- |
| zz-data | Fixture lists, results, gaps, duplicates, V67's own requests |
| zz-pairs | Compares all pairs, names, locks, research moments. The only one that writes a decision |
| zz-scores | Every match of the day by both calculations, sealed before kickoff |
| zz-news | Absences, line-ups and sourced news, each with its state |
| zz-market | Prices at nine fixed moments, disagreement, unusual moves |
| zz-tactics | Match courses, drawn and exact, formations |
| zz-critic | Why all five could fail. Can ask once for missing absences before the lock |
| zz-audit | Works each decision out again with separate code, results, reviews, the record |
| zz-design | Checks what the page would show |
| zz-update | Versions, freshness, other workers, outside services |

A failed worker is tried again after 2, 5, 10 and then every 30 minutes. None can stop another. Each report holds its state, last good run, error, next try, what is missing and the evidence of its work.

After each finished match and double, zz-audit writes the grade, the real score's chance and rank under each calculation, what every weight and line rule would have given, and whether one team's goals alone broke the pick.

## From an error to a tested idea

`v67_learning.py`, run by zz-audit. It sleeps until 400 matches that were sealed before kickoff have a verified score.

| Step | What happens |
| --- | --- |
| Found | The records point at it: another fixed weight would have been better, a kind of score comes more or less often than said, the grids are too sharp or too flat |
| Tested in order of time | Its number is fitted each day on earlier days only |
| Rejected or on trial | Rejected with its numbers and the reason. On trial: its number is frozen, and only matches of later days count |
| After 400 matches and 28 days on trial | Rejected, or `for review`. Review means that a person looks at it |

Every idea is one file in `data/v67/candidates` with its number, the end of its data, each test and the reason. The same idea is not tested again before 400 new matches or a new method. Nothing reads these files but the scoreboard, and there is no step that applies one.

**The stated chance of five lines** may be corrected on the page after 60 finished doubles on 28 days, from V67's own record alone. Until then the page says how many there are. A sealed decision always keeps its raw figure.

## Second sources

`v67_sources.py`, weight zero, looked at once a day by zz-update.

| Source | State on 29 December 2026 | Needed |
| --- | --- | --- |
| Sportmonks, expected goals | The key gets a permission error. The last answer stored is of 5 December. 247 of our matches have one, and both sources differ by 0.24 goals a side on average | The xG add-on in the Sportmonks subscription |
| Sportmonks, other data | No answer on record | A permitted included call |
| A second price feed | The adapter is finished, tested offline and switched off | An entitled provider with bookmakers that API-Football does not carry |

**Outside AI services.** zz-update calls one `working` only with a real answer of the last 24 hours. Otherwise it says billing problem, invalid credentials, rate-limited, not configured or unavailable.

## Requests and money

V67 uses the project's API-Football key: at most 90 requests a day and 12 a pass, never from the official reserve, and not once 85% of the account's day is used. 26 of the 90 are kept for its open pair. The rest may refresh prices that ran out, only while the account is below 60%: up to 40 for the naming, 24 for the day's register and 16 for an automatic slot. If the shared collector stops, V67 fetches fixture lists itself. Its answers stay in `data/v67`, so no official engine sees them.

It sends no request to a paid AI service. It shows sourced news that the project already has, with weight zero.

## Switch and rollback

| Do this | Effect |
| --- | --- |
| Repository variable `V67_ENGINE` = `off` | The next pass does nothing |
| `data/v67/switch.json` with `"mode": "off"` | The same, by commit |
| Revert the merge commit | Removes all of it. No other engine is affected |

There is no setting that makes V67 official. Never delete files in `data/v67/decisions`, `nominations`, `selections`, `combined` or `tracks`: the archive raises an alarm.

## Where things are

| Folder below `data/v67` | Holds |
| --- | --- |
| `decisions` | The one pick a day, sealed, with prices, grids, players and reasons |
| `nominations`, `selections` | The named pair, and the grids of every match it was chosen from, with the pairs of the private trials |
| `combined` | Every match of a day by both calculations, for the comparison |
| `comparisons` | Private: other line rules, later moments, critic, price movement |
| `tracks`, `track_results` | The three research tracks and their grades |
| `results`, `reviews`, `skips` | Grades, reviews, days without a pick |
| `candidates` | Ideas from the records with their tests and reasons. Nothing applies them |
| `scoreboard`, `agents`, `usage` | The running record, worker reports, requests, second sources |
| `fixtures`, `bookmakers`, `lineups`, `injuries` | V67's own answers from the provider |
| `football.json`, `market.json`, `weights.json` | The reviewed settings, sealed |
| `trials.json` | The private trials' fitted numbers. No forecast reads it |
| `training` | Weekly candidates. Nothing reads them |

The history archive copies these records every hour, the private database copies the archive, and the Windows backup copies the repository. V67 needs none of the three.

## Repaired on 29 December 2026

| Found | Effect | Now |
| --- | --- | --- |
| The naming judged each price at the moment it had come | 17 of 22 matches had expired prices when the pair of 30 December was named, 2 of 30 for 31 December. Without them 30 December would have been another pair | One cutoff for the whole pool. Expired prices are asked for again, then refused with their reason |
| A copy of a price list could keep a match usable | A match could count after its third different list had expired | Only different lists count for the expiry |
| No research moment before the lock | A kickoff at midnight had no 120-minute snapshot | Snapshots work on the named pair until the lock |
| The day's register was sealed at midnight | A match at midnight was never compared | Sealed an hour before such a kickoff |
| The replay learned matches in the order of kickoff | A forecast knew the scores of matches that were still being played | `research/v67/replay.py` learns a result once it had arrived |

The two namings made before the repair stay as they were. Their matches lock only with prices that count at the lock. `tests/test_v67_repair.py` holds a test for each row.

## Repaired on 30 December 2026

| Found | Effect | Now |
| --- | --- | --- |
| A research moment was tied to a decision by the day alone | If a named pair was withdrawn, its 120-minute snapshot could be paid with the scores of the pair that took its place. It had not happened yet | Every forecast carries its ordered matches, teams, kickoffs and the seal of its naming or decision. What cannot be tied to the locked pair is left out of the comparison, listed with its reason and graded on its own matches |
| The replacement pair found that moment's file already there | Its own snapshot was never made | Each pair has its own file |
| The lock only checked that three price lists still counted | A fourth list that ran out during the calculation stayed in the grid | Every list in a grid must count when the file is written |
| A match moved to another day was counted on its first day only | Its valid forecast of the later day was lost | Counted once, on the day it was played |
| Football alone and bookmakers alone were compared under another line rule than the pick | The comparison mixed two differences | One rule for all three, from the sealed decision itself |
| An attempt to renew a price left no trace when it failed | Nobody could see why a match was refused | Every attempt and its outcome is in the naming |

`tests/test_v67_identity.py` holds a test for each row.

**In the replays** (`tests/test_v67_lookahead.py`):

| Found | Effect | Now |
| --- | --- | --- |
| Every old forecast read today's version of the shots and expected goals | A forecast of October knew facts first received in December | Every fact counts from its own receipt, a revision from its own. Before 12 December 2026 the replays work with goals alone |
| A result that was corrected late counted as if it had been known the same day | 3 results | The first version counts until the correction arrived |
| A match early on a Monday used rate tables made after its own cutoff | Small | It uses the tables of the week before |
| The replay of whole days chose the pair of the evening before with the football rates of midnight | The naming knew about 27 hours too much | `research/v67/asof.py` runs the engine itself with its clock set back |
| A saved step was made again only when the code had changed | New data could meet old steps | Also when the data, the form or the rule of the cutoffs has changed |

The running engine never had these faults: it reads only what had arrived.

## When may anything be claimed

* First look: 28 days and 400 matches.
* Later look: 60 days, 60 finished doubles and 1,000 matches.
* These numbers prove nothing by themselves. A better daily hit rate needs a 95% range above zero over whole Sydney days, corrected for the number of ideas, a second calculation and the owner's decision.
* At a hit rate near 10% it takes years to prove one or two points more on daily doubles. The log loss of single matches answers sooner.

## Known limits

* Most days lose. Five lines cover about 8% to 14% of a pair.
* The history was gathered mostly around matches that bookmakers cover, so the football side knows small leagues less well.
* Prices for a match three or more days ahead are often too old to count.
* The provider gives no team totals, winning margins, traded volume, pressing, set pieces, big chances, single players' expected goals, weather, travel or neutral-venue mark. Pages and records name what is missing.
* GitHub can start a run late. V67 runs almost without a pause to make a missed window unlikely.

## Check it

```
python -m pytest -q tests/test_v67_*.py
python v67_worker.py --check
python v67_worker.py --status
python research/v67/replay.py data work/v67 --study
python research/v67/repair.py data work/v67
python research/v67/asof.py data work/v67
```

## Adaptive fifth line

`adaptive-1` is a shadow comparison against rule B. Each new lock stores it in the existing sealed comparison. The pick, pair selection, source weights, odds requests and the other engines stay unchanged. The Accuracy section shows paired results. The ten worker reports include a check for each active lock. A check with `at_lock=false` is a simulation on an earlier decision and never enters the trial.

- Keep the first four lines. Consider changing line five if every line needs the same result or a particular team to score zero, on either leg.
- A replacement must remove at least one shared requirement and add none. Prefer removing the most requirements, then the highest joint chance, then the largest individual failure risk removed. Exact ties follow score order.
- Let r be the largest model probability that any one of the removed requirements fails. Do not sum these overlapping probabilities. Keep at least max(70%, 1 − 0.70r) of line five’s probability, 94% of original coverage and 5% absolute coverage. Respect the grouped-score limit. With no eligible change keep B.
- The limits are experimental choices made using the already locked 30 December example. That example and all replays are excluded from live accuracy.
- Compare exact paired hits on the same decisions including unchanged days. Recheck the comparison seal, ordered fixtures, decision, deadline and grades. Ignore pending, disputed, void and mismatched records. Corrections replace the grade once.
- Review every 60 settled daily pairs. For look k, use a two-sided exact paired binomial test on gains and losses with alpha 0.05 / (6 × k × (k+1)). This allows for the other five alternatives and repeated reviews. Shared team or league effects could still correlate days. Check the independent calculation and the full record before a release. No automatic change to any existing pick.

The manual **V67 adaptive replay** workflow runs `python research/v67/diversification.py data WORK_DIRECTORY` with research requirements. It uses separate temporary folders, no provider credentials, and the existing December 2026 benchmarks. The disjoint replay uses one hour before each kickoff and assumed timing for older results with no prompt receipt. The daily replay uses the archived receipts and common lock times. The samples overlap and must be reported separately.
