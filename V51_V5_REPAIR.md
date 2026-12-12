# V51 v5: evidence repair, 12 Dec 2026

Branch `v51-v5-evidence-repair`, cut from `main` at `0145f881d`. Model version
`v51-full-evidence-v5`. Locked picks of every earlier version are untouched;
the 60-minute lock, the pair rule and the five/ten lines are unchanged.

Everything below was measured on this repository's own settled games
(2,659 priced senior league games, 19 Nov to 11 Dec 2026; 1,604 with extra
evidence). Training days 19 Nov to 1 Dec, unseen test days 2 to 11 Dec
(933 games, 10 days). Nothing in this report is a genuine pre-kickoff record
except where it says so.

## 1. Confirmed weaknesses and their root causes

| # | Weakness | Root cause (verified) | Kind |
| --- | --- | --- | --- |
| 1 | Head-to-head weight exactly 0 | Head-to-head read only the dedicated list, fetched for big games only: 137 of 1,604 research games had a meeting, below the 150 needed to fit. The team and league histories held the meetings all along. | Feature extraction |
| 2 | Actual xG coverage 0 | Two causes. (a) `components()` used only Sportmonks xG (21 games); API-Football `expected_goals` was stored for description only and never reached the model. (b) No match statistics were ever stored: one request per game, competing with histories for the same 1,500-request research budget (`stats_*` files: 0). | Evidence not consumed + collection |
| 3 | GOAL API HTTP 403 (15 on 12 Dec, 46 on 11 Dec) | Probed from GitHub Actions (`scripts/v51_provider_diagnostics.py`, 2 runs): day lists, line-ups, fixture detail and head-to-head answer 200; **`/fixtures/<id>/predictions` answers 403 with a `capability`/`upgrade` body: predictions are not in the free plan.** The client treated that 403 as an authentication failure and paused the whole provider for 20 minutes, so the line-ups and head-to-head calls behind it never ran (99 GOAL parts stored, every one with prediction and head-to-head empty). Fixture matching worked; data retrieval did not. | Plan restriction mis-handled |
| 4 | GOAL day list truncated | Three pages only: 300 of 823 fixtures on 12 Dec. A big game later in the list could not be matched. | Collection |
| 5 | Como v Bologna "disagreement" | Not a mapping error: the prediction is fetched by fixture id and the team ids match. API-Football's `percent` is an **advice split** ("double chance: draw or Bologna" gives 10% / 45% / 45%), not a probability; its own Poisson comparison in the same answer gives Como 83%. Market 60%, Elo 63%, history 55%, home/away 49%, head-to-head 46% agree within about 0.14. The disagreement measure mixed the advice split in with model sources. | Source semantics |
| 6 | Website uses V51 but records say `official: false` | V51 was created on 10-11 Dec as a side-by-side challenger and wrote `official: false`; the owner moved the website to V51 from 12 Dec (`website_routing`), and the flag was never updated. The website was right, the stored flag stale. | Model identity |
| 7 | Recent form, Elo, draw, temperature at or near 0 | Fitted on enough games and tested: no gain on unseen days (see section 4). Elo was "kept" by a margin of 0.00004 log-probability per game, i.e. by noise; its final weight is 0. | Genuine lack of added value (plus collinearity with history/home-away: all are built from the same games) |
| 8 | Injuries, line-ups, players, outside predictions at 0 | Too few settled games: injuries 102 in the training days (150 needed), line-ups at lock 0 (back-filled line-ups are correctly refused as post-cutoff), player season snapshots 3, API-Football predictions 8, GOAL predictions 0 (not in plan). | Sample size |
| 9 | Live grid not checked before publication | A non-finite pooled grid would have been published. None was found; now guarded. | Integrity |

Not weaknesses after checking: the five lines are exactly the five most likely
joint outcomes of the two grids (test); scores above 10 goals are folded into
the grid, not dropped (test); a v5 dry run of the live loop takes the same time
as v4 (11.7 s against 11.4 s) and writes nothing when `publish=False`.

## 2. Software changes

