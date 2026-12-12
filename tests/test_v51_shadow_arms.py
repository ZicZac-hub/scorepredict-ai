"""V51 shadow arms: line-ups only after V51's lock, 40-minute lock written once, sealed report."""
import json
from datetime import datetime, timedelta, timezone

import pytest

import v47_pro_five as V
import v51_shadow_arms as A
import v51_sources as S

KO = datetime(2027, 1, 10, 19, 0, tzinfo=timezone.utc)
DAY = "2027-01-11"


def _leg(fid, ko=KO, **extra):
    return {"provider": "API-Football", "fixture_id": str(fid), "home_team": f"H{fid}", "away_team": f"A{fid}",
            "home_team_id": f"{fid}1", "away_team_id": f"{fid}2", "kickoff_utc": ko.isoformat(),
            "league_id": 39, "competition": "PL", **extra}


def _lines(pairs):
    return [{"score1": a, "score2": b, "joint_probability": 0.01} for a, b in pairs]


TEN = [("1-1", "0-1"), ("1-0", "1-1"), ("0-0", "1-1"), ("2-1", "1-1"), ("1-1", "1-1"),
       ("0-1", "1-1"), ("1-2", "1-1"), ("1-1", "0-0"), ("1-1", "1-0"), ("0-0", "0-0")]


def _pair(root, folder, day, legs, cutoff, lines=TEN, grid=None, extra=None):
    if grid is not None:
        legs = [dict(l, v51_grid=grid, market_grid=grid) for l in legs]
    rec = {"version": "v51-full-evidence-v4", "sydney_date": day, "fixtures": legs,
           "five": {"lines": _lines(lines[:5]), "estimated_coverage": 0.05},
           "ten": {"lines": _lines(lines), "estimated_coverage": 0.1},
           "predicted_at_utc": cutoff.isoformat(), "decision_cutoff_utc": cutoff.isoformat(), **(extra or {})}
    rec["record_sha256"] = V.digest(rec)
    path = root / V.OUT_NAME / folder / f"{day}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec))
    return rec


@pytest.fixture
def registered(tmp_path, monkeypatch):
    proto = json.loads(A.PROTOCOL.read_text())
    proto["registered_at_utc"] = "2027-01-01T00:00:00+00:00"
    path = tmp_path / "protocol.json"
    path.write_text(json.dumps(proto))
    monkeypatch.setattr(A, "PROTOCOL", path)
    return tmp_path


def test_protocol_registers_four_arms_and_a_review_day():
    proto = json.loads(A.PROTOCOL.read_text())
    assert set(proto["arms"]) == {"A_all_league_pair", "B_evidence_capture", "C_late_lock_40", "D_calibrated_order"}
    assert proto["review_day"] > proto["registered_at_utc"][:10] and "never" in proto["status"]
    assert proto["promotion_rule"]["min_settled_days"] >= 40


class FakeApi:
    def __init__(self, answers, cap=12):
        self.answers, self.cap, self.calls, self.asked = answers, cap, 0, []

    @property
    def ready(self):
        return self.calls < self.cap

    def get(self, endpoint, params, max_age=600):
        if not self.ready:
            return None
        self.calls += 1
        self.asked.append((endpoint, str(params.get("fixture"))))
        return self.answers.get(endpoint, [])


def _xi(team, start):
    return {"team": {"id": team}, "formation": "4-3-3",
            "startXI": [{"player": {"id": start + i, "name": f"P{start + i}"}} for i in range(11)]}


