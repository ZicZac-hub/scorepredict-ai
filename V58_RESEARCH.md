# Exact Five audit and worldwide experiment

V57 retains the official big-league pick. The audit now follows website_routing for doubles, checks V57 decisions against their registration and grades regulation scores from raw results. On snapshot b19e75d5 the rebuilt site and corrected audit both show 0/14 five-line hits and 1/14 ten-line hits. V52 is a challenger after 21 December 2026.

## Worldwide trial

The pairs worker runs the official task first. A separate research decision in data/zz_agents/world_shadow uses the first available 20–25 minute window, a maximum 20 minute gap and four distinct teams. It uses the existing evidence, pricing, player and reliability checks with a fixed zero extra market blend. Missing lineups are discounted. The audit worker reports verified hits, skips, pending, void, invalid and same-day comparisons under world_shadow in zz-audit.five_results. With no matched days the comparison is undefined. No additional provider calls or official fallback. Set ZZ_WORLD_SHADOW=false in the worker environment to disable. A delayed worker can miss the five-minute window.

## Reproduce the exploratory comparison

Run on a checkout with the archived data from b19e75d5.

    python v58_replay.py --as-of 2026-12-22T09:20:35+00:00

The replay checks 25 minutes before recorded prospective kickoffs and fixes the extra market blend at zero. It uses archived inputs, so missing snapshots, coverage changes and actual scheduling can change the result. Only dates with game archive directories enter the sample. It cannot establish prospective accuracy.

| Policy | Verified hits | No selection |
| --- | --- | --- |
| Big leagues | 0/5 | 4 |
| Worldwide with V56 lineup rules | 0/5 | 4 |
| Both lineups | 0/3 | 6 |
| Worldwide last call | 1/9 | 0 |

The 19 December Sydney replay matched line four, Telstar 2–0 Willem II and Patro Eisden 1–1 Excelsior Virton. The other eight worldwide last-call misses split evenly between one and both correct scores absent from the lines. No live win or accuracy improvement is established.

## Follow-up prompt

Work on ZicZac-hub/scorepredict-ai starting from the V58 audit branch. Preserve V57 and all frozen records. First verify the routing and reproduce the archived replay. Register two new research policies before collecting fresh results. Compare first eligible versus waiting for a stronger later pair using only fixtures and evidence known at decision time. Learn waiting thresholds on earlier Sydney dates with both finals received before each fold. Keep market and lineup checks identical across policies. Freeze one pair of four distinct teams and five unique joint scores per policy per day before kickoff. Never substitute a later result or optimise on the held-out period.

For each miss log both actual score ranks, joint rank, probability, lineups and price ages. Compare the frozen probability grids with a market-only baseline on identical pairs. Evaluate probability calibration, Brier score, same-day paired hits, calendar-day wins and skip rates with confidence intervals. Separate missing runs, voids, pending games and invalid records. Add regression tests for future data leakage, late runs, cross-midnight Sydney fixtures, duplicate teams and settlement corrections. Report exact sample sizes and uncertainty. Keep challengers separate from official predictions and require fresh independent validation before proposing any promotion.
