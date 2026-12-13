# V52.2 independent validation status — 13 December 2026

This is the initial evidence and validation status, not a completed V52.2
backtest. The PR's workflow will produce a separate machine-readable report
from the repository archive.

## Previously measured, not V52.2 performance

Source: data/v47_pro_five/v52/REPORT.md and v52_1/REPORT.md, dated
12 December 2026 UTC; V52_UPGRADE.md and V52_1_UPGRADE.md.

| Evidence | Result | Interpretation |
|---|---|---|
| V52 score study | 2,743 settled games; 2,207 test matches, 16 days | Short calendar sample |
| Original V52 log-loss daily gain vs market base | +0.00115, 95% +0.00017 to +0.00211 | Small; no variant passes Holm correction |
| V52.1 full-evidence study V52 vs market base | +0.00035, 95% -0.00322 to +0.00362 | Not established |
| V52.1 actual/expected draws | 596 / 528.3 | Underestimated probability mass |
| V52.1 actual/expected 0-0 | 165 / ~147 | Modest, not conclusive |
| V52 original big all-pair hits | 98 / 1,871 vs 99 / 1,871 base | Overlapping pairs, not daily independent trials |
| V52.1 new challengers | 0 passed all activation gates | No promotion |
| V52 official daily results at initial audit | 0 verified; starts 14 December | No prospective improvement claim possible |

The existing historical audit includes 1,206 verified series records and
96 hits across overlapping methods/categories. They are not a pooled
production win rate. V1–V5 lack recoverable methodology/records in the
existing registry; other versions have different selection policies and
varying provenance. See research/v52/version_registry.json.

## New V52.2 measurements

| Improvement | Historical result | Prospective result | Uncertainty | Production |
|---|---|---|---|---|
| Strict daily replay | Executable; PR report pending | Not applicable | Missing run receipts and old inputs | No |
| Exact-safe tail | Synthetic regressions defined | None | Actual incidence unknown | No |
| Full-evidence layer parity | Executable, bounded sample; measurements pending | None | Input and weight coverage | No |
| Calibration / transfer | Executable, minimum 200 earlier V52 games | None | Short history / day-block intervals | No |
| Canonical arm definitions | Executable, fixed-pair diagnostic | None | Legacy arms not comparable | No |
| Shared parameter uncertainty | Executable bootstrap approximation | None | Estimation uncertainty not yet validated | No |
| Early-eligible selection | Executable chronological comparator | None | Daily hit/issuance trade-off unmeasured | No |
| Evidence coverage / failure ranks | Executable, report pending | None | Compact snapshots do not prove endpoint absence | No |
| Sealed shadow | Registered, opt-in workflow | 0 new records at creation | No remote publication receipt audit | No |

No outcome has been invented or selected after settlement. The PR checks
the four original V52 software fixes, plus new integrity regressions and
existing website-result synchronization tests. CI and the real archived
replay must complete successfully before research deployment.

## Remaining blockers and independent review

- Full historical replay for all prior versions requires their historical
  executable logic, configuration, timestamped candidate data and actual
  run receipts. The existing version inventory is not equivalent to replay.
- No multi-season authenticated pre-match odds expansion or additional
  live data collection was executed. The new queue is advisory.
- The strict full-evidence fit cannot pass its sample gate with zero or too
  few V52 settled records. Research reports must say insufficient data.
- No proven improvement in five-double hit rate, optimizer-bias adjustment,
  referee/goalkeeper/player effect, or league-specific dependence.
- The registered confirmatory holdout is future and untouched. League
  holdouts, family-wise multiple-test correction and remote publication
  receipt verification remain mandatory before a production proposal.
- With a 4 percentage point paired hit-rate gain and discordance 15%,
  the normal approximation to 80% power at 5% significance requires about
  735 paired days. This illustrates why 16 test days are inadequate.
  The 150-day minimum is not itself evidence of adequate power.

Deployment and rollback steps are in V52_2_UPGRADE.md. No automatic promotion
is permitted. Existing production continues unmodified.
