# V67 on finished matches: the first replay

> **Kept as it was, with a known fault.** This replay learned matches in the order of kickoff. A forecast could know the score of a match at the same minute, or of one that was still being played. The repaired replay is in [../REPORT.md](../REPORT.md). The fault flattered the football calculation by 0.00008 a match. No conclusion below changes because of it.

Made 29 December 2026 by `replay.py`. All numbers: `results.json`. Rules: `protocol.json`.

**Everything here is a replay.** Each forecast uses only matches that were over before it, but the days had been looked at by earlier versions, and the feature groups and shares were chosen on them in the same session. Old results count as known three hours after kickoff, because the archive does not say when each arrived. Only records sealed from 30 December 2026 are independent evidence.

A gain is the difference in log probability of the real score per match. Above zero is better. Ranges are 95% and draw whole Sydney days again.

## In short

1. **The new football calculation is much better than V66's.** +0.0446 a match (+0.0424 to +0.0467) on 105,887 matches and 455 days.
2. **The new bookmaker calculation is better than V65** on the same 972 matches an hour before kickoff: +0.0040 (+0.0007 to +0.0066).
3. **The 50/50 mixture is not.** It was behind V65 by 0.0063 (0.0001 to 0.0162 behind) and behind the bookmakers alone by 0.0081 (0.0036 to 0.0130). With 90% bookmakers it was level with the bookmakers alone and 0.0037 ahead of V65 (-0.0006 to +0.0066).
4. **No difference in hit rate can be shown.** On 482 separate doubles all engines hit 31 to 35.
5. **Player and line-up effects are too small to prove.** +0.0010 with the real elevens (-0.0005 to +0.0025).
6. **The low-score bias was real in V66 and is mostly gone.** See below.

The owner therefore set the weight to 90% bookmakers on 29 December 2026, before the first pick was locked. That choice rests on these replays, so only fresh matches can confirm it.

## Same matches, same moment (test A)

972 matches, 13 to 28 December, an hour before kickoff, only prices that a lock accepts. V65's own weights were fitted on many of these matches, which favours V65.

| Engine | Log loss | Gain on V65 | In its five likeliest | 482 separate doubles |
| --- | --- | --- | --- | --- |
| V63 | 2.9036 | -0.0038 (-0.0057 to -0.0009) | 48.5% | 33 |
| V64 | 2.8964 | +0.0034 (-0.0022 to +0.0069) | 48.8% | 34 |
| V65 | 2.8998 | | 48.5% | 34 |
| V67 football | 2.9296 | -0.0298 (-0.0521 to -0.0169) | 47.6% | 31 |
| V67 bookmakers | 2.8958 | +0.0040 (+0.0007 to +0.0066) | 49.2% | 35 |
| V67, 50/50 (first setting) | 2.9061 | -0.0063 (-0.0162 to -0.0001) | 47.7% | 35 |
| **V67, 10/90 (in use)** | 2.8961 | +0.0037 (-0.0006 to +0.0066) | 49.0% | 34 |

V65.1 forecasts with V65's grid. V66 was compared on the long history below.

## Football, bookmakers, together (test E)

3,276 matches with accepted prices, 41 days, prices 3 hours before kickoff at the median.

| Weights | Log loss | Gain on 50/50 |
| --- | --- | --- |
| Football only | 2.9744 | -0.0235 (-0.0309 to -0.0179) |
| 60% football, 40% bookmakers | 2.9543 | -0.0034 |
| 50/50 | 2.9509 | |
| 40/60 | 2.9481 | +0.0028 |
| 30/70 | 2.9458 | +0.0051 |
| 20/80 | 2.9440 | +0.0069 |
| 10/90 | 2.9427 | +0.0082 (+0.0047 to +0.0122) |
| Bookmakers only | 2.9428 | +0.0081 (+0.0036 to +0.0130) |

A weight learned each day from earlier days only settled at 95% bookmakers. It beat 50/50 by 0.0089 (0.0051 to 0.0134) and was level with the bookmakers alone (+0.0003, -0.0016 to +0.0024). A weight that depends on the number of lists did no better. The picture is the same with prices 10 and 30 hours before kickoff (test D), so an earlier moment does not favour the football side.

For comparison, V66's football model had 3.0314 and its prices 2.9553 on the same 3,276 matches (`research/v66/market_share.json`).

## The football calculation

105,887 matches from 1 October 2025.

| Against | Its log loss | Gain of V67 (2.9181) |
| --- | --- | --- |
| V66 today | 2.9626 | +0.0446 (+0.0424 to +0.0467) |
| V66 with a 365-day half-life | 2.9579 | +0.0398 |
| The same, posterior predictive | 2.9554 | +0.0373 |
| Elo ratings | 2.9412 | +0.0231 |

What each part is worth, measured by leaving it out (test F):

