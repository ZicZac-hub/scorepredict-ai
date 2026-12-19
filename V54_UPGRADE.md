# V54: every goal price, and truly every league

19 December 2026 (Sydney). Live by the owner's decision for picks locking from the deployment on, first official double 20 December. Nothing locked earlier changes: each lock keeps the layer that was in force at its cutoff, and all six official locks of 14 to 19 December still replay exactly.

## 1. The goal-line term

Exact-score lists carry a large bookmaker margin. Win / draw / win, over / under and both-teams-to-score carry 6 to 10%. The app stored all of them but used only over / under 2.5 and 3.5 beside the two others, through an independent Poisson fit.

`v54_goals` takes the newest single capture received by the cutoff, removes each bookmaker's margin with Shin's method, takes the median of at least three bookmakers per market, and fits one Dixon-Coles goals model to all of them (over / under 0.5 to 5.5). The V52 layer pools with that grid (`w_goals`).

Its weight is learned in `v52_model.production` on earlier settled days. The term is used only with at least 300 games on 5 days, and only while it lowers the log loss of held-out blocks of days. A game without those prices uses the layer fitted without the term.

| Walk-forward through the live code, refitted every day on earlier days | |
| --- | --- |
| Days the term was on | 8 (11 to 18 Dec), 793 games |
| Log loss before / after | 2.92214 / 2.92074 |
| Gain per day | +0.00153 (95% range +0.00031 to +0.00281), better on 6 of 8 days |
| Real score among the top five | 369 before, 372 after |

About 40 comparisons were made on the same games that day, so this is promising rather than proven. The effect on the five doubles is too small to measure yet.

## 2. Every league means every league

Since 20 December the official double may come from any league, but its pool was still the big games plus the 12 most predictable matches of the first fixture list. Leagues that only the second list covers (`v52_coverage`: Tunisia, Argentina's second tier, Ethiopia, Morocco and others) could not be picked. For 20 December that hid three of the four most predictable matches.

The pool is now the 40 most predictable eligible matches of both lists, big games besides (`widest_rows_at`). Their prices and evidence get the same last refresh before the lock. Evidence, bookmaker and certification rules are unchanged.

## Tested and not used

* Forcing the score chances to agree exactly with the goal markets: worse (-0.0069 a day).
* Other margin methods for the exact-score lists (Shin, equal standard errors, proportional): within chance, or worse.
* Leaving out 1xBet's exact-score list, the least accurate of nine: within chance, because the median already resists it.
* Dropping the team-history rule: looked better on older days only because histories were not collected then; identical picks on the last six days.

## 3. Repairs after the audit of 19 December

| Found | Repair |
| --- | --- |
| The search for leagues outside the first list had 400 requests a day. They were gone by 10:05 UTC on 18 December; prices then stood still, and its fixture list expires 12 hours after its last refresh | 800 requests, still only from verified spare room on the shared account, with the last 24 kept for the lists themselves (`v52_coverage`) |
| Only the official pair was priced again before its lock. On 19 December 25 of 102 matches locked on prices over six hours old | Every match is checked once in the hour before its own lock (`v54_prices`: own allowance of 600 requests, after the official pair) |
| A match moved to another day and marked "not started" again was asked for a final again and again until its new date (every few minutes for four hours, then hourly) | Void after two equal answers at least 30 minutes apart (`v47_worldwide.accept_void`) |
| 1xBet and Marathonbet publish the same over / under list on 68% of matches | A goal market needs three different price lists, from 19 December 09:00 UTC. All bookmakers still vote; no change in accuracy (+0.00014 a game, standard error 0.00021) |
| Leagues of the second list had no injuries, head-to-head or outside prediction | Its six most predictable matches a day get them |
| Jobs rebuilding the same summary reports at once stopped without publishing | The copy already on main is kept for those reports and the rest is published; a clash in any evidence file still stops (`scripts/rebase_keep_reports.sh`) |

No accuracy gain is claimed for these. Prices 3 to 24 hours old scored no worse than prices one hour before kickoff on up to 2,015 past matches.

Not repairable here: line-ups are published after the 60-minute lock, and small leagues often have no provider data at all. `V54_PRICE_CHECKS=false` switches the price checks off.

## Comparison and rollback

The slate arm `P_without_goal_lines` freezes, every day, the pair and five lines V52 would have picked without the term. The shadow protocol was amended before its first day to add it.

To switch the term off: set `MIN_GOAL_GAMES` in `v52_model.py` very high and let the research job refit, or revert the merge.
