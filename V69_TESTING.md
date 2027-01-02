# V69, the "average of four" testing engine

V69 makes at most one test card for each Sydney day: two matches, four different teams, five exact-score lines. **V65 stays the official engine.** V69 writes only below `data/v69`. It sends no request to a provider, an AI service or Telegram and has no key for one, so it cannot spend anything.

Most cards lose. At the odds that were measured, the cards are expected to lose money over time.

Page: `https://ziczacscorepredict-ai.streamlit.app/?view=v69`

## The card

- **Model.** The equal average of four football forecasts: Claude's ratings, V64's strength model and Gemini's fading strength model, each with the score atlas, and the fading model without the atlas. The model and the atlas are frozen. Their checksums are in `v69_config.py` and `data/v69/settings.json`, and another file is refused.
- **Results only.** Prices, injuries, line-ups, head-to-head records and AI opinions have no weight. Odds decide one thing: can the card be bet on?
- **Lines.** The five likeliest. Never a sixth line or a second card.
- **Bet on.** The card is the likeliest pair for which one bookmaker of the owner's list prices all five lines.
- **At least 10%.** The five lines need a stated chance of 10.00% or more together (owner, 2 January 2027, before the second card). When the likeliest pair that can be bet on has less, no other pair reaches it either, and there is no card that day. The reason names the pair and its chance. Until 4 am V69 looks again every ten minutes, as on every night without a card: odds that arrive late can still make a likelier pair possible. The best pair of every league that is saved for research is then the one of the midnight look, as on a day with a card.
- **Leagues.** Only matches of the leagues in the owner's list can be on the card (owner, 1 January 2027, before the first card). The list began with 40 well-known competitions that a Bet365 account in Australia should show. On 2 January 2027 the owner added five leagues that he sees in his own account: Algeria Ligue 1, Egypt Premier League, Morocco Botola Pro, South Africa Premier Soccer League and Tunisia Ligue 1. They count from the 3 January 2027 card on. The model and every forecast stay as they are.
- **Saved beside it.** The best pair of every league, priced or not, marked "research only, not a card". It is graded and counted apart.

## A day, in Sydney time

| When | What happens |
| --- | --- |
| 6 pm to 11 pm the evening before | A preview every hour, "not locked, can change" |
| 11 pm | A full look. Sealed now if the chosen card has a match before 1 am |
| Midnight | Otherwise a full look with what had been received by midnight, then one card is sealed |
| Until 4 am | After a look that failed or found no card: again every 10 minutes. Both matches start at least one hour later |
| 4 am | Still nothing: "no card" is sealed with the reason. It is never filled in later |
| After both matches | The card is graded from the repository's verified 90-minute scores |

Before a card is sealed: at least 4 usable matches, both fixture lists of the day at most 16 hours old, the newest stored result at most 24 hours old, both matches still "not started" with the same teams and kickoff, the odds at most 12 hours old, and all five lines still in the bookmaker's newest list. A match whose kickoff time the provider has not fixed yet is not "not started".

Some points that are easy to miss:

- **The full hour counts.** The looks at 11 pm and at midnight use what had been received by 23:00:00 and 00:00:00. So a match at exactly midnight can be on the 11 pm card. A look that starts less than 10 minutes late still stands for the full hour. A later one stands for its own moment. Nothing is sealed later than 45 minutes before the first kickoff, or after 4 am.
- **Many cards can lock at 11 pm.** Midnight in Sydney is the afternoon in Europe and Africa, where many matches start. With every league that was so on 21 of 41 replay days, with the chosen leagues on 3 of 39. The Bet365 test in the table below used the odds at midnight. So live cards can differ from the measured ones.
- **Two fixture lists.** A Sydney day lies in two of the provider's dates. Both lists must be fresh.
- **The job did not run.** When V69 was off or its job did not run until 4 am, the day is sealed as "no card" with that reason at the next pass.
- **A damaged record** is never shown, graded or replaced. `--check` reports it.

## The figures on the card

| Figure | Meaning |
| --- | --- |
| Stated chance | The chance of the five lines together, from the average of the four forecasts |
| Win rate needed to break even | The sum of 1/odds. It assumes more money on the lines with shorter odds, so that every line pays the same |
| Expected return per $100 | With the same stake on each of the five lines. The paper record uses equal stakes too |

With equal stakes the break-even rate can differ a little from the one on the card.

## What was measured before the start

