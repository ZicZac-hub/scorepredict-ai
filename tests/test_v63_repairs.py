"""Repairs of 23 Dec 2026 after V63 went live. Offline, synthetic prices only."""
from datetime import timedelta
import json
from pathlib import Path
import re
from types import SimpleNamespace

import numpy as np
import pytest

import api_football
import v47_pro_five as V
import v51_sources as S
import v54_prices as fetch
import v56_official as site
import v57_big_five as daily
import v62_official as official
import v62_prices as P
import v63_double as h
import zz_agents
from zz_agent_tools import write

M = timedelta(minutes=1)
DAY = "2026-12-26"
KO = daily.owner.midnight(DAY) + 420*M
PROBS = {(i, j): (4-i)*(4-j)/100 for i in range(4) for j in range(4)}
GRID = h.base.model.to_matrix(PROBS).tolist()
FIXTURE = dict(provider="API-Football", fixture_id="5", home_team_id="1", away_team_id="2", home_team="A", away_team="B",
               kickoff_utc=KO.isoformat())


@pytest.fixture(autouse=True)
def no_named_pair(monkeypatch):
    """These cases need a day without a named pair, whatever the owner names later."""
    monkeypatch.setattr(daily.owner, "PAIRS", {k: v for k, v in daily.owner.PAIRS.items() if k != DAY})


def quotes(at, provider=100, receipt=2, **extra):
    return [dict(market="correct_score_90min", fixture_id="5", kickoff_utc=KO.isoformat(), bookmaker=name, score=list(s),
                 observed_at_utc=(at-receipt*M).isoformat(), updated_at_utc=(at-provider*M).isoformat(), decimal_odds=.9/p, **extra)
            for name in ("alpha", "beta", "gamma") for s, p in PROBS.items()]


# ------------------------------------------------------------------ a cached answer is not a new receipt

def answer(update):
    values = [{"value": f"{a}:{b}", "odd": str(round(.9/p, 2))} for (a, b), p in PROBS.items()]
    return [{"fixture": {"id": 5, "date": KO.isoformat()}, "update": update.isoformat(),
             "bookmakers": [{"name": n, "bets": [{"name": "Correct Score", "values": values}]} for n in ("alpha", "beta", "gamma")]}]


def client(tmp_path, now, status, age):
    """The real client over one saved download: ``status`` and ``age`` as ``api_football._request`` reports them."""
    def request(key, endpoint, params, **_):
        return {"data": answer(now - 200*M), "metadata": {"cache_status": status, "stale": status == "stale_fallback",
                                                         "age_seconds": age, "fetched_at_utc": (now - timedelta(seconds=age)).isoformat()}}
    ledger = S.Ledger(tmp_path, now, "prices", {S.ApiFootball.PROVIDER: 10})
    return S.ApiFootball("k", ledger, request=request)


def test_an_old_download_after_a_provider_error_is_never_stored_as_new(tmp_path):
    now = KO - 40*M
    api = client(tmp_path, now, "stale_fallback", 1100)
    assert S.refresh_odds(tmp_path, api, FIXTURE, now) is False
    assert api.calls == 1 and V.load_quotes(tmp_path, "5") == []


@pytest.mark.parametrize("status, age", [("network", 0), ("fresh_cache", 240)])
def test_a_stored_receipt_is_the_time_of_the_download(tmp_path, status, age):
    now = KO - 40*M
    assert S.refresh_odds(tmp_path, client(tmp_path, now, status, age), FIXTURE, now)
    assert {V.utc(q["observed_at_utc"]) for q in V.load_quotes(tmp_path, "5")} == {now - timedelta(seconds=age)}


def test_the_early_collector_keeps_the_download_time_too(tmp_path):
    now = KO - 300*M
    out = tmp_path / V.OUT_NAME
    assert V._save_quotes(out, FIXTURE, answer(now - 30*M), now, (now - 9*M).isoformat(), "early", {"fixture": 5})
    assert V._last_capture(out, "5") == now - 9*M
    assert P.for_fixture(tmp_path, FIXTURE, now + 82*M)["state"] == P.RECEIPT_EXPIRED          # 91 minutes, not 82


