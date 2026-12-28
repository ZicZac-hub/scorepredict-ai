# V66 independent score research

V65 remains the official engine. No promotion is automatic. New forecasts are exploratory until prospective calibration, coverage, selection stability and an independent audit support a change approved by the owner.

```mermaid
flowchart TD
  D[API-Football date feeds] --> I[Identity and receipt checks]
  H[Team and league result receipts] --> I
  I --> F[Venue and opponent-adjusted rates]
  F --> G[Score grids and overflow]
  G --> J[10,000 products per disjoint pair]
  J --> P[Best five lines and daily ranking]
  P --> L[Write-once Sydney decisions]
  L --> A[Independent audit and grading]
  L --> M[Post-lock price comparison]
  A --> W[Results and accuracy]
  W --> S[PostgreSQL mirror]
  L --> S
```

### Reproduction and limitations

* The December 26 source revision e11fc2a6fcad86efc39bad79d86686eabbb985a0 reproduced V64's 178,684 distinct results. Among 318,625 copies, five failed validation. The strict reader quarantined four ambiguous fixture IDs (1603104, 1646860, 1611438 and 1611480), leaving 178,680. The later 2f03665b79 archive contains 323,272 copies, five invalid copies, 180,541 unique valid IDs and 180,540 usable matches. Counts refer to the repository. No separate database inventory is assumed.
* Run `python v66_study.py` to produce work/v66-study.json with daily, league, sample-size, confidence and period splits. Run `python v66_compare.py` for the fixed-pair study. Use Python 3.11+ and the project requirements. Summary files here are exploratory snapshots, independent of the live process.
* Archived fixture lists cover only the legacy collector's leagues. The raw historical slate is incomplete. Historical replays cannot verify unbiased worldwide selection. Production only accepts independent API-Football date responses, captured before any price filter. The existing shared team and league archive may have uneven historical coverage. No missing time is reconstructed. No partial market, language-model text, projected goal value or existing shortlist is admitted. Supplemental measured and player research is incomplete.
* Sydney midnights Dec 12–28 had usable training receipts. 1,101 eligible games, 1,073 settled matches, 17 daily pairs, two changed kickoffs void, 1 hit from 15 settled (Wilson 95% interval 1.2%–29.8%), 2.09 expected. A single match win means the modal score hit. A double requires both scores on one line. Probability estimates are uncalibrated. Selection on maximum mass may be overconfident.
* Study A uses official fixture identities only for offline evaluation. V63 won 2 of 5 against a replayed V66's 0 of 5. V64 shared just one settled pair (loss for both). The only V65 pair was pending on the study snapshot. No four-way conclusion is possible. The V66 replay is retrospective.
* Study B lets each internal arm choose its own pair, one per day. E improved log loss vs A by 0.0237 (95% whole-day bootstrap interval 0.0144–0.0328) but did not improve the double count, exact accuracy or calibration. D and BP reached the independent Poisson boundary. F lacked half-time receipts on day one. Do not compare its totals as identical cohorts. No calibrated ensemble, cross-match effect or reliability threshold has passed a prospective test. No independent multi-engine live comparison exists yet.

### Two-year replay (29 December 2026)

`python research/v66/long_replay.py data work/long_replay.json 2025-01-06` forecasts 152,788 matches on 721 Sydney days, refitted weekly on matches played before each week. Results count as known three hours after kickoff, because the archive does not say when each first became known. Full numbers are in long_replay.json. Nothing here is prospective.

| Version | Log loss | Gain on today's V66 (95%, whole days) | Exact | Daily double: hits of 721 | Promised |
| --- | --- | --- | --- | --- | --- |
| Today's V66 (A) | 2.9558 | | 12.35% | 100 (13.9%, 11.5 to 16.6) | 18.8% |
| Dixon-Coles (B) | 2.9555 | 0.0003 (0.0001 to 0.0004) | 12.33% | 96 (13.3%) | 18.8% |
| Posterior predictive (C) | 2.9528 | 0.0030 (0.0025 to 0.0035) | 12.17% | 99 (13.7%) | 19.3% |
| 365-day half-life | 2.9525 | 0.0032 (0.0026 to 0.0039) | 12.42% | 101 (14.0%) | 16.7% |
| 365-day half-life, posterior | 2.9496 | 0.0062 (0.0054 to 0.0070) | 12.28% | 97 (13.5%) | 17.3% |
| 365-day half-life, twice the shrinkage | 2.9602 | -0.0045 (-0.0055 to -0.0034) | 12.40% | 109 (15.1%, 12.7 to 17.9) | 13.8% |

* Single matches are well calibrated up to a stated 15%. Above that today's V66 is too sure: 16.7% said, 15.4% hit.
* Choosing the day's most confident pair picks out the errors, so the double promises 18.8% and hits 13.9%. A coverage shown for a pair is not its chance.
* Forgetting old matches slowly and integrating over uncertain rates both help the score forecast, with small gains that hold over whole days. A 90-day half-life is worse.
* The hit rates of the double run from 11.9% to 15.4% and the ranges of all versions overlap, so none is shown to be better.
* The most a version reached is about 15%, one day in seven. The target of 70% for a five-line exact-score double is not within reach of any method tested here.
* Next: register "365-day half-life, posterior" as a sealed challenger beside V66, and shrink the pair's stated coverage by a factor fitted only on earlier days.

