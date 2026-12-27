# V64 Unofficial

V64's **unofficial pick** covers the two matches the owner names by hand (`v59_owner_pair.EXTRAS`). It never chooses a match. A day without such a pair has no V64 pick. **V63 stays the official and primary engine**, and none of its code, weights, folders, locks or provider requests are changed.

V64 runs in private shadow mode. The Agents page shows comparison counts. The shadow lines stay private.

## Independent comparison from 28 December 2026, Sydney

On a day with a V63 official pick the private study follows that exact pair, even without an additional named pair. V64 computes its own grids using evidence received by the V63 cutoff. The official lines and probabilities are used only for comparison. The worker also calculates a provisional view when a current V63 preview is available. Previews expire and never count.

The private worker saves one matched forecast per track and day in `data/v64/matched/`. An additional named pair uses the forecast at the saved unofficial V63 cutoff. This study can record a comparison after seeing a published lock, strictly before kickoff. It never creates a late named pick. The source lock and comparison must pass integrity, fixture, order and time checks. Results are rechecked against both verified regulation scores. Missing, void, late or damaged records cannot score. The two tracks have separate totals in `data/v64/comparison.json`. Counts include expected hits, realized hits and mean joint log loss. Comparisons never promote a model.

A separate experiment tests sourced absences against each frozen baseline. It requires two services, distinct source hosts, recent reports known at cutoff, and a unique player with two goals among at least five recent games with stored line-ups. Confirmed line-ups and prior player adjustments block the trial. The sensitivity assumption is a log probability adjustment of −0.02 per goal per missing scorer, capped at −0.04 per side and six goals. This is a hypothesis to test. Only matched trials enter the news comparison. There is no weight on web reports in official picks.

The worker can be delayed by GitHub. A missed pre-kickoff forecast remains missing. Check `data/v64/status.json` for the last check and `data/zz_agents/results.json` for the independent audit.

## How a pick is made

1. **Team strength.** A Bayesian attack and defence rating for every team, learned match by match from the stored history. It allows for the opponent, home advantage, the league's goal level, and how certain it is. Measured expected goals and shots on target replace part of the goals where they exist.
2. **Bookmakers.** V64 removes the margins its own way (Shin's method) and works out the two goal rates behind the win/draw/win, goal-line and both-teams-to-score prices. At least three bookmakers, updated within 360 minutes and downloaded within 90.
3. **One score grid.** A weighted mean of the exact-score prices, the goal model at the bookmakers' rates and the goal model at V64's strengths. Weights: `data/v64/weights.json`.
4. **Five lines.** The five likeliest of all 10,000 score pairs. What all five need together is shown as a warning.

Forecasts are fixed 120, 60 and 30 minutes before the first kickoff, and at the moment V63's rule locked the same pair, for a fair comparison. The pick is the 60-minute one. If that lacks evidence, the latest good one is used. Nothing locks in the last 20 minutes, and a lock is never replaced.

Line-ups, injuries, form, rest and head to head are shown or were tested, and are **not** used in the score: none of them helped once the prices were in (`research/v64/REPORT.md`).

## Everton v Sunderland and Fulham v Brighton, 27 December

Reproduced from the frozen record: the same five lines, and the real pair at rank 247 with a chance of 0.08%.

* **Why Everton scored once on every line.** 1-0 (13.4%) and 1-1 (13.2%) were clearly ahead of the next score, 2-0 (9.7%). Ranked by chance, all five lines come from those two. The rule did what it should. The five together had 7.3%, so a miss was the normal outcome.
* **Brighton.** Expected 1.70 goals, 24% for three or more, 9.3% for four or more. The bookmakers alone said 1.73. It was an unlikely result, not a chance the model had missed.
* **Zero weights.** Form, injuries and absent players have weight 0 in V63's match model because its fit on 2,901 matches found no gain from them. V64's separate tests came to the same answer.
* **V64 would have picked the same five lines** and lost. It ranks the real pair 236th instead of 247th.

These two matches are left out of all training and every table.

## Switch

| Do this | Effect |
| --- | --- |
| `data/v64/switch.json` = `{"mode": "shadow"}` | Private (now) |
| `{"mode": "live", "approved_by_owner": "YYYY-MM-DD"}` | The website shows V64 Unofficial. V63 stays official |
| `{"mode": "off"}` | V64 stops |
| Repository variable `V64_WORKER` = `off` | Stops the worker at its next start, without a commit |
| `V64_PRIVATE_PREVIEW = "true"` in the website's settings | Shows the section in that copy only, marked private |

**Rollback:** set the mode to `shadow` or `off`. V63 needs nothing. Never delete files in `data/v64/locks`.

**When to activate:** at least 28 days and 400 forward matches with a gain over V63 whose 95% range is above zero, five lines that hit as often as they claim, and the owner's approval. V64 never activates itself. New weights are fitted every Monday as a candidate file only.

## Limits that remain

* Most days lose. The five lines have about a 6 to 7% chance on an average pair. No tested idea brings that near 70%.
* The gain over V63 is small and not proven. The final test period was not untouched: two comparisons made while building V64 included it, and the study ran three times.
* V64 expected 77 matches of 0-0 where 59 came. One of 13 events checked, so it may be chance, but it needs watching.
* V64 requests no prices itself. For a small league, prices can be too old an hour before kickoff. Then an earlier forecast is used, or there is no pick.
* Confirmed line-ups are usually published after the 60-minute lock.
* The provider gives no big-chance counts and no measure of a replacement player's quality.
* GitHub can start scheduled runs late. A completed check without a lock is not a scored win or loss.

## Check it

```
python -m pytest -q tests/test_v64_*.py
python v64_worker.py --status
python v64_train.py --study
```
