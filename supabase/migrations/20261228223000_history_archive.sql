-- The project's organised history in PostgreSQL, beside the V66 records of schema v66_private.
--
-- The database reads the public GitHub repository by itself (extension http, started by pg_cron), so no password
-- or key is needed on GitHub, in the website or in this file. Nothing here is reachable through the public API.
--
--   source 'history'  branch history-archive: matches, teams, line-ups, injuries, statistics, price index, every
--                     engine's predictions and results, agent research, fitted weights, SHA-256 of every raw file
--   source 'agents'   main:data/zz_agents without v66: official and unofficial decisions, the prospective register,
--                     and every task each of the ten agents has run
--
-- History files only grow. A longer version of a file is therefore stored as its new end alone, and any version can
-- be put together again and compared with GitHub's own fingerprint. Nothing stored can be changed or deleted.

create schema if not exists ziczac_archive;
revoke all on schema ziczac_archive from public, anon, authenticated, service_role;
alter default privileges in schema ziczac_archive revoke execute on functions from public;

create table ziczac_archive.inventory (          -- what GitHub holds now
  source text not null check (source in ('history','agents')),
  path text not null check (path ~ '^[A-Za-z0-9_./-]+$' and path !~ '[.][.]'),
  blob text not null check (blob ~ '^[0-9a-f]{40}$'),
  size_bytes bigint not null,
  source_commit text not null check (source_commit ~ '^[0-9a-f]{40}$'),
  listed_at timestamptz not null default clock_timestamp(),
  primary key (source, path)
);
create table ziczac_archive.chunks (             -- the bytes, in order
  source text not null, path text not null,
  generation int not null check (generation > 0), seq int not null check (seq > 0),
  bytes bytea not null,
  saved_at timestamptz not null default clock_timestamp(),
  primary key (source, path, generation, seq)
);
create table ziczac_archive.versions (           -- each version GitHub had, and the chunks that make it
  source text not null, path text not null,
  blob text not null check (blob ~ '^[0-9a-f]{40}$'),
  generation int not null, seq int not null,
  size_bytes bigint not null, sha256 text not null check (sha256 ~ '^[0-9a-f]{64}$'),
  source_commit text not null,
  saved_at timestamptz not null default clock_timestamp(),
  primary key (source, path, blob),
  foreign key (source, path, generation, seq) references ziczac_archive.chunks
);
create unique index one_version_per_chunk on ziczac_archive.versions (source, path, generation, seq);
create table ziczac_archive.runs (
  id bigint generated always as identity primary key,
  at timestamptz not null default clock_timestamp(),
  source text not null, source_commit text,
  listed int, added int, added_bytes bigint, missing int, held_back int,
  problems jsonb not null default '{}', seconds numeric
);
create table ziczac_archive.checks (             -- every stored version rebuilt and compared
  id bigint generated always as identity primary key,
  at timestamptz not null default clock_timestamp(),
  versions int not null, bad int not null, detail jsonb not null default '[]', seconds numeric,
  server_started timestamptz not null default pg_postmaster_start_time()
);

create function ziczac_archive.reject_change() returns trigger language plpgsql set search_path = '' as $$
begin raise exception 'The archive is append-only'; end $$;
do $$
declare t text;
begin
  foreach t in array array['inventory','chunks','versions','runs','checks'] loop
    execute format('alter table ziczac_archive.%I enable row level security', t);
    execute format('revoke all on ziczac_archive.%I from public, anon, authenticated, service_role', t);
    if t <> 'inventory' then
      execute format('create trigger append_only before update or delete or truncate on ziczac_archive.%I for each statement execute function ziczac_archive.reject_change()', t);
    end if;
  end loop;
end $$;

create function ziczac_archive.git_blob(b bytea) returns text language sql immutable strict set search_path = '' as $$
  select encode(extensions.digest(convert_to('blob ' || octet_length(b), 'UTF8') || decode('00','hex') || b, 'sha1'), 'hex') $$;