def test_the_real_cache_really_answers_with_an_old_download(tmp_path, monkeypatch):
    """The fault as it can happen: a download, then a provider failure ten minutes later."""
    clock = [1_800_000_000.]
    monkeypatch.setattr(api_football, "CACHE", tmp_path)
    monkeypatch.setattr(api_football.time, "time", lambda: clock[0])
    good = SimpleNamespace(status_code=200, headers={}, raise_for_status=lambda: None, json=lambda: {"response": [{"x": 1}]})
    monkeypatch.setattr(api_football.requests, "get", lambda *a, **k: good)
    api_football._request("k", "/odds", {"fixture": 5}, with_metadata=True, max_cache_age_seconds=300)
    clock[0] += 600
    def down(*a, **k):
        raise api_football.requests.ConnectionError
    monkeypatch.setattr(api_football.requests, "get", down)
    got = api_football._request("k", "/odds", {"fixture": 5}, with_metadata=True, max_cache_age_seconds=300)
    assert got["metadata"]["stale"] is True and got["metadata"]["age_seconds"] == 600


def test_a_price_without_the_bookmakers_own_time_is_refused():
    now = KO - 40*M
    good = P.evaluate(quotes(now, timestamp_basis="bookmaker_quote_updated_at"), cutoff=now, kickoff=KO, fixture_id="5")
    bad = P.evaluate(quotes(now, timestamp_basis="api_response_fetched_at"), cutoff=now, kickoff=KO, fixture_id="5")
    assert good["ok"] and not bad["ok"] and {r["reason"] for r in bad["lists"]} == {"no_provider_time"}


# ------------------------------------------------------------------ refresh before the third list expires

@pytest.mark.parametrize("provider, receipt, asked", [(100, 5, False), (100, 71, True), (345, 5, True), (339, 5, False), (100, 91, True)])
def test_lists_that_end_before_the_deadline_are_asked_for_while_still_usable(tmp_path, monkeypatch, provider, receipt, asked):
    now = KO - 41*M                                   # the official deadline is 21 minutes away
    other = {**FIXTURE, "fixture_id": "6", "home_team_id": "3", "away_team_id": "4", "home_team": "C", "away_team": "D"}
    rows = [(KO, {"fixture": f, "evidence": {"core_evidence": True}}) for f in (FIXTURE, other)]
    monkeypatch.setattr(daily, "candidates", lambda root, at, day: rows if day == DAY else [])
    monkeypatch.setattr(V, "load_quotes", lambda root, fid: [dict(q, fixture_id=str(fid)) for q in quotes(now, provider, receipt)])
    assert bool(list(fetch._late_prices(tmp_path, now))) is asked
    assert bool(daily.base.prices(tmp_path, FIXTURE, now)) is (receipt <= 90)


def test_the_page_never_promises_a_refresh_in_the_past(tmp_path):
    now, lock = KO - 300*M, KO - 60*M
    assert fetch.next_refresh(tmp_path, "5", now, now + 60*M, lock) == now + 50*M
    assert fetch.next_refresh(tmp_path, "5", now, None, lock) == now
    asked = V._Attempts(S.base(tmp_path) / "requests_prices" / "preview", now - 5*M)
    asked.mark("5")
    assert fetch.next_refresh(tmp_path, "5", now, None, lock) == now + 55*M


# ------------------------------------------------------------------ both floors decide who is eligible

def leg(i, market, trust=1.):
    f = dict(provider="API-Football", fixture_id=str(i), home_team_id=str(2*i), away_team_id=str(2*i+1), home_team=f"H{i}",
             away_team=f"A{i}", kickoff_utc=KO.isoformat())
    return KO, dict(fixture=f, grid=GRID, market_grid=market, reliability=trust), h.slate._leg_top(GRID)


def test_a_leading_pair_below_the_blended_floor_does_not_block_the_next_one():
    folded = np.zeros_like(np.array(GRID))
    folded[10, 0] = 1.                                # half its blend sits in the "10 or more" cell
    legs = [leg(1, folded.tolist(), 1.), leg(2, GRID, .9), leg(3, GRID, .8), leg(4, GRID, .7)]
    lead, _ = h.base.rank(legs, KO-24*M, shadow=True, least=.05)
    assert [x["fixture"]["fixture_id"] for x in lead["legs"]] == ["1", "2"]
    best, _ = h.rank(legs, KO-24*M, .05)
    assert [x["fixture"]["fixture_id"] for x in best["legs"]] == ["2", "3"]
    assert h.rank(legs[:2], KO-24*M, .05) == (None, h.NONE_PASSED)
    assert h.rank(legs[1:], KO-24*M, .05)[0] == h.base.rank(legs[1:], KO-24*M, shadow=True, least=.05)[0]


