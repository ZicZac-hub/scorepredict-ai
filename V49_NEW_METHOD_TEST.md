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

The first four rows were one-off checks (script not kept); the last three are
in `v49_research.py`.

## 3. One pick a day, last 19 days

Days won (prices said, in brackets). Back per 1 = money returned per 1
staked at the best bookmaker, flat 1 unit a line.

| Variant | Lines | All 19 days | First 13 | Last 6 | Longest losing run | Back per 1 |
| --- | --- | --- | --- | --- | --- | --- |
| V48 official | 5 | 2 (2.2) | 2 (1.4) | 0 (0.8) | 10 | 0.59 |
| V48 official | 10 | 3 (4.0) | 3 (2.5) | 0 (1.5) | 10 | 0.53 |
| V48, pair by its ten | 5 | 3 (2.2) | 3 (1.4) | 0 (0.8) | 8 | 0.85 |
| V48, pair by its ten | 10 | 4 (4.0) | 4 (2.5) | 0 (1.5) | 8 | 0.67 |
| V48, skip 2-0 | 5 | 3 (2.2) | 2 (1.4) | 1 (0.8) | 10 | 0.93 |
| V48, skip 2-0 | 10 | 4 (4.0) | 3 (2.5) | 1 (1.5) | 10 | 0.71 |
| Smoothing only | 5 | 2 (2.1) | 2 (1.3) | 0 (0.8) | 10 | 0.59 |
| Smoothing only | 10 | 3 (3.8) | 2 (2.4) | 1 (1.5) | 10 | 0.47 |
| Smoothing + skip 2-0 | 5 | 3 (2.1) | 2 (1.3) | 1 (0.8) | 10 | 0.93 |
| Smoothing + skip 2-0 | 10 | 4 (3.8) | 2 (2.4) | 2 (1.4) | 10 | 0.64 |
| **V49 challenger** (all three) | 5 | **5 (2.1)** | 4 (1.3) | 1 (0.8) | 5 | 1.75 |
| **V49 challenger** (all three) | 10 | **8 (3.8)** | 6 (2.4) | 2 (1.4) | **3** | 1.51 |

**Read this carefully.** The challenger is the best of about a dozen
variant-and-bet combinations tried on these same 19 days, and its own prices
said it should win about 2 and 4 days, not 5 and 8. Getting 8 or more wins
when about 4 are expected happens about 2% of the time for any one variant
(5 or more when about 2 are expected: about 5%), which is not unusual when a
dozen are tried. Part of the gap is very likely
luck. The return above 1 per unit is not a reliable edge.

## 4. What changes in the app

* **`v49_dc_challenger.py`** builds the V49 pick every day from **9 December**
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