def test_lineups_are_fetched_only_after_v51_locked_the_game(tmp_path):
    now = KO - timedelta(minutes=30)
    legs = [_leg(501), _leg(502)]
    _pair(tmp_path, "v51_sets", DAY, legs, KO - timedelta(minutes=60))
    unlocked = {"forecast": _leg(777), "market": True}
    api = FakeApi({"/fixtures/lineups": [_xi("5011", 1), _xi("5012", 100)], "/injuries": [], "/predictions": []})
    report = A.capture(tmp_path, now, api=api, rows=[unlocked])
    lineups = [fid for endpoint, fid in api.asked if endpoint == "/fixtures/lineups"]
    assert sorted(lineups) == ["501", "502"]                     # never the unlocked game
    assert report["lineups"] == 2 and report["lineups_found"] == 1     # 502's teams do not match
    part = S.latest_part(tmp_path, "501", "lineups", now)
    assert part["captured_after_v51_lock"] is True and len(part["teams"]["home"]["ids"]) == 11
    assert ("/injuries", "777") in api.asked and ("/predictions", "777") in api.asked
    api2 = FakeApi({"/fixtures/lineups": []})
    A.capture(tmp_path, now + timedelta(minutes=2), api=api2, rows=[])
    assert [fid for e, fid in api2.asked if e == "/fixtures/lineups"] == []   # 501 found, 502 retried later


def test_capture_stays_within_its_cycle_cap(tmp_path):
    rows = [{"forecast": _leg(800 + i, KO + timedelta(hours=2)), "market": True} for i in range(20)]
    api = FakeApi({}, cap=5)
    A.capture(tmp_path, KO, api=api, rows=rows)
    assert api.calls == 5


def test_late_lock_is_forward_only_write_once_and_skips_after_grace(registered, monkeypatch):
    root = registered
    calls = []

    def fake(root_, rec, cutoff, now):
        calls.append(cutoff)
        return {"version": A.VERSION, "sydney_date": rec["sydney_date"], "decision_cutoff_utc": cutoff.isoformat(),
                "status": "frozen", "official": False}, None
    monkeypatch.setattr(A, "late_record", fake)
    _pair(root, "v51_sets", DAY, [_leg(501), _leg(502)], KO - timedelta(minutes=60))
    _pair(root, "v51_sets", "2026-12-20", [_leg(601, KO - timedelta(days=21)), _leg(602, KO - timedelta(days=21))],
          KO - timedelta(days=21, minutes=60))                          # before registration
    _pair(root, "v51_sets", "2027-01-09", [_leg(701, KO - timedelta(days=2)), _leg(702, KO - timedelta(days=2))],
          KO - timedelta(days=2, minutes=60))                           # its 40-minute instant long gone
    assert A.freeze_late(root, KO - timedelta(minutes=45)) == [("2027-01-09", "skip", True)]
    A.freeze_late(root, KO - timedelta(minutes=38))
    out = root / V.OUT_NAME / A.LATE_DIR
    assert json.loads((out / f"{DAY}.json").read_text())["decision_cutoff_utc"] == (KO - timedelta(minutes=40)).isoformat()
    assert not (out / "2026-12-20.json").exists()
    before = (out / f"{DAY}.json").read_bytes()
    A.freeze_late(root, KO - timedelta(minutes=35))
    assert (out / f"{DAY}.json").read_bytes() == before and len(calls) == 1
    skip = json.loads((root / V.OUT_NAME / A.OUTCOME_DIR / "late_lock_40" / "2027-01-09.json").read_text())
    assert skip["reason"] == "missed_lock"


