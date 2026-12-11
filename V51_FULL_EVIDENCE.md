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
| Recent form (v3) | last 10 games, goals for/against versus what opponents' strength predicted, shrunk by 5 games | |
| Elo (v3) | chronological Elo with goal-difference multiplier over the same games | |
| Player impact (v3) | API-Football season player statistics: share of goals+assists and of defenders'/goalkeeper's minutes missing (injury list, or regulars not in the confirmed XI); frozen into the match record before the lock | daily |
| Rest and congestion (v3) | rest days (cap 7) and games in the last 14 days, home minus away | |
| Calibration temperature (v3) | one fitted power on the whole score grid (over/under-confidence) | |
| Injuries and suspensions | API-Football | every 3 h, every 30 min in the last 3 h |
| Confirmed line-ups and changes against each team's previous XI | API-Football, GOAL API as back-up | from 90 min before kickoff until found |
| Outside predictions | API-Football `/predictions`, GOAL API `/fixtures/{id}/predictions` | every 6 h |
| Expected goals | Sportmonks (stored, top five leagues) | |

Every locked pick records, per match, what it actually had: games per team,
the home side's last 10 home games and the away side's last 10 away games
(won/drawn/lost, goals, scores), the last 10 meetings (all if fewer), injury
lists, whether line-ups were out, home win / draw / away win from every
source next to V51's own, and which sources carried weight.

## v3 (11 Dec 2026): what else changed

* **Evidence gate:** a game is only used when it has the core evidence (team
  history and home/away form); with no such pair the day gets no pick
  (`no_pick_insufficient_evidence`) instead of a forced one.
* **Evidence quality per game** (0-1 with the list of what is missing) and
  the spread between sources' home-win chances. Labelled as evidence
  completeness, never as the chance of winning.
* **Worldwide pick, tracked separately** (`v51_world_sets`): the same model on
  the 12 most concentrated priced games of the day in every league. On the
  test days the worldwide pick had about twice the model-expected wins of the
  big-game pick; it is graded side by side.
* **Full score grids** (V51 and market) are stored in every locked pick, so
  every score's original chance stays on record.
* **Failure investigation after every settled pick:** each real score's rank
  and chance (V51 and market), goal errors, red cards, penalties and own goals
  (API-Football events), line-ups at the lock, evidence quality; each miss is
  classed as pair-combination miss, unlikely score (under 3%: mostly
  randomness) or outside the top lines (a candidate modelling error).
* **Research report** (`data/v47_pro_five/v51/REPORT.md`): every version's genuine
  pre-kickoff record with 95% ranges; per-source later-days test; log loss,
  Brier and RPS against the market; top-score calibration table;
  walk-forward (fit on earlier days, score the next); gain by competition;
  odds 24h / 12h / 6h / 2h / 60m / 40m before kickoff on the same games;
  big-game versus worldwide pick on the same days.
* **Website:** V51 and V51 worldwide picks appear in the prediction history
  as their own rows, exact five and exact ten kept separate.

## On the website from 12 Dec 2026

The owner asked (11 Dec 2026, 6:40pm Sydney) for V51 to make every prediction
the website shows, from tomorrow:

* **Every game:** V51's scores (seven most likely, win / draw / lose) for every
  priced game, a preview until 60 minutes before its kickoff, then locked
  write-once in `data/v47_pro_five/v51_game_sets/<day>/<fixture id>.json` with
  the full V51 and market score grids. Upcoming previews:
  `data/v47_pro_five/v51/games_preview.json`.
* **One-game pick:** the big game of the day whose seven most likely V51 scores
  have the highest chance (core evidence required), locked together with its
  game in `v51_single_sets/<day>.json`.
* **Exact five / ten double:** the V51 big-game double (`v51_sets`), locked 60
  minutes before the pair's first kickoff.
* Days before 12 Dec keep exactly what was shown and locked then. Every older
  version's records stay untouched in GitHub. The official folders
  (`pair_sets` and the others) keep being written as before.
* Website hit rates count only locked, verified predictions, one per game, pick
  or double.

## Re-check of earlier predictions

`v51_research.py` re-runs the newest model on every settled game and double
that was already predicted (every version's pairs, the website's locked games)
and on its own daily big-game double and one-game pick for every past day:
odds and team history only from before each kickoff, weights fitted only on
earlier days. Written to `data/v47_pro_five/v51/recheck.json`, section 7 of
`REPORT.md`, and the website's records page under "Newest model re-check"
(labelled, never mixed into any win rate). It is research made after the
matches, not a prediction.

