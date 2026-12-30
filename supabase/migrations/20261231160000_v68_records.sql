-- V68's records in the private archive, and its forecasts as rows that the database itself keeps honest.
--
--   source 'v68'      main:data/v68: decisions, later moments, engine answers, grades, reviews, research, worker reports
--   v68_predictions   one row for each sealed forecast, with v68_matches and v68_lines. Written once, never changed
--   v68_outcomes      every grade as its own row. A corrected score adds a row that names the one it replaces
--
-- As before the database reads the public repository by itself. No password or key is needed anywhere. The raw price
-- answers of data/v68/bookmakers stay on GitHub, and their figures come with the history: they would fill the free plan.

alter table ziczac_archive.inventory drop constraint inventory_source_check;
alter table ziczac_archive.inventory add constraint inventory_source_check check (source in ('history','agents','v68'));

create or replace function ziczac_archive.wanted(p_source text, p_path text) returns boolean language sql immutable set search_path = '' as $$
  select case p_source
    when 'history' then p_path ~ '[.](jsonl|jsonl[.]gz|csv|json|md)$'
    when 'agents' then p_path ~ '^(exact_five_big|unofficial_pairs|v65|runs|research|hit_miss)/.+[.]jsonl?$' or p_path in ('results.json','state.json','frozen.json')
    when 'v68' then p_path ~ '^(decisions|slates|skips|stages|engines|comparisons|results|reviews|dossiers|ai|candidates|lineups|injuries|timeline|outlook|telegram|agents)/.+[.]json$' or p_path ~ '^[a-z]+[.]json$'
  end $$;

create or replace function ziczac_archive.essential(p_source text, p_path text) returns boolean language sql immutable set search_path = '' as $$
  -- Still saved when the free database is nearly full: decisions, registers, results and predictions.
  select case p_source when 'agents' then p_path ~ '^(exact_five_big|unofficial_pairs|v65/register)/'
                       when 'v68' then p_path ~ '^(decisions|skips|stages|results|reviews)/' or p_path in ('weights.json','protocol.json','switch.json')
                       else p_path ~ '^(prediction-history/(doubles/V6[3-9]|register|shadow|unofficial-pair)|finished-matches)/' end $$;

create or replace function ziczac_archive.held_back(p_source text, p_path text) returns boolean language sql stable set search_path = '' as $$
  -- Working reports are rewritten every few minutes: at most one copy in six hours, and one a day of V68's provisional
  -- days. Growing logs, write-once records and the history are never held back while there is room.
  select (pg_database_size(current_database()) > 420000000 and not ziczac_archive.essential(p_source, p_path))
      or (p_source = 'agents' and p_path !~ '^(runs|exact_five_big/decisions|unofficial_pairs/decisions|v65/(register|nominations|reviews))/'
          and exists (select from ziczac_archive.versions v where v.source = p_source and v.path = p_path and v.saved_at > now() - interval '6 hours'))
      or (p_source = 'v68' and p_path ~ '^(agents|outlook|telegram|timeline|dossiers/[^/]+/provisional)|^(scoreboard|database)[.]json$'
          and exists (select from ziczac_archive.versions v where v.source = p_source and v.path = p_path
                      and v.saved_at > now() - case when p_path like 'outlook/%' then interval '23 hours' else interval '6 hours' end)) $$;

create or replace function ziczac_archive.pull(p_source text, p_seconds int default 45, p_files int default 400) returns jsonb
language plpgsql set search_path = 'pg_catalog', 'ziczac_archive', 'extensions' as $fn$
declare
  repo constant text := 'ZicZac-hub/scorepredict-ai';
  branch text := case p_source when 'history' then 'history-archive' when 'agents' then 'main' when 'v68' then 'main' end;
  folder text := case p_source when 'agents' then 'data/zz_agents' when 'v68' then 'data/v68' else '' end;
  started timestamptz := clock_timestamp();
  reply record; head text; tree jsonb; f record; last record; whole bytea; old bigint;
  n_listed int; n_added int := 0; n_bytes bigint := 0; n_missing int; n_held int; problems jsonb := '{}';