create function ziczac_archive.content(p_source text, p_path text, p_blob text default null) returns bytea
language sql stable set search_path = '' as $$
  -- One stored version of a file, the newest by default.
  with v as (select * from ziczac_archive.versions where source = p_source and path = p_path and (p_blob is null or blob = p_blob)
             order by generation desc, seq desc limit 1)
  select string_agg(c.bytes, ''::bytea order by c.seq) from v join ziczac_archive.chunks c using (source, path, generation) where c.seq <= v.seq $$;

create function ziczac_archive.wanted(p_source text, p_path text) returns boolean language sql immutable set search_path = '' as $$
  select case p_source
    when 'history' then p_path ~ '[.](jsonl|jsonl[.]gz|csv|json|md)$'
    when 'agents' then p_path ~ '^(exact_five_big|unofficial_pairs|v65|runs|research|hit_miss)/.+[.]jsonl?$' or p_path in ('results.json','state.json','frozen.json')
  end $$;

create function ziczac_archive.essential(p_source text, p_path text) returns boolean language sql immutable set search_path = '' as $$
  -- Still saved when the free database is nearly full: decisions, registers, results and predictions.
  select case p_source when 'agents' then p_path ~ '^(exact_five_big|unofficial_pairs|v65/register)/'
                       else p_path ~ '^(prediction-history/(doubles/V6[3-9]|register|shadow|unofficial-pair)|finished-matches)/' end $$;

create function ziczac_archive.held_back(p_source text, p_path text) returns boolean language sql stable set search_path = '' as $$
  -- Working reports are rewritten every few minutes: at most one copy in six hours. Growing logs, write-once
  -- records and the history are never held back while there is room.
  select (pg_database_size(current_database()) > 420000000 and not ziczac_archive.essential(p_source, p_path))
      or (p_source = 'agents' and p_path !~ '^(runs|exact_five_big/decisions|unofficial_pairs/decisions|v65/(register|nominations|reviews))/'
          and exists (select from ziczac_archive.versions v where v.source = p_source and v.path = p_path and v.saved_at > now() - interval '6 hours')) $$;

create function ziczac_archive.pull(p_source text, p_seconds int default 45, p_files int default 400) returns jsonb
language plpgsql set search_path = 'pg_catalog', 'ziczac_archive', 'extensions' as $fn$
declare
  repo constant text := 'ZicZac-hub/scorepredict-ai';
  branch text := case p_source when 'history' then 'history-archive' when 'agents' then 'main' end;
  folder text := case p_source when 'agents' then 'data/zz_agents' else '' end;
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

create function ziczac_archive.verify() returns jsonb language plpgsql set search_path = 'pg_catalog', 'ziczac_archive', 'extensions' as $fn$
-- Puts every file together again from its chunks and compares both fingerprints, V66's records included. A file's
-- newest version covers every byte of the earlier ones, which are its beginnings: for those the lengths must agree.
declare started timestamptz := clock_timestamp(); k record; v record; whole bytea; n int := 0; m int; torn boolean; bad jsonb := '[]';
begin
  if not pg_try_advisory_xact_lock(661491) then return '{"busy": true}'; end if;
  for k in select distinct source, path, generation from chunks order by 1, 2, 3 loop
    select string_agg(c.bytes, ''::bytea order by c.seq), count(*) into whole, m from chunks c where (c.source, c.path, c.generation) = (k.source, k.path, k.generation);
    select * into v from versions x where (x.source, x.path, x.generation) = (k.source, k.path, k.generation) order by x.seq desc limit 1;
    select exists (select from (select c.seq, sum(octet_length(c.bytes)) over (order by c.seq) as upto from chunks c where (c.source, c.path, c.generation) = (k.source, k.path, k.generation)) c
      full join (select x.seq, x.size_bytes from versions x where (x.source, x.path, x.generation) = (k.source, k.path, k.generation)) x using (seq) where c.upto is distinct from x.size_bytes) into torn;
    n := n + m;
    if torn or v.blob is null or git_blob(whole) <> v.blob or encode(digest(whole, 'sha256'), 'hex') <> v.sha256 then bad := bad || jsonb_build_array(k.source || ':' || k.path); end if;
  end loop;
  if to_regclass('v66_private.records') is not null then
    for v in execute 'select path, blob, bytes, sha256 from v66_private.records' loop
      n := n + 1;
      if git_blob(v.bytes) <> v.blob or encode(digest(v.bytes, 'sha256'), 'hex') <> v.sha256 then bad := bad || jsonb_build_array('v66:' || v.path); end if;
    end loop;
  end if;
  insert into checks (versions, bad, detail, seconds) values (n, jsonb_array_length(bad), bad, round(extract(epoch from clock_timestamp() - started)::numeric, 1));
  return jsonb_build_object('versions', n, 'bad', bad);
