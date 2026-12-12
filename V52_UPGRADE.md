# V52: calibrated ensemble on V51, robust selection research, settlement and data fixes

Owner's brief: "ZicZac Predict AI V52 — advanced full-evidence intelligence and robust
exact-score prediction engine" (25 sections), and on 13 Dec 2026 (Sydney): **"Merge and
make it live and make V52 predict onwards from now."**

Model version `v52-calibrated-ensemble-v1`. Code: `v52_model.py` (maths), `v52_live.py`
(live predictions), `v52_research.py` (fit and validation), `v52_failures.py` (failure
analysis), `v52_audit.py` (V1-V51 audit, registries, dashboard). Tests: `tests/test_v52.py`.

## 1. What is live, from when

| Prediction | V52 from | Before that |
| --- | --- | --- |
| Every game (seven scores, win/draw/loss) | every game whose own lock (kickoff − 60 min) is at or after `website_routing.V52_START_UTC` | V51's lock stays (13 Dec games that locked before V52 started) |
| One-game pick | Sydney day `V52_FROM_DAY` = **14 Dec 2026** | 13 Dec: V51's, already locked |
| Exact five / ten double | **14 Dec 2026** | 13 Dec: V51's, already locked (Cagliari v Venezia + Como v Bologna) |

* **Production designation ≠ research approval.** V52 is on the website by the owner's
  decision. It is **not research-approved**: no V52 pick has settled yet, and on settled
  history its gain is small and not significant after correcting for the variants tried
  (section 4). `model_identity`, the records (`model_identity.research_approved: false`)
  and `research/v52/DASHBOARD.md` say so separately.
* **V51 keeps running** every cycle, untouched, writing its own records as the shadow
  comparison (`v51_sets`, `v51_game_sets`, ...). From 14 Dec its records say
  `production: false`.
* Lock, pair rule, grace period, missed locks and settlement are V51's (60 minutes
  before the pair's first kickoff, write-once, hashed). The owner's lock time is unchanged.

## 2. How a V52 prediction is made

1. **V51's evidence and grid, unchanged.** Market exact scores pooled with team history,
   home/away form, Elo, head-to-head, similar-strength opponents, rest/congestion, with
   V51's fitted weights in force at the cutoff (`v51_full_evidence.leg_model`). V52 makes
   no API requests: it runs right after V51's collector in the same loop.
2. **The V52 layer** (`v52_model.apply`): V51's grid pooled log-linearly with a
   Dixon-Coles grid fitted to the bookmaker scores, weight `w_dc` fitted on settled games
   before the cutoff (`data/v47_pro_five/v52/weights_history/`, as of the cutoff) and used
   only when it lowered the log loss of the unseen inner days. Current fit: `w_dc ≈ 0.35`,
   moving single-score chances by at most about 0.2 percentage points.
3. **Low-goal and high-goal engines** stored per game (`v52_markets`): 0-0, 1-0, 0-1, 1-1,
   failing to score, under 0.5/1.5/2.5, clean sheets, 2-0 to 3-2, 4+ and 6+ goals, the
   folded 10+ tail; all from the same normalised 11×11 grid, so exact scores, 1X2, BTTS,
   over/under and expected goals always agree (`v52_model.consistency`).
4. **Five lines = arm E**, the five most likely joint lines of the V52 grids. Arms A-G
   are frozen beside them in every record (`v52.selection_arms`) and graded prospectively.
5. Every record holds both models' numbers: `v52_prediction` / `v52_grid` (the record's
   own) and `v51_prediction` / `v51_grid` (V51 on the same evidence at the same cutoff),
   plus `v52_layer` (parameters, file hash, status) and the concentration report.

Folders: `v52_sets`, `v52_world_sets` (comparison), `v52_single_sets`,
`v52_game_sets/<day>/`, `v52_game_missed`, `v52_outcomes`, `v52_failures`, and
`v52/` (`games_preview.json`, `status.json`, `decisions/`, weights, research).

## 3. Software bugs found and fixed (`research/v52/bug_registry.json`)

