# V52.1: advanced-intelligence research challengers, provider diagnostics, settlement audit

Owner's request, 13 Dec 2026 (Sydney): build the components still missing from the 25-section
V52 brief as **separate, independently tested research challengers**, switch one on only if it
is validated on genuinely unseen data, keep V52 running normally and V51 as an independent
comparison, and report honestly whether V52.1 is more accurate than V52.

**Result: no challenger passed. The live model is unchanged (`v52-calibrated-ensemble-v1`).**
V52.1 is research, diagnostics and operational fixes; nothing here changes a prediction.

Code: `v52_1_models.py` (challengers), `v52_1_data.py` (as-of evidence per settled game),
`v52_1_research.py` (walk-forward tests, activation rule, draw investigation),
`v52_1_audit.py` (settlement, website display, registry validation),
`v52_1_diagnostics.py` (AI providers and Sportmonks, no paid calls). Tests: `tests/test_v52_1.py`.
Reports: `data/v47_pro_five/v52_1/REPORT.md`, `research/v52/SETTLEMENT.md`.

## 1. Test design (fixed before the results were seen)

* 2,743 settled priced games, each with the evidence that existed one hour before kickoff
  (team history games received by then, injuries, player shares, line-up information).
* Walk-forward over 16 days (27 Nov – 12 Dec, 2,207 games): for each day every parameter —
  V51's weights, V52's Dixon-Coles weight, each challenger's weight or calibration — is fitted
  on earlier days only. A challenger is also switched off for a day unless it lowered the log
  loss of the last 40% of the earlier days (nested validation).
* References on the same games: plain bookmaker market, V51's market base, V51, **V52**.
* **Activation rule** (all five needed): daily gain over V52 with a 95% day-bootstrap range
  above zero; sign test passing a Holm correction over every challenger; positive on the final
  7 days; five-double rate not significantly worse; active on ≥ 300 test games.

## 2. Results: each component against V52, V51 and the market

Log loss per game (lower is better): market 3.0268, market base 2.9350, V51 2.9347,
**V52 2.9325**. V52 beats V51 on unseen days (+0.0021, 95% +0.0004 to +0.0044); neither
beats the market base significantly.

| # | Component | Gain vs V52 (nats/game, 95%) | Five-double vs V52 (pts/day) | Verdict |
| --- | --- | --- | --- | --- |
| 1 | Hierarchical Bayesian attack/defence (MAP + Laplace, partial pooling) | −0.0012 (−0.0025 to −0.0001) | −0.05 | **worse**, not activated |
| 2 | Dynamic state-space strength (Kalman filter, Poisson) | −0.0007 (−0.0026 to +0.0008) | −0.10 (−0.18 to −0.02) | worse, five-double significantly worse |
| 3 | Chronological ML stacking of every grid | −0.0012 (−0.0040 to +0.0009) | −0.08 | not better |
| 4 | Change-point aware strength (CUSUM) | −0.0013 (−0.0025 to −0.0003) | −0.06 | **worse** |
| 5 | Line-up scenario mixture (start rates from 5,124 stored matches with player minutes) | never switched on; in-sample every κ > 0 made it worse | 0 | no effect found |
| 6 | Opponent-adjusted venue-split strength | −0.0015 (−0.0033 to −0.0001) | −0.06 | **worse** |
| 7 | Conditional low/high-goal calibration | −0.0015 (−0.0035 to 0.0000), on 3 days | +0.06 | not better |
| 8 | Player impact (attack, defence, goalkeeper) | not testable on unseen days (95 games with player shares in the inner window, 150 needed); fitted in-sample on 254 games its best effect is zero | 0 | no effect found |

Standalone, without the market, the history models score 3.00–3.01 against 2.96 for the
market base on the same games: team history alone is far less informative than bookmaker
prices, and none of it added to V52. Ungated fits (diagnostic, every earlier day, no switch)
were also below V52 for every component. **V52.1 is not demonstrably more accurate than V52.**

## 3. Draws and 0-0 (item 12)

| | Plain market | Market base | V51 | V52 | Observed |
| --- | --- | --- | --- | --- | --- |
| Draws, 2,207 test games | 553 | 538 | 530 | 528 | **596** |
| 0-0 | 152 | 148 | 148 | 147 | 165 |

* Two causes. (a) The bookmakers' own exact-score prices fall short — almost entirely
  because of one clustered weekend (6 Dec: 166 draws v 135 expected on 552 games); draws
  cluster by day (chi-square 30.3 on 16 days). Without 6 Dec the plain market is close
  (430 v 414, z 0.9). (b) **The pipeline lowers the draw share further** — V49's Dixon-Coles
  smoothing and V51's evidence pooling take ~25 expected draws off; without 6 Dec V52 is still
  short (430 v 393, z 2.1).
