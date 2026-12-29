# What V67 took over, from where, and what became of it

**After the repair of 30 December 2026:**

| Feature | Where | Status | Checked by |
| --- | --- | --- | --- |
| Every price list in a grid counts when the file is written, last look at both matches | `v67_select.decide`, `last_look` | Live | `test_v67_identity` |
| Copied and almost copied price feeds count once | `v67_market.distinct` | Live | `test_v67_identity` |
| Forecasts tied to their matches by number, sides, kickoff and seal | `v67_select.identity`, `v67_results.not_comparable` | Live record | `test_v67_identity` |
| Three tracks: football alone, bookmakers alone, combined | `v67_tracks` | Research, private | `test_v67_identity` |
| Every fact from its own receipt | `research/v67/replay.py`, `replayed` | Replay | `test_v67_lookahead` |
| Whole days with the engine's own clock set back | `research/v67/asof.py` | Replay | `test_v67_lookahead` |
| Ideas found, tested, rejected or put on trial | `v67_learning` | Research, never applied | `test_v67_learning` |
| Correction of the stated chance after 60 doubles on 28 days | `v67_results.calibration` | Shown, off until then | `test_v67_site` |
| Sportmonks expected goals beside API-Football | `v67_sources` | Research, weight 0 | `test_v67_sources` |
| Second price feed | `v67_sources` | Built, off: no entitled provider | `test_v67_sources` |

**After the repair of 29 December 2026** (the tables below describe the first version):

| Feature | Where | Status | Checked by |
| --- | --- | --- | --- |
| One cutoff for the whole pool, refresh of expired prices | `v67_select.both`, `v67_collect.refresh` | Live | `test_v67_repair` |
| Expiry counts different lists only | `v67_market.lasting` | Live | `test_a_copy_of_a_list…` |
| Snapshots before the lock, register before midnight kickoffs | `v67_agents.stages`, `v67_select.register_opens` | Research, live record | `test_v67_repair` |
| Results learned once they had arrived | `research/v67/replay.py`, `in_time` | Replay | `test_v67_repair` |
| Weight for each match, five pair rules, corrected grids | `v67_trials` | Research, weight 0 | `test_v67_trials`, `repair.py` |
| Line rule F, uncertain goal rates | `v67_math.unsure` | Research | `test_the_uncertain_lines…`, `repair.py` |
| Asian handicap beside the grid, almost equal lists | `v67_market.handicaps`, `alike` | Research | `test_v67_trials` |
| Strength of the league | `repair.py` | Candidate: passed on 105,999 matches, not certain where V67 chooses | `repair.py` |
| Last 50 matches, half-time course, finishing and goalkeeping | `repair.py` | Tried, not used | `repair.py` |
| Corrections of favourites, draws, clean sheets, high scores | `repair.py` | Tried, not used: no gain in the mixture | `repair.py` |
| What is missing, state of outside AI services by evidence | `v67_agents` | Shown | `test_every_worker_says…` |

Read from the code on `main` at f459409ff4 on 29 December 2026. Only #490 changed code on `main` after that.

**Live** moves the issued forecast or the choice of matches. **Research** is computed and compared, with weight zero. **Shown** is displayed only. **Not built** and **not available** mean exactly that.

## Pull requests named in the brief

| PR | State on 29 December | Used here |
| --- | --- | --- |
| #484 V65.1 beside V65 | merged | five-line comparisons, underdog rule |
| #486 fifth-line rule | merged | the main line rule |
| #488 V66 two-year replay | merged | half-lives, posterior goals |
| #489 V66 + Bookmakers weight | merged | benchmark for the weight |
| #490 V66 + Bookmakers preview refresh | merged at 11:09 am Sydney, during this work | nothing |

## From V63