| # | Bug | Evidence | Fix | Test |
| --- | --- | --- | --- | --- |
| V52-B01 | **Finals starved for hours**: V47's 60-request live bucket (re-pricing + finals) was spent by 16:02 UTC on 12 Dec; no final could be fetched for the rest of the UTC day although the daily bucket had 265 requests left | `requests/2026-12-12.json` live 60/60; capture status `live_request_budget_used`; Cagliari v Venezia (FT ≈15:55) last tried 16:02, stored by another workflow at 20:13; Teuta v Dinamo Tirana still missing at 21:05 | finals fall back to the daily bucket (kind `finals`, ≤ 60/day); pricing never can | `test_finals_fall_back_to_the_daily_bucket` |
| V52-B02 | **No early-elimination state**: a double already lost after its first verified leg showed "Awaiting verified result" | 13 Dec: Cagliari 0-0 rules out all five lines, Como v Bologna still pending | `v51_settle.eliminated`; website: "Five-double lost — second match awaiting final settlement." The double stays pending and is never counted until both legs are verified | `test_early_elimination_is_separate_from_settlement`, `test_website_shows_v52_records_and_the_early_loss` |
| V52-B03 | Layer maths: an exact zero cell (frozen grids are rounded) turned the whole grid into NaN even at weight 0 | found while reconstructing 12-13 Dec | components floored and renormalised; only non-zero terms computed; non-finite → V51's grid, recorded | `test_zero_cells_never_make_nan` |
| V52-B04 | Result queue and re-check listed V51 folders only | `due_results`, `result_recheck.PRIORITY_DIRS` | V52 folders first | `test_v52_records_are_in_the_result_queue` |

Investigated, not bugs: **"zero actual xG"** is Sportmonks xG (6 training games; not
reachable on the existing plan). API-Football provider xG *is* collected (13 Dec legs:
6-10 games per side) and was tested on 956 unseen games: it made predictions worse
(log-loss change −0.00213, 95% −0.00503 to −0.00028), so its weight stays 0. **Line-ups**
are usually unconfirmed at the 60-minute lock (both 13 Dec legs); the 40-minute lock is a
registered V51 shadow arm sealed until 13 Mar 2027 and the owner's lock is not changed.

## 4. Research results (`data/v47_pro_five/v52/REPORT.md`, `research.json`)

2,743 settled priced games (19 Nov – 12 Dec 2026). Walk-forward: the layer refitted every
day on earlier days only (terms chosen on an inner chronological split of those days);
16 test days, 2,207 games; the last 7 days are the final segment. 95% ranges are day-block
bootstraps.

**Layer variants tried (all reported, Holm correction over the four):**

| Variant | Log-loss gain per game | Five-double, points per day | Big-pair hits base / variant | Sign test p | After Holm |
| --- | --- | --- | --- | --- | --- |
| **Dixon-Coles pool (production)** | **+0.00115 (+0.00017 to +0.00211)**, 12 of 16 days better | +0.029 (−0.019 to +0.075) | 99 / 98 of 1,871 | 0.038 | not significant (threshold 0.0125) |
| All eight term groups, forward selection | −0.00193 (−0.00845 to +0.00376) | +0.060 (−0.244 to +0.377) | 99 / 116 | 0.89 | no |
| Conservative forward selection | −0.00249 (−0.00726 to +0.00156) | +0.112 (−0.116 to +0.344) | 99 / 98 | 0.998 | no |
| Low-goal + draw correction (always on) | −0.00128 (−0.00544 to +0.00282) | −0.189 (−0.536 to +0.145) | 99 / 88 | 0.77 | no |

Final 7 days for production: +0.00077 (−0.00098 to +0.00242). Big games only (179):
+0.00285 (+0.00001 to +0.00628). Reading: a small, consistent improvement in the
probability of the real score; **no five-double gain is shown**.

**Five-line selection arms** (4,800 sampled unseen same-day pairs, V52 grids, minus arm E,
points per day): A (V51 max-probability) −0.02 (−0.13 to +0.08); **B diversified cap 2
−0.77 (−1.44 to −0.27), significantly worse**; B3 cap 3 +0.08 (−0.23 to +0.42);
C balanced −0.00; D uncertainty-adjusted −0.27; F Bayesian average −0.19; G scenario-robust
−0.50. None beats E, so E is production and the others stay frozen shadows.

**Low/high-goal calibration (walk-forward):** draws are under-predicted (V52 expected 537,
observed 596, z 2.97; the market base is the same), 0-0 slightly (147 v 165, z 1.52),
4+ goals fine (701 v 720). Correcting draws/low scores directly did **not** help unseen
days (variant 4), so it is not used; it is refitted and re-tested every research run.

## 5. Historical audit V1-V51 (`research/v52/`)

* `version_registry.json`: every version 1-52 with documents, code, data folders, pull
  requests (342, snapshot), frozen series and measured record. V1-V5 left nothing in this
  repository and are marked **unrecoverable**; 19 versions are documented without a frozen
  five-double archive; 29 have frozen records.
