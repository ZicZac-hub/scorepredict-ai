# V65.1, a private shadow engine beside V65

V65 stays the official engine. V65.1 forecasts in private, writes only below `data/v65_1` and can change no pick, weight, price rule or record. **It has not been shown to hit more often than V65.** On finished matches none of 13 ideas for the score grid passed the test that was written down first.

## What it does each day

| When (Sydney) | What |
| --- | --- |
| When V65 names its pair (6 pm to 9 pm two days before) | V65.1 works out **every** match with accepted prices from the same information, not only 14, and saves its own pair |
| Midnight | Stage 1: five lines |
| 60 minutes before the earlier kickoff | Stage 2: prices, absences and team news of that moment |
| 25 minutes before the earlier kickoff | Stage 3: line-ups, goalkeeper, formation and prices of that moment |

* Each stage is written once, before the earlier kickoff, from what had been received by its own cutoff. Nothing received after the first match began is used, also not for a second match that starts hours later.
* A stage without enough accepted prices has no forecast. Its reason is saved. No limit is lowered to get one.
* The same three stages are made for V65's official pair, so the grids can be compared apart from the choice of matches.
* Each stage freezes several versions side by side, each with exactly five lines:

| Version | Change against V65 |
| --- | --- |
| `control` | none. This is V65.1's own forecast, because no idea passed |
| `cap3` | no score of one match on more than three lines |
| `blend_40_60` | 40% V63 and 60% V64, registered on 28 December |
| `intel` | the grid moved by the football blocks, with fitted coefficients |
| `v63`, `v64` | each engine alone |

Only `control` at stage 1 on V65.1's own pair counts as a V65.1 result. Everything else is an experiment with its own record.

## V65's pair chosen at midnight

V65 names its two matches 30 to 54 hours ahead, when many have no prices yet. From 3 January 2027 `v65_1_midnight.py` writes down once a day which pair V65 would take at Sydney midnight, from every match whose prices a lock accepts at that moment, with V65's own grid, checks and line rule. **The official pick and the 24 to 48 hours' notice stay as they are.** Two rules were fixed before the first record:

* `midnight`: always the best pair of midnight.
* `switch`: V65's own pair, unless another one is at least 1 percentage point better at midnight.

Each is compared with V65's official card on the days on which both are won or lost. Nothing is said about the difference before 60 settled days on which the pairs differ. A record that missed its two hours after midnight is never made later. `data/v65_1/SHADOW_REPORT.md` shows the record, `"midnight": "off"` under `"parts"` stops it.

Why it is a test and no change: worked out again for 30 December to 2 January, midnight took another pair on two of four days. On 30 December its pair had 14.4% instead of 12.0%, and it lost while V65's own pair won. These days are not in the record.

## What the tests on finished matches say

Everything here is a replay. Full tables: `research/v65_1/REPORT.md`. Rules written before the first score, and every departure from them: `research/v65_1/protocol.json`.

* **Corrected replay.** With only prices that a lock accepts, and results counted from the moment they were received, 210 doubles remain: V63 10 hits, V64 11, V65 10. The published 440 doubles (25, 28, 27) were repeated exactly, but 332 of their 1,275 training matches had prices that every lock refuses.
* **Football intelligence.** The team strength block improves a forecast made without prices (+0.0033 a match, range +0.0017 to +0.0049, 23,030 matches). Beside the bookmakers' prices all blocks together add nothing that can be shown (+0.0005, range -0.0003 to +0.0014). The prices already hold most of it.
* **At most three lines per score.** 13 hits against 10, and 39 against 36 on more doubles. Such a lead comes up by chance in one of four samples. It costs 0.05 percentage points of chance.
* **Every match instead of 14.** The best pair was the same on all 15 days, and also for 30 December (703 pairs instead of 91). Without the two hand-set reliability discounts another pair won on 3 of 15 days, with an average chance of 12.42% instead of 12.35%.
* **Ranks 6 to 10.** The real scores stood there 19 times in 210 doubles where 12 were expected, but 40 times in 663 where 38 were. About 6% of all doubles end there by construction. It is no sign of a fault.
* **Later stages.** The stored data hold no newer prices in the last hour for ordinary matches, so stage 3 could not be judged. The small collector below exists for that reason.

## How long until anything is known

The first review comes after 28 days and 400 matches. A claim needs 60 days, 60 finished doubles, 1,000 matches, a statistical result, an independent reproduction and the owner's decision.

Those 60 days are a minimum and will most likely not be enough. At a hit rate near 12% it takes about 13,500 days to show one percentage point more, and about 435 days to show a rise from 12% to 18%. When both engines choose the same pair and lines, which is the usual case, a day says nothing about the difference. The log loss of single matches answers sooner, so it is the first thing to watch.

One more limit, said plainly: V65.1's own forecast uses V65's grid, because no idea passed. It can only be ahead by choosing other matches. The rule also asks for better chances of single matches, which that grid cannot give. So V65.1 as it stands cannot earn a promotion. What can is one of the experiments, `blend_40_60` first, and it would then be registered as the main version for a new count.