| Feature | Source | In V67 | Status | Checked by | Limits |
| --- | --- | --- | --- | --- | --- |
| Match model on history, Elo, form | `v63_double`, V58 | Replaced by `v67_football` | Benchmark in the replay | `replay.py`, test A | V58's grid holds prices, so it cannot enter the football side |
| Team history, venue record, meetings | `v51_sources`, `v66_data` | `v67_football.Past`, `teams` | Live, meetings shown | `test_the_shared_features_agree…` | Meetings are too few to earn weight |
| Expected goals in ratings | V58, `v64_model.Strength` | `v67_football.statistics` | Live where measured | `test_v67_isolation` | One total per side, penalties included |
| Confirmed player adjustment | V58 | `v67_players.tilt` | Research | `replay.py` | Gain not shown |
| Exact-score consensus | `v62_prices` | `v67_market.answer` | Live | `test_prices_that_do_not_count` | At least three different lists |
| Margin removal | `devig_power` | Shin in use, power compared | Live | `test_the_margin_is_removed…` | |
| Freshness and receipt rules | `v62_prices`, `v63_inputs` | same rules, called directly | Live | `test_prices_that_do_not_count` | 6 hours and 90 minutes, unchanged |
| Fixture identity | `v59_owner_pair`, `v62_official` | `v67_select.problem`, `make_decision` | Live | `test_a_changed_match_ends_the_name` | |
| Model disagreement check | `v62_official.MAX_GAP` | `v67_config.MAX_GAP` | Live | replay: 35 of 3,276 refused | Same limit of 25 points |
| Reliability ranking | `v56_double.reliability` | `v67_select.reliability` | Live, as a baseline | `test_the_naming_shows…` | Hand-set, not a chance |
| Named-pair research | `unofficial_pair` | `v67_select.both` works on any match | Research | `test_v67_worker` | No page to name a pair: V67 chooses alone |
| Original prediction kept | `_once` | `v67_config.write(once=True)` | Live | `test_6_many_runs…` | |
| Overflow protection | `v65_1_model.tail` | same function | Live | `test_a_grouped_score…` | |
| Repeated scores, miss diagnosis | `zz_agent_*` | `v67_results.review`, zz-critic | Research | `test_a_win_needs_both…` | |
| 50/50 of V58 and prices | `v63_double.blend` | replay only | Benchmark | test A | |

## From V64

| Feature | Source | In V67 | Status | Checked by | Limits |
| --- | --- | --- | --- | --- | --- |
| Bayesian attack and defence, opponent, league, home advantage, uncertainty | `v64_model.Strength` | same class, new settings | Live | replay: worth 0.0145 a match | |
| Shots on target, measured xG | `Strength.learn` | same | Live where measured | as above | About 11,600 matches measured |
| Negative binomial, Dixon-Coles | `v64_model.goal_grid` | same | Live | replay | |
| Bivariate Poisson | `v64_model.bivariate_poisson` | replay | Research, worse | `results.json`, `forms` | |
| Shin's method | `v64_model.fair` | same | Live | replay | |
| Goal rates from other markets | `v64_model.market_rates` | same | Live | `test_the_margin_is_removed…` | |
| Geometric combination | `v64_model.combine` | inside the bookmaker side only | Live there | replay | The two sides are mixed linearly, by the owner's formula |
| Several cutoffs | `v64_worker` | `v67_select.snapshot` | Research | `test_later_moments…` | |
| Absence experiments | `v64_comparison` | `v67_players` | Research | replay | |
| What all five lines need | `v64_model.dependence` | `v67_math.dependency`, zz-critic | Live for line five | `test_the_fifth_line…` | |
| Football and prices in one mixture | `v64_model.sources` | kept apart in two modules | Benchmark | `test_v67_isolation` | |

## From V65

| Feature | Source | In V67 | Status | Checked by | Limits |
| --- | --- | --- | --- | --- | --- |
| Combination of whole grids | `v65_model.combine` | `v67_math.combine` | Live | `test_the_owners_example…` | |
| 65/35 of V63 and V64 | `v65_train` | replay only, never a third vote | Benchmark | test A | |
| Weight training | `v65_train` | `replay.py`, `v67_results.board` | Research | replay | No automatic change |
| Seven-day discovery | `v65_week` | `v67_collect.feed_due`, `v67_select.slate` | Live | `test_fixture_rows_of_the_wrong_day…` | |
| Naming two days ahead | `v65_early` | `v67_select.name_pair` | Live | `test_no_naming_before_six…` | |
| Weekly favourites | `v65_week` | not carried | Not built | | Early prices are too old for a second list to help |
| Midnight lock, automatic route | `v61_owner_lock`, `v57_big_five` | `v67_agents.day_state` | Live | `test_the_automatic_route…` | |
| V63 stands in for a missing V64 | `v65_double` | **not carried on purpose** | Off | `test_7_without_one_engine…` | Both sides or no pick |
| Match-state model | `v65_state` | zz-tactics | Research | exact against drawn in each report | Half-time scores, few goal minutes |
| Price movement | `zz_agent_market` | `v67_market.movement` | Research | `test_the_moment_list…` | |
| Outside AI panel | `v65_panel` | not asked. Sourced news shown | Weight 0 | `test_the_workflow_is_v67s_own` | New requests would cost money |
| Independent critic, ten workers | `zz_agent_*` | `v67_agents` | Live | `test_all_ten_workers…` | |
| Separate audit code | `zz_agent_v65` | `v67_agents.reproduce` | Live | `test_the_audit_finds…` | |
| Prospective register | `zz_agent_v65` | `v67_select.register` | Live record | `test_the_register_is_sealed…` | |
| Dependence between matches | `v65_train.dependence` | not carried | Off | V65: 0.011 worse per pair | |

## From V65.1