begin
  if branch is null then raise exception 'unknown source'; end if;
  if not pg_try_advisory_xact_lock(661490) then return '{"busy": true}'; end if;
  perform set_config('http.curlopt_timeout_ms', '25000', true);
  select status, content into reply from http_get('https://api.github.com/repos/' || repo || '/git/ref/heads/' || branch);
  if reply.status <> 200 then raise exception 'GitHub branch: HTTP %', reply.status; end if;
  head := reply.content::jsonb #>> '{object,sha}';
  if head is null or head !~ '^[0-9a-f]{40}$' then raise exception 'GitHub branch: no commit'; end if;

  -- An unchanged branch needs no new list, only what the last run did not finish.
  if not exists (select from inventory where source = p_source and source_commit = head) then
    select status, content into reply from http_get('https://api.github.com/repos/' || repo || '/git/trees/' || head
      || case when folder = '' then '' else ':' || folder end || '?recursive=1');
    if reply.status <> 200 then raise exception 'GitHub list: HTTP %', reply.status; end if;
    tree := reply.content::jsonb;
    if (tree ->> 'truncated')::boolean is distinct from false or jsonb_array_length(tree -> 'tree') < 10 then raise exception 'GitHub list incomplete'; end if;
    insert into inventory (source, path, blob, size_bytes, source_commit)
      select p_source, x ->> 'path', x ->> 'sha', (x ->> 'size')::bigint, head from jsonb_array_elements(tree -> 'tree') x
      where x ->> 'type' = 'blob' and x ->> 'mode' = '100644' and x ->> 'path' ~ '^[A-Za-z0-9_./-]+$' and x ->> 'path' !~ '[.][.]' and wanted(p_source, x ->> 'path')
      on conflict (source, path) do update set blob = excluded.blob, size_bytes = excluded.size_bytes, source_commit = excluded.source_commit, listed_at = clock_timestamp();
  end if;

  for f in select i.*, held_back(i.source, i.path) as held from inventory i left join versions v using (source, path, blob)
           where i.source = p_source and i.source_commit = head and v.blob is null
           order by essential(i.source, i.path) desc, i.size_bytes, i.path limit greatest(1, p_files)
  loop
    exit when clock_timestamp() - started > make_interval(secs => p_seconds);
    continue when f.held;
    begin
      if f.size_bytes > 60000000 then raise exception 'larger than the archive takes'; end if;
      select status, text_to_bytea(content) as body into reply from http_get('https://raw.githubusercontent.com/' || repo || '/' || head || '/'
        || case when folder = '' then '' else folder || '/' end || f.path);
      if reply.status <> 200 then raise exception 'HTTP %', reply.status; end if;
      whole := coalesce(reply.body, ''::bytea);
      if octet_length(whole) <> f.size_bytes or git_blob(whole) <> f.blob then raise exception 'does not match its fingerprint'; end if;
      select * into last from versions v where v.source = f.source and v.path = f.path order by generation desc, seq desc limit 1;
      old := last.size_bytes;
      if old > 0 and old < octet_length(whole) and encode(digest(substring(whole from 1 for old::int), 'sha256'), 'hex') = last.sha256 then
        insert into chunks (source, path, generation, seq, bytes) values (f.source, f.path, last.generation, last.seq + 1, substring(whole from old::int + 1));
        insert into versions (source, path, blob, generation, seq, size_bytes, sha256, source_commit)
          values (f.source, f.path, f.blob, last.generation, last.seq + 1, octet_length(whole), encode(digest(whole, 'sha256'), 'hex'), head);
        n_bytes := n_bytes + octet_length(whole) - old;
      else
        insert into chunks (source, path, generation, seq, bytes) values (f.source, f.path, coalesce(last.generation, 0) + 1, 1, whole);
        insert into versions (source, path, blob, generation, seq, size_bytes, sha256, source_commit)
          values (f.source, f.path, f.blob, coalesce(last.generation, 0) + 1, 1, octet_length(whole), encode(digest(whole, 'sha256'), 'hex'), head);
        n_bytes := n_bytes + octet_length(whole);
      end if;
      n_added := n_added + 1;
    exception when others then          -- one bad file never loses the others: it is tried again at the next run
      problems := problems || jsonb_build_object(f.path, left(sqlerrm, 120));
    end;
  end loop;

  select count(*), count(*) filter (where v.blob is null and not h.held), count(*) filter (where v.blob is null and h.held) into n_listed, n_missing, n_held
    from inventory i left join versions v using (source, path, blob) cross join lateral (select case when v.blob is null then held_back(i.source, i.path) end as held) h
    where i.source = p_source and i.source_commit = head;
  insert into runs (source, source_commit, listed, added, added_bytes, missing, held_back, problems, seconds)
    values (p_source, head, n_listed, n_added, n_bytes, n_missing, n_held, problems, round(extract(epoch from clock_timestamp() - started)::numeric, 1));
  return jsonb_build_object('source', p_source, 'commit', head, 'listed', n_listed, 'added', n_added, 'bytes', n_bytes, 'missing', n_missing, 'held_back', n_held, 'problems', problems);
