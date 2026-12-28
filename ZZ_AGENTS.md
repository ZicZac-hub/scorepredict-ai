# Ten independent ZicZac workers

From 28 December 2026 ten workers run. `zz-tactics`, `zz-market` and `zz-critic` are new, and V65 is the engine whose decisions they watch. See [V65](V65_OFFICIAL.md).

The Agents page shows their latest saved results and any problems. Each agent runs in its own Python process with its own time limit, job history and retry state. Each learns a baseline from its own measurements and can ask another agent to investigate an unusual change. The learning runs locally with no new paid AI requests. The separate football forecast panel uses external AI providers.

| Worker | Responsibilities | Target interval |
| --- | --- | --- |
| zz-data | Check prices, duplicate games, provider gaps and quota. Request overdue finals in batches when budget allows. | 15 minutes |
| zz-scores | Compare the frozen grids and fit a new probability model using earlier verified results. | Hourly |
| zz-pairs | Check the daily lock. Diagnose exact-five misses. Compare pre-registered pairs and five-line alternatives. Freeze approved research trials. | 15 minutes, hourly study |
| zz-audit | Verify locks and results, reproduce candidate fits independently, grade future trials and compare website totals. | 5 minutes, hourly analysis |
| zz-design | Build the site, validate archived exact five lines, check payload size and flag discrepancies. | Hourly |
| zz-update | Check workflow history, website reachability and key files. Recheck eligible jobs before restarting them. | 15 minutes, hourly checks |
| zz-news | Search for injuries and suspensions in the official and additional matches with two AI services. | Every 3 hours, hourly from 6 hours before kick-off, every 30 minutes in the last 2 |
| zz-tactics | How the score so far changes scoring, chance creation, formations and possible match courses for the matches that are followed. Seeded simulation checked against an exact calculation. | 30 minutes |
| zz-market | Prices at 48, 24, 12, 6 and 3 hours, 120, 60 and 30 minutes and now, for five markets, without margins. Never fills a missing moment from a later price. After a lock for the audit only. | 15 minutes |
| zz-critic | What the five lines need, the one event that would end all five, the strongest contrary source and one alternative to test. It can ask once for a recheck before the cutoff. It cannot change a line. | 5 minutes |

New work of the earlier workers: `zz-scores` writes the register of all matches (V63, V64 and V65 before kickoff), `zz-audit` works every V65 decision out again with separate code and reviews wins, losses and skips, and `zz-update` checks the release files and the outside services.

## What every job leaves

`data/zz_agents/findings/<agent>.json` holds the newest report of each job: job, version, sources, received, started and completed times, observations, confidence, recommendations, actual influence, errors, requests, cost when known and next action. A report that says something new is also added to `findings/log/<day>.jsonl`. The critic writes its own view of a set before it reads the others', in `data/zz_agents/v65/views/`.

## Primary and shadow monitoring

V63 was primary until 28 December 2026. From 29 December V65 is. The V64 shadow goes on unchanged beside both. The first seven workers read the private V64 comparison after their main tasks. Data checks price coverage. Scores records log loss and news trials. Pairs measures agreement. Audit checks sealed references, both regulation finals and totals independently. Website checks primary routing. Maintenance checks the shadow job and report age. News follows both sets of matches. The Agents page shows the latest check per worker and verified totals for each track. Shadow lines stay in the repository.

The external research panel is separate. Its request and two-fixture limits remain unchanged. Setup refusals pause the affected service for six hours. Rate limits pause a service across fixtures and respect Retry-After. The next eligible Grok call after a rejected legacy request uses the Responses API with the same configured model. Cohere has a 40-second timeout. The panel records accepted responses separately from deferred requests. Only a valid response counts. Billing and credential issues still require provider account changes.

## Operation

The ZicZac agents workflow schedules a pass every five minutes. GitHub can delay scheduled events. A release tests the agent suite, starts all ten, verifies their reports and publishes them. A manual dispatch can run one named agent. If the published heartbeat is over 12 minutes old, the prediction loop can request a pass after its own locks. It cannot write agent records.

The queue has a single publisher. Each ready agent can run concurrently with the others. Work for one agent stays ordered. A task failure can be retried after 4 and 15 minutes. A worker without a required key reports that it could not run. An unrelated success does not clear that problem. Fetching finals uses the existing three-request collector. Maintenance can only restart listed jobs, at most once in 45 minutes and six times a day for failed jobs. It stops after three consecutive failures.