| Feature | Source | In V67 | Status | Checked by | Limits |
| --- | --- | --- | --- | --- | --- |
| Every match, every pair, reasons for refusals | `v65_1_select` | `v67_select.evaluate`, `v67_math.best_pairs` | Live | `test_every_pair…`, `test_every_listed_match…` | |
| Blocks A form, E fatigue, F stakes | `v65_1_intel` | `v67_football.Past.features` | Live | same numbers as V65.1 in `test_the_shared_features…` | |
| Blocks B finishing, D tactics | `v65_1_intel` | tried | Not used, worse | exploratory run | |
| Block C players, possible elevens | `v65_1_intel` | `v67_players` | Research | replay | |
| Fifth-line rule | `v65_1_choices` | `v67_math.protect` | Live | equal to V65.1's on 300 random pairs | |
| At most three repeats | `v65_1_model._capped` | strategy C | Research | replay | |
| Underdog line | `v65_1_choices` | strategy D | Research | `test_other_rules…` | Football side must support it |
| Midnight, 60 and 25 minutes | `v65_1_worker` | 120, 60, 30, 25 minutes | Research | `test_later_moments…` | |
| 40/60 alternative | `v65_1_model.arms` | weights 0.4 to 0.9 on the scoreboard | Research | `v67_results.board` | |
| Calibration bands, Brier, gained and lost | `v65_1_choices.calibration` | `v67_results` | Research | `test_the_register…` | |
| Data completeness | `v65_1_record` | `v67_select.missing` | Shown | `test_v67_site` | |

## From V66 and V66 + Bookmakers

| Feature | Source | In V67 | Status | Checked by | Limits |
| --- | --- | --- | --- | --- | --- |
| Raw date discovery without prices | `v66_data.collect` | shared feed plus `v67_collect.feed` | Live | `test_5_it_works_when…` | |
| Verified results, receipts | `v66_data.history` | same function | Live | `test_later_information…` | |
| Team and league rates, shrinkage, half-lives | `v66_model.Fit` | same class, 90 and 365 days and none | Live | replay: worth 0.0011 | |
| Posterior predictive | `Fit`, arm C | replay, and its uncertainty as an input | Benchmark | replay | |
| Half-time model | `Fit`, arm F | `v65_state` in zz-tactics | Research | | |
| Independent selection | `v66_live` | `v67_select` | Live | `test_no_older_engines…` | |
| Training snapshots | `freeze_training` | fingerprint and count in each record | Live | `test_a_saved_record…` | Not a full copy: GitHub's history holds the inputs |
| PostgreSQL copy | `v66_store`, Supabase | through the history archive | Live | `test_the_archive_keeps_v67` | The database reads GitHub by itself |
| Worker health | `zz_agent_v66` | `v67_agents.liveness` | Shown | `test_all_ten_workers…` | |
| Learned price weight | `v66_books.share_for` | separate benchmark | Research | replay | Not imported: other information, other cutoffs |

## New in V67

| Feature | Where | Status |
| --- | --- | --- |
| One fitted equation for both sides, trained on 120,444 matches | `v67_football` | Live |
| Bookmaker grid from two readings of the same prices | `v67_market` | Live |
| Copies of one price feed count once | `v67_market.distinct` | Live |
| Grid without each bookmaker, stability of the five lines | `v67_market.doubts`, `v67_select.stability` | Research |
| Neutral ground turns the grid with the teams | `v67_football.answer` | Tested. The provider does not mark neutral grounds |
| Bias table by strength, scoring level, history and league | `replay.py`, `v67_results.bias_table` | Research |
| Player ratings and what absences went with | `v67_players`, `replay.py` | Research |
| Own capped collector that takes over when others stop | `v67_collect` | Live |

## Asked for and not there

| Asked | Why not |
| --- | --- |
| Big chances, box entries, set pieces, corners' effect, penalties, pressing, width, tempo, errors, aerial duels, tackles | Not in the provider's stored answers |
| Expected goals and assists, key passes, shots of single players | Not stored per player |
| Expected minutes, fitness, set-piece takers, recent transfers | No source. The share of recent starts stands in |
| Weather, pitch, travel, time zones, altitude, derby, neutral ground | Not collected before kickoff |
| Coach changes | Kept by the project since 28 December, too few to use |
| Team totals, winning margins, traded volume | Not in the stored price answers |
| Asian handicap | Stored since late December. Shown beside the grid since the repair, not used: too short a history to test |
| Blind questions to outside AI services | Would add to the bill. Four of ten services answer: OpenAI, Gemini, GroqCloud, Cohere |
| Calibrated chance of a valid lock | Needs 20 named days first |

## Duplicates merged

* Three readers of stored results (V51, V64, V66): V66's, with V67's own feed added.
* Four freshness rules for prices: `v62_prices` and `v63_inputs`, called and not copied.
* Two fifth-line codes: one in `v67_math`, checked against V65.1's.
* Three pair searches: one table of all pairs, checked against all 10,000 combinations.
* Two margin removals: both kept, one in use.
