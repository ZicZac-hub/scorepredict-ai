# V47 Pro Five Doubles (live, bookmaker-calibrated)

**5 December 2026 (Sydney).** V47 is now the recommended five exact-score
double. Open **💎 Pro Five Doubles** in Matchday Studio. The scheduled workflow
`v47-pro-five.yml` runs every ten minutes. It prices the forecast fixtures,
refreshes the chosen pair's prices after lineups, freezes one write-once set
per Sydney day 35 minutes before kickoff, and grades it against verified
regulation-time finals.

## What was missing and what changed

| Gap found | Evidence | V47 change |
| --- | --- | --- |
| Bookmaker correct-score prices were saved but never used as probabilities | Prices for about 1,400 fixtures, but `fair_probability: None` everywhere | Margin removed with the power method; median across bookmakers; 85% market + 15% V8 |
| Too few draws / 1-1 | V8 averaged 23.3% draws; 26.8% happened (231 matches). Live Dixon–Coles correction is off (`rho=0`) | Draw lift ×1.2 on V8 and ×1.1 on market before blending |
| Market data stopped matching forecast fixtures | V24 status on 4 Dec: `v8_with_catalog: 0` of 247 | V47 requests `/odds` by league and date for the fixtures it forecasts, plus a per-fixture refresh of the chosen pair |
| Lineups were never used | 0 confirmed lineups in evaluated snapshots; V45 froze 2 h before kickoff | Refresh 30–62 min before kickoff (after lineups are normally out) and freeze at 35 min, so prices include team news |
| Pair ranking used an unvalidated evidence multiplier | V45 ranking = coverage × quality/100 | Rank purely by calibrated five-cell coverage; both legs must have real prices |
| Cohere reviews failed with a ValueError | v2 Chat expects `json_schema`, code sent `schema` | Fixed field name (AI opinions still carry zero numerical weight) |

## Measured on settled matches (`python v47_backtest.py`)

231 independently verified fixtures (19 Nov – 5 Dec), using the newest V8-family
forecast and only the prices that existed 35 minutes before kickoff. The
settings were chosen on the first half of the Sydney dates. The second half
(129 fixtures) is the hold-out.

| | V8 (old) | Bookmakers only | **V47** |
| --- | --- | --- | --- |
| Hold-out score log loss (lower is better) | 2.984 | 2.927 | **2.926** |
| Hold-out top-5 single-score hit | 45.7% | 55.8% | 53.5% |
| Five-double win rate, every same-day pair (all) | 5.8% | 7.4% | **7.2%** |
| Five-double win rate, hold-out pairs | 5.3% | 7.5% | **7.4%** |

Pairs share matches, so the pair win rates are averages, not independent
trials. With only 15 decision days, the best-pair-per-day record (V47 1/15)
cannot rank the methods.

## Honest limits

* Five exact-score combinations on two matches can realistically win about
  **6–8%** of the time, or roughly 1 day in 13–16. Even bookmakers rarely
  give one scoreline more than 11–14%. Reaching 70% would need about 140–220
  combinations per pair.
* V47 improves the probability quality and the expected hit rate. It does not
  guarantee wins. The live record on the page counts only sets frozen before
  kickoff.
* Odds requests are capped at `V47_DAILY_ODDS_REQUESTS` (default 30 per UTC
  day). Disable everything with the repository variable `V47_ENABLED=false`.
* Claude/Grok 400 and OpenAI 429 errors in the AI panel come from the
  configured model IDs and account quota in repository settings, not from this
  code.

## V47.2 update (5 December 2026, later the same day)

### Research (266 priced, settled fixtures; tuned on the first half of dates, judged on the second)

