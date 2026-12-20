# Exact five-double: audit, certification and the coverage ceiling

**Date:** 20 December 2026 (Sydney)
**Scope:** audit of the live prediction path, certification of the joint
selection engine, and a measured answer to the 70% five-double target.
**Reproduce:** `python3 exact_five_ceiling_audit.py --json data/exact_five_ceiling_audit.json`

Every figure below comes from forecasts already frozen in this repository and
from verified regulation-time results in `data/v47_pro_five/results`. No
forecast was refitted, reselected or rewritten, and no locked prediction was
changed. No live API call was made — none was reachable from the audit
environment, which is itself recorded as a blocker in section 7.

---

## 1. Audit scope and a correction to the brief

The upgrade brief was written against **V52.5**, naming merged PR #367 as the
latest state. PR #367 is real and merged (14 December 2026), but the branch has
since advanced through **PR #397**. The live path today is **V55**, not V52.5:

| Release | Merged | Subject |
|---|---|---|
| #388 | 18 Dec | V54: every goal price, official double from every covered league |
| #392 | 19 Dec | Do not count a GOAL API probable eleven as a confirmed line-up |
| #393 | 19 Dec | Defer re-scoring when API-Football's day is 60% used |
| #395-#396 | 20 Dec | V55: record why pre-match data is missing, retry statistics |
| #397 | 20 Dec | Count a statistics retry as filled only when it brought something new |

So "build upon V52.5" is eleven PRs behind. This audit targets the branch as it
actually stands.

---

## 2. What the engine actually achieves

Settlement of every archived five-line set, de-duplicated to one entry per
decision (day + fixture pair + the five lines). Overlapping archives are *not*
independent daily predictions and are not counted as such.

