# V49: new prediction methods tested, and a challenger on live test

**8 December 2026 (Sydney).** The owner asked, after three losing days in a
row: try a new prediction method, test it, and focus on improvement.

All numbers below are measured on **2,346 settled senior league games over
19 Sydney days (19 Nov – 7 Dec 2026)**, using only bookmaker prices published
20 minutes before kickoff, exactly as the live picks do. The first 13 days
(to 1 Dec) were used to choose methods; the last 6 days are shown separately.
Reproduce with `python v49_research.py` (writes
`data/v47_pro_five/v49_research.json`).

## 1. What is wrong now: nothing broken, the bet is a long shot

* The current probabilities are accurate. Over all 2,346 games, the most
  likely score came in 12.6% of the time (12.6% predicted), and the top five
  came in 50.1% of the time (49.3% predicted).
* Five exact-score doubles cover about 9–13% of outcomes. A losing day is
  normal: three in a row happens about 70–75% of the time.
* The last four official days: 5 Dec won; 6 Dec lost (CSKA Sofia 1-0,
  picked 2-0/3-0); 7 Dec lost (Lokomotiv Plovdiv–Levski 1-1, JS Kabylie 3-0);
  8 Dec lost (Ludogorets 4-0, picked 1-0/2-0). Every leg that missed was a
  match with a clear favourite.

## 2. Methods tried

| Method | What it does | Result |
| --- | --- | --- |
| Shin, odds-ratio, proportional margin removal | Other ways to strip the bookmaker margin | No better than the current power method (log-loss equal or worse) |
| Mean, geometric mean, best price across books | Other ways to combine bookmakers | Worse (log-loss +0.01 to +0.35) |
| Single bookmaker (SBO, Betfair, Bet365, 1xBet) | Trust one "sharp" book | Worse than the median of all books |
| Learned correction layer (refit every day on earlier days) | Learns draws, 0-0, goals, favourite margin | Picked the top score less often on unseen days (12.4% vs 12.8%) |
| **Dixon-Coles smoothing (50/50 blend)** | Fits a goal model to each match's prices and blends it in | **Better overall probabilities** (log-loss 2.922 → 2.906 on the last 6 days; 2.974 → 2.963 on the first 13). Same top-score hit rate |
| **Skip 2-0 / 0-2 favourites** | Do not use a match whose most likely score is 2-0 or 0-2 | Their top three scores came in 29.4% of the time against 33.1% predicted (245 games); all other games 33.8% vs 33.0% (2,101) |
| **Pick the pair by its ten best lines** | V48 ranks pairs by their five best lines | Slightly better for both bets with either probability set |
| **At least four bookmakers** (added in round 2, section 6) | Skip matches priced by only three bookmakers | Chosen on the first 13 days only; not worse on any of the last 6 |

The first four rows were one-off checks (script not kept); the last three are
in `v49_research.py`.

## 3. One pick a day, last 19 days

Days won with one pick a day (prices said, in brackets). "Half-slates" is
a sturdier measure: on every day, 150 random halves of the fixture list (the
same draws for every variant), one pick each, Five only.

| Variant | Five: days won | Ten: days won | Longest losing run (Ten) | Five on half-slates (prices said) | First 13 days | Last 6 days |
| --- | --- | --- | --- | --- | --- | --- |
| V48 official | 2 (2.2) | 3 (4.0) | 10 | 11.5% (10.8%) | 12.2% | 10.1% |
| V48, pair by its ten | 3 (2.2) | 4 (4.0) | 8 | 12.7% (10.8%) | 14.6% | 8.6% |
| V48, skip 2-0 | 3 (2.2) | 4 (4.0) | 10 | 12.9% (10.8%) | 13.1% | 12.3% |
| Smoothing only | 2 (2.1) | 3 (3.8) | 10 | 12.2% (10.4%) | 12.2% | 12.2% |
| Smoothing + skip 2-0 | 3 (2.1) | 4 (3.8) | 10 | 13.6% (10.3%) | 13.2% | 14.3% |
| V49 first version (no bookmaker rule) | 5 (2.1) | 8 (3.8) | 3 | 15.1% (10.3%) | 15.2% | 14.9% |
| **V49 challenger** (all four rules) | **5 (2.1)** | **8 (3.8)** | **3** | **17.5% (10.2%)** | 18.3% | 15.8% |