## v4 (12 Dec 2026): lock timing, settlement and data fixes (no model change)

Found in an audit of main at `3991f8e` (v3): a run 15 minutes before the first
kickoff froze the "60-minute" pick with inputs seen 15 minutes before kickoff
(reproduced on the 12 Dec pair: declared lock 18:45 UTC, cutoff 19:30 UTC).

**Decision cutoff.** One cutoff per pair: its first kickoff minus
`V51_LOCK_MINUTES` (60). The day's lock instants are examined in order, each
as of itself: forecasts, bookmaker quotes, evidence and weights received by
then (`walk_day`, `evaluate_instant`). The pick is decided at the instant its
top-ranked pair locks.

**Grace and missed locks.** A run up to `V51_LOCK_GRACE_MINUTES` (default 10,
max 20) after the cutoff publishes the decided pick from cutoff inputs only.
Later, or if publication finishes after the grace, a write-once missed lock is
recorded in `v51_outcomes/<universe>/<day>.json` and nothing is graded. A day
whose lock window closes without a decision records `no_eligible_pair` or
`no_pick_insufficient_evidence` there. Every game (`v51_game_missed`) and the
one-game pick follow the same rule. `v51/decisions/` keeps the examined
instants (a cache: the walk gives the same answer without it).

**Evidence as of the cutoff.** History lists keep each game's first receipt
time across refreshes (`merge_seen`); results, previous XIs, injuries,
line-ups, predictions and GOAL parts received after the cutoff are rejected
and counted (`rejected_received_after_cutoff`). Research reconstructions are
labelled (`inputs.reconstructed`) and leave back-filled line-ups out. Weights
are those fitted by the cutoff (`weights_history/`).

**Input references.** Each frozen leg has `v51_inputs`: the hash of the exact
quote list eligible at the cutoff with receipt and provider-update times, each
evidence part's path, hash and age, each history list's receipt times and
games hash, the forecast id, and the weights file hash.

**Settlement** (`v51_settle.py`, used by the website and the archive): same
fixture id and team ids; kickoff corrections up to 30 minutes accepted, larger
moves void (rescheduled); the prediction must precede the real kickoff;
regulation score only (AET/PEN use `score.fulltime`); a double settles only
when both legs are verified. V51 doubles and worldwide doubles are looked up
first in the result queue; one-game picks and the newest 60 every-game locks
are queued too.

**Website states** for the double: preview (expires at its declared lock),
locking, locked, pending, verified, void, missed lock, no eligible pair, no
pick (insufficient evidence).

**Data collection.** The leading pairs' late refreshes run first and may use a
reserve (80 of V51's daily and 16 of each cycle's API-Football requests) that
background history and post-match events cannot touch; headroom, endpoint
failures and pauses are reported in `status.json` (`collection_health`). GOAL
fixtures must match unambiguously (both names, kickoff within 30 minutes, one
candidate). Percentages are read with one unit per home/draw/away set. Line-ups
need eleven identified starters per side. History keeps only verified
regulation scores.

**Replay** (`v51_replay.py`, research only): the live policy replayed on as-of
slates for every settled day, end-to-end and on a fixed pair, for the market
alone, the deployed weights (in-sample), the bug-fix build (weights from
earlier days only, sources chosen on an inner split of those days) and the
venue-only and rest-only challengers. Bet 1 hits per verified slate is the
primary metric; Bet 2 is reported separately. See `V51_AUDIT.md`.

## Not done, and why

* **Tactics, playing style, pressing, set pieces, referees, weather, travel,
  manager tenure, first/second-half splits:** no source the app already pays
  for provides them in a form that can be stored before kickoff and tested;
  nothing was invented.
* **Player xG/xA, shots on target, passing:** API-Football's season player
  statistics give minutes, goals and assists; only those are used.
* **Multi-AI research:** the configured AI adapters were failing (HTTP errors
  in the capture logs) and AI agreement is not evidence; final chances stay
  with the tested statistical models.
* **Gradient boosting, bivariate Poisson, negative binomial:** not added; the
  data has about 1,400 games with extra sources, too few to fit them without
  overfitting, and the pooled market model already carries the shape.
* **70%:** five exact-score lines on two games cover about 6-12% of outcomes;
  no version has come close on genuine picks.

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
