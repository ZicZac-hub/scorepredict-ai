# V51 audit, 12 Dec 2026: lock timing, settlement, data collection and evidence

Audited reference: `main` at `3991f8e` running `v51-full-evidence-v3`. The
branch `v51-full-evidence` holds the older v1 and was not used. This work is
on branch `v51-accuracy-fixes`, cut from `main` at `e3446a3eb`. **Nothing here is deployed:**
the live loop and the website keep running v3 from `main` until the owner
merges.

The product: one eligible big-game pair per Sydney day; Bet 1 = the five most
likely joint regulation scorelines, Bet 2 = those five plus the next five.
Primary metric: Bet 1 hits per verified eligible slate.

## 1. Reproduction of the late lock (v3)

`freeze()` locked whenever a run happened after the lock instant, with
`cutoff = now`. A run 15 minutes before the first kickoff therefore froze a
pick labelled "60 minutes before kickoff" with every input seen up to then.

On the real 12 Dec pair (copy of the data, v3 code):

| | v3 (`main`) | v4 (this branch) |
| --- | --- | --- |
| Run at 19:30 UTC (15 min before the 19:45 kickoff) | **frozen**, `cutoff_utc` 19:30, `locks_at_utc` 18:45 | **missed lock** recorded, nothing frozen |
| Run at 18:50 UTC (5 min after the 18:45 lock) | frozen with cutoff 18:50 | frozen with cutoff 18:45, inputs received by 18:45 only |

Regression: `tests/test_v51_lock.py::test_run_15_minutes_before_kickoff_does_not_freeze_a_60_minute_pick`
fails on v3 and passes on v4.

## 2. What was wrong and what changed

| # | Finding (v3) | Fix (v4) | Where |
| --- | --- | --- | --- |
| 1 | Pick frozen at whatever time a run happened after the lock; inputs up to that time | One shared decision cutoff per pair (first kickoff − 60 min); the day's lock instants walked in order, each as of itself | `v51_full_evidence.walk_day`, `evaluate_instant`, `decide_day` |
| 1 | No notion of a late run | Publication grace (`V51_LOCK_GRACE_MINUTES`, default 10, max 20) using cutoff inputs only; then a write-once missed lock; a closed lock window records no pick | `v51_outcomes/<universe>/<day>.json` |
| 1 | History lists overwritten; results received after the lock used | Per-game receipt time kept across refreshes; history, previous XIs, injuries, line-ups, predictions and GOAL parts received after the cutoff rejected and counted | `v51_sources.merge_seen`, `received_games`, `evidence` |
| 1 | Weights file in force at publication, not at the cutoff | Weights in force at the cutoff (`weights_history/`) | `load_weights(as_of=)`, `v51_research` |
| 1 | No record of which inputs a pick used | `v51_inputs` per leg: hash of the exact eligible quote list, receipt and provider-update times, part paths/hashes/ages, history list receipt times and hashes, forecast id, weights hash | `odds_reference`, `leg_inputs` |
| 1 | Every-game locks and the one-game pick had the same late-lock bug | Same cutoff/grace/missed rule | `board`, `v51_game_missed/` |
| 2 | V51 records not in the result queue | V51 doubles and worldwide doubles in the headline queue; one-game picks and the newest 60 every-game locks queued (bounded) | `v47_worldwide.due_results` |
| 2 | Kickoff policy differed: ingestion ±5 min, grading exact equality, voids exact equality; a 10-minute correction stayed pending for ever | One policy: same id and team ids; corrections ≤ 30 min accepted; larger moves void (rescheduled); prediction must precede the real kickoff; voids matched to the frozen kickoff ±30 min | `v51_settle.py` |
| 2 | — | Regulation score only (AET/PEN `score.fulltime`); a double settles only with both legs verified | `v51_settle.leg_state`, `pair_state` |
| 2 | Website graded V51 with V49's grader, archive read a status snapshot | Both grade the same frozen file with `v51_settle.grade_pair_dir` | `matchday_site._v51_doubles`, `website_prediction_archive` |
| 2 | Preview lines kept showing until kickoff | Preview expires at its declared lock; states: preview, locking, locked, pending, verified, void, missed lock, no eligible pair, no pick (insufficient evidence) | `matchday_site`, `matchday_web/app.js` |
| 3 | Post-match events fetched before the pair's legs; no reserve | Late refreshes of the leading pairs first, with a reserve (80/day, 16/cycle of V51's API-Football requests) background work cannot touch; events last | `collect`, `Ledger.take(reserve)` |
| 3 | Failures counted without endpoint; no headroom | Endpoint failures, headroom and pauses in `status.json` → `collection_health` | `Ledger` |
| 3 | GOAL match: first fixture with similar names within 3 h | Exactly one candidate, both names on the right sides, kickoff within 30 min; older loose matches unused | `goal_match` |
| 3 | `'0.5%'` read as 50%; mixed units accepted | One unit per home/draw/away set; mixed or impossible sets rejected | `percent`, `percent_triplet` |
| 3 | Line-ups with 10 starters accepted | Eleven identified, distinct starters per side | `parse_lineups`, `goal_lineups` |
| 3 | History used `goals` (with extra time) when `fulltime` was missing | AET/PEN need `score.fulltime`; FT totals that disagree are dropped | `compact_fixture` |

