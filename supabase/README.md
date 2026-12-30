# The private PostgreSQL archive

One free Supabase project in Sydney ("ZicZac Predict V66") holds a second copy of the project's records. GitHub stays the original. No pick needs the database, so it can be away without any effect. The V68 page shows its health.

The database reads the public repository by itself. No password or key is stored on GitHub, and neither schema can be reached through the project's public API. One small function, `functions/v68-health`, gives counts and times of the V68 copy: no record, no name, no score, no way to write. It answers only a job of this repository's main branch, proved by the identity GitHub signs for that job, so no key exists for it. Supabase's own token check is off for it because it checks the caller itself.

| Schema | What it copies | When |
| --- | --- | --- |
| `v66_private` | `data/zz_agents/v66`: V66 and V66 + Bookmakers decisions, results, raw date feeds, training data, all ten V66 worker reports | every 5 minutes |
| `ziczac_archive`, source `agents` | official and unofficial decisions, the V65 register, every task each agent ran | every 20 minutes |
| `ziczac_archive`, source `history` | the branch `history-archive`: matches, teams, line-ups, injuries, statistics, price index, every engine's predictions and results, agent research, fitted weights, SHA-256 of every data file | every hour |
| `ziczac_archive`, source `v68` | `data/v68`: decisions, later moments, the three engines' full answers, grades, reviews, research, worker reports. Each sealed forecast also becomes rows in `v68_predictions`, `v68_matches`, `v68_lines` and `v68_outcomes` | every 20 minutes |

## Look at it

```sql
select * from ziczac_archive.health;          -- last copy, anything missing, last check, size
select * from v66_private.health;
select * from ziczac_archive.official_picks order by day desc;
select * from ziczac_archive.agent_work order by day desc, agent;
select * from ziczac_archive.v68_picks order by day desc, track;
select ziczac_archive.v68_health();
select convert_from(ziczac_archive.content('history', 'finished-matches/matches/2026/2026-12.jsonl'), 'UTF8');
```

`missing` must be 0 and `delayed` false. `last_check_bad` counts files that no longer match GitHub's fingerprint, and must be 0. The check runs every day at 16:38 UTC. Run it at any time with `select ziczac_archive.verify();`.

## Rules

* Append-only. A change or deletion of a stored record is refused by the database.
* A V68 forecast is stored whole or not at all. The database refuses one without five different lines, with a lock after kickoff, with a match that already stands in another double of the same track, or with chances that do not add up. A corrected result is a new row that names the one it replaces.
* A file that only grew is stored as its new end. `content(source, path, blob)` puts any stored version together again.
* The free plan ends at 500 MB. Above 420 MB only decisions, results and predictions are still saved, and `nearly_full` turns true at 400 MB. V66's provisional previews are kept at most twice a day for the next two match days.
* Not in the database, because they are far larger than the free plan: the raw provider answers and complete price lists (4.6 GB on `main`). Their fingerprints are.

## Rebuild it

1. In an empty project turn on the extensions `http` and `pg_cron`, with `http` in the schema `extensions`.
2. Run `baseline/v66_private.sql`, then every file of `migrations/` in order.
3. `select cron.schedule('v66-archive', '*/5 * * * *', 'select v66_private.sync(50, true)');`
4. The database fills itself from GitHub. Earlier versions of a file that only the old database held come from its backup.

`tests/test_history_database.py` runs all of this against a pretend GitHub, kills a server in the middle of a save, and restores a backup into an empty server.