| Idea tested | Hold-out result | Decision |
| --- | --- | --- |
| Shin or proportional margin removal instead of power | Shin same as power (2.923 vs 2.926); proportional worse (2.944) | Keep power |
| Mean of bookmakers instead of median | Worse (2.952) | Keep median |
| Betfair/Pinnacle only ("sharp" books) | Worse (2.962 vs 2.933) | Not used |
| Dixon–Coles grid fitted to 1X2 + over/under + BTTS prices | 2.933, not better than correct-score prices; blending did not help | Not used |
| Extra 1-1 boost (1-1 happened 14.7% vs 11.0% priced) | Better log loss but fewer simulated five-double wins on the hold-out | Not used (likely sample noise) |
| **Sharpen correct-score prices (p^1.1)** | Hold-out log loss 2.920 → **2.911**, pair wins 7.56% → **7.62%**, tuning half unchanged | **Adopted** |
| **Pick from more leagues** | Best pair's estimated coverage: 7.6% (14 modelled leagues) → **10.3%** (any league with ≥3 bookmakers) | **Adopted, validating live** |

Coverage is a reliable selection signal. Among all same-day pairs, the top two
coverage quintiles won **9.7% and 9.1%**, against 5.0%, 4.7% and 6.5% for the
lower three. The prices were slightly under-confident at the top, which is
why sharpening helps.

### Changes

* **Sharper market probabilities** (`MARKET_SHARPEN = 1.1`). Updated backtest:
  hold-out log loss V8 2.982 → V47.2 **2.917** (131 fixtures). Simulated
  five-double win rate 5.4% → **7.5%** on the hold-out and 5.9% → **7.3%**
  overall (233 fixtures, 19 Nov – 5 Dec).
* **Worldwide pool** (`v47_worldwide.py`). Daily fixture lists give names and
  team IDs. Leagues are ranked by how concentrated their correct-score prices
  have been (64 leagues profiled), and the most predictable 12 are priced
  each run. A market-only leg needs at least 3 complete bookmaker lists.
  Turn it off with repository variable `V47_WORLDWIDE=false`.
* **Own result settlement and research back-fill**. Finals for frozen
  worldwide legs, plus archived priced fixtures, come from `/fixtures?ids`
  (20 per request, identity-checked, 90-minute score). These results let the
  worldwide pool be validated on real finals (`worldwide_validation` in
  `backtest.json`).
* **Reliable live timing**. GitHub ran this repository's 10-minute schedules
  only a few times a day (for example, 2 scheduled pre-match collections in
  24 hours), which would miss the 35-minute freeze window. The V47 job now
  loops every 4 minutes for about 5 hours, then re-dispatches itself. Cron and
  collector completions only restart a broken chain.
* Default odds budget raised to **80 requests per UTC day**
  (`V47_DAILY_ODDS_REQUESTS`). Live work comes first; research back-fill
  keeps a 30-request reserve.

Note: some picks may now come from leagues your bookmaker does not offer.

## Sportmonks side-by-side test (5 December 2026)

`v47_sportmonks_shadow.py` compares V47 with Sportmonks challengers on the
same fixtures. It only uses Sportmonks data archived before the V47 decision
time (kickoff − 35 min):

| Challenger | Source |
| --- | --- |
| V47 + 10% / 20% Sportmonks xG | Poisson grid from archived Sportmonks historical xG (existing xG collector, no new requests) |
| V47 + 15% Sportmonks Predictions | Predictions add-on correct-score probabilities, once `SPORTMONKS_PREDICTIONS_ENABLED=true` |
| Sportmonks Predictions only | Same add-on |

Every official V47 set also stores the challengers' own five picks for the
same pair, graded alongside V47. **Switch-on rule:** at least 150 settled
matches, a paired log-loss improvement whose 95% bootstrap lower bound is
above zero, and a five-double pair hit rate at least equal to V47's. Only then
does V47 use the winning blend, automatically. It is reported in
`data/v47_pro_five/sportmonks_shadow/status.json` and on the Pro Five Doubles
page.

First report: 16 settled matches. V47 log loss 2.507; with 10% xG 2.518;
with 20% xG 2.529. Both are worse so far, so V47 stays unchanged and the test
keeps collecting evidence.

## V47.3 update (5 December 2026)