If GitHub misses a scheduled shadow check after a successful run, zz-update can replace that check after 45 minutes without a new run or published report. It rechecks the switch, the report and GitHub before dispatch. It requests only the keyless follow task, never fitting or model promotion. A running job, a disabled switch or a latest skipped or cancelled run prevents that dispatch. Replacement checks are limited to 32 in a rolling day, compared with the ordinary 48 scheduled checks. All other jobs retain their existing caps.

Each agent keeps up to 48 recent measurements. After eight observations it compares the new value with its rolling median and median absolute deviation. A large adverse change can trigger a bounded diagnostic request. No learned rule can change permissions or promote a model.

## Research and verification

Score research fits a convex combination of the live, earlier and market grids. It evaluates 15 fixed quarter-step weight combinations with log loss. For each test date it trains exclusively on earlier dates whose finals and corrections were known before that day's first cutoff. The report is a historical test. Its games do not count as new wins.

An independent implementation must reproduce the fit, sample identity and gain. A trial requires 200 games on at least five days, 100 earlier games per validation fold, 50 validation games across at least two days and an average log loss improvement of at least 0.001. A qualifying trial uses the official pair and exactly five distinct joint scores. Both the fit and its review must predate the official cutoff. The trial must be saved before either kickoff. Missing the window means skipping the trial. A verified trial needs both regulation scores. The same rule applies in the archive, even if the first result already rules out every line. An early elimination stays pending because the remaining fixture can still be void. The official pick remains unchanged.

The independent audit retains the first fingerprint of every official pick. Existing promotion requirements and the sealed timing study remain in force. No worker can merge code, promote a model or rewrite existing predictions.

## Continuous running

From 23 December 2026 the agents no longer wait between runs. One run works pass after pass for 290 minutes and then starts the next. Each pass checks the pick and does everything else that is due. The score research runs again as soon as a new final arrives. A pass starts at most 30 seconds after the last one, or straight away if that one took longer.

The run stops early when `main` has newer code, so a release is never held up. Results are published every four minutes and a lock at once. Set `ZZ_CONTINUOUS=false` to go back to single runs.

This does not raise the limits on provider requests, promote a model or change a locked pick. A bookmaker's price changes only when the bookmaker updates it.

## Records and controls

State, queue, task results, original fingerprints, daily logs and immutable trials live in `data/zz_agents/`. Set `ZZ_AGENTS_ENABLED=false` to stop the workflow. Turn it on again and manually dispatch the workflow to resume. To run locally, use a disposable checkout because the command saves its results.

```sh
python zz_agents.py --status
python zz_agents.py --tick --start-all
python zz_agents.py --agent zz-audit
python -m pytest -q tests/test_zz_agent*.py
```

## V56 five-line study

From Tue 22 Dec 2026 (Sydney) the V56 decision is the website's official exact five double (owner, 21 Dec 2026: "make V56 primary", no fallback). `website_routing.V56_FROM_DAY` sets the day and `v56_official.py` reads, checks and grades the decisions for the main screen and the records. A day V56 skips has no official double. V56 makes five lines only, so these days have no exact ten. V52 keeps locking its own double beside it as a challenger. The one-game pick and the per-game scores stay V52's. The study's sealed rules and registration below are unchanged.

Before 22 Dec this study ran alongside the official daily pick. See Double 5 research on the Agents and Exact 5 doubles screens. Each worker records its own most recent check. The live collector can request up to two extra late team sheets per pass within its existing allowance. It skips the official pair and stops if quota information is missing or the 85% reserve boundary is reached. A recent download and a recent provider update are measured separately. An unavailable injury feed earns no coverage credit.

Every five minutes zz-data checks upcoming frozen games, zz-pairs looks for a qualifying pair and zz-audit independently verifies the five lines and regulation scores. The first eligible decision per Sydney date is final. Games must have four distinct teams and start within 20 minutes of each other. Both lineups must be confirmed 31–45 minutes before the earlier kickoff. At 20–30 minutes at least one must be confirmed. Each game needs core history and at least three usable price lists updated within six hours and received within 90 minutes. The raw mass of the five exact lines must reach 5%. Ranking discounts reflect uncertainty and cannot be read as a win rate.

