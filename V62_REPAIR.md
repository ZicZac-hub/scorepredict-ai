# V62: one price check, honest locks, results that agree

23 December 2026. V58 stays the prediction engine and V61's midnight timing for owner-named pairs is unchanged. No frozen record, result or registration was edited. No score method was promoted.

## What was wrong

| Level | Finding | Seen in production? |
| --- | --- | --- |
| Critical | The page and agents said a named pair was ready when its prices had been downloaded over 90 minutes ago. The lock refuses those. | Reproduced with test data |
| Critical | Any decision file counted as "locked": skipped, damaged or unsealed. | Reproduced |
| Critical | A named match marked postponed in the fixture list could still lock. | Reproduced |
| Low | A match listed twice was reported as "not in the fixture list". It did not lock. | Reproduced |
| Critical | The window publisher overwrote a different decision already on GitHub. | Reproduced |
| High | Statistics coverage "as of" a past moment counted answers received later. This failed the main test run from 22 December. | Yes (2 of 70 became 4 of 80) |
| High | A bookmaker the lock had refused could still move the scores. | Reproduced. No case in 570 saved match forecasts since 20 December |
| High | The validator accepted a bookmaker without a name, a recorded model gap of 0.98, and a player adjustment without a line-up. | Reproduced |
| High | V58's daily pick could use a match forecast made without three recent price lists. | 146 of 570 forecasts since 20 December were made that way, 3 of V58's 37 with none at all. The one published V58 double (22 December) is not affected |
| Medium | After the deadline a named pair still said "waiting", and its later match kept asking for prices. | Reproduced |
| Medium | The last chance to lock was not watched when only the earlier match was in the preview. | Reproduced |
| Medium | The audit's own result reader accepted impossible finals and let a later copy hide an earlier one. A malformed correction hid a good one. | Reproduced. All 3,203 stored finals are clean, and no correction exists yet |
| Low | One refreshed score made a whole stale price list look fresh. | Reproduced. None of 2,673 real lists had mixed times |

## What changed

* **Prices** (`v62_prices.py`): one check for the page, agents, candidate, lock and replay. Three named bookmakers, updated within 6 hours, received within 90 minutes, complete, with a margin. A list is as old as its oldest price. A match stays usable until its third latest list expires. On 1,140 checks of real matches the new and old rules accept the same lists.
* **Inputs of a pick**: a midnight lock is computed from the accepted lists only. V58's daily pick skips a match whose frozen forecast lacked three accepted lists or used a refused one. The forecast itself is not changed.
* **Fixture**: exactly one active match with the right teams, order, day and kickoff in the newest list.
* **Decisions** (`v62_official.py`): `REQUESTED`, `ELIGIBLE`, `WAITING_FOR_DATA`, `LOCALLY_SAVED`, `OFFICIALLY_LOCKED`, `SKIPPED`, `EXPIRED`, `INVALID`, `CONFLICT`. A second, different decision is a conflict: the first stays and an alert is raised. After publishing, the record is read back from GitHub.
* **Proof**: every new record stores what is needed to work out its grids, model gap, reliability and lines again. Earlier records keep the rules they were made under.
* **Results**: the engine's reader and the audit's reader agree on every case tested, including what was known at an earlier time. Two finals that disagree count for neither until one is confirmed.
* **Statistics**: answers, retries, versions and coverage statements count from their own receipt. The 5% line is unchanged and exactly 5% still counts as covered.
* **Requests**: the last price request and its outcome are kept. A failed one is repeated after 12 minutes, not on every cycle.
* **Page**: usable-until time, accepted and refused lists, both ages, last and next request. Unofficial late sets have their own panel.

"Locking" and "failed" have no stored state of their own: a lock is one step inside one run, and a failed run is in the agents' job history.

## 23 December, replayed

| Sydney time | Result with the new code |
| --- | --- |
| 00:01 | Both matches accepted. The pair locks: 5.46% estimated |
| 06:20 | Refused. Inter v Lazio's five lists were last updated 6 h 48 min earlier |
| 06:25:01 | Closed, no further try |

The 00:01 lines are the same five as the late set, so they would have lost too. The replay is a test and not a result. The late set stays unofficial: 0 of 5, Mansfield 1-1 ranked first, Lazio's 2-1 win ranked seventh, together 15th.

**Why Lazio had 42% on form and 21% in the forecast.** Recent form carries no weight in V58, because it has not improved forecasts of earlier unseen matches. The forecast follows the bookmakers (21.8%), a small head-to-head weight (that source said 16.2%) and half an expected-goals and totals adjustment. There was no injury feed for this competition and no confirmed line-up at the forecast.

## Accuracy, by itself

986 settled matches, 13 to 23 December, each with its forecast frozen before kickoff (`python v62_shadow.py`).

| | Expected | Real |
| --- | --- | --- |
| Home wins | 433.0 | 435 |
| Draws | 240.2 | 237 |
| Away wins | 312.7 | 314 |
| Real score in the five likeliest | 470.0 | 457 |

V58 does not underrate away wins in this sample. On 759 later matches, learning a sharper or flatter grid was slightly worse than V58 (-0.0026 per match, range -0.0083 to +0.0014). V58 was slightly better than prices alone (+0.0025, range -0.0036 to +0.0070). Neither is proven. Official doubles have won 0 of 15 against 1.4 expected.

`research/v62_shadow_protocol.json` registers two tests before their results exist: midnight against an hour before kickoff on the same matches, and this re-sharpening. A verdict needs 28 unseen days and 1,000 matches.

Already tested nightly by V59 and not repeated here: team strength, expected goals, goal level, absences, goalkeepers, line-ups, price movement, low scores, sharpness and pair choice. None is proven better.

## Limits that remain

* A postponement is known only from the fixture list, up to six hours old, or a stored void record.
* GitHub can start runs late. More requests cannot make a bookmaker update.
* Match-winner, totals and both-teams-to-score prices keep their own older rule (48 hours).
* A price request from before this change has no stored outcome.
* The provider's pre-match feed does not mark suspended prices. The state is read if it ever does.
* The website validates a record's contents. Only the lock and the audit reread the price archive.
* These checks make the pick honest and more likely to be made. They do not raise the chance of a hit.

## Check it

```
python -m pytest -q tests/test_v62_*.py tests/test_v61_owner_lock.py tests/test_v55_collection.py
python v62_late_locks.py
python v62_shadow.py
```

## Undo it

Revert the merge commit. New records name `v62-official-inputs-1` or `v58-owner-midnight-2`, which the older code cannot read, so a day locked after the merge would show as "failed its checks" until this code is back. Earlier days are unaffected either way. Do not delete decision or registration files.
