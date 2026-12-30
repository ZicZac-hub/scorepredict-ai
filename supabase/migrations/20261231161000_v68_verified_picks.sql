-- A dispute is an archived result file but has no final row. Only the latest
-- version of this track can supply a result. Keep every earlier grade intact.
create or replace view ziczac_archive.v68_picks with (security_invoker = true) as
select p.day, p.track, p.issued, p.first_kickoff, p.coverage, p.consensus,
       (select string_agg(home || ' v ' || away, ' + ' order by letter)
          from ziczac_archive.v68_matches m where m.prediction = p.id) as matches,
       (select string_agg(score_a || ' & ' || score_b, ', ' order by n)
          from ziczac_archive.v68_lines l where l.prediction = p.id) as five_lines,
       o.state, o.score_a, o.score_b, o.winning_line, p.seal
  from ziczac_archive.v68_predictions p
  left join lateral (
      select blob from ziczac_archive.versions
       where source = 'v68' and path = 'results/' || to_char(p.day, 'YYYY-MM-DD') || '/' || p.track || '.json'
       order by generation desc, seq desc limit 1
  ) latest on true
  left join ziczac_archive.v68_outcomes o
    on o.prediction = p.id and o.seal = p.seal and o.blob = latest.blob
   and (o.state not in ('won', 'lost') or (
       o.graded_at > (select max(kickoff) from ziczac_archive.v68_matches m where m.prediction = p.id)
       and o.score_a ~ '^(0|[1-9][0-9]*)-(0|[1-9][0-9]*)$'
       and o.score_b ~ '^(0|[1-9][0-9]*)-(0|[1-9][0-9]*)$'
       and o.winning_line is not distinct from (
          select n from ziczac_archive.v68_lines l
           where l.prediction = p.id and l.score_a = o.score_a and l.score_b = o.score_b
       )
   ));

revoke all on ziczac_archive.v68_picks from public, anon, authenticated, service_role;
