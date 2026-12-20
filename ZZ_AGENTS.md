# Six independent ZicZac workers

The Agents page shows their latest saved results and any problems. Each agent runs in its own Python process with its own time limit, job history and retry state. Each learns a baseline from its own measurements and can ask another agent to investigate an unusual change. The learning runs locally with no new paid AI requests. The separate football forecast panel uses external AI providers.

| Worker | Responsibilities | Target interval |
| --- | --- | --- |
| zz-data | Check prices, duplicate games, provider gaps and quota. Request overdue finals in batches when budget allows. | 15 minutes |
| zz-scores | Compare the frozen grids and fit a new probability model using earlier verified results. | Hourly |
| zz-pairs | Check the daily lock. Diagnose exact-five misses. Compare pre-registered pairs and five-line alternatives. Freeze approved research trials. | 15 minutes, hourly study |
| zz-audit | Verify locks and results, reproduce candidate fits independently, grade future trials and compare website totals. | 5 minutes, hourly analysis |
| zz-design | Build the site, validate archived exact five lines, check payload size and flag discrepancies. | Hourly |
| zz-update | Check workflow history, website reachability and key files. Recheck eligible jobs before restarting them. | 15 minutes, hourly checks |

## Operation

The ZicZac agents workflow schedules a pass every five minutes. GitHub can delay scheduled events. A release tests the agent suite, starts all six, verifies their reports and publishes them. A manual dispatch can run one named agent. If the published heartbeat is over 12 minutes old, the prediction loop can request a pass after its own locks. It cannot write agent records.

The queue has a single publisher. Each ready agent can run concurrently with the other five. Work for one agent stays ordered. A task failure can be retried after 4 and 15 minutes. A worker without a required key reports that it could not run. An unrelated success does not clear that problem. Fetching finals uses the existing three-request collector. Maintenance can only restart listed jobs, at most once in 45 minutes and six times a day, and stops after three consecutive failures.

Each agent keeps up to 48 recent measurements. After eight observations it compares the new value with its rolling median and median absolute deviation. A large adverse change can trigger a bounded diagnostic request. No learned rule can change permissions or promote a model.

## Research and verification

Score research fits a convex combination of the live, earlier and market grids. It evaluates 15 fixed quarter-step weight combinations with log loss. For each test date it trains exclusively on earlier dates whose finals and corrections were known before that day's first cutoff. The report is a historical test. Its games do not count as new wins.

An independent implementation must reproduce the fit, sample identity and gain. A trial requires 200 games on at least five days, 100 earlier games per validation fold, 50 validation games across at least two days and an average log loss improvement of at least 0.001. A qualifying trial uses the official pair and exactly five distinct joint scores. Both the fit and its review must predate the official cutoff. The trial must be saved before either kickoff. Missing the window means skipping the trial. A verified trial needs both regulation scores. The same rule applies in the archive, even if the first result already rules out every line. An early elimination stays pending because the remaining fixture can still be void. The official pick remains unchanged.

The independent audit retains the first fingerprint of every official pick. Existing promotion requirements and the sealed timing study remain in force. No worker can merge code, promote a model or rewrite existing predictions.

## Records and controls

State, queue, task results, original fingerprints, daily logs and immutable trials live in `data/zz_agents/`. Set `ZZ_AGENTS_ENABLED=false` to stop the workflow. Turn it on again and manually dispatch the workflow to resume. To run locally, use a disposable checkout because the command saves its results.

```sh
python zz_agents.py --status
python zz_agents.py --tick --start-all
python zz_agents.py --agent zz-audit
python -m pytest -q tests/test_zz_agent*.py
```
