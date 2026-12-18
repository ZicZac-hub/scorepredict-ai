# V53: price, line-up and replay repairs, with pair selection tested in shadow

18 December 2026. The production engine is still **V52**. V53 repairs what feeds it, what trains it and what explains its results. It adds no new score model, because none of those tested was better (`data/v47_pro_five/v53/REPORT.md`).

## What was wrong and what was done

| Problem | Evidence | Repair |
| --- | --- | --- |
| Bookmakers that had left the feed still counted | API-Football stopped returning Betano, Betfair and SBO for every match from about 12:00 UTC on 16 Dec. Their last prices stayed usable for 48 hours: 3 of 8 bookmakers on both 18 Dec legs were 29 hours old while the pick showed 12.6 minutes | `v53_market`: one list per bookmaker from one capture. A bookmaker missing from the newest full reply has withdrawn. Before the feed change, 1 of 1,300 successive captures lost any bookmaker |
| A partial capture could mix old and new prices | Reproduced with 12 old prices and 1 new one. It had happened in none of 14,464 archived lists | Same selector. Contradictory, incomplete and marginless lists are refused |
| Each list's age was not recorded | Only the newest receipt was kept | Every leg now freezes receipt age, provider update age and margin per bookmaker |
| Worldwide locks could not be replayed | Fixture lists were overwritten about four times a day, so a replay of 16, 17 or 18 Dec found no such matches | Every list is kept (`fixture_lists/`) and read as of the decision. 118 earlier versions were recovered from Git with their own receipt times. All five official locks now replay exactly |
| Training used prices the live lock cannot see | Training priced at 20 minutes before kickoff, the lock is at 60. 438 of 3,455 games had no usable price at 60 minutes | `v51_research.settled` prices at 60 minutes |
| The V52 layer was trained on one grid and applied to another | Market base in training, V51 full-evidence grid live | `v53_replay.live_base` rebuilds the live grid with weights from earlier days |
| "Earlier day" was treated as "already known" | A late match of the previous Sydney day can end after the next lock window opens | Training rows must be public before the day's first possible lock |
| GOAL API line-ups were never read | The reply nests them in `data.home.startingLineups`; the reader only knew flat keys | New reader with checks on count, side, fixture, substitutes, coaches and repeats |
| GOAL API matches were not found | "Nordsjælland" became "nordsjlland"; "Al" matched every Saudi club | Letters, shared words and squads handled. 467 of 536 saved matches are now found (422 before) and none is ambiguous (37 before) |
| Match events skipped official V52 legs | 2 of the 10 official legs never got theirs | Official V52 legs are fetched first, at most 4 requests a cycle |
| Failure reports never learned late facts | 18 Dec said "events unchecked"; the penalty arrived two hours later | `v53_diagnostics` adds numbered revisions. The first report is never rewritten |
| The website's "Why it lost" card had no padding, and the page did not name the engine, price ages or record against estimate | Seen on the page | Fixed, with a pick details panel on the doubles page |

The price rules apply to locks from 12:00 UTC on 19 Dec 2026, the first lock window of Sydney day 20 Dec. Earlier locks replay with the rules they were made under. No frozen prediction was changed.

## What the repairs did to accuracy

Nothing measurable, and none is claimed. On 2,483 unseen games the repaired training path changed the daily log score by -0.00002 (95% range -0.00032 to +0.00019).

## Why V52.5 does not qualify

Too few games is not the real reason. Trained on the same small sample on 2,312 historical games, the method loses 0.0045 a day (range -0.0085 to -0.0008). Trained on everything available it is level with V52. All thresholds are unchanged.

## Why no pick had confirmed line-ups

None of the 52 complete API-Football line-ups in the archive arrived more than 30 minutes before kickoff. A 60-minute lock cannot contain one. This is also why line-ups have no weight: no training game has one at the lock. Provider xG has data for 543 games, too few of them early enough to train on.

## Shadow tests

`research/v53_shadow_protocol.json`, registered before their first day (20 Dec 2026), reviewed on 13 March 2027, never promoted automatically:

* the best pair from every league, the same with a reliability model, and the best pair with kickoffs at most three hours apart;
* the official pair re-priced 40 and 20 minutes before kickoff.

At each official lock every match that could have been picked is frozen with its grids in `v53/slates/`, so pair selection can be judged later without rebuilding the past.

## Run, check, switch off

```
python -m pytest -q tests/test_v53.py
python v53_research.py --markets
python -c "import v53_replay as P; print(P.official_replay('data', '2026-12-18'))"
```

`V53_SHADOWS_ENABLED=false` stops the shadow step. Reverting the merge restores the previous code; earlier layer weights stay in `data/v47_pro_five/v52/weights_history/`.
