# V51 exact five double: score-distribution investigation (12 Dec 2026)

Branch `v51-score-research`, stacked on the v4 bug-fix branch (`v51-accuracy-fixes`, PR #328,
still unmerged). Research and shadow tracking only: **no model, weight or selection change is
deployed**. Full tables: `data/v47_pro_five/v51/SCORE_RESEARCH.md` and `score_research.json`.

Data: 2,659 settled, priced senior league games from 19 Nov to 11 Dec 2026 in 286 leagues
(215 big games), with bookmaker exact-score chances captured before kickoff and verified
90-minute scores. Every learned method is refitted each Sydney day on earlier days only.
The last 7 test days (5–11 Dec, 1,469 games) are the final segment and nothing was chosen on it.

## 1. Root causes of the low-score concentration

* **Low scores are the most likely scores.** In a typical game 1-1, 1-0, 0-0 and 0-1 each have
  10–15%, and 2-0 has about 8–9%. A joint line is the product of two legs, so the five best
  lines are built from each leg's top two or three scores. This is arithmetic, not a bias.
* **The market is not under-predicting higher scores; it slightly over-predicts some.** The
  table below covers 2,659 games. Expected is the sum of the predicted chances.
  * **2-0:** expected 190, observed 161 (z −2.2).
  * **2-1:** expected 219, observed 217.
  * **3-x:** in line with predictions, except 3-2, which came in more often (69 expected,
    90 observed, z +2.6).
  * **0 and 1 total goals:** slightly *under*-predicted (z +1.9 and +2.0).
  * **2+ goal wins** in games given 20–40% for one: observed 22% and 33% against predicted
    28% and 35%.
  * **Caution:** with 26 scorelines tested, one or two |z| near 2 are expected by chance.
* **Raising high-score chances would make the probabilities worse, not better.** A learned
  recalibration of every scoreline was tested walk-forward. Its log loss was worse by 0.005
  per game and its Bet 1 rate fell by 0.25 points.
* **Concentrated games are not overconfident.**
  * **Games with high top-5 coverage:** for games whose five best scores sum to 55–60%, the real
    score landed in the top five 62% of the time against 57% predicted.
  * **Top-ranked pairs:** the highest-coverage pair of each day hit 17% against 11% promised
    (23 days, not significant). Ranks 2–10 hit 16% against 10%.
* **Selection rules push towards low scores, by design:**
  * **The coverage ranking** picks concentrated low-scoring games because they give the
    highest five-line coverage.
  * **The V49 leg rule** drops any game whose top score is 2-0 or 0-2. Removing it did not
    help: big games won 0 against 1 with the rule; all leagues won 1 against 4.

## 2. The 12 Dec worldwide miss (USM Alger v MC Oran 2-0, Rayo Majadahonda v Huesca 2-0)

| | Leg 1 | Leg 2 |
| --- | --- | --- |
| 2-0 rank (V51) | 2nd, 13.4% | 5th, 8.3% |
| 2-0 rank (market) | 2nd, 13.4% | 6th, 8.8% |

* **Where the real pair ranked:** 2-0 & 2-0 was 22nd of all joint lines (V51) and 17th
  (market), with a joint chance of 1.11%.
* **How far it was from the bets:** the fifth line had 1.86% and the tenth 1.59%. Bet 1
  covered 10.8% and Bet 2 19.4%.
* **What caused it:** joint combination ranking with honest probabilities. Both real scores
  were in their games' top five, but their product ranked 22nd.
* **Other models would not have caught it:** Dixon–Coles ranked the pair 16th, bivariate
  Poisson 18th and negative binomial 19th.
* **What it was not:**
  * no evidence of attack under-estimation (+0.5 and +0.8 goals over expected);
  * no calibration fault: 2-0 is historically over-predicted;
  * no evidence gap that mattered: confirmed line-ups were missing, but no tested source
    has value.
* Nothing was tuned on this result. Its failure report is generated automatically, as
  for every lost pick.

## 3. Weaknesses identified

* **V51's extra sources add nothing measurable to the market.** On the 1,215 games with V51
  evidence, the pooled grid against its own market base gave −0.0018 log loss per game
  (−0.010 to +0.005) and −0.02 Bet 1 points (−0.46 to +0.45).
* **Each source on its own is clearly worse than the market**, in both log loss and Bet 1:
  * history (team-strength) model −1.4 points;
  * Elo −1.1 points;
  * home/away form −1.7 points;
  * recent form −2.3 points.
