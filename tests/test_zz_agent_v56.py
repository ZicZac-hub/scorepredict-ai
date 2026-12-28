from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import numpy as np
import pytest

import v54_prices as refresh
import v56_double as D
import zz_agents as Z
from zz_agent_tools import FIVE_TASKS, read, write

NOW = datetime(2026, 12, 20, 16, 25, tzinfo=timezone.utc)
DAY = "2026-12-21"
KO = NOW + 35*D.MINUTE
PATH = "v47_pro_five/v52_game_sets/" + DAY
PROBS = {(h, a): (4-h)*(4-a)/100 for h in range(4) for a in range(4)}
GRID = D.model.to_matrix(PROBS).tolist()


def game(i):
    return {"fixture_id": str(i), "home_team_id": str(2*i), "away_team_id": str(2*i+1),
            "home_team": "Team " + str(2*i), "away_team": "Team " + str(2*i+1),
            "kickoff_utc": KO.isoformat(), "provider": "API-Football", "league_id": 50}


def save(root, i):
    write(root / PATH / f"{i}.json", D.seal({"fixture": game(i), "sydney_date": DAY, "status": "frozen",
          "prospective": True, "cutoff_utc": (NOW - 25*D.MINUTE).isoformat(), "v52_grid": GRID,
          "predicted_at_utc": (NOW-24*D.MINUTE).isoformat(), "market_grid": GRID,
          "evidence": {"core_evidence": True}}))


def quotes(ages=(35, 45, 95), seen=2):
    return [{"market": "correct_score_90min", "kickoff_utc": KO.isoformat(), "bookmaker": "book "+str(i),
             "observed_at_utc": (NOW - seen*D.MINUTE).isoformat(), "updated_at_utc": (NOW-age*D.MINUTE).isoformat(),
             "score": score, "decimal_odds": .9/prob} for i, age in enumerate(ages) for score, prob in PROBS.items()]


def context(root, now=NOW, agent="zz-pairs"):
    o = Z.Orchestrator(root, now=now, env={})
    o.load()
    return Z.Context(o, agent, {"kind": FIVE_TASKS[agent][0]})


@pytest.fixture
def pool(tmp_path, monkeypatch):
    for i in (1, 2):
        save(tmp_path, i)
    monkeypatch.setattr(D.V, "load_quotes", lambda *_: quotes())
    monkeypatch.setattr(D.sources, "evidence", lambda *args, **kw: {
        "lineups": {"found": True, "seen_at_utc": (NOW-D.MINUTE).isoformat(), "source": "api_football"},
        "injuries": {"found": True, "status": "feed_unknown"}})
    return tmp_path


def test_coverage_and_age_are_not_implied_by_a_successful_request(tmp_path, monkeypatch):
    for status in ("feed_not_covered", "team_mismatch", "feed_unknown", "not_checked"):
        assert not D.F.injury_covered({"found": True, "status": status})
    for status in ("reported", "none_reported"):
        assert D.F.injury_covered({"found": True, "status": status})
    monkeypatch.setattr(D.V, "load_quotes", lambda *_: quotes([500, 500, 500]))
    monkeypatch.setattr(D.V, "_last_capture", lambda *_: NOW-D.MINUTE)
    monkeypatch.setattr(refresh, "locking_soon", lambda *a, **kw: [(KO, game(1), D.MINUTE)])
    report = refresh.run(tmp_path, NOW, D.MINUTE, environ={})
    assert report["priced_within_the_hour"] == 1 and report["provider_fresh"] == 0
    assert not D.prices(tmp_path, game(1), NOW)
    monkeypatch.setattr(D.V, "load_quotes", lambda *_: quotes([20, 22, 361]))
    assert not D.prices(tmp_path, game(1), NOW)
    monkeypatch.setattr(D.V, "load_quotes", lambda *_: quotes(seen=-1))
    assert not D.prices(tmp_path, game(1), NOW)


def test_bounded_requests_skip_official_and_respect_reserves(pool, monkeypatch):
    for i in range(3, 6):
        save(pool, i)
    write(pool / "v47_pro_five/v52_sets" / (DAY + ".json"), {"fixtures": [game(1), game(2)]})
    api = SimpleNamespace(calls=0, ready=True)
    asked = []
    def capture(root, f, *args, **kw):
        api.calls += 1
        asked.append(f["fixture_id"])
        return {"new_parts": ["lineups"]}
    monkeypatch.setattr(D.sources, "capture_lineups", capture)
    for account in (None, {}, {"used_today": 85, "limit_day": 100}):
        assert D.collect(pool, NOW, api, None, account)["asked"] == 0
    assert D.collect(pool, NOW, api, None, {"used_today": 10, "limit_day": 100}) == {"asked": 2, "saved": 2}
    assert asked == ["3", "4"]


def test_lock_is_single_independent_and_audited(pool):
    c = context(pool)
    assert D.select(c)["metrics"]["slates"][0]["status"] == "saved"
    path = D.folder(pool) / "decisions" / (DAY+".json")
    before = path.read_bytes()
    r = read(path)
    assert r["research_only"] and len(set(map(tuple, r["lines"]))) == 5
    assert not any(l["injury_feed"] for l in r["legs"])
    assert D.audit(c)["metrics"]["pending"] == 1
    D.select(context(pool, NOW+2*D.MINUTE))
    assert before == path.read_bytes() and not (pool / "v47_pro_five/v52_sets").exists()
    r["lines"][0] = r["lines"][1]
    r.pop("record_sha256")
    write(path, D.seal(r))
    assert D.audit(c)["metrics"]["invalid"] == 1