# ------------------------------------------------------------------ why a double lost, why a day had none

def record(lines):
    legs = [dict(grid=GRID, lineup=i == 0, books=[1, 2, 3]) for i in (0, 1)]
    return dict(legs=legs, lines=lines)


@pytest.mark.parametrize("scores, miss", [
    (["1-0", "0-0"], None), (["3-3", "0-0"], "match A's score missing"), (["0-0", "3-3"], "match B's score missing"),
    (["3-3", "3-2"], "both scores missing"), (["1-0", "1-0"], "both scores picked, never on one line")])
def test_every_kind_of_miss_is_named(scores, miss):
    lines = [["0-0", "0-0"], ["0-0", "1-0"], ["1-0", "0-0"], ["0-0", "0-1"], ["0-1", "0-0"]]
    d = h.diagnose(record(lines), scores)
    assert d["miss"] == miss and d["lineups_confirmed"] == 1 and d["books"] == [3, 3]
    if scores == ["1-0", "1-0"]:
        assert d["joint_rank"] > 5                    # the right combination stood outside the five
    q = h.shape.grid(GRID)
    assert d["result_chances"][0] == pytest.approx(q[h.shape.H > h.shape.A].sum() if scores[0] == "1-0" else q[h.shape.H == h.shape.A].sum(), abs=1e-4)
    row = {"diagnosis": d, "v63_hit": miss is None}
    counts = h.misses([row])
    assert counts["lost"] == (miss is not None) and (miss is None or counts[miss] == 1)


def test_a_skipped_day_says_whether_prices_were_the_reason(tmp_path):
    folder = daily.folder(tmp_path)
    status = dict(day=DAY, checked=4, eligible=1, confirmed=0,
                  excluded={"fewer than three recent price lists": 2, "limited history": 1})
    for at in (KO-25*M, KO-24*M, KO-20*M):
        h.note_check(folder, status, "waiting", at)
    h.note_check(folder, {**status, "checked": 0}, "nothing near kickoff", KO)
    assert h.skipped_why(folder, DAY) == {"day": DAY, "checks": 2, "eligible_at_most": 1, "refused_for_prices": 4,
                                          "refused_for_other_reasons": 2}
    assert h.skipped_why(folder, "2026-12-27") == {"day": "2026-12-27", "checks": 0}
    assert not list(folder.rglob("*.json"))           # outside every official folder


def test_every_price_reason_is_one_the_selector_really_gives():
    text = "".join(Path(m.__file__).read_text(encoding="utf-8") for m in (P, h.base))
    assert all(f'"{why}"' in text for why in h.PRICE_REASONS)


# ------------------------------------------------------------------ the page

@pytest.mark.v56_site
def test_the_preview_shows_readiness_and_falls_back_openly(tmp_path, monkeypatch):
    now, folder = KO - 200*M, daily.folder(tmp_path)
    games = [dict(day=DAY, core=True, kickoff_utc=KO.isoformat(), fixture_id=str(i), home_team=f"H{i}", away_team=f"A{i}",
                  top=[[s, .15] for s in ("0-0", "1-0", "0-1", "1-1", "2-0")]) for i in (1, 2)]
    write(tmp_path / site.PREVIEW_FILE, {"games": games, "updated_at_utc": now.isoformat()})
    h.registration(folder, now - 10*M)
    ready = [dict(id=str(i), books=4, stored=5, refused={"SUSPENDED": 1}, lineup=False) for i in (1, 2)]
    lines = [dict(score1="0-0", score2="0-0", first_probability=.2, second_probability=.2, joint_probability=.04)]
    view = dict(day=DAY, preview_only=True, as_of=now.isoformat(), fixtures=games, readiness=ready)
    write(folder / "v63_preview.json", h.seal({**view, "prediction_engine": "V63", "lines": lines, "coverage": .2,
                                               "expires": (now + 30*M).isoformat()}))
    got = site.outlook(tmp_path, now, DAY)
    assert got["prediction_engine"] == "V63" and got["blend"] == "shown" and got["readiness"] == ready
    late = site.outlook(tmp_path, now + 31*M, DAY)    # its prices have expired: old lines go, the reasons stay
    assert "prediction_engine" not in late and late["blend"] == "waiting" and late["readiness"] == ready
    write(folder / "v63_preview.json", h.seal(view))  # never had enough prices
    assert site.outlook(tmp_path, now, DAY)["blend"] == "waiting" and site.outlook(tmp_path, now, DAY)["readiness"] == ready
    write(folder / "v63_preview.json", {**h.seal(view), "readiness": []})       # damaged
    assert "readiness" not in site.outlook(tmp_path, now, DAY)


