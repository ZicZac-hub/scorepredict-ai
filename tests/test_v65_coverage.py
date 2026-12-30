"""Shared exposure triggers a second look. A comparison never edits an official decision."""
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pytest

import v65_coverage as trial
import v65_double as engine
import zz_agent_critic as critic
import zz_agent_v65 as shared
import zz_agent_watch as watch
import zz_agents as agents
from zz_agent_tools import read, write

DAY = "2090-01-01"
NOW = datetime(2089, 12, 31, 13, tzinfo=timezone.utc)
FIRST = NOW + timedelta(hours=6)
LINES = [["1-0", "0-1"], ["1-0", "0-2"], ["2-0", "0-1"], ["1-0", "1-1"], ["2-0", "0-2"]]


def grid(cells):
    q = np.zeros((11, 11))
    q[:10, :10] = (1 - sum(cells.values())) / (100 - len(cells))
    for ij, value in cells.items():
        q[ij] = value
    return q.tolist()


def sample():
    a = grid({(1, 0): .175, (2, 0): .151, (0, 0): .11, (1, 1): .108})
    b = grid({(0, 1): .127, (0, 2): .119, (1, 1): .104, (1, 2): .100})
    market = grid({(0, 1): .127, (0, 2): .110, (1, 1): .104, (1, 2): .104})
    parts = [{"V63": q, "V64": q, "exact-score prices": p} for q, p in [(a, a), (b, market)]]
    return [a, b], parts


def test_close_fifth_line_must_remove_risk_and_improve_market_and_lowest_estimate():
    grids, parts = sample()
    change = trial.compare(grids, LINES, parts)
    assert change["covered_events"] == [[1, "over 2.5 goals"]]
    assert change["line"] == ["1-0", "1-2"] and change["instead_of"] == LINES[4]
    assert change["after"] < change["before"] and change["lowest_after"] > change["lowest_before"]
    parts[1]["V63"] = grid({(0, 2): .11, (1, 2): .05})
    assert trial.compare(grids, LINES, parts) is None
    parts[1]["V63"] = grids[1]
    parts[1]["exact-score prices"] = grids[1]
    assert trial.compare(grids, LINES, parts) is None
    del parts[0]["exact-score prices"]
    assert trial.compare(grids, LINES, parts) is None


def test_reject_too_costly_line_and_protect_existing_result_diversity():
    grids, parts = sample()
    grids[1] = grid({(0, 1): .127, (0, 2): .119, (1, 1): .104, (1, 2): .095})
    assert trial.compare(grids, LINES, parts) is None
    grids, parts = sample()
    # The fifth line is the only draw in B. A 1-2 away win would remove it.
    lines = LINES[:3] + [LINES[4], LINES[3]]
    parts[1]["exact-score prices"] = grid({(0, 1): .127, (0, 2): .119, (1, 1): .078, (1, 2): .130})
    assert trial.compare(grids, lines, parts) is None


@pytest.fixture
def locked(tmp_path):
    grids, parts = sample()
    legs = [{"grid": q, "fixture": {"fixture_id": str(i), "home_team": "H"+str(i), "away_team": "A"+str(i),
                                     "kickoff_utc": FIRST.isoformat()}} for i, q in enumerate(grids)]
    rec = engine.seal({"day": DAY, "prediction_engine": "V65", "version": engine.NAMED, "status": "frozen",
                       "cutoff": NOW.isoformat(), "issued": NOW.isoformat(), "legs": legs, "lines": LINES, "coverage": .1,
                       "v65": {"state": engine.COMBINED, "matches": [{"v64": {"grid": q}, "why": None} for q in grids]},
                       "v63_reference": {"legs": [{"grid": p["V63"], "market_grid": p["exact-score prices"]} for p in parts]}})
    write(tmp_path / "zz_agents/exact_five_big/decisions" / (DAY + ".json"), rec)
    return rec, shared.sets(tmp_path, NOW)[0], trial._path(tmp_path, DAY)


