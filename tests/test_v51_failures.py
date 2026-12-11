"""Failure reports: written once after a lost pick, never touching it; the site shows why."""
from datetime import datetime, timedelta, timezone
import json

import numpy as np

import matchday_site
import v47_pro_five as v
import v50_big_games as big
import v51_failures as FL
import v51_full_evidence as F
import v51_model as M

KO = datetime(2026, 12, 9, 19, 0, tzinfo=timezone.utc)


def _leg(fid, lh, la):
    g = M.dc_matrix(lh, la)
    return {"provider": "API-Football", "fixture_id": fid, "home_team": f"H{fid}", "away_team": f"A{fid}",
            "home_team_id": fid + "1", "away_team_id": fid + "2", "kickoff_utc": KO.isoformat(), "competition": "PL",
            "league_id": 39, "v51_grid": g.tolist(), "market_grid": g.tolist(),
            "v51_evidence": {"evidence_quality": {"label": "medium", "score": 0.57, "missing": ["confirmed_lineups"]}}}


def _record(tmp_path, actual):
    legs = [_leg("81", 1.5, 0.7), _leg("82", 1.2, 1.0)]
    lines, _ = v.optimal_five(M.to_probs(np.array(legs[0]["v51_grid"])), M.to_probs(np.array(legs[1]["v51_grid"])), k=10)
    rec = {"version": F.VERSION, "sydney_date": "2026-12-10", "fixtures": legs,
           "five": {"lines": lines[:5], "estimated_coverage": sum(x["joint_probability"] for x in lines[:5])},
           "ten": {"lines": lines, "estimated_coverage": sum(x["joint_probability"] for x in lines)},
           "predicted_at_utc": (KO - timedelta(minutes=58)).isoformat(),
           "decision_cutoff_utc": (KO - timedelta(minutes=60)).isoformat()}
    rec["record_sha256"] = v.digest(rec)
    folder = tmp_path / v.OUT_NAME / F.SET_DIR
    folder.mkdir(parents=True)
    (folder / "2026-12-10.json").write_text(json.dumps(rec))
    results = tmp_path / v.OUT_NAME / "results"
    results.mkdir(parents=True)
    for l, (h, a) in zip(legs, actual):
        (results / f"{l['fixture_id']}.json").write_text(json.dumps({
            **{k: l[k] for k in ("provider", "fixture_id", "home_team_id", "away_team_id", "kickoff_utc")},
            "home_goals": h, "away_goals": a, "status": "FT", "score_basis": "regulation", "evidence_version": 2,
            "verified_at_utc": (KO + timedelta(hours=3)).isoformat()}))
    return rec


def test_a_lost_double_gets_one_report_and_the_pick_is_untouched(tmp_path):
    _record(tmp_path, [(2, 0), (2, 0)])
    pick = (tmp_path / v.OUT_NAME / F.SET_DIR / "2026-12-10.json").read_bytes()
    now = KO + timedelta(days=1)
    out = F.evaluate(root=tmp_path, now=now)
    assert out["failure_reports_written"] == {"big": ["2026-12-10"]}
    rep = json.loads((tmp_path / v.OUT_NAME / FL.FAIL_DIR / "big" / "2026-12-10.json").read_text())
    assert rep["bet1_hit"] is False and rep["combination"]["rank"] > 5
    assert any(r.startswith(("combination_ranking", "score_ranking")) for r in rep["reasons"])
    assert {"market alone", "Dixon-Coles", "negative binomial", "bivariate Poisson"} <= set(rep["other_models_same_pair"])
    assert rep["legs"][0]["evidence_missing_at_lock"] == ["confirmed_lineups"]
    again = F.evaluate(root=tmp_path, now=now + timedelta(hours=1))
    assert again["failure_reports_written"] == {}
    assert (tmp_path / v.OUT_NAME / F.SET_DIR / "2026-12-10.json").read_bytes() == pick


def test_the_site_shows_why_it_lost_and_the_winning_line(tmp_path, monkeypatch):
    monkeypatch.setattr(F, "WEBSITE_FROM_DAY", "2026-12-01")
    rec = _record(tmp_path, [(2, 0), (2, 0)])
    now = KO + timedelta(days=1)
    F.evaluate(root=tmp_path, now=now)
    d = matchday_site._v51_doubles(tmp_path, tmp_path / v.OUT_NAME, F, now, v._results(tmp_path), v, big)["2026-12-10"]
    assert d["won5"] is False and d["reasons"] and d["combination_rank"] > 5
    assert [g["evidence"] for g in d["games"]] == ["medium", "medium"]
    # a won double names the line that won
    tmp2 = tmp_path / "won"
    tmp2.mkdir()
    rec2 = _record(tmp2, [tuple(map(int, rec["five"]["lines"][2]["score1"].split("-"))),
                          tuple(map(int, rec["five"]["lines"][2]["score2"].split("-")))])
    d2 = matchday_site._v51_doubles(tmp2, tmp2 / v.OUT_NAME, F, now, v._results(tmp2), v, big)["2026-12-10"]
    assert d2["won5"] is True and d2["winning_line"] == 3 and "reasons" not in d2
