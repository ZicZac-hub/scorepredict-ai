"""Offline checks for the V68 collector, frozen decisions and reporting."""
from datetime import timedelta

import pytest

from test_v68_agents import Provider
from test_v68_select import later
from v67_world import put
from v68_world import DAY, MIDNIGHT, decided, finish, first_day, prices, ticking, world68  # noqa: F401
import v68_agents as A
import v68_collect as Q
import v68_config as C
import v68_results as R
import v68_select as S
import v68_site as W

MIN = timedelta(minutes=1)
AT = MIDNIGHT - 12*MIN
ENV = {"API_FOOTBALL_KEY": "test"}


@pytest.mark.parametrize("folder", ["v47_pro_five/odds", "v67/bookmakers/odds", "v68/bookmakers/odds"])
def test_recent_download_is_checked_to_the_end_of_the_write_window(tmp_path, folder):
    rows = world68(tmp_path, count=3, at=AT, priced=lambda r: [])
    for row, expires in zip(rows, (-1, 3, 4)):
        prices(tmp_path, row, AT - MIN, updated=MIDNIGHT - (360-expires)*MIN, folder=folder)
    p = Provider(rows, AT)
    got = Q.collect(tmp_path, AT, ENV, p)
    assert [params["fixture"] for _, params in p.asked] == [100, 101]
    assert got["sweeps"][f"{DAY} early"]["saved"] == 2


def test_sweep_limit_surfaces_even_with_room_for_pair_and_clears_after_success(tmp_path):
    rows = world68(tmp_path, count=2, at=AT, priced=lambda r: [])
    provider = Provider(rows, AT, used=4499, limit=7500)
    rec, _ = A.run_agent(A.Work(tmp_path, ticking(AT), ENV, provider), "data-collection")
    assert len(provider.asked) == 1
    assert "60%" in rec["evidence"]["why_not"] and "60%" in str(rec["missing"])
    assert not rec["evidence"]["sweeps"][f"{DAY} early"]["done"]
    after = Q.collect(tmp_path, AT + MIN, ENV, Provider(rows, AT+MIN))
    assert after["sent"] == 1 and after["sweeps"][f"{DAY} early"]["done"]
    assert not after["sweeps"][f"{DAY} early"]["why_not"]


def test_failed_request_counts_and_is_retried_within_the_allowance(tmp_path):
    rows = world68(tmp_path, count=2, at=AT, priced=lambda r: [])
    got = Q.collect(tmp_path, AT, ENV, Provider(rows, AT, fail=("/odds",)))
    sweep = got["sweeps"][f"{DAY} early"]
    assert sweep["requests"] == got["sent"] and not sweep["done"]
    recovered = Q.collect(tmp_path, AT + MIN, ENV, Provider(rows, AT+MIN))
    assert recovered["sweeps"][f"{DAY} early"]["saved"] == 2


def test_near_stage_refresh_checks_the_provider_clock(tmp_path):
    rows, rec = decided(tmp_path)
    target = C.utc(rec["first_kickoff"]) - 60*MIN
    for f in rec["fixtures"]:
        prices(tmp_path, f, target-7*MIN, updated=target-359*MIN)
    assert len([f for f, why in Q.needs(tmp_path, target-6*MIN) if why == "prices"]) == 2


def test_changed_team_cannot_become_a_later_forecast(tmp_path):
    rows, rec = decided(tmp_path)
    row = next(f for f in rows if f["fixture_id"] == rec["fixtures"][0]["fixture_id"])
    row["home_team_id"] = "24"
    at = later(tmp_path, rows, rec, 60)
    assert S.stage(tmp_path, DAY, "T-60", ticking(at), C.settings(tmp_path), last=True) == "no forecast"
    assert "changed" in str(C.read(S.stage_path(tmp_path, DAY, "T-60"))["why"])
    assert S.decision(tmp_path, DAY) == rec


def test_register_uses_the_locked_weights_and_slate(tmp_path):
    rows, rec = decided(tmp_path)
    at = MIDNIGHT + 14*60*MIN
    finish(tmp_path, rows, {r["fixture_id"]: (1, 1) for r in rows}, at)
    found, settings = R.Scores(tmp_path, at + MIN), C.settings(tmp_path)
    original = R.register(tmp_path, found, settings)
    assert original[0]
    other = {**settings, "weights": {"V65": 0., "V66": 1., "V67": 0.}}
    assert R.register(tmp_path, found, other) == original
    path = C.path_of(tmp_path, "slates", DAY)
    put(path, C.seal({"day": DAY, "matches": C.read(path)["matches"][:1]}))
    assert not R.register(tmp_path, found, settings)[0]