* **Strong days.** Each set records `strong_day` when its estimated chance is
  at least `V47_MIN_COVERAGE` (default 10%). The page shows 💪 STRONG or
  ⚠️ WEAK, and the record splits strong days from all days. Every day is
  still frozen and graded, so the comparison stays honest. In the backtest
  (all leagues, best pair per day, 16 days), 8 days were strong and both
  wins came on strong days (2/8, against 0/8 on weak days). The sample is
  tiny, so the threshold will be reviewed as results arrive.
* **Later lock.** Sets now lock **20 minutes** before the first kickoff
  (was 35). The chosen pair is re-priced after lineups (about 60 minutes
  out) and again 20–40 minutes out, because prices closest to kickoff are
  normally the most accurate. If a GitHub delay misses the window, the next
  best pair with a later kickoff is used.
* **More leagues priced.** 20 leagues per run (was 12) and a default budget
  of **150 API-Football requests per UTC day** (`V47_DAILY_ODDS_REQUESTS`).
* **Five exact-score doubles stay the only format.**
* **Old research workflows paused** (see below) so GitHub schedules and API
  quota go to the live pipeline.

### Paused research workflows (5 December 2026)

These were disabled in GitHub Actions and are not deleted. Re-enable any of them
from the repository's **Actions** tab → workflow → **Enable workflow**:
`continuous-five-double-bot`, `v42-research-watchdog`, `v44-fresh-history-research`,
`v44-joint-pair-transfer`, `v44-recovery-verification`, `v45-calibration-audit`,
`v45-common-pair-comparison`, `v45-common-pair-weight-audit`,
`v45-independent-leg-trial`, `v45-v13-selection-trial`, `v45-market-automation`,
`v46-shared-match-pace`, `verified-xg-evidence`.

Still running: pre-match evidence collection (V8 forecasts, Sportmonks xG),
stale-collection recovery, result verification and back-fill, V45 daily
selection, V45 data intelligence, evidence index, collection-health
diagnosis, Sportmonks xG shadow, Streamlit smoke check, tests, and V47.

## V47.4 fixes (5 December 2026, afternoon)

Repository audit after the first live day:

* **Bug: the daily budget was drained in under two hours.** On 5 Dec UTC,
  150 of 150 requests had gone by 01:44 UTC, yet only 17 queries had
  returned prices. League/date queries that came back without
  correct-score prices (and finals not yet available) were not remembered,
  so the loop re-asked them every 4 minutes. Every request target is now
  remembered (`attempts.json`): empty odds answers wait 8 hours, finals are
  retried hourly, and research finals are tried at most 3 times, 24 hours
  apart.
* **Bug: no budget was left for the post-lineup re-price and the finals.**
  Live work now has its own bucket, `V47_LIVE_REQUESTS` (default 24 per UTC
  day), which early pricing and research can never use.
* **Bug: postponed or cancelled matches would leave a set pending forever.**
  Legs reported as PST/CANC/ABD/AWD/WO are recorded under `void/`. The set is
  shown as ↩️ Void and is not counted as a win or a miss.
* **Improvement: the two best pairs are re-priced after lineups**, not only
  the best one. If prices move and the runner-up overtakes, it is locked on
  fresh prices too.
* Checked and fine: correct-score parsing accepts only 90-minute markets (no
  first-half scores), quotes must predate the decision and match the
  kickoff, the V24 collector now matches 49 of 257 forecasts (was 0), the
  page's live calculation takes about 2.4 s, and no workflow has failed since
  the changes.

## V47-R Result Five Double (6 December 2026)

**Can five exact-score doubles reach 70%? No.** Even with perfect knowledge
of each team's scoring rate (Poisson goals), the best five exact-score
combinations on two matches win about 9.2% when both games expect 2.0 goals,
19.9% at 1.5 goals and 30.8% at 1.2 goals. Real matches almost never go below
about 2 expected goals. On 709 settled, priced fixtures (24,725 same-day
pairs), five exact-score doubles won 6.1%. Reaching 70% on the best daily pair
would need 53–93 exact-score combinations.

