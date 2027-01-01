# V68, the consensus testing engine

V68 asks V65, V66 and V67 the same question at the same moment, seals each answer, and only then combines them into one test pick a day: two matches, five exact-score lines. **V65 stays the official engine.** V68 writes only below `data/v68`, and no other engine reads a forecast there. V65's lock only looks whether Claude has checked its two matches.

It is not shown to win more often than V65. A realistic rate for five exact-score lines is 8 to 12 in 100 days. See [research/v68/REPORT.md](research/v68/REPORT.md).

Page: `https://ziczacscorepredict-ai.streamlit.app/?view=v68`

```mermaid
flowchart TD
  D[Stored results, prices, line-ups] --> V[One read-only view at one moment]
  V --> A[V65 answers every match]
  V --> B[V66 answers, no price]
  V --> C[V67 answers]
  A --> S[Three sealed answers]
  B --> S
  C --> S
  S --> P[One combined grid per match]
  P --> R[Every pair of the day, 10,000 score pairs each]
  R --> L[Midnight Sydney: one pair, five lines, locked once]
  L --> K[Checked by separate code]
  L -.-> T[T-120, 90, 60, 45, 25: own records, never the pick]
  L --> G[Verified 90-minute results, grade, review, running record]
```

## A day

| Sydney time | What happens |
| --- | --- |
| Up to 7 days before | Every open senior match is worked out again and again. Without fresh prices a day is "researching", never a pick |
| 14 minutes before the lock | Prices that would be too old at the lock are asked for again |
| From three hours before | Claude checks V65's official pair, the owner's own and V68's pair: injuries, suspensions, goalkeepers, kickoff time |
| Midnight | All three engines at one cutoff. The best pair is locked once, after Claude has checked it. A pair he has not checked yet is held and worked out again every four minutes, 30 minutes at most (`claude_first.py`). If a pair starts before 1 am, an hour before its first kickoff |
| Until 4 am | Tried again every ten minutes when no pair passes. Then the day has "no qualified pick" with its reasons |
| 120, 90, 60, 45 and 25 minutes before | The same two matches again, each as its own record. A moment that passed is written down as missed and never made up |
| After the lock, unofficial | Claude looks for prices API-Football did not have, and for absences. About 50 and 24 minutes before each kickoff it looks for the line-ups |
| From six hours before each kickoff, last of all | RapidAPI gives the expected goalkeepers when API-Football, GOAL API and Claude have none. Five hours after the match it gives the statistics when API-Football measured no expected goals (`v68_last.py`) |
| After the matches | Verified scores, grade, review, running record. A correction adds to the record and keeps the earlier grade |

## V68 on V65's official pair and on the owner's own pairs

Owner, 1 January 2027: V68 scores these pairs every day with the priority of an official pick, and V65 stays official. Code: `v68_pairs.py`, worker 27 "Named pairs".

| What | How |
| --- | --- |
| Which pairs | V65's official pair, and every pair written into `v59_owner_pair.EXTRAS` and `EXTRAS_2`. Only the two matches are read before the lock, never V65's lines |
| The evening before | A provisional five from 30 hours before the lock, every 45 minutes while three price lists count. A research file for both matches |
| Midnight | Locked once, before V68's own pick is worked out, from three sealed engine answers at one moment. It waits for Claude's check of the pair, half an hour at most. A pair named later follows at once |
| No fresh prices | Asked for again every 40 minutes and tried on every pass until five minutes before the first kickoff. Then a sealed note says that there is no five, and why |
| 120, 90, 60, 45 and 25 minutes before | The same calculation again, each as its own record. It never changes the five |
| After the matches | Graded from the same verified scores, beside V65's locked five for the same pair |

- **The same rules as V68's own pick**: combination, five lines, price limits, seals and audit. Only the 5% floor is missing, because the pair was named by somebody and not chosen by V68. The record says so (`line_rule.floor`).
- **Outside research**: Claude and the other AI services are asked about these pairs before V68's own. The day's limits stay as they are, so on a day with several pairs V68's own pair can go without. Weight zero as before.
- **When V65's official pair changes**, the new pair gets a file of its own and the old one is no longer counted.
- **Counted apart** (`named_by_others` in `scoreboard.json`). Nothing of it is part of V68's record or of `protocol.json`.
- **Records**: `pairs` and `pair_moments` (written once), `pair_results`, `pair_views` (provisional). GitHub holds them. The PostgreSQL copy does not list these folders yet.
- It has not been shown to win more often than V65's five on the same pair.

## RapidAPI, the last option

Owner, 1 January 2027: RapidAPI is asked last, for what it has. Code: `v68_last.py`, and `rapidapi_client.py` as the only door to it.