def test_the_agents_page_names_no_engine_version():
    report = {"recent": [], "v63": h.report([])}
    text = json.dumps(zz_agents.plain(zz_agents.unversioned(report)))
    assert not re.search(r"\bv\d", text, re.I) and '"blend_hits"' in text and '"match_hits"' in text
    script = Path(__file__).resolve().parents[1].joinpath("matchday_web", "app.js").read_text(encoding="utf-8")
    assert "r.blend.blend_hits" in script and "r.blend.match_hits" in script


def test_a_change_to_the_engine_runs_the_release_checks():
    flows = Path(__file__).resolve().parents[1] / ".github" / "workflows"
    for flow in ("zz-agents.yml", "v47-pro-five.yml"):
        text = (flows / flow).read_text(encoding="utf-8")
        assert all(f"'{name}'" in text for name in ("v63_double.py", "v54_prices.py", "v62_prices.py"))


# ------------------------------------------------------------------ no alarm for a window nobody needed

@pytest.mark.parametrize("gap, teams, issued, alarm", [
    (10, "CD", None, True), (10, "CD", -300, False), (10, "CD", -22, True), (25, "CD", None, False), (10, "AD", None, False)])
def test_a_window_is_missed_only_while_a_pick_was_possible(tmp_path, gap, teams, issued, alarm):
    """22 Dec 2026: locked at 11:36 UTC, and the 12:45 window still raised "the pick was not checked"."""
    import zz_agent_diagnosis
    for fid, ko, (home, away) in (("5", KO, "AB"), ("6", KO + gap*M, teams)):
        write(tmp_path / V.OUT_NAME / "v52_game_sets" / DAY / f"{fid}.json",
              {"fixture": {**FIXTURE, "fixture_id": fid, "home_team": home, "away_team": away, "kickoff_utc": ko.isoformat()}})
    if issued:
        write(daily.folder(tmp_path) / "decisions" / f"{DAY}.json", {"issued": (KO + issued*M).isoformat()})
    ctx = zz_agents.Context(zz_agents.Orchestrator(tmp_path, now=KO - 10*M, env={}), "zz-update", {"kind": "five_health"})
    rows = zz_agent_diagnosis.window_gaps(ctx)
    assert bool(ctx.found) is alarm and [r["kickoff"] for r in rows] == [KO.isoformat()]*alarm


def test_the_live_engine_does_not_import_the_experiments():
    text = Path(h.__file__).read_text(encoding="utf-8")
    assert "v59_research" not in text and "v59_run" not in text


def test_the_official_locks_of_december_stay_valid_on_every_python():
    """25 Dec 2026: a different 17th digit made the website call a sound lock invalid and hide its loss."""
    root = Path(__file__).resolve().parent.parent / "data"
    now = V.utc("2026-12-26T00:00:00Z")
    for day in ("2026-12-24", "2026-12-25"):
        assert official.state(root, day, now)["state"] != official.INVALID


def test_only_rounding_is_forgiven():
    same = h._same
    row = {"coverage": 0.10674773744766401, "lines": [["0-1", "1-1"]], "ok": True, "record_sha256": "a"}
    assert same(row, {**row, "coverage": 0.10674773744766403, "record_sha256": "b"})
    for change in ({"coverage": 0.1067477375}, {"lines": [["0-1", "1-0"]]}, {"ok": 1}, {"coverage": None}, {"new": 1}):
        assert not same(row, {**row, **change})
    assert not same({"leg": row}, {"leg": {**row, "record_sha256": "b"}})      # an inner seal still has to match