def test_late_record_reprices_the_same_pair_as_of_its_cutoff(tmp_path, monkeypatch):
    import v51_full_evidence as F
    import v51_model as M
    legs = [_leg(501), _leg(502)]
    rec = _pair(tmp_path, "v51_sets", DAY, legs, KO - timedelta(minutes=60))
    seen = {}

    def rows(root, cutoff):
        seen["rows"] = cutoff
        return [{"forecast": l} for l in legs + [_leg(999)]]

    def model(root, row, cutoff, weights):
        seen.setdefault("models", []).append((row["forecast"]["fixture_id"], cutoff))
        g = M.dc_matrix(1.6, 0.9) if row["forecast"]["fixture_id"] == "501" else M.dc_matrix(1.1, 1.2)
        return {"probs": M.to_probs(g), "matrix": g, "market": g, "used": [],
                "evidence": {"lineups": {"found": True, "source": "api_football"}, "injuries": {"found": True}}}
    monkeypatch.setattr(V, "candidate_rows", rows)
    monkeypatch.setattr(F, "leg_model", model)
    monkeypatch.setattr(F, "load_weights", lambda root, as_of=None: {"file_sha256": "w", "params": {}})
    monkeypatch.setattr(F, "leg_inputs", lambda root, model, cutoff: {})
    cutoff = KO - timedelta(minutes=40)
    out, why = A.late_record(tmp_path, rec, cutoff, cutoff + timedelta(minutes=1))
    assert why is None and seen["rows"] == cutoff and [m[0] for m in seen["models"]] == ["501", "502"]
    assert all(c == cutoff for _, c in seen["models"])
    expected, _ = V.optimal_five(M.to_probs(M.dc_matrix(1.6, 0.9)), M.to_probs(M.dc_matrix(1.1, 1.2)), k=10)
    assert A._five(out["five"]["lines"]) == A._five(expected[:5]) and out["lineups_found_legs"] == 2
    assert out["official"] is False and out["shadow_of"]["record_sha256"] == rec["record_sha256"]


def test_report_is_sealed_until_review_then_pairs_the_arms(registered):
    import v51_model as M
    root = registered
    grid = [[round(float(x), 6) for x in row] for row in M.dc_matrix(1.3, 1.1)]
    legs = [_leg(501), _leg(502)]
    _pair(root, "v51_sets", DAY, legs, KO - timedelta(minutes=60), grid=grid,
          extra={"shadow_challengers": {"calibrated_ranking": {"five": [["1-1", "1-1"]], "ten": [["1-1", "1-1"]]}}})
    _pair(root, "v51_world_sets", DAY, [_leg(601), _leg(602)], KO - timedelta(minutes=60), lines=[("1-0", "0-0")] + TEN[1:])
    late = _pair(root, A.LATE_DIR, DAY, legs, KO - timedelta(minutes=40), grid=grid)
    results = root / V.OUT_NAME / "results"
    results.mkdir(parents=True)
    for leg, (h, a) in zip(legs + [_leg(601), _leg(602)], ((1, 1), (1, 1), (1, 0), (0, 0))):
        results.joinpath(f"{leg['fixture_id']}.json").write_text(json.dumps({
            **{k: leg[k] for k in ("provider", "fixture_id", "home_team_id", "away_team_id", "kickoff_utc")},
            "home_goals": h, "away_goals": a, "status": "FT", "score_basis": "regulation", "evidence_version": 2,
            "verified_at_utc": (KO + timedelta(hours=3)).isoformat()}))
    sealed = A.report(root, KO + timedelta(days=1))
    assert "sealed" in sealed["comparisons"] and sealed["frozen"]["late_lock_40"] == 1
    opened = A.report(root, KO + timedelta(days=1), unseal=True)["comparisons"]
    assert opened["A_all_league_pair"]["world_hits"] == 1 and opened["A_all_league_pair"]["big_hits"] == 1
    assert opened["C_late_lock_40"]["days"] == 1 and opened["C_late_lock_40"]["log_loss_difference"] == 0.0
    assert opened["D_calibrated_order"]["calibrated_five"] == 1
    assert late["fixtures"][0]["v51_grid"] == grid


def _cache(root, key, payload):
    folder = S.base(root) / "cache_research"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{key}.json").write_text(json.dumps({"key": key, "fetched_at_utc": KO.isoformat(), **payload}))