**What does reach 70% with five doubles on two matches:**

| Five doubles on… | Won (24,725 pairs) |
| --- | --- |
| Exact score | 6.1% |
| Result + over/under 2.5 | 43.0% |
| Total goals 0/1/2/3/4+ | 45.6% |
| **Home/draw/away result** | **78.8%** (77.2% estimated) |

Picking the pair with the highest estimated chance won **15 of 16 days
(94%; 95% interval 72–99%)**. The top tenth of pairs won 89.4% against 92.8%
estimated, so the very highest estimates run a little high.

`v47_result_five.py` adds this as a separate live set (`result_sets/`). It
uses the same inputs, post-lineup re-pricing (its pair is re-priced too), the
20-minute lock, write-once records, 90-minute grading and void handling. The
exact-score V47 set is unchanged. Both are shown on the Pro Five Doubles page
with separate records.

## Pick of the day (6 December 2026)

Goal set by the owner: one set a day, at most 2 losses a week. Only the
Result Five Double can meet that.

* **Research (709 settled fixtures):** result probabilities derived from the
  correct-score prices matched or beat the bookmakers' own 1X2 prices
  (log loss 0.9635 vs 0.9652; a 50/50 blend gave 0.9638), and requiring 5 or
  8 bookmakers per match did not improve the daily pick. The method is
  unchanged.
* **Headline:** the Result Five Double is now shown first, as ⭐ Pick of the
  day, on Home and on the Pro page. The exact-score set stays as a bonus pick.
* **Play rule:** a set is marked ✅ PLAY when its estimated chance is at
  least `V47R_MIN_COVERAGE` (default 88%), otherwise ⏸️ SKIP. Every day is
  still frozen and graded, and the record counts played days separately.
* **Weekly tracker:** wins and losses per ISO week, checked against the
  2-loss limit.
* **Math:** at a true 89% daily win rate, P(≤2 losses in 7 days) ≈ 97%. At
  85% it is about 93%. So roughly 3–7 weeks in 100 will break the limit.
  That cannot be pushed to zero.

## Post-mortem and V47.6 (6 December 2026)

**Sunday's exact-score miss** (Zenit 1-1 Baltika, CSKA Sofia 1-0
Septemvri): the actual pair ranked **17th** of all score pairs in V47's grid
(1.18%). The top 5 covered 10.9%, the top 10 18.7% and the top 20 31.2%. The
prices were not wrong: CSKA 1-0 was the 3rd most likely score (9.9%) and Zenit
1-1 the 3rd (11.8%). This was normal variance; about 89 of 100 sets like it
miss.

**Is V47 biased anywhere?** On 737 settled matches with at least 3
bookmakers, predicted and actual frequencies agree closely: 1-0 8.3% vs
8.5%, 0-0 6.3% vs 6.1%, 1-1 12.3% vs 11.4%, 2-0 6.6% vs 6.4%, 2-1 8.2% vs
8.0%. Favourites' winning margins match too (strong favourites win by one
21.7% predicted vs 21.9% actual). There is no narrow-win bias to fix.

**New methods tested** (fitted on the first half of dates, judged on the
second, 558 hold-out matches):

| Method | Hold-out log loss | Hold-out pair wins |
| --- | --- | --- |
| Current V47 | 2.9356 | 6.12% |
| Per-scoreline recalibration | 2.9379–2.9499 (worse) | 5.78–5.99% |
| Draw lift by favourite strength | 2.9354–2.9367 | 5.91–6.07% |
| Sharpening by favourite strength | 2.9361–2.9380 | 6.11–6.14% |
| Poisson smoothing of market grid | 2.9340–2.9346 | 6.14–6.15% |

None beat the current method by more than noise, so the probabilities are
unchanged. Changing a well-calibrated model on noise would make it worse
live.

