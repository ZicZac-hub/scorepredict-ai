# Version archive

Every version found in the history, in the order it reached main. The code of a version is the git tag beside it. See [the guide](../../HISTORY_ARCHIVE.md) for how to restore one.

| Version | On main from (UTC) | Tag | Later changes | What it was |
| --- | --- | --- | ---: | --- |
| [V1](V1/manifest.json) (inferred) | 2026-11-10 05:49 | `version/V1` | 0 | Unnumbered first engine: recent scoring and conceding rates, home and away splits, league averages, independent Poisson goals; selected-fixture and manual two-match doubles. |
| [V2](V2/manifest.json) (inferred) | 2026-11-10 19:15 | `version/V2` | 0 | Ten-match venue form; 55% multiplicative strength and 45% arithmetic attack/defence; head-to-head shown as context only. |
| [V3](V3/manifest.json) (inferred) | 2026-11-10 21:57 | `version/V3` | 0 | Pulls short team histories toward league averages; original kept as baseline. |
| [V4](V4/manifest.json) (inferred) | 2026-11-10 22:34 | `version/V4` | 0 | Weights results by elapsed days so stale samples count less. |
| [V5](V5/manifest.json) (inferred) | 2026-11-10 23:29 | `version/V5` | 0 | Caps extreme scores and measures the effective sample after weighting. |
| [V6](V6/manifest.json) (inferred) | 2026-11-13 06:11 | `version/V6` | 0 | Competition-matched venue form with calendar decay; experimental variants (regularized, strength, opponent-adjusted, Dixon-Coles, temperature). |
| [V7](V7/manifest.json) (inferred) | 2026-11-13 08:04 | `version/V7` | 0 | Regularized time-weighted Poisson attack/defence by opponent, fitted home/away effects and Dixon-Coles low-score dependence; falls back to V6. |
| [V8](V8/manifest.json) | 2026-11-14 00:13 | `version/V8` | 8 | Evidence ensemble: 45% V6, 35% fitted opponent model, 20% Elo when all qualify; ranks distinct score pairs by the product of leg probabilities. |
| [V9](V9/manifest.json) | 2026-11-14 00:50 | `version/V9` | 0 | Removes bookmaker margin from 1X2 and over/under 2.5 and blends 55% original with 45% market-adjusted probabilities. |
| [V10](V10/manifest.json) | 2026-11-14 02:24 | `version/V10` | 46 | Median of at least three de-margined books; stores timestamped grids, controls and daily sets separately. |
| [V11](V11/manifest.json) | 2026-11-14 02:38 | `version/V11` | 0 | Freezes a fresher V8 forecast (v8_near) and prefers it for new selections while keeping the earlier record. |
| [V12](V12/manifest.json) | 2026-11-15 05:18 | `version/V12` | 1 | League score-frequency adjustment of V8 with an 80-game minimum, 120-game prior and bounded multipliers. |
| [V13](V13/manifest.json) | 2026-11-15 06:22 | `version/V13` | 2 | V8/V7/V6/V12 hybrid (60/20/15/5); highest joint, balanced and diversified line choices. |
| [V14](V14/manifest.json) | 2026-11-15 07:04 | `version/V14` | 0 | Scores each line by the smaller of its V7 and V8 joint probabilities and keeps the five highest; no guaranteed lower bound. |
| [V15](V15/manifest.json) | 2026-11-15 07:29 | `version/V15` | 1 | AI shadow test: two genuine pre-match provider votes per leg may nudge close statistical rankings within a cap; providers share the same inputs. |
| [V16](V16/manifest.json) | 2026-11-15 07:43 | `version/V16` | 0 | Matches AI responses to the exact frozen forecasts, dates and input digests. |
| [V17](V17/manifest.json) | 2026-11-15 08:18 | `version/V17` | 3 | Single and paired double chance (e.g. home or draw); a different product, never counted as exact score. |
| [V18](V18/manifest.json) | 2026-11-15 08:36 | `version/V18` | 0 | Source and result identity checks, Wilson intervals and Brier error for broad outcomes; recalibration tested on earlier results only. |
| [V19](V19/manifest.json) | 2026-11-15 08:52 | `version/V19` | 0 | Common market model applied to both original V8 legs; five highest products. |
| [V20](V20/manifest.json) | 2026-11-15 11:15 | `version/V20` | 0 | 65% original grid with 35% matchup goal form; recent and head-to-head context. |
| [V21](V21/manifest.json) | 2026-11-15 12:21 | `version/V21` | 27 | V8 against independent Poisson, negative binomial (r=3) and bivariate Poisson (shared 0.12); pairs ranked by the lowest coverage across models. |
| [V22](V22/manifest.json) | 2026-11-15 12:55 | `version/V22` | 15 | Needs verified historical xG and qualifying market evidence; goal-grid blend, bounded market adjustment, temperature and a separate AI quality check. |
| [V23](V23/manifest.json) | 2026-11-15 21:37 | `version/V23` | 8 | Adjusts V8 with winner and goal-total prices, optional 20% xG; venue form is context with zero direct weight. |
| [V24](V24/manifest.json) | 2026-11-16 11:23 | `version/V24` | 9 | Captures bookmaker markets by date before fixture selection. |
| [V25](V25/manifest.json) | 2026-11-16 12:15 | `version/V25` | 22 | Robust selector: each line scored by its smallest joint probability across four distributions; separate anchored model blends 75% V8 with 25% alternatives. |
| [V26](V26/manifest.json) | 2026-11-22 06:39 | `version/V26` | 0 | Total-goal band calibration from at least 30 prior verified results with an 80-game prior and capped factors. |
| [V27](V27/manifest.json) | 2026-11-22 07:35 | `version/V27` | 0 | Ranks pairs by 60% V8 optimal coverage plus 40% V25 robust coverage, discounted for source age. |
| [V28](V28/manifest.json) | 2026-11-22 07:46 | `version/V28` | 2 | Freezes the full eligible slate and compares quality against robust pair choice at one cutoff. |
| [V29](V29/manifest.json) | 2026-11-22 08:08 | `version/V29` | 1 | Tests the best alternative using a different fixture pair. |
| [V30](V30/manifest.json) | 2026-11-22 08:19 | `version/V30` | 1 | Grades full original V28 rankings; candidate hits are dependent. |
| [V31](V31/manifest.json) | 2026-11-22 09:00 | `version/V31` | 1 | Collects missing finals for original slate fixtures. |
| [V32](V32/manifest.json) | 2026-11-22 10:12 | `version/V32` | 0 | Do top-ranked pairs beat lower-ranked pairs on settled slates? |
| [V33](V33/manifest.json) | 2026-11-22 10:18 | `version/V33` | 0 | Early-settling top and bottom groups of 1, 5 and 10 pairs. |
| [V34](V34/manifest.json) | 2026-11-22 22:15 | `version/V34` | 0 | Splits score errors, probability on the actual result and goal totals. |
| [V35](V35/manifest.json) | 2026-11-22 22:26 | `version/V35` | 2 | Six fixed variants on the V28 pair: V8, anchored, temperature 1.15 / 0.85, goal tilts +/-0.15. |
| [V36](V36/manifest.json) | 2026-11-23 04:22 | `version/V36` | 2 | Baseline, temperature 1.10 and +0.10 goal tilt capped at eight goals. |
| [V37](V37/manifest.json) | 2026-11-23 08:40 | `version/V37` | 3 | Single-fixture sparse-history experiment for European club competitions. |
| [V38](V38/manifest.json) | 2026-11-24 05:11 | `version/V38` | 1 | Raises wins by three or more goals by 25% inside each total-goal group. |
| [V39](V39/manifest.json) | 2026-11-24 05:30 | `version/V39` | 0 | V8, V38 and independent Poisson marginals from the same grid. |
| [V40](V40/manifest.json) | 2026-11-24 05:46 | `version/V40` | 1 | Five fixed variants: V8, conditional margin, Poisson, xG only, Poisson plus xG. |
| [V41](V41/manifest.json) | 2026-11-24 06:20 | `version/V41` | 2 | Grouped ensemble (V8 40%, anchor 20%, four 10% shapes) with paired xG or market updates only when both legs qualify. |
| [V42](V42/manifest.json) | 2026-11-25 01:56 | `version/V42` | 15 | Shape and timing tests around V41 (low, high, wide margin, upset, blend) at ordinary and late cutoffs. |
| [V43](V43/manifest.json) | 2026-11-27 03:27 | `version/V43` | 4 | 90% V41 control plus 2.5% per V42 change; AI and line-ups zero weight. |
| [V44](V44/manifest.json) | 2026-11-27 12:22 | `version/V44` | 20 | V8, score-driven opponent ratings and a 25% ratings blend; offline pooling, shrinkage, joint tilts, tempo and rest studies. |
| [V45](V45/manifest.json) | 2026-11-28 09:33 | `version/V45` | 48 | V43 coverage times the weaker leg's evidence score; at least 55/100 per leg and 4% modeled coverage. |
| [V46](V46/manifest.json) (inferred) | 2026-11-29 13:13 | `version/V46` | 0 | Archived grid against Poisson, Gamma mixtures and a shared match pace. |
| [V47](V47/manifest.json) | 2026-12-04 22:36 | `version/V47` | 58 | Pro Five: power-method de-margined correct-score prices, median across books, sharpening, draw lift; five largest joint probabilities. |
| [V47.2](V47.2/manifest.json) | 2026-12-04 23:29 | `version/V47.2` | 0 | Price sharpening 1.1 and worldwide market-only fixtures. |
| [V47.3](V47.3/manifest.json) | 2026-12-05 00:43 | `version/V47.3` | 0 | Lock moved from 35 to 20 minutes before kickoff, strong-day labels, postponement and void handling. |
| [V47.4](V47.4/manifest.json) | 2026-12-05 02:23 | `version/V47.4` | 0 | Lock moved from 35 to 20 minutes before kickoff, strong-day labels, postponement and void handling. |
| [V47.6](V47.6/manifest.json) | 2026-12-05 21:25 | `version/V47.6` | 0 | Larger league pool; later exact-score rules (no draw boost, sharpening threshold, 25% multi-market Poisson). Each record stores its own settings. |
| [V48](V48/manifest.json) | 2026-12-07 04:33 | `version/V48` | 7 | Daily pair with maximum five-line coverage and at least three books per leg; Bet 1 five lines, Bet 2 the same five plus five more. |
| [V49](V49/manifest.json) | 2026-12-08 02:12 | `version/V49` | 10 | Dixon-Coles challenger: four books, skips legs led by 2-0 / 0-2, 50% incoming grid with 50% fitted Dixon-Coles, pairs ranked by ten-line coverage. |
| [V50](V50/manifest.json) | 2026-12-08 22:15 | `version/V50` | 4 | Big-game, strong-team (favourite >= 60% each leg) and Champions League Pro selectors under V49 rules. |
| [V51](V51/manifest.json) | 2026-12-11 05:07 | `version/V51` | 0 | Full-evidence model: V49-smoothed probabilities pooled with history, head-to-head, xG, outside forecasts, injuries and line-ups using fitted weights. |
| [V51-v2](V51-v2/manifest.json) | 2026-12-11 06:11 | `version/V51-v2` | 0 | Adds venue-specific form, longer meeting history and a draw correction. |
| [V51-v3](V51-v3/manifest.json) | 2026-12-11 06:28 | `version/V51-v3` | 0 | Adds form, Elo, missing players, rest and congestion, temperature, minimum evidence, worldwide picks and miss analysis; website switches to V51 on 12 Dec. |
| [V51-v4](V51-v4/manifest.json) | 2026-12-11 23:18 | `version/V51-v4` | 0 | One shared cutoff for both legs (normally 60 minutes before the first kickoff), late evidence excluded, missed locks recorded; model maths unchanged. |
| [V51-v5](V51-v5/manifest.json) | 2026-12-12 05:49 | `version/V51-v5` | 0 | Audited reference: `main` at `3991f8e` running `v51-full-evidence-v3`. The branch `v51-full-evidence` holds the older v1 and was not used. This work is on branch `v51-accuracy-fixes`, cut from `main` at `e3446a3eb`. Nothing here is deployed: the live loop and the website keep running v3 from `main` until the owner merges. |
| [V51-v6](V51-v6/manifest.json) | 2026-12-12 10:01 | `version/V51-v6` | 48 | Audited reference: `main` at `3991f8e` running `v51-full-evidence-v3`. The branch `v51-full-evidence` holds the older v1 and was not used. This work is on branch `v51-accuracy-fixes`, cut from `main` at `e3446a3eb`. Nothing here is deployed: the live loop and the website keep running v3 from `main` until the owner merges. |
| [V52](V52/manifest.json) | 2026-12-12 22:01 | `version/V52` | 88 | V51's evidence grid pooled with a Dixon-Coles grid (weight fitted on earlier settled days, used only when it lowered unseen days' log loss), low/high-goal engines, five most likely joint lines with arms A-G frozen beside them, early elimination; website from 13-14 Dec 2026 (owner's decision; not research-approved). |
| [V52.1](V52.1/manifest.json) | 2026-12-12 23:38 | `version/V52.1` | 3 | Research only: hierarchical Bayesian, Kalman state-space, venue-split, change-point, conditional low/high-goal calibration, player impact, line-up scenarios and stacking, each tested alone against V52 on unseen days; none passed the activation rule (13 Dec 2026). |
| [V52.2](V52.2/manifest.json) | 2026-12-14 02:20 | `version/V52.2` | 1 | The 12 December 2026 UTC V52 report used 2,743 settled priced games and 2,207 test games across only 16 Sydney days. The original V52 layer improved the average real-score log loss slightly, but did not demonstrate an improvement in the actual once-daily five-double hit rate. The all-pair calculation uses overlapping pairs, not independent daily trials. |
| [V52.3](V52.3/manifest.json) | 2026-12-14 02:20 | `version/V52.3` | 0 | Research only. Stacked on PR #350 because V52.2 is not merged. Do not merge or enable production. API-Football remains primary, GOAL remains fallback, and no new request or subscription is made. No official files are changed. |
| [V52.4](V52.4/manifest.json) | 2026-12-14 02:20 | `version/V52.4` | 1 | V52.4 fixes the research stack's dependency and replay defects, verifies retained football evidence, and runs the existing V52.3 opponent-strength challenger on real, locally receipted results. It remains a development study. The production website and forecast model retain their existing behavior. No prospective accuracy gain is established. |
| [V52.5](V52.5/manifest.json) | 2026-12-14 10:57 | `version/V52.5` | 3 | Merge pull request #367 from ZicZac-hub/fix/v525-score-neutral-candidates-20261214 |
| [V52.6](V52.6/manifest.json) | 2026-12-14 11:43 | `version/V52.6` | 0 | Stage V52.5 activation atomically and audit V52.6 frozen cohorts (#369) |
| [V52.7](V52.7/manifest.json) | 2026-12-15 00:21 | `version/V52.7` | 4 | V52.7 qualification monitoring and prospective controls for #371 (#372) |
| [V53](V53/manifest.json) | 2026-12-18 13:16 | `version/V53` | 9 | 18 December 2026. The production engine is still V52. V53 repairs what feeds it, what trains it and what explains its results. It adds no new score model, because none of those tested was better (`data/v47_pro_five/v53/REPORT.md`). |
| [V54](V54/manifest.json) | 2026-12-19 02:36 | `version/V54` | 9 | 19 December 2026 (Sydney). Live by the owner's decision for picks locking from the deployment on, first official double 20 December. Nothing locked earlier changes: each lock keeps the layer that was in force at its cutoff, and all six official locks of 14 to 19 December still replay exactly. |
| [V55](V55/manifest.json) | 2026-12-20 02:00 | `version/V55` | 2 | 20 December 2026. No score model, lock, pair rule or weight changes. The official decision time stays 60 minutes before the first kickoff, and every frozen record is untouched. Not deployed: this is a branch for review. |
| [V56](V56/manifest.json) | 2026-12-21 01:16 | `version/V56` | 19 | V56 • Run prospective Double 5 research with all six workers and publish study progress (#404) |
| [V57](V57/manifest.json) | 2026-12-21 09:44 | `version/V57` | 13 | From Tue 22 Dec 2026 (Sydney) the website's daily exact five is V57's decision. A day without a qualifying big-league pair has no official pick (no fallback, owner 21 Dec 2026). |
| [V59](V59/manifest.json) | 2026-12-22 11:11 | `version/V59` | 22 | Built on the V58 audit branch (`research/v58-exact-five-audit`), which is included unchanged. V57 stays the official method on every day without a named pair. No frozen record was changed. |
| [V58](V58/manifest.json) | 2026-12-22 11:30 | `version/V58` | 2 | V57 retains the official big-league pick. The audit now follows website_routing for doubles, checks V57 decisions against their registration and grades regulation scores from raw results. On snapshot b19e75d5 the rebuilt site and corrected audit both show 0/14 five-line hits and 1/14 ten-line hits. V52 is a challenger after 21 December 2026. |
| [V60](V60/manifest.json) | 2026-12-22 12:17 | `version/V60` | 1 | Merge pull request #422 from ZicZac-hub/upgrade/v60-watch |
| [V61](V61/manifest.json) (inferred) | 2026-12-22 20:47 | `version/V61` | 9 | The owner named Mansfield Town v Leyton Orient and Inter v Lazio at 20:31 Sydney the evening before. The day got no official pick. |
| [V62](V62/manifest.json) | 2026-12-23 00:02 | `version/V62` | 5 | 23 December 2026. V58 stays the prediction engine and V61's midnight timing for owner-named pairs is unchanged. No frozen record, result or registration was edited. No score method was promoted. |
| [V63](V63/manifest.json) | 2026-12-23 03:16 | `version/V63` | 9 | Official engine for Sydney days from 24 December 2026. Registered by the live worker on 23 December 2026 at 03:18:19 UTC (`data/zz_agents/exact_five_big/v63_registration.json`). Earlier days keep their own engine and records. |
| [V64](V64/manifest.json) | 2026-12-27 01:04 | `version/V64` | 10 | V64 predicts one thing: the exact five double of the two matches the owner names by hand as the unofficial pair (`v59_owner_pair.EXTRAS`). It never chooses a match. A day without such a pair has no V64 pick. V63 stays the official and primary engine, and none of its code, weights, folders, locks or provider requests are changed. |
| [V65](V65/manifest.json) | 2026-12-28 02:17 | `version/V65` | 14 | V65 decides the official five and the separately labelled unofficial five for every Sydney day from 29 December 2026 that no engine had decided before. The owner ordered this release on 28 December 2026. Better accuracy than V63 is not proven. Its performance is under evaluation, and the page says so. |
| [V66](V66/manifest.json) | 2026-12-28 13:46 | `version/V66` | 7 | V65 remains the official engine. No promotion is automatic. New forecasts are exploratory until prospective calibration, coverage, selection stability and an independent audit support a change approved by the owner. |
| [V67](V67/manifest.json) | 2026-12-29 01:53 | `version/V67` | 12 | V67 makes one test pick a day: two matches, five exact-score lines. V65 stays the official engine. V67 reads no pick, forecast or shortlist of another engine and writes only below `data/v67`. |
| [V68](V68/manifest.json) | 2026-12-30 16:40 | `version/V68` | 20 | Status words: live (runs on GitHub or the site today), research (runs, no say in a pick), stopped (kept, not running). |
| [V69](V69/manifest.json) | 2027-01-01 07:49 | `version/V69` | 4 | V69 makes at most one test card for each Sydney day: two matches, four different teams, five exact-score lines. V65 stays the official engine. V69 writes only below `data/v69`. It sends no request to a provider, an AI service or Telegram and has no key for one, so it cannot spend anything. |
| [V70](V70/manifest.json) | 2027-01-02 06:07 | `version/V70` | 3 | V70 turns Bet365's match-result and over/under 2.5 prices into exact scores and makes at most one test card for each Sydney day: two matches, four different teams, five exact-score lines. V65 stays the official engine, and V69 goes on unchanged. V70 writes only below `data/v70`. It sends no request to a provider, an AI service or Telegram and has no key for one, so it cannot spend anything. |

## Not found

These numbers have no code, notes or commits. They are gaps in the numbering or lost, and are recorded as missing.

* **V47.1**: No commit, file or note uses this number. V47 is followed by V47.2.
* **V47.5**: No commit, file or note describes it. V47.4 is followed by V47.6. method_registry.py says the same.

## Labels that are not versions

* **v2.2**: A deployment marker shown on the page on 16 Nov 2026.
* **v2.4**: The version of a benchmark data adapter on 16 Nov 2026.
* **Matchday Studio 2.0**: A name for the page design.
