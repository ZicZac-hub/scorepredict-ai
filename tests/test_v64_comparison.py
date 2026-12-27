"""Paired research uses the real official lock writer, plus a separate preview and news sample."""
from datetime import timedelta
import json

import pytest

import v64_comparison as C
import v64_news as N
import v64_worker as W
import zz_agent_shadow as monitor
import zz_agents as agents
import zz_agent_tasks as tasks
from test_v64_worker import DAY, KO, MIN, SETTINGS, fixture, put, root  # noqa: F401
import test_zz_agent_v63 as primary
from test_unofficial_pair import extra, named, MIDNIGHT  # noqa: F401

pytestmark = pytest.mark.v56_site


@pytest.fixture
def locked(monkeypatch):
    case = primary.Live("test_auto_write_once_and_replay")
    case.setUp()
    try:
        monkeypatch.setattr(C, "FIRST", primary.DAY)
        case.tick(primary.NOW)
        root = case.root
        put(root / "v64/switch.json", {"mode": "shadow"})
        put(root / "v64/weights.json", W.seal(SETTINGS))
        yield root, case.dir / "decisions" / (primary.DAY + ".json")
    finally:
        case.doCleanups()


def _report(root):
    return W.read(root / "v64/comparison.json")


def _final(root, fixture, score):
    put(root / "v47_pro_five/results" / (fixture["fixture_id"] + ".json"),
        {**fixture, "home_goals": int(score[0]), "away_goals": int(score[2]), "score_basis": "regulation",
         "status": "FT", "source": "test", "verified_at_utc": (primary.KO + 120*MIN).isoformat()})


def test_real_primary_lock_immutable_matched_only_after_both_regulation_finals(locked):
    root, source = locked
    before = source.read_bytes()
    at = primary.NOW + 5*MIN
    status = W.run(root, at)
    assert not status["problem"] and status["comparison"]["invalid"] == 0
    path = C._path(root, "official", primary.DAY)
    rec, ref = W.read(path), W.read(source)
    assert rec["official"] is False and rec["research_only"] is True
    shadow = rec["forecast"]
    assert shadow["cutoff"] == ref["cutoff"] and shadow["v63"]["sha256"] == ref["record_sha256"]
    assert len(set(map(tuple, shadow["lines"]))) == 5
    assert not W.lock_path(root, primary.DAY).exists()
    assert _report(root)["totals"]["official"]["pending"] == 1
    later = primary.KO + 180*MIN
    for i, leg in enumerate(ref["legs"]):
        _final(root, leg["fixture"], shadow["lines"][0][i])
        W.run(root, later)
        totals = _report(root)["totals"]["official"]
        assert totals["verified"] == i and totals["pending"] == 1-i
    assert totals["v64"]["hits"] == 1 and totals["v63"]["hits"] == int(shadow["lines"][0] in ref["lines"])
    assert totals["v64"]["mean_joint_log_loss"] > 0
    ctx = agents.Context(agents.Orchestrator(root, now=later), "zz-audit", {"kind": "five_results"})
    assert monitor.check(ctx, {})["scoreboard"][0]["shadow"] == 1
    assert W.read(path) == rec and source.read_bytes() == before
    assert _report(root)["totals"]["unofficial"]["verified"] == 0
    put(path, {**rec, "primary": True})
    W.run(root, later)
    assert _report(root)["totals"]["official"]["invalid"] == 1
    assert _report(root)["totals"]["official"]["verified"] == 0


def test_cannot_backfill_after_kickoff_or_score_a_stale_primary(locked):
    root, source = locked
    W.run(root, primary.KO)
    assert _report(root)["rows"][0]["state"] == "missed"
    assert not C._path(root, "official", primary.DAY).exists()
    put(source, {**W.read(source), "coverage": 1})
    W.run(root, primary.NOW + MIN)
    assert _report(root)["rows"][0]["state"] == "invalid"
    assert not C._path(root, "official", primary.DAY).exists()