* Draws are under-predicted in low-scoring and evenly matched games and over-predicted in
  lopsided ones. A correction fitted on earlier days (V52 variant 4, V52.1 component 7) did not
  help on later days, because the largest excess was one weekend.
* **Registered prospective hypothesis** (counted only on games from 14 Dec): give V52's grid
  the plain market's draw share (`v52_1_models.dpm_apply`). It is not used for picks; it is
  re-tested on every research run under the same activation rule.
* 0-0: a modest excess (z 1.6), mainly in the first half of the test period; not significant.
  No 0-0 is forced into any pick.

## 4. Providers (items 9, 10, 11)

**AI (recorded by the live panel, `data/llm_research/status.json`; checked daily by the new
free diagnostic):** 4 of 8 configured providers work (OpenAI, Gemini, Cohere, Groq). The other
four need owner action, not code. First diagnostic run: Claude — key accepted, model listed,
calls refused for credit balance (add credit at Anthropic); Mistral — key accepted, model
listed, 402 (add billing); DeepSeek — 401 even on the free model list (replace the key);
Grok — 400 even on the free model list, which is how xAI answers a key it does not accept
(replace `XAI_API_KEY`; the model name was never reached).
Perplexity and Qwen are not configured. AI votes keep numeric weight 0: they are not
independent evidence and never improved validated probabilities.

**Sportmonks:** the last successful xG capture was 5 Dec; since then requests return
"authentication or permission" and empty data with a subscription message; the stored status
says the subscription entitlement is not verified. The diagnostic reads the free "My
Sportmonks" endpoints (leagues, resources, enrichments, usage) to show whether xG is in the
plan. If it is not, Sportmonks xG cannot be collected without changing plan, and no purchase
was made. API-Football's own provider xG is collected but was tested on 956 unseen games and
made predictions worse, so its weight stays 0.

**Tactical, referee, weather:** formations (the only tactical evidence available before
kickoff) exist for 955 games; one group — both sides with a settled formation — showed 0.30
more goals than V52 expected (269 games, significant after Holm over 6 groups). Found after
looking, so it is registered as a prospective hypothesis, not used. Referee names were not
stored anywhere; from now on the referee and venue already present in API-Football's final
answers are kept with each result (no extra request), so referee tendencies can be tested once
enough games accumulate. Weather is not provided by API-Football or GOAL API. **Correction (first diagnostic run,
13 Dec 2026, `data/diagnostics/v52_1_providers.json`):** the existing Sportmonks plan does include
weather, referees, predicted line-ups, formations and venues, for five leagues only (Premier
League, La Liga, Serie A, Ligue 1 and its play-offs; not the Bundesliga). It does not include
expected goals. With API-Football as the main source, Sportmonks could serve as a secondary
source for weather and predicted line-ups in those leagues; nothing was built for it yet.

## 5. Settlement and website display (item 15, `research/v52/SETTLEMENT.md`)

* Website against the grader: 2 V51/V52 doubles and 259 locked games checked, **0 mismatches**.
* Time from full time to the verified result: V48 daily median 37 min; every-game median
  7 min (90th percentile 199 min); V51 big doubles 256 min — the 12 Dec live-bucket starvation
  fixed in V52 (Como v Bologna, after the fix: about 20 minutes).
* 9 every-game legs (Saudi, Slovak, Swiss, Israeli, Cypriot, Northern Irish, Romanian games)
  were still pending 4.7–7.9 hours after kickoff although retried hourly. New: each check now
  records the provider's own status for an unsettled fixture (`result_waits/`), so the audit
  shows whether the provider has not finished the match or sends no full-time score.
* Runs four times a day in the research workflow.

## 6. Registry validation (item 14)

* Four versions' totals differ from a fresh recount: results settled after the registry was
  written. The audit job rewrites the registry each run.
* 15 study series carry no V-number (professional paired studies, smart double); they are
  listed rather than guessed.
* 700 frozen five-double rows repeat the same lines on the same pair and day as another series:
  research arms are not independent trials, and the audit says so wherever rates are shown.
* Every series with stored line probabilities is consistent with its own probabilities
  (all |z| < 2); none is shown to be over- or under-confident. Several older series stored no
  line probabilities, so their calibration cannot be checked.

## 7. The 25-section brief: status after V52.1