* **Source selection is unstable.** Across 21 earlier-days folds, history was chosen 14 times,
  venue 13, draw 8, form 6, rest 5, Elo 3, temperature 3. That pattern means weak signal.
* **The V49 smoothing (half market, half Dixon–Coles) has a trade-off.** It fixes the tails
  (log loss 2.935 against 3.005 for the unsmoothed grid). It slightly blunts the top five:
  expected 48.6% against 49.4% observed.
* **Unused evidence:**

| Source | Settled games with it | Finding |
| --- | --- | --- |
| xG | 21 | Stored Sportmonks xG only; API-Football match statistics were never fetched. Collector added. |
| Head-to-head | 130 | Insufficient data (big games only, few meetings). |
| Recent form | 1,515 | Tested: no value on later days. |
| Elo | 1,515 | Redundant with the market; weight 0 in the final fit. |
| Injuries | 178 | Back-filled after the matches (reconstructed); too few. |
| Player statistics | 0 | Saved live only since 11 Dec; research cannot reconstruct them. |
| Line-ups | 177 | Defect fixed in v4: back-filled line-ups were after the 60-minute cutoff. Now excluded. |
| External predictions (API-Football) | 0 | Live only since 11 Dec; percentage-unit defect fixed in v4. |
| GOAL API | 0 | Loose matching fixed in v4 (exactly one candidate). The free plan returns HTTP 403. |
| Historical scoring patterns | 1,515 | Tested as the history model: worse than the market. |

* **Not available from the configured sources:** big chances, counter-attacks, set-piece
  origin, defensive mistakes, goalkeeper quality beyond saves, and tactics. Nothing was invented
  for them.

## 4. Code changes

