# V48: one pair a day, two exact-score bets (top 5 and top 10), money check and deep research

## Bookmaker agreement and why five lines missed

An alternative five-line set won **4 of 18** settled days (22.2%) compared
with **3 of 18** (16.7%) for Bet 1 on the same fixtures at the same decision
times. The alternative changed the lines on five days. It gained the
25 November double at 1–1 and 1–1 and retained all three baseline wins.
The first nine days were 2 of 9 versus 1 of 9. The last nine were 2 of 9
for both. One additional win is insufficient to establish an accuracy gain.
The app now freezes this alternative with each eligible official daily pair
and reports wins gained and lost after both finals are verified. The
reported 70-in-100 target continues to use Bet 1.

The alternative starts with each match's ten leading scores and the
correct-score prices captured by the shared decision time. It removes
bookmaker margin separately for each of at least three books per leg.
For ranking, it multiplies each score's calibrated probability by the ratio
of its lower-quartile bookmaker probability to its median bookmaker
probability. An omitted score counts as zero support from that bookmaker.
The alternative picks five lines on the original pair and records their
original calibrated probabilities. Both variants use the same verified
regulation-time results. The scheduled replay and the live trial reuse the
same selection code. [Per-day replay evidence](data/diagnostics/v48_shared_cutoff_replay.json)

### Why the five lines missed

On 8 of the 15 misses, one final score was absent from every line for its
match. On the other 7, both scores were absent. The actual score combination's
median rank across all 18 settled days was 23.5 in the full joint grid.
The replay used the latest eligible evidence saved before the same cutoff for
both matches and computed the line counts from the full score grids.

| Coverage measure on the selected pairs | Median | Range |
| --- | ---: | ---: |
| Modeled coverage of the first 5 lines | 8.3% | 7.1%–13.1% |
| Lines for 50% modeled coverage | 56.5 | 31–70 |
| Lines for 70% modeled coverage | 115 | 65–137 |
| Upper bound for any 5 lines allowing dependence between the matches | 52.6% | 47.5%–64.1% |

The line counts use independent match scores. The upper bound allows any
dependence and assumes the saved probabilities for each match are correct.
Five lines cover at most five distinct scores on each leg, so their joint
chance cannot exceed the smaller of the two matches' top-five probability
sums. Even the highest upper bound among eligible pairs at the 18 replay
cutoffs was 64.1%. These figures measure modeled coverage on this sample.

### Other rules tested

| Exploratory rule | Wins | What changed |
| --- | ---: | --- |
| At least 10% modeled coverage | 1 of 5 | Allowed later scheduled cutoffs. The rule issued five sets across 19 Sydney days. |
| At least 12% modeled coverage | 1 of 2 | The rule issued two sets across 19 Sydney days. |
| At least 15% modeled coverage | 0 sets | The rule issued no sets. |
| At least five bookmakers per leg | 4 of 18 | Changed four daily pairs and gained one win. Six bookmakers yielded 3 of 18. |
| At most two lines sharing a score on either leg | 4 of 18 | On the original pairs, this gained two wins and lost one. Estimated coverage fell from 8.63% to 8.10%. |

The threshold rules count only issued forecasts in their win rates.
The results reuse the same historical matchdays.
No rule demonstrated 70% or a reliable improvement across the sample.

## Five-double accuracy update

The daily five-double review measures the owner's target of **at least 70 wins
in 100 sets**. One set covers five exact-score combinations across two matches.
A win requires one of those five lines to match both 90-minute finals.

| Evidence | Five-line wins | Sample |
| --- | ---: | --- |
| Retrospective replay using one cutoff for both legs | **3 of 18 (16.7%)** | 19 Sydney matchdays from 19 November through 7 December 2026, with one day yielding no eligible pair |
| First 100 automated daily sets | **0 of 1 verified** | One set issued and verified at the audit snapshot |

The shared-cutoff replay examined 757 fixtures with captured odds. The
five-line selections averaged 8.6% estimated coverage. The observed hit rate
has a 95% Wilson interval of 5.8% to 39.2%. On the same pairs, the ten-line
selections won 4 of 18 days (22.2%). The results fall short of 70%. See the
[per-day evidence](data/diagnostics/v48_shared_cutoff_replay.json).

Replaying the same matchdays with correct-score prices alone, without the
V8 forecast or the additional market blend, yielded 2 of 18 wins for five
lines and 5 of 18 wins for ten. Those differences of one win do not establish
an improvement to the five-line model.