end $fn$;

-- ------------------------------------------------------------------ the forecasts as rows

create table ziczac_archive.v68_predictions (
  id text primary key check (id ~ '^v68-[0-9]{4}-[0-9]{2}-[0-9]{2}-(midnight|T-[0-9]+)$'),
  day date not null,
  track text not null,
  decision_seal text,                            -- a later moment names the day's decision it belongs to
  cutoff timestamptz not null,
  issued timestamptz not null,
  first_kickoff timestamptz not null,
  version text not null,
  weights_sha256 text not null check (weights_sha256 ~ '^[0-9a-f]{64}$'),
  seal text not null unique check (seal ~ '^[0-9a-f]{64}$'),
  coverage numeric not null check (coverage > 0 and coverage < 1),
  consensus text not null check (consensus in ('exceptional','high','moderate','low','insufficient')),
  official boolean not null check (not official),
  engines jsonb not null,                        -- the seal of each engine's own answer
  path text not null, blob text not null,
  saved_at timestamptz not null default clock_timestamp(),
  unique (day, track),
  check (id = 'v68-' || day || '-' || track),
  check (cutoff <= issued and issued < first_kickoff),
  check ((track = 'midnight') = (decision_seal is null))
);
create table ziczac_archive.v68_matches (
  prediction text not null references ziczac_archive.v68_predictions,
  letter text not null check (letter in ('A','B')),
  track text not null,
  fixture bigint not null,
  home_team bigint not null, away_team bigint not null check (away_team <> home_team),
  home text not null, away text not null, league text,
  kickoff timestamptz not null,
  primary key (prediction, letter),
  unique (track, fixture)                        -- one real match stands in one double of a track, never in two
);
create table ziczac_archive.v68_lines (
  prediction text not null references ziczac_archive.v68_predictions,
  n smallint not null check (n between 1 and 5),
  score_a text not null check (score_a ~ '^[0-9]-[0-9]$'), score_b text not null check (score_b ~ '^[0-9]-[0-9]$'),
  chance numeric not null check (chance > 0 and chance < 1),
  primary key (prediction, n),
  unique (prediction, score_a, score_b)
);
create table ziczac_archive.v68_outcomes (
  id bigint generated always as identity primary key,
  prediction text not null references ziczac_archive.v68_predictions,
  seal text not null references ziczac_archive.v68_predictions (seal),
  state text not null check (state in ('won','lost','postponed','cancelled','abandoned','void','invalid')),
  score_a text, score_b text, winning_line smallint check (winning_line between 1 and 5),
  graded_at timestamptz not null,
  replaces bigint references ziczac_archive.v68_outcomes,
  blob text not null,
  unique (prediction, blob),
  check ((state = 'won') = (winning_line is not null))
);
create index v68_matches_kickoff on ziczac_archive.v68_matches (kickoff);
create index v68_outcomes_prediction on ziczac_archive.v68_outcomes (prediction, id desc);
do $$
declare t text;
begin
  foreach t in array array['v68_predictions','v68_matches','v68_lines','v68_outcomes'] loop
    execute format('alter table ziczac_archive.%I enable row level security', t);
    execute format('revoke all on ziczac_archive.%I from public, anon, authenticated, service_role', t);
    execute format('create trigger append_only before update or delete or truncate on ziczac_archive.%I for each statement execute function ziczac_archive.reject_change()', t);
  end loop;
