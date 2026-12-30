"""Extra pre-match evidence on the same later dates. No production imports this file.

Install research-requirements.txt. Run with python research/v68/evidence_trials.py. Small fixed perturbations, no
coefficient search. Each feature falls back to the baseline if evidence is missing.
"""
from collections import defaultdict
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np

import engines_study as study
from later_days import C, M, MARKET, ROOT, SETTINGS, market, variants
import v64_data as news
import v67_football as football
import v67_results as results
import v68_select as selection
import v67_players as players


def tilt(g, a, b):
    q = g*np.exp(np.clip(a, -.08, .08)*M.H + np.clip(b, -.08, .08)*M.A)
    return q/q.sum()


def experiments(m, foot, base, ids):
    stats = football.statistics_log(ROOT)
    sheets = players.elevens(ROOT, C.stamp(float(max(m.t))))
    hist, leagues = defaultdict(list), defaultdict(list)
    for k, r in enumerate(foot.rows):
        for side, team in enumerate(r[3:5]):
            hist[team].append((k, side))
        leagues[r[7]].append(k)
    qs = {k: base.copy() for k in ('lineups', 'absences', 'measured-xG', 'movement', 'small', 'low')}
    tags = defaultdict(set)
    for i in ids:
        ko = C.stamp(float(m.t[i]))
        cut = ko - timedelta(hours=1)
        end = C.midnight(m.day[i]).timestamp()
        start = ko.timestamp()-365*86400
        def earlier(k):
            return start <= foot.t[k] < end and foot.known[k] < end
        f = dict(fixture_id=str(m.ids[i]), league_id=m.league[i], kickoff_utc=ko.isoformat())
        g = base[i]
        older = [k for k in leagues[m.league[i]] if earlier(k)]
        for name, flag in [('small', len(older) < 100),
                           ('low', len(older) >= 30 and foot.goals[older].sum() < 2.4*len(older))]:
            if flag:
                tags[name].add(i)
                soft = g**.95
                qs[name][i] = soft/soft.sum()
        eleven, _ = players.published(ROOT, f, cut)
        xg, rotation = [], []
        if eleven:
            tags['confirmed'].add(i)
        for team, side in zip(m.teams[i], ('home', 'away')):
            matches = [(k, s) for k, s in hist[team] if earlier(k)][-10:]
            values, changed = [], None
            for k, s in matches:
                fid = str(foot.rows[k][2])
                got = [v for t, v in stats.get(fid, ()) if t <= cut.timestamp()]
                if got and None not in got[-1][:2]:
                    values.append(got[-1][s]-foot.goals[k, s])
                last = sheets.get((fid, str(team)))
                if eleven and last and C.utc(last[-1]) <= cut:
                    changed = len(set(eleven[side][0]) - set(last[0]))
            xg.append(.06*np.mean(values) if len(values) >= 3 else None)
            rotation.append(changed)
        if None not in rotation:
            tags['lineups'].add(i)
            d = .01*(rotation[1]-rotation[0])
            qs['lineups'][i] = tilt(g, d, -d)
        if None not in xg:
            tags['measured-xG'].add(i)
            qs['measured-xG'][i] = tilt(g, *xg)
        n = news.team_news(ROOT, f, cut)
        if n['missing'] is not None:
            tags['absences'].add(i)
            d = .01*(n['missing']['away'] - n['missing']['home'])
            qs['absences'][i] = tilt(g, d, -d)
        old, _ = market.answer(ROOT, f, ko-timedelta(hours=6), MARKET)
        if old:
            tags['movement'].add(i)
            adj = np.maximum(g + .1*(m.q['Bookmakers alone'][i]-old['grid']), 1e-12)
            qs['movement'][i] = adj/adj.sum()
    return qs, tags


