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