The replay ranks eligible senior-league fixtures at scheduled decision times
20 minutes before kickoffs. Both legs must have prices from at least three
books captured by the same decision time. The earlier benchmark below used a
separate cutoff for each fixture, so it could use prices for the later leg
that were unavailable when a real pair would lock. The shared-cutoff replay
uses saved captures and current calibration, and approximates polling without
early sibling locks, custom picks or optional Sportmonks promotion.

The prospective record follows the first 100 eligible automated sets in
issuance order, excluding verified voids and sets that reuse a fixture.
An unverified final keeps the set in the cohort and out of the completed
count. The app reports the target met only after all 100 sets have two
identity-verified finals and at least 70 sets won. It reports statistical
uncertainty alongside that count. The live result collector prioritizes the
headline pair's finals.

## Original 7 December benchmark

**7 December 2026 (Sydney).** The owner asked for one pair a day, accurate,
with deep research behind it, and a 70% hit rate on exact-score doubles.
This update is built on 2,294 settled matches (19 Nov – 7 Dec, 19 Sydney
days). The benchmark uses bookmaker prices published 20 minutes before
each fixture's kickoff. Recompute the reports with `python v48_value_research.py`
(writes `data/v47_pro_five/value_research.json`, refreshed every 6 hours by
the live loop).

## What was missing

| Gap | Evidence | V48 change |
| --- | --- | --- |
| The page showed **three different pairs a day** (exact five, Result Five, 70% exact set) | Sets for 7 Dec use three pairs, plus the owner's own 5 + 10 set | **One headline pair a day**. Other sets are still frozen and graded, but they sit in a "research record" tab |
| The 70% exact set used **111 lines** on 7 Dec | Owner's limit is 10 doubles per bet | Two bets on one pair: **Bet 1 = top 5**, **Bet 2 = top 10** (Bet 1's five + the next five) |
| **No money check anywhere.** The site measured hit rate only | Correct-score prices were stored for every bookmaker but never shown | Each line shows its real double price at the best single bookmaker and the typical one, the payout and the average return per 1 staked. The record counts units won or lost |
| The Result Five Double ("Pick of the day") won 19 of 19 days but **lost money** | See below | Money warning on every Result Five card; no longer the headline |
| No team research on the pick | Only probabilities were shown | Research dossier saved with the pick: price movement, bookmaker agreement, league record, three seasons of each team's games (100+), a team-history score check, head-to-head and injuries |

## Can it reach 70%? Measured answer

Best pair of each day, flat 1 unit per line, one bookmaker per double:

| Bet each day | Days won | Back per 1 staked, best bookmaker | Typical bookmaker |
| --- | --- | --- | --- |
| 5 exact-score doubles | 2 of 19 (11%; prices said 12%) | 0.59 | 0.56 |
| **Bet 2: top 10 on the Bet 1 pair** (includes Bet 1) | **3 of 19 (16%; prices said 21%)** | **0.53** | 0.45 |
| 10 exact-score doubles, pair picked for its own top 10 | 4 of 19 (21%; prices said 21%) | 0.67 | 0.57 |
| 80+ exact-score doubles (V47-X, 70% target) | 17 of 19 (89%) | – | 0.88 |
| 5 home/draw/away doubles (Result Five) | 19 of 19 | 0.70 flat, 0.87 dutched | – |

* **Estimated coverage depends on scoring rates.** If a model knew each team's true
  scoring rate, a typical match with 2 expected goals has its most likely
  score only about 15% of the time. Ten exact-score doubles on two such
  matches then win about 19%, and 70% needs about 73 lines (101 at 2.3
  goals). The prices are already that well calibrated: across the 30 best
  pairs of each day (570 overlapping sets), 18.4% won against 18.3% estimated.
* **Hit rate is not profit.** The median match-winner margin is 8.6% (926
  raw quotes). Correct-score doubles carry far more: the model expects only
  0.62 back per 1 at a typical bookmaker. The Result Five Double covers about
  96% of outcomes, so its most likely line pays about 1.3–1.6 for 5 staked.
  On 15 of its 19 winning days, flat stakes still lost money. With dutching,
  every win returned 4.25–4.86 for 5 staked.
* **No hidden value found.** Backing each match's six most likely scores at
  the best bookmaker returned 0.89 per 1 (11,544 bets). The bets the model
  rated as value (best price × chance between 1.00 and 1.10) returned 1.01,
  95% range 0.69–1.34 (285 bets). That is not an edge.
* **Bookmaker disagreement is not a signal.** Sorting 1,924 league games into
  thirds by how much bookmakers disagreed on the top score, the top-five
  scores came in 50.7%, 51.0% and 47.2% against 50.1%, 48.8% and 47.6%
  estimated. All three thirds were calibrated.

## The daily pair (`v48_daily_pair.py`)

