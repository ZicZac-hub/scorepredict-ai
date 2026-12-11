import json

from website_prediction_archive import archive


def test_archive_separates_strong_team_from_official(tmp_path):
    base = tmp_path / "v47_pro_five"
    base.mkdir()
    fixtures = [{"home_team": "A", "away_team": "B"}, {"home_team": "C", "away_team": "D"}]
    row = {"day": "2026-12-10", "fixtures": fixtures, "actual_scores": ["1-1", "1-1"],
           "status": "verified", "five": {"hit": True, "lines": ["1-1 & 1-1"]},
           "ten": {"hit": True, "lines": ["1-1 & 1-1"]}}
    official = {**row, "five": {"hit": False, "lines": ["0-0 & 0-0"]}}
    pending = {**row, "day": "2026-12-11", "status": "pending"}
    payload = {"pair_record": {"rows": [official]},
               "v50_record": {"strong": {"rows": [row, pending]}}}
    (base / "status.json").write_text(json.dumps(payload))
    result = archive(tmp_path)
    strong = next(x for x in result["summaries"] if x["model"] == "V50 Strong Teams"
                  and x["kind"] == "Exact five")
    assert (strong["wins"], strong["losses"], strong["pending"], strong["rate"]) == (1, 0, 1, 100)
    official = next(x for x in result["summaries"] if x["model"] == "V48 daily pair"
                    and x["kind"] == "Exact five")
    assert official["wins"] == 0 and official["losses"] == 1
    assert next(x for x in result["rows"] if x["model"] == "V50 Strong Teams"
                and x["day"] == "2026-12-10")["official"] is False
    assert archive(tmp_path / "missing")["rows"] == []


def test_older_summary_uses_published_counts(tmp_path):
    directory = tmp_path / "v23_prospective"
    directory.mkdir()
    (directory / "performance.json").write_text(json.dumps({"methods": {"v23_market_form": {"hits": 3, "verified": 23, "pending": 1}}}))
    row = archive(tmp_path)["older_summaries"][0]
    assert row["model"] == "V23"
    assert (row["wins"], row["losses"], row["pending"], row["rate"]) == (3, 20, 1, 13.0)



def test_v51_rows_come_from_the_frozen_record_like_the_website(tmp_path, monkeypatch):
    """The archive and the website grade the same V51 frozen record with the same rules."""
    import json
    from datetime import datetime, timedelta, timezone
    import matchday_site
    import v47_pro_five as v
    import v50_big_games as big
    import v51_full_evidence as F
    ko = datetime(2026, 12, 12, 19, 45, tzinfo=timezone.utc) - timedelta(days=2)   # settled before today
    monkeypatch.setattr(F, "WEBSITE_FROM_DAY", "2026-12-01")

    def leg(fid, home, away):
        return {"provider": "API-Football", "fixture_id": fid, "home_team": home, "away_team": away,
                "home_team_id": fid + "1", "away_team_id": fid + "2", "kickoff_utc": ko.isoformat(),
                "competition": "PL", "league_id": 39}
    lines = [{"score1": a, "score2": b, "first_probability": 0.1, "second_probability": 0.1,
              "joint_probability": 0.01} for a, b in (("1-1", "0-1"), ("1-0", "1-1"), ("0-0", "1-1"), ("2-1", "1-1"),
                                                     ("1-1", "1-1"), ("0-1", "1-1"), ("1-2", "1-1"), ("1-1", "0-0"),
                                                     ("1-1", "1-0"), ("0-0", "0-0"))]
    rec = {"version": F.VERSION, "sydney_date": "2026-12-11", "fixtures": [leg("91", "A", "B"), leg("92", "C", "D")],
           "five": {"lines": lines[:5], "estimated_coverage": 0.05}, "ten": {"lines": lines, "estimated_coverage": 0.1},
           "predicted_at_utc": (ko - timedelta(minutes=55)).isoformat(),
           "decision_cutoff_utc": (ko - timedelta(minutes=60)).isoformat()}
    rec["record_sha256"] = v.digest(rec)
    folder = tmp_path / v.OUT_NAME / F.SET_DIR
    folder.mkdir(parents=True)
    (folder / "2026-12-11.json").write_text(json.dumps(rec))
    results = tmp_path / v.OUT_NAME / "results"
    results.mkdir(parents=True)
    for l, (h, a) in zip(rec["fixtures"], ((1, 1), (0, 1))):
        (results / f"{l['fixture_id']}.json").write_text(json.dumps({
            **{k: l[k] for k in ("provider", "fixture_id", "home_team_id", "away_team_id", "kickoff_utc")},
            "home_goals": h, "away_goals": a, "status": "FT", "score_basis": "regulation", "evidence_version": 2,
            "verified_at_utc": (ko + timedelta(hours=3)).isoformat()}))
    out = archive(tmp_path)
    rows = [r for r in out["rows"] if r["model"] == "V51 Full Evidence"]
    assert {(r["kind"], r["hit"], r["status"]) for r in rows} == {("Exact five", True, "verified"),
                                                                     ("Exact ten", True, "verified")}
    site = matchday_site._v51_doubles(tmp_path, tmp_path / v.OUT_NAME, F, datetime.now(timezone.utc),
                                      v._results(tmp_path), v, big)["2026-12-11"]
    assert site["won5"] is True and site["won10"] is True and site["status"] == "verified"
    assert site["finals"] == rows[0]["finals"] == ["1-1", "0-1"]


def test_recheck_rows_are_labelled_and_kept_apart(tmp_path):
    import json
    from website_prediction_archive import archive, RECHECK
    base = tmp_path / "v47_pro_five" / "v51"
    base.mkdir(parents=True)
    (base / "recheck.json").write_text(json.dumps({
        "own_double": [{"day": "2026-12-03", "teams": ["A v B", "C v D"], "actual": ["1-1", "1-1"],
                        "v51_five": ["1-1 & 1-1"], "v51_ten": ["1-1 & 1-1"], "five_hit": True, "ten_hit": True}],
        "games": [{"day": "2026-12-05", "home_team": "A", "away_team": "B", "actual": "1-0", "v51_top": "1-1",
                   "v51_hit": False, "original_top": "1-0"}]}))
    out = archive(tmp_path)
    rows = [r for r in out["rows"] if r.get("recheck")]
    assert {r["kind"] for r in rows} == {"Exact five", "Exact ten", "Single exact score"}
    assert all(r["model"].startswith("Newest model re-check") and not r["official"] for r in rows)
    summary = next(s for s in out["summaries"] if s["model"] == RECHECK and s["kind"] == "Exact five")
    assert summary["recheck"] and summary["wins"] == 1
    # A re-check never shows up in a locked-prediction group.
    assert not [s for s in out["summaries"] if not s.get("recheck") and s["wins"]]
