"""The public website: newest scores only, nothing about versions or checks, and no changes to saved records."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re

import pytest

import matchday_site
import v47_pro_five as v
import v48_daily_pair as pair
import v50_big_games as big
from test_v47_pro_five import NOW
from test_v50 import slate

REPO = Path(__file__).parents[1]
HIDDEN = re.compile(r"\bv\d{1,2}\b|version|model|challenger|bookmaker|sha256|unlock|free left|premium", re.I)


@pytest.fixture(autouse=True)
def _fresh():
    big._SMOOTH.clear()


def _files(root):
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(root).rglob("*")) if p.is_file()}


def _slate(tmp_path):
    ko = NOW + timedelta(hours=3)
    slate(tmp_path, {701: (1.6, 0.9, ko, "PL"), 702: (1.1, 1.2, ko + timedelta(hours=1), "EL"),
                     703: (1.4, 1.1, ko + timedelta(hours=2), "PD"), 704: (0.7, 1.4, ko, "PPL")})
    return tmp_path


def test_site_shows_the_newest_scores_and_changes_no_files(tmp_path):
    root = _slate(tmp_path)
    before = _files(root)
    data = matchday_site.build(root, NOW)
    assert _files(root) == before
    assert {g["id"] for g in data["games"]} == {"701", "702", "703", "704"}
    for game in data["games"]:
        assert len(game["top"]) == 7 and sum(game["hda"]) == 100
        chances = [p for _, p in game["top"]]
        assert chances == sorted(chances, reverse=True)
    rows = {str(r["forecast"]["fixture_id"]): r for r in v.candidate_rows(root, NOW)}
    for game in data["games"]:
        (h, a), p = max(big.smoothed(rows[game["id"]]).items(), key=lambda kv: kv[1])
        assert game["top"][0] == [f"{h}-{a}", round(100 * p, 1)]


def test_daily_picks_match_the_recorded_method(tmp_path):
    root = _slate(tmp_path)
    data = matchday_site.build(root, NOW)
    rows = v.candidate_rows(root, NOW)
    day = v.sydney_day(rows[0]["forecast"]["kickoff_utc"])
    same_day = [r for r in rows if v.sydney_day(r["forecast"]["kickoff_utc"]) == day]
    coverage, row, top = big.rank_seven(same_day)[0]
    assert data["pick"]["id"] == str(row["forecast"]["fixture_id"])
    assert [s for s, _ in data["pick"]["top"]] == [f"{h}-{a}" for (h, a), _ in top]
    preview = pair.freeze(root=root, now=NOW, publish=False)["days"][day]["preview"]
    shown = next(d for d in data["doubles"] if d["day"] == day)
    assert [[x[0], x[2]] for x in shown["lines"]] == [[x["score1"], x["score2"]] for x in preview["ten"]["lines"]]
    assert shown["five"] == round(100 * preview["five"]["estimated_coverage"], 1)
    assert shown["ten"] == round(100 * preview["ten"]["estimated_coverage"], 1)


def test_main_screens_hide_internal_labels_and_archive_exposes_safe_model_names(monkeypatch):
    monkeypatch.chdir(REPO)
    data = matchday_site.build()
    # The owner explicitly requested labelled research results in the separate archive.
    # Keep the original no-internal-label rule on all ordinary screens.
    text = json.dumps({k: x for k, x in data.items() if k != "prediction_archive"}, allow_nan=False)
    archive = data["prediction_archive"]
    json.dumps(archive, allow_nan=False)
    assert set(archive) == {"rows", "summaries", "older_summaries", "checked_at"}
    for row in archive["rows"]:
        assert set(row) == {"model", "kind", "day", "teams", "finals", "lines", "hit", "status", "official", "line_count"}
        assert row["hit"] is None or row["status"] == "verified"
    for summary in archive["summaries"] + archive["older_summaries"]:
        assert set(summary) <= {"model", "kind", "wins", "losses", "pending", "void", "rate", "checked_at", "summary_only"}
        n = summary["wins"] + summary["losses"]
        assert summary["rate"] == (round(100 * summary["wins"] / n, 1) if n else None)
    assert any(row["model"] == "V50 Strong Teams" and row["kind"] == "Exact five"
               and row["day"] == "2026-12-10" and row["hit"] is True
               and "1-1 & 1-1" in row["lines"] and row["official"] is False
               for row in archive["rows"])
    assert not HIDDEN.search(re.sub(r'"(home|away|league)": "[^"]*"', "", text))
    for result in data["results"]:
        assert result["won"] is (result["final"] in [s for s, _ in result["top"]])
    for double in data["doubles"]:
        assert len(double["lines"]) == 10 and 0 < double["five"] < double["ten"] < 100


def test_page_files_carry_no_version_or_sales_wording():
    for name in ("index.html", "app.js", "app.css", "teams.js"):
        text = (REPO / "matchday_web" / name).read_text(encoding="utf-8")
        assert not re.search(r"\bV(?:8|9|[1-5]\d)\b|Studio|Unlock|free left|Upgrade", text), name


def test_one_failed_rebuild_keeps_the_last_good_scores(monkeypatch):
    good = {"games": [], "results": []}
    monkeypatch.setattr(matchday_site, "_STATE", {"payload": good, "built": 0.0, "busy": False})
    def broken():
        raise RuntimeError("feed offline")
    monkeypatch.setattr(matchday_site, "build", broken)
    matchday_site._refresh()
    assert matchday_site._STATE["payload"] is good and matchday_site._STATE["busy"] is False


def test_visitors_get_the_website_and_never_the_research_pages(monkeypatch):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    shown = []
    monkeypatch.delenv("ZICZAC_STUDIO", raising=False)
    monkeypatch.delenv("ZICZAC_ACCESS_PASSWORD", raising=False)
    monkeypatch.setattr(matchday_site, "payload", lambda: {"games": [], "marker": 1})
    monkeypatch.setattr(matchday_site, "_component", lambda: lambda **kw: shown.append(kw))
    app = AppTest.from_file(str(REPO / "app.py"), default_timeout=60)
    app.query_params["view"] = ["v43"]
    app.run()
    assert not app.exception
    assert shown and shown[0]["data"]["marker"] == 1
    assert not app.button and not app.selectbox and not app.radio and not app.metric


def test_password_still_protects_the_website(monkeypatch):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    shown = []
    monkeypatch.delenv("ZICZAC_STUDIO", raising=False)
    monkeypatch.setenv("ZICZAC_ACCESS_PASSWORD", "a-test-password")
    monkeypatch.setattr(matchday_site, "payload", lambda: {"games": []})
    monkeypatch.setattr(matchday_site, "_component", lambda: lambda **kw: shown.append(kw))
    app = AppTest.from_file(str(REPO / "app.py"), default_timeout=60).run()
    assert not app.exception and not shown


@pytest.mark.parametrize("path", sorted((REPO / "data" / "v47_pro_five").glob("*_sets/*.json")), ids=lambda p: f"{p.parent.name}-{p.stem}")
def test_saved_picks_of_every_version_are_unchanged(path):
    """Every locked pick still matches the fingerprint written when it was locked."""
    record = json.loads(path.read_text(encoding="utf-8"))
    if "record_sha256" not in record:
        pytest.skip("saved without a fingerprint")
    assert v.digest({k: x for k, x in record.items() if k != "record_sha256"}) == record["record_sha256"]


def test_win_rate_uses_only_locked_verified_predictions():
    entries = [
        {"locked": True, "won": True, "status": "verified"},
        {"locked": True, "won": False, "status": "verified"},
        {"locked": True, "won": None, "status": "pending"},
        {"locked": True, "won": None, "status": "void"},
        {"locked": False, "won": True, "status": "preview"},
    ]
    assert matchday_site._performance(entries, "won") == {
        "wins": 1, "losses": 1, "settled": 2, "pending": 1, "void": 1, "rate": 50.0}
    assert matchday_site._performance(entries[2:], "won")["rate"] is None


def test_all_highlights_and_rates_match_the_website_archive(tmp_path):
    data = matchday_site.build(_slate(tmp_path), NOW)
    assert {g["id"] for g in data["highlight_games"]} == {g["id"] for g in data["games"]}
    assert data["pick"] in data["picks"]
    assert all(m["settled"] == 0 and m["rate"] is None for m in data["performance"].values())


def test_all_completed_daily_picks_are_exposed():
    data = matchday_site.build()
    completed = [p for p in data["picks"] if isinstance(p["won"], bool)]
    assert data["results"] == list(reversed(completed))
    assert data["performance"]["single"] == matchday_site._performance(data["picks"], "won")
    assert data["performance"]["five"] == matchday_site._performance(data["doubles"], "won5")
    assert data["performance"]["ten"] == matchday_site._performance(data["doubles"], "won10")
    assert len({g["id"] for g in data["highlight_games"]}) == len(data["highlight_games"])


def test_outcome_highlights_are_only_verified_finished_matches():
    base = {"ko": "2026-12-10T12:00:00+00:00", "locked": True,
            "state": "done", "outcome_pick": "win"}
    games = [
        dict(base, id="1", final="2-0"),
        dict(base, id="2", final="0-2"),
        dict(base, id="3", final="1-1", outcome_pick="draw"),
        dict(base, id="4", final=None, state="live"),
        dict(base, id="5", final="void", state="void"),
        dict(base, id="6", final="2-0", locked=False),
        dict(base, id="1", final="2-0"),
    ]
    results = matchday_site._outcome_results(games)
    assert {row["id"]: row["outcome"] for row in results} == {
        "1": "win", "2": "loss", "3": "draw"}
    summary = matchday_site._outcome_summary(results)
    assert summary["total"] == 3 and summary["correct"] == 2
    assert summary["accuracy"] == 66.7
    assert summary["counts"] == {"win": 1, "draw": 1, "loss": 1}
    assert matchday_site._outcome_summary([])["accuracy"] is None
    assert matchday_site._outcome_pick([0.38, 0.40, 0.22]) == "draw"


def test_outcome_highlights_match_saved_archive():
    data = matchday_site.build()
    expected = matchday_site._outcome_results(data["highlight_games"])
    assert data["outcome_results"] == expected
    assert data["outcome_summary"] == matchday_site._outcome_summary(expected)
    assert matchday_site.REFRESH_SECONDS == 60


def test_latest_fixture_forecasts_are_write_once_and_cover_eligible_matches(tmp_path):
    import v50_match_coverage as coverage
    root = _slate(tmp_path)
    rows = v.candidate_rows(root, NOW)
    assert coverage.freeze(root, rows, NOW, lambda: NOW, v, big) == len(rows)
    paths = list((root / v.OUT_NAME / coverage.DIR).glob("*.json"))
    assert len(paths) == len(rows)
    original = _files(root)
    assert coverage.freeze(root, rows, NOW, lambda: NOW, v, big) == 0
    assert _files(root) == original
    data = matchday_site.build(root, NOW)
    assert {g["id"] for g in data["highlight_games"] if g.get("locked")} == {str(row["forecast"]["fixture_id"]) for row in rows}
    assert not data["outcome_results"] and data["outcome_summary"]["accuracy"] is None