**What does help: more matches to choose from.** Better pairs come from a
bigger pool (best-pair coverage 7.6% with 14 leagues vs 10.3% worldwide, and
top-coverage pairs win more often). V47.6 therefore:

* prices up to 30 predictable leagues per run (was 20);
* profiles leagues with at least 5 priced matches (90 leagues, was 66);
* uses up to 600 early requests and 60 live requests per UTC day (was
  150 + 24). On API-Football's paid plans (7,500+ per day) this is a small
  share. Lower it with `V47_DAILY_ODDS_REQUESTS` / `V47_LIVE_REQUESTS` if
  needed.

## One pair a day + second research round (6 December 2026, morning)

**Bug hunt:** the live loop logs show no failed cycles, all sets and results
pass their integrity checks, the request ledger stays within budget
(236/600 early, 20/60 live) and the finals arrive automatically. No defects
were found.

**New methods tested (1,207 settled matches, first half to tune, second to
judge):**

| Idea | Hold-out result | Decision |
| --- | --- | --- |
| Weight bookmakers by track record | 2.9275 vs 2.9277 (noise) | Not used |
| Drop the worst bookmaker | 2.9273 vs 2.9277 (noise) | Not used |
| Mean instead of median | 2.9462 (worse) | Not used |
| Only quotes ≤ 12 h old | identical | Not used |
| Fresher prices on the *same* matches (12 h → 20 min before kickoff, 17 matches) | 2.9300 → 2.9292 | Already done by the post-lineup re-price; no extra refresh needed |
| Result-probability temperature | best fit t = 1.00 (already calibrated) | Not needed |

The median of bookmakers beats every single bookmaker (best single book
2.968; the median on the same matches 2.958). 1xBet alone is the weakest
(3.249), but the median neutralises it.

**The daily result pair, measured on 1,207 matches:** the best pair each
day won **17 of 17 days**. The top 10 pairs each day won **96.3%**. The top 1%
of all pairs won **98.8%** (97.0% estimated) and the top 10% won 90.2% (92.3%
estimated).

**Change: one pair a day.** The page now shows one daily pair, the pair
with the highest chance, with its five result picks. The exact-score five for
that same pair is shown as an optional extra and graded too
(`exact_on_pair`). The separate exact-score-optimised pair is still recorded
for research, inside a collapsed section.

## Exact-score research round 3 (6 December 2026)

Data: 1,210 settled matches with at least 3 bookmakers, giving 56,934
same-day pairs.

* **Where V47 picks (low-scoring, concentrated games):** in matches
  expecting under 2.3 goals (n = 57), 0-0 and 1-0 came in more often than
  priced and 1-1 less, but the sample is small (±4%). Overall predicted mean
  goals were 2.917 against 2.890 actual (SE 0.050), so there is no
  goals bias.
* **Tested on a 606-match hold-out:** a goals tilt (−3% per goal) gave
  2.9300 vs 2.9303, and sharpening the most concentrated games fitted to
  "no change". Neither is a real gain, so the probabilities are unchanged.
* **The estimate tells you when to play.** Pairs estimated 10–11% won 7.5%
  (703 pairs), while pairs estimated **11% or more won 14.8%** (318 pairs;
  13%+ won 18.4%). The exact-score 💪 STRONG threshold is now **11%** (was
  10%). Below that, the page says ⚠️ WEAK, consider skipping.

## Exact-score bug audit (6 December 2026, afternoon)

Checked on 1,375 settled matches (802,774 correct-score quotes):

| Check | Finding | Effect on accuracy |
| --- | --- | --- |
| Quotes matched to the wrong kickoff | 0 of 802,774 | none |
| Duplicate or renamed bookmakers | none (9 distinct books) | none |
| Bookmaker list mixing two capture times | 112 of 9,650 lists (1.2%) kept an old price for a score the bookmaker later withdrew | log loss 2.9439 → 2.9438. **Fixed anyway** (newest capture only) |
| Stale bookmaker updates (> 24 h old) | median update age 16 h, 99th percentile 30 h | excluding them: no change |
| Short bookmaker lists inflating common scores | requiring 20 scores: 2.9595 vs 2.9594; 30 scores: 2.9726 (worse, fewer books) | none |
| V8 blend in modelled leagues | with V8 2.9576 vs market only 2.9591 (276 matches) | V8 helps slightly; keep |
| Top-score calibration in very concentrated games | 16%+ predicted 16.8%, happened 16.7% (60 matches) | calibrated |

