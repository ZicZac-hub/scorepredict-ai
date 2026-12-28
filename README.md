# ZicZac Predict AI: history archive

The permanent, organised copy of what the project has collected and predicted. The workflow "History archive" on
main adds to it every three hours. Do not edit it by hand. The original files stay on main under `data/`.

| Folder | What is in it |
| --- | --- |
| `finished-matches` | One line per finished match: 90-minute score, half-time score when reported, and whether the result was checked |
| `football-data` | Fixtures, match statistics and expected goals, player statistics, line-ups and formations, injuries, events, price lists |
| `team-history` | Every team by its provider id, with the names it was seen under, and a record per season |
| `prediction-history` | Doubles and match forecasts, one folder per engine, never shared. Official days: V63 to 28 December 2026, V65 from 29 December. V64 is a private comparison |
| `ai-agent-research` | What each agent found, and its daily totals of finished and failed tasks |
| `training-data` | Every version of the fitted weights, calibrations and registrations |
| `historical-archive` | The SHA-256 of every data file on main, and alerts about locked records that changed |

* Files are lines of JSON, one file a month (a year before 2024). Full or old months are compressed (`.jsonl.gz`).
* `k` is the record's key and `rev` its version. A correction is a new line with a higher `rev`. The old line stays.
* `src` or `raw` is the file on main it came from. An empty value means no source reported it.
* Season records are worked out from the stored matches, which can be fewer than were played. They are not official tables.
* `checksums.json` has the SHA-256 of every file here. `state.json` says how far the archive goes.

Football data comes from API-Football and other providers under their own terms. Do not resell it.
