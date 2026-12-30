# V65, the official Exact Five Double engine

V65 decides the official five and the separately labelled unofficial five for every Sydney day from **29 December 2026** that no engine had decided before. The owner ordered this release on 28 December 2026. **Better accuracy than V63 is not proven.** Its performance is under evaluation, and the page says so.

V63 and V64 go on beside it, unchanged and read-only, on the same matches at the same moment. Every earlier decision keeps the engine that made it.

## How a pick is made

1. **V63 still checks eligibility, prices, the 5% floor and timing.** V65 applies additional evidence discounts when choosing between qualifying fixtures. Its complete lock is stored inside the V65 record as `v63_reference`.
2. **V64 answers for the same two matches at the same cutoff.** It works from its own team strengths, goal model and margin removal. It gets 45 seconds.
3. **The two complete 11 by 11 grids are combined** as `0.65 x V63 + 0.35 x V64`. The weights are frozen in `data/v65/weights.json`. They were fitted, not chosen.
4. **Rank all exact score pairs** using the independent match probabilities. The original top five still determine fixture selection.
5. **From the Sydney match day of 30 December 2026**, V65 uses the V65.1 fifth-line rule for both official and unofficial picks. If all five combinations require the same home win, draw or away win in either match, line five can change to the most likely combination that breaks that dependence. It must retain at least 95% of the original line's probability, exceed the largest folded 10+ cell product and leave at least 5% coverage across the five lines. The first four lines stay in order. The rule also applies when a leg uses the V63 fallback. No other V65.1 experiment affects the official engine.

The sealed decision stores the original fifth line and coverage in `v65.fifth_line`. Its published coverage and risk use the lines actually issued. The independent audit checks all score pairs and records verified swaps, hits gained and hits lost in `pairs.<track>.fifth_line` in the V65 scoreboard. Earlier decisions and nominations keep their original seals. A change can lose a hit as well as gain one. The December replay informed the change and gives no independent evidence of improvement.

If V64 has no answer for a match, that match keeps V63's grid and the record says **degraded** with the reason. If a mandatory V63 check fails there is no pick. The day is then recorded as skipped with the checks that failed.

V63 and V64 read many of the same bookmakers, so their agreement is not independent evidence. The combination is a weighted mean, not a product, and each record lists the shared bookmakers.

## Evidence when choosing a pair

The first new nomination after this release records the matches considered and the information available for each one. Earlier nominations stay sealed. The page separates the original decision from later match research.

| Check | What qualifies | Effect on selection |
| --- | --- | --- |
| Prices | At least three accepted bookmakers | Existing requirement |
| History | Team strength and venue models both available | Existing requirement |
| Injury feed | A current covered response, including an explicit report of no absences | Multiply by 0.90 if missing |
| Measured xG | At least five distinct measured fixtures per side with verified receipts available at cutoff | Multiply by 0.90 if missing |
| Players | Usable player evidence for both teams | Multiply by 0.95 if missing |

These are provisional policy settings. Each missing check reduces that match's existing reliability before the two factors are multiplied into the pair ranking. Missing all three reduces one match's ranking contribution by 23.05%. The original injury and lineup discounts still apply. A starting XI is shown separately because early nominations usually precede its publication. The five score probabilities, eligibility rules and minimum coverage stay unchanged. Automatic late selections use the same additional discounts on temporary ranking copies. The original inputs remain available for replay. Weekly favourites and explicitly named unofficial pairs keep their own rules.

**Candidate evidence** shows every screened match, including which checks were never reached. Only fully modelled matches enter the comparison. The first five individual scores and the best early double in each group are saved with the original nomination. A full double needs both matches at 5/5. The scoreboard compares those doubles only on days with both groups and verified regulation results. Unsettled, disputed, void, withdrawn or damaged records cannot become losses. Near-kickoff registered matches use their own frozen input reports and appear separately. The groups can share teams and differ by league. Raw hit rates alone cannot establish whether the discounts improve accuracy.

**Match research** adds cited club, disciplinary and local reporting, including Arabic and French searches for relevant North African fixtures within the existing search limits. Press reports are leads for availability. They cannot certify complete injury coverage. Historical team and player shot counts and dated match reports provide on-target and inside-box shares. Each match counts once, disagreements are excluded and missing values remain unknown. None of these descriptive figures substitutes for measured xG.

## When one event could rule out all five lines

The critic shows the largest shared risk and flags the other match too if its largest risk is at least 40%. On an open official V65 preview, that threshold triggers a request to review stored prices and news even when the models agree. The existing window runs from 12 hours before the first kickoff until 30 minutes before it, excluding that final half hour. Existing queue limits and provider budgets apply. The 40% threshold is a review setting. It has no effect on probability estimates or sealed decisions.

