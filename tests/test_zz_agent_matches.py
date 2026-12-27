"""Match research: facts only, checked against verified finals, and never a way into the pick."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

import v47_pro_five as V
import v51_sources as S
import v59_owner_pair as owner
import v60_ahead as ahead
import zz_agent_matches as X
import zz_agents as Z
from zz_agent_tools import read, write

NOW = datetime(2026, 12, 22, 12, tzinfo=timezone.utc)
KO = NOW + timedelta(hours=8)


def past(i, days, home, away, hg, ag):
    return {"fixture_id": str(i), "kickoff_utc": (KO - timedelta(days=days)).isoformat(), "home_id": home, "away_id": away,
            "hg": hg, "ag": ag, "league_id": 39}


GAMES = [past(1, 3, "1", "9", 2, 0), past(2, 10, "8", "1", 1, 1), past(3, 17, "1", "7", 0, 3),
         past(4, 4, "9", "2", 1, 2), past(5, 11, "2", "8", 0, 0), past(6, 200, "1", "2", 2, 2)]


def test_records_are_counted_from_the_teams_own_side():
    view = X.team_view(GAMES, "1", True)
    assert (view["all"]["won"], view["all"]["drawn"], view["all"]["lost"]) == (1, 2, 1)
    assert view["venue"]["matches"] == 3 and view["venue"]["scored"] == round(4/3, 2) and view["venue"]["conceded"] == round(5/3, 2)
    assert X.team_view(GAMES, "2", False)["venue"] == {**X.team_view(GAMES, "2", False)["venue"], "matches": 2, "won": 1, "drawn": 1}
    assert [g["score"] for g in view["latest"]] == ["2-0", "1-1", "0-3", "2-2"]
    assert X.record([], "1") == {"matches": 0}


def test_a_listed_player_who_just_played_is_pointed_out(tmp_path):
    row = lambda i, n: {"id": str(i), "name": n, "type": "Missing Fixture", "reason": "Inactive"}  # noqa: E731
    S.save_part(tmp_path, "live", "50", "injuries", {"teams": {"home": [row(11, "O&apos;Neill"), row(12, "Gone")], "away": []}}, NOW)
    cache = S.base(tmp_path) / "cache_live" / "stats_1.json"
    write(cache, {"key": "stats_1", "fetched_at_utc": NOW.isoformat(), "teams": {}, "players": {"1": [["11", "x", "Attacker", 90, 0, 0]]}})
    out = X.absences(tmp_path, {"games": GAMES}, "50", NOW, {"home": "1", "away": "2"})
    assert out["home"] == {"out": ["Gone"], "listed_but_played": ["O'Neill"]} and out["away"]["out"] == []


def report(**change):
    ten = {"matches": 10, "won": 2, "drawn": 3, "lost": 5, "scored": 1.0, "conceded": 1.4}
    view = {"all": ten, "last_10": ten, "venue": ten, "venue_last_10": ten, "usual_scores": [["1-1", 3]],
            "latest": [{"day": "2026-12-19", "score": "2-0", "home": True, "fixture_id": "1"}]}
    none = {"out": [], "listed_but_played": []}
    d = {"fixture_id": "50", "why": "official", "made_at": NOW.isoformat(), "kickoff": KO.isoformat(), "day": "2026-12-23",
         "home": "A", "away": "B", "competition": "X", "home_view": view, "away_view": view, "meetings": {"matches": 0, "home_side": {}},
         "rest": None, "absences": {"home": none, "away": none}, "injury_feed": "reported", "lineups": False, "prices": [],
         "sources": {"prices": {"hda": [.5, .25, .25], "goals": [1.6, 1.1], "top": "1-1"},
                     "form": {"hda": [.3, .3, .4], "goals": [1.1, 1.4], "top": "1-1"}},
         "scores": [["1-1", .12], ["1-0", .1], ["2-1", .1], ["2-0", .07], ["0-0", .06]]}
    return {"notes": ["A note"], **d, **change}


def test_notes_only_say_what_the_numbers_say():
    text = " ".join(X.notes(report()))
    assert "Bookmakers give A 50% to win. Clearly lower: the last ten matches." in text
    assert "A won 2, drew 3 and lost 5" in text and "hold 45%" in text and "0.1" not in text
    assert "no injury list" in " ".join(X.notes(report(injury_feed="feed_not_covered")))


def test_audit_finds_a_wrong_score_and_an_old_report(tmp_path):
    write(X.folder(tmp_path) / "50.json", report(made_at=(NOW - timedelta(hours=2)).isoformat()))
    write(tmp_path / "v47_pro_five/results/1.json", {
        "provider": "API-Football", "fixture_id": "1", "home_goals": 2, "away_goals": 1, "status": "FT", "score_basis": "regulation",
        "home_team_id": "10", "away_team_id": "11",
        "kickoff_utc": (NOW - timedelta(days=2)).isoformat(), "verified_at_utc": (NOW - timedelta(days=1)).isoformat()})
    c = Z.Context(Z.Orchestrator(tmp_path, now=NOW, env={}), "zz-audit", {"kind": "matches_check"})
    out = X.check(c)["metrics"]
    assert out["compared"] == 2 and out["wrong"] == 2
    assert {i["code"] for i in c.found} == {"dossier_score", "dossier_old"}


def test_replaced_preview_gets_a_real_refresh_without_displacing_both_pairs(tmp_path, monkeypatch):
    day = "2026-12-23"
    def fixture(i):
        return {"fixture_id": str(i), "kickoff_utc": KO.isoformat(), "home_team_id": str(2*i),
                "away_team_id": str(2*i+1), "home_team": f"H{i}", "away_team": f"A{i}", "status": "NS"}
    first, second, third, fourth, previous = map(fixture, range(1, 6))
    monkeypatch.setattr(owner, "PAIRS", {day: {"games": [first, second]}})
    monkeypatch.setattr(owner, "EXTRAS", {day: {"games": [third, fourth]}})
    wanted = [("official", first), ("official", second), ("unofficial", third), ("unofficial", fourth)]
    monkeypatch.setattr(X, "targets", lambda *a: wanted)
    path = X.folder(tmp_path) / "5.json"
    old = report(fixture_id="5", home="H5", away="A5", made_at=(NOW - timedelta(hours=17)).isoformat())
    write(path, old)
    source = tmp_path / "v47_pro_five/fixtures" / (day + ".json")
    def register(item, at=NOW):
        write(source, {"fixtures": [item], "fetched_at_utc": at.isoformat()})
    register(previous)
    assert not X.displaced_previews(tmp_path, NOW, wanted[:1])
    for edit in ({"home_team": "different"}, {"status": "PST"}, {"kickoff_utc": (KO + timedelta(hours=1)).isoformat()}):
        register({**previous, **edit})
        assert not X.displaced_previews(tmp_path, NOW, wanted)
    register(previous, NOW + timedelta(minutes=2))
    assert not X.displaced_previews(tmp_path, NOW, wanted)
    register(previous)
    assert not X.displaced_previews(tmp_path, KO, wanted)
    made, checks = [], []
    def refresh(root, f, now, why):
        made.append((why, f["fixture_id"]))
        return report(fixture_id=f["fixture_id"], why=why, home=f["home_team"], away=f["away_team"], notes=["rechecked"])
    monkeypatch.setattr(X, "dossier", refresh)
    monkeypatch.setattr(X, "PER_RUN", 4)
    ctx = SimpleNamespace(root=tmp_path, now=NOW, ask=lambda *args: checks.append(args))
    assert X.research(ctx)["metrics"]["waiting"] == 1
    assert read(path) == old and made == [(why, f["fixture_id"]) for why, f in wanted]
    assert X.research(ctx)["metrics"]["waiting"] == 0
    assert made[-1] == ("coming", "5") and read(path)["notes"] == ["rechecked"]
    assert read(path)["why"] == "coming" and read(path)["made_at"] == NOW.isoformat()
    assert checks[-1][0:2] == ("zz-audit", "matches_check") and checks[-1][2].endswith("pair changed")
    assert not X.research(ctx)["metrics"]["updated"]
    audit = Z.Context(Z.Orchestrator(tmp_path, now=NOW, env={}), "zz-audit", {"kind": "matches_check"})
    assert X.check(audit)["metrics"]["wrong"] == 0 and not audit.found


def test_the_named_pair_comes_first_and_finished_matches_leave(tmp_path, monkeypatch):
    names = [{"fixture_id": str(i), "home_team": h, "away_team": a, "home_team_id": str(i*2), "away_team_id": str(i*2+1),
              "kickoff_utc": KO.isoformat()} for i, h, a in ((1, "C", "D"), (2, "E", "F"))]
    monkeypatch.setattr(owner, "PAIRS", {"2026-12-23": {"asked": "x", "games": ()}})
    monkeypatch.setattr(owner, "fixtures", lambda root, now, day: names if day == "2026-12-23" else [])
    monkeypatch.setattr(ahead, "fixtures", lambda root, now: [{**names[0], "fixture_id": "9", "kickoff_utc": (KO + timedelta(days=4)).isoformat()}])
    assert [(why, f["fixture_id"]) for why, f in X.targets(tmp_path, NOW)] == [("official", "1"), ("official", "2"), ("coming", "9")]
    write(X.folder(tmp_path) / "77.json", report(fixture_id="77", kickoff=(NOW - timedelta(days=4)).isoformat()))
    monkeypatch.setattr(X, "dossier", lambda root, f, now, why: report(fixture_id=f["fixture_id"], why=why))
    c = Z.Context(Z.Orchestrator(tmp_path, now=NOW, env={}), "zz-scores", {"kind": "matches"})
    assert X.research(c)["metrics"]["by_reason"] == {"official": 2, "coming": 1}
    assert {p.stem for p in X.folder(tmp_path).glob("*.json")} == {"1", "2", "9"}
    assert X.research(c)["metrics"]["updated"] == []                                # fresh: nothing to do
    assert [d["why"] for d in X.shown(tmp_path, NOW)] == ["official", "official", "coming"]


def api_item(fid, league, ko):
    return {"fixture": {"id": fid, "date": ko.isoformat(), "status": {"short": "NS"}},
            "league": {"id": league, "name": "L", "country": "C", "season": 2026},
            "teams": {"home": {"id": fid*2, "name": f"H{fid}"}, "away": {"id": fid*2+1, "name": f"A{fid}"}},
            "goals": {"home": None, "away": None}, "score": {"fulltime": {"home": None, "away": None}}}


def test_looking_ahead_is_bounded_and_reaches_no_candidate_list(tmp_path, monkeypatch):
    import v47_worldwide as W
    day = NOW + timedelta(days=4)
    api = SimpleNamespace(calls=0, ready=True, priority=False, urgent_only=False)
    def get(endpoint, params, max_age=0):
        api.calls += 1
        return [api_item(7, 39, day), api_item(8, 999, day)] if params["date"] == day.date().isoformat() else []
    api.get = get
    seen = []
    def leg(root, f, now, **kw):
        api.calls += 5
        seen.append(f["fixture_id"])
        return {"new_lists": 0, "new_parts": []}
    monkeypatch.setattr(S, "collect_leg", leg)
    monkeypatch.setattr(S, "refresh_odds", lambda *a: True)
    account = {"active": True, "used_today": 1000, "limit_day": 7500}
    for step in range(9):
        assert ahead.collect(tmp_path, NOW + step*timedelta(minutes=5), api, account)["requests"] <= 6
    assert seen == ["7"] and [f["fixture_id"] for f in ahead.fixtures(tmp_path, NOW)] == ["7"]   # big leagues, once per 12 hours
    assert W.world_fixture_index(tmp_path) == {}
    before = api.calls
    assert ahead.collect(tmp_path, NOW, api, {**account, "used_today": 5000})["status"] == "no room"
    write(tmp_path / V.OUT_NAME / "ahead" / "requests.json", {NOW.date().isoformat(): ahead.DAILY})
    assert ahead.collect(tmp_path, NOW, api, account)["status"] == "daily limit" and api.calls == before


@pytest.mark.parametrize("name", ["v52_live", "v56_double", "v57_big_five", "v56_official"])
def test_the_pick_never_reads_the_research(name):
    text = (Path(X.__file__).parent / (name + ".py")).read_text(encoding="utf-8")
    assert "zz_agent_matches" not in text and "v60_ahead" not in text


def test_an_empty_store_shows_nothing(tmp_path):
    assert X.shown(tmp_path, NOW) == [] and X.targets(tmp_path, NOW) == []
    assert read(X.folder(tmp_path) / "1.json") is None


def test_one_teams_player_data_is_shown_when_the_other_has_none(tmp_path):
    rows = [{"id": "1", "name": "A", "pos": None, "minutes": 270, "goals": 3, "assists": 1, "apps": 3},
            {"id": "2", "name": "B", "pos": None, "minutes": 90, "goals": 0, "assists": 0, "apps": 1}]
    for team, players in (("1", []), ("2", rows)):
        write(S.base(tmp_path) / "cache_live" / f"players_{team}_2026.json",
              {"key": f"players_{team}_2026", "fetched_at_utc": NOW.isoformat(), "season": 2026, "players": players})
    assert X.squad(tmp_path, "1", KO) is None
    assert X.squad(tmp_path, "2", KO) == {"season": 2026, "players": 2, "matches": 3, "best": [["A", 3, 1]]}
    # The score model still gets nothing for a match with only one team's data.
    assert S.latest_part(tmp_path, "50", "players", NOW) is None


def test_every_gap_is_named_with_its_reason():
    none = {"home": None, "away": {"players": 2}}
    found = " ".join(X.gaps(report(injury_feed="feed_not_covered", squads=none),
                            {"player_statistics": False, "statistics": False}))
    assert "Injury list" in found and "none stored for A" in found and "expected goals" in found and "90 minutes" in found
    full = report(squads={"home": {}, "away": {}}, lineups=True)
    full["squads"] = {"home": {"players": 1}, "away": {"players": 1}}
    full["sources"]["xg_provider"] = full["sources"]["form"]
    assert X.gaps(full, {}) == []


def test_press_news_names_its_sources_and_never_appears_early():
    import press_news as T
    for fid, found in T.NEWS.items():
        assert T.of(fid, found["checked"]) and T.of(fid, "2026-12-24T00:00:00+00:00") is None
        for side in ("home", "away"):
            assert found[side]["out"] or found[side]["unknown"]
            for x in found[side]["out"]:
                assert x["name"] and x["why"] and len(x["sources"]) >= 2 and all(u.startswith("https://") for _, u in x["sources"])
    assert T.of("0", NOW) is None


def test_no_model_or_lock_reads_the_press_news():
    root = Path(X.__file__).parent
    readers = {p.name for p in root.glob("*.py") if "press_news" in p.read_text(encoding="utf-8")}
    assert readers == {"zz_agent_matches.py"}