def test_no_preview_unofficial_late_wrong_source_or_backfill(tmp_path, locked):
    rec, item, path = locked
    for diff in ({"locked": False}, {"track": "unofficial"}, {"engine": "V63"}, {"sha256": "other"}):
        trial.capture(tmp_path, {**item, **diff}, NOW)
    trial.capture(tmp_path, item, FIRST)
    trial.capture(tmp_path, {**item, "first": FIRST + timedelta(days=1)}, FIRST)
    assert not path.exists() and trial.grade(tmp_path, rec, LINES[0]) is None
    assert trial._body(rec, NOW - timedelta(seconds=1)) is None
    changed = {**rec, "v65": {**rec["v65"], "fifth_line": {"changed": True}}}
    assert trial._body(changed, NOW)["swap"] is None


def test_sealed_trial_records_both_directions_and_never_replaces_itself(tmp_path, locked):
    rec, item, path = locked
    trial.capture(tmp_path, item, NOW)
    data = path.read_bytes()
    trial.capture(tmp_path, item, NOW + timedelta(minutes=1))
    assert data == path.read_bytes() and engine.slate.intact(read(path))
    assert Path("v65/coverage_trial", DAY + ".json") in watch.write_once(tmp_path / "zz_agents")
    assert trial.grade(tmp_path, rec, ["1-0", "1-2"])["gained"]
    assert trial.grade(tmp_path, rec, LINES[4])["lost"]
    assert trial.grade(tmp_path, rec, LINES[0])["trial_hits"]
    assert not trial.grade(tmp_path, rec, ["3-3", "2-2"])["trial_hits"]
    assert engine.slate.intact(rec) and rec["lines"] == LINES
    saved = read(path)
    del saved["record_sha256"]
    for diff in ({"at": FIRST.isoformat()}, {"fixtures": ["1", "0"]}, {"source": "different"}, {"swap": None}):
        write(path, engine.seal({**saved, **diff}))
        with pytest.raises(ValueError):
            trial.grade(tmp_path, rec, LINES[0])
    path.write_text("broken")
    with pytest.raises(ValueError):
        trial.grade(tmp_path, rec, LINES[0])


def test_agreement_does_not_suppress_review_or_bypass_limits(tmp_path, locked, monkeypatch):
    rec, item, path = locked
    item["locked"] = False
    item["parts"] = [{"V63": q, "V64": q} for q in item["grids"]]
    monkeypatch.setattr(shared, "sets", lambda root, now: [item])
    def run(at):
        o = agents.Orchestrator(tmp_path, now=at, env={})
        o.load()
        ctx = agents.Context(o, "zz-critic", {"kind": "review"})
        return critic.task(ctx)["metrics"]
    result = run(NOW)
    assert result["spread"] == 0 and result["asked"] == ["zz-market.history", "zz-news.search"]
    assert any("also rules out" in s for s in result["reviewed"][0]["text"])
    assert not run(FIRST - timedelta(minutes=30))["asked"]
    assert not run(FIRST - timedelta(hours=13))["asked"]
    item["track"] = "unofficial"
    assert not run(NOW)["asked"] and not path.exists()
    item.update(track="official", locked=True)
    assert not run(NOW)["asked"] and read(path)["source"] == rec["record_sha256"]


def authorised_inputs():
    grids, parts = sample()
    ids = [("1611461", "904", "911"), ("1557541", "36", "42")]
    legs, answers = [], []
    at = "2026-12-30T13:00:00+00:00"
    for i, (fid, home, away) in enumerate(ids):
        fixture = {"fixture_id": fid, "home_team_id": home, "away_team_id": away,
                   "home_team": "H" + home, "away_team": "A" + away, "kickoff_utc": f"2026-12-30T19:{30*i:02d}:00Z"}
        legs.append({"fixture": fixture, "grid": grids[i], "market_grid": parts[i]["exact-score prices"],
                     "reliability": .85, "lineup": False, "player_adjustment": None})
        answers.append(({"grid": grids[i], "fixture": fixture, "cutoff": at,
                         "prices": {"newest_update": at, "newest_receipt": at}}, None))
    return {"day": "2026-12-31", "prediction_engine": "V63", "status": "frozen", "legs": legs,
            "cutoff": at, "issued": "2026-12-30T13:00:04+00:00"}, answers


