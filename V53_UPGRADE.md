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
| Match events skipped official V52 legs | 2 of the 10 official legs never got theirs: the list followed V51's picks, and events came last, after background work had used the day's requests | Official V52 legs come first and may use the lock's reserve, at most 4 requests a cycle |
| Background work could leave the official lock short of requests | 1,561 of 1,600 were used more than five hours before the 18 Dec 18:45 UTC lock, with 1,357 still free on the shared account | 120 extra requests that only the official pair can use, and only where the shared account has verified room |
| A later backfill hid when a result was first confirmed | 156 of 2,475 finals showed a later time, by up to 11 days (Espanyol v Celta Vigo: confirmed 14 Dec, shown as 18 Dec) | The earliest stored confirmation of the identical final is used. Corrections keep their own time |
| Failure reports never learned late facts | 18 Dec said "events unchecked"; the penalty arrived two hours later | `v53_diagnostics` adds numbered revisions. The first report is never rewritten |
| The website's "Why it lost" card had no padding, and the page did not name the engine, price ages or record against estimate | Seen on the page | Fixed, with a pick details panel on the doubles page |

The price rules apply to locks from 12:00 UTC on 19 Dec 2026, the first lock window of Sydney day 20 Dec. Earlier locks replay with the rules they were made under. No frozen prediction was changed.

## What the repairs did to accuracy

Nothing measurable, and none is claimed. On 2,483 unseen games the repaired training path changed the daily log score by -0.00002 (95% range -0.00032 to +0.00019).

## Why V52.5 does not qualify

It is less accurate, not short of games. At 13:30 UTC on 18 Dec it met every sample minimum (225 games, 6 days, 171 to fit, 51 to validate) and scored 0.0059 below V52 on the validation games; it needs to be 0.0010 above. The same holds on history: trained on samples of this size over 2,312 games it loses 0.0045 a day (range -0.0085 to -0.0008), and trained on everything available it is level with V52. All thresholds are unchanged.

## Why no pick had confirmed line-ups

None of the 52 complete API-Football line-ups in the archive arrived more than 30 minutes before kickoff. A 60-minute lock cannot contain one. This is also why line-ups have no weight: no training game has one at the lock. Provider xG has data for 543 games, too few of them early enough to train on.

## Shadow tests

`research/v53_shadow_protocol.json`, registered before their first day (20 Dec 2026), reviewed on 13 March 2027, never promoted automatically:

* the best pair under the former big-games-first rule, the best pair without V54's goal-line term, the best pair of every league with a reliability model, and the best pair with kickoffs at most three hours apart;
* the official pair re-priced 40 and 20 minutes before kickoff.

At each official lock every match that could have been picked is frozen with its grids in `v53/slates/`, so pair selection can be judged later without rebuilding the past.

## The official pick now comes from every league

On 19 December 2026 (Sydney) the owner replaced the big-games-first rule of 11 December. From Sydney day 20 December the official double is the certified pair with the best estimated five-line chance, whatever its leagues (`v52_live.EVERY_LEAGUE_FROM_DAY`). Evidence, bookmaker and certification rules are unchanged, as are the one-game pick (big games only) and every earlier lock, which still replays under its own rule.

Why, and what it does not show:

* On 17 replayed days the best pair had a mean estimated chance of 10.3% from every league and 7.5% from the big leagues. Hits were 2 and 0, too few to tell the rules apart.
* Over the walk-forward games, the five most likely scores of a match outside the big leagues came up 49.7% of the time against 48.2% estimated (1,204 games). In big games it was 42.6% against 46.5% (223 games). Neither gap is larger than chance.
* Since 14 December the live every-league comparison double has won 0 of 6, with 0.66 wins expected.

The shadow protocol was amended before its first day: the every-league arm would have repeated the official pick, so the former rule took its place (`K_big_games_first`). It keeps being judged beside the new rule. To go back, set `EVERY_LEAGUE_FROM_DAY` to a later day for future picks; never move it behind a day that has already locked.

## Run, check, switch off

```
python -m pytest -q tests/test_v53.py
python v53_research.py --markets
python -c "import v53_replay as P; print(P.official_replay('data', '2026-12-18'))"
```

`V53_SHADOWS_ENABLED=false` stops the shadow step. Reverting the merge restores the previous code; earlier layer weights stay in `data/v47_pro_five/v52/weights_history/`.
