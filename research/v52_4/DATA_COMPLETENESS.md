# V52.4 historical evidence inventory

The audit used API-Football records already in the repository. The PR #351
snapshot was examined at 2026-12-13 01:58:22 UTC, matching the V52.3 audit log.
The later main snapshot `87369aeca2` was examined separately at its
2026-12-13 05:07:21 UTC commit time. The review made no new provider requests.

| Cohort | Intact pre-kickoff game records | Verified regulation results with grids | Awaiting result | Rescheduled | Frozen daily doubles |
| --- | ---: | ---: | ---: | ---: | ---: |
| PR #351 snapshot, V51 | 270 | 267 | 2 | 1 | 2 |
| PR #351 snapshot, V52 | 1 | 0 | 1 | 0 | 0 |
| Later main snapshot, V52 | 16 | 1 | 15 | 0 | 0 |

All audited V51 game records had V51 and market grids. All audited V52 game
records had V52, V51 and market grids. The 267 verified V51 game records
span three Sydney dates, with 10, 91 and 166 on December 11, 12 and 13.
There were 2,198 result records in the inherited API-Football index with a
parsed receipt after kickoff and by the report cutoff. The single V52
game on PR #351 had no settlement at that cutoff. Later main confirms
collection continued. The V52 board began with individual game locks at
or after 2026-12-12 22:15 UTC. The daily double and daily single
switch to V52 from 2026-12-14 Sydney, which accounts for the absence of
an official V52 daily record at both audit times.

The as-issued V51 inventory contains 64 records whose saved cutoff differs
from an exact 60-minute lock, 14 without a frozen competition ID, and 47
joined results without a competition ID. These counts overlap. The
comparable 60-minute subgroup with competition identity on both sides
contains 161 verified records. One frozen fixture was voided because its
kickoff moved. A recorded V51 game missed its lock and never issued.
No provider-wide outage or fixture-ID mismatch was established for the
absence of V52 observations at the workflow cutoff.

The old V52.2 reader also classifies the intact December 12 V51 v3 daily
record as unreconstructable because the legacy schema has `cutoff_utc` and
`locks_at_utc` instead of the newer shared-decision and grace fields. The
as-issued record and an ideal-clock counterfactual need their own lock
rules. A missing scheduler receipt leaves operational issuance unknown.

## Recovered multiseason regulation results

`v52_4_inventory.HistoryArchive` loads the existing content-addressed
API-Football history receipts. It checks the immutable local receipt hash,
the expected event and file identity, the payload hash and the reconstructed
history digest using the original verified loader. Each result becomes
eligible strictly after a local receipt that includes it. Repeated identical
facts keep the earliest observed receipt. Conflicting observations are
excluded once both are visible. The adapter exposes competition, teams,
goals, season, kickoff, original finished status and receipt provenance.

| Measure | Count or range |
| --- | ---: |
| Integrity-checked local receipts | 1,030 |
| Distinct API-Football regulation results | 7,098 |
| Competitions | 14 |
| 2025 provider season | 4,800 |
| 2026 provider season | 2,298 |
| Conflicting fixtures at the audit cutoff | 0 |
| Match kickoff range | 2025-03-29 through 2026-12-12 UTC |
| First local receipt | 2026-11-27 UTC |

These receipts supply real regulation results for development models. The
old match dates do not extend the period over which feature availability
and daily prediction slates can be replayed. The source histories lack a
remote signature and individual original publication receipts. The adapter
uses the archived local capture time as the availability bound. Historical
provider responses retrieved today could add earlier labels, subject to
identity checks, while still providing no evidence of past pre-match
availability.

## Market and contextual evidence

The backfill contains 3,247 fixture IDs across 13 dated files. In 2,139
backfill records a bookmaker update fell by the 60-minute cutoff while
the stored provider receipt came later. In 1,113 there was no eligible
source and receipt combination. The date batches can repeat fixture IDs,
so those record counts exceed the unique ID total. Zero backfill records
have both a qualifying bookmaker update and local receipt. The legacy
`v47_archive._archive_quotes` adapter substitutes the source update time
for observed time. It is unsuitable for strict 60-minute V52.4 replay.
The archived result batches contain 3,852 distinct regulation finals.
They share 2,546 IDs with the odds archive, leaving 701 priced IDs without
an archived regulation final. This overlap uses fixture IDs because the
odds backfill did not preserve team identity.

The pre-match live archive has 1,881 snapshots over 967 IDs whose first
correct-score quote, local record hash and capture timestamps pass this
inventory's gates. Within these snapshots, 1,436 carry at least one
complete set of 1X2 prices, 1,434 carry BTTS, 1,436 carry over/under 2.5
and 1,434 carry over/under 3.5. These figures count snapshots and can
include several snapshots per fixture. Their compact odds records lack
original provider response envelopes and full team/competition identity.
The compact correct-score lists do not establish exhaustive coverage of
every unquoted outcome. The counts can support constrained market
development after independent fixture joins, with a stronger authenticated
market replay blocked on the original evidence needed by that gate.

The archive collector limits a date to three final-result requests and may
record a failed later odds page as done. State records show open results
after the cap for December 5, 6 and 8. December 12 had no archived sweep
result recorded by the audited snapshot. This prevents attributing every
old result gap to permanent provider absence. It also makes the daily
backfill ineligible as a complete slate source by itself.

Across the 267 settled V51 freezes, the bundled report observed 243 history
and venue summaries, 170 H2H summaries and 74 injury summaries. All 267
lacked confirmed lineup evidence in those compact records. None had
recorded measured provider xG, player, formation, referee or match-statistics
fields in that report. A compact-field omission is evidence of missing
archived support for this study. Provider-wide coverage needs its own
timestamped response evidence. The December 12 archived Sportmonks plan
check reports no xG enrichment. API-Football remains primary. The only
available archived AI readiness checks are historical and establish
neither source publication nor fixture facts.

## Reproduction and status

```sh
python v52_4_inventory.py --as-of 2026-12-13T01:58:22Z
python -m pytest -q tests/test_v52_4_inventory.py
```

The inventory and history adapter are **implemented** and exercised on real
archives. Their local digest and timing properties were **validated** as
software checks. Multiseason as-issued V52 calibration, independently
authenticated historical prematch markets and complete historical eligible
slates are **blocked** by their identified evidence gaps. None of these
counts measures an accuracy improvement.

The original V52.2 and V52.3 artifact ZIPs were retrieved and verified
against Actions' SHA-256 digests. The V52.2 report reproduced 267 V51 and
market grids, zero settled V52 grids, and one V51 ideal-clock decision at
6.64465% estimated coverage with a miss. V52.3 reproduced the counts and
reported insufficient chronological transfer data. [V52.2 artifact](https://github.com/ZicZac-hub/scorepredict-ai/actions/runs/49051147829/artifacts/16648928391) · [V52.3 artifact](https://github.com/ZicZac-hub/scorepredict-ai/actions/runs/49052844750/artifacts/16649938794)