| Section | Status |
| --- | --- |
| 1, 24 accuracy goals, promotion | No version is shown to beat the market; V52 > V51 on log loss; 70% is not reachable with five lines |
| 2, 14 historical audit, registry | Done; validated against a recount; V1–V5 unrecoverable |
| 3 failure analysis | Done (18 categories; 12–13 Dec regressions) |
| 4 team strength | Elo, dynamic attack/defence (V51); hierarchical Bayesian, Kalman, change points, venue split, rating uncertainty (V52.1) — tested, none helps |
| 5 common/similar opponents | V51 v6: common weight 0; similar tested; formation/style similarity not built |
| 6 head-to-head | V51 (weighted, shrunk) |
| 7, 8 low/high-goal engines | Markets from one grid (V52); calibration tested (V52, V52.1) — no gain; draw hypothesis registered |
| 9 ensemble | V52 layer; NB, bivariate, stacking, Bayesian and state-space tested — only Dixon-Coles pooling kept |
| 10 xG | Provider xG weight 0 (worse); Sportmonks xG blocked by plan (diagnostic) |
| 11 players, line-ups | Player impact and line-up scenarios tested — no effect; confirmed XIs rarely exist at the 60-minute lock |
| 12 context | Rest/congestion (V51); referee capture started; weather unavailable; motivation not modelled |
| 13 market | Plain, calibrated and smoothed market compared; market movement studied in V51 |
| 14, 15 selection | Arms A–G frozen and graded prospectively; big-game rule unchanged (owner's choice) |
| 16 AI | Diagnosed; 4 of 8 working; owner actions listed; numeric weight 0 |
| 17 providers | Endpoint health (V51), finals fallback (V52), result-wait status and daily diagnostics (V52.1) |
| 18, 19 freezing, settlement | V51 machinery; early elimination; latency audit |
| 20 website | V52 shown; early loss; checking stays in GitHub |
| 21, 22, 23 validation, research loop, tests | Walk-forward, nested gate, Holm, bootstrap; research 4×/day; diagnostics daily; 27 V52/V52.1 tests |

**Still missing:** gradient-boosting or neural models (the live job installs no ML library and
1,600 games with evidence are too few to fit them without overfitting); formation and
playing-style similarity; travel distance, motivation and weather; referee features (data
collection started today); Sportmonks xG (plan); AI providers needing new keys or billing.

## 8. API-Football as the main source (owner, 13 Dec 2026)

Audit of every input the live V52 pick uses (and V51 beside it):

| Data | Source before | Source now |
| --- | --- | --- |
| Fixtures and kickoffs | API-Football | API-Football |
| Bookmaker exact-score odds | API-Football (4+ bookmakers) | API-Football |
| Team history (3 seasons), league tables around both teams | API-Football | API-Football |
| Head-to-head | API-Football, plus GOAL API stats | **API-Football only** |
| Injuries and suspensions | API-Football | API-Football |
| Player statistics (attack/defence/goalkeeper shares) | API-Football | API-Football |
| Confirmed line-ups | API-Football, GOAL API as back-up | API-Football; **GOAL API only when API-Football has none near kickoff** |
| Outside prediction (weight 0) | API-Football and GOAL API | **API-Football only** (GOAL's is not in its free plan) |
| Expected goals | API-Football provider xG (weight 0, tested worse) | same; Sportmonks xG is not used by any pick |
| Results and settlement | API-Football (every stored final, 2,189 of 2,189) | API-Football; referee and venue now kept from the same answer |

* The prediction chain was already API-Football-based; football-data.org is used only by the old
  hidden research pages, and Sportmonks only by separate research jobs. Neither feeds a pick.
* Change: GOAL API is now a pure fallback (`GOAL_API_MODE`, default `fallback`; `full` restores
  the earlier behaviour, `off` never calls it). This stops ~3 GOAL requests per game that only
  returned "not in plan" or duplicated API-Football's head-to-head, and keeps GOAL's 100-a-day
  allowance for the one thing it can add: line-ups API-Football has not published yet.
* Every new V52 record carries `data_sources` per leg (which provider supplied each item and the
  share from API-Football); the settlement audit summarises it for all locked V52 predictions.
* Tests: `test_goal_api_is_only_a_line_up_fallback_by_default` (fallback / full / off),
  `test_v52_records_name_api_football_as_the_main_source`.

## 9. Migration and rollback

Merging changes no prediction and no model weight. It makes GOAL API a line-up fallback only (`GOAL_API_MODE`), adds two research steps to the V52
research workflow, a daily diagnostics workflow, and two no-extra-request fields when finals
are fetched (referee/venue on results; provider status of unsettled fixtures in
`result_waits/`). Rollback: revert the merge; V52 and V51 are unaffected.