| What | How |
| --- | --- |
| Which API | Free API Live Football Data, free plan: 100 requests a month. What was really received: match lists, an eleven for each team, 45 statistics of a finished match |
| What it does not have | Injuries and suspensions. Its odds were empty for both matches that were looked at. Neither is asked |
| For whom | The matches with a check card: V65's official pair first, then V68's and the owner's own. Statistics only for the official pair and the owner's own |
| Elevens | Always "expected". The answer does not say whether a line-up was announced, and one was there two days ahead |
| Refused | Another kickoff or swapped sides, two matches that look alike, not eleven players, players of another club, not one goalkeeper, an old line-up |
| Cost | Each day gets its share of the month, the official pair's share is kept, and a tenth of the allowance is never touched. No request can subscribe or upgrade |
| Weight | None. It fills the check card that the V65 and V68 pages show. `v68_last.known` gives the records to any version or agent, with a cutoff |
| Off | Repository variable `RAPIDAPI=off` |

Another subscription: run the workflow "RapidAPI subscriptions". It writes which APIs the key opens to `data/rapidapi/subscriptions.json`.

## The rules

- **What a match needs:** V67's forecast (three price lists that still count, eight earlier matches of each team) and one more engine.
- **The combination:** 92.1% V67, 7.5% V65, 0.4% V66, sealed in `data/v68/weights.json`. When an engine has no answer the others keep their shares in proportion.
- **The pair:** the highest chance of five lines, nothing taken off. Discounts for missing evidence were tested and are not supported. Open PR #509 would add more of them to V65 and count the same gap twice.
- **The five lines** cover both teams (owner, 31 December 2026). In neither match may all five need one result or leave one team without a goal. The likeliest five that meets this is used, with at most two of the five likeliest replaced by pairs ranked 6 to 40, when it keeps 92.5% of their chance and at least 5%. Otherwise only the result is covered, otherwise rule B stays (line five moves when all five need one result and it keeps 95% of its chance). In the replay the hits were level: [research/v68/BALANCED.md](research/v68/BALANCED.md).
- **Agreement** is three separate questions: the same pair, shared lines, and high confidence in an engine's own history (from 30 days). It has no weight. A missing engine never counts as agreement.
- **Rule B and rule H** are worked out on the same pair, saved in the same decision and counted apart, like seven more ways to write the lines. The pairs ranked 6 to 10 are counted as a "second five". There are never ten lines.

## Claude as data checker, for V65 and V68

Every chosen match gets a card (`v68_check.py`): V65's official pair, V68's pair and the owner's own pairs, each match once. Eight items: kickoff time, teams, prices, injuries, suspensions, line-ups, goalkeepers, expected goals. Each is present, old, missing or in conflict, with source and time.

- **Before the lock Claude checks V65's official pair, the owner's own pairs and V68's pair in any case** (owner, 31 December 2026), in this order, from three hours before. The locks wait for it, half an hour at most: [V61_OWNER_LOCK.md](V61_OWNER_LOCK.md). Players that API-Football's list does not have are added to the card.
- **Otherwise he is asked only for what is missing.** Line-ups about 50 and 24 minutes before the kickoff.
- **Money for the check.** It may also use what V65's outside panel has not spent of the day's US$5, and the panel then stops sooner by as much. The one limit stays.
- **An empty injury list is "not known"**, never "nobody is out".
- A fact counts only with a page Claude really opened, a line-up only with two different sites. A disagreement counts only when both sides stand on opened pages of different sites.
- Claude also says in one sentence how the favourite could fail. The page calls it an opinion.
- **Weight zero.** No engine, pair or line reads a card. The last card before the kickoff stays and is compared with the real line-ups and the score.
- Shown on V68's page and beside V65's official and unofficial picks: found, still missing, source, time, cost. Off: `V68_HELPER=off`.

## The Claude helper, unofficial

Claude looks on the web for what API-Football does not have yet: line-ups, absences, and prices of matches without any. It has weight zero. It changes no forecast and no later moment of V68, and no pick of V65. A lock waits for its check of the pair, half an hour at most. Everything it writes lies in `data/v68/helper` with a record of its own.

- **Only what stands on an opened page counts.** A name, date or price must be found in the text of a page Claude really opened. The rest is left out and counted. The text of pages is never stored.
- **Line-ups need two different sites with the same announced players.** On 30 December 2026 a match report gave the predicted players as the real ones, and five of 22 were wrong. Each team is judged by itself, because club news often shows one team alone. Two pages that differ about one team confirm nothing together.
- **Prices need three bookmakers with different win/draw/win prices.** Eight names on one comparison page had one and the same list.
- **The unofficial pick:** V68's own way to choose, once a day after the lock, on V68's matches and those that only the web had prices for. Without a web price there is none.
- **Compared with API-Football by itself:** web prices of V68's own two matches at once, the others when API-Football's prices arrive, line-ups after the match. After 100 price comparisons the owner can judge whether Claude may be a backup. No program decides it.
- **An answer that cannot be used** is asked for again before a lock, three times at most for each match. `data/v68/helper/rejected` says why: cut off, broken JSON and where, or no answer at all. The next question asks for a shorter answer. On 31 December 2026 two answers about Millwall v Wolves were lost without a reason.
- **Never in the way:** no question starts within 200 seconds of a lock or a later moment. The one exception is the check that V68's lock is waiting for.

