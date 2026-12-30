"""Read-only V65 / V68 evidence checks and a bounded Claude review of the gaps.

Only the Claude worker calls this. Never issue a forecast, write to V65, use a
provider answer as evidence or send odds, names, scores, URLs or source text.
"""
import json
import math

import requests
import v62_prices as prices
import v65_double
import v65_early
import v66_evidence as evidence
import v67_football as football
import v67_market as market
import v67_players as players
import v68_ai as ai
import v68_config as C
import v68_select as S
from v68_view import View

# Only these locally detected problems can be prioritised. No model prose is published.
ACTIONS = {
    "prices": "Refresh rejected price lists and verify the provider and receipt times.",
    "expiring": "Check for replacement prices before the first list expires.",
    "absences": "Verify injuries and suspensions with an official club or competition source.",
    "lineups": "Check for confirmed starting elevens near kickoff.",
    "history": "Collect more verified team results before comparing form.",
    "xg": "Check measured expected goals for both teams. Keep model estimates separate.",
    "shots": "Check the original shot totals and shots on target for each team.",
    "conflict": "Resolve fixture identity or kickoff disagreement before comparing sources.",
    "unavailable": "Check the evidence reader and the saved records.",
}
MAX_TOKENS = 600
RESERVE_USD = .12  # bounded, anonymous, tool-free task. Charge the reserve if usage is unknown.


def _pairs(w, now):
    """Prefer sealed decisions. Never fall back to a withdrawn or replaced nomination."""
    out = []
    for offset in range(3):
        day = C.later(C.sydney_day(now), offset)
        try:
            path = w.root / 'zz_agents' / 'exact_five_big' / 'decisions' / (day + '.json')
            if path.exists():
                rec = C.read(path)
                if not (v65_double.slate.intact(rec) and rec['prediction_engine'] == 'V65'
                        and rec['status'] == 'frozen' and rec['day'] == day
                        and not rec.get('research_only') and C.utc(rec['issued']) <= now):
                    continue
                fs = [leg['fixture'] for leg in rec['legs']]
                kind = 'locked'
            else:
                if not v65_early.nomination(day, w.root):
                    continue
                rec = v65_early.saved(w.root, day)
                if C.utc(rec['asked']) > now:
                    continue
                fs, kind = rec['games'], 'named'
            if _eligible(fs, day, now):
                out.append(('V65', day, kind, fs))
        except C.BAD:
            continue
    for day, rec, locked in w.current():
        try:
            if locked and (not S.valid(rec) or rec['track'] != C.MAIN or rec['day'] != day or C.utc(rec['issued']) > now):
                continue
            if not locked and (C.utc(rec['cutoff']) > now or (S.preview_expires(rec) or now) <= now):
                continue
            fs = rec['fixtures']
            if _eligible(fs, day, now):
                out.append(('V68', day, 'locked' if locked else 'preview', fs))
        except C.BAD:
            continue
    return out


def _eligible(fs, day, now):
    return (len(fs) == 2 and len({str(f['fixture_id']) for f in fs}) == 2
            and len({str(f[k + '_team_id']) for f in fs for k in ('home', 'away')}) == 4
            and all(C.sydney_day(f['kickoff_utc']) == day and C.utc(f['kickoff_utc']) > now + ai.LAST
                    and all(str(f[k]).isascii() and str(f[k]).isdecimal() and int(f[k]) > 0
                            for k in ('fixture_id', 'home_team_id', 'away_team_id')) for f in fs))


def _measure(root, targets, now):
    hist = {int(f[side + '_team_id']): [] for f in targets for side in ('home', 'away')}
    for r in football.results(root, now)[0]:
        if max(r[:2]) <= now.timestamp():
            for team in r[3:5]:
                if team in hist:
                    hist[team].append(r)
    samples = {}
    for team, rows in hist.items():
        got = evidence.measured(root/'v47_pro_five'/'v51', rows, team, now.timestamp())['games']
        samples[str(team)] = dict(history=len(rows), xg=sum(g.get('xg') is not None for g in got),
                                  shots=sum(g.get('shots') is not None and g.get('shots_on_target') is not None for g in got))
    return samples