**Read this carefully.** The challenger's own prices say it should win about
10% of the time, the same as V48. It won 17.5% on these days because it
avoids legs where the bookmakers' top scores came in less often than priced.
Rules 2 and 4 were found looking at all 19 days, and about a dozen variants
were tried, so part of the gap is very likely luck. Getting 8 or more Ten wins
when about 4 are expected happens about 2% of the time for any one variant
(5 or more Five wins when about 2 are expected: about 5%). The returns above
1 per unit staked on these days (Five 1.87, Ten 1.57 at the best bookmaker)
are not a reliable edge.

## 4. What changes in the app

* **`v49_dc_challenger.py`** (version `v49-dc-smoothed-skip-2-0-v2`) builds the V49 pick every day from **9 December**
  (the first day whose games were all unplayed when it was written). It is
  locked at the same moment as the official pair (or 20 minutes before its own
  first match), write-once and hashed, graded on 90-minute finals, with the
  same money check.
* **The official V48 pick does not change.** V49 never writes to any official
  set. The app shows V49 under "🧪 New method on test", with a head-to-head
  record against the official pick on the same days.
* Make V49 the official pick only once real days support it. Even if V49 is
  as good as it looked (Ten: about 40% of days against 20%), about 80 days
  are needed before the difference is clear; until then the head-to-head
  record is a guide, not proof.

## 5. If losing streaks are the main problem

Measured on the same days with the same prices (best match of each day by
its chance; the 20 best matches a day for the larger sample):

| Bet | Days won, 19 days | Larger sample (came in / predicted) | Back per 1, best bookmaker |
| --- | --- | --- | --- |
| 5 exact-score doubles (official) | 2 | – | 0.59 |
| One match, its 3 most likely scores | 11 | 37–39% / 36–41% | 0.84–0.87 |
| One match, its 5 most likely scores | 12 | 56–59% / 54–60% | 0.84–0.90 |
| Result Five Double (home/draw/away) | 19 (V48 research) | – | 0.70 flat, 0.87 dutched |

Fewer legs mean far fewer losing days, but none of these bets makes money on
average at real prices: bookmaker margins on exact scores are too large.

## 6. Round 2 research (8 Dec, morning): what else was tried

The owner asked for more research to make the Five more accurate. To avoid
fooling ourselves, every idea was judged on the half-slate measure. Where an
idea had a setting to choose, it was chosen on the first 13 days and checked
on the last 6.