The preview refreshes when fixtures, kickoff, lineup status, accepted prices or the V63 grid change. The page and agents both reject previews from the future, expired previews and previews at or after kickoff. A failed recomputation retires the old preview.

### Approved official coverage for 31 December 2026

The owner approved a close price-supported swap on the named Sydney 31 December pair only. The rule checks both fixture IDs and home and away team identities for CR Belouizdad v CS Constantine and Fulham v Arsenal. The preview and lock independently recalculate the choice from the inputs available at that moment. The scores themselves are never hard-coded. Eligibility, pair selection, the first four lines, the existing V65.1 result protection and the normal lock timing stay unchanged.

The criteria below apply at lock. Both legs must be fully combined. Without current price support the ordinary V65 five stand. A replacement can lower the combined model estimate and can lose a hit. The site displays the original line and the probability trade-off. The sealed decision includes the original scores, the new line and its rank. The audit repeats the search across the exact ranking and counts the actual outcome under `pairs.official.fifth_line`. This pair is excluded from the separate trial.

### Separate comparison for other official pairs

Only a fully combined official lock seen before kickoff can enter this comparison. The critic saves one sealed observation per Sydney day under `data/zz_agents/v65/coverage_trial/`. It preserves the four leading lines and any fifth line already changed by V65.1. Otherwise it tests whether a close alternative removes a shared dependency on a clean sheet, at most two goals, or a single match result without introducing any of those dependencies elsewhere.

The replacement must meet the same 95% line threshold, 5% total floor and grouped-score check. Exact-score prices must favour the change and the lowest of the V63, V64 and price estimates for the five lines must increase. Among qualifying alternatives the trial prefers the highest combined probability. The combined estimate can still decrease. These sources share information.

After both regulation scores are verified, the audit reproduces the observation against the sealed decision and counts hits gained and lost in `coverage_trial` in `data/zz_agents/v65/scoreboard.json`. Damaged comparisons are excluded and flagged. Missing observations stay missing. No result automatically changes the official five. Before a lock this release can be reverted. After a lock preserve the validator and its date-specific rule for replay. The approved change expires automatically for later match days.

## V65 chooses the two matches itself, days ahead

From **30 December 2026** only V65 chooses the official pair (owner, 28 December 2026). Matches the owner gives go into `v59_owner_pair.EXTRAS` and are the **unofficial** pair, locked and graded apart. An entry in `PAIRS` for such a day is read as unofficial too.

**The owner's own pairs get the same work** (owner, 29 December 2026). A day can hold two of them: `EXTRAS`, with its records in `unofficial_pairs`, and `EXTRAS_2`, with its records in `unofficial_pairs_2`. Each gets prices and evidence in the same turns as the official pair, five provisional lines that the critic, tactics, market and score agents review before the lock, news searches, team dossiers, a place in the outside panel's queue, a check of its prices, the watch at its lock and comparison prices after it. Each is graded and reviewed by itself. The official lock is always worked out first, and no pair can stop another. V64's private test follows only the first one. The extra research has not been shown to raise the chance of a hit.

| When (Sydney) | What | Official? |
| --- | --- | --- |
| From 7 days before | `v65_week` keeps a favourite pair for each day. The agents collect both teams' histories, meetings, absences, prices and news | No. It can change |
| 6 pm to 9 pm two days before (30 to 54 hours before kickoff) | `v65_early` compares every match of the day and names the pair | Yes, the matches |
| Midnight at the start of the match day | The five scores lock with the prices of that moment | Yes, the scores |

1. **What is compared.** Every listed match of the day between senior first teams with at least three bookmakers' exact-score prices that passed the ordinary price limits when they arrived (at most 16 hours before the naming). The 14 matches with the most concentrated prices are worked out in full by V63 and V64.
2. **Which pair.** The highest chance of five lines times both reliability discounts. Four different teams, at least 5%, at least four matches worked out. The two kickoffs may be any time apart on that day. If too few bookmakers have published by 9 pm it is tried again every ten minutes until the day begins.
3. **The scores are not fixed then.** They lock through `V61_OWNER_LOCK.md`. The page shows provisional scores until then and says so. The floor of 5% applies again at the lock.
4. **Nothing is swapped.** A name is written once. It is withdrawn, with the reason, only when a match is called off or moved, when the scores could not be locked before the deadline, or when this is switched off. The day then goes back to the automatic rule, 25 to 20 minutes before a kickoff.
5. **One official decision a day**, as before. Every new favourite is saved once in `data/zz_agents/v65/weekly/`, so early choices can be compared with later ones.

