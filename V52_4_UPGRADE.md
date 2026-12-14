# V52.4 exact five-double research

V52.4 fixes the research stack's dependency and replay defects, verifies retained football evidence, and runs the existing V52.3 opponent-strength challenger on real, locally receipted results. It remains a development study. The production website and forecast model retain their existing behavior. No prospective accuracy gain is established.

## Confirmed defects

| Defect | Root cause and disposition |
| --- | --- |
| Prediction integrity run failed during collection | The shared CI job installed production requirements, while the V52.3 isolated job installed SciPy separately. The new research manifest includes SciPy and the relevant CI consumers use it. [Failed run](https://github.com/ZicZac-hub/scorepredict-ai/actions/runs/49052844729) |
| V52.2 output conflicted with the worktree integrity check | Validation wrote the same tracked `latest.json` that publication later reuses. Validation now produces its artifact outside the checkout. The existing normal CLI behavior is preserved. [Gitar finding](https://github.com/ZicZac-hub/scorepredict-ai/pull/350#discussion_r4902561505) |
| V52.3 accepted a populated payload hash | The old metadata gate checked truthiness. V52.4 compares canonical payload hashes, independently pinned receipt hashes, identities, source and receipt clocks, and duplicate keys and records. |
| V52.2 pre-registration comparator used the V52 registration gate | Both aliases instantiated the same gated V52 slate class. Before registration, the new replay uses archived V51 candidate discovery and V52's as-of leg model, labelled counterfactual. |
| The production Sydney window uses a fixed elapsed day | On 5 April 2026 production's decision window ended 60 minutes early and on 4 October it ended 60 minutes late. Research derives both civil midnights in Sydney, then converts to UTC. The legacy quarter-hour discovery clock can also miss brief eligible windows. |
| A corrected score can be paired with its original receipt time | The inherited result index overlays corrected goals while retaining the original receipt. V52.4 delays eligibility of the updated score until the correction receipt and excludes it if the effective score is unavailable as of the audit. |
| Historical market backfill could appear eligible using the bookmaker update as the receipt | The inventory distinguishes provider publication from local capture. The late collection cannot supply historical pre-lock market evidence. |

## Deliverables

- [Data completeness and provider provenance](research/v52_4/DATA_COMPLETENESS.md)
- [All-version, historical failure and calibration review](research/v52_4/VALIDATION.md)
- [Independent validation protocol](research/v52_4/VALIDATION_PROTOCOL.json)
- [Development report and integrity results](research/v52_4/RESULTS.md)

## Feature status

Statuses describe testing and statistical evidence separately. Implemented components have an offline entry point. Validated integrity components have regression or archive checks. Predictive effectiveness requires the independent daily protocol.

| Requested area | Status | Disposition |
| --- | --- | --- |
| 1. SciPy and workflow compatibility | Implemented | Shared research dependencies and separate CI artifact outputs. Full results are recorded in the integrity report. |
| 2. V52.3 integration | Implemented | Sydney window, cutoff, opponent fit, de-vig/reconstruction diagnostics and failure ranks are wired into offline research. |
| 3. Historical recovery | Validated / blocked | 1,030 local history receipts contain 7,098 regulation results over two seasons and 14 competitions. The authenticated market and daily comparison cohorts remain unavailable. |
| 4. Opponent strength and last 5/10/20 | Implemented | League-scoped regularized rates, goals, venue splits, clean sheets, failure to score and schedule strength. Shots, big chances and stable measured xG coverage remain blocked for this challenger. |
| 5. Head-to-head | Deferred | V51 already exposes H2H context. New manager, squad and incremental calibration tests need reliable timestamps and cohort coverage. |
| 6. Expected goals | Blocked | The challenger reports model-estimated goal rates. Measured non-penalty, open-play, set-piece and post-shot xG lack consistent point-in-time coverage. |
| 7. Player impact and lineup scenarios | Rejected / blocked | Prior scenario and player effects failed to qualify. Replacement and expected-minutes evidence remains insufficient for a repeat. |
| 8. Tactical interactions | Blocked | No verified historical tactical cohort for nested incremental tests. |
| 9. Match context | Deferred | Existing model context stays in historical baselines. Context-specific ablations require chronological data and registered hypotheses. |
| 10. Goal distributions | Implemented / rejected / deferred | Independent Poisson and fixed Dixon–Coles baselines are included. V52.1 Bayesian, Kalman and stacking variants remain rejected or inconclusive as documented. Additional distribution challengers are deferred pending the evidence and replay gates. |
| 11. Low-score calibration | Implemented / blocked | Expected and observed low-score frequencies are reported. No adequately trained conditional calibration result is available. |
| 12. High-score calibration | Implemented / blocked | Tail aggregates are kept and high-score families reported. Reliable tail calibration remains pending. |
| 13. Market reconstruction | Implemented / blocked | Complete half-line and BTTS probabilities, proportional and power de-vig, KL reconstruction residuals and WDL bounds on legacy diagnostics. Correct-score completeness, handicap and winning-margin likelihoods require authenticated quotes and payout/orientation modelling. |
| 14. Evidence authentication | Implemented / blocked | Cryptographic and identity gates are tested. The legacy compact archives lack independent raw-response receipt attestations for strict admission. |
| 15. Feature interactions | Deferred | No new interaction terms passed a pre-registered development evaluation. |
| 16. Cross-match probability | Implemented / blocked | Independent reference and marginal-preserving dependence hook. Evidence to fit a shared-uncertainty challenger or change weights remains insufficient. |
| 17. Exact-five optimizer | Validated | Deterministic top five agrees with exhaustive ranking. Folded cells retain mass and force abstention when global optimality cannot be certified. |
| 18. Probability calibration | Implemented / blocked | Nested development code and descriptive reliability diagnostics. Eligible chronological V52 folds are unavailable. |
| 19. Failure investigation | Implemented | Every retained verified V51/V52 exact-five miss in scope is audited. Unsupported causal reasons remain unknown. |
| 20. Daily evaluation | Implemented / blocked | One immutable research result per Sydney day and profile. Authenticated slate receipts are absent, which prevents verified daily inference. |
| 21. Supplementary AI evidence | Blocked | No archived independently authenticated claim and original publication cohort suitable for fitting. No agreement counts or AI score adjustments are used. |
| 22. Leakage controls and future protocol | Implemented | Development data is bounded before the sealed V52.2 period. V52.4's separate protocol requires independent registration before its future shadow study. |
| 23. Independent performance evaluation | Implemented / blocked | Metrics, paired day-block intervals and power analysis are implemented. The matched daily cohort is empty. |
| 24. Sydney, freezing and settlement | Validated / blocked | Research DST, immutability and regulation settlement checks pass. Production scheduler parity differs at identified edges. |
| 25. Gitar review | Implemented | Stacked draft PRs request review. Findings and functional-validation readiness are recorded in the integrity report. |
| 26. Promotion | Blocked | Requires regression success, authenticated prospective evidence, statistical criteria and explicit approval. |
| 27. Delivery and rollback | Implemented | Code, offline reproduction, status reports and rollback below. |

## Reproduce and roll back safely

```bash
python -m pip install -r research-requirements.txt 'pytest>=8,<10'
python -m pytest -q
python v52_4_research.py --as-of 2026-12-13T05:30:00Z \
  --day 2026-12-11 --day 2026-12-12 --day 2026-12-13 \
  --output /tmp/v52-4-research.json
```

The report path must be new and outside the input archive. An optional external `--freeze-root` saves completed retrospective baseline decisions in a separate namespace with write-once semantics. It preserves the ideal-clock and slate-completeness labels. These files carry no live issuance status.

Rollback is to stop the manually dispatched research workflow and close the draft stack if the work has not merged. If the isolated stack is ever merged, revert the V52.4 integration and dependent research PRs in reverse stack order. Keep the SciPy repair while V52.3 tests are present. Preserve frozen predictions, verified settlements, the registry and both holdout definitions.
