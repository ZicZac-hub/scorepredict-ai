# V52.5 exact five-double research

**Keep V52 arm E in production.** V52.5 implements a point-in-time calibration and exact-five shadow trial. The measured results show improvements in some single-fixture metrics, with no verified gain in the exact five-double endpoint. Historical research, issued predictions, and counterfactual slate comparisons use separate denominators.

| Measured cohort | Comparator | V52.5 study result | Exact five-double conclusion |
| --- | --- | --- | --- |
| Chronological results-only reference pairs | League Poisson | Adaptive dynamic strength tied 1/7 versus 1/7 | Too few days for a day-block interval |
| Independent five-league results-only development | League Poisson | The inner policy chose league-only, which hit 2/48 on later reference pairs. Dynamic arms hit 0 or 1/48. | No improvement |
| 109 matched verified V52 fixture locks | Frozen V52 | Reconstructed market hit 11 exact singles versus 10, with worse log loss (3.14116 versus 3.11371) | The one official pair still missed |
| V52.5 prospective | V52 production arm E | Zero V52.5 prospective locks and zero settled pairs in the inspected snapshot | Accuracy unavailable |

Read the [machine-readable results](V52_5_RESULTS.json), [trial protocol](research/v52_5/PROTOCOL.json), and [per-game frozen archive diagnostics](research/v52_5/authenticated_game_audit.json).

## Main recheck after the research pause

