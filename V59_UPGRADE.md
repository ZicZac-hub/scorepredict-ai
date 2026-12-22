# V59: owner-named pair, miss diagnosis, forward tests and agent upgrades

Built on the V58 audit branch (`research/v58-exact-five-audit`), which is included unchanged. V57 stays the official method on every day without a named pair. No frozen record was changed.

## Result in one paragraph

No tested idea predicts exact scores better than the live method, so none was promoted. The daily five has won 0 of 14 settled days against 1.3 expected from its own estimates. That is unlucky but not strange: with those chances, no win in 14 days happens about one time in four. Across 1,512 separate replayed doubles the estimates hold up: 93 hits against 103 expected. The estimated chance of a double is therefore honest, and it is small: 5% to 13%.

## The official pick of 23 December 2026

The owner named Mansfield Town v Leyton Orient (19:45 UTC) and Inter v Lazio (20:00 UTC). `v59_owner_pair.py` holds the entry.

* The two matches are the day's only candidates. There is no fallback.
* V57's 5% floor is not applied, because the owner chose the pair. The chance is still shown.
* Everything else applies: frozen match grids, three recent bookmaker lists, the line-up rule, a decision 20 to 45 minutes before the first kickoff, a write-once sealed record and an independent re-check.
* The five scores are worked out at the lock (19:00 to 19:25 UTC, 06:00 to 06:25 Sydney). They are never typed in.
* Entries in `PAIRS` must not be edited or removed later. The validator reads them again.

## Faults found and repaired

1. **The agents never woke up faster for a pick.** The five-minute wake-up read a preview file that drops each match 60 minutes before kickoff. The decision window is 20 to 45 minutes before, so the answer was always no. On 21 December the checks were 14 minutes apart. The wake-up now reads the frozen matches, and `zz-update` reports any window with a gap over 12 minutes.
2. **Replays of older picks used today's price rule.** The app's own daily check switched one rule off on 22 December at 02:20 UTC. Replays ignored that date, so the 17 and 18 December picks no longer reproduced and the main test run would have failed. Replays now use the rule in force at each lock.
3. **V58's off switch did not work.** `ZZ_WORLD_SHADOW` never reached the workers. It does now.

The switched-off rule was checked on 1,004 matches: scores were predicted better without it (+0.0045 per match, 95% range +0.0010 to +0.0081).

## Why the 14 daily doubles lost

| Reason | Days |
| --- | --- |
| Second match's real score on no line | 6 |
| Neither real score on any line | 5 |
| First match's real score on no line | 3 |

Ten of the 14 kept their full score grids. In those, 12 of 20 real scores were outside their match's five likeliest, and 5 of 20 outside the ten likeliest. The real pair ranked about 60th of all score pairs (median). `zz-audit.misses` repeats this every hour from raw result files, and the Agents page shows every day.

## Forward tests

Made 2026-12-22T10:19 UTC from 3,853 settled matches, 2026-11-19 to 2026-12-21 (33 Sydney days). Replays only: none of these is a live result.

| Idea | Matches tested | Days | Gain per match | 95% range | Range allowing for all ideas | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| Dynamic team strength | 2,119 | 22 | +0.0000 | +0.0000 to +0.0000 | +0.0000 to +0.0000 | Never beat the unchanged grid in training |
| Expected goals (provider xG) | 493 | 9 | +0.0000 | +0.0000 to +0.0000 | +0.0000 to +0.0000 | Never beat the unchanged grid in training |
| Goal-level calibration | 3,373 | 26 | -0.0011 | -0.0023 to -0.0001 | -0.0029 to +0.0000 | Worse |
| Striker and defence absences | 268 | 8 | +0.0000 | +0.0000 to +0.0000 | +0.0000 to +0.0000 | Never beat the unchanged grid in training |
| Goalkeeper change | 963 | 25 | +0.0025 | -0.0015 to +0.0077 | -0.0028 to +0.0104 | Not proven |
| Confirmed line-up changes | 971 | 25 | -0.0003 | -0.0022 to +0.0017 | -0.0029 to +0.0029 | Not proven |
| Bookmaker price movement | 2,144 | 26 | +0.0000 | +0.0000 to +0.0000 | +0.0000 to +0.0000 | Never beat the unchanged grid in training |
| Low-score correction | 3,373 | 26 | -0.0009 | -0.0020 to +0.0002 | -0.0026 to +0.0006 | Not proven |
| Joint exact-score sharpness | 3,373 | 26 | +0.0000 | +0.0000 to +0.0000 | +0.0000 to +0.0000 | Never beat the unchanged grid in training |

