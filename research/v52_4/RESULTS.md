# V52.4 development and integrity results

## Verified integrity

- The original full regression run failed on `scipy.optimize` during pytest collection. The isolated run installed SciPy explicitly and passed 58 tests. Re-running that command from the shared research manifest on Python 3.11.18 passed all 58. [Failed regression](https://github.com/ZicZac-hub/scorepredict-ai/actions/runs/49052844729) · [Original isolated workflow](https://github.com/ZicZac-hub/scorepredict-ai/actions/runs/49052844750)
- The SciPy repair revision `640489870a` passed the full local suite with Python 3.11.18 and PostgreSQL 16.16. It reported 2,729 tests and eight subtests passed with zero failures, errors or skips. [Hosted repair run](https://github.com/ZicZac-hub/scorepredict-ai/actions/runs/49071918813)
- The existing website check passed on local headless Chromium at 390×844 and 1440×900. It exercised eight production app screens, including exact-five doubles and archived winning lines. The hosted health URL returned HTTP 303, so deployment verification is limited to the app exercised locally.
- The workflow audit parsed 62 workflow files from the stacked base. The shared research manifest covers full pytest discovery and V52.3 execution. The production requirements file retained its previous dependencies.

## Point-in-time archive replay

At the 13 December 2026 05:30 UTC archive bound, 11 December produced no eligible pair, 12 December produced one counterfactual choice, and 13 December's Sydney lock window was still open. No independent receipt establishes that any reconstructed slate was complete. There are zero confirmed daily evaluation observations.

The 12 December replay chose Auxerre–Toulouse and Elche–Sevilla at its scheduled 18:45 UTC cutoff. It carried five certified distinct lines with 6.6446% coverage. The result was 1–1 and 0–0. The joint outcome ranked 13th in the reconstructed grids with 0.9006% probability. The legacy V51 record selected at 18:46:10.762688 UTC and carried a different five. Results for the actual V51 issuance are in the [historical failures report](VALIDATION.md).

The market reconstruction report includes per-fixture residuals under proportional and power margin removal. BTTS and half-goal totals use complete per-book outcomes. The WDL diagnostic uses ranges for the unresolved orientation of the double-overflow cell. Incomplete correct-score and handicap markets were excluded from fitting. The market exercise measures reconstruction fit on retained derived quotes and supplies no statistical or authentication claim.

## Review record

| Pull request | Review and disposition |
| --- | --- |
| [#352 SciPy dependencies](https://github.com/ZicZac-hub/scorepredict-ai/pull/352) | Gitar approved with no open findings. [Review](https://github.com/ZicZac-hub/scorepredict-ai/pull/352#issuecomment-7666747402) |
| [#353 point-in-time evidence](https://github.com/ZicZac-hub/scorepredict-ai/pull/353) | Gitar approved with no open findings. [Review](https://github.com/ZicZac-hub/scorepredict-ai/pull/353#issuecomment-7666769525) |
| [#354 V52.2 output path](https://github.com/ZicZac-hub/scorepredict-ai/pull/354) | Repaired the tracked-output finding carried forward from PR #350. Gitar approved the repair. [Review](https://github.com/ZicZac-hub/scorepredict-ai/pull/354#issuecomment-7666803422) |
| [#356 exact-five replay](https://github.com/ZicZac-hub/scorepredict-ai/pull/356) | Gitar approved with no open findings. [Review](https://github.com/ZicZac-hub/scorepredict-ai/pull/356#issuecomment-7666804009) |
| [#355 validation protocol](https://github.com/ZicZac-hub/scorepredict-ai/pull/355) | Gitar approved with no open findings. [Review](https://github.com/ZicZac-hub/scorepredict-ai/pull/355#issuecomment-7666803567) |
| [#357 data inventory](https://github.com/ZicZac-hub/scorepredict-ai/pull/357) | Gitar approved with no open findings. [Review](https://github.com/ZicZac-hub/scorepredict-ai/pull/357#issuecomment-7666825563) |

Gitar reported functional validation disabled. Its documented setup requires an Enterprise feature, organization-level configuration and a linked tracker issue. The existing GitHub Actions regressions and archive replay provide executable validation. Gitar reviews establish no predictive accuracy. [Gitar functional validation documentation](https://docs.gitar.ai/features/functional-validation)