end $fn$;

create view ziczac_archive.health with (security_invoker = true) as
  select r.source, r.at as last_run, r.source_commit, r.listed, r.missing, r.held_back, r.problems,
    now() - r.at > case r.source when 'history' then interval '2 hours 30 minutes' else interval '1 hour 15 minutes' end as delayed,
    (select max(saved_at) from ziczac_archive.versions v where v.source = r.source) as last_saved,
    (select count(*) from ziczac_archive.versions v where v.source = r.source) as versions,
    c.at as last_check, c.bad as last_check_bad, c.versions as last_check_versions,
    pg_size_pretty(pg_database_size(current_database())) as database_size, pg_database_size(current_database()) > 400000000 as nearly_full
  from (select distinct on (source) * from ziczac_archive.runs order by source, id desc) r
  left join lateral (select * from ziczac_archive.checks order by id desc limit 1) c on true;

create function ziczac_archive.lines(p_source text, p_pattern text) returns table (path text, line jsonb)
language sql stable set search_path = '' as $$
  -- The records inside the newest version of the matching open files. Closed .gz months are kept but not read here.
  select v.path, x::jsonb from (select distinct v.path from ziczac_archive.versions v where v.source = p_source and v.path ~ p_pattern and v.path ~ '[.]jsonl$') v,
    lateral regexp_split_to_table(convert_from(ziczac_archive.content(p_source, v.path), 'UTF8'), E'\n') x where x <> '' $$;

create view ziczac_archive.official_picks with (security_invoker = true) as
  select r ->> 'day' as day, coalesce(r ->> 'prediction_engine', r ->> 'version') as engine, r ->> 'status' as status, (r ->> 'cutoff')::timestamptz as cutoff,
    (r ->> 'issued')::timestamptz as locked_at, r -> 'lines' as five_lines, (r ->> 'coverage')::numeric as coverage, r #> '{v65,weights}' as weights, p.path, p.track
  from (select v.path, split_part(v.path, '/', 1) as track, convert_from(ziczac_archive.content('agents', v.path), 'UTF8')::jsonb as r
        from (select distinct path from ziczac_archive.versions where source = 'agents' and path ~ '^(exact_five_big|unofficial_pairs)/decisions/[0-9-]+[.]json$') v) p;

create view ziczac_archive.agent_work with (security_invoker = true) as
  select line ->> 'agent' as agent, left(line ->> 'at', 10) as day, count(*) as tasks, count(*) filter (where line ->> 'outcome' = 'done') as done,
    count(*) filter (where line ->> 'outcome' = 'failed') as failed, count(*) filter (where line ->> 'outcome' = 'retry') as retried,
    max((line ->> 'at')::timestamptz) as last_finished
  from ziczac_archive.lines('agents', '^runs/') group by 1, 2;

revoke all on ziczac_archive.health, ziczac_archive.official_picks, ziczac_archive.agent_work from public, anon, authenticated, service_role;
revoke execute on all functions in schema ziczac_archive from public, anon, authenticated, service_role;