**How early are there prices?** Until 28 December this document said exact-score prices are rarely offered earlier than two days before a match. That was wrong: the app had not asked. A check of all leagues on 28 December found three or more bookmakers for 60 matches of the known leagues one day ahead, 21 two days, 3 three days, 28 four days, 57 five days and 24 six days ahead. Low-scoring leagues such as Egypt, Algeria and Tunisia are often priced only one or two days before. A pair fixed a week ahead would miss them, so the final choice waits until two days before.

Several days ahead bookmakers often update a match less than every six hours, so its lists fail the ordinary age limit. A **favourite** may then be estimated from exact-score prices alone, with a discount, and the page says so. The official choice never does that.

**Why the scores wait.** On 476 finished matches (15 days) a V63 forecast made about 30 hours ahead had 0.012 more log loss than one made an hour ahead (95% range -0.005 to +0.027). That is more than V65 gains over V63.

**What it is worth.** On 15 earlier days the best pair of the whole day had an average estimate of 12.8% and the automatic rule's pair 10.2%. The real hits were 1 and 3 of 15, far too few to show a difference in either direction. A higher estimate is not proof of a higher hit rate, and on most days no line comes in. `v63_study` keeps comparing each named pair with the pair the app's rule would have taken at the same moment.

| Do this | Effect |
| --- | --- |
| Repository variable `V65_EARLY` = `off` | The next agents run withdraws open names. Undecided days use the automatic rule |
| `data/v65/early.json` with `"mode": "off"` | The same, by commit |
| V65 itself switched off (see below) | No names either |

For the naming the collector asks once per league page, at most 20 a cycle and 150 a day of its 600, and never uses the last 150. The week ahead has its own limit of 240 requests a day, stops when the account has used 60% of its day, and never runs with priority.

## Correction, evening of 28 December 2026: what V65 was fitted and graded on

A lock's price grid is the plain middle value of the accepted bookmaker lists. The fit below and the register's first rows used the website forecast's price grid, which is smoothed and about 4% away from it. Checked on ten locked matches: the lists give the locked grid exactly in the six locked at their match's own cutoff, the smoothed one in none of the ten.

* **No pick was affected.** Every lock used the right prices. The weights stay 65/35.
* **The register and the weekly refit now use the lock's own prices.** Rows from before are kept as `earlier_inputs` and are not compared. A match whose prices a lock would refuse is not registered.
* **On the right inputs** (528 matches, 7 days) V65's 65/35 is ahead of V63 by +0.0046 per match, range +0.0024 to +0.0076. V64 alone is ahead of V65 by +0.0059, range +0.0023 to +0.0105. With 19 and 20 December included the second range contains zero. The five likeliest scores came in equally often, 276 of 528 for both.
* **A challenger with 60% V64** was fixed that evening. The scoreboard compares it on fresh matches only. It decides nothing.

Six new ideas, the capped prices of some bookmakers and the accuracy of V65's estimates on low-scoring matches: [research/v65/INPUT_CHECK.md](research/v65/INPUT_CHECK.md).

## What the weights rest on

The numbers of this section were made with the smoothed price grid, see above.

| | |
| --- | --- |
| Training | 1,275 matches, 13 to 27 December 2026. Results known by 28 December 01:03 UTC |
| Tested on | 1,039 matches on 9 days, each day with weights from earlier days only |
| Gain on V63 per match | +0.0009 log loss, 95% range +0.0004 to +0.0016 |
| Against V64 alone | -0.0020, range -0.0044 to +0.0012. V64 alone had the lowest log loss |
| Against prices alone | +0.0024, range -0.0001 to +0.0044 |
| 440 test doubles | V63 25 hits, V64 28, V65 27, prices 28. About 29.5 were expected for each |
| V64's share when days are drawn again | 10% to 70% |

Two forms were tried in a fixed order. The first (log-linear) failed its rule, the second (linear) passed. The days had been looked at before. This makes the test **exploratory**. On average the combination moves 0.6% of the chance mass and shares 4.9 of 5 lines with V63, so a large change in hit rate cannot be expected.

Full tables: [research/v65/REPORT.md](research/v65/REPORT.md). Rules written before scoring: [research/v65/protocol.json](research/v65/protocol.json).

## Switch and rollback

| Do this | Effect |
| --- | --- |
| Repository variable `V65_ENGINE` = `off` (Settings, Secrets and variables, Actions, Variables) | The next agents run decides undecided days with V63. No commit needed |
| `data/v65/switch.json` with `"mode": "off"` | The same for the agents and the website, by commit |
| Revert the release's merge commit | Also removes the new agents and page parts |

