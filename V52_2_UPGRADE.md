# V52.2 — isolated exact five-double production research

**Status:** research candidate only. V52 remains production; V51 remains the
existing shadow. No original prediction, result, provider configuration or
website file is changed. No additional subscription or API request is required
by this branch. The new research is offline over the authenticated archives.

## Executive finding

The 12 December 2026 UTC V52 report used 2,743 settled priced games and
2,207 test games across only 16 Sydney days. The original V52 layer improved
the average real-score log loss slightly, but did not demonstrate an
improvement in the actual once-daily five-double hit rate. The all-pair
calculation uses overlapping pairs, not independent daily trials.

The V52.1 study found no candidate met all five activation gates. Its
reported 596 actual draws vs 528.3 expected and 165 actual 0-0 vs about 147
expected justify continued calibration diagnosis, not a forced draw/0-0 rule.
The prior draw-preserving-market registration from 14 December remains intact.
The historic V13 strict diversity cap was materially worse, and V52.1
hierarchical, state-space, change-point, venue and stacking experiments are
not reintroduced merely under new names. Provider xG previously worsened
held-out log loss; no xG weight is changed here.

## Confirmed implementation differences

1. `v52_research.day_pairs` counts all overlapping pairs; `v51_full_evidence.walk_day`
   decides one pair when the best eligible pair's first lock is due.
2. `v52_research.build_dataset` starts from the market/Dixon-Coles base;
   `v52_live.leg_model` applies the fitted layer to the full V51 grid.
3. `v52_research.walk_forward` D/F ensemble inputs are market base, V52, DC,
   NB and BIV; `v52_live._arms` inputs are V52, V51 and market. These are
   distinct protocols, not two measurements of the same arm.
4. `v51_sources.evidence(backfilled=True)` can reconstruct past receipt times;
   strict live mode cannot. Strict replay uses the latter only. An absent
   snapshot, changed source history or missing historical weights is not fixed
   by borrowing future information.
5. The 11x11 last row and column represent 10+ categories. The old
   `v52_model.label` does not distinguish them from exact 10. New exact-line
   candidates exclude those cells **without renormalizing their mass away**.
   Existing production and historical records are preserved. Folded-grid
   log loss is labelled as such; WDL within the double-tail cell is ambiguous.
6. `v51_full_evidence.day_window` adds 24 hours after converting midnight to
   UTC, which is wrong on Sydney DST transition dates. The strict comparator
   records the divergence instead of changing production policy. Production
   correction requires a separately reviewed change.
7. Historical schedule/publication receipts are not universal. Actual issued
   records and explicit missed-lock records are separate from ideal-clock
   counterfactual choices. A replay cannot establish publication timing on
   days without those receipts.

## Deliverables and how to run

| File | Purpose |
|---|---|
| v52_2_replay.py | Shared live eligibility, ranker, lock walker, weight history, result policy; one selection/day; real versus ideal clock; DST and frozen-grid parity audit |
| v52_2_model.py | Tail-safe probability primitives, conditional calibration, canonical selection-arm protocol, shared day-bootstrap parameter uncertainty, deterministic exact lines |
| v52_2_layer.py | Reconstruct strict live V51/V52 grids and raw quotes; reject parity failures; compare market-base, full-evidence, transfer and conditional fits using identical application |
| v52_2_research.py | Authenticated frozen-game dataset, calibration, evidence coverage/queue, provider/version inventory, failure ranks, daily metrics and prospective research |
| tests/test_v52_2.py | Synthetic production parity, strict timing, grid/tail/normalization, uncertainty, provider evidence and promotion regressions |
| research/v52_2/PROTOCOL.json | Predeclared development and untouched confirmatory cohort |
| research/v52_2/VALIDATION.md | Existing evidence, new execution status, limitations and promotion conditions |
| .github/workflows/v52-2-research.yml | PR validation and bounded replay; scheduled report every six hours after review/merge |
| .github/workflows/v52-2-shadow.yml | Explicitly opt-in, bounded five-minute shadow scheduler; does not alter production |

Commands (repository root, existing requirements):

