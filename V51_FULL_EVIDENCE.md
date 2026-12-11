# V51 full-evidence five exact double (tracked side by side)

Owner's request, 11 Dec 2026: stop relying on bookmaker odds plus a guess. Use
team history, head-to-head, form, injuries, line-ups and every other source
the app can reach (API-Football Pro, GOAL API free plan, any other API), with
how much each one counts decided by measurement. Lock 1 hour before the first
kickoff so confirmed line-ups can be used. Run side by side with the official
pick; the owner decides later.

Code: `v51_full_evidence.py` (live pick), `v51_sources.py` (collection),
`v51_model.py` (maths), `v51_research.py` (back-fill, weights, test).
Tests: `tests/test_v51.py`.

## What each pick uses

| Source | From | When |
| --- | --- | --- |
| Bookmaker exact-score odds (V49 probabilities) | API-Football, 4+ bookmakers | refreshed 75 min before kickoff |
| Team history: three seasons, all competitions, plus the full league tables around both teams | API-Football | cached; current season refreshed every 12 h |
| Form | inside the history model (recent games count more; half-life 90/180/365 days chosen by test) | |
| Home side at home, away side away (v2) | the same history, home games only for the home side and away games only for the away side, against what opponents' strength predicted; at least 5 of each, shrunk by 6 games | |
| Head-to-head (v2: every meeting) | API-Football, all meetings it has; time-weighted, other-ground meetings 60%, shrunk towards history by 5 games; last 10 shown | weekly |
| Draw correction (v2) | one fitted factor on draw scores, kept only if it helps on later days | |
| Injuries and suspensions | API-Football | every 3 h, every 30 min in the last 3 h |
| Confirmed line-ups and changes against each team's previous XI | API-Football, GOAL API as back-up | from 90 min before kickoff until found |
| Outside predictions | API-Football `/predictions`, GOAL API `/fixtures/{id}/predictions` | every 6 h |
| Expected goals | Sportmonks (stored, top five leagues) | |

Every locked pick records, per match, what it actually had: games per team,
the home side's last 10 home games and the away side's last 10 away games
(won/drawn/lost, goals, scores), the last 10 meetings (all if fewer), injury
lists, whether line-ups were out, home win / draw / away win from every
source next to V51's own, and which sources carried weight.

## How much each source counts

`v51_research.py` back-fills the same evidence for settled games (API budget
of its own) and fits every weight by maximum likelihood with a prior that
pulls each weight to zero. A source with fewer than 150 settled games gets
weight 0. Weights are fitted on the first 60% of days and scored on the last
40% before the final refit; the report (`data/v47_pro_five/v51/REPORT.md`)
shows the gain over the market alone with its 95% range, and one big-game
double a day V51 against the market. The weights V51 used are copied into
every locked pick.

Until the first fit, V51 has no measured weights and its chances equal V49's
market probabilities; it still records all the evidence.

## Requests and safety

* Own daily budgets: live `V51_DAILY_REQUESTS` (default 800), research
  `V51_RESEARCH_REQUESTS` (default 1,500), GOAL API
  `GOAL_API_DAILY_REQUEST_LIMIT` (default 100).
* Before spending, V51 reads API-Football's `/status` (no quota cost): the live
  job stops collecting once the whole account used 85% of its daily allowance,
  the back-fill at 60%, so the official pick always has requests left.
* A quota or rate-limit answer pauses that provider for 20 minutes instead
  of firing the rest of the requests into it (what emptied the 11 Dec
  official dossier: API-Football refused every request from about 11:00 to
  14:07 UTC on 10 Dec). Error field names are recorded, never messages or keys.
* The official dossier (`v48_dossier.py`) now keeps no all-empty record and
  retries 20 minutes after an empty answer instead of six hours.

## Settings (GitHub repository variables and secrets)

| Name | Kind | Default | Meaning |
| --- | --- | --- | --- |
| `GOAL_API_KEY` | secret | — | GOAL API key (goal-api.com) |
| `GOAL_API_ENABLED` | variable | off | `true` to use GOAL API |
| `GOAL_API_DAILY_REQUEST_LIMIT` | variable | 100 | GOAL API requests a day |
| `V51_ENABLED` | variable | on | `false` stops V51 live and research |
| `V51_LOCK_MINUTES` | variable | 60 | minutes before the first kickoff that V51 locks (25–240) |
| `V51_DAILY_REQUESTS` | variable | 800 | live API-Football requests a day |
| `V51_RESEARCH_REQUESTS` | variable | 1500 | back-fill API-Football requests a day |

## Honest limits

* Goal.com itself has no public data API; GOAL API (goal-api.com) is a
  separate company.
* API-Football usually publishes line-ups 20–40 minutes before kickoff, so at
  a 60-minute lock many matches will not have them yet. Each pick shows
  whether it had them; `V51_LOCK_MINUTES=40` would catch more.
* Earlier versions found no single extra fact that beat the odds on 2,294
  settled games. V51 measures it again with far more evidence; it may still
  find little, and the report will say so.