def test_page_uses_actual_lock_and_ignores_foreign_or_damaged_history(tmp_path):
    _, rec = decided(tmp_path)
    at = MIDNIGHT + 4*MIN
    put(C.path_of(tmp_path, "outlook", DAY), {"worked_out": 0, "refused": {"old": 8}})
    put(R.result_path(tmp_path, DAY, C.MAIN), {"state": "won", "forecast": "other"})
    got = W.one_day(tmp_path, DAY, at, C.settings(tmp_path), {}, None)
    assert got["seen"]["worked_out"] == rec["selection"]["worked_out"]
    assert got["refused"] == rec["selection"]["refused"] and got["candidates"]
    assert W.record(tmp_path, {})["history"][0]["state"] == "pending"
    put(C.path_of(tmp_path, "decisions", DAY), {**rec, "lines": [["4-4","4-4"]]*5})
    assert not W.record(tmp_path, {})["history"]


def test_waiting_services_are_identifiable_before_first_request(tmp_path):
    world68(tmp_path)
    put(A.report_path(tmp_path, "claude-research"),
        {"status": "successful", "finished": AT.isoformat(), "summary": "Claude: waiting for a pair",
         "evidence": {"services": {"claude": {"state": "waiting for a pair"}}}})
    page = W.system(tmp_path, AT, C.settings(tmp_path))
    assert next(x for x in page["ai"] if x["name"] == "Claude")["state"] == "waiting for a pair"


def test_no_pair_keeps_the_exact_refusal_counts_after_the_next_preview(tmp_path):
    world68(tmp_path, count=4, at=AT, priced=lambda r: [])
    s = C.settings(tmp_path)
    S.decide(tmp_path, DAY, "midnight", ticking(MIDNIGHT), s)
    outcome = C.read(S.waiting(tmp_path, DAY))
    assert outcome["refused"] == {"V67: prices: missing": 4}
    assert W.one_day(tmp_path, DAY, MIDNIGHT + MIN, s, {}, None)["refused"] == outcome["refused"]
    assert not S.decision(tmp_path, DAY)


def test_a_stage_that_finishes_late_cannot_be_graded(tmp_path):
    rows, rec = decided(tmp_path)
    at = later(tmp_path, rows, rec, 60, late=8)
    assert S.stage(tmp_path, DAY, "T-60", ticking(at, 90), C.settings(tmp_path)) == "missed"
    assert C.read(S.stage_path(tmp_path, DAY, "T-60"))["status"] == "missed"
    assert len(R.forecasts(tmp_path)) == 1


def test_today_changes_at_sydney_midnight_on_an_open_page(tmp_path):
    world68(tmp_path)
    assert W.payload(tmp_path, MIDNIGHT - MIN, DAY)["today"] != DAY
    assert W.payload(tmp_path, MIDNIGHT + MIN, DAY)["today"] == DAY


def test_two_elevens_must_be_distinct_and_known_in_time(tmp_path):
    fixture = world68(tmp_path)[0]
    for stamp, away in ((AT-MIN, list(range(1, 12))), (AT+MIN, list(range(21, 32)))):
        Q.keep_part(tmp_path, "lineups", fixture, {"teams": {"home": {"ids": list(range(1, 12))},
                                                           "away": {"ids": away}}}, stamp)
    assert not Q.both_elevens(tmp_path, fixture, AT)
    assert Q.both_elevens(tmp_path, fixture, AT+MIN)


def test_missing_strategy_file_cannot_be_counted_as_a_loss(tmp_path):
    rows, rec = decided(tmp_path)
    at = MIDNIGHT + 14*60*MIN
    finish(tmp_path, rows, {f["fixture_id"]: tuple(map(int, t.split("-"))) for f, t in zip(rec["fixtures"], rec["lines"][0])}, at)
    found, settings = R.Scores(tmp_path, at+MIN), C.settings(tmp_path)
    R.settle(tmp_path, at+MIN, found)
    path = C.path_of(tmp_path, "comparisons", DAY, "lines")
    broken = C.read(path)
    broken["strategies"]["A"]["lines"] = []
    put(path, broken)
    board = R.board(tmp_path, at+MIN, settings, found)
    assert board["main"]["won"] == 1 and board["strategies"] == {}


def test_a_disabled_ai_service_cannot_look_ready_without_a_pair(tmp_path):
    world68(tmp_path)
    env = {"V68_AI": "off", "ANTHROPIC_API_KEY": "test"}
    rec, _ = A.run_agent(A.Work(tmp_path, ticking(AT), env), "claude-research")
    assert rec["evidence"]["services"]["claude"]["state"] == "switched off"
    assert not rec["requests"]


