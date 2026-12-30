"""Evidence changes the order of prospective candidates only. Use synthetic matches and offline reports."""
from datetime import timedelta

import numpy as np
import pytest

import press_news
import v51_sources as sources
import v65_early as early
import v65_evidence as proof
import v65_shots as shots
import zz_agent_news as news
from test_v65_early import DAY, HOUR, KO, OPENS, leg
from zz_agent_tools import utc, write

pytestmark = pytest.mark.v56_site
AT = OPENS + HOUR
DZ = dict(fixture_id="1611461", home_team="CR Belouizdad", home_team_id="904", away_team="CS Constantine",
          away_team_id="911", league_id=186, kickoff_utc="2026-12-30T19:00:00Z")


def packet():
    ids = [str(i) for i in range(10)]
    base = {"usable": True, "received_at_utc": AT.isoformat(), "state": "reported"}
    return {"evidence": {"core_evidence": True}, "input_states": {"inputs": {
        "injuries": {**base, "state": "none_reported"}, "players": {**base, "both_teams": True},
        "measured_xg": {**base, "both_teams": True, "receipts_verified": True, "fixtures": {"h": ids[:5], "a": ids[5:]},
                        "receipts": {i: {"at": AT.isoformat(), "sha256": "1"*64} for i in ids}}}}}


def test_unsupported_is_different_from_covered_with_no_injuries():
    rec = packet()
    full = proof.profile(rec, AT, prices=True)
    assert full["complete"] and full["available"] == 5 and not full["lineups"] and proof.factor(full) == 1
    items = rec["input_states"]["inputs"]
    items["injuries"]["state"] = "unsupported"
    assert proof.factor(proof.profile(rec, AT, prices=True)) == .9
    items["measured_xg"]["receipts"]["7"]["at"] = (AT + HOUR).isoformat()
    items["players"]["both_teams"] = False
    rec["shot_quality"] = {"games": 17}
    partial = proof.profile(rec, AT, prices=True)
    assert partial["available"] == 2 and proof.factor(partial) == .7695
    assert proof.factor(proof.profile({}, AT, prices=False)) == .7695


def test_stale_repeated_and_future_receipts_are_excluded():
    rec = packet()
    items = rec["input_states"]["inputs"]
    items["injuries"]["received_at_utc"] = (AT - 7*HOUR).isoformat()
    items["measured_xg"]["fixtures"]["h"] = ["0"] * 5
    items["players"]["received_at_utc"] = (AT + HOUR).isoformat()
    result = proof.profile(rec, AT, prices=True)
    assert result["injury_status"] == "stale" and result["available"] == 2