A decided day keeps its record in every case. Never delete files in `data/zz_agents/exact_five_big/decisions` or `data/zz_agents/unofficial_pairs/decisions`. New weights need a reviewed pull request that replaces `data/v65/weights.json` and keeps the old file in `data/v65/weights/`, so older records can still be checked.

Only `zz-pairs` writes decisions. It creates the day's file once. A second writer finds the file and stops.

## Ten agents

| Agent | New work |
| --- | --- |
| zz-data | unchanged |
| zz-scores | keeps the register: V63's, V64's and V65's grids of every frozen match, written before kickoff |
| zz-pairs | follows a favourite for each day of the coming week and names the official pair two days ahead; V65 decision and preview; the pair V65 would choose alone, kept private |
| zz-audit | works every V65 decision out again with separate code; compares V63, V64, V65 and prices; reviews wins, losses and skips |
| zz-design, zz-news | unchanged |
| zz-update | checks that the switch, weights and registration agree and which outside services answer |
| **zz-tactics** | score effects, chance creation, formations, 40,000 seeded simulations a match |
| **zz-market** | prices at 48 h, 24 h, 12 h, 6 h, 3 h, 120, 60 and 30 minutes for five markets; after a lock for the audit only |
| **zz-critic** | what the five lines need, the one event that ends all five, the strongest contrary source. It cannot change a line |

Each job leaves a report in `data/zz_agents/findings/`: job, version, sources, times, observations, confidence, actual influence, errors, requests, cost when known and next action. An optional agent that fails never holds up a lock.

## Feature inventory

Live means it can change a V65 score or decision. Research means it is computed, saved and shown or compared, with weight 0.

| Capability | From | In V65 | Test | Status |
| --- | --- | --- | --- | --- |
| Match model on history, Elo, form, head to head, xG | V63 (V58) | `v63_double` inside `v57_big_five.select` | `test_v63_*`, `test_v57_*` | Live |
| Exact-score price consensus, three bookmakers, 6 h and 90 min limits | V63 | `v62_prices`, `v63_evidence` | `test_v62_prices`, `test_v63_checks` | Live |
| Validated player adjustment | V63 | V58's own rule, unchanged | `test_zz_agent_players`, `test_v63_baseline` | Live when its data exist |
| Readiness, freshness and identity checks | V63 | nested `v63_reference`, checked by `v65_double.unwrap` | `test_v65_engine` | Live |
| Reliability-weighted choice of the two matches | V63 | same ranking; floor must hold on V58, V63 and V65 | `test_v65_engine`, `test_v57_*` | Live |
| Pair chosen by V65 alone, 30 to 54 hours ahead | new | `v65_early`, locked by `v61_owner_lock` | `test_v65_early` | Live from 30 December 2026 |
| Favourites and research from a week ahead | new | `v65_week`, `v60_ahead`, `zz_agent_matches`, `zz_agent_news` | `test_v65_week` | Research |
| Owner's pair, midnight lock, unofficial pair | V61, V63 | `v61_owner_lock`, `unofficial_pair` | `test_v61_owner_lock`, `test_unofficial_pair`, `test_v65_engine` | Live |
| Bayesian attack and defence, opponent, league, venue, uncertainty | V64 | `v65_adapters` calls `v64_model` | `test_v64_model`, `test_v65_model` | Live, 35% share |
| Shots on target and measured xG in the strengths | V64 | same | `test_v64_model` | Live where measured |
| Negative binomial goals with Dixon-Coles correction | V64 | same | `test_v64_model` | Live, 35% share |
| Shin margin removal, price-made and team-made estimates apart | V64 | same; each part saved in the record | `test_v64_model` | Live, 35% share |
| 10,000 combinations, five distinct lines | V64 | `v65_model.lines` | `test_v65_model` | Live |
| Shared weakness of the five lines | V64 | `zz_agent_critic` | `test_v65_agents` | Shown, no effect |
| V64's own private shadow and comparison | V64 | `v64_worker`, unchanged | `test_v64_*` | Runs on |
| Windows of 5, 10, 20, 50 matches, venue, similar opponents, finishing, corners, promotion, rest, congestion, head to head, late goals | new | `v65_research` | `test_v65_research` | Research. None of 18 helped beside V65 |
| Dependence between the two matches | new | `v65_train.dependence` | `test_v65_research` | Research. Worse than independence |
| Score effects, chasing, protecting a lead | new | `v65_state`, `zz_agent_tactics` | `test_v65_agents` | Research. Real, but no proven gain for the grid |
| Price movement | new | `zz_agent_market` | `test_v65_agents` | Research. No gain |
| Real quoted price against the model | new | `zz_agent_market.pricing` | `test_v65_agents` | Research. Never part of a choice |
| Injuries, line-ups, news | V63, V64 | shown; tested against the same forecast without them | `test_zz_agent_news`, `test_v64_comparison` | Research |
| Outside AI forecasts | panel | `v65_panel`, bound to the pair's two matches and cutoff | `test_v65_agents` | Research. Never a vote on a line |

