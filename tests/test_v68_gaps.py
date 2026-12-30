"""V65 and V68 evidence monitoring is separate from both scoring paths."""
import json
from types import SimpleNamespace

import pytest

import v47_pro_five as V
import v68_agents as agents
import v68_ai as ai
import v68_config as C
import v68_gaps as gaps

NOW = C.utc("2026-12-31T01:00:00Z")
DAY = "2026-12-31"
UTC_DAY = NOW.date().isoformat()


def after(minutes):
    return (NOW + C.timedelta(minutes=minutes)).isoformat()


def worker(root, post=None):
    return SimpleNamespace(root=root, env={"ANTHROPIC_API_KEY": "fake-test-key"}, current=lambda: [],
                           clock=lambda: NOW, days=lambda: [], post=post, s={})


def games():
    return [dict(fixture_id=str(i), home_team_id=str(i+10), away_team_id=str(i+20), home_team=f"Club {i}",
                 away_team=f"Visitor {i}", kickoff_utc=after(105+i)) for i in (1, 2)]


def nomination(root):
    folder = root / 'zz_agents' / 'v65' / 'nominations'
    folder.mkdir(parents=True)
    (root / 'v65').mkdir()
    (root / 'v65' / 'early.json').write_text(json.dumps(dict(mode='on', approved_by_owner=True)))
    rec = dict(day=DAY, games=games(), asked=after(-60), version=gaps.v65_early.VERSION)
    rec["record_sha256"] = V.digest(rec)
    path = folder / (DAY + '.json')
    path.write_text(json.dumps(rec))
    return path


def preview():
    return dict(cutoff=after(-5), fixtures=games(), matches=[dict(expires=after(12)), dict(expires=after(40))],
                first_kickoff=after(106))


def test_sealed_early_name_and_unexpired_preview_only(tmp_path):
    w = worker(tmp_path)
    path = nomination(tmp_path)
    rec = preview()
    w.current = lambda: [(DAY, rec, False)]
    assert [(x[0], x[2]) for x in gaps._pairs(w, NOW)] == [('V65', 'named'), ('V68', 'preview')]
    path.with_suffix('.withdrawn.json').write_text('{"reason":"postponed"}')
    assert not gaps._pairs(w, C.utc(after(12)))
    rec['cutoff'] = after(1)
    assert not gaps._pairs(w, NOW)
    rec['cutoff'] = after(-5)
    rec['fixtures'][0]['kickoff_utc'] = after(20)
    assert not gaps._pairs(w, NOW)


def test_never_fall_back_to_named_pair_after_bad_lock(tmp_path):
    nomination(tmp_path)
    p = tmp_path / 'zz_agents' / 'exact_five_big' / 'decisions' / (DAY+'.json')
    p.parent.mkdir(parents=True)
    p.write_text('{}')
    assert not gaps._pairs(worker(tmp_path), NOW)


def test_shared_fixture_conflict_and_unavailable_absences(tmp_path, monkeypatch):
    w = worker(tmp_path)
    path = nomination(tmp_path)
    old = path.read_bytes()
    rec = preview()
    rec['fixtures'][0]['kickoff_utc'] = after(108)
    w.current = lambda: [(DAY, rec, False)]
    counts = {str(i): dict(history=12, xg=4, shots=5) for i in (11, 12, 21, 22)}
    counts['12']['shots'] = counts['12']['xg'] = 0
    monkeypatch.setattr(gaps, '_measure', lambda *a: counts)
    monkeypatch.setattr(gaps.players, 'absences', lambda *a: dict(state='unsupported by provider'))
    monkeypatch.setattr(gaps.players, 'published', lambda *a: (None, None))
    monkeypatch.setattr(gaps.prices, 'for_fixture', lambda *a: dict(accepted=0, ok=False, expires=None, state='PROVIDER_EXPIRED'))
    monkeypatch.setattr(gaps.market, 'answer', lambda *a, **kw: (dict(lists=[1, 2, 3], expires=after(12)), None))
    rows = gaps.inspect(w, NOW)
    assert rows[0]['issues'] == rows[2]['issues'] == ['conflict']
    assert rows[1]['issues'] == ['prices', 'absences', 'lineups', 'xg', 'shots']
    assert rows[3]['issues'] == ['expiring', 'absences', 'lineups', 'xg', 'shots']
    assert rows[3]['books'] == 3 and path.read_bytes() == old


def test_only_measured_stats_received_by_cutoff_count(tmp_path, monkeypatch):
    t = NOW.timestamp()
    records = [(t-1000, t+10, 1, 11, 21), (t-2000, t-20, 2, 11, 21)]
    monkeypatch.setattr(gaps.football, 'results', lambda *a: (records, None))
    def measured(root, rows, team, cutoff):
        assert all(r[2] == 2 for r in rows) and cutoff == t
        return {'games': [dict(xg=0, shots=0, shots_on_target=0) for r in rows]}
    monkeypatch.setattr(gaps.evidence, 'measured', measured)
    sample = gaps._measure(tmp_path, games(), NOW)
    assert sample['11'] == dict(history=1, xg=1, shots=1)
    assert sample['12'] == dict(history=0, xg=0, shots=0)


@pytest.fixture
def rows(monkeypatch):
    out = [dict(engine=engine, day=DAY, kind=stage, match='Secret Team', fixture_id='987654', kickoff=after(100),
                books=2, issues=['prices', 'xg'], teams=[dict(history=20, shots=4, xg=2)]*2)
           for engine, stage in [('V65', 'named'), ('V68', 'preview')]]
    monkeypatch.setattr(gaps, 'inspect', lambda *a: out)
    return out


