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
from test_v50 import slate, write_finals

REPO = Path(__file__).parents[1]
HIDDEN = re.compile(r"\bv\d{1,2}\b|version|model|challenger|bookmaker|sha256|unlock|free left|premium", re.I)


@pytest.fixture(autouse=True)
def _fresh(monkeypatch, request):
    big._SMOOTH.clear()
    # These tests cover the website before V51 took over (the days before 12 Dec 2026);
    # tests marked v51_site run with V51 in charge of every day.
    import v51_full_evidence as F
    monkeypatch.setattr(F, "WEBSITE_FROM_DAY", "0000" if "v51_site" in request.keywords else "9999-12-31")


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
    # One exception (owner, 18 Dec 2026): the pick details panel names the engine in use and the
    # one waiting. Only those two fields may, and only with these names.
    shown = {k: x for k, x in data.items() if k not in ("prediction_archive", "service")}
    details = [data["service"]] + [d["standing"] for d in data["doubles"] if d.get("standing")]
    assert {x["engine"] for x in details} <= {"V52", "V52.5", "V54"}
    assert {x.get("waiting_engine") for x in details} <= {None, "V52.5"}
    assert not re.search(r"sha256|unlock|premium|challenger", json.dumps(details), re.I)
    shown["doubles"] = [{k: x for k, x in d.items() if k != "standing"} for d in data["doubles"]]
    # The agents page (owner, 20 Dec 2026) says "model" and "bookmaker"; it still names no version.
    agents = json.dumps(shown.pop("agents"), allow_nan=False)
    assert not re.search(r"\bv\d{1,2}|sha256|unlock|premium|challenger", agents, re.I)
    text = json.dumps(shown, allow_nan=False)
    archive = data["prediction_archive"]
    json.dumps(archive, allow_nan=False)
    assert set(archive) == {"rows", "summaries", "older_summaries", "checked_at", "exact_five", "registry"}
    keys = {"model", "kind", "day", "teams", "finals", "lines", "hit", "status", "official", "line_count",
            "role", "role_text", "original_official"}
    for row in archive["rows"]:
        if row.get("recheck"):
            # Re-run after the match: labelled, never official, never a verified locked result.
            assert set(row) == keys | {"recheck", "note"}
            assert row["status"] == "rechecked" and row["official"] is False
            assert row["model"].startswith("Newest model re-check")
            continue
        assert set(row) == keys
        assert row["hit"] is None or row["status"] == "verified"
    for summary in archive["summaries"] + archive["older_summaries"]:
        assert set(summary) <= {"model", "kind", "wins", "losses", "pending", "void", "rate", "checked_at",
                                "summary_only", "recheck"}
        if summary.get("recheck"):
            assert summary["model"].startswith("Newest model re-check")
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
        if not double["lines"]:    # missed lock, no eligible pair or locking: a note, never lines
            assert double["status"] in matchday_site.STATE_NOTES and double["five"] is None
            continue
        assert len(double["lines"]) == 10 and 0 < double["five"] < double["ten"] < 100


def test_page_files_carry_no_version_or_sales_wording():
    for name in ("index.html", "app.js", "app.css", "teams.js", "motion.js", "ball.js"):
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


@pytest.mark.v51_site
def test_v51_runs_every_score_on_the_site_and_locks_before_kickoff(tmp_path):
    """From WEBSITE_FROM_DAY the games, the one-game pick and the double are V51's:
    previews until 60 minutes before kickoff, then write-once records that never change."""
    import v51_full_evidence as F
    import v51_sources as S
    ko = NOW + timedelta(hours=3)
    slate(tmp_path, {801: (1.6, 0.9, ko, "PL"), 802: (1.1, 1.2, ko + timedelta(hours=1), "EL"),
                     803: (1.4, 1.1, ko + timedelta(hours=2), "PD"), 804: (0.7, 1.4, ko, "PPL")})
    weights = F.load_weights(tmp_path)
    rep = F.board(tmp_path, NOW, lambda: NOW, weights, 60)
    assert rep["previews"] == 4 and rep["locked_now"] == 0 and rep["preview_written"]
    data = matchday_site.build(tmp_path, NOW)
    assert {g["id"] for g in data["games"]} == {"801", "802", "803", "804"}
    assert not any(g.get("locked") for g in data["games"])
    preview = S._read(S.base(tmp_path) / F.PREVIEW_FILE)
    top = {g["fixture_id"]: g["top"][0][0] for g in preview["games"]}
    assert {g["id"]: g["top"][0][0] for g in data["games"]} == top
    # 55 minutes before the first kickoff: those games lock, once.
    later = ko - timedelta(minutes=55)
    rep = F.board(tmp_path, later, lambda: later, weights, 60)
    assert rep["locked_now"] == 2
    files = _files(tmp_path / v.OUT_NAME / F.GAME_DIR)
    assert F.board(tmp_path, later, lambda: later, weights, 60)["locked_now"] == 0
    assert _files(tmp_path / v.OUT_NAME / F.GAME_DIR) == files
    data = matchday_site.build(tmp_path, later)
    locked = {g["id"] for g in data["games"] if g.get("locked")}
    assert locked == {"801", "804"}
    # The verified score grades the locked V51 prediction, not a preview.
    rec = S._read(next((tmp_path / v.OUT_NAME / F.GAME_DIR).glob("*/801.json")))
    write_finals(tmp_path, [(rec["fixture"], rec["v51_prediction"]["top_scores"][0]["score"])])
    done = matchday_site.build(tmp_path, NOW + timedelta(hours=6))
    game = next(g for g in done["highlight_games"] if g["id"] == "801")
    assert game["locked"] and game["final"] == rec["v51_prediction"]["top_scores"][0]["score"] and game["won"] is True
    assert done["performance"]["exact"]["wins"] == 1
    assert not HIDDEN.search(json.dumps({k: done[k] for k in ("games", "pick", "doubles")}))