end $$;

create function ziczac_archive.v68_index() returns jsonb language plpgsql set search_path = 'pg_catalog', 'ziczac_archive' as $fn$
-- Turns copied records into rows, each forecast whole or not at all. What breaks a rule is named and never stored.
declare v record; r jsonb; m jsonb; last bigint; n_new int := 0; n_graded int := 0; problems jsonb := '{}';
begin
  for v in select distinct on (x.path) x.path, x.blob from versions x left join v68_predictions p using (path)
           where x.source = 'v68' and x.path ~ '^(decisions/[0-9-]{10}|stages/[0-9-]{10}/T-[0-9]+)[.]json$' and p.path is null order by x.path, x.generation, x.seq
  loop
    begin
      r := convert_from(content('v68', v.path, v.blob), 'UTF8')::jsonb;
      continue when v.path like 'stages/%' and r ->> 'status' <> 'forecast';
      if jsonb_array_length(r -> 'lines') <> 5 or jsonb_array_length(r -> 'fixtures') <> 2 then raise exception 'not two matches and five lines'; end if;
      insert into v68_predictions (id, day, track, decision_seal, cutoff, issued, first_kickoff, version, weights_sha256, seal, coverage, consensus, official, engines, path, blob)
        values (r ->> 'id', (r ->> 'day')::date, r ->> 'track', r ->> 'decision', (r ->> 'cutoff')::timestamptz, (r ->> 'issued')::timestamptz, (r ->> 'first_kickoff')::timestamptz, r ->> 'version', r ->> 'weights_sha256', r ->> 'sha256',
                (r ->> 'coverage')::numeric, r #>> '{consensus,classification,level}', (r ->> 'official')::boolean, (select jsonb_object_agg(k, x ->> 'sealed') from jsonb_each(r -> 'engines') e(k, x)), v.path, v.blob);
      insert into v68_matches (prediction, letter, track, fixture, home_team, away_team, home, away, league, kickoff)
        select r ->> 'id', case i when 1 then 'A' else 'B' end, r ->> 'track', (f ->> 'fixture_id')::bigint, (f ->> 'home_team_id')::bigint, (f ->> 'away_team_id')::bigint, f ->> 'home_team', f ->> 'away_team', f ->> 'league', (f ->> 'kickoff_utc')::timestamptz
        from jsonb_array_elements(r -> 'fixtures') with ordinality t(f, i);
      insert into v68_lines (prediction, n, score_a, score_b, chance)
        select r ->> 'id', i, d #>> '{scores,0}', d #>> '{scores,1}', (d ->> 'chance')::numeric from jsonb_array_elements(r -> 'detail') with ordinality t(d, i);
      if (select count(*) from v68_lines where prediction = r ->> 'id') <> 5 then raise exception 'not five lines'; end if;
      if abs((select sum(chance) from v68_lines where prediction = r ->> 'id') - (r ->> 'coverage')::numeric) > 0.000001 then raise exception 'the chances do not add up'; end if;
      n_new := n_new + 1;
    exception when others then
      problems := problems || jsonb_build_object(v.path, left(sqlerrm, 160));
    end;
  end loop;
  for v in select x.path, x.blob from versions x left join v68_outcomes o using (blob)
           where x.source = 'v68' and x.path ~ '^results/[0-9-]{10}/(midnight|T-[0-9]+)[.]json$' and o.blob is null order by x.path, x.generation, x.seq
  loop
    begin
      r := convert_from(content('v68', v.path, v.blob), 'UTF8')::jsonb;
      continue when r ->> 'state' not in ('won','lost','postponed','cancelled','abandoned','void','invalid');
      m := jsonb_build_object('id', 'v68-' || (r ->> 'day') || '-' || (r ->> 'track'));
      select max(id) into last from v68_outcomes where prediction = m ->> 'id';
      insert into v68_outcomes (prediction, seal, state, score_a, score_b, winning_line, graded_at, replaces, blob)
        values (m ->> 'id', r ->> 'forecast', r ->> 'state', r #>> '{scores,0}', r #>> '{scores,1}', (r ->> 'line')::smallint, (r ->> 'at')::timestamptz, last, v.blob);
      n_graded := n_graded + 1;
    exception when others then
      problems := problems || jsonb_build_object(v.path, left(sqlerrm, 160));
    end;
  end loop;
  return jsonb_build_object('forecasts', n_new, 'grades', n_graded, 'problems', problems);
end $fn$;

create function ziczac_archive.v68_sync() returns jsonb language plpgsql set search_path = 'pg_catalog', 'ziczac_archive' as $fn$
begin
  return jsonb_build_object('copied', pull('v68', 45, 300), 'rows', v68_index());
end $fn$;

create function ziczac_archive.v68_health() returns jsonb language sql stable set search_path = 'pg_catalog', 'ziczac_archive' as $$
-- Counts and times alone: what the website may say about the copy. No record, no name and no score.
  with r as (select * from runs where source = 'v68' order by id desc limit 1), c as (select * from checks order by id desc limit 1),
       p as (select count(*) as forecasts, max(issued) as newest from v68_predictions), waiting as (
         select count(*) as n from versions x left join v68_predictions q using (path) where x.source = 'v68' and x.path ~ '^decisions/' and q.path is null)
  select jsonb_build_object('last_copy', (select at from r), 'delayed', coalesce((select now() - at > interval '75 minutes' from r), true), 'records', (select count(distinct path) from versions where source = 'v68'), 'versions', (select count(*) from versions where source = 'v68'),
    'missing', (select missing from r), 'held_back', (select held_back from r), 'problems', (select count(*) from r, jsonb_object_keys(r.problems)), 'forecasts', (select forecasts from p), 'newest_forecast', (select newest from p), 'without_rows', (select n from waiting),
    'outcomes', (select count(distinct prediction) from v68_outcomes), 'last_check', (select at from c), 'damaged', (select bad from c), 'checked_versions', (select versions from c), 'size', pg_size_pretty(pg_database_size(current_database())), 'nearly_full', pg_database_size(current_database()) > 400000000) $$;

create view ziczac_archive.v68_picks with (security_invoker = true) as
  select p.day, p.track, p.issued, p.first_kickoff, p.coverage, p.consensus, (select string_agg(home || ' v ' || away, ' + ' order by letter) from ziczac_archive.v68_matches m where m.prediction = p.id) as matches,
    (select string_agg(score_a || ' & ' || score_b, ', ' order by n) from ziczac_archive.v68_lines l where l.prediction = p.id) as five_lines, o.state, o.score_a, o.score_b, o.winning_line, p.seal
  from ziczac_archive.v68_predictions p left join lateral (select * from ziczac_archive.v68_outcomes o where o.prediction = p.id order by o.id desc limit 1) o on true;

revoke all on ziczac_archive.v68_picks from public, anon, authenticated, service_role;
revoke execute on all functions in schema ziczac_archive from public, anon, authenticated, service_role;

select cron.schedule('ziczac-v68', '11,31,51 * * * *', $$select ziczac_archive.v68_sync()$$);