* **Head-to-head from every stored list** (`v51_model.meetings`, used by `components`): dedicated list + team and league histories, one row per fixture, cut at kickoff.
* **Provider xG source** `xg_provider` (`v51_model.xg_rates`): each side's last 20 games with API-Football xG, home side's home games and away side's away games when it has five of them, opponent-adjusted against the fitted strengths, time-weighted, shrunk by six games. Only real provider xG; a game without it is skipped, never filled with goal-based estimates. Only statistics received by the decision cutoff (`v51_sources.evidence`). Weight 0 until it is fitted on 150 settled games and helps unseen days.
* **Batched match details** (`v51_sources.fixture_details`): `/fixtures?ids=` with 20 games per request (verified to return statistics with `expected_goals`, line-ups with formations and per-match player rows). Research: up to 60 requests (1,200 games) first each run, more at the end; live: 3 requests (60 games) per cycle outside the late-refresh reserve. Already stored games are never asked for again.
* **Leak-free player impact** (`players_from_matches`): when no season snapshot was received by the cutoff, a side's player contributions come from its earlier games' per-match player rows only (season totals fetched later would include games after the match).
* **Formations** recorded per leg (usual formation, share, last, confirmed XI formation): descriptive, no weight.
* **GOAL API client**: endpoint families (`fixtures/date`, `fixtures/predictions`, ...); a 402/403 with a plan/capability body switches that endpoint off for the UTC day and costs no further requests; other endpoints keep working. Other 401/403/429: provider pause with exponential backoff (20, 40, 80 min ... max 6 h). Repeated 5xx pause too. Day lists read until the provider says there are no more (max 10 pages) or the wanted game is found; an unambiguous earlier match is reused without a list request.
* **Honest provider status** (`scan.collection_health.providers`): per endpoint `working` / `partly_failing` / `failing` / `not_in_plan`, and an overall `working` / `partial` / `not_delivering_data`. A provider whose key works and whose fixtures match is no longer reported as delivering data.
* **Disagreement** measured over model sources only; outside advice reported apart and flagged as uncalibrated; fixture identity checked by team ids; warnings (`lineups_unconfirmed`, `model_disagreement`, `outside_advice_differs`) shown on the website in plain words, never as a chance.
* **Model identity** (`model_identity.py`): one source of truth. New V51 big records carry `official: true` from 12 Dec and a `model_identity` block (production, role, version, frozen, provisional); the status carries the production model, the owner's decision, and research approval measured separately (currently **not approved**: both 95% ranges include zero).
* **Grid guard**: an invalid pooled grid is never published; the market grid stands in and the leg records why.
* **Ablation report** (`v51_model.ablation`): each source alone against the market and removed from the selected set, day-block bootstrap, Holm correction, written to `research.json` and `REPORT.md`.

## 3. Files

`v51_model.py`, `v51_sources.py`, `v51_full_evidence.py`, `v51_research.py`,
`model_identity.py` (new), `matchday_site.py`, `matchday_web/app.js`,
`scripts/v51_provider_diagnostics.py` and
`.github/workflows/v51-provider-diagnostics.yml` (new), tests:
`tests/test_v51_v5_repairs.py` (new, 19 tests), `tests/test_v51.py` (identity
assertion corrected and extended), `tests/test_v51_shadow_arms.py`
(statistics-first test moved to the batched call).

## 4. Before and after

**Evidence coverage, research games (1,604 with extra evidence)**

| Source | v4 | v5 |
| --- | --- | --- |
| Head-to-head | 137 | **1,202** |
| Provider xG (API-Football) | 0 (not consumed, none stored) | 0 today; collection 1,200 games per research run, 60 per live cycle |
| GOAL predictions | 0 (403) | 0: not in the free plan, now recorded as such and not requested |
| GOAL line-ups / head-to-head stats | blocked by the provider pause | requested normally |
| GOAL day list read | 300 of 823 | until found or the list ends (max 1,000) |
| Player impact (research) | 3 | from per-match player rows once back-filled (injury lists exist for 439 games) |

**Validation on unseen days (2-11 Dec, 933 games, gain in log probability of the real score per game over the market alone)**

| | v4 (research.json, 12 Dec 01:55 UTC) | v5 (same games, offline refit) |
| --- | --- | --- |
| Sources kept | history, home/away, Elo, rest | history, home/away, Elo, rest, temperature |
| Live weights | home/away 0.128, rest 0.095 / 0.070, history 0.005 | home/away 0.131, rest 0.081 / 0.070, temperature 0.0006 |
| Test-day gain | +0.0021 (-0.0017 to +0.0058) | +0.0020 (-0.0016 to +0.0059) |
| Walk-forward daily gain | -0.0010 (-0.0101 to +0.0066) | -0.0015 (-0.0102 to +0.0058) |
| Big games only | -0.0105 (-0.0222 to +0.0026) | -0.0101 (-0.0227 to +0.0022) |
| One big-game double a day, 8 test days | 1 five-win (market 1) | 1 five-win (market 1) |

**Each source on unseen days (v5 ablation)**