Conclusion: there is no accuracy bug. Exact-score misses are the normal
~85–90% miss rate of five exact-score combinations.

## Previous-games archive (6 December 2026, evening)

**What it does.** API-Football keeps pre-match odds for about seven days
after a match. Every live-loop run now also sweeps whole past dates
(`/odds?date=`, exact-score market only, ten games per page, oldest date
first) and fetches their finals with one `/fixtures?date=` request per date.
This collects every game that had correct-score prices worldwide, not only
the ~30 leagues V47 prices ahead of kickoff.

**Rules that keep it honest.**

- Research only: stored in `data/v47_pro_five/archive/`, never read by the
  frozen picks.
- A bookmaker's list counts only if the bookmaker last updated it at least
  20 minutes before kickoff, the same moment the live sets lock. Lists
  without a bookmaker timestamp are not stored.
- Own cap: 250 requests per UTC day, 25 per run, and it never runs when fewer
  than 150 of the day's requests are left for pricing upcoming games.
  `V47_ARCHIVE=false` switches it off.

**What it measures** (`archive_validation` in `backtest.json`, refreshed
every 6 hours): the one best exact-score pair of each day, coverage buckets
(predicted vs real), how the best pair's chance changes with pool size, and
the Result Five Double on the same games.

**Starting point (1,375 settled games, 18 days, before the archive):**

| Check | Result |
| --- | --- |
| Best exact-score pair per day | won 2 of 18 days (11%); prices said 12.3% |
| Pairs with coverage ≥ 11% | 49 of 443 won (11.1%); predicted 12.0% |
| Pairs with coverage ≥ 13% | 7 of 64 won (10.9%); predicted 13.7% |
| Best pair's coverage with 25 / 50 / 100 games a day | 11.1% / 11.7% / 11.4% |
| Bookmaker count (3–4 / 5–6 / 7+ books) | no significant difference in top-score accuracy |
| Best Result Five Double pair per day | won 18 of 18 days |

A bigger daily pool does not raise the best exact pair's chance much: the
single most likely score of any game tops out around 18–20%, so five
exact-score combinations on two games stay near 10–16%. The archive is for
measuring that precisely and testing selection rules on thousands of games,
not a route to 70%.

## Exact-score accuracy update (6 December 2026, night)

The archive more than doubled the sample in its first hour (2,207 settled
games, 19 Nov – 6 Dec). On it, two exact-score weaknesses showed up that the
smaller sample had hidden:

1. **Cups, friendlies, youth/reserve and women's games** score badly: log
   loss 3.17 vs 2.95 for league games, and their most likely score was
   rated 12–13% but came in 8–11%. Because they looked concentrated, they
   could win the daily ranking. **Exact-score pairs now come from senior
   league games only.** The Result Five Double keeps them (its best pair
   still won 11 of 12 days on those games).
2. **The market draw lift (×1.1) was tuned on early data with 27.9% draws.**
   Over 1,889 league games draws were 25.0%; the lift predicted 26.7%,
   without it 24.6%. Pairs ranked without it won more often in both halves
   (top 100 pairs a day: 9.3% vs 8.8% and 10.6% vs 9.2%). **Exact scores now
   use no market draw lift**; the Result Five Double keeps it, because there
   it matched reality (76.2% predicted vs 76.1%).

Also tested and **not** adopted: fresher prices closer to kickoff (378 games
with both: 2.882 vs 2.869 for the earlier prices, no gain), sharpening 0.9 /
1.0 / 1.2, draw lift 1.2.