def reply(issue='xg'):
    text = json.dumps({'priority': [dict(row=1, issue=issue, action='unsolicited text'), dict(row=0, issue='prices')]})
    return SimpleNamespace(raise_for_status=lambda: None, json=lambda: {
        'content': [dict(type='text', text=text)], 'stop_reason': 'end_turn', 'usage': dict(input_tokens=200, output_tokens=50)})


def test_redacted_bounded_one_per_day_and_no_stale_priorities(tmp_path, rows):
    calls = []
    def post(url, **kw):
        calls.append(kw)
        return reply()
    w = worker(tmp_path, post)
    first = gaps.review(w)
    assert first['state'] == 'answered' and first['weight'] == 0 and first['requests'] == 1
    assert first['priority'][0]['action'] == gaps.ACTIONS['xg']
    assert 'tools' not in calls[0]['json'] and calls[0]['allow_redirects'] is False
    sent = json.dumps(calls[0]['json'])
    assert 'Secret Team' not in sent and '987654' not in sent and 'V65' in sent and 'V68' in sent
    assert gaps.review(w)['state'] == 'reviewed earlier'
    rows[0]['books'] = 4
    assert 'priority' not in gaps.review(w) and len(calls) == 1
    ledger = C.read(ai.state_path(tmp_path))
    assert ledger['questions'][UTC_DAY]['claude'] == 1
    assert ledger['spent'][UTC_DAY] == first['dollars'] > 0
    saved = ''.join(p.read_text() for p in tmp_path.rglob('*.json'))
    assert 'unsolicited text' not in saved and 'fake-test-key' not in saved


def test_invented_evidence_rejected_and_failure_retained(tmp_path, rows):
    w = worker(tmp_path, lambda *a, **kw: reply('lineups'))
    result = gaps.review(w)
    assert result['state'] == 'answer not usable' and 'priority' not in result
    assert C.read(ai.state_path(tmp_path))['spent'][UTC_DAY] == result['reserved_usd']
    again = gaps.review(w)
    assert again['state'] == result['state'] and again['requests'] == 0


@pytest.mark.parametrize('ledger,word', [
    ({'questions': {UTC_DAY: {'claude': 6}}}, 'budget reserved'),
    ({'spent': {UTC_DAY: 1.93}}, 'budget reserved'),
    ({'services': {'claude': {'retry_at': after(5)}}}, 'provider backoff'),
    ({'spent': {UTC_DAY: 'xyz'}}, 'unreadable budget'),
    ({'questions': {UTC_DAY: {'claude': -1}}}, 'unreadable budget')])
def test_existing_limits_and_malformed_ledger(tmp_path, rows, ledger, word):
    C.write(ai.state_path(tmp_path), ledger)
    result = gaps.review(worker(tmp_path, lambda *a, **kw: pytest.fail('network')))
    assert result['state'].startswith(word) and result['requests'] == 0
    assert C.read(ai.state_path(tmp_path)) == ledger


@pytest.mark.parametrize('env', [{}, {'V68_AI': 'off'}, {'LLM_RESEARCH_ENABLED': 'false'}])
def test_local_checks_without_model(tmp_path, rows, env):
    w = worker(tmp_path)
    w.env = {**w.env, **env} if env else {}
    result = gaps.review(w)
    assert result['state'] in ('switched off', 'not configured') and result['rows'] == rows
    assert result['requests'] == 0 and not ai.state_path(tmp_path).exists()


def test_do_not_delay_lock(tmp_path, monkeypatch):
    w = worker(tmp_path)
    w.days = lambda: [DAY]
    monkeypatch.setattr(gaps.S, 'opens', lambda *a: [C.utc(after(8))])
    monkeypatch.setattr(gaps, 'inspect', lambda *a: pytest.fail("heavy check near lock"))
    assert gaps.review(w)['state'] == 'reserved for lock checks'


def test_recheck_at_price_expiry_unless_lock_is_close(tmp_path, monkeypatch):
    w = worker(tmp_path)
    rec = preview()
    monkeypatch.setattr(gaps.S, 'outlooks', lambda *a: {})
    def due(age, next_event):
        C.write(C.path_of(tmp_path, 'outlook', DAY), dict(at=after(-age), forecast=rec))
        return agents.look_ahead(w, {DAY: dict(state='open', next=after(next_event))})
    assert due(10, 60) == []
    rec['matches'][1]['expires'] = after(-1)
    assert due(2, 60) == [] and due(10, 8) == []
    assert due(10, 60) == [DAY]


def test_agent_sends_only_checked_priorities_to_system_page(tmp_path, rows):
    import v68_site
    w = worker(tmp_path, lambda *a, **kw: reply())
    w.dossiers = lambda: []
    rec, _ = agents.run_agent(w, 'claude-research')
    assert rec['status'] == 'successful' and rec['requests'] == 1
    assert rec['evidence']['services']['claude']['state'] == 'waiting for a pair'
    page = v68_site.system(tmp_path, NOW, {})
    assert page['data_review']['state'] == 'answered'
    assert page['data_review']['rows'] == rows
    assert rec['recommendations'][0].startswith('V68 Secret Team - Check measured')
    assert 'fake-test-key' not in json.dumps(page) and 'unsolicited text' not in json.dumps(page)