The study uses frozen expected-goals and totals adjustments when reproducible, plus a bounded adjustment for player contributions when available. Every hour zz-scores tests the market blend on disjoint historical pairs with simultaneous kickoffs. Each test day can use only earlier days with both results received by its first cutoff. After at least 100 training pairs on five days, 50 validation pairs on three days and more validation hits than the baseline, the fit can change the study blend only. The replay does not estimate the full late-selection policy.

Every 15 minutes zz-design checks the study display and zz-update checks for missed jobs. Research records live in data/zz_agents/exact_five. A day that ends without a lock is recorded as skipped, including during downtime. Missing, void and invalid outcomes never enter the win rate. Same-day comparison requires two fully verified picks. It may compare different fixtures. No historical replay counts as a live win. The workers themselves cannot promote a model; the switch to V56 from 22 Dec was the owner's decision.

## Claude and Website Repairs

A separate step on main connects Website Repairs to the existing ANTHROPIC_API_KEY secret and ANTHROPIC_MODEL variable. It gives the workers no additional credentials. Set ZZ_CLAUDE_WEBSITE_ENABLED=false to disable the advisor. A model lookup checks access at release and once a day. It does not generate a message or verify billing.

The advisor considers only repeated, recent website faults from Website, Maintenance and Independent checks. It excludes transient, recovered and non-website failures. It pauses generation on a reported billing or provider error and when the existing provider check is stale. During normal operation it limits reviews to one request per 24 hours with up to 180 output tokens, reusing the diagnosis for the same open symptoms. A review uses the configured API account and can incur normal usage charges. Healthy checks do not generate messages.

Only predefined symptom labels go to the model. The saved result in data/zz_agents/claude_website.json contains access status and, when available, a suggested cause and two checks. Website Repairs must verify the symptoms and test any fix independently. No raw replies, prompts from users, code, logs, secrets or football records are passed into the repair prompt. Claude cannot run commands, edit files, merge PRs, change predictions or deploy the website. If the advisor is unavailable the existing checks and repair process continue.

## News search

`zz-news` (25 December 2026) asks Gemini with Google Search and OpenAI with web search who is injured or suspended for the official matches. It keeps a name only if the service attached a web page to that line. The match card labels it as found by AI and not checked by a person. No score, price, lock or grade reads it.

Only this worker receives the two AI keys. Each search is charged to the owner's accounts, so at most 48 run in a day. Of these, 16 are kept for matches that start within six hours. A service that reports a billing, key or model problem is tried again after six hours.

The AI services are not asked for scores. On 79 finished matches the earlier panel's four working services hit 8 to 10 exact scores each, and the app's own model 10.

It also notes up to three other dated facts per team, such as a new coach or a changed venue, under the same source rule.

## Named pair study

From 28 December 2026 `zz-pairs` notes, after a named pair is locked and before it kicks off, which pair the automatic ranking would have taken at the same moment (`v63_study.py`, `data/zz_agents/v63_selector/named/`). `zz-audit` grades both when all four results are in. It is research and never changes or replaces a pick.

## Player facts

The provider has no player statistics for some leagues, but it has line-ups, goals and cards for each match. Every 15 minutes `zz-data` checks whether a finished match of the official teams is missing from `data/zz_agents/player_games/`. It fetches up to 20 in one request, with at most 30 requests a day. The match card shows scorers, regular starters and anyone sent off in the last match. Minutes, shots, ratings and expected goals are not in these records and are not estimated. No score, price, lock or grade reads any of it.

## The permanent hit/miss record (27 Dec 2026)

`data/zz_agents/hit_miss/` keeps every official and unofficial exact five double for good (`hit_miss.py`, run by
zz-audit with `five_results`). No clean-up removes it.

* `record.csv`: one row per pick with its result, final scores, five lines and winning line.
* `official/<day>.json` and `unofficial/<day>.json`: the same with each line's chance. A corrected final replaces the
  grade and the earlier grade stays in the file.
* `all_versions_2026-12-27.csv`: every frozen set of every version up to 27 Dec 2026, from
  `python exact_five_history.py --csv <file>`. Private manual picks are left out.