| Left out | Loss |
| --- | --- |
| The Bayesian team strengths | 0.0145 (0.0134 to 0.0157) |
| The three half-life tables | 0.0011 (0.0007 to 0.0015) |
| Form against expectation | 0.0007 (0.0003 to 0.0011) |
| What is at stake | 0.0002 (0.0000 to 0.0004) |
| Rest and congestion | 0.0001 (-0.0001 to +0.0004) |

Shots and finishing (0.0015 worse), tactics (0.0011 worse) and players (0.0008 worse) were tried first in an exploratory run and are not in the equation. That run is not in `results.json`.

Score distribution, same goal rates: independent Poisson 0.0008 worse, Dixon-Coles alone 0.0004 worse, negative binomial alone 0.0004 worse, bivariate Poisson 0.0015 to 0.0036 worse than the negative binomial with Dixon-Coles in use. A fully hierarchical sampler, a goalkeeper model and machine-learning methods beyond the ridge equation were not tested.

## The bookmaker calculation

| Instead of the one in use (2.9428) | Loss |
| --- | --- |
| Shin, exact scores only | 0.0026 (0.0008 to 0.0045) |
| Shin, goal markets only | 0.0029 (0.0012 to 0.0046) |
| Power method, both readings | 0.0054 (0.0037 to 0.0070) |
| Power method, exact scores only (the usual consensus) | 0.0129 (0.0098 to 0.0158) |

## Bias

Said and seen over all 105,887 football forecasts. The last column counts standard errors.

| | V66 said | V67 said | Seen | V66 off by | V67 off by |
| --- | --- | --- | --- | --- | --- |
| 0-0 | 8.2% | 8.2% | 7.9% | -3.3 | -3.0 |
| 1-0 | 10.8% | 10.0% | 10.3% | -5.5 | +2.9 |
| 0-1 | 8.7% | 8.3% | 7.8% | -11.5 | -6.1 |
| 1-1 | 11.6% | 11.5% | 11.7% | +1.5 | +2.6 |
| Four or more goals | 27.4% | 28.6% | 29.3% | +13.9 | +5.1 |
| Away side scores two or more | 32.7% | 33.3% | 33.5% | +5.2 | +1.3 |
| Draw | 25.6% | 25.2% | 25.6% | +0.3 | +2.8 |
| Away win | 31.3% | 31.5% | 30.8% | -3.4 | -5.2 |

* V66 said 1-0 and 0-1 too often and high scores too rarely. That was a fault of the model, not of football.
* What remains is small: clear favourites are still a little underrated (home 66% said, 68% seen; away 58% and 60%), away wins a little overrated in low-scoring matches.
* On the 3,276 matches with prices no score or event of the mixture was off by more than 2.1 standard errors.
* 1-1 is the single likeliest score of 60% of all matches. That is arithmetic, not a fault: it comes in more often than any other score.
* No correction by hand was made. League by league the deviations are in `results.json`.

## Daily doubles (tests B, C, G, H)

| Football alone, 455 days | Hits | Stated |
| --- | --- | --- |
| V67 football | 70 (15.4%, range 12.4% to 19.0%) | 14.6% |
| V66 today | 63 (13.8%, 11.0% to 17.3%) | 19.7% |

V67's stated chance is honest here, V66's was not. The two ranges overlap.

With prices there are only 41 days. The 50/50 pair hit 3 times (7.3%, range 2.5% to 19.4%) where 10.9% was stated. Every weight from football only to bookmakers only hit between 2 and 6 times. That shows nothing in either direction.

* **Line rules** on 1,625 separate doubles: likeliest five 90 hits, moved fifth line 91 (1 gained, 0 lost), at most three lines per score 92 (8 gained, 6 lost). No rule is shown to be better.
* **Where the real pair stood:** 90 times in the first five, 102 times 6th to 10th, 133 times 11th to 20th, 1,300 times later.
* **Every match against a shortlist of 14:** the same pair on 40 of 41 days.
* **A reliability discount** chose another pair on 22 of 41 days, with 2 or 3 hits instead of 3.

## Players

14,788 later matches with both real elevens. Goals against what the calculation expected, where all sides together stand at 1.026:

| When | Own goals | Goals conceded |
| --- | --- | --- |
| Top scorer missing | 1.016 ± 0.012 | 1.016 ± 0.012 |
| Best provider missing | 1.034 ± 0.011 | 1.022 ± 0.012 |
| First goalkeeper missing | 1.005 ± 0.009 | 1.047 ± 0.009 |
| A regular defender missing | 1.034 ± 0.008 | 1.031 ± 0.008 |
| Five or more changes | 1.015 ± 0.010 | 1.045 ± 0.011 |

A missing first goalkeeper or heavy rotation goes with about 2% more goals conceded. Nothing here is near a goal, or a tenth of one. Ten forms of a line-up effect were tried and none passed after correction for the number tried.

## What was not possible

* No test of the lock chance: the archive refreshes prices only for the matches it follows.
* No comparison of the last 30 minutes: too few stored prices.
* V67's pair rules on more than 41 days with prices.
