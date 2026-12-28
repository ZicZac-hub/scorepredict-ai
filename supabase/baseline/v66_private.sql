-- Schema v66_private as it stood in the production project on 28 December 2026, read back from the database.
-- Only for rebuilding an empty server: production already has it. The table that holds a delivery token is left out,
-- and so is the list of 435 earlier file versions that was imported once.
set search_path = public, extensions;
create extension if not exists pgcrypto with schema extensions;
create schema if not exists v66_private;
revoke all on schema v66_private from public, anon, authenticated;
alter default privileges in schema v66_private revoke execute on functions from public;

create table v66_private.records (
  path text not null,
  blob text not null,
  bytes bytea not null,
  sha256 text not null,
  recorded_at timestamp with time zone not null default clock_timestamp(),
  constraint records_blob_check CHECK ((blob ~ '^[0-9a-f]{40}$'::text)),
  constraint records_check CHECK ((sha256 = encode(digest(bytes, 'sha256'::text), 'hex'::text))),
  constraint records_pkey PRIMARY KEY (path, blob)
);
alter table v66_private.records enable row level security;

create table v66_private.catalog (
  path text not null,
  blob text not null,
  size_bytes bigint not null,
  revision text not null,
  source_commit text,
  constraint catalog_pkey PRIMARY KEY (path)
);
alter table v66_private.catalog enable row level security;

create table v66_private.sync_runs (
  id bigint not null generated always as identity,
  at timestamp with time zone not null default clock_timestamp(),
  revision text,
  expected integer,
  added integer,
  missing integer,
  issues jsonb,
  source_commit text,
  constraint sync_runs_pkey PRIMARY KEY (id)
);
alter table v66_private.sync_runs enable row level security;

create table v66_private.previous (
  path text not null,
  blob text not null,
  source_commit text not null,
  size_bytes integer not null,
  failures integer not null default 0,
  constraint previous_pkey PRIMARY KEY (path, blob)
);
alter table v66_private.previous enable row level security;

CREATE UNIQUE INDEX v66_frozen ON v66_private.records USING btree (path) WHERE (split_part(path, '/'::text, 1) = ANY (ARRAY['decisions'::text, 'market_locks'::text, 'training'::text, 'raw'::text, 'grades'::text, 'market_grades'::text, 'history'::text]));

CREATE OR REPLACE FUNCTION v66_private.reject_change()
 RETURNS trigger
 LANGUAGE plpgsql
 SET search_path TO ''
AS $function$
begin raise exception 'V66 receipts are append-only'; end; $function$;

CREATE OR REPLACE FUNCTION v66_private.sync(max_count integer DEFAULT 25, refresh boolean DEFAULT true)
 RETURNS jsonb
 LANGUAGE plpgsql
 SET search_path TO 'pg_catalog', 'v66_private', 'extensions'
AS $function$
declare
 source_ref text; r record; response record; tree jsonb; rev text; data bytea; doc jsonb;
 inserted int:=0; total int; pending int; started timestamptz:=clock_timestamp();
 problems jsonb:='{}'::jsonb;