def _inspect(root, f, version, now, samples):
    issues = []
    teams = [samples[str(f[s + '_team_id'])] for s in ('home', 'away')]
    if version == 'V65':
        got = prices.for_fixture(root, f, now)
        count, why, expires = got['accepted'], None if got['ok'] else got['state'], got['expires']
    else:
        got, why = market.answer(root, f, now, C.read(root/'v67'/'market.json'), until=now+C.PRICE_LEAD)
        count, expires = (len(got['lists']), got['expires']) if got else (0, None)
    if why or not expires or C.utc(expires) <= now:
        issues.append('prices')
    elif C.utc(expires) <= now + C.timedelta(minutes=20):
        issues.append('expiring')
    missing = players.absences(root, f, now)
    lineup, received = players.published(root, f, now)
    if missing['state'] != 'reported':
        issues.append('absences')
    near = C.utc(f['kickoff_utc']) - now <= C.timedelta(minutes=130)
    if not lineup and near:
        issues.append('lineups')
    for metric, least in [('history', 10), ('xg', 3), ('shots', 3)]:
        if min(x[metric] for x in teams) < least:
            issues.append(metric)
    return dict(teams=teams, books=count, price_problem=why, expires=C.utc(expires).isoformat() if expires else None,
                absences=missing['state'], absence_receipt=missing.get('received'), lineup='confirmed' if lineup else 'missing' if near else 'not due',
                lineup_receipt=received, issues=issues)


def inspect(w, now):
    pairs = _pairs(w, now)
    if not pairs:
        return []
    fixtures = [f for _, _, _, fs in pairs for f in fs]
    identity = {}
    for f in fixtures:
        identity.setdefault(str(f['fixture_id']), set()).add((str(f['home_team_id']), str(f['away_team_id']), C.utc(f['kickoff_utc'])))
    samples = _measure(w.root, fixtures, now)
    rows = []
    with View(w.root) as view:
        for version, day, kind, fs in pairs:
            for f in fs:
                fid = str(f['fixture_id'])
                row = dict(engine=version, day=day, kind=kind, fixture_id=fid, match=S.named(f), kickoff=f['kickoff_utc'])
                if len(identity[fid]) != 1:
                    row['issues'] = ['conflict']
                else:
                    try:
                        row.update(_inspect(w.root if version == 'V65' else view.root, f, version, now, samples))
                    except (*C.BAD, OSError):
                        row['issues'] = ['unavailable']
                rows.append(row)
    return rows


def packet(rows):
    # Strictly typed fields only. No fixture IDs, private text or predictions.
    return [dict(row=i, group=r['engine'], stage=r['kind'], issues=r['issues'], books=r.get('books'),
                 sample_counts=r.get('teams')) for i, r in enumerate(rows) if r['issues']]


def priorities(raw, rows):
    obj = json.loads(raw)
    order = obj['priority']
    if not isinstance(order, list) or not order or len(order) > 8:
        raise ValueError("bad review")
    accepted = []
    for item in order:
        i, code = item['row'], item['issue']
        if type(i) is not int or not 0 <= i < len(rows) or code not in ACTIONS or code not in rows[i]['issues']:
            raise ValueError("unverified issue")
        if (i, code) not in accepted:
            accepted.append((i, code))
    return [dict(row=i, issue=k, action=ACTIONS[k]) for i, k in accepted]


def _call(w, config, rows):
    key, model = config
    text = ('Rank actionable football data gaps for a human analyst. Price rejection and fixture conflicts can block selection. '
            'Prioritise missing independent evidence, especially when both teams have thin samples. '
            'These numbers are counts, not facts about player fitness. Rank at most 8 distinct row and issue combinations. '
            'Use ONLY issue codes already present on that row. Return only JSON of the form '
            '{"priority":[{"row":0,"issue":"prices"}]}. Do not forecast or invent information.\n'
            + json.dumps(packet(rows), separators=(',', ':')))
    if len(text.encode()) > 6000:
        raise ValueError("review too large")
    url, headers, _ = ai.body_of('claude', model, '')
    res = (w.post or requests.post)(url, headers={**headers, **ai.key_header('claude', key)},
         json=dict(model=model, max_tokens=MAX_TOKENS, messages=[dict(role='user', content=text)]), timeout=30, allow_redirects=False)
    res.raise_for_status()
    body = res.json()
    said, _, usage = ai.spoken('claude', body)
    if body.get('stop_reason') != 'end_turn' or usage['in'] <= 0 or usage['out'] <= 0:
        raise ValueError("incomplete response")
    return priorities(said, rows), usage