| Idea | Result | Kept? |
| --- | --- | --- |
| Smoothing strength (share of the bookmakers' probabilities 75/50/25/0%) | 50% best inside V49 (15.1% against 14.3% at 75% and 14.2% at 25%) | 50% kept |
| Learned reliability of each top score, refit each day on earlier days only (logistic: chance, rank, draw, favourite margin, goals, bookmakers) | Score-by-score accuracy worse than with no model (log-loss 0.2664–0.2668 against 0.2659). The daily pick won 15–20% against V49's 17.2% on the same 12 days, with 95% ranges of about ±10 points: no clear gain | No |
| Same, plus each league's past record | Worse (11–17%) | No |
| Price moves in the last 6 hours | For 1,275 of the 1,315 matches with earlier prices, the favourite's chance moved less than 1 point; 40 movers are too few to use | No |
| Score corrections fitted on the first 13 days (0-0 up, favourite 1-0 up, favourite 2-0 down) | Overall odds slightly more accurate on the last 6 days (log-loss 2.906 → 2.903), but the daily pick got worse on those days (5–13% against V49's 14.9%) | No |
| Other skip rules: favourite wins by 2+ / favourite ≥65% / ≥60% / 60–75% | Same as the 2-0 rule, or worse (favourite ≥60%: 8.8% on the last 6 days) | No |
| **Minimum bookmakers per match (3/4/5/6/7)** | **4 best on the first 13 days (18.3% against 15.2%); last 6 days 15.8% against 14.9%, 95% range 0.0 to +2.2 points, not worse on any day.** 5 was about the same as no rule on the first 13 days; 6 and 7 were much worse | **Yes: rule 3** |

Score by score, the bookmakers' prices over all 2,346 games are close to
right, with two steady patterns in both periods. The favourite winning 2-0
came in 171 times against 200 priced. 0-0 came in 180 times against 154
priced. The 2-0 pattern is why rule 2 works. Boosting 0-0 directly did not
improve the picks.

**Bottom line.** Even the best version is priced at about a 10% chance a day
for the Five. Expect losing runs: at 15–17% a day, three losses in a row
still happens about 60% of the time, and the bet loses money at real prices
on average.

## 7. Round 3 (8 Dec, 10 am): can 5 exact-score doubles win 7 days in 10?

**No, not with any method.** Measured on the same 2,346 games:

* The best 5-double pair on any day had a 15.3% chance (median day 11.7%).
  The highest chance of any single score in any match was 20.9%.
* Even a perfect model cannot get there. The lowest-scoring match the
  bookmakers priced was expected to have 1.8 goals (median 2.8). Two matches
  known exactly, at 2.0 expected goals each: 5 doubles cover 9.2%, 10 cover
  18.3%, and 70% needs 74 lines. At 1.0 goal each (no senior league is that
  low), 5 doubles would still only cover 40.6%.

**What does win about 7 days in 10 with exact scores: one match, its 6-8
most likely scores** (the day's match with the highest chance, with V49's
smoothing and skip rules; "half-slates" as in section 3):

| Bet | Days won (19) | Prices said | Half-slates: all / first 13 / last 6 | 20 best matches a day: came in (prices said) | Back per 1, best / typical bookmaker |
| --- | --- | --- | --- | --- | --- |
| Top 5 scores | 13 | 11.9 | 68% / 67% / 72% | – | 0.86 / 0.75 |
| Top 6 scores | 16 | 13.3 | 80% / 78% / 86% | 67% (60%) / 72% (66%) | 1.09 / 0.92 |
| **Top 7 scores** | 14 | 14.4 | **80% / 80% / 80%** | **71% (66%) / 75% (72%)** | 0.82 / 0.71 |
| Top 8 scores | 18 | 15.3 | 90% / 88% / 92% | 77% (71%) / 80% (77%) | 0.97 / 0.84 |

On average none of these makes money at real prices (about 0.85-0.97 back
per 1 staked across the larger sample), and a loss still comes about 1 day
in 4.

**First unseen day (8 Dec, not used in any research).** At the time the
official pair locked, V48 had Ludogorets + Zaragoza (4-0 and 1-0: lost), V49
had Alverca v Moreirense + Al-Raed v Al Bukayriyah (Alverca won 4-2: lost),
and "one match, top 7" had Alverca v Moreirense (1-0, 1-1, 2-0, 2-1, 0-0,
0-1, 1-2; 67.6% chance; 4-2: lost).

## 8. Round 4 (8 Dec, midday): 87,890 past matches

The app's own priced history is only 19 days, so every rule above could be
partly luck. To test on far more games, this round used a public copy of
football-data.co.uk files (github.com/jokecamp/FootballData): **87,890
league matches from Nov 2002 to Jan 2021 in 22 divisions** (England,
Spain, Italy, Germany, France, Netherlands, Belgium, Portugal, Turkey,
Greece, Scotland), each with bookmaker 1X2 and over/under 2.5 odds and the
final score. Those files have no exact-score prices, so each match's score
chances come from a Dixon-Coles goal model fitted to its 1X2 and
over/under odds (rho chosen on early seasons). Settings were chosen on
Nov 2002 to Jun 2015 (74,142 games, 1,930 match days) and checked on Jul
2015 to Jan 2021 (13,748 games, 410 match days). Median slate: 24 games a
day, smaller than the app's.

| Test | Early seasons | Later seasons | Verdict |
| --- | --- | --- | --- |
| Most likely score came in (predicted) | 13.3% (12.8%) | 12.9% (12.7%) | Odds are accurate |
| Daily best pair, 5 doubles | 10.2% (prices said 9.1%) | 6.8% (8.5%) | The real ceiling |
| Daily best pair, 10 doubles | 17.9% (16.2%) | 14.9% (15.3%) | The real ceiling |
| Pair by its ten (instead of five) | 10.6% / 18.7% | 7.1% / 15.4% | No real difference |
| Skip 2-0 favourites | 10.5% / 18.8% | 7.6% / 16.3% | No real difference |
| Other filters (favourite ≥65%, <50%, only 1-1 or 1-0 tops, skip 1-1 tops) | 9.2–10.6% for 5 doubles | 7.3–9.5% for 5 doubles | All within chance |
| 2-0 favourite matches' top three (came in vs predicted) | 34.7% vs 33.8% | 35.3% vs 33.0% | **Not** over-predicted here |
| Team ratings from past goals / shots on target, blended with the odds | best blend weight 0 | no change | Past games add nothing beyond the odds |
| Learned score correction (draws, 0-0, favourite margins, goals) | – | log-loss 2.8660 → 2.8659; top three 33.7% → 33.8% | No real gain (daily pick 8.0% vs 6.8%, within chance) |

What this means for V49:

* The 2-0 favourite pattern behind rule 2 does not appear in 87,890
  matches when score chances come from 1X2 and over/under odds. If it is
  real, it is a quirk of bookmakers' exact-score price lists (which the
  app uses), not of football. The live head-to-head record is the only
  way to tell.
* No rule tested here lifts the daily 5 doubles above about 10% or the 10
  doubles above about 19% for long. A model built from each team's last
  100-200+ games does not beat the bookmakers' odds.

## 9. Round 5 (8 Dec, afternoon): machine learning ("AI") on 87,890 matches

Same matches and split as section 8: trained on 2004 to Jun 2015 (64,895
games), with the last 10% of that period held back to choose settings, and
judged on Jul 2015 to Jan 2021 (13,748 games). 42 features per match:
de-margined 1X2 and over/under odds, the odds' goal rates, each team's last
5/10/38 games (goals and shots on target for and against), ratings from
past goals and shots, rest days, games played, division and month. The
target was the exact score (0-0 to 4-4, plus "other"). LightGBM, XGBoost and
PyTorch could not be installed here; scikit-learn's equivalents were used.

| Model (later seasons) | Log-loss (lower is better) | Top score came in (predicted) | Top 3 came in (predicted) |
| --- | --- | --- | --- |
| **Bookmaker odds only (Dixon-Coles)** | **2.8030** | **12.9% (12.7%)** | **33.8% (32.9%)** |
| Gradient boosting, all features | 2.8813 | 11.4% (15.9%) | 32.1% (38.9%) |
| Gradient boosting + the odds' score chances | 2.8245 | 12.4% (13.4%) | 33.0% (34.9%) |
| Same, heavily regularised (60 / 40 rounds) | 2.8132 / 2.8178 | 13.0% / 13.0% | 33.4% / 32.9% |
| Neural network + the odds' score chances | 2.8409 | 12.6% (15.4%) | 32.8% (38.3%) |
| Boosted expected goals → Dixon-Coles | 2.8071 | 12.7% (12.8%) | 33.5% (33.4%) |
| Odds blended with the best AI model (weight chosen on held-back data) | weight chosen: **0** | – | – |

No AI model beat the bookmakers' odds; most were overconfident. This
matches published work: the choice of features and model makes little
difference, and exact-score hit rates of around 10-13% are typical.
Commercial AI tipsters that advertise 80-90% "accuracy" quote match
results or goal lines, not exact scores, and publish no audited exact-score
record.

**Bottom line after five rounds.** The exact-score double is limited by
football, not by the model: the bookmakers' odds already hold what past
games, shots, ratings and machine learning know. The best available model
gives about 10% a day for 5 doubles and 15-19% for 10. The live V49
head-to-head record is the remaining test.

## 10. Round 6 (8 Dec, 1 pm): high-scoring draws and other "big odds" scores

The owner shared winning doubles built from scores such as 3-3, 2-2, 1-1
and an away 2-0. On the app's 2,346 league games with real exact-score
prices, betting one score on every game, 1 unit at a time:

| Score | Came in | Prices said | Back per 1, best / typical bookmaker |
| --- | --- | --- | --- |
| 0-0 | 7.67% | 6.57% | 0.96 / 0.82 |
| 1-1 | 11.34% | 11.53% | 0.87 / 0.77 |
| 2-2 | 5.33% | 5.22% | 0.85 / 0.72 |
| 3-3 | 1.12% | 1.11% | **0.60 / 0.47** |
| Favourite 1-0 | 10.92% | 10.24% | 0.94 / 0.84 |
| Favourite 2-0 | 7.29% | 8.51% | 0.72 / 0.66 |
| Away team 2-0 | 4.60% | 4.77% | 0.73 / 0.65 |

* Bookmakers price these scores accurately. The bigger the odds, the bigger
  the margin taken: 3-3 paid back only 0.47-0.60 per 1.
* Picking the 10% of games where 2-2 is most likely: 23 of 234 came in
  (9.8%, prices said 7.4%), 1.15 back per 1 at the best bookmaker. The 25%
  slice fell back to 0.86, so this is most likely chance. The same slice for
  3-3 paid 0.66.
* In the 87,890 past matches, 2-2 came in a little more often than a simple
  goal model from 1X2 / over-under odds predicts (5.35% vs 4.82% at 2.4-2.8
  expected goals). The exact-score price lists already account for that
  (5.33% vs 5.22% above).
* A double multiplies the two margins: two typical 2-2 / 1-1 bets give back
  about 0.72 × 0.77 ≈ 0.55 per 1 on average. A single double at 105 odds has
  about a 1% chance, so two in a row is about 1 in 10,000 for one person.

## 11. Round 7 (8 Dec, 2 pm): published score models

Two ideas from the literature were tested on the 87,890 past matches (same
split as section 8): a goal-count shape with more or less spread than
Poisson (the idea behind the bivariate Weibull count model of Boshnakov,
Kharrat and McHale, 2017; here a Conway-Maxwell-Poisson shape) and diagonal
inflation of draws (Karlis and Ntzoufras, 2003). Each match's score chances
still come from its 1X2 and over/under odds; settings were chosen on early
seasons.

| Shape (later seasons, 410 match days) | Log-loss | Top score came in | 5 doubles | 10 doubles |
| --- | --- | --- | --- | --- |
| Poisson / Dixon-Coles (now) | **2.8660** | **12.87%** | 7.1% | 15.6% |
| Draw inflation 3% (best on early seasons) | 2.8673 | 12.80% | 7.6% | 16.3% |
| Less spread (nu 1.1) + draw inflation 3% | 2.8669 | 12.77% | 7.6% | 15.4% |

Neither shape is more accurate on unseen seasons; the daily-pick
differences (±0.5 points) are within chance. Published work agrees on the
money side: a standard model can match or beat exact-score odds on
accuracy without producing consistent returns, because exact-score margins
are large (often 15-20% on Premier League lists).

## 12. Round 8 (9 Dec): big games, the Champions League and strong teams

Owner's request: pick strong teams, research big games such as the Champions
League and start predicting them. Reproduce: `python v50_research.py`
(writes `data/v47_pro_five/v50_research.json`). Same settled games as above
up to 8 Dec (2,417 senior league games with prices, V49 probabilities).

| Group | Games | Top score came in (said) | Top 5 came in (said) |
| --- | --- | --- | --- |
| Champions League | 17 | 5.9% (10.1%) | 58.8% (41.3%) |
| All UEFA club games (CL, EL, ECL) | 53 | 3.8% (11.2%) | 49.1% (45.1%) |
| Top five European leagues | 108 | 11.1% (11.7%) | 46.3% (47.1%) |
| Other leagues | 2,256 | 12.8% (12.3%) | 50.0% (48.5%) |
| Strong favourite (wins 60%+) | 579 | 10.2% (11.7%) | 47.0% (48.5%) |
| No strong favourite | 1,838 | 13.2% (12.4%) | 50.8% (48.3%) |

* Champions League games carry the least concentrated score lists: the
  bookmakers expect about 3.6 goals a game this season (UEFA counted a
  record 4.09 goals a game over the first three matchdays of 2026/27), so
  the most likely score averages only 10%. On 87,890 past matches the
  pattern is the same: at 3.1-3.5 expected goals the top five scores came
  in 39.9% of the time, against 52.4% below 2.3.
* Strong favourites win, but their exact score is harder, not easier: they
  often win 3-0, 3-1 or 4-1 instead of 2-0 / 2-1.
* The UEFA samples are tiny (17 and 53 games); their gaps are within chance.

One double a day (V49 rules for every leg; five and ten lines):

| Pick | Days with a pick | Five: days won (said) | Ten: days won (said) |
| --- | --- | --- | --- |
| V49 (all league games) | 20 | 5 (2.2) | 8 (4.0) |
| Strong-team double (both favourites 60%+) | 20 | 1 (1.7) | 3 (3.1) |
| Big-game double (UEFA + top five leagues) | 15 | 1 (1.1) | 3 (1.9) |

Big-game Seven (one big game, its seven most likely scores): won 10 of 18
days (prices said 11.6).

Built as `v50_big_games.py` because the owner asked for it: a Champions
League board (every CL / EL / ECL game of the day, its five most likely
scores and home / draw / away chances), the big-game Seven, the big-game
double and the strong-team double. All four lock at 12am Sydney with the
official pair from 10 December, are write-once and hashed, graded on the
90-minute score and shown in the app. None is expected to beat V49; the
locked record will show it.

## 13. Round 9 (9 Dec): Champions League Pro Five with researched team news

Owner's request: predict the Champions League with real research (H2H,
home/away form, scorers, injuries) and not only 1-1 / 1-0.