@pytest.mark.v51_site
def test_v51_one_game_pick_locks_with_its_game_and_never_changes(tmp_path, monkeypatch):
    import v51_full_evidence as F
    import v51_sources as S
    ko = NOW + timedelta(hours=3)
    slate(tmp_path, {811: (1.6, 0.9, ko, "PL"), 812: (1.1, 1.2, ko + timedelta(hours=1), "EL"),
                     813: (1.4, 1.1, ko + timedelta(hours=2), "PD")})
    real = F.leg_model
    monkeypatch.setattr(F, "leg_model", lambda *a, **k: {**real(*a, **k), "core_evidence": True})
    weights = F.load_weights(tmp_path)
    rep = F.board(tmp_path, NOW, lambda: NOW, weights, 60)
    day = v.sydney_day(ko)
    assert rep["single"][day] == "preview"
    chosen = S._read(S.base(tmp_path) / F.PREVIEW_FILE)["single"][day]
    data = matchday_site.build(tmp_path, NOW)
    assert data["pick"]["id"] == chosen["fixture_id"] and data["pick"]["locked"] is False
    # Step through the day: the pick locks once, when its own game locks.
    when = NOW
    while when < ko + timedelta(hours=2):
        when += timedelta(minutes=10)
        F.board(tmp_path, when, lambda: when, weights, 60)
    path = tmp_path / v.OUT_NAME / F.SINGLE_DIR / f"{day}.json"
    rec = S._read(path)
    game = S._read(tmp_path / v.OUT_NAME / F.GAME_DIR / day / f"{rec['fixture']['fixture_id']}.json")
    assert rec["game_record_sha256"] == game["record_sha256"]
    assert v.utc(rec["predicted_at_utc"]) < v.utc(rec["fixture"]["kickoff_utc"])
    assert [x["score"] for x in rec["seven"]["lines"]] == [x["score"] for x in game["v51_prediction"]["top_scores"]]
    before = path.read_bytes()
    F.board(tmp_path, when, lambda: when, weights, 60)
    assert path.read_bytes() == before


@pytest.mark.v51_site
def test_v51_double_states_and_previews_expire_at_their_lock(tmp_path):
    import v51_full_evidence as F
    import v51_sources as S
    ko = NOW + timedelta(hours=3)
    lock = ko - timedelta(minutes=60)
    legs = [{"fixture_id": "1", "home_team": "A", "away_team": "B", "kickoff_utc": ko.isoformat(), "competition": "PL",
             "league_id": 39},
            {"fixture_id": "2", "home_team": "C", "away_team": "D", "kickoff_utc": ko.isoformat(), "competition": "PL",
             "league_id": 39}]
    line = {"score1": "1-1", "score2": "1-1", "first_probability": 0.1, "second_probability": 0.1,
            "joint_probability": 0.01}
    day = v.sydney_day(ko)
    other = v.sydney_day(ko + timedelta(days=1))
    S._write(S.base(tmp_path) / "status.json", {"scan": {"grace_minutes": 10, "checked_at_utc": NOW.isoformat(), "days": {
        day: {"status": "preview", "locks_at_utc": lock.isoformat(),
              "preview": {"fixtures": legs, "five": {"lines": [line] * 5}, "ten_extra_lines": [line] * 5}},
        other: {"status": "no_eligible_pair_yet"}}}})
    base = tmp_path / v.OUT_NAME

    def at(t):
        return matchday_site._v51_doubles(tmp_path, base, F, t, {}, v, big)
    assert at(lock - timedelta(minutes=1))[day]["status"] == "preview"
    assert at(lock - timedelta(minutes=1))[day]["locks_at"] == lock.isoformat()
    assert at(lock)[day]["status"] == "locking" and at(lock)[day]["lines"] == []
    assert at(lock + timedelta(minutes=11))[day]["status"] == "missed_lock"
    assert at(NOW)[other]["status"] == "no_eligible_pair_yet" and at(NOW)[other]["note"]
    # A recorded outcome is shown as such.
    F._write_outcome(base, "big", day, {"status": "missed_lock", "decision_cutoff_utc": lock.isoformat()}, NOW)
    assert at(NOW)[day]["status"] == "missed_lock"


def test_every_agent_with_a_heartbeat_has_a_status():
    """An agent without a five-line task (the news search) must not take the agents page down."""
    import zz_agents
    now = datetime(2026, 12, 25, tzinfo=timezone.utc)
    for agent in {a for a, *_ in zz_agents.SCHEDULE}:
        state = {"agents": {agent: {"last_heartbeat": now.isoformat(), "last_success": now.isoformat()}}}
        assert zz_agents.status_of(agent, state, {}, now) in ("completed", "idle")