| Source | Alone vs market | 95% range | Holm p | Contribution inside the kept set |
| --- | --- | --- | --- | --- |
| History | +0.0005 | -0.0054 to +0.0047 | 1.0 | -0.0009 (-0.0021 to +0.0001) |
| Home/away | +0.0028 | -0.0028 to +0.0070 | 1.0 | **+0.0012 (+0.0005 to +0.0019)** |
| Form | +0.0004 | -0.0051 to +0.0047 | 1.0 | |
| Elo | 0.0000 | -0.0001 to +0.0001 | 1.0 | +0.0002 (-0.0002 to +0.0006) |
| Head-to-head | +0.0006 | -0.0009 to +0.0017 | 1.0 | |
| Rest/congestion | +0.0003 | -0.0016 to +0.0018 | 1.0 | +0.0006 (-0.0014 to +0.0018) |
| Draw factor | -0.0105 | -0.0163 to -0.0027 | 1.0 | |
| Temperature | -0.0002 | -0.0008 to +0.0002 | 1.0 | +0.0001 (-0.0007 to +0.0008) |

Reading: with the head-to-head repaired it is tested properly for the first
time and adds nothing measurable beyond the market; home/away form is the only
source whose own contribution has a range above zero. No source beats the
market on its own after correcting for the number of sources tested.

**New hypotheses tested here (report only, no live change)**

* Low-score correction (one factor on 0-0, 1-0, 0-1): fitted +0.18, unseen-day gain +0.0004 (-0.0032 to +0.0049).
* Goalless-draw correction: fitted +0.13, gain +0.0007 (-0.0015 to +0.0025).
* The 0-0 surplus in the calibration table (observed/expected 1.14, z 1.87) is one of 26 scorelines; it is not significant after correction.

**Rescoring the upcoming games with v5 (45 candidate legs, 12 Dec 05:30 UTC)**:
the most likely score is unchanged for every game; the largest change of any
grid is 0.6% of probability (total-variation distance). Locked picks are not
rescored. The newest-model re-check of earlier games (`recheck.json`) is
rewritten by the research job after the merge and stays separate from the
live record.

## 5. The first V51 failure (12 Dec: Auxerre v Toulouse 1-1, Elche v Sevilla 0-0)

* Auxerre v Toulouse 1-1 was V51's most likely score (12.5%).
* Elche v Sevilla 0-0 was 7th in V51 (6.9%) and 5th in the market (7.4%). The home/away source expected Elche to score more at home (1.52 goals) and moved V51 to 1.19 + 1.55 goals against the market's 1.08 + 1.57, which pushed 0-0 below 2-1 and 1-2.
* The real pair (1-1, 0-0) had a joint chance of 0.86% and ranked 16th of all pairs in V51; **with the market alone it ranked 13th**, also outside both bets. Line-ups were not confirmed at the lock; one own goal; no red card or penalty.
* Verdict: ordinary randomness (an outcome below 1%) with a small model contribution (rank 13 to 16). The low-score corrections above were tested because of it and are not supported yet.

## 6. What 70% would take

* The best pair of the day (highest five-line chance among eligible pairs) had a five-line chance of **7.1% median, 9.2% best** for big games and 11.6% median, 14.8% best across every league (23 days).
* The single most likely score of a game has a median chance of 12.4% (best 20.5%).
* So a calibrated model cannot reach 70% for five two-game exact doubles: each line is the product of two exact scores. 70% stays a research target, not a claim.
* Slates needed to show an improvement from 7% to 9% (one-sided 5%, 80% power): about 1,091 (three years of daily picks); 7% to 10.5%: 375; 7% to 14%: 103.

## 7. Tests

`pytest -q` on this branch: **2,474 passed, 21 skipped**; 1 failure and 3
collection errors, all `ModuleNotFoundError: streamlit` (package installs are
blocked in this environment; CI installs it). New: 19 targeted tests in
`tests/test_v51_v5_repairs.py` (head-to-head extraction and cut-off, xG
consumption and leakage, cut-off on statistics receipt, batching, GOAL circuit
breaker and backoff, day-list paging, disagreement, identity, research
approval, grid integrity, tail folding, five-line optimality, provider
health, leak-free player impact, website warnings). No test was weakened: the
one changed assertion (`official` of a website-day record) now states the
owner's decision and checks the new identity block as well.

## 8. Remaining blockers

* Provider xG and per-match players need back-fill before they can be fitted (a few research runs at 1,200 games each); weight stays 0 until then.
* Confirmed line-ups at a 60-minute lock: 0 of 2 legs so far; the 40-minute shadow test continues (sealed until 13 Mar 2027).
* GOAL predictions are outside the free plan; per the owner's rule no subscription is bought.
* Research budget: the first research run of a UTC day can use the whole 1,500 requests; statistics now go first, but histories still dominate.

## 9. Next highest-priority experiment

After about 150 settled games with provider xG in the training days: fit
`xg_provider` alone and inside the kept set, with the same day-block ranges
and Holm correction. In parallel, test whether the two legs of a pair are
conditionally independent (shared-day residual correlation of the joint rank),
which the five-line coverage assumes.