## The parts

| File | Does |
| --- | --- |
| `v68_config.py` | Switch, places, times, sealed settings |
| `v68_view.py` | The read-only view that gives all engines the same evidence |
| `v68_engines.py` | V65, V66 and V67 by their own code, each answer sealed |
| `v68_math.py` | Combination, ranking of all score pairs, ten line strategies, shared risks |
| `balanced_five.py` | The rule that covers both teams, one place for V68 and for the comparison beside V65 |
| `v68_pairs.py` | V68's five for V65's official pair and the owner's own pairs: lock, later moments, research, record |
| `v68_named.py` | V65's best pair of all matches at midnight beside the pair it had named, counted on the same days |
| `v68_consensus.py` | The three agreement questions and the levels |
| `v68_select.py` | The one decision, the later moments, the open days |
| `v68_collect.py` | V68's own few price requests, inside the account's reserve |
| `v68_dossier.py` | The research file of both matches, with 100,000 drawn courses |
| `v68_ai.py` | Claude and the other AI services: weight zero, sources checked, daily limits |
| `v68_helper.py` | The Claude helper: its questions, what counts as found, its money |
| `v68_check.py` | The data check of every chosen match, for V65 and V68 |
| `v68_budget.py` | Asks the owner on GitHub before Claude costs more than the daily limit, and reads his answer |
| `v68_unofficial.py` | When the helper is asked, the unofficial pick, the comparisons and their record |
| `v68_results.py` | Grades, reviews, record, promotion checklist |
| `v68_agents.py` | The 27 workers. Each says whether it is a program, a calculation or an outside AI |
| `v68_notify.py` | Telegram messages, a dry run until the owner names a place |
| `v68_database.py` | What the PostgreSQL copy says about itself |
| `v68_worker.py` | One pass, the loop, publishing, `--check` |
| `v68_site.py`, `v68_web/` | The page |

`.github/workflows/v68-testing.yml` keeps it running. A pass every five minutes, every minute near a lock.

## Limits a day

| What | Limit |
| --- | --- |
| Football provider, V68's own requests | 240 (160 before the named pairs came, 1 January 2027). None when the account is over 85% (60% for the whole-day price look) or the official reserve is touched |
| Claude | $5 a UTC day for V65 and V68 together (owner, 31 December 2026, before that $2), by the exact model's price (`claude_costs.py`). V65's outside panel has $0.75 of it and V68 $4.25: the research on the pair stops at $1.75 and takes at most 8 questions, the helper uses what is left. The day's record of both: `data/v68/usage/claude.json` |
| Claude beyond that | Only after the owner's own answer, for that one day. See below |
| Each other AI service | 8 questions |
| Telegram | 20 messages, only after the owner turns it on |

**Asking the owner for more** (`v68_budget.py`). When a question that is due no longer fits into the day's money, the worker opens an issue on GitHub that is assigned to him. He answers under it: `yes` (up to $2 more), a number (his own total for the day, at most $20) or `no`. Only a comment from his own account counts, because the repository is public. The addition holds until the UTC day ends, 11 am in Sydney's summer, and the next day starts at $5. Without an answer nothing more is spent and the picks lock as usual. He is asked again only when an allowed total is used up too, never after a `no` that day. V68's page shows an open question with its address. State: `data/v68/usage/claude_budget.json`.

Turn all AI off with the repository variable `V68_AI=off`, or the helper alone with `V68_HELPER=off`. To send Telegram messages, add the secrets `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` and set the variable `V68_TELEGRAM=send`.

## Can it replace V65?

Not by a program. `data/v68/protocol.json` was sealed before the first forecast. It is protocol 2: the five lines changed before any day was locked, and protocol 1 is kept in `data/v68/protocols`. It asks for at least 60 days and doubles beside V65, 1,000 matches, more real hits than V65, an exact paired test at 0.05, an independent check and the owner's approval. A first look is allowed after 28 days and 400 matches.

## Switch it off, or take it back

1. At once: repository variable `V68_ENGINE=off`, and cancel the running "V68 testing engine" job.
2. By commit: `{"mode": "off"}` in `data/v68/switch.json`.
3. Completely: revert the pull request. Nothing else depends on it. Saved records can stay.
4. The fives for named pairs alone: revert their pull request. V68's own pick, V65 and every saved record stay.
5. The balanced five alone: put `data/v68/protocols/v68-weights-1.json` and `v68-protocol-1.json` back as `weights.json` and `protocol.json`. Rule B is then issued again. Do it between two locks, and start a new protocol number if a day was locked.
6. Database: `select cron.unschedule('ziczac-v68');` stops the copy. The rows stay.

V65, V66 and V67 go on unchanged in every case.

## Check it

```
python v68_worker.py --check       every seal, time, identity, grid and chance, worked out again
python v68_worker.py --status      the workers and the records
python -m pytest -q tests/test_v68_*.py
```