def test_naming_applies_discounts_before_ranking_and_preserves_grids(tmp_path, monkeypatch):
    import v47_pro_five, v56_double, v61_owner_lock, v62_official, v63_inputs, v63_double, v65_double, v65_adapters
    pool = [leg(5, .165), leg(6, .16), leg(7, .15), leg(8, .14)]
    rows = [(1, r["fixture"]["fixture_id"], r["fixture"], AT, {}) for r in pool]
    def shortlist(*args):
        s = {str(i): proof.screen(leg(i, .1)["fixture"], AT, i != 9) for i in range(5, 11)}
        return rows, {"screened": s, "listed": 6, "priced": 5}
    monkeypatch.setattr(early, "shortlist", shortlist)
    monkeypatch.setattr(v63_inputs, "gather", lambda *a: {})
    monkeypatch.setattr(v47_pro_five, "candidate", lambda root, f, *a, **kw: {"probs": True, "fixture": f})
    monkeypatch.setattr(v61_owner_lock, "forecast", lambda root, row, at: {**({} if row["fixture"]["fixture_id"] == "5" else packet()), **row})
    monkeypatch.setattr(v56_double, "leg", lambda root, game, *a, **kw: (
        {**pool[int(game["fixture"]["fixture_id"]) - 5], "books": [1, 2, 3]}, None))
    monkeypatch.setattr(v62_official, "check_leg", lambda *a: None)
    monkeypatch.setattr(v63_inputs, "problem", lambda *a: None)
    monkeypatch.setattr(v63_double, "blend", lambda l: l)
    monkeypatch.setattr(v65_adapters, "Second", lambda *a: type("Stub", (), {"grid": lambda *a, **kw: (None, "")})())
    monkeypatch.setattr(v65_double, "weights", lambda root: {})
    monkeypatch.setattr(v65_double, "combined", lambda l, *a: (l, {"state": "combined"}))
    assert {x["fixture"]["fixture_id"] for x in early.ranked(pool)[0][3:]} == {"5", "6"}
    ranked, _ = early.legs(tmp_path, AT, DAY)
    assert ranked[0]["grid"] == pool[0]["grid"] and ranked[0]["reliability"] == pytest.approx(.7*.7695)
    assert early.legs(tmp_path, AT, DAY, pool={})[0][0]["reliability"] == .7
    result, why = early.name(tmp_path, AT, DAY)
    assert not why and {x["fixture_id"] for x in result["games"]} == {"6", "7"}
    path = early._folder(tmp_path) / (DAY + ".json")
    write(path, result)
    page = early.about(tmp_path, DAY, AT)
    assert len(page["candidates"]) == 6 and page["candidates"][-2]["checks"] == {"prices": False}
    assert all("top" not in x and "fixture" not in x for x in page["candidates"])
    assert set(result["field"]["comparison"]) == {"full", "partial"}
    finals = {("API-Football", x["fixture"]["fixture_id"]): {**x["fixture"], "status": "FT", "provider": "API-Football",
              "home_goals": 0, "away_goals": 0, "score_basis": "regulation", "verified_at_utc": (KO+2*HOUR).isoformat()} for x in pool}
    assert proof.compare(tmp_path, KO+HOUR, finals)["unsettled_days"] == 1
    scored = proof.compare(tmp_path, KO+3*HOUR, finals)
    assert scored["matches"]["full"]["hits"] == 3 and scored["matches"]["partial"]["hits"] == 1
    assert all(x["verified"] == x["hits"] == 1 for x in scored["doubles"].values())
    row = finals[("API-Football", "5")]
    row["disputed_by"] = [{"at": (KO+2*HOUR).isoformat()}]
    assert proof.compare(tmp_path, KO+3*HOUR, finals)["doubles"]["full"]["verified"] == 0
    row["kickoff_utc"] = (KO+timedelta(days=2)).isoformat()
    assert proof.compare(tmp_path, KO+3*HOUR, finals)["matches"]["partial"]["void"] == 1
    result["field"]["candidates"][0]["complete"] = True
    write(path, result)
    assert proof.compare(tmp_path, KO+3*HOUR, finals)["excluded"] == 1


def test_registered_matches_need_original_receipts_and_count_once():
    sample = leg(5, .15)
    row = {"fixture": "5", "kickoff": KO.isoformat(), "cutoff": AT.isoformat()}
    rec = {**packet(), "fixture": sample["fixture"], "cutoff_utc": AT.isoformat(), "status": "frozen", "prospective": True}
    counts, seen = {k: proof._counts() for k in ("full", "partial")}, set()
    for item in ({}, rec, rec):
        proof.registered(counts, seen, row, item, np.array(sample["grid"]), "0-0")
    assert counts["full"]["hits"] == counts["full"]["verified"] == 1 and not counts["partial"]["verified"]


def test_local_reports_are_cited_time_bound_and_team_bound():
    now = utc("2026-12-30T09:00Z")
    prompt = news.prompt(DZ)
    assert all(s in prompt for s in ("شباب بلوزداد", "شباب قسنطينة", "suspension", "lfp.dz", "إصابة", "French"))
    line = "OUT | شباب بلوزداد | بلال | suspension | 2026-12-29"
    other = "OUT | شباب قسنطينة | علي | injury | 2026-12-30"
    doubt = other.replace("injury", "doubtful")
    body = "\n".join([line, other, doubt])
    assert not news.reports(body, [], DZ, now)
    got = news.reports(body, [(x, "Source", "https://example.org/team") for x in body.splitlines()], DZ, now)
    assert [r["side"] for r in got] == ["home", "away"] and news._plain("بلال") != news._plain("علي")
    assert not press_news.of("1611461", now-HOUR*3, DZ)
    assert not press_news.of("1611461", now, dict(DZ, home_team_id=4))
    assert not press_news.of("1611461", now, dict(DZ, kickoff_utc=(now+HOUR).isoformat()))
    assert len(press_news.of("1611461", now, DZ)["home"]["out"]) == 3


