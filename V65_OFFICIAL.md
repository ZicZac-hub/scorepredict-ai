# V65, the official Exact Five Double engine

V65 decides the official five and the separately labelled unofficial five for every Sydney day from **29 December 2026** that no engine had decided before. The owner ordered this release on 28 December 2026. **Better accuracy than V63 is not proven.** Its performance is under evaluation, and the page says so.

V63 and V64 go on beside it, unchanged and read-only, on the same matches at the same moment. Every earlier decision keeps the engine that made it.

## How a pick is made

1. **V63 runs exactly as before.** Owner's pair, eligibility, price checks, reliability ranking, the 5% floor, the decision window and one decision a day are V63's own rules. Its complete lock is stored inside the V65 record as `v63_reference`.
2. **V64 answers for the same two matches at the same cutoff.** It works from its own team strengths, goal model and margin removal. It gets 45 seconds.
3. **The two complete 11 by 11 grids are combined** as `0.65 x V63 + 0.35 x V64`. The weights are frozen in `data/v65/weights.json`. They were fitted, not chosen.
4. **The five likeliest of the 10,000 exact score pairs** are the five lines. The two matches are treated as independent. No rule adds high scores or limits repeats.

If V64 has no answer for a match, that match keeps V63's grid and the record says **degraded** with the reason. If a mandatory V63 check fails there is no pick. The day is then recorded as skipped with the checks that failed.

V63 and V64 read many of the same bookmakers, so their agreement is not independent evidence. The combination is a weighted mean, not a product, and each record lists the shared bookmakers.

## The two matches are named a day ahead

From **30 December 2026** V65 names the day's two matches itself, 24 to 48 hours before they start (owner, 28 December 2026). `v65_early.py`, job `zz-pairs.early_pick`.

1. **When.** The naming of a Sydney day opens at midnight Sydney at the start of the day before. It happens when the price collector has asked for every league of that day, at the latest three hours later, and is tried every ten minutes until the day itself begins.
2. **What is compared.** Every listed match of the day between senior first teams with at least three bookmakers' exact-score prices that pass the ordinary price limits at the moment they were stored (not older than 16 hours at the naming). The 14 matches with the most concentrated prices are worked out in full by V63 and V64.
3. **Which pair.** The highest chance of five lines times both reliability discounts. Four different teams, at least 5%, at least four matches worked out. The two kickoffs may be any time apart on that day.
4. **The scores are not fixed then.** They lock at midnight Sydney of the match day, with prices of that moment, through the lock the owner's named pairs use (`V61_OWNER_LOCK.md`). The page shows provisional scores until then and says so. The floor of 5% applies again at the lock.
5. **Nothing is swapped.** A name is written once. It is withdrawn, with the reason, only when a match is called off or moved, when the scores could not be locked before the deadline, when the owner names another pair, or when this is switched off. The day then goes back to the automatic rule, 25 to 20 minutes before a kickoff.
6. **The owner's own pair always comes first**, and a day still has one decision.

**Why not a week ahead.** Bookmakers' exact-score prices are rarely offered to this app earlier than two days before a match. Of 1,275 stored matches about 40 had them more than 48 hours ahead. A pair without them cannot be compared.

**Why the scores wait.** On 476 finished matches (15 days) a V63 forecast made about 30 hours ahead had 0.012 more log loss than one made an hour ahead (95% range -0.005 to +0.027). That is more than V65 gains over V63.

**What it is worth.** On 15 earlier days the best pair of the whole day had an average estimate of 12.8% and the automatic rule's pair 10.2%. The real hits were 1 and 3 of 15, far too few to show a difference in either direction. A higher estimate is not proof of a higher hit rate, and on most days no line comes in. `v63_study` keeps comparing each named pair with the pair the app's rule would have taken at the same moment.

| Do this | Effect |
| --- | --- |
| Repository variable `V65_EARLY` = `off` | The next agents run withdraws open names. Undecided days use the automatic rule |
| `data/v65/early.json` with `"mode": "off"` | The same, by commit |
| V65 itself switched off (see below) | No names either |

The collector asks for these prices once per league page, at most 20 a cycle and 150 a day of its 600, and never uses the last 150.

## What the weights rest on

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
| zz-pairs | names the pair a day ahead; V65 decision and preview; the pair V65 would choose alone, kept private |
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
| Pair named a day ahead by V65 | new | `v65_early`, locked by `v61_owner_lock` | `test_v65_early` | Live from 30 December 2026 |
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