def review(w):
    """Run local checks at each pass. At most one additional Claude request per UTC day,
    sharing V68's spend and question counters. It cannot hold a lock or invent a fact.
    """
    now = C.utc(w.clock())
    day = now.date().isoformat()
    report = dict(at=now.isoformat(), rows=[], state='waiting for fixtures', weight=0, requests=0, dollars=0.)
    # Keep the lock and every stage ahead of this optional analysis.
    for d in w.days():
        rec = S.decision(w.root, d)
        if rec:
            moments = [C.utc(rec['first_kickoff']) - C.timedelta(minutes=k) for k in C.STAGES.values()]
        else:
            moments = list(S.opens(w.root, d, now))
        if any(abs((at-now).total_seconds()) < 540 for at in moments):
            return {**report, 'state': 'reserved for lock checks'}
    rows = report['rows'] = inspect(w, now)
    if not rows or not packet(rows):
        return {**report, 'state': 'no gaps flagged' if rows else report['state']}
    config = ai.configured(w.env)['claude']
    if ai.disabled(w.env) or isinstance(config, list):
        return {**report, 'state': 'switched off' if ai.disabled(w.env) else 'not configured'}
    if not any(r['engine'] == 'V65' or r['kind'] == 'locked' or C.midnight(r['day'])-now < C.timedelta(hours=3) for r in rows):
        return {**report, 'state': 'waiting for review window'}
    path = ai.state_path(w.root)
    ledger = C.read(path, {} if not path.exists() else None)
    if not isinstance(ledger, dict) or any(not isinstance(ledger.get(k, {}), dict) for k in ('services', 'spent', 'questions')):
        return {**report, 'state': 'unreadable budget'}
    prior = (ledger.get('services') or {}).get('claude') or {}
    receipt = C.folder(w.root)/'usage'/('review-'+day+'.json')
    fingerprint = C.digest([[(r['engine'], r['day'], r['kind'], r['fixture_id'], r['kickoff']) for r in rows], packet(rows)])
    if receipt.exists():
        old = C.read(receipt)
        if not C.intact(old):
            return {**report, 'state': 'invalid review receipt'}
        if old.get('state') in (*ai.AGAIN, 'refused'):
            return {**report, 'state': old['state']}
        if old.get('fingerprint') == fingerprint and old.get('state') == 'answered':
            ranked = priorities(json.dumps({'priority': old['priority']}), rows)
            return {**report, 'state': 'reviewed earlier', 'received': old['received'], 'priority': ranked}
        return {**report, 'state': 'daily review already attempted'}
    try:
        if prior.get('retry_at') and C.utc(prior['retry_at']) > now:
            return {**report, 'state': 'provider backoff'}
        spent = ledger.setdefault('spent', {})
        counts = ledger.setdefault('questions', {}).setdefault(day, {})
        used, asked = float(spent.get(day, 0.)), counts.get('claude', 0)
        if not math.isfinite(used) or used < 0 or type(asked) is not int or asked < 0:
            raise ValueError('invalid counters')
    except C.BAD:
        return {**report, 'state': 'unreadable budget'}
    if used + RESERVE_USD > ai.DAILY_USD or asked >= ai.PER_DAY - 2:
        return {**report, 'state': 'budget reserved for match research'}
    start = C.utc(w.clock())
    if start.date().isoformat() != day:
        return {**report, 'state': 'UTC day changed'}
    if any(start + ai.LAST >= C.utc(r['kickoff']) for r in rows):
        return {**report, 'state': 'too close to kickoff'}
    stamp = dict(at=report['at'], fingerprint=fingerprint, model=config[1], weight=0, state='reserved')
    if not C.write(receipt, C.seal(stamp), once=True):
        return {**report, 'state':'review already reserved'}
    counts['claude'] = counts.get('claude', 0) + 1
    spent[day] = round(used + RESERVE_USD, 5)
    C.write(path, ledger)
    report.update(requests=1)
    try:
        ranked, usage = _call(w, config, rows)
        done = C.utc(w.clock())
        if done < start or any(done >= C.utc(r['kickoff']) for r in rows):
            raise ValueError("outside forecast window")
        actual = ai.cost(config[1], usage)
        spent[day] = round(used + actual, 5)
        C.write(path, ledger)
        stamp.update(state='answered', priority=ranked, received=done.isoformat(), usage=usage, dollars=actual)
        report.update(state='answered', priority=ranked, received=done.isoformat(), dollars=actual)
    except Exception as exc:
        stamp.update(state=ai.fault(exc), reserved_usd=RESERVE_USD)
        report.update(state=stamp['state'], reserved_usd=RESERVE_USD)
    C.write(receipt, C.seal(stamp))
    return report