### The weight of bookmaker prices (29 December 2026)

`python research/v66/market_share.py data work/market_share.json` mixes V66's midnight grid with the last accepted price lists of 3,276 finished matches, as v66_books does, for every share from 0 to 1. Full numbers are in market_share.json.

| Weight of the prices | Score log loss | Result log loss | In the five likeliest |
| --- | --- | --- | --- |
| 0% (V66 alone) | 3.0314 | 1.0364 | 45.7% |
| 50% (V66-M.1) | 2.9677 | 1.0032 | 47.2% |
| 90% (best) | 2.9546 | 0.9904 | 48.2% |
| 100% (prices alone) | 2.9553 | 0.9892 | 48.6% |

* Chosen each day from earlier days only, the share stayed between 85% and 100%. On 2,809 later matches it beat an even split by 0.0127 (0.0064 to 0.0195, whole days) and V66 alone by 0.0769 (0.0592 to 0.0979).
* It did not beat the prices alone: -0.0003 (-0.0022 to 0.0011). V66's football model adds nothing measurable to the prices yet.
* The best share is 80% to 100% in every group tried: number of bookmakers, length of team history, and age of the prices. With three to five lists it is 80%, with six to eight 95%. The study uses prices near kickoff, and a midnight lock has older ones: over six hours before kickoff the best share is 95%.
* From V66-M.2 the arm learns its share this way: the study first, then every match it has itself locked and seen settled on an earlier day. The share and what it was learned from are sealed in each record. V66-M.1 never locked a pick, so no prospective record is affected.
* The provider gives no traded volume, so liquidity cannot be measured. How many lists agree, their age and their refusal reasons are recorded with each match.

### Methods

* A fits independent Poisson goals with league-to-global and venue-specific team shrinkage. Six alternating exposure updates adjust attacking and defensive multipliers for opponent strength. Training counts are capped at six per side to bound the influence of a blowout. This does not truncate the observed labels or forecasts. Constants in SETTINGS are fixed research choices, not estimated optima.
* B fits a constrained Dixon–Coles correction using the low-score likelihood. C approximates posterior prediction by matching the first two moments of independent empirical-Bayes Gamma multipliers and integrating the resulting Gamma intensity. Intervals are approximate lognormal rate intervals conditional on offsets, not full joint posterior intervals. D estimates excess variance from residuals. BP estimates a nonnegative shared goal component. E exponentially discounts history with a 180-day half-life. F integrates over half-time scores and observed state-dependent second-half rates. This is an association, not causal evidence of tactics. No invented red cards or minute-specific effects. Exact sums replace random draws.
* Win, draw, loss and totals are computed before folding the 10+ bins. Joint ranking excludes both overflow bins and keeps the original mass. Calibration error groups modal confidence in five-point bands. Log loss and multiclass Brier score use all 121 bins. Resample full Sydney days for uncertainty, never candidate pairs.
* Review [Baio and Blangiardo](https://doi.org/10.1080/02664760802684177), [Dixon and Coles](https://doi.org/10.1111/1467-9876.00065), [Karlis and Ntzoufras](https://doi.org/10.1111/1467-9884.00366) and [Koopman and Lit](https://research.vu.nl/en/publications/a-dynamic-bivariate-poisson-model-for-analysing-and-forecasting-m/). State-space filtering, shot-level xG, conditional combinations and availability adjustments need independent, timestamped validation.

### Operation

The existing zz-agents scheduler runs V66 after official tasks. Collection shares the authorised data worker, capped at three dates per pass and 48 calls per UTC day, preserving the priority reserve and stopping discovery at 60% account use. One overdue result date may still refresh per pass within the reserve and the same 48-call cap. Unsettled dates are retried for up to 48 hours. Daily training snapshots preserve the exact numerical inputs across collector updates, as the difference from the one before and a complete copy at least every 15 snapshots. The shared result archive is gathered around matches with bookmaker prices, so V66 asks API-Football itself for the past results of up to ten teams a day that it had to leave out. That keeps prices from deciding which matches it can see. Previews more than two days ahead are rewritten once a day, or when their pair moves. The audit writes the comparison of V65, V66 and V66 + Bookmakers to scoreboard.json from sealed pre-kickoff records. Full discovery can span several passes. The scheduler checks every five minutes, subject to worker lag. The first ten minutes from Sydney midnight form the standard window. Later forecasts have their real issue time and separate status. Research windows are the first ten minutes after the 120, 60 and 30 minute thresholds before the earlier kickoff. A missed window stays missing. Previews, preferred names, late starts and timing studies stay separate.

The existing publisher protects the decisions folder. A private PostgreSQL project in Sydney copies the published records by itself, see supabase/README.md. Failed copies are repeated from the repository. No current forecast reads the database. Never edit a seal. To stop the experiment revert the code change and retain all issued records. Review after 28 standard days and 400 verified games. Require at least 60 days, 60 settled daily doubles, 1,000 games, a reproducible stable gain and owner approval before promotion.