* New tracked pick in `v50_big_games.py` (`v50_cl_pro_sets/`): Champions
  League games only, V49's leg rules, five and ten exact-score doubles.
* Team news enters as small goal-rate factors (0.85-1.15) per team, in a
  dated research file (`data/v47_pro_five/v50_cl_analyst/<day>.json`) with
  notes and source links. Each file must be written before the pick locks.
  The fitted goal model is refitted with the scaled rates, and the
  bookmaker-led probabilities are tilted by the same ratio. The factors,
  notes and the file's hash are copied into the locked record.
* Matchday 6 (Sydney 10 Dec): sources were UEFA's predicted line-ups and
  injury lists (8 Dec) plus match previews. The nudges were between 0.93
  and 1.04. The pick was Slovan Bratislava v Shakhtar Donetsk with Liverpool
  v Porto: five lines about 5.7%, ten about 10.9%.
* Why 1-1 still shows up so often: in an even game with about 3 expected
  goals, 1-1 is the single most likely score (about 10-11%). Independent
  models agree. Choosing 3-1 or 2-2 instead lowers the chance unless the
  evidence points there. The pick uses whatever scores the numbers rank
  highest; tonight that includes 2-1, 2-0 and 0-1.
* Not proven: bookmakers already price most team news. Only the locked
  record will show whether the nudges help.