def test_preview_connects_all_seven_with_no_shadow_lines_in_website(root, monkeypatch):
    monkeypatch.setattr(C.owner, "EXTRAS", {})
    view = W.seal({"day": DAY, "prediction_engine": "V63", "preview_only": True, "state": "preview only",
                   "as_of": (KO - 60*MIN).isoformat(), "expires": (KO - 30*MIN).isoformat(), "coverage": .11,
                   "fixtures": [fixture("5"), fixture("6")], "lines": [{"score1": f"{x}-0", "score2": "1-1"} for x in range(5)]})
    put(root / "zz_agents/exact_five_big/v63_preview.json", view)
    now = KO - 55*MIN
    assert C.near_decision(root, now)
    W.run(root, now)
    report = _report(root)
    assert report["preview"]["eligible_for_grading"] is False and report["rows"] == []
    assert len(report["preview"]["v64"]) == 5 and not W.lock_path(root, DAY).exists()
    o = agents.Orchestrator(root, now=now)
    for name in agents.AGENTS:
        kind = agents.FIVE_TASKS.get(name, ("search",))[0]
        ctx = agents.Context(o, name, {"kind": kind})
        out = tasks.monitored(ctx, {"metrics": {}})
        result = out["metrics"]["engine_check"]
        assert result["state"] == "checked" and result["worker"] == name and not ctx.found
        assert result["primary"] == "V63" and result["shadow"] == "V64" and not result["live_change"]
        o.results[f"{name}.{kind}"] = out
    o.save()
    page = agents.control_centre(root, now)
    assert all(a["comparison"] for a in page["agents"])
    assert "V64" not in json.dumps(page) and "v64" not in json.dumps(page)
    assert page["comparison"][0]["verified"] == 0
    W.run(root, KO)
    assert _report(root)["preview"] is None and not _report(root)["rows"]


def test_news_requires_matching_fixture_independent_pages_and_known_scorer(root):
    when = KO - 60*MIN
    f = fixture("5")
    source = {"fixture_id": "5", "home": f["home_team"], "away": f["away_team"], "kickoff": f["kickoff_utc"], "checks": []}
    for service, domain in (("gemini", "one.org"), ("openai", "two.org")):
        source["checks"].append({"received": (when - MIN).isoformat(), "service": service, "out": [{
            "side": "home", "player": "Player One", "sources": [["club", "https://" + domain + "/x"]], "said": when.date().isoformat()}]})
    path = root / "zz_agents/news/5.json"
    put(path, source)
    for i in range(5):
        put(root / f"zz_agents/player_games/{i}.json", {"fixture_id": str(i), "kickoff": (KO - timedelta(days=5+i)).isoformat(),
            "seen_at": (when - MIN).isoformat(), "xi": {"10": [["77", "Player One"]]},
            "events": [{"type": "Goal", "team": "10", "player": ["77", "Player One"]}]})
    W.run(root, KO-55*MIN)
    frozen = W.read(W.lock_path(root, DAY))
    study = N.trial(root, frozen, frozen, when, W.lines_of)
    assert study["state"] == "tested"
    assert all(study[k]["coverage"] != frozen["any_line"] for k in ("v63", "v64"))
    assert W.read(W.lock_path(root, DAY)) == frozen
    source["checks"][0]["received"] = (when + MIN).isoformat()
    put(path, source)
    assert N.evidence(root, frozen, frozen, when) == []
    source["checks"][0]["received"] = when.isoformat()
    source["checks"][0]["out"][0]["sources"] = [["same", "https://two.org/x"]]
    put(path, source)
    assert N.evidence(root, frozen, frozen, when) == []


def test_no_silent_success_on_publication_failure(monkeypatch):
    class Failed:
        returncode = 1
    monkeypatch.setattr(W, "_git", lambda *a: Failed())
    assert not W.publish()


