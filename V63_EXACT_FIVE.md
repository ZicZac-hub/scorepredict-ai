# V63 Exact Five Double

Official engine for Sydney days from 24 December 2026. Registered by the live worker on 23 December 2026 at 03:18:19 UTC (`data/zz_agents/exact_five_big/v63_registration.json`). Earlier days keep their own engine and records.

## How a pick is made

1. **Match model**: V58's frozen grid for each match, with a confirmed player adjustment applied once.
2. **Prices**: the median of the accepted bookmakers' correct-score lists at the decision, margin removed. At least three bookmakers, updated within 360 minutes and received within 90.
3. **Blend**: half of each, on every score.
4. **Pair**: V58's own ranking chooses among pairs that reach 5% estimated coverage on both models. Different fixtures, four teams, kickoffs at most 20 minutes apart.
5. **Five lines**: the five most likely exact pairs of scores. A pick is refused if a "10 or more" cell could outrank a line.
6. **Time**: 25 to 20 minutes before the first kickoff, once a day. A pair the owner names locks at midnight Sydney (`V61_OWNER_LOCK.md`).

V58's five lines for the same matches and moment are sealed inside each record. A second pair ranking is kept in `data/zz_agents/v63_selector` as research only. A review needs 28 forward days and 1,000 settled doubles. **At one double a day, 1,000 takes almost three years.** Nothing is promoted automatically.

The estimate is a probability. It is not a hit rate, and most exact-score doubles lose.

## Repairs after release (23 December 2026)

| Finding | Seen in production? | Repair |
| --- | --- | --- |
| After a provider error, a download up to 40 minutes old could be stored with a new receipt time. A cached one could gain up to 10 minutes | Reproduced with test data. None of the bulk collector's 692 December captures drifted. The live loop did not record download times, so its own files cannot be checked | An old answer is not stored. A cached one keeps its download time |
| Between a match's own lock and the official deadline, prices were asked for only after fewer than three were left | Yes. 113 of 405 matches (20 to 23 Dec) that had three lists an hour before kickoff would lose them before the deadline. 111 had none 22 minutes before kickoff | Asked for while still usable. Same limits: two a cycle, ten minutes apart |
| A price without the bookmaker's own update time took our download time | No such price among 5,749 stored files | Refused |
| If V58's leading pair missed the floor on the blend, every other pair was blocked | Reproduced | The next pair that passes both is taken |
| The first V63 report put engine names in the page's data, so the website check failed on `main` | Yes | Renamed in the page's data |
| A change to `v63_double.py` alone did not run the agents' release checks | Yes | Added to both workflows |
| The preview did not show refused prices, line-ups or the next request | Yes | Shown under the five lines |
| "The pick was not checked" was raised for windows after the day's lock, and for kickoffs without a possible partner | Yes, twice on 22 December | Raised only while a pick was still possible |
| Records did not say why a day had no pick, or where the real scores ranked | Yes | Saved as research, outside the official folders |

Unchanged: the 50/50 blend, the price limits, the decision window, the request limits, every registration and every earlier record.

## Repair of 26 December 2026

One age limit for every price behind a pick, stricter grid checks, clearer reporting and turns for both matches: `V63_REPAIR.md`. The blend, the limits, the timing and every earlier record are unchanged.

## Check it

```
python -m pytest -q tests/test_v63_repairs.py tests/test_zz_agent_v63.py tests/test_v57_late_prices.py
python zz_agents.py --status
```

## Unofficial pick (24 Dec 2026)

`v59_owner_pair.EXTRAS` names a second pair the owner follows beside the official one. `unofficial_pair.py`
locks it with the same grids, price limits and lock times, once, in `data/zz_agents/unofficial_pairs/decisions/`.
It runs after the official decision of the same check. It is marked `official: false`, shown as "Unofficial pick",
graded apart, and never added to the official results.
