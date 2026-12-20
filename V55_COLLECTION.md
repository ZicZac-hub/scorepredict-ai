# V55: why pre-match information is missing, and what can be repaired

20 December 2026. No score model, lock, pair rule or weight changes. The official decision time stays 60 minutes before the first kickoff, and every frozen record is untouched. Not deployed: this is a branch for review.

## What the seven days 14 to 20 December show

The original figures are confirmed: 0 of 14 matches had line-ups at the cutoff, 11 of 14 had the provider xG component, eight injury answers were empty, four pairs shared a kickoff and the others were 180, 240 and 1,005 minutes apart. No day was missed. These are the official picks only, not the 3,224-game training pool.

| Missing | Cause |
| --- | --- |
| Line-ups, 0 of 14 | **They are not published by then.** In the whole archive API-Football delivered 67 complete line-ups. None came 30 minutes or more before kickoff; 35 came at least 25 minutes before and 61 at least 20. For 3 of the 14 matches the second kickoff was hours away |
| xG, 3 of 14 | **The leagues have none.** Algeria: 0 of 90 recent matches. Tunisia: 0 of 70, and 68 of those answers are completely empty (`stats_1607481` is one) |
| Injuries, 8 empty lists | **Probably no feed.** In those four competitions none of 37 checked matches ever listed a player; in the four big leagues all 51 did. Until the provider's own coverage record is stored, an empty list is shown as unknown, not as "none" |

The reason for each old empty line-up answer is recorded as `unknown_old_record`: only the parsed result was kept.

What each competition of these seven days really delivered, over the whole archive:

| Competition | Line-ups found | Earliest before kickoff | Measured xG | Injury list ever filled |
| --- | --- | --- | --- | --- |
| Premier League | 13 of 13 | 29.1 min | 149 of 149 | 15 of 15 |
| Ligue 1 | 8 of 8 | 29.5 min | 118 of 118 | 9 of 9 |
| Serie A | 11 of 13 | 28.6 min | 149 of 149 | 14 of 14 |
| La Liga | 9 of 12 | 28.9 min | 160 of 160 | 13 of 13 |
| Conference League | 11 of 18 | 27.2 min | 94 of 182 | 0 of 18 |
| Egypt, Premier League | 1 of 7 | 20.6 min | 98 of 100 | 0 of 10 |
| Algeria, Ligue 1 | 0 of 6 | never | 0 of 90 | 0 of 8 |
| Tunisia, Ligue 1 | 0 of 1 | never | 0 of 70 | 0 of 1 |

**So this repair cannot put line-ups into a 60-minute pick.** It can show them at 20 minutes, where 4 of these 14 were already known and one pair (14 December) was complete. Line-ups, injuries and provider xG also carry zero weight in the current model, so more complete records do not change a pick today.

## What changed

| Area | Before | After |
| --- | --- | --- |
| Reason for a missing line-up | Not stored | A reason code with request and receipt time, minutes to the cutoff and cache age (`v51/collection_log`) |
| Provider error | An old cached answer could be saved as a new empty one | Logged as an error, never saved as "nothing published" |
| League coverage | Read and thrown away | Kept from the `/leagues` answer the league search already makes; xG is judged only by what arrived |
| Empty or xG-less statistics | Final for ever: 10,866 of 32,248 stored answers are empty | Up to two more requests after 24 and 72 hours, shared between both jobs, only for matches of the last 30 days in leagues with a record of having them. 1,630 stored matches qualify now, about 82 requests a round |
| Later statistics | One version per job | Every version keeps its receipt time; a forecast reads the newest usable one it could have had |
| IDs a batch did not answer | Asked again every cycle | Tracked apart, two more tries |
| Official pair | Line-ups of match 2 waited for histories and squads of match 1 | Both prices, both line-ups, then the rest; xG of the four teams before background work |
| After the lock | API-Football only | GOAL API too, where the match is certain. Its answers are kept apart so V53's registered windows keep their inputs |
| GOAL allowance | All 100 used by 13:33 UTC on 19 December | 16 a day kept for the official pair |
| Account at 85% | The pair's own last refresh stopped too | Only background work stops; the last 150 requests are kept for results |
| Refusals | One error for two causes | A per-minute refusal pauses one cycle; an empty day pauses until 00:00 UTC |
| Single-match statistics | Crashed on every use (missing helper) | Works |
| Website pick details | Line-ups and prices only | Also how many of each team's last 20 matches have measured xG, and what is known about injuries |

The wait is set by `V51_STATS_RETRY_HOURS` (default `24,72`).

## Where the requests went

From the account's own counter in the committed status files, and every ledger. UTC days.

| Day | Account | Live | Research | Prices | Results and early prices | Other ledgers | No ledger |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 13 Dec | 4,948 | 720 | 1,908 | 0 | 470 | 102 | 1,748 |
| 14 Dec | 4,083 | 715 | 1,528 | 0 | 328 | 26 | 1,486 |
| 15 Dec | 4,120 | 720 | 1,505 | 0 | 247 | 13 | 1,635 |
| 16 Dec | 4,576 | 699 | 1,509 | 0 | 224 | 11 | 2,133 |
| 17 Dec | 6,311 | 1,330 | 1,502 | 0 | 188 | 62 | 3,229 |
| 18 Dec | 6,258 | 1,617 | 1,504 | 0 | 376 | 32 | 2,729 |
| 19 Dec | 7,486 | 2,359 | 1,513 | 347 | 442 | 112 | 2,713 |

On 19 December the day ran out at about 19:20 UTC. This was daily exhaustion, not a per-minute limit. Of the 2,713 requests without a ledger, 2,357 fell in three short bursts (568, 853 and 936), each while the saved-forecast re-scoring ran. Main has held that job back above 60% of the day since 18:03 UTC that day, just after the last burst. It now also writes its own count, so the remainder (356 on 19 December) is what other collectors and website visits used. Website visits cannot be told apart: they use the same key and keep no record in the repository.

From the first live run, `v51/account_usage/<day>.json` holds this comparison for every cycle.

## Prospective report, kept apart from the history

`v55_pairs.py` freezes what was known about both matches at 60, 40 and 20 minutes before the earlier kickoff, for same-kickoff and staggered pairs separately, with missed snapshots and missing days kept. It starts with the first lock after its first live run. Protocol: `research/v55_lineup_timing_protocol.json`. Hits, predicted coverage and calibration on the same pairs and dates stay sealed until 13 March 2027, the date already registered for V53. The V51 and V53 protocols are unchanged.

## Checks

```
python -m pytest -q tests/test_v55_collection.py
python v55_collection.py --report --usage-day 2026-12-19
python -c "import v53_replay as P; print(P.official_replay('data', '2026-12-20'))"
```

## What remains

* Line-ups at 60 minutes: not available from either provider so far. Only a later lock could use them, and that is the owner's decision after the registered tests.
* GOAL API after the lock is untested live. Its nine earlier elevens were all probable ones without a bench.
* Matches in leagues without statistics stay without xG. The pick may still come from them.
* A cycle that loses a publishing conflict still loses its ledger lines; the account counter shows them as untracked.
* No provider was called while building this. Everything about new requests is tested with offline answers only.

## Roll back

Revert the merge commit. Frozen picks need nothing. New files (`v55/`, `collection_log/`, `account_usage/`, `league_coverage/`, `stats_absent/`) are ignored by the old code, and statistics files with several versions are read by it as their newest answer. To stop only the late fallback and the timing report, set `V53_SHADOWS_ENABLED=false`; to stop only GOAL API, `GOAL_API_MODE=off`.