def test_settle_both_regulation_scores_and_same_days_only(pool, monkeypatch):
    D.select(context(pool))
    r = read(D.folder(pool) / "decisions" / (DAY + ".json"))
    finals = {}
    monkeypatch.setattr(D.V, "_results", lambda root: finals)
    c = context(pool, KO+timedelta(hours=3), "zz-audit")
    def audit():
        return D.audit(c)["metrics"]
    for i, score in enumerate(r["lines"][0], 1):
        h, a = map(int, score.split("-"))
        finals["API-Football", str(i)] = {**game(i), "status": "FT", "home_goals": h, "away_goals": a,
             "score_basis": "regulation", "verified_at_utc": (KO+timedelta(hours=2)).isoformat()}
        if i == 1:
            out = audit()
            assert out["pending"] == 1 and out["recent"][0]["scores"] is None and out["wins"] == 0
    assert audit()["wins"] == audit()["verified"] == 1 and audit()["matched"] == 0
    bet = {"estimated_coverage": .10, "lines": [{"score1": x, "score2": y} for x, y in r["lines"]]}
    write(pool/"v47_pro_five/v52_sets"/(DAY+".json"), D.seal({"sydney_date": DAY, "fixtures": [game(1),game(2)],
          "predicted_at_utc": NOW.isoformat(), "five": bet, "ten": bet}))
    assert audit()["matched"] == audit()["official_wins"] == audit()["study_wins"] == 1
    b = finals["API-Football", "2"]
    b["score_basis"] = "extra_time"
    assert audit()["pending"] == 1 and not audit()["matched"]
    b.update(score_basis="regulation", kickoff_utc=(KO+31*D.MINUTE).isoformat())
    assert audit()["void"] == 1 and audit()["verified"] == 0


def test_no_retroactive_lock_or_late_information(pool, monkeypatch):
    monkeypatch.setattr(D.sources, "evidence", lambda *a, **kw: {
        "lineups": {"found": True, "seen_at_utc": (NOW+D.MINUTE).isoformat()}, "injuries": {}})
    assert "lineups" in D.select(context(pool))["summary"]
    D.select(context(pool, KO-19*D.MINUTE))
    p = D.folder(pool) / "decisions" / (DAY + ".json")
    assert not p.exists()
    D.select(context(pool, NOW + timedelta(days=1)))
    assert read(p)["status"] == "skipped"
    assert len(list(p.parent.glob("*.json"))) == 1


def test_write_time_rechecked_and_tampering_excluded(pool, monkeypatch):
    monkeypatch.setattr(D, "now_at_write", lambda c: KO-19*D.MINUTE)
    assert "deadline" in D.select(context(pool))["summary"]
    p = pool/PATH/"2.json"
    r = read(p)
    r["fixture"]["home_team"] = "Changed"
    write(p, r)
    assert len(list(D.candidates(pool, NOW, DAY))) == 1


def test_training_does_not_see_late_corrections_or_same_day_results():
    rows = []
    for i in range(8):
        t = NOW + timedelta(days=i)
        rows.extend([(D.V.sydney_day(t), t, t+180*D.MINUTE, [0, 1, 0])] * 20)
    report = D.fit(rows)
    assert report["validation_pairs"] == report["wins"] == 60 and report["weight"] == .15
    rows[0] = (*rows[0][:2], NOW+timedelta(days=6), rows[0][3])
    report = D.fit(rows)
    assert report["validation_pairs"] == 40 and not report["weight"]


def test_adjustment_keeps_valid_mass_and_respects_folded_tail():
    q = np.array(GRID)
    imp = {"home": {"attack_share_missing": .8, "defence_share_missing": 0},
           "away": {"attack_share_missing": 0, "defence_share_missing": 0}}
    changed = D.tilt(q, imp)
    assert np.isclose(changed.sum(), 1) and (changed*D.shape.H).sum() < (q*D.shape.H).sum()
    q *= .1
    q[10, 0] = .9
    assert D.slate.five_of(D.slate._leg_top(q), D.slate._leg_top(changed)) is None


def test_six_tasks_publish_to_website_without_official_changes(tmp_path):
    schedule = tuple(row for row in Z.SCHEDULE if row[1].startswith("five_"))
    outside = {"zz-news", "zz-tactics", "zz-market", "zz-critic"}       # these four have no part in the pick
    assert {a for a, *_ in schedule} == set(Z.AGENTS) - outside
    o = Z.Orchestrator(tmp_path, now=NOW, env={}, schedule=schedule)
    assert o.tick(independent=True, force=True)["ran"] == 6
    centre = Z.control_centre(tmp_path, NOW)
    assert all(a.get("study_check") for a in centre["agents"] if a["id"] not in outside)
    assert centre["five_study"]["results"]["verified"] == 0
    assert centre["five_study"]["slates"][0]["status"] == "waiting"
