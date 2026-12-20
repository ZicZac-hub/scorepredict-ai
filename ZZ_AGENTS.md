# The six agents

20 December 2026. Six programs that check the app around the clock, ask each other for help and keep a record of what they really did. They are rule-based checks, not language models. None of them makes or changes a prediction, and none can put a model live.

| Agent | What it does | How often |
| --- | --- | --- |
| `zz-data` | Age of results, evidence and predictions; API-Football allowance; provider faults; duplicates. Fetches overdue finals when asked (3 requests at most) | 15 min |
| `zz-scores` | Scores bookmaker prices, the earlier model and the live model on the same frozen games | 1 h |
| `zz-pairs` | The official exact five: exactly five different combinations, two matches, locked before kickoff; missed locks | 15 min |
| `zz-audit` | Re-derives every result from the raw files, guards frozen picks, works out the four hit rates, reviews claimed improvements | 5 min / 1 h |
| `zz-design` | Builds the website's data and checks it | 1 h |
| `zz-update` | Last runs of the main jobs, readable files, website host. Starts a failed or silent job again | 15 min / 1 h |

## How it runs

`scripts/v47_live_loop.sh` runs `python zz_agents.py --tick` at the end of every cycle, after the lock. Its time comes out of the pause. `.github/workflows/zz-agents.yml` runs the same pass if the loop has been quiet for 50 minutes, after a change to the agents, or by hand for one agent.

Settling a finished match stays where it was: the live loop asks for finals every cycle.

Records are in `data/zz_agents`: `state.json`, `queue.json`, `results.json`, `frozen.json` and one log a day in `runs/`.

* A task runs once per period, one pass at a time. A second request for a waiting task joins it.
* A failed task is tried three times, 4 and 15 minutes apart. A task whose job died goes back in the queue.
* Every task has a time limit.
* A check that lacks a key or network is recorded as *could not run*, never as done.
* Restarting is limited to listed jobs, once in 45 minutes and six times a day. A job that fails three times in a row is reported instead.

## Rules it cannot break

* `frozen.json` keeps the first fingerprint of every frozen pick. A later change is reported for good; the fingerprint is never replaced.
* `zz-audit` reviews proposals and refuses its own. "Supported" needs 1,000 unseen games over 28 days, a day-resampled 95% range above zero and a gain in both halves. Even then the owner decides.

## Commands

```
python zz_agents.py --tick                 # everything that is due
python zz_agents.py --agent zz-audit       # one agent now
python zz_agents.py --status               # what the website shows
python -m pytest -q tests/test_zz_agents.py
```

## Switch off or roll back

Set the repository variable `ZZ_AGENTS_ENABLED=false`, or revert the merge. Predictions and results do not depend on the agents.

## Repairs made with it

| Fault | Effect | Repair |
| --- | --- | --- |
| The collector did not know 13 of the 15 summary reports that the hourly back-fill also rebuilds | Any back-fill landing during a capture threw the whole 16-minute capture away (runs 652 and 660) | Both jobs keep the same list, checked by a test |
| `diagnose-collection-health` pushed once, without taking main first | Failed whenever another job published first (runs 86, 95, 96) | Five tries on the newest main |
| The research bot pushed once | Same risk | Four tries |
| The fast results job stopped with an error when the allowance ran out | Finals already received in that run were lost | Keeps them, reports the pause |
| The website sent every match up to three times | 2.7 MB per refresh | 2.0 MB |
| The home page led with the win / draw / lose rate only | The exact five record was not visible there | All four records, exact five first |