```sh
python -m pytest -q tests/test_v52_2.py tests/test_v52.py tests/test_v52_1.py
python v52_2_research.py --day 2026-12-12
python v52_2_research.py --day 2026-12-12 --output /tmp/v522/latest.json
python v52_2_research.py --day 2026-12-12 --day 2026-12-13 --layer-max-cutoffs 40
# Research-only issuance, after enabling the isolated workflow:
python v52_2_research.py --shadow
```

The default research run is intentionally bounded to yesterday's completed
Sydney day and eight authenticated cutoff groups for raw-layer reconstruction.
Explicit days and a larger cutoff cap are available; a capped sample is not
a complete backtest. Default output is under
`data/v47_pro_five/v52_2_research/` (versioned reports, latest report, daily
plans and shadow records). With `--output`, the replay writes a single report
to the supplied path. The validation workflow uses this option to generate its
artifact in the runner's temporary directory. Existing full regression CI runs
on the PR.

## Replay and validation

The baseline calls the existing live `walk_day`, `evaluate_instant`,
`rank_pairs`, `_candidates`, strict `leg_model` and `leg_state`. The
shared cutoff remains first kickoff minus 60 minutes, with the 10-minute
default publication grace. Dates before V52's registration are explicitly
counterfactual; original V52 live comparisons require a genuine issued record.
V51 and V52 can be compared under the same daily framework; the prior V1–V52
registry and archived series are reported separately. Earlier versions without
the required inputs/identical live logic are not purportedly reimplemented.

The standard V52 baseline retains original tail behaviour for parity. New
exact-safe and conditional policies exclude tail cells from candidate lines.
The early-eligible policy takes the best eligible pair whose deadline is now;
the original waits for the overall best eligible pair to reach its deadline.
The shared-parameter joint experiment averages outer products from the **same**
fitted day-block bootstrap draw for both legs, not unrelated arbitrary
correlation coefficients. It is a bootstrap approximation to integration over
parameter uncertainty, not a validated Bayesian posterior. Compare small
(<10 eligible pairs) and large slates separately. Joint-event Brier/log loss,
reliability, issuance, pending, void, abstention and paired daily hit gains
are reported separately; five-line joint coverage is not the product of
leg marginal coverages unless all cross-combinations are included.

The new calibration fits temperature and conditional low-score/draw terms
with ridge shrinkage; market and V51 transfer are compared on identical
V52 fixtures. The original V52 layer study reconstructs raw odds and both
live grids, checks frozen grid tolerances and weight hashes, and uses the
same component definition in fit and application. The nested term-selection
rule is reused from V52. Strict parity failures stay excluded and counted.
No final-period observation enters the fit; insufficient data leaves
research unmeasured, not approved. The shadow challenger uses a fixed daily
training plan, one pair and five exact lines. It does not retune based on
the confirmatory cohort. Local creation time is recorded and missed deadlines
are not backdated. Independent remote GitHub receipt verification remains
a prerequisite before any promotion.

## Evidence and operational policy

API-Football remains primary. GOAL API remains the existing lineup fallback.
The frozen-record coverage audit distinguishes not recorded, explicitly
unavailable, observed and empty/unknown. It maps compact every-game summaries
and recorded provider identities rather than treating absent stats as zero.
League/team/season summaries and a capped advisory evidence queue are
generated. The season-start year is an approximation (July boundary),
not a claim about every league's season. The queue is read-only; it does
not spend requests or override the current live collectors' reserves.
Provider outages, plan entitlements and stale records require separate
timestamped provider diagnostics; existing diagnostics are linked and
status fields are imported. No model call is made and no credit is purchased.
No AI numerical vote is added.

The previous V52 fixes remain intact (budget fallback, early elimination,
zero-cell numerical handling, V52 result queue), and targeted CI retests
them along with the result-sync changes. The existing full CI suite also
runs. Neither CI execution nor a successful historical sample implies
prospective accuracy.

## Mapping to the 28 requested sections