* `historical_audit.md/json`: per series. Original prospective frozen five doubles:
  1,198 verified, 96 hits against 67 model-expected — but research arms were frozen on the
  same pairs, so these rows are not independent trials. The clean daily series: V48 daily
  0/5, V51 big 0/1 (12 Dec; 13 Dec lost early, pending), V8 auto 1/25 (expected 2.1).
  V51 every game: 227 verified, exact top score 28 (expected 27.0), top seven 140,
  win/draw/loss 112 (49.3%).
* `failure_analysis.json`: every settled lost frozen double classified (18 categories,
  `v52_failures.py`); grid-based categories where the record kept grids (V51, V52).
* `regressions_2026_12_12_13.md`: the owner's mandatory investigations.
  * **12 Dec** Auxerre 1-1 (V51 rank 1, 12.5%), Elche 0-0 (rank 7, 6.9%; market rank 5).
    Real pair ranked 16th. No registered arm, reconstructed with only earlier data, would
    have contained it.
  * **13 Dec** Cagliari 0-0 ranked 4th (9.7%). It was on no line because a line's chance is
    the product of its two scores: Cagliari 1-1 (13.7%) times Como's four likeliest scores
    beat every line using Cagliari 0-0 (best ≈1.2%, under the fifth line). That is what the
    grids implied, not a software fault; capping concentration was tested and lowered the
    hit rate. **Como v Bologna**: no verified final in the repository at audit time; the
    audit job fills it in when settled (the double is already lost on Cagliari's leg).
* `DASHBOARD.md`: V52 against earlier versions, calibration, provider health, missing
  evidence, failure explanations, approval status. Checking stays in GitHub (owner's
  rule); the website shows only locked predictions and verified results.

## 6. Website

* From 13 Dec every game shown is the newest model's record: V52's where it exists
  (games locking from V52's start), else V51's on 13 Dec; only V52 from 14 Dec. The
  double and one-game pick are V52's from 14 Dec.
* Early elimination: "Five-double lost — second match awaiting final settlement." The
  double stays pending; hit rates count only verified, locked doubles (unchanged).
* The records archive and Exact Five history list "V52 Big" (daily) and "V52 Worldwide"
  (comparison) beside every earlier series; nothing older is rewritten.

## 7. Not done, and why (honest limits)

* **Hierarchical Bayesian, state-space, ML stacking, change-point detection, lineup
  scenarios, tactical/weather/referee features, multi-AI research roles:** not built in
  this release. The existing providers give no tactical/weather/referee data that can be
  frozen before kickoff and tested; the configured AI adapters were failing (V51 audit)
  and repeated AI opinions are not independent evidence. Each would enter only as a weight-0
  challenger through the same validation.
* **Common-opponent source:** still weight 0 (V51 v6 test did not pass on unseen days).
* **70%:** five exact-score lines on two games cover about 6-12% of outcomes by the
  model's own numbers; nothing here makes 70% plausible, and no such claim is made.
* **Sample size (power analysis, two-sided 5%, 80% power):** telling a 7% five-double rate
  from 8% needs about 10,900 settled picks per arm; 7% from 10% about 1,360; 7% from 14%
  about 300. One daily pick gives 365 a year, so a daily series alone cannot prove a small
  improvement: V52's research approval will rest first on probability scores (log loss,
  RPS) over every locked game, which need far fewer games, and on the five-double record
  only for large differences.

## 8. Migration and rollback

* **Deploy:** merging to `main` starts V52 on the next live-loop cycle
  (`scripts/v47_live_loop.sh` runs `v52_live.py` after V51) and the research workflow
  (`.github/workflows/v52-research.yml`, 4× a day). No new secret or paid API.
* **Switch V52 off** (V51 keeps running): repository variable `V52_ENABLED=false`. The
  website keeps showing whatever V52 already locked; to show V51 again for later days set
  `website_routing.V52_FROM_DAY` to a later day (one-line change) — locked records are never
  touched.
* **Full rollback:** revert the merge commit. V52's folders stay in the repository (frozen
  records are never deleted); V51 has run throughout.
* **Promotion rule for later changes:** a new term or arm goes live only after the research
  job shows a gain on unseen days with a 95% range above zero, regression tests pass, and
  the owner approves. The live job never changes weights after a loss.

## 9. Tests

`tests/test_v52.py` (15): zero-cell maths, markets consistency, no term without unseen gain,
too-few-games, walk-forward uses earlier days only, arms valid and E optimal, early
elimination, finals budget fallback, result queue, failure categories, V52 double with both
models' numbers and V51 untouched beside it, layer in force at the cutoff only, games locking
before V52 started are never V52's, missed V52 lock never graded, website shows V52 and the
early loss without counting it. Full suite results are in the pull request.
