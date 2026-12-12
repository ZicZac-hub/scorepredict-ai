# Exact Five history, method registry and adaptive shadow (archive and research upgrade)

Branch `feature/exact-five-history`, based on main at `295aa9c32` (11 Dec 2026 23:47 UTC).
This update adds pages and read-only rebuilds. It does not deploy anything, make paid calls,
change a frozen prediction or result, or promote a model. The daily pick in production is unchanged.

## What is new

| File | What it does |
|---|---|
| `website_routing.py` | One date-based mapping for the website's daily double: V48 daily series before `v51_full_evidence.WEBSITE_FROM_DAY` (12 Dec 2026 Sydney), V51 Big from that day. The main screen (`matchday_site`) and both archives use it. |
| `exact_five_history.py` | Read-only adapters that rebuild every frozen two-match, five-line exact double from the stored files (V6 legacy through V51), validate it, settle it with the `v51_settle` rules and group it by canonical fixture pair. Includes a CSV export with source links. |
| `method_registry.py` | Versioned catalogue (V1 unconfirmed through V51 v4, plus families), with stages, AI use, source files and evidence checks. `research/branch_experiments.json` is a snapshot of experiment-looking branch names (branch-only, not reviewed). |
| `adaptive_shadow.py` + `research/adaptive_shadow_protocol.json` | One pre-registered shadow challenger: adaptive team attack and defence with league shrinkage, blended with V51. It stays off until the repository variable `ADAPTIVE_SHADOW_ENABLED` is `true`. |
| `matchday_site.py`, `website_prediction_archive.py`, `matchday_web/app.js` | Under **All prediction records** there are now **Exact Five history** and **All methods** pages. The archive keeps each record's own `official` flag (`original_official`) separate from its display role. The main match screens are unchanged. |

## Counting rules (as coded)

* **Win:** both legs are verified at regulation full time, with the same provider fixture id and team ids. The two actual scores, in the record's own home-away leg order, must sit on **one** of lines 1–5. Ten-line bets use lines 1–10.
* **Extra time and penalties:** the 90-minute score (`score.fulltime`) counts. Reschedules and voids follow `v51_settle`, which allows a 30-minute kickoff correction.
* **Quarantine:** a set is quarantined if its scores or team identities conflict across the result stores. It is also quarantined if its lines are duplicated, it has fewer than two distinct fixtures, it was frozen after kickoff, or its V47-family hash does not match. A quarantined set never counts. A missing final stays pending and is never treated as a loss.
* **Late evidence:** for V51 v4 and later, evidence timestamped after the decision cutoff makes the set invalid. Older series keep a visible legacy warning.
* **Counting units:** distinct pairs (canonical fixture identity), distinct sets (the five lines, ignoring leg order) and method rows are counted separately.
* **Views:** daily picks, frozen research, private manual picks, revisions (the first pre-kickoff V7 update of each pair only), unselected candidates and re-checks are kept in separate views. Re-checks made after the match never enter a published rate. Private manual picks are left out of the CSV and the published counts.

## Before and after (computed from the files at `295aa9c32`)

The website's daily series for 8–12 Dec is **0/5 for Five** and **1/5 for Ten** (10 Dec, line 10), both before and after this change. These values are computed by the tests, not hard-coded. The model's expected wins for the five settled days are 0.465 for Five and 0.838 for Ten.

Labels changed for one record:

| Day | Record | Before | After |
|---|---|---|---|
| 12 Dec | V48 daily pair (Hamburger SV v Schalke / Elche v Sevilla) | `official: true`, "Daily-pair record" | role "Earlier daily series · not shown that day", `official: false`, `original_official: null` (the record has no flag) |
| 12 Dec | V51 Full Evidence (Auxerre v Toulouse / Elche v Sevilla) | `official: false`, "Research record" | role "Website daily pick", `official: true`, `original_official: false` (as stored) |

The rebuilt counts have the same wins as the published summaries. Some denominators grow because every result store is now read. For example V23 goes from 3/23 to 3/24, V25 robust from 2/22 to 2/23, Professional optimizer from 3/22 to 3/23 and V29 from 2/12 to 2/13. V35, V36, V38 and V39 now count 14–15 settled days, against 7–8 in their published summaries. No new winning pair appeared.

Winning pairs: **16 distinct pairs, 29 distinct sets, 95 method rows** in the original and research records. Including the first pre-kickoff V7 revision of each pair gives **17 pairs, 33 sets, 99 rows**. These totals do not give a combined win rate.

## Not rebuilt / unsupported

* Days with no pick (V27 on 29 Nov, 30 Nov and 7 Dec; V28 on 30 Nov and 7 Dec) count as no-pick days, not losses.
* The V8 same-pair challengers (V12, V13 variants, V7 diversified same pair) exist only as published summaries in `v10_prospective/performance.json`, so they stay summary-only.
* V45 market, independent-leg, V13-selection and common-pair trials have no row adapter yet. They stay summary-only.
* V17 (double chance), V37 (single fixture), V47-R (result pairs), V47-X (variable lines) and every single-match product are different products and are kept out by design.
* Code hashes are not stored in the frozen records, so the pages say "not recorded".
* Git publication times: `python exact_five_history.py --csv out.csv --git-times` adds them when the clone has full history. A shallow clone gives "unavailable".
* Removing one bookmaker at a time cannot be done from a frozen V51 record, which stores pooled grids only. The shadow logs this as unavailable.