**V49 approval (added 9 Dec).** The Champions League Pro Five only locks if
V49 approves it on its own market-only probabilities:
- the pair is one of V49's three best Champions League pairs;
- all five lines are in V49's own top ten for that pair;
- V49 rates the five lines at least 90% as likely as its own best five.

If any check fails, V49's own pick locks instead. The record also carries
the API-Football dossier (team form, head-to-head, injuries) that the live
job collects within 8 hours of kick-off. The dossier is information only
and has no weight in the pick.

## 14. Do later prices help? (9 Dec)

Question: do prices taken 20 minutes before kick-off, after line-ups, predict
exact scores better than prices taken 12 hours before? This checks whether
the 12am Sydney lock costs accuracy.

Data: 1,044 settled league games with prices at both times; in 341 of them
the prices were refreshed in between. Script:
`research/late_prices_check.py`.

| Prices taken | Log loss | Top score came in | Top 5 came in |
| --- | --- | --- | --- |
| 12 hours before | 2.995 | 14.1% | 46.0% |
| 20 minutes before | 2.999 | 13.8% | 45.2% |

On the 341 refreshed games the later prices were not better: per game, the
log score changed by -0.004 (95% range -0.012 to +0.003). Locking early
costs no measurable accuracy.

## 15. Which bookmakers, and do price moves help? (9 Dec)

