# V52.3 — independent evidence and probability research (phase 1)

Research only. Stacked on PR #350 because V52.2 is not merged. Do not merge
or enable production. API-Football remains primary, GOAL remains fallback,
and no new request or subscription is made. No official files are changed.

## Verified baseline
PR #350 run 49051147829: 51 tests passed; 267 V51 and market frozen games;
zero V52 games; one day replay, V51 0/1, estimated coverage 0.0664465;
V52 no eligible pair; conditional/posterior insufficient training.
V52 registration begins December 14, so December 13 is before registration.
Collection, routing, settlement and eligibility need additional investigation.
Earlier V52 studies used overlapping pairs, not independent daily picks.

## Phase 1 implemented
- v52_3_intelligence.py: strict timestamp/source metadata gate, canonical
  payload hash helper, correct Sydney 23/25-hour day-window, unchanged
  first-kickoff minus 60-minute cutoff; independent regularized Poisson
  opponent attack/defence results-only challenger; proportional and power
  margin removal; KL-regularized normalized market reconstruction with
  explicit residuals; safe exact joint and individual failure ranks.
- Folded 10+ cells never become exact ten. WDL/handicap/winning-margin
  constraints not implemented because the double-overflow category has
  unknown orientation. Other market quotes are soft constraints, not
  fabricated consistent exact observations.
- v52_3_research.py: bounded multi-day audit using inherited production
  replay, source counts and day inventory; read-only, no providers,
  explicitly stops before the existing V52.2 holdout opens.
- Tests and isolated read-only PR CI. Code is not a validated prediction
  engine; inputs to new primitives are not wired into production.

## Not completed
No authenticated multi-season collection, historical player/GK database,
verified raw market snapshot reconstruction, provider budget integration,
new AI calls or independent V52 comparisons yet. A fixed temperature-only
  chronological V51 development experiment is implemented, but its results
  cannot establish transfer to V52. New attack
and market models have synthetic tests only; they need archive adapters,
nested chronological ablations and independent daily validation.
The metadata gate checks timestamp order and required fields, not remote
authentication or actual hash verification by itself.
Advanced calibration, optimizer bias, stopping policy, referee/tactics,
full failure archive, actual remote publication receipt checks and
production-equivalent DST patch remain blocked or deferred. The new DST
helper is isolated; inherited replay is not silently modified.
No automatic promotion, no use of sealed outcomes, no paid requests.

## Validation plan (development only)
Preserve V52.2's January 15 through July 14 2027 sealed cohort.
No V52.3 prospective holdout is activated. Before any challenger is frozen,
register exact code/weights/data hashes, separate nonoverlapping future
cohort, primary paired daily hit endpoint, issuance, void/pending, block
intervals, multiple-test correction, power based on observed discordance,
remote receipts, and explicit owner signoff. Do not reuse V52.2 sealed outcomes.
Compare only identical cohorts, report missing data rather than zero.
No claim of improved accuracy or best five features without measurement.

## Run and rollback
python -m pip install -r requirements.txt 'scipy>=1.11,<2' 'pytest>=8,<10'
python -m pytest -q tests/test_v52_3.py tests/test_v52_2.py tests/test_v52.py tests/test_v52_1.py
python v52_3_research.py --max-days 2 --output /tmp/v523-report.json

CI uploads report only; no write permissions. A scheduled audit runs only
if eventually merged and only before the existing holdout. Disable the
research workflow or close this draft to stop it. Production unchanged.
