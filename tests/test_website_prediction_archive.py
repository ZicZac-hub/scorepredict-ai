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



def test_v51_rows_are_listed_separately(tmp_path):
    import json
    base = tmp_path / "v47_pro_five" / "v51"
    base.mkdir(parents=True)
    row = {"day": "2026-12-12", "status": "verified", "actual_scores": ["1-1", "0-1"],
           "fixtures": [{"home_team": "A", "away_team": "B"}, {"home_team": "C", "away_team": "D"}],
           "five": {"hit": True, "lines": ["1-1 & 0-1"]}, "ten": {"hit": True, "lines": ["1-1 & 0-1"]}}
    (base / "status.json").write_text(json.dumps({"record": {"rows": [row], "worldwide": {"rows": []}}}))
    out = archive(tmp_path)
    rows = out["rows"] if isinstance(out, dict) else out
    labels = {r["model"] for r in rows}
    assert "V51 Full Evidence" in labels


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
