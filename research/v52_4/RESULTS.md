# V52.4 development and integrity results

## Verified integrity

- The original full regression run failed on `scipy.optimize` during pytest collection. The isolated run installed SciPy explicitly and passed 58 tests. Re-running that command from the shared research manifest on Python 3.11.18 passed all 58. [Failed regression](https://github.com/ZicZac-hub/scorepredict-ai/actions/runs/49052844729) · [Original isolated workflow](https://github.com/ZicZac-hub/scorepredict-ai/actions/runs/49052844750)
- The SciPy repair revision `640489870a` passed the full local suite with Python 3.11.18 and PostgreSQL 16.16. It reported 2,729 tests and eight subtests passed with zero failures, errors or skips. [Hosted repair run](https://github.com/ZicZac-hub/scorepredict-ai/actions/runs/49071918813)
- Reviewed code revision `747ca12c01` passed the GitHub Actions full suite with 2,793 tests and eight subtests, plus all follow-on integrity steps. There were zero failures, errors or skips. The V52.3 and V52.4 isolated workflows passed. The V52.4 focused suite also passed 84 tests locally on the reviewed revision. [Full regression](https://github.com/ZicZac-hub/scorepredict-ai/actions/runs/49074598668) · [V52.3](https://github.com/ZicZac-hub/scorepredict-ai/actions/runs/49074598666) · [V52.4 and research artifact](https://github.com/ZicZac-hub/scorepredict-ai/actions/runs/49074598618)
- The existing website check passed on local headless Chromium at 390×844 and 1440×900. It exercised eight production app screens, including exact-five doubles and archived winning lines. The hosted health URL returned HTTP 303, so deployment verification is limited to the app exercised locally.
- The workflow audit parsed 62 workflow files from the stacked base. The shared research manifest covers full pytest discovery and V52.3 execution. The production requirements file retained its previous dependencies.

## Point-in-time archive replay

At the 13 December 2026 05:30 UTC archive bound, 11 December produced no eligible pair, 12 December produced one counterfactual choice, and 13 December's Sydney lock window was still open. No independent receipt establishes that any reconstructed slate was complete. There are zero confirmed daily evaluation observations.

The 12 December replay chose Auxerre–Toulouse and Elche–Sevilla at its scheduled 18:45 UTC cutoff. It carried five certified distinct lines with 6.6446% coverage. The result was 1–1 and 0–0. The joint outcome ranked 13th in the reconstructed grids with 0.9006% probability. The legacy V51 record selected at 18:46:10.762688 UTC and carried a different five. Results for the actual V51 issuance are in the [historical failures report](VALIDATION.md).

The market reconstruction report includes per-fixture residuals under proportional and power margin removal. BTTS and half-goal totals use complete per-book outcomes. The WDL diagnostic uses ranges for the unresolved orientation of the double-overflow cell. Incomplete correct-score and handicap markets were excluded from fitting. The market exercise measures reconstruction fit on retained derived quotes and supplies no statistical or authentication claim.

## Opponent-strength development ablation

All three methods were scored on the same 176 fixtures over 11–13 December Sydney time. Each fit used only its competition's regulation results received before the target's 60-minute cutoff. Training inputs came from the multi-season receipt archive and immutable V47 result records. Conflicting visible facts were excluded. The cohort is a subset of the 267 settled original single matches. Strict fixture, competition and result-time checks admitted 234. Fourteen had no earlier league results and 44 included an unseen team. Eligible fits used 5 to 535 prior matches.

| Fixed comparison method | Mean folded score log loss, nats per match |
| --- | ---: |
| League-rate independent Poisson | 3.20186 |
| League-rate Dixon–Coles | 3.19970 |
| Regularized opponent-adjusted independent Poisson | 3.17086 |

The descriptive opponent effect is −0.03100 nats per match versus the league Poisson baseline. Three calendar days are insufficient for the registered day-block inference, comparison with the official V52 model, or a five-double accuracy claim. The opponent model expected 13.0 goalless draws and 8.8 2–2 scores, compared with 12 and 11 observed. It expected 5.6 3–0 and 2.3 4–0 scores, compared with 10 and six observed. This sample cannot identify the cause of the residuals.

Plugging the opponent model into the same isolated 12 December walker selected a different pair with 7.3284% projected coverage. It also missed. The larger projected probability is specific to that model's selected distribution. Slates and probabilities are insufficiently authenticated to compare daily accuracy.

The archive audit measured 161 fixtures with complete diagnostic book markets. Mean absolute residual across 966 BTTS and totals targets was 1.642 percentage points for proportional de-vig and 1.505 points for power de-vig. Maximum absolute residuals were 5.785 and 6.803 points. These pooled-market residuals describe model fit, with no held-out outcome comparison. All 3,759 legacy compact record hashes matched. Zero met the independent raw-response receipt requirement.

## Review record

| Pull request | Review and disposition |
| --- | --- |
| [#352 SciPy dependencies](https://github.com/ZicZac-hub/scorepredict-ai/pull/352) | Gitar approved with no open findings. [Review](https://github.com/ZicZac-hub/scorepredict-ai/pull/352#issuecomment-7666747402) |
| [#353 point-in-time evidence](https://github.com/ZicZac-hub/scorepredict-ai/pull/353) | Gitar approved with no open findings. [Review](https://github.com/ZicZac-hub/scorepredict-ai/pull/353#issuecomment-7666769525) |
| [#354 V52.2 output path](https://github.com/ZicZac-hub/scorepredict-ai/pull/354) | Repaired the tracked-output finding carried forward from PR #350. Gitar approved the repair. [Review](https://github.com/ZicZac-hub/scorepredict-ai/pull/354#issuecomment-7666803422) |
| [#356 exact-five replay](https://github.com/ZicZac-hub/scorepredict-ai/pull/356) | Gitar approved with no open findings. [Review](https://github.com/ZicZac-hub/scorepredict-ai/pull/356#issuecomment-7666804009) |
| [#355 validation protocol](https://github.com/ZicZac-hub/scorepredict-ai/pull/355) | Gitar approved with no open findings. [Review](https://github.com/ZicZac-hub/scorepredict-ai/pull/355#issuecomment-7666803567) |
| [#357 data inventory](https://github.com/ZicZac-hub/scorepredict-ai/pull/357) | Gitar approved with no open findings. [Review](https://github.com/ZicZac-hub/scorepredict-ai/pull/357#issuecomment-7666825563) |
| [#358 integrated research](https://github.com/ZicZac-hub/scorepredict-ai/pull/358) | Gitar confirmed that an invalid market grid could silently remove a match from the results-only ablation. The fix confines the exclusion to market diagnostics and tests the unchanged comparison population. Freeze regression tests also verify stored coverage, residual mass and certification against recomputation. Gitar approved with the finding resolved. [Finding](https://github.com/ZicZac-hub/scorepredict-ai/pull/358#discussion_r4902647166) · [Final review](https://github.com/ZicZac-hub/scorepredict-ai/pull/358#issuecomment-7667160042) |

The hosted research archive ZIP matched its GitHub Actions SHA-256 digest. Its report was byte-identical to the locally reproduced report. The regression-triggering branch does not modify archived forecasts, scores, settlements, production routing or holdout definitions.

Gitar reported functional validation disabled. Its documented setup requires an Enterprise feature, organization-level configuration and a linked tracker issue. The existing GitHub Actions regressions and archive replay provide executable validation. Gitar reviews establish no predictive accuracy. [Gitar functional validation documentation](https://docs.gitar.ai/features/functional-validation)