These tests were made with every league, before the list of leagues came. **Cards from the chosen leagues win less often and pay more when they win.** In a replay with the live rules and real Bet365 odds, 19 November to 31 December 2026, 3 of 39 cards won (7.7%), stated 8.1%, needed 9.4% to break even, about $90 expected back per $100. With every league the same replay gave 6 of 41, stated 12.5%, needed 14.5%, about $89 expected back. The best pair of the day in 2026 without looking at odds: 66 of 365 with every league, 21 of 305 with the chosen leagues. None of this is enough to show a difference in profit.

| Test | Result |
| --- | --- |
| All leagues, three replay periods | 1,334 of 8,469 cards won (15.8%) |
| 1 January to 18 November 2026, all leagues | 53 of 320 (16.6%) |
| Same period, leagues where the provider lists prices | 43 of 297 (14.5%) |
| Real Bet365 odds at midnight, 19 November to 31 December 2026 | Card on 41 of 43 days, 7 won, stated 11.4%, needed 13.4% to break even |

**With the 45 leagues and the 10% limit of today expect about 12 to 14 winning cards in 100**, and still a loss of about $13 per $100. Without the limit it was 10 to 12, and a loss of about $11. With the first 40 it was about 7. In a replay of those 40 of 2025 and 2026 without odds 41 of 579 cards won (7.1%), stated 10.2%, and the longest losing run was 64 cards. So the stated chance was too high for that list. In the Bet365 test of every league each $100 staked was expected to return about $72 to $88. Seven wins is too few to show a profit. These are replays. They are never counted as live results.

`python research/v69/check.py --replay` repeats the second row: 320 cards, 53 won, 320 identical. It uses the results that are stored today, so an old result that a collector adds later can turn a day on which two pairs were almost level. That happened on 1 January 2027: three results of July 2024 arrived (matches 1232388, 1232393 and 1232402), and 28 October 2026 took its second-best pair (13.453% against 13.450%), which won. The replay then gave 54 won and 319 identical, and without the three results exactly 53 and 320 again. The model and the measured numbers stay as they are.

### Why five leagues were added

The first list held V69 back: it left out most low-scoring leagues. `python research/v69/leagues.py --add 186,233,288,202,200` repeats this table. Same model, 1 January 2025 to 1 January 2027, without looking at odds:

| Leagues | Cards won | Stated | On the same days |
| --- | --- | --- | --- |
| The first 40 | 41 of 579 (7.1%) | 10.2% | |
| and Algeria Ligue 1 (186), Egypt Premier League (233), South Africa Premiership (288) | 72 of 600 (12.0%) | 11.8% | 40 days gained, 13 lost |
| and Tunisia Ligue 1 (202), Morocco Botola Pro (200) | 78 of 613 (12.7%) | 12.4% | 50 days gained, 19 lost |

The leagues were proposed after a look at 2026. 2025 alone says the same: 22 of 289, 37 of 302 and 38 of 303. The table was worked out on the morning of 2 January 2027. By the afternoon 408 older results had arrived, two almost level days of 2025 took another pair, and the last row became 76 of 613 (12.4%), 48 days gained and 19 lost, longest losing run 44 cards. The first row stayed. With stored Bet365 odds from 19 November 2026 to 1 January 2027 it was 2 of 38, 3 of 40 and 5 of 41, too few to prove anything, and the expected return stayed at about $87 to $89 per $100. The owner confirmed on 2 January 2027 that his Bet365 account shows all five, and they were added that day.

### What the 10% limit changes

The owner asked on 2 January 2027 for four changes. Each was tried alone and all four together on 2026, by rules that were written down first: the 10% limit, a correction by recent form, home and away form, head-to-head results and players, a cross-check with the other versions, and a rule that both teams must win in at least one line of each match. Only the limit raised the share of cards that win: with the 45 leagues 38 of 260, against 41 of 324 without it. All four together won 25 of 213 cards, and V69 as it was won 32 on those same days.

`python research/v69/leagues.py --least 10` repeats this table for today's 45 leagues, 1 January 2025 to 1 January 2027, without looking at odds:

| Stated chance | Cards won | Stated | 2025 | 2026 |
| --- | --- | --- | --- | --- |
| 10% or more | 69 of 494 (14.0%) | 13.4% | 32 of 242 | 37 of 252 |
| below 10% | 7 of 119 (5.9%) | 8.3% | 4 of 61 | 3 of 57 |

The one card of 1 January 2027, below 10% and lost, stands only in the first column. The limit takes weak cards away. It makes no card better, and the cards that stay pay less. With stored Bet365 odds from 19 November 2026 to 1 January 2027, one look at midnight, it left 17 cards on 44 days instead of 41: 2 won, stated 12.2%, needed 14.6%, about $87 expected back per $100, against 5 of 41, needed 12.0% and $89 without it. That is too few to prove anything.