Owner's format from 7 Dec 2026: one pair a day, two bets.

* **Bet 1 · Five:** the five most likely exact-score doubles.
* **Bet 2 · Ten:** the same five plus the next five, so the ten most likely
  doubles. If one of the top five comes in, both bets win.
* **Pair.** Of every same-day senior league match with prices from at least
  three bookmakers, the pair whose five most likely joint scorelines have the
  highest chance. Cups, friendlies, youth and women's games stay out, as in
  V47.
* **Timing.** The pick is re-priced after lineups and locks with the day's
  other sets, 20 minutes before the first picked kickoff. Records are
  write-once and graded on 90-minute finals. A miss is known as soon as one
  leg ends outside every line.
* **Owner's own set.** If the owner already locked a set for the day
  (`custom_sets/`, as on 7 Dec), no second pair is added. That set is shown
  as the same two bets (its first 5 and first 10 lines), with its own money
  check and research.
* **Record.** Wins, weekly wins and losses, and units won or lost at the best
  bookmaker's prices, counted separately for each bet.

Measured on the same 19 days (best pair of each day, chosen by its five-line
chance):

| Bet | Days won | Prices said | Back per 1 staked, best bookmaker | Typical bookmaker |
| --- | --- | --- | --- | --- |
| Bet 1 · top 5 | 2 of 19 (11%) | 12% | 0.59 | 0.56 |
| Bet 2 · top 10 (includes Bet 1) | 3 of 19 (16%) | 21% | 0.53 | 0.45 |

Over the 30 best pairs of each day (570 overlapping sets), the top 10 came
in 19.1% of the time against 18.2% estimated, so the chances are calibrated.
The single best pairs simply had a slightly unlucky 19 days.

## Money check (`v48_money.py`)

* A double is priced at **one** bookmaker (best product for both legs), never
  by mixing two books.
* Uses only bookmaker lists that were updated and captured before the lock,
  with the same filters as V47's probabilities.
* Result Five: real match-winner prices when both legs have them at one
  bookmaker. Otherwise the card shows an estimate from the measured 8.6%
  margin and says so.

## Match research dossier (`v48_dossier.py`)

The dossier is saved inside each frozen daily pair record and shown under
"🔎 Match research". It carries **zero numerical weight**. The chances come
from bookmaker prices, which already move on team news, and none of the
extra facts tested on these games improved them by more than noise.

* Price movement between the first capture and the lock, with a warning on
  moves of 5 points or more.
* Bookmaker agreement on the top score.
* League track record: how often the top five scores came in, and average
  goals.
* Both teams' recent results from stored finals.
* **New requests:** three seasons of each team's matches (current and the
  two before, usually 100+ games per team), head-to-head (last 10) and
  injuries/suspensions from API-Football. These are collected for the daily
  pair only (and the owner's own pair on custom days), within 8 hours of
  kickoff. Each match uses at most 8 requests, once every 6 hours, from the
  existing daily budget. Switch them off with repository variable
  `V48_DOSSIER=false`.
* **Team history check:** a history-only score model built from those games.
  It uses time-weighted home and away scoring (half-life one year) and
  Poisson, shrunk towards the sample average. It shows, line by line, the
  history chance next to the bookmakers' chance. It also counts how many of
  the five picked lines are in history's own top five, and how often each
  picked score actually happened in those teams' games. It is saved with the
  pick so it can be checked against results later. It has zero weight in the
  chances because the version already tested (V8, two seasons of team
  history with Dixon–Coles and Elo, blended with bookmaker prices) improved
  log loss only from 2.9591 to 2.9576 on 276 matches.

## Other prediction sites (BetGPT, ScoreGPT and similar)

* BetGPT is an app built on GPT-3. Its listed markets are 1X2, both teams to
  score and goal totals.
* ScoreGPT runs several AI models per match and gives one prediction with a
  confidence score. Its app listing shows no exact-score hit rate.
* Neither publishes an audited exact-score record or a data feed the site
  could use.
* Independent tests show where AI exact-score accuracy really sits:
  * OLBG backed every Premier League match of 2024/25 with ChatGPT's and
    Grok's correct score. They hit 9.2% and 10.3% of 380 matches.
  * The WorldCupArena study (104 World Cup matches, 13 systems) found the
    best system only slightly ahead of the betting-market baseline on exact
    scores.
* Bookmaker consensus is the baseline those studies compare against, and it
  is what this site already uses.



The original tests fell short of the 70% target for the five- and ten-line
sets. The 13% concentration rule and the 25% multi-market blend have their own
trials. At the prices in the original benchmark, every tested format returned
less than was staked.