| File | Change |
| --- | --- |
| `v51_score_research.py` (new) | All the studies: calibration, models, selection, daily selection |
| `v51_failures.py` (new) | Write-once failure report after every lost V51 double |
| `v51_full_evidence.py` | Winning-margin block on every prediction (`margins`); attacking/defensive team profiles on frozen legs (descriptive, no weight); shadow challenger lines on the same pair; failure reports from grading |
| `v51_sources.py` | Half-time scores kept from fixture lists; match statistics collector (shots, shots on target, xG, saves); team profiles (last 5/10/20/50/100, opponent-adjusted, scored/conceded 0–4+ shares, clean sheets, home/away) |
| `v51_research.py` | Statistics back-fill (250 a run, big-game teams' last 10 games); writes score calibration and the score research every run |
| `matchday_site.py`, `matchday_web/app.js` | See below |

Website changes on the exact-double page:
* live record (won, lost, rate, pending), kept separate for five and for ten;
* the winning line's number;
* evidence completeness per game;
* "why it lost" from the failure report;
* a link to the records page, where earlier methods are compared. Method names stay off the
  main screens, as you asked.

## 5. Methods tested (walk-forward, 2,123 test games, 15 days)

| Score model | Log loss | Bet 1 pair rate | Bet 1 against the base per day (points) |
| --- | --- | --- | --- |
| V51 market base (V49 smoothed) | 2.935 | 7.32% | – |
| Unsmoothed V47 calibrated | 3.005 | 7.43% | +0.14 (+0.01 to +0.28); final 7 days +0.10 (−0.05 to +0.21) |
| Dixon–Coles | 2.932 | 7.16% | −0.10 (−0.26 to +0.03) |
| Negative binomial + Dixon–Coles | 2.932 | 7.25% | −0.12 (−0.36 to +0.10) |
| Bivariate Poisson | 2.935 | 7.08% | −0.18 (−0.46 to +0.07) |
| Scoreline recalibration | 2.939 | 6.87% | −0.25 (−0.56 to +0.08) |
| Machine-learned recalibration by expected goals | 2.940 | 6.85% | −0.36 (−0.80 to +0.03) |
| Hierarchical league goal calibration | 2.939 | 7.27% | −0.07 (−0.50 to +0.38) |

* **Bet 1 pair rate:** the share of all 211,991 same-day pairs whose real combination fell in
  their five best lines.
* **Monte Carlo** gives the same grid as the exact calculation, so it was not run separately.
* **Five-line selection, on the same 45,962 pairs:**

| Method | Hit rate | Against live top-5 per day (points) |
| --- | --- | --- |
| Live top-5 joint | 6.85% | – |
| Calibrated ranking (V47 grid) | 6.87% | −0.04 (−0.20 to +0.10) |
| Uncertainty-adjusted | 6.84% | −0.02 (−0.26 to +0.24) |
| Model consensus | 6.79% | −0.10 (−0.28 to +0.05) |
| Robust max–min | 6.76% | −0.08 (−0.36 to +0.22) |
| Diversified, at most 3 lines per score | 6.84% | −0.10 (−0.33 to +0.13) |
| Diversified, at most 2 lines per score | 6.48% | **−0.53 (−1.03 to −0.05)** |
| Winning margin first | 6.58% | −0.28 (−0.62 to +0.09) |

* **Diversification costs hits**, as theory says when the probabilities are honest. The top-5
  joint rule stays.
* **The calibrated ranking has two estimates.** Over all 211,991 pairs it gained +0.14 points
  (+0.01 to +0.28), with +0.10 (−0.05 to +0.21) on the final days. On this 45,962-pair sample
  it lost 0.04 points. The two disagree within noise and the final-days range includes zero,
  so it stays a shadow challenger.
* **Daily pair selection:**

| Rule | Days | Bet 1 won / expected | Bet 2 won / expected |
| --- | --- | --- | --- |
| Big games, live rule | 18 | 1 / 1.27 | 4 / 2.28 |
| All leagues, live leg rules | 23 | 4 / 2.60 | 7 / 4.67 |
| All leagues, league reliability | 23 | 5 / 2.56 | 7 / 4.60 |
| All leagues, 8+ bookmakers | 22 | 2 / 2.00 | 3 / 3.61 |

* **All leagues against big games:** choosing from every league roughly doubles the expected
  Bet 1 hits (mean coverage 11.3% against 7.0%).
* **Uncertainty:** the paired difference is +0.11 (−0.11 to +0.33) per day, so the difference
  in actual wins is not established on 23 days.

## 6–7. Previous against improved accuracy; verified hits and losses; unseen matches

* **No model or selection change beat the live V51 base on unseen days with a range excluding
  zero.** So no improved model is adopted and the official pick is unchanged.
* **Shadow challenger:** the calibrated ranking is recorded on every new V51 pair from this
  branch, never shown and graded separately.
* **Live (genuine pre-kickoff) exact-five records:**
  * official daily pair: 0 of 4;
  * V47 sets: 1 of 7;
  * V49: 0 of 3;
  * V50 big games: 0 of 2;
  * V50 strong teams: 1 of 2;
  * V50 Champions League Pro: 0 of 1;
  * V45: 1 of 5;
  * V51 big games: 12 Dec pending;
  * V51 worldwide: 0 of 1 (the 12 Dec miss above).
* **Replay of the live policy** (PR #328, 21 days): Bet 1 won 1 of 19 for the market alone,
  current V51 and the bug-fix build.
* **Final unseen segment (5–11 Dec):**
  * all-pairs Bet 1 rate: 7.40% (base) against 7.50% (V47 calibrated);
  * live-policy replay: 0 of 7 for every method.

## 8. Remaining limitations

* 23 days of priced history. Day-level uncertainty is wide, and five exact-score lines cover
  about 7–11%. Seventy per cent is not reachable with five lines on two games, and nothing
  here claims it.
* **xG, shots and half-time patterns are being collected** (250 statistics requests a research
  run). They will be tested only once about 150 settled games have them, which takes days of
  back-fill.
* Evidence before 11 Dec is reconstructed. V47 market settings are today's for every method.
* The all-pairs metric covers every same-day pair; pairs share games, so days, not pairs, are
  the unit of uncertainty.

## 9. GitHub

* This branch: `v51-score-research`.
* Pull request against `v51-accuracy-fixes` (see PR); PR #328 holds the v4 bug fixes.

## 10. Deployment and tests

* **Not deployed.** Merging #328 first, then this, would add:
  * failure reports;
  * the website changes;
  * margins and team profiles on new picks;
  * the shadow challenger;
  * statistics back-fill;
  * the research outputs.
* No model weight or pick rule changes.
* **Tests:** 2,387 passed and 21 skipped locally (Streamlit-only UI tests excluded).
  * new: `tests/test_v51_score_research.py` (8) and `tests/test_v51_failures.py` (2);
  * existing website and V51 tests updated where they were affected.