def test_fallback_shots_are_never_xg_or_counted_twice(tmp_path):
    g = {"fixture_id": "701", "home_id": "1", "away_id": "2", "kickoff_utc": (AT-6*HOUR).isoformat()}
    row = {"shots": 10, "shots_on_target": 4, "shots_inside_box": 6}
    sources.store_statistics(tmp_path, "701", {"teams": {"home": row, "away": row}}, AT-HOUR, "live")
    path = tmp_path / "zz_agents/player_games/701.json"
    def alternate(total):
        write(path, {"fixture_id": "701", "kickoff": g["kickoff_utc"], "seen_at": AT.isoformat(),
                     "shots": {"1": {**row, "shots": total, "source": "player totals"}}})
    alternate(10)
    assert shots.history(tmp_path, [g], "1", AT-2*HOUR)["shots"] is None
    d = shots.history(tmp_path, [g, g], "1", AT)
    assert d["games"] == 1 and d["on_target_rate"] == .4 and d["inside_box_rate"] == .6 and "xg" not in d
    alternate(11)
    assert shots.history(tmp_path, [g], "1", AT)["conflicts"] == ["701"]


def test_reviewed_counts_only_for_the_exact_historical_fixture(tmp_path):
    now = utc(shots.REVIEWED)
    games = [{"fixture_id": fid, "home_id": h, "away_id": a, "kickoff_utc": ko} for fid, (h, a, ko, *_) in shots.REPORTS.items()]
    assert not shots.history(tmp_path, games, "904", now-HOUR)["games"]
    r = shots.history(tmp_path, games, "904", now)
    assert r["games"] == 1 and r["inside_box_rate"] == .75 and len(r["conflicts"]) == 2
    assert shots.history(tmp_path, games, "911", now)["shots"] == 4
    assert shots.history(tmp_path, [dict(g, away_id="12") for g in games], "904", now)["games"] == 0


def test_missing_shot_fields_do_not_become_zero():
    people = [{"player": {"id": n}, "statistics": [{"games": {"minutes": 90}, "shots": {"total": 1, "on": 0}}]} for n in range(1, 12)]
    raw = {"teams": {"home": {"id": 1}, "away": {"id": 2}}, "players": [{"team": {"id": 1}, "players": people}]}
    assert shots.compact(raw)["1"]["shots"] == 11
    people[0]["statistics"][0]["shots"]["on"] = None
    assert shots.compact(raw) == {}


def test_late_selection_only_discounts_the_ranking_copy(tmp_path, monkeypatch):
    import v65_double
    from v56_double import rank, slate
    start = KO - timedelta(minutes=23)
    rows, checklist = [], {}
    for index, amount in enumerate((.165, .16, .15), start=5):
        item = {**leg(index, amount), "lineup": True, "books": [1, 2, 3]}
        game = {**({} if index == 5 else packet()), "fixture": item["fixture"]}
        if index != 5:
            game["input_states"]["inputs"]["injuries"]["received_at_utc"] = start.isoformat()
        rows.append((KO, item, slate._leg_top(item["grid"])))
        checklist[str(index)] = proof.late_row(game, item, start)
    def ranker(root, day, legs, now, least, *args):
        best, why = rank(legs, now, shadow=True, least=least)
        return best, None, why
    monkeypatch.setattr(v65_double, "rank", ranker)
    result, _, _ = proof.late_rank(tmp_path, DAY, rows, start, .05, None, {}, checklist)
    assert result["late_evidence"]["selected"] == ["6", "7"]
    assert result["legs"] == [rows[1][1], rows[2][1]] and all(l["reliability"] == .7 for _, l, _ in rows)
    assert "prices" not in proof.late_row(game, None, start)["checks"]


def test_no_news_carries_over_to_a_changed_fixture(tmp_path):
    now = utc("2026-12-30T09:00Z")
    saved = {"fixture_id": DZ["fixture_id"], "home": DZ["home_team"], "away": DZ["away_team"], "home_id": "904",
             "kickoff": DZ["kickoff_utc"], "found": [], "last": {"openai": {"at": now.isoformat(), "searched": True,
             "requested_languages": ["ar", "fr"]}}}
    write(news.folder(tmp_path) / "1611461.json", saved)
    assert news.of(tmp_path, "1611461", DZ, now)["requested_languages"] == ["ar", "fr"]
    assert news.of(tmp_path, "1611461", DZ, now-HOUR) is None
    later = dict(DZ, kickoff_utc=(now+12*HOUR).isoformat())
    assert news.of(tmp_path, "1611461", later, now) is None and news.due(saved, "openai", later, now)
    assert not news.same_fixture(saved, dict(DZ, home_team_id=911))