## Adaptive shadow challenger (pre-registered)

The protocol is `research/adaptive_shadow_protocol.json`, registered 2026-12-12 00:10 UTC with review day 2027-03-13.

* **Inputs:** the shadow runs on every V51 Big daily pair frozen after registration. It uses the V51 record's own cutoff and only games received by then from the V51 cached team and league lists. It makes no API calls.
* **Arms:**
  * Fixed pair: the challenger, the unchanged V51 and market-only grids on the same pair.
  * Pair choice: the challenger's own pair, chosen on the same slate at the same cutoff, as a separate arm.
  * Diagnostics: five- vs ten-line ranking, 58/60/62% favourite thresholds and changes in which lines are included.
* **Primary comparison:** mean per-day joint log loss, challenger minus V51, with a day-block bootstrap.
* **Promotion rule:** at least 40 settled days, the 95% interval entirely below zero, and no fewer five-line hits than V51. Even then the outcome is only "eligible for the owner's review". Otherwise V51 stays.
* **Sealing:** the report shows only counts until the review day. Records are written once. A missed lock becomes a skip, and no earlier day is ever created.
* **How to turn it on:** set `ADAPTIVE_SHADOW_ENABLED=true` in the repository variables. The live loop step is in `scripts/v47_live_loop.sh`.

## V51 shadow arms (pre-registered 12 Dec 2026, `v51_shadow_arms.py`)

The protocol is `research/v51_shadow_arms_protocol.json` (review day 2027-03-13). None of the arms is official, none is shown as the site's pick, and none is promoted automatically.

| Arm | What it tests | Where it is frozen |
|---|---|---|
| A. All-league pair | V51's own worldwide pick (12 most concentrated games of the day, every league) against the big-game pick, one decision per day | `v51_world_sets` (written by V51 itself) |
| B. Evidence capture | Line-ups of big games **after** V51 has locked them; injuries and API-Football predictions for big games V51 has not covered; fresh odds of the pair's legs in the 15 minutes before the 40-minute lock; xG match statistics get the first 60 requests of each research run; `xg_research` tests an xG component on settled big games once 150 have xG histories | `v51/evidence/…` parts marked `captured_by`, `v51/cache_research/stats_*` |
| C. 40-minute lock | The same V51 Big pair re-priced 40 minutes before its first kickoff (odds, evidence and weights as of then) | `v51_late_sets/<day>.json`; missed locks in `v51_shadow_outcomes/late_lock_40/` |
| D. Calibrated line order | The same pair's lines ranked on the V47-calibrated grid | inside each V51 v4 pick (`shadow_challengers`) |

* **Requests:** arm B has its own ledger (`v51/requests_shadow/`), at most 12 requests a cycle and 150 a day (`V51_SHADOW_REQUESTS`, 0–600), and it stops whenever V51's live ledger is paused. Line-ups are only fetched after V51 locked the game, so no locked pick changes. Injuries and predictions fetched before a game's lock are evidence V51 may use at that lock; their weights stay with V51's existing measured-weight process.
* **Report:** `python v51_shadow_arms.py --report [--xg]` shows evidence coverage at once. The arm comparisons stay sealed until the review day.
* **Switch off:** set the repository variable `V51_SHADOWS_ENABLED=false`.

## Tests

* `tests/test_exact_five_history.py` covers:
  * wrong order, different lines, line 10 and duplicate lines;
  * same fixture twice, kickoff before prediction, an edited hash and late evidence;
  * identity and score conflicts, an unresolved leg, extra time and voids;
  * duplicate trials, no file changes, private data and date routing;
  * reproductions of V47 on 5 Dec (line 2), V50 Strong on 10 Dec (line 4), V48 on 10 Dec (five loss, ten line 10) and the V23 V8 control alone on 11 Dec (line 3);
  * the 8–12 Dec website series and agreement with the main screen.
* `tests/test_adaptive_shadow.py` covers the protocol matching the code, receipt-time filtering, writing once, skips, no records before registration, and the sealed report.
* `tests/test_method_registry.py` covers source files existing, labels, and branch classification.
* `tests/test_v51_shadow_arms.py` covers line-ups fetched only after V51's lock, the per-cycle cap, the 40-minute record written once inside its window (skips after the grace, nothing before registration), re-pricing the same pair as of the cutoff, the sealed report, xG rows using only earlier games, and the back-fill taking xG statistics first.
* `tests/test_matchday_site.py` has an updated archive shape.

## Rollback

* Revert the branch merge (`git revert -m 1 <merge>`), or delete the new files and restore `matchday_site.py`, `website_prediction_archive.py`, `matchday_web/app.js`, `matchday_web/index.html`, `scripts/v47_live_loop.sh`, `.github/workflows/v47-pro-five.yml` and `tests/test_matchday_site.py` from `295aa9c32`.
* No data file is changed by this update. A rollback needs no data repair.
* If the shadow was switched on, set `ADAPTIVE_SHADOW_ENABLED` to `false`. Its records in `data/v47_pro_five/adaptive_shadow/` are separate and can stay.
* To stop the V51 shadow arms without a revert, set `V51_SHADOWS_ENABLED=false`. Their records (`v51_late_sets`, `v51_shadow_outcomes`, evidence parts marked `captured_by`) can stay.