| Exact-score check (2,207 games) | Before | After |
| --- | --- | --- |
| Log loss (lower is better) | 2.9864 | 2.9488 |
| Top 100 pairs per day, real win rate | 8.7% | 9.6% |
| Top 10 pairs per day, real win rate | 12.2% | 12.2% |
| Best pair per day | 2 of 18 | 2 of 18 |
| Result Five Double best pair per day | 18 of 18 | 18 of 18 |

Prices still overrate the very top pairs a little (top 100 a day: 10.7%
predicted, 9.6% real), so the page now shows the measured rate next to the
model's.

## Concentration rule and market collection (6 December 2026, late)

**Finding.** On 1,846 league games, the games V47 rated most predictable were
overconfident: when the top score was rated 16%+, the five most likely
scores were predicted to cover 64.1% but covered 53.3%. Those games win the
daily ranking, so the pick leaned on overrated legs.

**Rule.** Exact scores skip the ×1.1 sharpening for games whose most likely
score is already priced at 13% or more.

| Top pairs per day (real win rate) | Without rule | With rule |
| --- | --- | --- |
| Top 30, first half (Nov 19 – Dec 1) | 9.7% | 11.8% |
| Top 30, second half (Dec 2 – 6) | 12.0% | 14.0% |
| Top 100, first / second half | 9.2% / 10.6% | 9.6% / 11.6% |
| Day by day (top 30) | | better 7 days, worse 3; +11 wins |

Not adopted: a 14% threshold (no gain), smooth tempering, no sharpening at
all, mean instead of median of bookmakers.

The evidence is promising, not proven (seven variants were tried on the
same games), so the rule is **on trial**: from 7 Dec 2026 the archive
validation compares the top 30 pairs a day with and without it on new games
only. After 10 days and 1,500 games, if the rule won fewer times, the
backtest writes `exact_rules.json` once and the live picks switch back.

**Market collection.** Live captures now keep the match-winner, over/under
and both-teams-to-score prices from the same API answer (no extra
requests), and archive dates from 7 Dec are swept with all markets. This is
for the next test: combining these sharper, lower-margin markets with the
correct-score prices.

## Multi-market blend (6 December 2026, night)

**Idea.** Match-winner, over/under and both-teams-to-score markets are bigger
and carry smaller margins than the correct-score market. A simple Poisson
goals model is fitted to their median fair prices (≥ 3 bookmakers each,
last updated ≥ 20 minutes before kickoff) and blended into the exact-score
probabilities geometrically.

**Test** (1,041 settled league games, 19 Nov – 6 Dec, both kinds of prices
from the market catalog):

| Variant | Log loss change (se) | First / second half | Top 10 pairs a day won | Top 30 |
| --- | --- | --- | --- | --- |
| current | — | — | 17 of 180 | 53 of 540 |
| blend 10% | −0.0026 (0.0004) | −0.0030 / −0.0010 | 20 | 55 |
| blend 20% | −0.0043 (0.0009) | −0.0051 / −0.0009 | 21 | 56 |
| blend 30% | −0.0054 (0.0013) | −0.0065 / −0.0003 | 24 | 59 |
| blend 40% | −0.0061 (0.0017) | −0.0076 / +0.0008 | 23 | 56 |
| rake to market totals (100%) | +0.0069 | worse both halves | 23 | 56 |

Raking the correct-score grid to the other markets' totals helped pairs
but hurt log loss (mixed), so it was not adopted. **Adopted: blend at 25%**
(between the two weights that improved both halves). Through the live
pipeline: log loss −0.0049 (se 0.0011), top 10 pairs a day 22 vs 17
(better on 6 days, worse on 1). The Result Five Double is unchanged.

**On trial.** From 7 Dec 2026 the archive validation compares log loss
with and without the blend on new games that have other-market prices.
After 10 days and 1,500 such games, if the blend is worse, `exact_rules.json`
gets `multi_market_off` (written once) and live picks stop blending.