def test_the_date_strip_drops_yesterdays_provisional_after_a_refused_lock(tmp_path):
    world68(tmp_path)
    put(C.path_of(tmp_path, "outlook", DAY), {"forecast": {"lines": [["1-0","1-0"]]}})
    put(S.waiting(tmp_path, DAY), {"route": "midnight", "worked_out": 0})
    assert next(x for x in W.days(tmp_path, MIDNIGHT+MIN, DAY) if x["day"] == DAY)["state"] == "researching"


def test_a_resealed_foreign_stage_does_not_appear_in_accuracy(tmp_path):
    from v68_world import reseal
    rows, rec = decided(tmp_path)
    at = later(tmp_path, rows, rec, 60)
    s = C.settings(tmp_path)
    assert S.stage(tmp_path, DAY, "T-60", ticking(at), s) == "forecast"
    path = S.stage_path(tmp_path, DAY, "T-60")
    other = reseal(C.read(path), decision="wrong")
    put(path, other)
    put(R.result_path(tmp_path, DAY, "T-60"), {"state":"won", "forecast":other["sha256"]})
    board = R.board(tmp_path, at, s, R.Scores(tmp_path, at))
    assert board["tracks"]["T-60"]["settled"] == 0
    assert board["tracks"]["T-60"]["states"] == {"invalid": 1}


def test_board_rejects_a_changed_lock_even_if_the_grade_still_refers_to_its_old_digest(tmp_path):
    rows, rec = decided(tmp_path)
    at = MIDNIGHT + 14*60*MIN
    finish(tmp_path, rows, {f["fixture_id"]: tuple(map(int, t.split("-"))) for f, t in zip(rec["fixtures"], rec["lines"][0])}, at)
    found, settings = R.Scores(tmp_path, at+MIN), C.settings(tmp_path)
    R.settle(tmp_path, at+MIN, found)
    put(C.path_of(tmp_path, "decisions", DAY), {**rec, "lines": [["4-4","4-4"]]*5})
    board = R.board(tmp_path, at+MIN, settings, found)
    assert board["main"]["settled"] == 0 and board["main"]["states"] == {"invalid": 1}


def test_bad_line_coverage_is_not_reported_as_an_expired_price(tmp_path, monkeypatch):
    rows, rec = decided(tmp_path)
    at = later(tmp_path, rows, rec, 60)
    monkeypatch.setattr(C, "LEAST", 1.0)
    assert S.stage(tmp_path, DAY, "T-60", ticking(at), C.settings(tmp_path), last=True) == "no forecast"
    assert "five" in str(C.read(S.stage_path(tmp_path, DAY, "T-60"))["why"])


def test_conflict_after_a_win_removes_it_until_the_finals_agree(tmp_path):
    from test_v68_results import LATER, grade, play
    rows, rec = decided(tmp_path)
    play(tmp_path, rows, rec, rec["lines"][0])
    assert grade(tmp_path)["state"] == "won"
    assert R.reviews(tmp_path, LATER+MIN, R.Scores(tmp_path, LATER+MIN)) == [DAY]
    f = rec["fixtures"][0]
    path = tmp_path/"v47_pro_five/results"/f"{f['fixture_id']}.json"
    at = LATER + 2*MIN
    saved = {**f, "provider": "API-Football", "score_basis": "regulation", "status": "FT",
             "verified_at_utc": at.isoformat(), "home_goals": 8, "away_goals": 8}
    put(path, saved)
    found = R.Scores(tmp_path, at)
    assert R.grade(rec, found)["state"] == "disputed"
    assert R.settle(tmp_path, at, found) == [[DAY, C.MAIN, "disputed"]]
    assert R.board(tmp_path, at, C.settings(tmp_path), found)["main"]["settled"] == 0
    assert W.one_day(tmp_path, DAY, at, C.settings(tmp_path), {}, found)["review"] is None
    assert grade(tmp_path)["corrections"][0]["state"] == "won"
    home, away = map(int, rec["lines"][0][0].split("-"))
    put(path, {**saved, "home_goals": home, "away_goals": away, "verified_at_utc": (at+MIN).isoformat()})
    found = R.Scores(tmp_path, at+MIN)
    assert R.settle(tmp_path, at+MIN, found) == [[DAY, C.MAIN, "won"]]
    assert [g["state"] for g in grade(tmp_path)["corrections"]] == ["won", "disputed"]
    assert R.board(tmp_path, at+MIN, C.settings(tmp_path), found)["main"]["won"] == 1
    assert S.decision(tmp_path, DAY) == rec