begin
 if not pg_try_advisory_xact_lock(661485) then return '{"busy":true}'::jsonb; end if;
 perform set_config('http.curlopt_timeout_ms','12000',true);
 if refresh then
    select status,content into response from extensions.http_get('https://api.github.com/repos/ZicZac-hub/scorepredict-ai/git/ref/heads/main');
    if response.status<>200 then raise exception 'GitHub head HTTP %',response.status; end if;
    source_ref:=response.content::jsonb#>>'{object,sha}';
    if source_ref is null or source_ref !~ '^[a-f0-9]{40}$' then raise exception 'GitHub head invalid';end if;
    select status,content into response from extensions.http_get('https://api.github.com/repos/ZicZac-hub/scorepredict-ai/git/trees/'||source_ref||':data/zz_agents/v66?recursive=1');
    if response.status<>200 then raise exception 'GitHub inventory HTTP %',response.status; end if;
    tree:=response.content::jsonb;
    rev:=tree->>'sha';
    if (tree->>'truncated')::boolean is distinct from false or rev !~ '^[a-f0-9]{40}$' or jsonb_array_length(tree->'tree')<10 then
      raise exception 'Invalid or incomplete GitHub inventory';
    end if;
    insert into catalog(path,blob,size_bytes,revision,source_commit)
    select p->>'path',p->>'sha',(p->>'size')::bigint,rev,source_ref from jsonb_array_elements(tree->'tree') p
      where p->>'type'='blob' and p->>'mode'='100644' and p->>'path' ~ '^[A-Za-z0-9_./-]+[.]json$' and p->>'path' not like '%..%' and p->>'sha' ~ '^[a-f0-9]{40}$'
    on conflict(path) do update set blob=excluded.blob,size_bytes=excluded.size_bytes,revision=excluded.revision,source_commit=excluded.source_commit;
 else
    select revision,source_commit into rev,source_ref from catalog where path='accuracy.json';
 end if;
 select count(*) into total from catalog where revision=rev;
 if total<10 then raise exception 'Missing V66 inventory';end if;
 for r in select c.* from file_index c left join records a on a.path=c.record_path and a.blob=c.blob and (c.history_sha is null or c.history_sha=a.sha256)
   where a.path is null and c.revision=rev
   order by case split_part(c.path,'/',1) when 'decisions' then 0 when 'market_locks' then 0 when 'results' then 1 when 'agents' then 2 when 'training' then 3 else 4 end, c.path
   limit least(60,greatest(1,max_count))
 loop
  exit when clock_timestamp()-started>interval '18 seconds';
  begin
    if r.size_bytes>25000000 then raise exception 'record beyond bound'; end if;
    select status,content into response from extensions.http_get('https://raw.githubusercontent.com/ZicZac-hub/scorepredict-ai/'||source_ref||'/data/zz_agents/v66/'||r.path);
    if response.status<>200 then
        problems:=problems||jsonb_build_object(r.path,'HTTP '||response.status); continue;
    end if;
    data:=convert_to(response.content,'UTF8');
    if octet_length(data)<>r.size_bytes or encode(extensions.digest(convert_to('blob '||octet_length(data),'UTF8')||decode('00','hex')||data,'sha1'),'hex')<>r.blob then
        problems:=problems||jsonb_build_object(r.path,'recheck changed source');continue;
    end if;
    doc:=response.content::jsonb;
    if jsonb_typeof(doc)<>'object' then raise exception 'non-object'; end if;
    if split_part(r.path,'/',1) in ('decisions','market_locks') and (
       coalesce(doc->>'sha','') !~ '^[a-f0-9]{64}$' or coalesce(jsonb_array_length(doc#>'{pair,lines}'),0)<>5
       or (doc->>'issued')::timestamptz is null
       or exists (select from jsonb_array_elements(doc->'games') game where (game->>'ko')::numeric <=extract(epoch from (doc->>'issued')::timestamptz))
    ) then raise exception 'lock validation'; end if;
    if r.history_sha is not null and encode(extensions.digest(data,'sha256'),'hex')<>r.history_sha then raise exception 'invalid history hash'; end if;
    insert into records(path,blob,bytes,sha256) values(r.record_path,r.blob,data,encode(extensions.digest(data,'sha256'),'hex')) on conflict(path,blob) do nothing;
    inserted:=inserted+1;
  exception when others then
    problems:=problems||jsonb_build_object(r.path,SQLSTATE);
  end;
 end loop;
 select count(*) into pending from file_index c left join records a on a.path=c.record_path and a.blob=c.blob and (c.history_sha is null or c.history_sha=a.sha256) where c.revision=rev and a.path is null;
 insert into sync_runs(revision,expected,added,missing,issues,source_commit) values(rev,total,inserted,pending,problems,source_ref);
 return jsonb_build_object('revision',rev,'expected',total,'inserted',inserted,'pending',pending,'problems',problems);
end;$function$;

CREATE OR REPLACE FUNCTION v66_private.backfill()
 RETURNS integer
 LANGUAGE plpgsql
 SET search_path TO 'pg_catalog', 'v66_private', 'extensions'
AS $function$
declare r record;reply record;data bytea;started timestamptz:=clock_timestamp();n int:=0;
begin
 if not pg_try_advisory_xact_lock(661486) then return 0;end if;
 for r in select p.* from previous p left join records a using(path,blob) where a.path is null and p.failures<5 order by failures,source_commit,path limit 32 loop
   exit when clock_timestamp()-started>interval '18 seconds';
   begin
     if r.path !~ '^[A-Za-z0-9_./-]+[.]json$' or r.path like '%..%' or r.source_commit !~ '^[a-f0-9]{40}$' then raise exception 'invalid'; end if;
     select status,content into reply from extensions.http_get('https://raw.githubusercontent.com/ZicZac-hub/scorepredict-ai/'||r.source_commit||'/data/zz_agents/v66/'||r.path);
     data:=convert_to(reply.content,'UTF8');
     if reply.status<>200 or octet_length(data)<>r.size_bytes or encode(extensions.digest(convert_to('blob '||octet_length(data),'UTF8')||decode('00','hex')||data,'sha1'),'hex')<>r.blob or jsonb_typeof(reply.content::jsonb)<>'object' then raise exception 'invalid';end if;
     insert into records(path,blob,bytes,sha256) values (r.path,r.blob,data,encode(extensions.digest(data,'sha256'),'hex')) on conflict (path,blob) do nothing;
     n:=n+1;
   exception when others then
     update previous set failures=failures+1 where path=r.path and blob=r.blob;
   end;
 end loop;
 if not exists(select from previous p left join records a using(path,blob) where a.path is null and p.failures<5) and exists(select from cron.job where jobname='v66-prior-versions') then
  perform cron.unschedule('v66-prior-versions');
 end if;
 return n;
end;$function$;

create view v66_private.file_index with (security_invoker = true) as
WITH f AS (
         SELECT c.path,
            c.blob,
            c.size_bytes,
            c.revision,
            c.source_commit,
            "substring"(c.path, '^history/((?:agents|previews|market_previews|market_results|results|skips|usage)/[a-zA-Z0-9_.-]+|market_status|collection|accuracy)/[0-9a-f]{64}[.]json$'::text) AS original
           FROM v66_private.catalog c
        )
 SELECT path,
    blob,
    size_bytes,
    revision,
    source_commit,
    COALESCE((original || '.json'::text), path) AS record_path,
        CASE
            WHEN (original IS NOT NULL) THEN "substring"(path, '/([0-9a-f]{64})[.]json$'::text)
            ELSE NULL::text
        END AS history_sha
   FROM f;

create view v66_private.restore_files with (security_invoker = true) as
SELECT c.path,
    c.blob,
    c.revision,
    c.source_commit,
    r.sha256,
    r.bytes,
    r.recorded_at,
    c.record_path
   FROM (v66_private.file_index c
     JOIN v66_private.records r ON (((r.path = c.record_path) AND (r.blob = c.blob) AND ((c.history_sha IS NULL) OR (r.sha256 = c.history_sha)))));

create view v66_private.health with (security_invoker = true) as
SELECT at,
    revision,
    source_commit,
    expected,
    added,
    missing,
    issues,
    versions,
    frozen,
    agent_count,
    pg_size_pretty(pg_database_size(current_database())) AS database_size,
    pg_size_pretty(pg_total_relation_size('v66_private.records'::regclass)) AS archive_size,
    (pg_database_size(current_database()) > 400000000) AS capacity_warning,
    ((now() - at) > '00:15:00'::interval) AS delayed
   FROM ( SELECT sync_runs.at,
            sync_runs.revision,
            sync_runs.source_commit,
            sync_runs.expected,
            sync_runs.added,
            sync_runs.missing,
            sync_runs.issues,
            ( SELECT count(*) AS count
                   FROM v66_private.records) AS versions,
            ( SELECT count(*) AS count
                   FROM v66_private.records
                  WHERE ((records.path ~~ 'decisions/%'::text) OR (records.path ~~ 'market_locks/%'::text))) AS frozen,
            ( SELECT count(DISTINCT records.path) AS count
                   FROM v66_private.records
                  WHERE (records.path ~~ 'agents/%'::text)) AS agent_count
           FROM v66_private.sync_runs
          WHERE (sync_runs.source_commit IS NOT NULL)
          ORDER BY sync_runs.id DESC
         LIMIT 1) h;

create trigger v66_immutable before delete or update or truncate on v66_private.records for each statement execute function v66_private.reject_change();
revoke all on all tables in schema v66_private from public, anon, authenticated;
revoke execute on all functions in schema v66_private from public, anon, authenticated;