The branch is based on main at `94da926ad31b595268f503bedf263ec3007a835b`. The original experiments below retain the `ea7ea2a36` archive snapshot and its original denominators. By the recheck the cumulative V52.2–V52.4 research stack, archive retry repair, Sydney civil-day window fix and stricter market timestamp checks had merged. The V51 refit on 14 December at 05:00 UTC changed the effective bookmaker-derived log-pool exponent to **89.6446%** when the nonzero source components are present. Venue (5.0313%), form (2.1904%) and head-to-head (3.1337%) have positive pool exponents, with a separate temperature term of 0.026786. History, Elo, similar opponents, xG, injuries and lineup terms are zero in this later fit. The V52 fit still contains only the Dixon–Coles pool (0.366123). [Rebased main](https://github.com/ZicZac-hub/scorepredict-ai/tree/94da926ad31b595268f503bedf263ec3007a835b) · [V51 weights](https://github.com/ZicZac-hub/scorepredict-ai/blob/94da926ad31b595268f503bedf263ec3007a835b/data/v47_pro_five/v51/weights.json) · [Research integration](https://github.com/ZicZac-hub/scorepredict-ai/pull/363) · [Timestamp repair](https://github.com/ZicZac-hub/scorepredict-ai/pull/364)

Merged PR #365 added a strength-conditioned margin arm and a time-and-single-score-loss gate that can replace official arm E. The latest recorded status has zero matched verified days for this arm, one unavailable day, one verified official miss, and 10 exact single hits in 112 verified matches. The proposed change keeps the merged strength arm in shadow, uses the strict full-evidence replay adapter for its training and requires a separate evidence-based promotion decision before it can replace arm E. It preserves the reader for any earlier frozen primary records. PR #367 separately proposes score-neutral official eligibility. This branch keeps inclusive eligibility in the research snapshot so the policy change can be measured. [Merged strength challenger](https://github.com/ZicZac-hub/scorepredict-ai/pull/365) · [Status at recheck](https://github.com/ZicZac-hub/scorepredict-ai/blob/94da926ad31b595268f503bedf263ec3007a835b/data/v47_pro_five/v52/status.json) · [Open selection PR](https://github.com/ZicZac-hub/scorepredict-ai/pull/367)

## Pinned repository and workflow audit

The baseline is main commit `ea7ea2a364a14246c30020efe5da6df5e6783652`. The V52.2 production-equivalent replay PR #350 remains open. The V52.4 stack remains open as draft PRs #352–358. Only the conditional score-shape research PR #359 has merged. Its cohort gate and frozen arm are research features. The December 14 lock predates that merge. [Pinned main](https://github.com/ZicZac-hub/scorepredict-ai/tree/ea7ea2a364a14246c30020efe5da6df5e6783652)

| PR | Inspected change | Observed workflow result |
| --- | --- | --- |
| [#350](https://github.com/ZicZac-hub/scorepredict-ai/pull/350) | V52.2 same-cutoff replay and calibration | Full regression and isolated V52.2 succeeded |
| [#352](https://github.com/ZicZac-hub/scorepredict-ai/pull/352) | Shared research dependencies and SciPy | Full regression 2,729 tests and eight subtests passed |
| [#353](https://github.com/ZicZac-hub/scorepredict-ai/pull/353) | Independent receipts and evidence authentication | Full regression succeeded |
| [#354](https://github.com/ZicZac-hub/scorepredict-ai/pull/354) | Temporary output for V52.2 validation | Full regression and V52.2 succeeded |
| [#355](https://github.com/ZicZac-hub/scorepredict-ai/pull/355) | Independent day-block protocol and failure metrics | Full regression succeeded |
| [#356](https://github.com/ZicZac-hub/scorepredict-ai/pull/356) | Exact-five replay, tail certification and settlement | Full regression succeeded |
| [#357](https://github.com/ZicZac-hub/scorepredict-ai/pull/357) | Archive inventory and corrections | Full regression succeeded |
| [#358](https://github.com/ZicZac-hub/scorepredict-ai/pull/358) | Integrated V52.4, cutoff conflicts and market-invalid row isolation | Latest isolated run passed 84 tests, latest full run was in progress at the audit. Earlier integrated revision passed 2,793 tests and eight subtests |
| [#359](https://github.com/ZicZac-hub/scorepredict-ai/pull/359) | Outcome-preserving high-score and margin research | Full regression 2,764 tests and eight subtests passed |

The inherited SciPy failure was a pytest collection error in the stacked V52.3 source caused by the full regression workflow installing production requirements without SciPy. The SciPy repair had already passed hosted CI on the open research lineage. Pinned main still used the production-only install in its full-test workflow. The archived V52.4 validation found 3,759 retained compact hashes matching and zero independently authenticated raw-response receipts. Its V52.2 replay output-path bug could overwrite the tracked derived output during validation. PR #354 sends workflow output to a temporary path. PR #358 additionally repaired an exclusion that conflated invalid market data with the results-only comparison population. [Collection error](https://github.com/ZicZac-hub/scorepredict-ai/actions/runs/49052844729) · [Earlier stack regression](https://github.com/ZicZac-hub/scorepredict-ai/actions/runs/49074598668) · [Latest isolated stack](https://github.com/ZicZac-hub/scorepredict-ai/actions/runs/49170092126) · [PR 359 regression](https://github.com/ZicZac-hub/scorepredict-ai/actions/runs/49152967011)

## Active coefficients, missing evidence and low-score mechanism

At the initial audit the V51 fit used a bookmaker-derived grid with a **78.9581% log-pool exponent** when all positively weighted source grids are available. The active source exponents were venue 7.1695%, similar opponents 11.0653%, form 2.1535% and head-to-head 0.6536%. The bookkeeping label “active” means a group passed the sequential screening stage. History (1,944 rows) and API-Football xG (870 rows) both passed that screen and then had zero coefficients in the all-row refit. API-Football xG alone reduced performance in the 17-source ablation (gain −0.00149 nats per match, Holm-adjusted p=1). Sportmonks xG had 21 covered settled rows and only 12 in the training split. The eligibility minimum was 150 training rows. GOAL forecasts and confirmed XI features had zero training rows. Injuries had 113 and player data 106. Elo, common opponents, rest, draw and temperature did not help on later test days. The fitted V51 walk-forward gain on ten days was −0.0006 nats per match (95% −0.00786 to +0.00581). [V51 fitted weights](https://github.com/ZicZac-hub/scorepredict-ai/blob/ea7ea2a364a14246c30020efe5da6df5e6783652/data/v47_pro_five/v51/weights.json) · [V51 source and ablation report](https://github.com/ZicZac-hub/scorepredict-ai/blob/ea7ea2a364a14246c30020efe5da6df5e6783652/data/v47_pro_five/v51/REPORT.md)

Research fitted V52 on `C.smooth(r["probs"])`, whereas live V52 takes `F51.leg_model(...)` as its base. The production artifact explicitly records that distinction. Its only fitted group was `pool_dc`, at 0.366123. High-goal terms, margin terms, negative binomial and bivariate Poisson were challenger terms. V52's original report had 3,190 settled inputs and 2,654 test singles over 17 calendar days. It reported 340 exact singles and 405/5,100 sampled overlapping arm-E pairs (7.94%, predicted coverage 6.48%). The all-pair layer comparison was +0.023 points per day (95% −0.018 to +0.061); Big pairs had 100 hits under V52 versus 102 under its market base, over 2,102 overlapping pairs. Diversification capped at two exacts per leg reduced performance by 0.765 points per day on the sampled comparison. V52.1's updated study likewise rejected all eight single challengers. [V52 report](https://github.com/ZicZac-hub/scorepredict-ai/blob/ea7ea2a364a14246c30020efe5da6df5e6783652/data/v47_pro_five/v52/REPORT.md) · [V52.1 report](https://github.com/ZicZac-hub/scorepredict-ai/blob/ea7ea2a364a14246c30020efe5da6df5e6783652/data/v47_pro_five/v52_1/REPORT.md)

The V51/V52 daily selector still uses V49 eligibility, which excludes an earlier-grid modal 2–0 or 0–2 fixture before estimating its five-line coverage. At the December 14 cutoff, it excluded Inter–Torino from 11 retained price-eligible Big fixtures. The inherited selector maximizes five-line coverage and the worldwide path also truncates the slate by concentration. These rules favor concentrated forecasts by construction and can alter which favorite profiles enter the sample. The archive has too few authenticated complete contemporary slates to measure whether the selection preference improves realized daily hits. The December 14 replay found only 45 eligible pairs from currently retained evidence where the original freeze recorded 120. It reproduced the original top-ranked pair among the retained candidates and the 8.7299% predicted coverage to floating-point precision. [V51 candidate filter](https://github.com/ZicZac-hub/scorepredict-ai/blob/ea7ea2a364a14246c30020efe5da6df5e6783652/v51_full_evidence.py#L636) · [V49 score exclusion](https://github.com/ZicZac-hub/scorepredict-ai/blob/ea7ea2a364a14246c30020efe5da6df5e6783652/v49_dc_challenger.py#L173)

The bookmaker reconstruction applies the power margin remover to each sufficiently long list, then supplies zero for a score missing from a particular book when taking the cross-book median. A longer-term arithmetic blend restores some probability through Dixon–Coles smoothing, while the optional earlier multi-market geometric step retains the initial support. Both December 14 actual scores were quoted by all eight books, so omission of those scores does not explain that pair. The cutoff odds hashes matched both frozen legs. For those same fixtures, only two or three books quoted 5–3 and 6–0, so the raw median assigned them zero. The stored smoothed market grids put small positive probabilities on them. The newest local receipt for both was 13.5 minutes before cutoff. The newest provider publication was 4 h 34 m old for Lorient–Lille and 59 m old for Sunderland–Nottingham Forest. A fresh local receipt can therefore contain older published odds. [Market reconstruction](https://github.com/ZicZac-hub/scorepredict-ai/blob/ea7ea2a364a14246c30020efe5da6df5e6783652/v47_pro_five.py#L178)

The live workflow retains the V47 name and still collects odds and finals. It invokes V51 then V52, each with a separate predictable archive. Pinned main uses one date-based routing map for daily doubles and the archive, so post-switch V47/V48 files do not supply V52 daily picks through this route. The transition-day every-game screen had a separate fallback bug. It admitted a V51 game by Sydney date alone and replaced it only if the corresponding V52 file existed, so a missing V52 record could show the V51 shadow for a game whose own lock was already assigned to V52. A separate day-boundary bug exists in inherited V51/V52 code: the lock-window end adds a fixed 24 hours after converting Sydney midnight to UTC, which gives a one-hour error on a clock-change day. December 12–14 do not overlap a clock change. [Collector loop](https://github.com/ZicZac-hub/scorepredict-ai/blob/ea7ea2a364a14246c30020efe5da6df5e6783652/scripts/v47_live_loop.sh#L50) · [Website routing](https://github.com/ZicZac-hub/scorepredict-ai/blob/ea7ea2a364a14246c30020efe5da6df5e6783652/website_routing.py) · [Legacy day window](https://github.com/ZicZac-hub/scorepredict-ai/blob/ea7ea2a364a14246c30020efe5da6df5e6783652/v51_full_evidence.py#L859)

## Verified frozen failure reconstruction

For December 14, Lorient beat Lille **2–0** and Sunderland drew Nottingham Forest **2–2**. Both API-Football records contained verified regulation-time fulltime scores. Arm E froze exactly `1–1 / 0–1`, `1–1 / 1–1`, `0–1 / 0–1`, `0–1 / 1–1`, and `1–1 / 0–0`. The correct exact outcome was **110th**, with **0.2434%** joint probability versus **8.7299%** projected coverage from the original five. The two actual scores were eighth and ninth for each version. The V51 same-pair result ranked 106th (0.2491%). None of the frozen A–G arms hit. [Frozen decision](https://github.com/ZicZac-hub/scorepredict-ai/blob/ea7ea2a364a14246c30020efe5da6df5e6783652/data/v47_pro_five/v52_sets/2026-12-14.json) · [Lorient result](https://github.com/ZicZac-hub/scorepredict-ai/blob/ea7ea2a364a14246c30020efe5da6df5e6783652/data/v47_pro_five/results/1552850.json) · [Sunderland result](https://github.com/ZicZac-hub/scorepredict-ai/blob/ea7ea2a364a14246c30020efe5da6df5e6783652/data/v47_pro_five/results/1557516.json)

| Leg and regulation score | Actual rank | Market → frozen V51 → frozen V52 | V52 goal rates | API-Football xG source-only rates |
| --- | ---: | ---: | ---: | ---: |
| Lorient–Lille 2–0 | 8 | 5.7190% → 6.3319% → 6.1764% | 1.071–1.143 | 1.177–0.837 |
| Sunderland–Nottingham Forest 2–2 | 9 | 4.0931% → 3.9333% → 3.9405% | 0.928–1.272 | 1.648–1.599 |

This lock used a V51 market exponent of 84.4384% with history 4.3573%, venue 11.2043%, and a separate nonzero rest/congestion tilt. The V52 DC pool at lock was 0.350058. The xG was present for both legs and had zero weight. Injury data was present and had zero coefficients. Neither starting XI was confirmed by cutoff. Neither fixture had a favorite above 44% to win. The second fixture's estimated four-plus-goal probability was 18.15%, so the four-goal draw was an infrequent but explicitly modeled event. The locked grid reproduces the miss via probability estimation and five-line allocation on the selected pair. It does not establish whether a different pair-selection policy would have done better on the incomplete slate. After reproducing both V52 grids within the archive rounding error, I removed one model component at a time and recomputed the probabilities at the original cutoff. For Lorient 2–0, history, venue and rest/congestion increased the exact-score probability by 0.076, 0.093 and 0.235 percentage points, while the added Dixon–Coles layer reduced it by 0.155 points. For Sunderland 2–2, those effects were −0.009, −0.068, −0.023 and +0.007 points. These one-at-a-time effects share the same fitted weights, are non-additive, and measure the archived model’s response to removing a component. The machine-readable audit includes available component coefficients, source-only goal-rate estimates, market-to-V51 and V51-to-V52 probability changes, source receipt references, ranks and all frozen lines for the eight retained V51/V52 failures across both universes. It records individual removal effects only where the retained cutoff inputs reproduce the frozen grid. The older archive includes legacy rows that lack a recoverable complete frequency grid. [Failure analysis archive](https://github.com/ZicZac-hub/scorepredict-ai/blob/ea7ea2a364a14246c30020efe5da6df5e6783652/research/v52/failure_analysis.json)

| Version and universe | Sydney day | Actual pair | Leg ranks | Joint rank | Joint probability | Five-line coverage |
| --- | --- | --- | --- | ---: | ---: | ---: |
| V51 Big | 12 Dec | 1–1, 0–0 | 1, 7 | 16 | 0.8591% | 6.5016% |
| V51 Big | 13 Dec | 0–0, 2–1 | 4, 4 | 16 | 0.9843% | 7.3924% |
| V51 Big | 14 Dec | 2–0, 2–2 | 8, 9 | 106 | 0.2491% | 8.8799% |
| V51 World | 12 Dec | 2–0, 2–0 | 2, 5 | 22 | 1.1104% | 10.8080% |
| V51 World | 13 Dec | 2–2, 1–0 | 10, 1 | 58 | 0.5015% | 9.2772% |
| V51 World | 14 Dec | 2–2, 1–3 | 9, 6 | 107 | 0.2400% | 9.1654% |
| V52 Big | 14 Dec | 2–0, 2–2 | 8, 9 | 110 | 0.2434% | 8.7299% |
| V52 World | 14 Dec | 2–2, 1–3 | 9, 6 | 107 | 0.2437% | 9.1337% |

## Matched frozen calibration before the candidate

A local read-only regrade using the repository's frozen-record integrity and regulation settlement checks found 109 verified V52 single predictions on two Sydney days, with two pending. V51 has 376 verified single predictions on four days, with three pending and one void. All graded V51 Big and World doubles lost (0/3 for each). V52 was 0/1 in each universe. V51 Big and V52 Big on December 14 used the same fixtures, as did their respective World picks. These denominators measure issued forecasts and overlap across variants.

| Grid on the 109 verified V52 fixtures | Exact top-score hits | W/D/L hits | Folded log loss | Folded multiclass Brier |
| --- | ---: | ---: | ---: | ---: |
| Frozen market base | 10 | 58 | 3.113874 | 0.942919 |
| Frozen V51 component | 10 | 55 | 3.121252 | 0.943998 |
| Frozen V52 | 10 | 57 | 3.113706 | 0.943507 |

| Exact score or goal band | V52 modal picks | Observed | V52 summed expected count |
| --- | ---: | ---: | ---: |
| 0–0 | 0 | 3 | 6.58 |
| 1–0 | 11 | 10 | 9.23 |
| 0–1 | 4 | 5 | 7.51 |
| 1–1 | 68 | 8 | 11.91 |
| 2–0 | 7 | 6 | 7.81 |
| 3–0 | 5 | 6 | 4.65 |
| 4–0 | 0 | 0 | 2.27 |
| Four or more total goals | 0 | 42 | 37.04 |
| Six or more total goals | 0 | 10 | 9.18 |

The same retained V52 batch has 83/109 modes of 1–0, 0–1, or 1–1 and 23 such verified outcomes. Their summed probabilities expect 28.65 occurrences. Modes count the most likely individual score and cannot be interpreted as the model assigning it all probability. The longer original V52 market-base walk-forward sample shows the direction reversed for 0–0 and 1–1, forecasting 177.2 and 300.7 versus 196 and 329 observed. Four-plus totals were 842.7 expected versus 854 observed. This supports checking calibration by matchup, slate and period rather than imposing a general low-score penalty. [Original walk-forward calibration](https://github.com/ZicZac-hub/scorepredict-ai/blob/ea7ea2a364a14246c30020efe5da6df5e6783652/data/v47_pro_five/v52/REPORT.md#5-low-goal-and-high-goal-engines-predicted-against-observed-walk-forward)

Strong favorite means the frozen V52 grid gave the team at least a 60% win probability. All grid comparisons use the same 28 qualifying fixtures, with exact top-score hits of 5 for the market base and 4 each for V51 and V52. Score rows are oriented favorite-first for either venue.

| Favorite result | Observed | Market expected | V51 expected | V52 expected |
| --- | ---: | ---: | ---: | ---: |
| Win by one | 7 | 6.15 | 6.18 | 6.14 |
| Win by two | 5 | 5.62 | 5.59 | 5.59 |
| Win by three | 6 | 3.94 | 3.87 | 3.89 |
| Win by four or more | 2 | 4.13 | 3.95 | 4.03 |
| Clean sheet | 10 | 11.87 | 11.79 | 11.84 |
| Concedes | 18 | 16.13 | 16.21 | 16.16 |
| Fails to win | 8 | 8.16 | 8.41 | 8.35 |
| 2–0 | 3 | 2.96 | 2.96 | 2.96 |
| 3–0 | 3 | 2.37 | 2.34 | 2.35 |
| 4–0 | 1 | 1.49 | 1.44 | 1.46 |
| 2–1 | 4 | 2.55 | 2.55 | 2.53 |
| 3–1 | 2 | 2.02 | 2.00 | 1.99 |
| 4–1 | 3 | 1.25 | 1.22 | 1.23 |
| 3–2 | 0 | 0.90 | 0.90 | 0.89 |

The V52.4 retained development ablation separately reported 3.20186, 3.19970 and 3.17086 folded log loss for Poisson league rates, Dixon–Coles league rates and regularized opponent-adjusted Poisson on 176 matched fixtures over three days. It reproduced only one counterfactual shared-cutoff pair with outcomes, which missed. Its slate completeness was unverified. The V52.3 and V52.4 drafts have no official issued selection series. The V52.2 prospective holdout runs from 15 January to 14 July 2027 (Sydney) and is sealed separately. [V52.4 integrated report](https://github.com/ZicZac-hub/scorepredict-ai/blob/b71cab49f1501fb73304d643ed8b38998d82d0b0/research/v52_4/RESULTS.md) · [V52.4 validation](https://github.com/ZicZac-hub/scorepredict-ai/blob/b71cab49f1501fb73304d643ed8b38998d82d0b0/research/v52_4/VALIDATION.md)

## Implemented V52.5 research

### Opponent-adjusted team strength

The dynamic challenger updates a team's attack and defensive weakness separately against the rates expected against that opponent, venue and competition. It carries team estimates forward toward league priors with configurable time decay, supports an optional venue-specific rating, caps the influence of unusually large goal residuals, and separates uncertain team effects from the current league scoring environment. Training consumes each physical result once. Receipt-strict mode uses verified availability, and historical results-only development uses a disclosed kickoff-plus-four-hour proxy when a genuine earlier receipt is unavailable. Neither mode uses missing xG as zero. [Dynamic model](v52_5_strength.py) · [Nested evaluation](v52_5_research.py)

The short chronological archive covered 3,589 eligible result observations over 14 Sydney dates and 135,768 multi-season history records. An inner warm-up of five days and 200 games left 1,837 outer fixtures and seven fixed, disjoint, same-day reference pairs. Each day's settings used only earlier eligible validation results. The adaptive policy selected slow strength on three dates and the league baseline on four. Both hit 1/7 on the exact-five endpoint. The adaptive policy improved single exact scores from 231 to 240 and W/D/L hits from 835 to 842. Exact log loss fell from 3.09342 to 3.04741 and multiclass Brier from 0.93551 to 0.93337. [Observed-reference-pair results and ranks](research/v52_5/results_only.json)

On a common stratum of 419 fixtures with a pre-match strength-model favourite at or above 60%, adaptive strength hit 53 exact singles versus 40 for league Poisson. Favourite wins by three were 48 observed, 42.95 expected under adaptive and 22.45 under league Poisson. Wins by four or more were 58 observed, 39.12 adaptive and 10.74 league Poisson. For four or more total goals, 171 were observed versus 157.29 adaptive and 125.50 league Poisson. The differing stratification and chronology preclude comparison with the 28-match frozen V52 favourite sample. [Results-only calibration](research/v52_5/results_only.json)

Rerunning the same cutoff on the rebased archive yielded 1,843 eligible results, including 914 compact sweep rows versus 2,660 originally retained. Both trials still included the same 929 immutable local results. The changed inputs yielded 933 outer fixtures and seven fixed reference-pair days. Both the candidate and league Poisson missed all seven pairs. The candidate reduced exact-score log loss from 3.13097 to 3.08077 and had fewer exact singles, 96 versus 123. This second replay measures sensitivity to the retained archive. It overlaps the original dates and is unsuitable as independent confirmation. [Main recheck replay](research/v52_5/results_only_main_recheck.json)

The separate five-league replay tuned decay and regularisation on 1,755 matches and 167 reference-pair days from 2025/26. League Poisson won with 10 hits. Slow, medium, fast and venue challengers hit 7, 8, 4 and 7. The later 500-match, 48-pair-day window retained the league-only model as the selected policy and recorded two hits. Exploratory slow, medium, fast and venue models hit 1, 1, 0 and 0 despite lower single-score log loss. The familywise seven-day block intervals all included zero. Team strength remains an offline challenger. [Independent benchmark](research/v52_5/league_strength_benchmark.json)

### Score dispersion and strong-favourite calibration

The mean-matched comparison held expected goal rates fixed and changed dispersion in both directions. Overdispersed COM-Poisson, Poisson, and underdispersed COM-Poisson scored 0/7, 2/7, and 2/7 on the same fixed medium-strength pairs. Their single-score log losses were 3.02237, 3.03010 and 3.05913. The overdispersed arm improved log loss while losing every double. Reported V52 comparisons also leave higher-goal, margin, negative-binomial and bivariate-Poisson terms in research. Dynamic Dixon–Coles is covered by the incumbent replay and V52.4 league-rate check. The current experiments give no basis to select a score family by matchup. Bivariate Weibull, hierarchical mixtures, posterior score selection and cross-match dependence were left unevaluated as V52.5 changes. [Dispersion ablation](research/v52_5/results_only.json) · [Incumbent V52 distribution results](data/v47_pro_five/v52/REPORT.md)

The conditional calibration challenger estimates observed-to-expected frequencies within W/D/L strata. It pools rare winning-margin and clean-sheet cells toward earlier outcome-specific estimates, with coarse predeclared strata for favourite venue, win probability, expected total and expected goal difference. It preserves the original W/D/L totals and folded tail cells. The minimum fit is 200 earlier authenticated exact labels across five Sydney days. The original 109-game, two-day authenticated cohort cannot fit the challenger, so a measured V52-to-V52.5 conditional calibration table awaits data. The market challenger below provides a measured separate before/after comparison. [Conditional model and selector](v52_5_shadow.py) · [Same-cutoff trial](v52_5_trial.py)

### Market reconstruction and chance quality

The reconstructed market uses cutoff-eligible, hash-checked odds packets and distinguishes provider publication from local receipt time. It estimates score probabilities from the latest usable within-book correct-score quotes, gives unquoted scores support through the prior outside the book's quoted mass, and projects onto coherent 1X2 and total-goal margins with further checked market constraints where available. It records unusable and inconsistent market groups explicitly. There are no additional provider requests. [Market code](v52_5_market.py)

All 109 authenticated V52 games in the exploratory two-day test reconstructed successfully. The challenger increased expected 4+ total-goal frequency from 33.98% to 36.81%, compared with 42/109 observed (38.53%). Its modal score had two or fewer goals on 96 games versus 91 for V52, with 37 such outcomes observed. That distinction matters because a model can put more probability in the high-score tail while still selecting a low-score mode. The archived official exact five lost again, and the actual joint rank worsened from 110 to 116 while the challenger's self-rated coverage rose from 8.73% to 9.34%. [Market diagnostic](research/v52_5/market_results.json)

| Favourite result in 28 common V52 strong favourites | Frozen V52 | Market reconstruction | Observed |
| --- | ---: | ---: | ---: |
| Win by one | 21.93% | 21.88% | 25.00% |
| Win by two | 19.96% | 18.80% | 17.86% |
| Win by three | 13.90% | 13.34% | 21.43% |
| Win by four or more | 14.38% | 15.67% | 7.14% |
| Clean sheet | 42.28% | 41.58% | 35.71% |
| Fails to win | 29.83% | 30.31% | 28.57% |

The exact top score hit five times under reconstruction and four under V52 on these favourites. The market artifact reports favourite-oriented exact scores for both home and away sides. These two days are descriptive. Asian handicap, team-total and other-score category evidence lacked an authenticated implementation in this experiment. Opponent-adjusted non-penalty xG, big chances, set pieces, player contribution, tactical and managerial effects also lacked a sufficiently matched pre-match cohort. In the frozen V52 audit, xG evidence was present in 77 of 109 games with zero xG influence and zero confirmed starting lineups. API-Football remains primary and GOAL remains the lineup fallback. No tactical model inferred missing data. [Frozen evidence audit](research/v52_5/authenticated_game_audit.json) · [Favourite-oriented market counts](research/v52_5/market_results.json)

### Same-cutoff replay, slate, and settlement

New V52 game records carry additional V52.5 evidence manifests with source references, receipt times, hashes, features, missingness, fitted parameters and full-precision grids. Snapshot replay calls the same V51 combiner and V52 layer as live. It uses recorded full-evidence grids for V52.5 research. The existing V52 historical fit and V52.1 retrospective reconstructed inputs retain their original meaning. Historical game records remain as originally frozen and are admitted only with valid identities, hashes, cutoffs, and verified regulation labels. Existing V52.2 sealed dates are excluded from V52.5 fitting, capture, and evaluation. The current archive cannot reproduce the full eligible daily population. [Replay adapter](v52_5_prematch.py) · [Archive diagnostics](research/v52_5/authenticated_game_audit.json) · [Protocol](research/v52_5/PROTOCOL.json)

For each frozen official cutoff, the shadow keeps the original arm E as control, tests margin calibration on the same pair when its fit is ready, and records a same-pair market reconstruction when the odds support it. The separate inclusive slate arm lifts the inherited modal-score exclusion and records coverage, missing evidence, score concentration, and alternate eligible pairs at that official cutoff. The exact five highest distinct products maximize model coverage under independence. The solver uses unconditional probabilities and refuses a forecast if a folded tail could outrank fifth. It applies no minimum diversity rule and rejects shared-team pairs. The inclusive arm is a same-clock comparison. Early slates that would have triggered a different independent decision clock still need prospective capture. [Exact-five selection and tail check](v52_5_shadow.py) · [Shadow decisions and grading](v52_5_trial.py)

Shadow decisions, insufficiency, and missed windows are written once, before kickoff when there is a prediction. Verified future misses produce a separate frozen diagnostic with the original five, actual ranks and probabilities, expected goals, margin probabilities, source features and comparable arm outcomes. The archive correction timestamp constrains label availability. These records expose estimation and pair-choice differences where the arms are both settled. A missed event on a single pair cannot identify a causal failure mechanism. [Trial grading](v52_5_trial.py)

### Routing and CI repair

The exact-five website routes by the explicit version schedule. The live V47-named workflow still hosts the odds/finals loop, then runs V51 and V52. During the individual-game transition the site could display a V51 shadow fallback for a fixture whose lock belonged to V52. The retained 13 December archive had 167 pre-launch V51 locks and 35 later V51 shadow locks with all 35 corresponding V52 locks present, so the defect was reproducible without an observed incorrect settled route in that batch. The fix routes both previews and frozen games by their individual lock. The rebased branch inherits the upstream Sydney civil-day repair, which calculates each midnight in local time to handle 23- and 25-hour dates. The merged research stack installs the shared research requirements in the full CI job, including SciPy. [Routing patch](matchday_site.py) · [Full regression workflow](.github/workflows/prediction-tests.yml)

The final V52.4 draft stack was independently tested at commit `b71cab49f1501fb73304d643ed8b38998d82d0b0`. All 84 targeted tests passed, and the bounded replay reproduced the 176-game metrics listed above and zero verified complete daily slates. The same bounded replay on the rebased data found 175 common fixtures and 160 legacy market diagnostics. League Poisson, league Dixon–Coles and opponent Poisson had log losses of 3.20189, 3.19972 and 3.17059. Again, there were zero verified complete daily slates. The cumulative corrected stack is now merged through PR #363. A like-for-like V51 through V52.5 plus market-only and Poisson daily comparison is unavailable without authenticated complete cutoffs across versions. Treat the available numbers as matched fixture, overlapping historical sampled-pair, or reference-pair experiments as labelled. [V52.4 head](https://github.com/ZicZac-hub/scorepredict-ai/tree/b71cab49f1501fb73304d643ed8b38998d82d0b0)

On the rebased archive, the same market experiment covered 112 fixtures. The market challenger again hit 11 exact singles versus 10 for V52. Its log loss was 3.14121 versus 3.11252, and the same official pair still missed with the actual joint outcome dropping to 116th. [Main recheck market results](research/v52_5/market_results_main_recheck.json)

### Verification

The integrated full PostgreSQL-backed regression passed **2,939 tests and eight subtests** with zero skips. The targeted V52, website and archive run passed **782 tests**. After correcting the failure diagnostic to leave folded margin mass unallocated, all **16 shadow tests** passed, including the new regression for that diagnostic. The read-only live smoke check showed a V52 preview for 15 December Sydney time and zero V52.5 shadow decisions. The initial draft PR's Website check and V52.4 read-only research workflows both passed. [Website check](https://github.com/ZicZac-hub/scorepredict-ai/actions/runs/49250355865) · [V52.4 read-only research](https://github.com/ZicZac-hub/scorepredict-ai/actions/runs/49250355784)

### Reproduction

The committed experimental outputs pin the original archive cohort. Use data from the stated source revision for like-for-like counts. A newer archive can add verified results and change reconstructed quote coverage. The prospective reader works on the current branch and returns zero evaluated shadow days until genuine records exist.

```bash
python -m pip install -r requirements.txt -r research-requirements.txt 'pytest>=8,<10'
python -m pytest -q
python v52_5_research.py --as-of 2026-12-13T22:00:00Z --output /tmp/v525-results-only.json
python -m research.v52_5.league_strength_benchmark > /tmp/v525-league-benchmark.json
python v52_5_archive_audit.py --as-of 2026-12-13T22:07:00Z --output /tmp/v525-archive-audit.json
python -m research.v52_5.market_archive --output /tmp/v525-market.json
python v52_5_trial.py --as-of 2026-12-14T09:00:00Z
```

Production remains V52 arm E. Draft PR #368 proposes research-only capture after review, with rollback via `V52_5_SHADOW_ENABLED=false`. The protocol predeclares a fixed primary matched endpoint, a paired calendar-block interval, multiple-comparison control for secondary arms, and sample and issuance requirements. No earlier forecast has been relabelled as prospective and no existing frozen decision is modified. [Prospective protocol](research/v52_5/PROTOCOL.json) · [Draft pull request](https://github.com/ZicZac-hub/scorepredict-ai/pull/368)