| Prices | Matches | Gain per match | 95% range |
| --- | --- | --- | --- |
| 12 hours to 1 hour before | 2,122 | +0.0028 | -0.0019 to +0.0073 |
| 6 hours to 1 hour before | 2,594 | +0.0014 | -0.0004 to +0.0029 |
| 1 hour to 25 minutes before | 3,853 | +0.0001 | -0.0000 to +0.0002 |
| adding result and goal markets, 1 hour before | 3,853 | +0.0079 | +0.0047 to +0.0107 |

| Way of choosing the pair | Days | Doubles | Hits | Hit rate | 95% range | Expected hits |
| --- | --- | --- | --- | --- | --- | --- |
| Big leagues, first pair over 5% (V57's rule) | 33 | 25 | 0 | 0.0% | 0.0% to 13.3% | 1.7 |
| Every league, first pair over 5% (V58's trial) | 33 | 33 | 4 | 12.1% | 4.8% to 27.3% | 2.7 |
| Every league, best pair of the day (needs the whole day's prices at once, so it is an upper mark for waiting) | 33 | 33 | 1 | 3.0% | 0.5% to 15.3% | 3.9 |
| Same days: first pair over 5% | 27 | 27 | 4 | 14.8% | 5.9% to 32.5% | 2.3 |
| Same days: wait for a stronger pair (the bar is learned from earlier days) | 27 | 27 | 1 | 3.7% | 0.7% to 18.3% | 2.9 |
| Big leagues, ten best pairs a day | 33 | 107 | 4 | 3.7% | 1.5% to 9.2% | 6.5 |
| Every league, ten best pairs a day | 33 | 321 | 20 | 6.2% | 4.1% to 9.4% | 28.5 |

| Estimated chance | Doubles | Expected | Observed | 95% range |
| --- | --- | --- | --- | --- |
| 0.0% to 5.0% | 155 | 4.5% | 5.2% | 2.6% to 9.8% |
| 5.0% to 6.0% | 354 | 5.5% | 5.1% | 3.2% to 7.9% |
| 6.0% to 7.0% | 424 | 6.5% | 5.4% | 3.6% to 8.0% |
| 7.0% to 8.0% | 309 | 7.4% | 7.4% | 5.0% to 10.9% |
| 8.0% to 9.0% | 131 | 8.5% | 6.9% | 3.7% to 12.5% |
| 9.0% to 10.0% | 56 | 9.5% | 7.1% | 2.8% to 17.0% |
| 10.0% to 12.0% | 55 | 10.8% | 9.1% | 4.0% to 19.6% |
| 12.0% to 100.0% | 28 | 13.2% | 10.7% | 3.7% to 27.2% |

All 1,512 separate doubles together: 93 hits, 103.2 expected.

How to read it: "gain per match" is the improvement in the log probability of the real score. A range that includes zero is not proof. The last range allows for the number of ideas tried.

* **Waiting for a stronger pair** raised the estimated chance (2.9 expected hits against 2.3 on the same 27 days) but won 1 day against 4. The sample is far too small to choose between them.
* **Every league against big leagues**: pairs from every league have a higher estimated chance. The hit counts do not prove it yet.
* **Timing**: prices one hour before kickoff are about as good as prices 25 minutes before.
* Player and goalkeeper tests use line-ups stored after the match for older games. They answer what a late decision could gain, not what the 60-minute grid could.
* The V58 replay was run again on its own terms and gave the same table: 0/5, 0/5, 0/3 and 1/9.

## Agents

| Agent | New work |
| --- | --- |
| zz-data | Reports whether a named pair has its fixtures, three price lists, evidence and line-ups, from a day ahead |
| zz-scores | Reports the nightly forward tests |
| zz-pairs | Runs a second prospective trial, `wait_shadow`, beside V58's `world_shadow` |
| zz-audit | Explains every settled daily double hourly, and grades the replayed doubles again from raw files |
| zz-design | Shows both on the website, with replays labelled as replays |
| zz-update | Measures the longest gap between checks in each decision window |

`wait_shadow` was registered on 22 December before it had a result: lock the first 20 to 25 minute window whose best pair reaches 10%, or a weaker one when no later pair over 5% is in the preview. A later pair can still fail its checks, and that day counts as skipped. Never official.

## Run it

```
python v59_run.py --report report.md        # about five minutes, reads stored files only
python -m pytest -q tests/test_v59_owner_pair.py tests/test_zz_agent_v59.py
```

`.github/workflows/v59-research.yml` runs it once a day.

## Before anything is promoted

A better score model needs a strict range above zero in the forward test, then at least 1,000 unseen matches over 28 days in `zz-audit.review`. A better way of choosing pairs needs live trial days, not replays.
