# V63 repair, 26 December 2026

V63 stays the official engine: half match model, half bookmaker prices, five lines, one pick a Sydney day. This is a repair, not an upgrade. **No change here is shown to raise the hit rate.** No old decision, result or registration was edited.

Audit baseline `1519b898`, built on `e55c638`. The code is the same in both.

## The three picks, worked out again

| Sydney day | Estimated | Real scores | Rank among all pairs | Result |
| --- | --- | --- | --- | --- |
| 24 Dec | 6.57% | 0-1 and 1-0 | 5 | Won |
| 25 Dec | 10.67% | 2-3 and 2-0 | 192 | Lost |
| 26 Dec | 8.38% | 0-0 and 0-0 | 14 | Lost |

V63 has won one of three. The official series from 22 December is one of four, because it includes V58's loss. The Tunisian pair of 26 December is unofficial and counts in neither. Moving the bookmaker share from 0% to 100% recovers neither loss (ranks 191 to 195 and 13 to 17).

**Stale prices did not cause a loss.** All six matches were rebuilt from the archive with the new rule. Every grid came out the same.

## What was wrong

| Finding | Kind | Where | Repair |
| --- | --- | --- | --- |
| Win/draw/win, totals and both-teams-to-score prices up to 48 hours old could move the scores, while the lock refused exact-score prices older than 6 hours or downloaded over 90 minutes ago | Verified gap. No case among the six matches | `v47_pro_five.candidate`, `v54_goals.at_lock`, `v52_xg_totals.totals` | One rule for all of them: `v63_inputs.py` |
| Injuries named API-Football as source although it has no injury feed for the league. The 1.0 share read like complete evidence | Verified, all six matches | `v52_live.data_sources` | A supplier is named only for usable data. `input_states` gives request, receipt, coverage, state, use and weight |
| "Not adjusted for goals" on a leg whose match forecast was already adjusted | Verified, four of six. The adjustment itself was made once | `v56_double.leg` | The stage is named: `v63_evidence.goal_stage` |
| The match with fewer stored parts was always collected first, and on a tie the same one | Verified in code. Partly hidden in production by another collector | `v59_owner_pair.prepare` | Turns, due times and growing waits (10 minutes to 3 hours) for a part that never answers |
| An unadjusted match forecast was never compared with its own base | Verified weakness. No stored record fails it | `v62_official.engine_problem` | Compared to one millionth |
| The stored price grid was not worked out again | Verified weakness. No stored record fails it | `v62_official.sources_problem` | Rebuilt from the accepted prices |
| A pair with fewer than five possible scores was filled up with impossible lines | Isolated case, seen only with made-up grids | `v53_slate.five_of`, `v52_score_shape.five_lines` | No pick |
| The page showed only the download age (12 minutes), not the bookmakers' own (4 h 40 min) | Verified | `v56_official._prices`, `app.js` | Both ages, labelled |
| "Locks at midnight" although a midnight kick-off opens at 23:00 the evening before | Verified | `v61_owner_lock.decide` | The real opening and closing time |
| The page did not say that all five lines needed the same thing | Verified | `v63_double.concentration` | "What these five lines need", before and after the lock |
| Early news searches could use the whole day's allowance | Verified: 48 of 48 used on 25 Dec | `zz_agent_news` | 16 of the 48 are kept for the last six hours |

## The input rule

A price counts when its answer is intact, belongs to this fixture and kick-off, and `bookmaker update <= download <= cutoff < kick-off`, with at most 360 minutes since the update and 90 since the download. It must be the bookmaker's newest list for that market. A suspended, faulty or withdrawn newer list ends the older one.

If a market is left with too few bookmakers, the model already defined without it is used, and the record says so. Each lock stores the accepted lists, the refused counts by reason, the weights that really applied and the first expiry. The writer and the audit work them out again from the archive.

The provider's price answer names no teams. The fixture list decides which teams, in which order, belong to a fixture id.

* **Starts with the Sydney day of 28 December.** The pair approved for the 27th locks under the rule it was shown with.
* **Switch**: set the repository variable `V63_INPUT_POLICY` to `off`. New locks then use the earlier rule and say so.
* Research and every older record keep their 48-hour window.
* Automatic days: each match forecast now also holds a clean copy beside V58's numbers. The website's match pages keep V58's numbers.

## Prediction weaknesses

1,119 matches frozen before kick-off, 13 to 26 December. Full tables: `research/v63/REPORT.md`.

* **0-0 is not underrated.** Expected 75.5, real 64. Raising it after 26 December would have made the forecasts worse.
* **1-1 leads the list in 725 of 1,119 matches because it is the likeliest score there.** It came in 91 times, 89 expected.
* **Lines that repeat one score did not do worse.** 15 hits against 10.5 expected, and 52 against 42.2 in the larger archive. A cap on repeats changes nothing measurable.
* **Eight ideas were tested day by day**, with 22 to 26 December kept apart: other bookmaker shares, zero-goal chance, low scores, attack and defence form, home and away form, slower or livelier matches, sharper scores, thin evidence. V63 was kept on all nine tested days for every one.
* **One open question.** In the larger archive a smaller share of exact-score prices was slightly better (+0.003 per match). On V63's own frozen matches V58 alone is ahead by only 0.0006. Not proven, so nothing changed.

The five lines are well calibrated: 107 hits in 1,691 replayed doubles, 108.2 expected. That is about 6%. **Most days lose, also when everything works.**

## Named against automatic pairs

From 28 December `v63_study.py` records, at the named lock's own cutoff and before kick-off, which pair the app's ranking would have taken, or why no comparison was possible. It also keeps the original V63 on the same two matches. Research only: written once, outside the official folders, never promoted.

Replays for 24 to 26 December were made after the results and do not count. The alternative of the 25th lost too. The other two have no stored result.

At one official double a day, 1,000 settled doubles need at least 1,000 days with a pick. V63's registered review (28 days and 1,000 doubles) is unchanged.

## Limits that remain

* No injury feed, player statistics or early line-ups exist for many of the chosen leagues. A lock near midnight cannot see line-ups. News searches are shown, never used in a score.
* Bookmakers in small leagues update rarely. On 24 and 26 December a later lock (60, 40 or 20 minutes before kick-off) would have been refused for old prices.
* Five final days with 214 matches are too few to prove a small gain or loss.
* The input rule has run on stored data and in tests, not yet in a live lock.
* A match forecast frozen before the merge has no clean copy, so an automatic pick needs matches frozen after it (about an hour).
* The provider does not mark suspended prices. The state is read if it ever does.

## Check it

```
python -m pytest -q tests/test_v63_*.py
python v63_research.py --archive
python zz_agents.py --status
```

## Release and undo

Merging the pull request is the release. The two loops start again by themselves, and the first lock under the rule is the one for 28 December. After it, check that the decision file has `"input_policy": "v63-inputs-1"`.

To go back, set `V63_INPUT_POLICY=off`. That is enough for the forecasts and needs no code change. Reverting the merge also works for named pairs: the older code accepted a test lock made under the new rule. An automatic pick whose clean forecast differs from V58's would show as failed under the older code, so prefer the switch. Never delete decision or registration files.