def issue(body, answers, version=engine.NAMED):
    data = Path(__file__).resolve().parents[1] / "data"
    folder = data / "zz_agents/exact_five_big"
    ref = engine.seal(body)
    rec = engine.promote(ref, engine.registration(folder), engine.weights(data), answers, version=version)
    assert engine.unwrap(rec, folder, body["day"], version=version) == ref
    assert shared.reproduce(rec) is None
    return rec


def test_authorised_pair_has_same_preview_lock_grade_and_independent_replay(monkeypatch):
    import v65_site
    body, answers = authorised_inputs()
    rec = issue(body, answers)
    assert rec["lines"] == LINES[:4] + [["1-0", "1-2"]]
    note = rec["v65"]["fifth_line"]
    assert note["selected_rank"] == 6 and note["coverage_swap"]["instead_of"] == LINES[4]
    assert note["original_coverage"] > rec["coverage"] >= .05
    assert rec["ranking_score"] == pytest.approx(.85 ** 2 * rec["coverage"])
    assert trial._body(rec, engine.V.utc(rec["issued"])) is None
    rows = [shared._row(body["day"], rec, s) for s in (LINES[4], rec["lines"][4])]
    assert shared.pair_table(rows)["fifth_line"] == {"verified": 2, "changed": 2, "gained": 1, "lost": 1}
    data = Path(__file__).resolve().parents[1] / "data"
    at = engine.V.utc(body["cutoff"])
    monkeypatch.setattr(engine.adapters, "Second", lambda *args: None)
    monkeypatch.setattr(engine, "answers_for", lambda *args: answers)
    view = {**body, "fixtures": [x["fixture"] for x in body["legs"]], "readiness": [], "coverage": .1,
            "expires": (at + timedelta(minutes=10)).isoformat(), "lines": [dict(score1=a, score2=b) for a, b in LINES]}
    preview = engine.preview(data, data / "zz_agents/exact_five_big", at, body["day"], view, body["legs"])
    assert [[x["score1"], x["score2"]] for x in preview["lines"]] == rec["lines"]
    assert preview["coverage"] == rec["coverage"] and sum(x["joint_probability"] for x in preview["lines"]) == rec["coverage"]
    assert "Exact-score prices favour" in v65_site.of_preview(preview)["points"][0]
    assert engine.fresh_enough(engine.seal(preview), view, at, body["legs"])
    del preview["combination"]["fifth_line"]["coverage_rule"]
    assert not engine.fresh_enough(engine.seal(preview), view, at, body["legs"])
    tampered = {k: v for k, v in rec.items() if k != "record_sha256"}
    tampered.update(lines=LINES, coverage=note["original_coverage"])
    assert shared.reproduce(engine.seal(tampered))
    with pytest.raises(ValueError):
        engine.unwrap(engine.seal(tampered), data / "zz_agents/exact_five_big", rec["day"], version=engine.NAMED)


@pytest.mark.parametrize("case", ["other_day", "other_pair", "wrong_team", "unofficial", "automatic", "missing_price", "no_support", "degraded"])
def test_price_swap_requires_exact_authorisation_and_current_support(case):
    body, answers = authorised_inputs()
    version = engine.NAMED
    if case == "other_day":
        body["day"] = "2027-01-01"
    if case == "other_pair":
        body["legs"][0]["fixture"]["fixture_id"] = "100"
    if case == "wrong_team":
        body["legs"][0]["fixture"]["home_team_id"] = "100"
    if case == "unofficial":
        version = engine.UNOFFICIAL
    if case == "automatic":
        version = engine.VERSION
    if case == "missing_price":
        del body["legs"][0]["market_grid"]
    if case == "no_support":
        body["legs"][1]["market_grid"] = body["legs"][1]["grid"]
    if case == "degraded":
        answers[0] = (None, "missing")
    rec = issue(body, answers, version)
    assert rec["lines"] == LINES and not rec["v65"]["fifth_line"]["changed"]