Script: `research/bookmakers_and_moves.py`. Each bookmaker's own prices are
taken 20 minutes and 12 hours before kick-off, on 1,519 settled league games
that have per-bookmaker quotes.

**Single bookmakers against the median of all bookmakers** (the median is
V49's input; a negative log score means worse than the median):

| Bookmaker | Games | Log score vs median |
| --- | --- | --- |
| Betano | 1,063 | -0.001 |
| Bet365 | 1,476 | -0.015 |
| William Hill | 1,409 | -0.044 |
| Betfair | 1,346 | -0.051 |
| BetVictor | 1,302 | -0.068 |
| Marathonbet | 1,355 | -0.127 |
| 1xBet | 1,515 | -0.250 |
| SBO | 1,044 | -0.348 |

Pinnacle has only 105 games, too few to judge.

**Re-weighting:** no option beats the median.
- Weighting by 1 / margin: +0.011 (95% range -0.006 to +0.029), not significant.
- Using only the three best books (chosen on the first half of the days): -0.005 on the second half.

So the median of all bookmakers stays.

**Price moves** (380 games whose prices changed between 12 hours and 20
minutes before kick-off; top-10 scores):

| How the price moved | Came in | Late price expected |
| --- | --- | --- |
| Shortened by more than 15% | 4 | 6.4 |
| Shortened 5-15% | 28 | 31.1 |
| About the same | 222 | 210.9 |
| Drifted 5-15% | 24 | 24.5 |
| Drifted by more than 15% | 7 | 4.2 |

- Following the moves made the probabilities worse in both halves of the days.
- Partly fading them helped the log score very slightly (+0.002 / +0.005 per game).
- On the daily picks, fading changed nothing: the Five half-slate rate stayed
  at 16.7% and full-day wins stayed at 5 and 8 of 20. Not adopted.

## 16. Official pick from big games (owner's decision, 10 Dec)

From Sydney day 2026-12-11 the owner's official pair (`pair_sets/`) is chosen
as follows:

- **Games:** both legs come from big games, meaning the Champions League,
  Europa League, Conference League and the top five European leagues.
- **Legs:** V49's leg rules (4+ bookmakers, no 2-0 favourite).
- **Probabilities:** V49's, nudged by the day's research file
  (`v50_cl_analyst/<day>.json`, goal factors 0.85-1.15 per team).
- **Ranking:** the pair is ranked by its ten lines and must pass the V49
  approval gate.
- **Fallback:** if fewer than two big games qualify, the same method runs on
  every senior league (`fallback_all_leagues_v49`). If that also finds
  nothing, or the code fails, the original V48 rule is used.

Each official record now carries `policy` (rule, research revision, V49
approval, the day's best big-game candidates). Each leg carries `research`:

- goals expected, from the bookmakers and after research;
- win, draw and loss chances;
- notes and sources;
- an API scoring profile: home side's home form, away side's away form,
  head-to-head and injuries.

The owner was told before deciding that big games are harder to call
exactly. Section 12 measured the big-game double at 1 of 15 days, against 5
of 20 for V49. V49 keeps tracking all leagues, so the two can be compared on
the locked records. Days up to 2026-12-10 are unchanged.