def compare(m, qs, tags, ids, label):
    pairs = study.separate(m, ids)
    base = qs['V68']
    ref, expected = study.played(m, base, pairs, 'B')
    print('SAMPLE', label, len(ids), len(pairs), sum(ref), round(sum(expected), 3), sorted(set(m.day[ids])))
    for flag, flag_ids in tags.items():
        sub = [k for k, (i, j) in enumerate(pairs) if i in flag_ids or j in flag_ids]
        print('EXPOSED', flag, len(set(ids) & flag_ids), len(sub), sum(ref[k] for k in sub), round(sum(expected[k] for k in sub), 3))
    for name, g in qs.items():
        hits, _ = study.played(m, g, pairs, 'B')
        daily = study.best(m, g, ids, 1)
        one = study.played(m, g, daily, 'B')[0]
        loss = -np.log(np.maximum(1e-15, g[ids, *m.at[ids].T]))
        changed = int((np.max(abs(g[ids]-base[ids]), axis=(1,2)) > 1e-10).sum())
        print('ARM', name, changed, round(float(loss.mean()), 6), sum(hits), study.paired(hits, ref), 'one', sum(one), len(one))
    for name in M.STRATEGIES:
        hits, _ = study.played(m, base, pairs, name)
        daily = study.best(m, base, ids, 1)
        one = study.played(m, base, daily, name)[0]
        print('WRITE', name, sum(hits), study.paired(hits, ref), 'one', sum(one), len(one))
    for keep in (.9, .925, .975, .99):
        hits, _ = study.played(m, base, pairs, 'B', keep)
        print('KEEP', keep, sum(hits), study.paired(hits, ref))
    for day in sorted(set(m.day[ids])):
        these = [k for k, (i, _) in enumerate(pairs) if m.day[i] == day]
        print('DATE', day, len(these), sum(ref[k] for k in these), round(sum(expected[k] for k in these), 3))


def midnight(m, w):
    """Two actual common-cutoff slates. Use only earlier training days, both arms on midnight prices."""
    scores = results.Scores(ROOT, C.utc(C.read(ROOT / "v68/agents/pair-selection.json")["finished"]))
    for day in ('2026-12-30', '2026-12-31'):
        at = C.midnight(day)
        idx = np.flatnonzero(m.day == day)
        if len(idx):
            weights = w[idx[0]]
        else:
            past = (m.day < day) & (m.known < at.timestamp())
            weights = study.fit(study.chances(m)[past], steps=20000)
        s = {**SETTINGS, "weights": dict(zip(C.ENGINES, weights))}
        _, games, recs, _ = selection.ask_all(ROOT, day, lambda: at)
        rows, lost = selection.rows_of(games, recs, s)
        rows = [r for r in rows if C.utc(r["fixture"]["kickoff_utc"]) >= at+C.LAST_LOCK+C.PRICE_LEAD]
        earlier = at - timedelta(minutes=14)
        stable = [r for r in rows if market.answer(ROOT, r["fixture"], earlier, MARKET, until=at+C.PRICE_LEAD)[0]]
        print('MIDNIGHT', day, weights, [r['fixture']['fixture_id'] for r in rows],
              [r['fixture_id'] for r in lost if not r['why'].startswith('V67: prices')])
        for which, eligible in [('already priced', stable), ('wider', rows)]:
            pairs, _ = selection.pairs_of(eligible)
            if not pairs:
                print('PICK', day, which, len(eligible), 'no pair')
                continue
            _, i, j = pairs[0]
            a, b = selection.ordered(eligible[i], eligible[j])
            found = [scores.of(x['fixture'], at) for x in (a, b)]
            lines = selection.lines_for(a, b, s)
            hit = (tuple(tuple(x[1]) for x in found) in {r[1:] for r in lines}
                   if lines and all(x[0] == 'finished' for x in found) else None)
            print('PICK', day, which, len(eligible), [x['fixture']['fixture_id'] for x in (a,b)], found, hit)


def run(work):
    m, _, foot = study.gathered(SimpleNamespace(root=ROOT, work=work))
    assert all(t >= C.midnight(day).timestamp() for day, t in zip(m.day, m.known))
    w, _, _, _ = study.nested(m, study.chances(m))
    held = [day for day in sorted(set(m.day)) if (m.known < C.midnight(day).timestamp()).sum() >= study.LEAST]
    ids = np.flatnonzero(np.isin(m.day, held))
    share = w[:, 0, None, None]/np.maximum(1-w[:, 1, None, None], 1e-12)
    qs = variants(*(m.q[k] for k in C.ENGINES), m.q['V64'], m.q['Bookmakers alone'], study.pooled(m, w), share)
    print('RECEIPTS', len(ids), int((m.known[ids] == m.t[ids]+3*3600).sum()))
    new, tags = experiments(m, foot, qs['V68'], ids)
    qs.update(new)
    compare(m, qs, tags, ids, 'all later dates')
    late = ids[m.day[ids] > '2026-12-27']
    if len(late):
        compare(m, qs, tags, late, 'after V65 fit')
    midnight(m, w)


if __name__ == '__main__':
    with TemporaryDirectory() as scratch:
        run(Path(scratch))
