# What V68 took over, and the twelve known faults

Status words: **live** (runs on GitHub or the site today), **research** (runs, no say in a pick), **stopped** (kept, not running).

| Existing feature | From | Status | Affects the official pick | Research only | Known weakness | In V68 | Checked by |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Official exact five double | V65 | live | yes | no | Chooses from its own list of matches | Read beside V68, never changed | `test_v68_select`, `test_v68_site` |
| V63 match model with exact-score prices | V63 | live inside V65 | yes | no | A score nobody quotes gets almost no chance from prices alone | Through V65's own code | `test_v68_select` |
| V64 long-history engine | V64 | live inside V65 | yes | no | Empty injury answers were read as "nobody is out" | Through V65, repaired in #511 | `test_v68_known_weaknesses` |
| V65.1 private shadow | V65.1 | research | no | yes | Missed its timed checks | Repaired in #511 | `test_v68_known_weaknesses` |
| V66 football-only forecasts | V66 | research | no | yes | Knows no price, clearly less accurate | One of three engines, 0.4% | `test_v68_select` |
| V66 + Bookmakers | V66 | research | no | yes | Behind V65 on common matches | A benchmark beside each match | `test_v68_site` |
| V67 football and bookmaker engine | V67 | research | no | yes | Shares V65's bookmakers | One of three engines, 92.1% | `test_v68_select` |
| V67's adaptive trials and tracks | V67 | research | no | yes | Too few days yet | Left alone, not combined | V67's own tests |
| Ten ZicZac agents | V65 | live | yes, the audit | no | Doubled register rows could count twice | Left alone. V68 has its own 27 | `test_v68_agents` |
| Protected fifth line | V65.1, V65 | live | yes | no | One threshold, never compared live | Used, with eight others beside it | `test_v68_math` |
| Pair chosen early | V65 | live | yes | no | Asked "nothing left" while prices were missing | Chosen at the lock from every match | `test_v68_select` |
| Price archive | V24, V47 | live | yes | no | Prices run out before a lock | Same archive, plus one look before the lock | `test_v68_agents` |
| Injuries, line-ups, players | V51 | live | small | no | Many leagues have no list | Shown with its real state | `test_v68_agents` |
| Measured shots and expected goals | V51, V66 | research | no | yes | Few leagues | Shown with the number of matches, never filled in | `test_v68_agents` |
| Outside AI panel | V52 | research | no | yes | Three services have key or billing faults | Asked about V68's pair, weight zero | `test_v68_ai` |
| Sportmonks expected goals | V52 | research | no | yes | Five leagues | Left alone | its own tests |
| Owner's own pair | V59 | live | no | no | | Left alone on the site. V68 writes its own five for it and for the official pair | `test_matchday_site`, `test_v68_pairs` |
| Win, draw or lose and single games | site | live | no | no | | Left alone on the site | `test_matchday_site` |
| CSV export, dates, archive | site | live | no | no | | Kept. V68 has its own CSV | `check_website.py` |
| Private access and chat helper | site | live | no | no | | Kept as it is | `test_matchday_site` |
| History archive and database | archive | live | no | no | | V68's records added | `test_v68_database` |

## The twelve known faults

| Fault | What was found | Where it was repaired |
| --- | --- | --- |
| 1. V65.1 missed its timed checks | Seven runs in about 60 hours | #511: the run stays until the next check |
| 2. V64 read unsupported injury answers as "nobody is out" | Confirmed | #511: `team_news` says whether the provider lists the league |
| 3. V65's page used a wrong evidence label | Confirmed | #511: `v65_site.py` |
| 4. The price collector could say nothing was left | Confirmed | #511: the true rest and the used allowance |
| 5. Doubled register rows | 177 rows, 177 matches: none today, but nothing prevented it | #511: counted once |
| 6. V65's shortlist | Confirmed. More matches gave better pairs in the replay | V68 compares every match. V65 is unchanged |
| 7. Missing injury lists change the ranking | Confirmed, and not supported by results | V68 takes nothing off. V65 is unchanged |
| 8. A second evidence discount | Open PR #509 | Not merged, not used. The owner decides |
| 9. A single registered forecast had another moment than the official one | Confirmed | V68 compares only answers with one common cutoff |
| 10. Exact-score prices can give a score no chance | Confirmed: log loss 2.99 against 2.86 | V68 combines whole grids, never those prices alone |
| 11. Lines that all need one event | Confirmed | Shared risks are measured for both matches. The issued five cover both teams, ten ways are counted |
| 12. Too few common matches in old comparisons | Confirmed | Every match all three engines answered is counted once, with whole days redrawn |