def test_xg_grid_uses_only_earlier_games_and_shrinks(tmp_path):
    games = []
    for i in range(8):
        ko = (KO - timedelta(days=7 * (i + 1))).isoformat()
        games.append([f"9{i}", ko, "10", "30", 2, 0, 39])
        _cache(tmp_path, f"stats_9{i}", {"teams": {"home": {"xg": 2.4}, "away": {"xg": 0.6}}})
        games.append([f"8{i}", ko, "40", "20", 1, 1, 39])
        _cache(tmp_path, f"stats_8{i}", {"teams": {"home": {"xg": 1.3}, "away": {"xg": 0.7}}})
    games.append(["late", (KO + timedelta(days=1)).isoformat(), "10", "30", 9, 9, 39])
    _cache(tmp_path, "stats_late", {"teams": {"home": {"xg": 9.0}, "away": {"xg": 9.0}}})
    _cache(tmp_path, "team_10_2027", {"games": [g for g in games if g[2] == "10"]})
    _cache(tmp_path, "team_20_2027", {"games": [g for g in games if g[3] == "20"]})
    rows = A._xg_rows(tmp_path, "10", KO)
    assert len(rows) == 8 and all(r == (2.4, 0.6) for r in rows)
    g = A.xg_grid(tmp_path, "10", "20", KO)
    assert abs(g.sum() - 1) < 1e-9
    import v51_model as M
    hg, ag = M.expected_goals(g)
    assert hg > ag
    assert A.xg_grid(tmp_path, "10", "99", KO) is None                   # too little xG history
    assert A.xg_research(tmp_path, rows=[])["status"] == "too_few_games"


def test_research_backfill_takes_xg_statistics_first(monkeypatch):
    """v5: statistics come first and in batches of 20 games per request (``/fixtures?ids=``)."""
    import v51_research as R
    order, batches = [], []

    class Api:
        PROVIDER = "api_football"
        calls = 0
        ledger = type("L", (), {"blocked": lambda self, p: False})()

        @property
        def ready(self):
            return self.calls < 70

    api = Api()
    stored = set()

    def details(root, api_, ids, now, job="research", max_requests=None):
        ids = list(ids)
        stored.update(ids)
        n = min(-(-len(ids) // R.S.BATCH_IDS), max_requests)
        api_.calls += n
        order.extend(["stats"] * n)
        batches.append(ids)
        return {"requests": n, "games": len(ids), "with_xg": len(ids)}

    def leg(root, fixture, now, **kw):
        api.calls += 50
        order.append("leg")
        return {"new_lists": 0, "new_parts": []}
    monkeypatch.setattr(R.S, "fixture_details", details)
    monkeypatch.setattr(R.S, "collect_leg", leg)
    monkeypatch.setattr(R.S, "account_status", lambda api_: {})
    monkeypatch.setattr(R.S, "headroom", lambda status, share: True)
    games = [[f"g{t}{i}", f"2026-12-0{1 + i % 9}T00:00:00+00:00", t, "9", 1, 0, 39] for t in ("1", "2") for i in range(40)]
    monkeypatch.setattr(R.S, "cached", lambda root, key: ({"teams": {}} if key[6:] in stored else None)
                        if key.startswith("stats_") else {"games": games})
    monkeypatch.setattr(R.S, "_cache_records", lambda root, key: [{"games": games}])
    rows = [{"big": True, "kickoff_utc": "2026-12-10T19:00:00+00:00", "teams": ["1", "2"], "league_id": 39,
             "fixture_id": "5"}]
    report = {"big_games": 0, "leagues": 0, "new_lists": 0, "new_parts": 0, "errors": []}
    R.backfill("unused", rows, datetime(2026, 12, 12, tzinfo=timezone.utc), api, report)
    # One big game: its two teams' last 20 games each (40 games = 2 batched requests) come
    # before any history request, instead of 40 single-game requests.
    assert order[:3] == ["stats", "stats", "leg"]
    assert len(set(batches[0])) == 2 * R.STATS_GAMES_PER_TEAM
    # Games already stored are never asked for again (the closing statistics step finds none left).
    assert report["match_statistics"] == 40 and report["match_statistics_requests"] == 2 and len(batches) == 1