## Outside AI services

The panel of outside services asks about V65's two matches first. If they have no record in the older V8 study, which covers fewer leagues, `v65_panel.py` gives the services the project's own stored facts: form, meetings, rest, players, line-ups, bookmakers' result prices and what is missing. They never get an engine's scores or lines, or text found on the web. A match is asked about once, inside the panel's existing two places per run and its six-hour rhythm. The answers are in `data/llm_research/v65`, have weight 0, and count for a pick only if they arrived before its cutoff.

## Register and criteria, fixed on 28 December 2026

* **Compared:** V63, V64, V65 and exact-score prices, on the same matches and moments. Official and unofficial pairs have separate tables. The pair V65 would have chosen alone is a third, private study.
* **First review:** 28 days and 400 matches.
* **A claim that V65 is better needs** 60 days, 60 settled doubles and 1,000 matches, a 95% range above zero after correction for the compared engines, and the same answer from zz-audit's separate code.
* **New weights need** earlier results only, 28 fresh days with a range above zero, an independent reproduction and a reviewed release.
* **Rollback triggers:** a record that fails its own check; a grid that is not a distribution; a second record for one day; V65 behind V63 by 0.01 per match after 200 fresh matches with the range below zero. A trigger opens an issue for a person. Nothing switches by itself.
* Previews, replays, voids and skipped days never count. Ranges draw whole Sydney days again.

`data/zz_agents/v65/scoreboard.json` holds the running tables. The weekly job `v65-research.yml` only writes candidates.

## Repairs after the audit of 28 December 2026

No weight, line rule, price limit or saved decision changed. Each repair has a test in `tests/test_v65_repairs.py` that failed before it.

| What was wrong | Now |
| --- | --- |
| V64's training read price lists that every lock refuses | The lock's own check decides. For finished days of the archive, which hold no receipt times, the bookmaker's own six-hour limit is checked |
| A result counted as known 135 minutes after kickoff | It counts from the moment it was received. The guess stays only where no time is stored, and is counted |
| The same two teams under another fixture number could take the place of the match V65 had named | The named number must stand. Otherwise the name is withdrawn with the reason and the day goes back to the automatic rule |
| V64's 45 seconds were checked before a match was worked out, not after | The lock waits until the deadline and no longer. A later answer is refused and the match keeps V63's grid |
| Training stopped with a division by zero when nothing came before a day | Equal shares, which is what the fit pulls towards |
| An outside AI answer still counted after the kickoff had changed | It counts only for the kickoff it was asked about, and the services are asked again |
| The research rule "at least one away win" lost the first match's line when the second one got its own | The likeliest five lines that meet both |
| Picks made without V64, or by V63 while V65 was off, were missing from the tables | `issued` in the scoreboard counts every issued pick. The comparison of the four engines stays apart |
| The engine's name reached the page's week list, which kept the project's tests red | The page gets "full" or "prices" |

The replay on corrected inputs: [research/v65/CORRECTED_REPLAY.md](research/v65/CORRECTED_REPLAY.md).

## Known limits

* Most days lose. Five lines cover about 6% to 14% of a pair's chances. Nothing found brings that near 70%.
* The gain over V63 is small and comes from days that had been looked at before.
* The share of V64 is uncertain, between 10% and 70% when days are drawn again.
* The two matches are treated as independent. A shared goal climate, fitted on earlier days, made 381 later pairs worse (-0.011 per pair, range -0.018 to -0.005), so it has weight 0.
* Goal minutes exist for only 260 matches. Effects after 60 or 75 minutes, first goals and red cards cannot be measured by themselves yet.
* Not collected by the provider or this project: set-piece and counterattack splits, big chances, coaches, the bench, the quality of a replacement, weather.
* The provider has no injury list and no match statistics for many small leagues. The page names what is missing for each match.
* Confirmed line-ups usually arrive after a midnight lock and often after the automatic one.
* GitHub can start scheduled runs late. The agents therefore run almost without a pause and start their own next run.

## Check it

```
python -m pytest -q tests/test_v65_*.py
python v65_train.py --study --out /tmp/v65
python zz_agents.py --status
```
