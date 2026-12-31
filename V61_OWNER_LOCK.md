# V61: a named pair locks at midnight Sydney

From 30 December 2026 the pair V65 names a day ahead locks the same way, with the ordinary 5% floor. See [V65](V65_OFFICIAL.md).

From 1 January 2027 the official lock is made only after Claude has checked both matches, or half an hour later without that check.

## Claude checks first, then the scores lock (owner, 31 December 2026)

The owner asked that missing data is confirmed and cross-checked with Claude before the games lock.

| When (Sydney) | What |
| --- | --- |
| From about 9 pm (three hours before the lock) | V68's worker asks Claude about both matches: injuries, suspensions, goalkeepers and the kickoff time, also when API-Football has an answer. Names API-Football does not have are added on the data check |
| Midnight | Both checked: the five lock at once, as before. Otherwise the lock waits and is tried on every run |
| 00:30 at the latest | It locks without the check and says so. It waits less when a price list would expire (8 minutes stay free) or when the deadline is near (10 minutes) |

* **What Claude does not find is "not confirmed"**, and the pick locks all the same. For many leagues nobody publishes suspensions, so a rule that needs every fact would leave most days without a pick.
* **No weight.** The check changes no pair, line, chance or price. A replay with and without it gives the same record to the last digit.
* **The order:** the official pair, the owner's own unofficial pairs (same priority as the official one, owner, 31 December 2026), then V68's pair. A day that went back to the automatic rule shortly before a kickoff locks as before.
* **The note** stands beside the decision in `data/zz_agents/claude_first/<day>.json`, for the owner's pairs `<day>-unofficial.json`. The sealed decision keeps its form.
* **Off:** repository variable `CLAUDE_FIRST=off`, or `data/claude_first.json` with `"mode": "off"`. Code: `claude_first.py`.

It has not been shown to raise the chance of a hit. Bookmakers usually know the same news, so the prices already hold it.

## What went wrong on 23 December 2026

The owner named Mansfield Town v Leyton Orient and Inter v Lazio at 20:31 Sydney the evening before. The day got no official pick.

1. Naming a pair only chose the two matches. The scores could be locked only from 06:20 to 06:25.
2. The provider last updated the Inter v Lazio prices at 23:32. At 05:32 they passed the 6-hour limit.
3. `zz-data` still reported "2 of 2 matches" at 06:17. It counted stored price lists, not their age.
4. There was no second attempt and no clear message on the website.

## What changed, from the Sydney day of 24 December 2026

* **Lock**: `v61_owner_lock.py` locks a named pair on the first run from midnight Sydney, or on the next run when it is named later. It tries again on every run until 20 minutes before the first kickoff. A kickoff just after midnight locks an hour before.
* **Prices**: the rules are the same (three bookmakers, updated within 6 hours, received within 90 minutes). The agents warn at 4 h 30 min, and a list counts as ready only while the lock would accept it.
* **Website**: "Saved, not locked yet", the lock time, the last chance and what is missing. After the lock: "Official pick · locked". After the deadline: "Not locked · no official pick".
* **Agents**: a run stays awake through the 20 minutes after midnight, then every 5 minutes until 00:45, and again before the last chance.
* The two kickoffs of a named pair may be any distance apart.

Version 2 of this lock, its price check and its decision states are described in `V62_REPAIR.md`.

Unchanged: the model, the five-line calculation, days without a named pair, and every earlier record. 23 December stays without an official pick.

## Checked

Replayed on the stored data as it stood at 00:01 Sydney on 23 December: the pair locks, with 5.5% estimated coverage. The replay is a test and is not a result.

A midnight lock cannot use confirmed line-ups or later price moves. It does not raise the chance of a hit.
