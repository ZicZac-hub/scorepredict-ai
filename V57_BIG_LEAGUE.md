# V57: the official exact five from big leagues only

**Owner's decision, 21 Dec 2026 20:16 (Sydney):** "If everything is in big league then start
predicting big league. Make an update and start working on that, should do deep research and
start making big league predictions from now and for tomorrow as well."

From Tue 22 Dec 2026 (Sydney) the website's daily exact five is V57's decision. A day without a
qualifying big-league pair has no official pick (no fallback, owner 21 Dec 2026).

## Why big leagues

Measured on the frozen match records of 15 to 21 Dec 2026 (784 matches):

| | Big leagues (58) | Other leagues (726) |
| --- | --- | --- |
| Injury list missing | 0% | 72% |
| Player statistics missing | 0% | 84% |
| API-Football prediction missing | 0% | 72% |
| Provider xG missing | 0% | 66% |
| Evidence quality "high" | 100% | 16% |

19 to 21 Dec: 539 of 627 matches were in leagues where API-Football's own coverage record has no
injury feed. More requests cannot fetch data the provider does not have.

Big leagues = Champions League, Europa League, Conference League, Premier League, La Liga,
Serie A, Bundesliga, Ligue 1 (`v50_big_games.BIG`). A match must carry both the stored `big`
flag and one of these league ids.

## What V57 keeps from V56

One sealed, write-once decision per Sydney day; five lines; two different fixtures kicking off
within 20 minutes; decided 20 to 45 minutes before the first kickoff; frozen V52 match grids;
half the xG/totals adjustment; the trained market weight; the player-absence tilt once an
API-Football line-up is confirmed; at least three bookmakers with recent prices; the 5% coverage
floor; independent re-validation before the website shows it. V56's every-league study records
are kept; V56 makes no new decisions.

## What V57 changes

| | V56 | V57 |
| --- | --- | --- |
| Pool | every league | big leagues only |
| Line-ups | both, or one from 30 min | both; or one from 30 min; or what is known from 25 min (a leg without a confirmed line-up keeps the 0.80 reliability discount) |
| Late line-up requests | every-league candidates, stop at 85% of the account | big-league candidates, with the official pair's priority, up to the last 200 requests of the day |
| Price checks past 85% of the account | stop | continue for pending big-league candidates only |
| Agent runs near a decision | about every 12-15 minutes | every ~5 minutes while a big-league kickoff is 20-50 minutes away |

The last-call rule exists because the scheduler's runs were 12-15 minutes apart: with line-ups
arriving 20-30 minutes before kickoff, a pick could otherwise be lost to timing alone.

Replay on the frozen records of 20-21 Dec (no decision written): of six big-league kickoff
windows, two produced a pick, two had no three-bookmaker price list near kickoff (the account was
past 85% that evening, which V57's price priority now covers), one pair was below the 5% floor
and one had no second match within 20 minutes.

## Files

* `v57_big_five.py`: selection, validation, audit, late line-ups.
* `zz_agent_tools.py`: `big_five_window_open`, `big_five_pending`, `priority_room` (import-light).
* `v56_official.py`: reads V57 decisions; label "V57 big-league five"; preview of big-league pairs only.
* `zz_agent_tasks.py`, `v51_full_evidence.py`, `v54_prices.py`, `zz_agents.py`: wiring.
* Records: `data/zz_agents/exact_five_big/` (registration and decisions).

## Checks

```
python -m pytest -q tests/test_zz_agent_v57.py tests/test_v56_official.py tests/test_zz_agent_v56.py
```

## Roll back

Revert the merge commit. Frozen decisions need nothing; V56's records were never touched.
