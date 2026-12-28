-- The archive's timetable, and room for it: the free plan ends at 500 MB.
--
-- V66 writes a full forecast of every match for eight days ahead again and again. Those previews are provisional and
-- were three quarters of the V66 archive after its first eight hours. The database now keeps at most two a day of each
-- of the next two match days. Every lock, result, grade and agent report is saved as before, and first.

create function v66_private.deferred(p_path text, p_record text) returns boolean language sql stable set search_path = '' as $$
  select case
    when p_record like 'previews/%' then room.short or p_path like 'history/%'
      or substring(p_record from '^previews/([0-9]{4}-[0-9]{2}-[0-9]{2})')::date > (now() at time zone 'Australia/Sydney')::date + 2
      or exists (select from v66_private.records r where r.path = p_record and r.recorded_at > now() - interval '12 hours')
    when split_part(p_path, '/', 1) in ('decisions','market_locks','results','market_results','grades','market_grades','agents') then false
    else room.short end
  from (select pg_database_size(current_database()) > 420000000 as short) room $$;
revoke execute on function v66_private.deferred(text, text) from public, anon, authenticated, service_role;
alter table v66_private.sync_runs add column held_back int;

CREATE OR REPLACE FUNCTION v66_private.sync(max_count integer DEFAULT 25, refresh boolean DEFAULT true)
 RETURNS jsonb
 LANGUAGE plpgsql
 SET search_path TO 'pg_catalog', 'v66_private', 'extensions'
AS $function$
declare
 source_ref text; r record; response record; tree jsonb; rev text; data bytea; doc jsonb;
 inserted int:=0; total int; pending int; held int; started timestamptz:=clock_timestamp();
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
   where a.path is null and c.revision=rev and not deferred(c.path,c.record_path)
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
 select count(*) filter (where not deferred(c.path,c.record_path)),count(*) filter (where deferred(c.path,c.record_path)) into pending,held from file_index c left join records a on a.path=c.record_path and a.blob=c.blob and (c.history_sha is null or c.history_sha=a.sha256) where c.revision=rev and a.path is null;
 insert into sync_runs(revision,expected,added,missing,issues,source_commit,held_back) values(rev,total,inserted,pending,problems,source_ref,held);
 return jsonb_build_object('revision',rev,'expected',total,'inserted',inserted,'pending',pending,'held_back',held,'problems',problems);
end;$function$;

create or replace view v66_private.health with (security_invoker = true) as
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
    ((now() - at) > '00:15:00'::interval) AS delayed,
    held_back
   FROM ( SELECT sync_runs.at,
            sync_runs.revision,
            sync_runs.source_commit,
            sync_runs.expected,
            sync_runs.added,
            sync_runs.missing,
            sync_runs.issues,
            sync_runs.held_back,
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

select cron.schedule('ziczac-agents', '7,27,47 * * * *', $$select ziczac_archive.pull('agents', 40)$$);
select cron.schedule('ziczac-history', '17 * * * *', $$select ziczac_archive.pull('history', 90)$$);
select cron.schedule('ziczac-verify', '38 16 * * *', $$select ziczac_archive.verify()$$);
