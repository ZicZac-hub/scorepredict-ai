# V70, the "main markets" testing engine

V70 turns Bet365's match-result and over/under 2.5 prices into exact scores and makes at most one test card for each Sydney day: two matches, four different teams, five exact-score lines. **V65 stays the official engine, and V69 goes on unchanged.** V70 writes only below `data/v70`. It sends no request to a provider, an AI service or Telegram and has no key for one, so it cannot spend anything.

It is built from "V70 final decision: what to build and why" (owner, 2 January 2027).

Most cards lose. At the odds that were measured, the cards are expected to lose money over time.

Page: `https://ziczacscorepredict-ai.streamlit.app/?view=v70`

## The card

- **Scores from prices.** The bookmaker's margin is taken out of Bet365's home, draw, away, over 2.5 and under 2.5 prices. Two goal rates are found that explain them best, and give every exact score a chance.
- **The correction.** `v70_shape.json` adjusts the 36 scores from 0-0 to 5-5. It was fitted once on 156,498 past matches with Bet365 prices, 2005 to 3 September 2026, and is never refitted in live use.
- **Fallback.** A match for which Bet365 has no such prices gets V69's football forecast, when its teams have enough history. A match whose prices are stale, suspended or faulty is left out instead.
- **Lines.** The five likeliest. Every pair of matches is looked at, without a shortlist.
- **Bet on.** The likeliest pair for which one bookmaker of the owner's list (Bet365) prices all five lines.
- **At least 10%.** When the five lines have less than 10.00% together, there is no card that day.
- **Two usable matches are enough.** V69 needs four.
- **Fixed kickoffs only.** A match without a fixed kickoff time is left out before anything is chosen, so it cannot block the day as it can in V69.
- **Leagues.** The same 45 as V69 on 2 January 2027.
- **Late results.** A result that arrived more than 48 hours after kickoff counts as known three hours after it (V69's rule, unchanged). No result from before December 2026 arrived in time, so without the rule there is no history to replay.

The page also shows, without changing any pick: the prices behind each forecast, the goal counts that are the same in all five lines, and why a lost card missed.

## What counts as evidence (`v70-validation-2`, since 2 January 2027)

An audit on 2 January 2027 found that the first version could lock a card on prices it should have refused. It looked at the time of the download and not at the bookmaker's own time, ignored a suspension or another kickoff in the exact-score list, read an older list when the newest one was bad, and sealed a card whose prices had moved since the look. `v70_validation.py` closes these gaps. The model, its sealed kit, the settings and every saved record stay as they were.

- **Both times.** 12 hours before the look <= the bookmaker's update <= the receipt <= the look. For home/draw/away, over/under 2.5 and each exact score of the five lines. Both ages count again at the seal.
- **The newest answer alone.** When it is damaged, stale, suspended, partial or about another match, no older one is read. Two different answers of one moment are a conflict. A newer list in the two older archives (`v24_market_catalog`, `v21_sources`) can stop a price and never give one.
- **The same match.** Number, kickoff to the second, bookmaker, 90-minute market, exact score. Teams, league and season where the answer names them.
- **The same prices at the seal.** The workflow fetches main once more, and the newest prices are compared with the ones behind the card. When one moved, the card is dropped, and the whole day is ranked again at the next permitted look. At 11 pm and at midnight the moment of the look is fixed for ten minutes, so that is ten minutes later. A match at midnight can only be locked with the 11 pm look. The preview file keeps both sets of prices, their times and their answers.
- **The proof.** Each card keeps which answers it used, both times of each price, and a checksum of the code that made it (`python v70_validation.py` prints it). `--check` reads all of it again.
- **From the collector on.** The shared collector keeps what the provider says about a match (kickoff, league, season), which of its markets are suspended (`match_identity`, `market_status`), and once per withdrawal that an answer had no exact scores any more (`odds_gaps/`). Those are fields and folders of their own. No other engine reads them, and a test checks that the official engine's readers see the same prices with and without them. It costs no extra request.
- **Since when.** `data/v70/validation.json` is written once, by the first pass. Records from before it keep their own rules. A later record without its evidence counts as damaged.

## What could break a card

The page and the record name it, and it changes no pick: what all five lines need at once, which results end every line, how many of 156,498 past matches looked the same to the prices (both teams' expected goals within 0.10, `v70_similar.npz`, without scores), the draw as the prices and as V70 see it, the sixth line, the second pair, and what is known about line-ups and absences. Those are not in V70's scores.

## Other ways to choose, logged only (`v70-compare-1`)

Four experiments choose from the same matches, prices, moment, leagues, bookmaker and 10% limit as V70. Their cards are written once, together with V70's card or with the first look of a night without one (`data/v70/comparisons/`), graded with the same scores, and counted on the same days. They never change a card, and no program promotes one.

- **Prices alone:** no correction of the score shape.
- **Smaller correction:** the correction counts less when fewer than 100 past matches looked the same to the prices.
- **League draws:** each draw is multiplied by how often the league drew more or less than V70 said, 22 leagues, September 2023 to September 2026, pulled towards 1 (`v70_leagues.json`). The five African leagues are not in that data, so nothing changes there.
- **No draw-only match:** V70's own chances, the likeliest pair in which no match needs a draw in all five lines.

## The forecasts of single matches

Every night after midnight V70 seals one list: each senior match of the day that has both Bet365 markets, in every league, with V69's numbers for the same match. Both forecasts can be worked out again from that list. When the scores are in, each is measured by log loss, which looks at the chance that was given to the real score.

**The review comes after 28 days and 1,000 matches, both.** A difference in winning cards would take years to prove, so the forecasts are judged first. Nothing is changed by a program.

On nights when the newest stored result is more than 24 hours old no list is sealed, because V69 could not be compared fairly. Cards from prices go on.

## A day, in Sydney time

The same times and checks as V69 (`V69_TESTING.md`): hourly previews from 6 pm, a full look at 11 pm that seals only a card with a match before 1 am, the lock at midnight, again every 10 minutes until 4 am, then "no card" with the reason. Right before the seal both matches and every price behind the card are read again. A preview that older code made is made again once by the new code.

The first pass after the merge seals the settings and the comparison rules. The first card is for the first day whose 6 pm preview is still ahead.

## What was measured

`python research/v70/study.py --matches Matches.csv --replay` repeats the first table with the code that runs live. The data set is [Club Football Match Data 2000-2025](https://github.com/xgabora/Club-Football-Match-Data-2000-2025). One card a day, at least four usable matches, no look at exact-score odds. Every fitted part of a year used earlier years only.

| Method | Cards won | Gain per 100 cards (95% range) | In the decision |
| --- | --- | --- | --- |
| V69's method | 359 of 3,794 (9.5%) | | 362 |
| Main markets alone | 401 (10.6%) | +1.1 (0.0 to +2.3) | 402 |
| V70, with the correction | 428 (11.3%) | +1.8 (+0.7 to +3.0) | 432 |

Up to 2017 V70 won 11.4%, V69's method 8.7%. From 2018 it was 11.1% and 10.2%. The decision's own code was not kept, so this is a second version of the same method, and the small differences are expected.

`python research/v70/study.py --stored` compares single matches of this repository with the prices that were stored before Sydney midnight. They start on 7 December 2026, because Bet365's match-result and over/under prices were first stored the day before. On 1,606 matches V70's log loss was 2.931 and V69's 2.960, a gain of 0.029 (0.015 to 0.044). The decision had 0.027 on 1,891 matches. Here prices older than 12 hours do not count.

Points to keep in mind:

- **The correction is not what separates V70 from V69. The prices are.** Several ways to take out the margin and to start the score table were compared. After the correction all forecast equally well (log loss 2.8602) and won 420 to 425 cards in an earlier run of this study. Without it they won 388 to 437. Differences of that size between them are chance, so the one that follows the decision was kept and none was picked for its wins.
- **The 10% limit does less here than it did for V69.** In the long replay V70 won 299 of 2,540 cards at 10% or more (11.8%) and 129 of 1,254 below it (10.3%).
- **Long losing runs.** The longest in this replay was 45 cards, in the decision's 70.
- **Low-scoring leagues.** The data set has no Egypt, Algeria, Tunisia, Morocco or South Africa. In the rehearsals most cards came from there.
- **More hits is not profit.** On 74 replayed pairs with real Bet365 odds about $77 was expected back per $100 (from the decision, not repeated here).

Plan for about 12 to 16 winning cards in 100. That is an estimate from replays.

## Leagues to look for in Bet365

These could bring more hits if the owner's own account prices exact scores for them: Senegal Ligue 1, Ethiopia Premier League, Argentina Primera Nacional, Burkina Faso Ligue 1, Benin Championnat National, Egypt Second League, Zambia Super League, Kenya Premier League. None is added before he has seen them there. Then: `python v70_worker.py --leagues "..."` with the whole new list, by the provider's numbers, and commit `data/v70/settings.json`.

## Change or stop it

- **Bookmakers:** Actions, "V70 testing engine", "Run workflow", names in the field. They decide where the card can be bet on. The scores always come from Bet365's prices.
- **Off at once:** repository variable `V70_ENGINE=off`, then "Run workflow" once.
- **Off by commit:** `{"mode": "off"}` in `data/v70/switch.json`.
- **Completely:** revert the pull request. Nothing else depends on it.

Do not edit `data/v70/settings.json` by hand. It is sealed, and V70 stops when the seal is broken.

## Files

| File | Does |
| --- | --- |
| `v70_model.py`, `v70_shape.json` | Prices to scores, and the frozen correction. Not to be changed |
| `v70_data.py` | The first version's reader. Part of the sealed kit: old records are checked with it |
| `v70_validation.py` | What counts as evidence now, the look at a day, the comparison at the seal, the proof |
| `v70_risk.py`, `v70_similar.npz` | What could break a card. For the record and the page |
| `v70_config.py` | Switch, places, times, sealed settings |
| `v70_worker.py` | The looks, the seals, publishing, `--check`, `--status` |
| `v70_results.py` | Grades, match scores, record, comparison |
| `v70_site.py` | The page |
| `research/v70/study.py` | The replay, the stored-match check and the fit |
| `v70_compare.py`, `v70_leagues.json` | The four logged experiments |
| `research/v70/league_draws.py` | Builds `v70_leagues.json` from the public data set |
| `research/v70/similar.py` | Builds `v70_similar.npz` from the public data set |

`v69_model.py`, `v69_atlas.json` and `v69_data.py` are part of V70's sealed kit. They are frozen for V69 as well.

Saved below `data/v70`: `settings.json`, `protocol.json`, `validation.json`, `switch.json`, `decisions/`, `skips/`, `forecasts/` and `comparisons/` (written once), `previews/`, `results/`, `scores/`, `scoreboard.json`.

```
python v70_worker.py --check
python v70_worker.py --status
python -m pytest -q tests/test_v70_*.py
```

## Not in it, and why

Left out as the decision says: the joint update with equal limits, the fading-variance change, averaging over uncertain goal rates, league-specific low-score shapes, exact-score odds in the forecast, a second calibrated gate, cautious or league-aware ranking, skipping uncertain matches, a veto when football and market disagree, a changed fifth line, expected goals, and an AI panel.