The limit is `LEAST_CHANCE` in `v69_config.py` and stands in the sealed rules. Another limit is another version: new code and newly sealed settings. Locked cards keep the rules they were made with.

## The record, and when V65 may be replaced

- **Won** only if both real scores stand on the same line. Otherwise lost, pending or void. A postponed, cancelled or abandoned match makes the card void, also when only the shared archive (`data/v47_pro_five/void`) knows it so far. So does a kickoff that moved by more than 30 minutes, as in the repository's other records.
- **Counted:** wins per settled card, and wins per 100 scheduled days with every void day and every day without a card included.
- **On paper:** $100 a card in five equal stakes at the sealed odds, the return per $100 and the longest losing run.
- **Beside V65 and V68:** only the Sydney days on which both cards are won or lost. Days only V69 won against days only the other won, with an exact paired test and a 95% interval of the gain. V65's and V68's card of a day is opened only after V69's own card of that day is sealed and settled.
- **First review** after 100 settled V69 cards. V65 may be replaced only if the 95% interval of V69's gain lies entirely above zero and the owner approves it. If V65 wins 10% and V69 wins 14%, it takes about 1,000 days with both cards to show that. With the 10% limit V69 has no card on many days, so it takes longer: in the Bet365 test it had 17 cards in 44 days.

These rules are sealed in `data/v69/protocol.json` before the first card.

## Change the bookmakers

On GitHub: Actions, "V69 testing engine", "Run workflow", write the names into the field (for example `Bet365, Unibet`), "Run workflow". The names are checked against the stored odds. When a name is not known nothing is changed, and the run lists the names that can be used. The new list counts from the next look on. A locked card stays.

On a computer: `python v69_worker.py --bookmakers "Bet365, Unibet"`, then commit `data/v69/settings.json`.

Do not edit `data/v69/settings.json` by hand. It is sealed, and V69 stops when the seal is broken.

## Change the leagues

`python v69_worker.py --leagues "39, 40, 41"` with the whole new list, by the provider's numbers, then commit `data/v69/settings.json`. `data/v69/settings.json` holds the list with numbers, countries and names. A number that is not known is refused. The new list counts from the next look on. Between 6 pm and 11 pm the preview is made again with the next pass. A locked card stays.

## Switch it off, or take it back

1. At once: set the repository variable `V69_ENGINE=off` (Settings, Secrets and variables, Actions, Variables), then press Actions, "V69 testing engine", "Run workflow" once. That short run stops the job that is going on. Without the press the next timer run does it, and GitHub's timer can be hours late. While the variable is off, only these short stop runs start.
2. By commit: `{"mode": "off"}` in `data/v69/switch.json`. It counts from the next pass, about 5 minutes. The page then says that V69 is off. It cannot see the repository variable.
3. Completely: revert the pull request. Nothing else depends on it.

Saved records stay in every case, and V65 to V68 go on unchanged. Days on which V69 was off get "no card" when it is switched on again, and they count as scheduled days.

## Files

| File | Does |
| --- | --- |
| `v69_model.py`, `v69_atlas.json` | The maths and the frozen score corrections. Not to be changed |
| `v69_data.py` | Reads stored results, fixture lists and odds |
| `v69_config.py` | Switch, places, times, sealed settings, write-once saving |
| `v69_worker.py` | The looks, the seal, publishing, `--check`, `--status`, `--bookmakers` |
| `v69_results.py` | Grades, record, comparison |
| `v69_site.py` | The page |
| `.github/workflows/v69-testing.yml` | Keeps it running. A pass every five minutes, and at every moment of the table above |

Saved below `data/v69`: `settings.json`, `protocol.json`, `switch.json`, `decisions/` and `skips/` (written once), `previews/` (the newest look and the list of all looks), `results/`, `scoreboard.json`.

## Check it

```
python v69_worker.py --check       every seal, time, line, chance, odds and grade, worked out again
python v69_worker.py --status      what is sealed and what comes next
python -m pytest -q tests/test_v69_*.py
python research/v69/check.py --replay
```

## Limits

- It knows only what the other engines' collectors have stored. When they stop, V69 finds old lists or no odds and says "no card".
- The odds are the provider's copy of the bookmaker's list and can be hours old. They are not read from the owner's account. Bet365 can show other matches in Australia than the provider lists, so check that both matches and all five scores are there before you bet.
- A line's odds are the two exact-score odds multiplied. Whether the bookmaker accepts the double is not checked.
- GitHub can start a job late. When no job ran until 4 am, the day is "no card" with that reason.
- When the likeliest pair has a match without a fixed kickoff time, no card is sealed until the provider fixes the time. In the stored lists that is very rare.