| Section | Implemented or blocked |
|---|---|
| 1 Architecture audit | Confirmed discrepancies above; prior version registry imported. Exhaustive re-audit of every V1–V52 source is incomplete. |
| 2 Exact production replay | Shared live rule, strict as-of, one/day; real versus ideal clock, missing receipts explicit. Full historical per-version reconstruction blocked by archived inputs/logic. |
| 3 Training/live mismatch | Strict raw-input parity and market/full/conditional/transfer comparison implemented, measurements pending sufficient parity-verified games. |
| 4 Selection arms | Separate legacy IDs and one canonical fixed-pair contract. Existing historical arms not relabelled. |
| 5 Joint probabilities | Independence and shared day-bootstrap integration; event Brier/log loss and reliability. League-specific dependence not estimated without data. |
| 6 Optimizer's curse | Slate-size diagnostics, conditional and shared-uncertainty ranking; learned selection-bias shrinkage not validated or implemented. |
| 7 Sequential selection | Original and early-eligible policies; no lock change. Other waiting policies deferred to avoid multiple testing. |
| 8 Calibration | Ridge temperature/conditional terms and transfer; hierarchical/Dirichlet, quote age, bookmaker-disagreement and rank-specific fits not implemented. |
| 9 Draw and 0-0 | Existing decomposition retained, new conditional terms and draw/0-0 diagnostics. Registered DPM unchanged. |
| 10 Opponent strength | Strict replay uses existing V51 opponent-adjusted evidence; incremental 5/10/20-window ablations not implemented. |
| 11 API evidence | Coverage audit/advisory queue; no new collector or budget changes, endpoint-level historical freshness audit incomplete. |
| 12 Match stats | Coverage gaps exposed; new shot/save/set-piece models not validated or fitted. |
| 13 Players/GKs | Coverage diagnostics, prior negative/insufficient evidence recorded; historical participation/replacement modelling not built. |
| 14 Lineups | Existing 60-min cutoff and strict receipt filters preserved; coverage reported; multi-cutoff publication-delay study not yet run. |
| 15 Tactics | Existing formation availability and exploratory evidence; no fabricated tactical variables. New formation interaction model not built. |
| 16 Context | Missing referee/venue evidence identified; no effect fitted. |
| 17 Market | Same raw odds across strict original layer comparison; de-vig/book reliability/market movement ablations not built. |
| 18 Five-line optimization | Exactly five unique exact lines, deterministic ranking, posterior approximation, separate joint/marginal metrics; no forced diversity. |
| 19 Tail correctness | New exact-safe research only; synthetic regression checks; production display correction separate. |
| 20 Longer history | Inventory of frozen evidence and prior series; no invented older odds. Multi-season archive expansion blocked/not executed. |
| 21 Validation | Strict receipt filtering, nested V52 terms, day-block intervals, sealed cohort and power note. League holdout and full multiple-testing correction remain open. |
| 22 Correct objective | Daily hits, issuance, no-pick/void/pending, event losses; all-pair research separate. |
| 23 AI integrations | Prior no-cost status audit imported; no new paid calls or AI weighting. New provider-side calls not executed. |
| 24 Failure diagnosis | Frozen V51/V52 ranks, combination versus leg miss, evidence quality; V52.2 own development shadow ranks. V52.1 ranks absent where not stored. |
| 25 Operational health | Existing original tests retested in workflow; no production changes. Full new runtime/concurrency audit not yet complete. |
| 26 Continuous research | Bounded scheduled report + opt-in shadow job; advisory gap queue, calibration diagnostics, CI. No automatic model promotion. |
| 27 Promotion | Always false in code; requires explicit future review and approval. |
| 28 Deliverables | Reviewable research branch, code, tests, docs, workflows and validation report. Numerical results require completed CI/research and future settled picks. |

## Deployment and rollback

1. Review the PR and both CI workflows. Do not merge if existing or new
   regressions fail or any non-research file was modified.
2. Merge only when approved; this installs research code, not a new official
   engine. The six-hour report job runs only on main. Its outputs are separate
   from all production forecasts. The five-minute shadow workflow requires
   repository variable `V522_SHADOW_ENABLED=true`; opt-in is recommended
   only after resource and result queue review.
3. Confirm the new reports and real before-kickoff publication receipts.
   Missing or late runs remain unissued, never silently reconstructed.
4. Stop shadow issuance by setting `V522_SHADOW_ENABLED=false`; disable the
   two workflows if required. Revert the research PR to remove code, retain
   already archived reports and research records. No V52 settings or website
   change is necessary.
5. Promotion is a separate future PR, after independent statistical review
   and explicit owner approval. It must never edit previous predictions.

No 70% claim. A candidate that does not demonstrate genuine improvement stays
research-only. See the validation status for measured versus unmeasured results.