def test_additional_named_pair_uses_only_the_matching_window(extra, monkeypatch):
    monkeypatch.setattr(C, "FIRST", primary.DAY)
    root = extra["root"]
    put(root / "v64/switch.json", {"mode": "shadow"})
    put(root / "v64/weights.json", W.seal(SETTINGS))
    assert extra["lock"](MIDNIGHT)[0]["state"] == "locked"
    W.run(root, MIDNIGHT + 5*MIN)
    report = _report(root)
    assert report["totals"]["unofficial"]["pending"] == 1, report["rows"]
    assert report["totals"]["official"]["pending"] == 0
    side = W.read(C._path(root, "unofficial", primary.DAY))["forecast"]
    assert side["window"] == "same_as_v63" and side["v63"]["from"] == "saved lock"
    assert not W.lock_path(root, primary.DAY).exists()


def test_matching_unofficial_price_evidence_and_utc_offsets_are_required():
    f = {"fixture_id": "1", "home_team": "A", "away_team": "B", "home_team_id": "2", "away_team_id": "3",
         "provider": "API-Football", "kickoff_utc": "2026-12-27T14:00:00+00:00"}
    ref = {"fixture": f, "prices_sha256": "a"*64}
    other = {**f, "provider": None, "kickoff_utc": "2026-12-27T14:00:00Z"}
    leg = {"fixture": other, "prices": {"exact_sha256": "a"*64}}
    assert C._same_fixture(leg, ref, "unofficial")
    assert not C._same_fixture(leg, ref, "official")
    assert not C._same_fixture({**leg, "prices": {"exact_sha256": "b"*64}}, ref, "unofficial")
    assert not C._same_fixture({"fixture": other}, {"fixture": f}, "unofficial")
    for k, v in (("provider", "another"), ("kickoff_utc", "2026-12-27T14:00:01Z"),
                 ("home_team_id", "4"), ("fixture_id", "5"), ("away_team", "C")):
        assert not C._same_fixture({**leg, "fixture": {**other, k: v}}, ref, "unofficial")


def test_only_a_release_can_replace_an_active_shadow_process():
    from pathlib import Path
    workflow = (Path(W.__file__).parent / ".github/workflows/v64-unofficial.yml").read_text()
    assert "cancel-in-progress: ${{ github.event_name == 'push' && github.ref == 'refs/heads/main' }}" in workflow
    assert "group: v64-" in workflow and "&& 'fit' || 'follow'" in workflow
    assert "Test V64 before a new version starts" in workflow


def test_compact_day_list_uses_explicit_provider_and_legacy_forecast_is_not_rewritten(extra, monkeypatch):
    monkeypatch.setattr(C, "FIRST", primary.DAY)
    root = extra["root"]
    put(root / "v64/switch.json", {"mode": "shadow"})
    put(root / "v64/weights.json", W.seal(SETTINGS))
    assert extra["lock"](MIDNIGHT)[0]["state"] == "locked"
    for fixture in extra["fixtures"]:
        fixture.pop("provider", None)
        fixture["kickoff_utc"] = fixture["kickoff_utc"].replace("+00:00", "Z")
    W.run(root, MIDNIGHT + 5*MIN)
    path = C._path(root, "unofficial", primary.DAY)
    saved = W.read(path)
    assert _report(root)["totals"]["unofficial"]["pending"] == 1
    assert all(leg["fixture"]["provider"] == "API-Football" for leg in saved["forecast"]["legs"])
    assert all("provider" not in f for f in extra["fixtures"])
    for leg in saved["forecast"]["legs"]:
        leg["fixture"]["provider"] = None
    saved["forecast"] = W.seal({k: v for k, v in saved["forecast"].items() if k != "record_sha256"})
    put(path, W.seal({k: v for k, v in saved.items() if k != "record_sha256"}))
    before = path.read_bytes()
    W.run(root, MIDNIGHT + 7*MIN)
    assert path.read_bytes() == before
    assert _report(root)["totals"]["unofficial"]["pending"] == 1