| Measure | Value |
|---|---|
| Unique settled decisions | 51 |
| Distinct calendar days | 14 |
| Observed hits | **1** |
| Expected hits (the engine's own estimates) | 4.64 |
| Observed / expected | 0.22 |
| Poisson-binomial P(X ≤ 1) | 0.047 |

One hit against 4.6 expected is *suggestive* of overconfidence, but 14 days is
far too small to call it. Decisions inside one day share fixtures and are
correlated, so the effective sample is smaller than 51. **This is not yet
evidence of a calibration fault.** It is evidence that the sample is too thin to
judge one — which is the honest conclusion, and the reason section 7 lists
sample size as the binding blocker.

Per-day estimated coverage of the official five across the V52 archive ran
**5.5% to 11.9%**, mean 9.3%. The engine has never claimed anything close to 70%.

---

## 3. The per-leg model is well calibrated

144 settled fixtures with a strictly pre-kickoff snapshot grid
(`data/prematch/snapshots`, newest capture before kickoff only):

| Scorelines per match | Predicted | Observed | ± 1 se |
|---|---|---|---|
| 1 | 11.1% | 9.7% | 2.5% |
| 2 | 20.9% | 20.8% | 3.4% |
| 3 | 29.6% | 25.0% | 3.6% |
| 4 | 37.6% | 36.1% | 4.0% |
| 5 | 44.7% | 42.4% | 4.1% |
| 6 | 51.3% | 47.9% | 4.2% |
| 8 | 62.6% | 60.4% | 4.1% |
| 10 | 71.5% | 68.8% | 3.9% |

Every observed value sits inside one standard error of prediction
(z = −0.52, −0.57 and −0.73 for top-1, top-5 and top-10). Expected total goals
show no material bias either: mean predicted 2.98 against mean actual 3.05
(+0.07 ± 0.16), with no significant conditional bias in any predicted-total band.

**The single-match score grids are sound.** Whatever limits the five-double, it
is not the per-leg model.

---

## 4. The ceiling is combinatorial, not a model defect

Using the full 11×11 grids of the pairs the engine itself selected, with the
folded 10+ overflow excluded and the remainder renormalised:

| Target coverage | Median joint lines needed |
|---|---|
| 20% | 13 |
| 30% | 22 |
| 50% | 46 |
| **70%** | **91** |
| 90% | 219 |

Per archived day, the lines needed for 70% ranged from 67 (20 Dec, the most
concentrated pair) to 184 (19 Dec).

The arithmetic behind this is not subtle. A 70% double needs each leg covered at
√0.70 ≈ **83.7%**. Section 3 measures ten scorelines on one match at 68.8%, so
83.7% needs roughly 14–16 scorelines per leg — and 15 × 15 is 225 combinations.

**Five joint combinations cannot reach 70%, and neither can ten.** On the best
archived day five lines held 11.9% and ten held 21.6%. This is a property of how
football scores are distributed, not of this engine: a perfect model with
perfect information faces the same bound, because the bound is the shape of the
distribution itself.

What the engine *does* earn is real and worth stating: picking the pair out of
the day's slate lifts five-line coverage from about 5.4% on arbitrary pairs to
9.3% on selected ones — a genuine ~1.7× from pair selection.

### A caution on how that lift is earned

Across 614 pre-kickoff snapshots, the correlation between a match's top-5 mass
and its expected total goals is **−0.957**. Maximising five-line coverage is very
nearly the same instruction as *pick the two lowest-scoring matches on earth
today*. That is why the official pick lands on Tunisian, Algerian and Egyptian
fixtures rather than on the matches the model knows best.

This was tested for bias and, on the evidence available, it is not biased: in the
concentrated band the goal predictions were accurate (+0.07 ± 0.24). The low-xG
matches really are lower-scoring. But two structural cautions stand:

- The objective selects for *low scoring*, which correlates with *thin data*. For
  the 20 December pick, both legs had `players` and `provider_xg` absent.
- There is no evidence-quality floor in the selection objective. A pair with no
  player or xG evidence competes on equal terms with a fully evidenced pair.

---

## 5. Certification of the selection engine — passed

The brief lists suspected defects in the joint selection. Each was tested
directly against the archive and against randomised grids. **None is present in
production output.**

| Suspected defect | Result |
|---|---|
| Top-5 not truly optimal | **Certified exact.** Matches exhaustive enumeration of all 14,641 joint cells on all 7 archived V52 sets and 40 randomised grid pairs. |
| Folded 10+ treated as a literal score | Never occurred in any archived official five. |
| Duplicate combinations | None. |
| Probability mass errors | All grids sum to 1 within the archive's 6-decimal storage rounding. |
| NaN / infinite probabilities | None. |
| Non-atomic V52.5 activation | **Already fixed.** `_freeze_pair_body` stages into a `deepcopy`, certifies the result, and only then rebinds `body`. A failure anywhere leaves the V52 output untouched. |
| Missing fallback metadata | Present. Every archived set carries `v525_primary.status` and an explicit `reason`. |

The top-k shortcut in `_joint` deserves a note, because it looks like an
approximation and is not. Taking the top *k ≥ n* cells of each leg is provably
exact: if a leg cell ranks below *n*, then *n* larger products already exist for
every partner cell, so the true top *n* joint lines always lie inside the top *n*
of each leg. This is now stated in the code and pinned by a test.

### The one real defect found, and fixed

`v52_model.top_cells` ravelled the whole 11×11 grid, including index 10 — which
is **"10 or more goals", a bucket of many scorelines, not a literal 10**. The
V52.5 and score-shape research arms all excluded it; the live arm E path did
not. No archived pick was ever affected, because overflow mass never reached the
top five in practice. It was an unguarded path, not an active bug.

The guard is now explicit, opt-in for selection callers, and regression-tested
against a grid engineered so the overflow cell is the single most likely cell.
Display and audit callers keep the old default so their reported mass still
reconciles with `markets()["folded_tail_10_plus"]`.

Verified against all 14 archived V52 sets: **zero frozen predictions change.**

---

## 6. Inactive predictive intelligence

### 6.1 Confirmed line-ups contribute nothing — a rule conflict, not a bug

`lineups_confirmed_legs` is **0 on all 7 archived V52 days**, and line-ups were
present on only 11.2% of 614 snapshots. The cause is timing, and it is exact:

Every lock sits at **60 minutes before the first kickoff**, on every archived
day. Confirmed starting elevens generally publish ~20–40 minutes before kickoff,
and often not at all in minor leagues. The lock therefore closes before the data
exists. PR #392 correctly stopped a GOAL API *probable* eleven from counting as
confirmed, which is right, and which also means nothing fills the gap.

This is a collision between two of your own standing requirements — "lock before
the first kickoff" and "use confirmed line-ups" — not a coding error. Section 7
of the brief ("player-level availability intelligence") cannot do anything while
the lock stands at T−60.

A lock at roughly T−30 would still be before the first kickoff and would put
confirmed line-ups inside the window for the leagues that publish early. **I have
not implemented this.** It changes the decision cutoff, it is unproven, and your
standing rule is that unproven changes do not reach the official pick. It
belongs in a shadow arm first.

### 6.2 V52.5 was tested and failed its gate — correctly

| Day | Status | Fit games | Validation games |
|---|---|---|---|
| 15–17 Dec | `insufficient_history` | — | — |
| 18 Dec | `insufficient_history` | 142 | 45 |
| 19 Dec | `chronological_gate_failed` | 171 | 63 |
| 20 Dec | `chronological_gate_failed` | 171 | 158 |

By 19 December the thresholds (≥100 fit, ≥50 validation, ≥5 days) were met and
the strength-conditioned calibration was evaluated on unseen days. **It did not
beat the unsegmented baseline, so the gate refused it.** The system behaved
exactly as designed.

This matters for the brief's instruction to "build upon V52.5": V52.5's central
idea has now been chronologically tested on this data and did not earn
promotion. Building on it would be building on a negative result. I have left it
in research mode, which is where the evidence puts it.

### 6.3 Days with no genuine choice

`eligible_pairs` was **1** on 15 and 19 December — the whole selection advantage
in section 4 vanishes on those days, because there was nothing to select between.
On 19 December the single eligible pair (Lecce v Inter, Brentford v Newcastle)
finished 1–5 and 1–4. Worth monitoring as a coverage metric in its own right;
a day with one eligible pair is not the same product as a day with 1,485.

---

## 7. Blockers, stated plainly

1. **No API access.** `v3.football.api-sports.io` and `goal-api.com` were both
   refused by the audit environment's network policy, and no API keys were
   present. No fresh data was fetched and **no new prospective prediction was
   generated.** Everything here is archive-based.
2. **Sample size is the binding constraint.** 14 settled days and 51 decisions
   cannot distinguish a well-calibrated five-double from one that is 2× optimistic.
   Detecting a change of a few percentage points in five-line coverage needs
   hundreds of settled days. No amount of modelling substitutes for that.
3. **Package installs blocked**, so three Streamlit UI test modules could not be
   collected in this environment. They are unrelated to anything changed here.
4. **The 70% target is not reachable at five or ten combinations.** This is
   measured, not estimated, and it is the finding that governs all the others.

---

## 8. What changed in this PR

- `v52_model.py` — folded overflow excluded from joint selection; the exactness
  of the top-k shortcut documented in code.
- `tests/test_v52_tail_exclusion.py` — 16 new tests: tail never selected even
  when it dominates, selection equals exhaustive enumeration across 12 seeds, no
  duplicates, degenerate grids safe, audit callers unchanged.
- `exact_five_ceiling_audit.py` — reproducible measurement of everything above.
- `data/exact_five_ceiling_audit.json` — this run's output.

No model was promoted. No prediction version was created. No locked forecast was
altered. V55 remains the live engine.

---

## 9. Recommendation

The engine is in better shape than the brief assumes: the grids are calibrated,
the selection is provably optimal, and the integrity guards hold. The gap
between 9.3% and 70% is not a defect to be fixed by better modelling — it is the
cost of naming five exact scorelines across two matches.

Three options follow from the measurements, and the choice is yours:

1. **Keep five lines and drop the 70% target.** Report the honest ~9–12%, and
   measure improvement in coverage rather than against an unreachable number.
2. **Keep the 70% target and raise the line count to ~90.** Reachable, measured,
   and a different product from the one you have now.
3. **Change the question.** A 70% target is comfortably reachable on
   win/draw/lose or over/under markets on the same grids, which section 3 shows
   are well calibrated. The exact-score double is the hardest possible use of a
   model that is already working.

What is not available is 70% from five exact-score combinations. Nothing in the
remaining engineering backlog changes that.