## Football data

Used in the `intel` version and saved with each forecast, as known at that stage's cutoff: attack and defence over 5, 10 and 20 matches, this season, this venue, stronger and weaker opponents, clean sheets, blanks, new in the league, finishing and goalkeeping against measured expected goals, shots on target, absent regulars, their goals and their real replacements, goalkeeper, top scorer, formation, possession, late goals, goals when behind and ahead at half-time, rest, matches in 7, 14 and 28 days, away trips, league position and second legs. When a line-up is not out, the side's own earlier elevens are weighted. The weight was fitted.

Not available from the present sources, so not used and never estimated: big chances, set pieces, counterattacks, penalties inside expected goals, defensive errors, pressing, width, tempo, aerial duels, set-piece and penalty takers, travel, time zones, altitude, pitch, neutral venues, derbies, weather before kickoff, national-team duty. The reason for each stands in `v65_1_intel.NOT_COLLECTED`.

The provider's answers about finished matches also name the coaches, the benches, the ground and the round. The project threw them away. From this release on they are saved, without one extra request, so that they can be tested later.

## Requests

The shadow job has no provider key. For V65.1's own pair the live loop sends at most 6 requests a pass and 40 a UTC day, last of all, only in ordinary mode, only below 85% of the day's allowance and never from the reserve. The account allows 7,500 and used about 5,500 a day.

## Switches and rollback

| Do this | Effect |
| --- | --- |
| Repository variable `V65_1_SHADOW` = `off` | The next pass does nothing. No commit needed |
| `data/v65_1/switch.json` with `"mode": "off"` | The same, by commit. It also stops the requests |
| `"parts"` in the same file: `selection`, `official_track`, `intel`, `collect`, `midnight` | Switches one part off |
| Revert the merge commit | Removes all of it. V65 is not affected |

There is no setting that makes V65.1 official. Never delete files in `data/v65_1/forecasts`, `selection`, `grids` or `midnight`: the archive raises an alarm when one changes.

## Where to look

* The private page `?view=compare` shows V63, V64, V65 and V65.1 side by side: official, unofficial and shadow picks, locked and waiting ones, wins, losses, voids, days without a pick, data completeness, the chance of the five lines, hit rates and the last update in Sydney time. It opens only with the storage page's password.
* `data/v65_1/SHADOW_REPORT.md` and `scoreboard.json`: the same record in the repository.
* `data/v65_1/reviews/`: each finished pair, won or lost. A point is a failure of this project, plain chance, or an open question. Questions are only counted. None changes a weight, and a suggestion to test appears only after 60 reviewed matches.
* GitHub Actions, "V65.1 private shadow": a run ends in red when a pass had a problem or a saved record fails its check.

## Check it

```
python -m pytest -q tests/test_v65_1_*.py tests/test_v65_repairs.py
python v65_1_worker.py --check
python v65_1_research.py --study --out /tmp/v65_1
```

## Live comparison added 29 December 2026, Sydney

V65 continues to publish the official five. V65.1 also follows validated unofficial decisions separately. The authenticated comparison page at `?view=compare` reads the worker's scoreboard. All three groups and all three cutoffs stay separate. The repository itself is public, so the saved forecasts are public records even when the page requires a password.

The following rules are fixed for the first live run. The December outcomes that prompted the changes are excluded from prospective counts.

1. Preserve the first four lines. If all five require the same home win, draw or away win for either match, test the best different result within 5% of line five's probability. The five must still reach the coverage floor for a swap. Ties use home and away scores in fixture order.
2. Record V64's five separately and identify every line omitted by the control. One missing V64 grid makes that comparison unavailable.
3. In a separate trial, consider a win for the less likely of the two teams if its win is absent from all five, the proposed line is in V64's five and it passes the same probability and coverage limits. Neither experiment increases any model probability. Measure predicted and observed underdog wins on each track.
4. Accept only complete, distinct elevens and intact live injury records by cutoff. An unsupported empty injury feed gives no evidence. Requests still use the account caps, including calls made before an exception.
5. Compare the short list, the full eligible pool with reliability discounts, and the full pool by five-line probability. Preserve the first selected pair and reasons for exclusions.
6. Keep the football model separate and report which of strength, expected goals, players, tactics, fatigue and competition context are available. No generated injury, transfer or lineup claims enter the grids.
7. Rebuild comparisons from sealed forecasts and verified regulation finals. Show gains and losses on matched pairs, Brier scores for the five-line event, and observed rates by predicted coverage band. Never pool stages or count missing forecasts as defeats. Fit candidates weekly without changing official weights automatically.

The alternatives are exploratory. They require separate evaluation on future pairs. There is no claim that adding variety improves accuracy. To stop all new comparisons set the repository variable `V65_1_SHADOW=off` or change `data/v65_1/switch.json` to mode `off`. Keep past forecasts for audit.