No model maths and no weights procedure changed (`VERSION` is
`v51-full-evidence-v4`, "bug fixes only"). Records made by v3 are untouched.

## 3. Tests

New: `tests/test_v51_lock.py` (7), `tests/test_v51_settle.py` (4),
`tests/test_v51_data_checks.py` (7), `tests/test_v51_replay.py` (3), plus website
state and archive/website agreement tests. Two existing V51 tests were updated to
the as-of weights and the no-pick-at-window-close rules.

Full suite: **2,299 passed, 21 skipped** (`pytest -q`, excluding the three
Streamlit-only UI files and one Streamlit test, which need Streamlit; CI runs them).

The replay is checked against the live code: on a synthetic slate the replay
chooses the same instant, pair and five lines as `freeze()`
(`test_replay_matches_the_live_freeze_and_grades_bet1_per_slate`).

## 4. Evidence (replay of the live policy, `v51_replay.py`)

21 settled Sydney days (21 Nov – 11 Dec), live policy replayed at each lock
instant with forecasts and prices received by then. Evidence before 11 Dec is
reconstructed (lists fetched later; a result counts 2h15m after its kickoff;
back-filled line-ups unused). The final segment (5–11 Dec, 7 days) was not
used to choose anything in this audit. Note: v3's earlier research looked at
2–10 Dec, so that segment is not fully untouched for v3's own choices.

**Bet 1 (primary), end-to-end, all 21 days**

| Method | Verified slates | Wins | No pick | Hit rate (95%) | Expected hits | Mean coverage |
| --- | --- | --- | --- | --- | --- | --- |
| Market only | 19 | 1 | 2 | 5.3% (1–25%) | 1.31 | 6.89% |
| Current v51 weights (in-sample) | 19 | 1 | 2 | 5.3% (1–25%) | 1.32 | 6.93% |
| Bug-fix build (weights from earlier days) | 19 | 1 | 2 | 5.3% (1–25%) | 1.31 | 6.87% |
| Venue only (shadow challenger) | 19 | 1 | 2 | 5.3% (1–25%) | 1.32 | 6.93% |
| Rest only (shadow challenger) | 19 | 1 | 2 | 5.3% (1–25%) | 1.31 | 6.91% |

Pending 0, void 0, missed locks 0 (cannot occur in a replay). The one win is the
same slate (3 Dec) for every method.

**Final segment (5–11 Dec, 7 verified slates):** Bet 1 0 wins for every method
(expected 0.49–0.50); Bet 2 0 wins (expected 0.88–0.90).

**Bet 2, end-to-end, all days:** market 3/19, current v51 3/19, bug-fix 2/19,
venue 2/19, rest 3/19 (expected 2.35–2.37).

**Fixed pair** (every method on the market's pair, same instant: score ranking
only): Bet 1 1/19 for every method. Joint log-probability of the real scores,
paired per Sydney day against the market (19 days): current v51 +0.005
(−0.061 to +0.076), bug-fix −0.017 (−0.080 to +0.046), venue −0.003 (−0.062 to
+0.061), rest +0.015 (−0.001 to +0.034). No method separates from the market;
rest is the closest, and its range still includes zero.

**Calibration (Bet 1, 19 slates):** predicted coverage 4–9% per slate,
observed 1 hit in 19 (5.3%); per-band counts are in `REPLAY.md` and are too
small to read.

**Live frozen records (genuine pre-kickoff), for reference:** official daily
pair 0/4, V47 sets 1/7, V49 0/3, V50 big 0/2, V50 strong 1/2, V50 CL Pro 0/1,
V45 1/5, V51 none settled yet.

Full tables, segments and per-day choices: `data/v47_pro_five/v51/REPLAY.md`
and `replay.json`.

## 5. Recommendation (owner decides)

* Merge the bug-fix build for integrity: it changes when and with what a pick
  is made, not how scores are ranked. In the replay its Bet 1 record equals the
  market's and the current weights' (1/19).
* Keep the venue-only and rest-only challengers in shadow. Neither showed an
  improvement on unseen slates; nothing should be promoted on this evidence.
* With about 7% coverage per slate, about one Bet 1 win is expected every
  14 slates; distinguishing a 1-point improvement needs hundreds of slates.

## 6. Limitations

* Reconstructed evidence before 11 Dec; V47 market settings (temper, rules)
  are today's for every method.
* The replay enumerates instants from every big game known afterwards
  (a superset of the live instants, which gives the live decision).
* Weights fold choices use an inner 70/30 split of the earlier days; the
  half-life (365 days) is the deployed one.
* Instants missed by a long loop outage are re-scanned every 15 minutes; a
  game first priced and locked inside one such step could be overlooked.