def test_a_matching_forecast_id_cannot_validate_an_inconsistent_grade(tmp_path):
    import v68_notify as notify
    from test_v68_results import LATER, grade, play
    rows, rec = decided(tmp_path)
    play(tmp_path, rows, rec, ["9-9", "9-9"])
    good = grade(tmp_path)
    at, settings = LATER+MIN, C.settings(tmp_path)
    found = R.Scores(tmp_path, at)
    assert good["state"] == "lost"
    for change in ({"state": "won", "line": 1}, {"track": "T-25"}, {"day": "2000-01-01"},
                   {"matches": good["matches"][::-1]}, {"alternative_five_won": True},
                   {"scores": rec["lines"][0]}, {"scores": [None, None]}, {"at": rec["issued"]}):
        put(R.result_path(tmp_path, DAY, C.MAIN), {**good, **change})
        board = R.board(tmp_path, at, settings, found)
        assert board["main"]["settled"] == 0 and board["main"]["states"] == {"invalid": 1}, change
        assert W.day_state(tmp_path, DAY, at)[0] == "invalid"
        assert W.record(tmp_path, {})["history"][0]["state"] == "invalid"
        assert R.reviews(tmp_path, at, found) == []
        assert not any("-result-" in key for key, _, _ in notify.events(tmp_path, at))
    put(R.result_path(tmp_path, DAY, C.MAIN), good)
    assert R.board(tmp_path, at, settings, found)["main"]["lost"] == 1


def test_an_unlinked_stage_cannot_be_settled_or_reviewed(tmp_path):
    from test_v68_results import LATER, play
    from v68_world import reseal
    rows, rec = decided(tmp_path)
    at = later(tmp_path, rows, rec, 60)
    assert S.stage(tmp_path, DAY, "T-60", ticking(at), C.settings(tmp_path)) == "forecast"
    path = S.stage_path(tmp_path, DAY, "T-60")
    put(path, reseal(C.read(path), decision="wrong"))
    assert play(tmp_path, rows, rec, rec["lines"][0]) == [[DAY, C.MAIN, "won"]]
    assert not R.result_path(tmp_path, DAY, "T-60").exists()
    R.reviews(tmp_path, LATER+MIN, R.Scores(tmp_path, LATER+MIN))
    assert C.read(C.path_of(tmp_path, "reviews", DAY))["later_moments"] == {}


def test_first_grade_is_never_timestamped_before_the_lock(tmp_path):
    import v68_worker as worker
    world68(tmp_path)
    worker.run(tmp_path, ticking(MIDNIGHT), {}, only=["pair-selection", "result-settlement"])
    rec = S.decision(tmp_path, DAY)
    g = C.read(R.result_path(tmp_path, DAY, C.MAIN))
    assert g["state"] == "pending" and C.utc(g["at"]) >= C.utc(rec["issued"])
    assert W.day_state(tmp_path, DAY, MIDNIGHT + MIN)[0] == "locked"


def test_preview_expires_between_refreshes_even_on_a_cached_page(tmp_path):
    world68(tmp_path)
    at = MIDNIGHT - timedelta(seconds=50)
    S.outlooks(tmp_path, [DAY], ticking(at), C.settings(tmp_path))
    path = C.path_of(tmp_path, "outlook", DAY)
    saved = C.read(path)
    saved["forecast"]["matches"][0]["expires"] = (at + timedelta(seconds=20)).isoformat()
    put(path, saved)
    before = W.payload(tmp_path, at, DAY)
    assert before["day"]["state"] == "provisional" and before["day"]["double"]
    expired = at + timedelta(seconds=21)
    after = W.payload(tmp_path, expired, DAY)
    assert after["day"]["state"] == "researching" and "double" not in after["day"]
    assert "expired" in after["day"]["seen"]["why"]
    assert next(d for d in after["days"] if d["day"] == DAY)["state"] == "researching"
    assert not next(d for d in after["ahead"] if d["day"] == DAY)["matches"]
    assert not A.Work(tmp_path, ticking(expired), {}).current()
    assert C.read(path) == saved


def test_risk_summary_counts_uncovered_outcomes_but_not_a_four_line_risk(tmp_path):
    from types import SimpleNamespace
    _, rec = decided(tmp_path)
    rec["lines"] = [["1-0", "1-0"], ["1-0", "0-1"], ["1-0", "1-1"], ["1-0", "2-1"], ["1-1", "0-0"]]
    rec["weaknesses"] = [
        {"match": "A", "kind": "one score on four or more lines", "text": "1-0 stands on 4 of 5 lines", "ends_all": .84},
        {"match": "A", "kind": "away not covered", "text": "no line has an away win", "ends_all": .32}]
    w = SimpleNamespace(current=lambda: [(DAY, rec, True)])
    assert A.JOBS["match-a-risk"](w)["evidence"]["largest_shared_risk"][DAY] == .32
    answers = W.explained(rec, {}, True, None, {}, C.settings(tmp_path))
    summary = next(x["a"] for x in answers if x["q"] == "What would break every line?")
    assert "away win" in str(summary) and "4 of 5" not in str(summary)
