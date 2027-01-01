"""RapidAPI as the last option: only after everybody else, only what really fits the match, inside the free plan, and no hand on any pick."""
from datetime import timedelta
import shutil

import pytest

import rapidapi_client as R
import v68_check as K
import v68_config as C
import v68_helper as H
import v68_last as Z
import v68_select as S
import v68_worker as W
from test_v68_check import item, named
from v68_world import DAY, LOCK, REPO, decided, first_day  # noqa: F401

ENV = {"RAPIDAPI_KEY": "0123456789mshSECRET"}
KEEPERS = ("Pavel Horak", "Nuno Seixas")


@pytest.fixture(autouse=True)
def made_up_names(monkeypatch):
    """"Home 2" and "Home 4" look alike to the real name check, which rightly refuses both. Its own test below uses real names."""
    import v51_sources
    monkeypatch.setattr(v51_sources, "club_similarity", lambda a, b: float(a == b))


class Api:
    """Answers in the form seen live on 1 January 2027."""

    def __init__(self, fixtures, left=85, **change):
        self.fixtures, self.left, self.change, self.seen = fixtures, left, change, []

    def athletes(self, team, keeper):
        return [{"Athlete": {"ID": int(team)*100 + n, "Name": keeper if n == 1 else f"Player {team} {n}", "Club": self.change.get("club", int(team)), "NationalTeamID": 5000, "PositionId": 1 if n == 1 else 3}, "Stats": []} for n in range(1, self.change.get("men", 11) + 1)]

    def __call__(self, url, headers, params):
        self.seen.append((url.split(".com")[1], dict(params)))
        self.left -= 1
        where, head = self.seen[-1][0], {"x-ratelimit-requests-limit": "100", "x-ratelimit-requests-remaining": str(self.left), "x-ratelimit-requests-reset": str(31*86400)}
        if self.change.get("status"):
            return self.change["status"], head, {"message": "x"}
        if where.endswith("matches-by-date"):
            rows = [f for f in self.fixtures if Z.their_day(f).replace("-", "") == params["date"]]
            return 200, head, {"status": "success", "response": {"matches": [{"id": 900 + n, "leagueId": 7, "home": {"id": 10*n + 1, "name": f["home_team"]}, "away": {"id": 10*n + 2, "name": f["away_team"]}, "time": (C.utc(f["kickoff_utc"]) + self.change.get("shift", timedelta(0))).isoformat()} for n, f in enumerate(self.fixtures) if f in rows]}}
        n = int(params["eventid"]) - 900
        if where.endswith("all-stats"):
            return 200, head, {"response": {"stats": [{"competitorId": 10*n + s, "name": name, "value": value} for s in (1, 2) for name, value in (("Expected Goals", "1.06"), ("Big Chances Created", "3"), ("Possession", "52%"), ("Crosses Completed", "7/25 (28%)")) if not (self.change.get("no_xg") and s == 2)]}}
        side = 1 if "hometeam" in where else 2
        team = 10*n + side
        written = self.change.get("written", (C.utc(self.fixtures[n]["kickoff_utc"]) - timedelta(hours=20)).isoformat())
        return 200, head, {"response": {"lineup": [{"LineupInsightType": "a", "PlayerMetricsData": {"Rows": self.athletes(team, KEEPERS[side - 1])}}, {"KeyMetricsData": [{"Primary": {"LastUpdateTime": written}}]}]}}


def ready(root, env=ENV):
    """A locked day whose cards are made, 3 hours before the first kickoff. (fixtures of V68's pair, now)."""
    _, rec = decided(root)
    (root/"rapidapi").mkdir()
    shutil.copy(REPO/"data/rapidapi/catalogue.json", root/"rapidapi")
    now = min(C.utc(f["kickoff_utc"]) for f in rec["fixtures"]) - timedelta(hours=3)
    K.refresh(root, DAY, now)
    return rec["fixtures"], now


def go(root, api, now, env=ENV, lock=LOCK):
    return Z.step(root, lambda: now, env, [DAY], lambda d: lock, True, api)


def card(root, f, now):
    return K.build(root, DAY, [(f, ["V68"])], now)[0]


def test_it_fills_the_goalkeepers_that_nobody_else_had_and_calls_them_expected(tmp_path):
    pair, now = ready(tmp_path)
    api = Api(pair)
    got = go(tmp_path, api, now)
    f = pair[0]
    x = item(card(tmp_path, f, now), "goalkeepers")
    assert got["state"] == "ready" and x["state"] == "present" and x["source"] == "RapidAPI" and x["words"] == "expected: Pavel Horak (home), Nuno Seixas (away)"
    assert item(card(tmp_path, f, now), "line-ups")["state"] == "missing"            # an expected eleven is never an announced one
    rec = Z.known(tmp_path, f["fixture_id"], now)["line_ups"]
    assert rec["expected"] and not rec["announced"] and len(rec["home"]["players"]) == 11 and rec["weight_in_the_forecast"] == 0 and C.intact(rec)
    assert Z.known(tmp_path, f["fixture_id"], now - timedelta(hours=1))["line_ups"] is None      # nobody sees it before it came


def test_it_waits_for_claude_and_is_not_asked_when_he_or_goal_api_has_it(tmp_path, monkeypatch):
    pair, now = ready(tmp_path)
    both = {**ENV, "ANTHROPIC_API_KEY": "k"}
    api = Api(pair)
    assert go(tmp_path, api, now, both, lock=now)["sent"] == 0                       # his turn is not over
    monkeypatch.setattr(Z, "_others_have_it", lambda *a: True)
    assert go(tmp_path, api, now, both)["sent"] == 0
    monkeypatch.undo()
    monkeypatch.setattr(C, "FIRST_DAY", DAY)
    for f in pair:
        c = C.read(K.path(tmp_path, DAY, f["fixture_id"]))
        for x in c["items"]:
            if x["item"] == "goalkeepers":
                x.update(state="present", words="expected: A (home), B (away)", source="one.example")
        C.write(K.path(tmp_path, DAY, f["fixture_id"]), c)
    assert go(tmp_path, api, now)["sent"] == 0 and not api.seen


def test_somebody_elses_fact_stays_and_a_man_who_is_out_is_a_conflict():
    def items(**x):
        return {"goalkeepers": K._item("goalkeepers", "missing", "not known"), "injuries": K._item("injuries", "missing", "not known"), "suspensions": K._item("suspensions", "missing", "not known"), **x}
    rec, c = {"home": {"goalkeeper": "Pavel Horak"}, "away": {"goalkeeper": "Nuno Seixas"}, "received": "2027-01-01T00:00:00+00:00"}, {"expected_line_ups": []}
    some = items(goalkeepers=K._item("goalkeepers", "present", "expected: X", "one.example"))
    assert Z.on_card(some, c, rec, K._item) == c and some["goalkeepers"]["source"] == "one.example"
    some = items(injuries=K._item("injuries", "present", "A. Back (away, out), P. Horak (home, out)", "API-Football"))
    Z.on_card(some, c, rec, K._item)
    assert some["goalkeepers"]["state"] == "conflict" and "Pavel Horak: also listed as out" in some["goalkeepers"]["words"]
    half = items(goalkeepers=K._item("goalkeepers", "missing", "expected: X (home). The other one is not known", "one.example"))
    assert Z.on_card(half, c, {**rec, "away": None}, K._item) == c


@pytest.mark.parametrize("change,why", [({"men": 10}, "not eleven"), ({"club": 999999}, "another team"), ({"written": "2026-11-01T00:00:00+00:00"}, "old line-up"), ({"shift": timedelta(hours=2)}, "not in its list")])
def test_an_answer_that_does_not_fit_is_refused_and_not_asked_again(tmp_path, change, why):
    pair, now = ready(tmp_path)
    api = Api(pair, **change)
    assert all(why in w for w in go(tmp_path, api, now)["words"])
    assert all(Z.known(tmp_path, f["fixture_id"])["line_ups"] is None for f in pair) and item(card(tmp_path, pair[0], now), "goalkeepers")["state"] == "missing"
    n = len(api.seen)
    go(tmp_path, api, now + timedelta(minutes=30))
    assert len(api.seen) == n


def test_real_names_are_matched_and_two_alike_matches_are_not(monkeypatch):
    """The names as both providers wrote them on 1 January 2027."""
    monkeypatch.undo()
    from v51_sources import goal_match
    row = lambda i, h, a: {"id": i, "home": {"id": 1, "name": h}, "away": {"id": 2, "name": a}, "leagueId": 560, "time": "2027-01-02T18:00:00+05:00"}      # noqa: E731
    rows = Z.compact({"response": {"matches": [row(1, "MB Rouisset", "MC Oran"), row(2, "Us Biskra", "Olympique Akbou"), {"id": None}, "x"]}})
    ours = {"home_team": "US Biskra", "away_team": "Olympique Akbou", "kickoff_utc": "2027-01-02T13:00:00+00:00"}
    assert len(rows) == 2 and goal_match(rows, ours)["id"] == "2"
    assert goal_match(rows, {**ours, "kickoff_utc": "2027-01-02T14:00:00+00:00"}) is None
    assert goal_match(rows, {**ours, "home_team": ours["away_team"], "away_team": ours["home_team"]}) is None
    assert goal_match([*rows, {**rows[1], "id": "3"}], ours) is None


def test_the_providers_day_begins_five_hours_before_utc():
    assert Z.their_day({"kickoff_utc": "2027-01-01T20:00:00+00:00"}) == "2027-01-02" and Z.their_day({"kickoff_utc": "2027-01-01T18:59:00+00:00"}) == "2027-01-01"


def test_the_month_is_shared_out_and_the_free_plan_never_runs_out(tmp_path):
    (tmp_path/"rapidapi").mkdir()
    shutil.copy(REPO/"data/rapidapi/catalogue.json", tmp_path/"rapidapi")
    api, start, most = Api([], left=100), C.utc("2027-01-01T00:30:00+00:00"), 0
    for hour in range(0, 31*24 - 2):
        now = start + timedelta(hours=hour)
        c = R.Rapid(tmp_path, now, ENV, lambda u, h, p, at=now: (200, {"x-ratelimit-requests-limit": "100", "x-ratelimit-requests-remaining": str(api.left), "x-ratelimit-requests-reset": str(int((start + timedelta(days=31) - at).total_seconds()))}, setattr(api, "left", api.left - 1) or {}), tmp_path/"u.json")
        while Z.today_left(c, now) > 0:
            try:
                c.get(Z.API, "/a")
            except R.Closed:
                break
        most = max(most, max(c.usage["hosts"][Z.API]["sent"].values()))
    assert api.left >= 9 and most <= 7                 # the free requests are shared, and a tenth is never touched


def test_other_pairs_leave_what_the_official_pair_may_still_need(tmp_path):
    pair, now = ready(tmp_path)
    other = next(S.fixture(f) for f in S.S67.open_matches(tmp_path, LOCK, DAY) if str(f["id"]) not in {x["fixture_id"] for x in pair})
    named(tmp_path, [pair[1]["fixture_id"], other["fixture_id"]])
    K.refresh(tmp_path, DAY, now, True)
    days = [DAY]
    got = Z.due(tmp_path, now, days, lambda d: LOCK, ENV, {})
    assert [q[3] for q in got] == sorted((q[3] for q in got), reverse=True) and got[0][3]
    api = Api([*pair, other], left=14)                 # four requests above the tenth that is kept
    go(tmp_path, api, now)
    asked = {p["eventid"] for w, p in api.seen if "lineup" in w}
    assert "900" not in asked


def test_a_match_of_a_pair_that_was_dropped_costs_no_request(tmp_path):
    """Seen live on 1 January 2027: the card of an earlier provisional pair was still there, and its match was asked about."""
    pair, now = ready(tmp_path)
    other = next(S.fixture(f) for f in S.S67.open_matches(tmp_path, LOCK, DAY) if str(f["id"]) not in {x["fixture_id"] for x in pair})
    C.write(K.path(tmp_path, DAY, other["fixture_id"]), K.build(tmp_path, DAY, [(other, ["V68"])], now)[0])
    assert {q[2]["fixture_id"] for q in Z.due(tmp_path, now, [DAY], lambda d: LOCK, ENV, {})} == {f["fixture_id"] for f in pair}


def test_statistics_come_after_the_match_and_only_when_api_football_measured_none(tmp_path, monkeypatch):
    pair, now = ready(tmp_path)
    late = max(C.utc(f["kickoff_utc"]) for f in pair) + timedelta(hours=6)
    api = Api(pair)
    monkeypatch.setattr(Z, "_measured", lambda *a: False)
    assert go(tmp_path, api, late)["sent"] == 0            # V68's own pair: no request is spent on it
    named(tmp_path, [f["fixture_id"] for f in pair])
    K.refresh(tmp_path, DAY, now, True)
    monkeypatch.setattr(Z, "_measured", lambda *a: True)
    assert go(tmp_path, api, late)["sent"] == 0
    monkeypatch.setattr(Z, "_measured", lambda *a: False)
    go(tmp_path, api, late)
    rec = Z.known(tmp_path, pair[0]["fixture_id"])["statistics"]
    assert rec["teams"]["home"] == {"xg": 1.06, "big_chances": 3.0, "possession": 52.0} and C.utc(rec["received"]) > C.utc(pair[0]["kickoff_utc"])


def test_no_expected_goals_of_one_team_is_no_measurement():
    body = Api([{"kickoff_utc": "2027-01-01T00:00:00+00:00"}], no_xg=True)("https://x.com/all-stats", {}, {"eventid": "900"})[2]
    assert Z.statistics(body, "1", "2") is None and Z.statistics({}, "1", "2") is None and Z.statistics(None, "1", "2") is None


@pytest.mark.parametrize("env", [{}, {**ENV, "RAPIDAPI": "off"}])
def test_without_a_key_or_switched_off_nothing_is_asked(tmp_path, env):
    pair, now = ready(tmp_path)
    api = Api(pair)
    assert go(tmp_path, api, now, env)["sent"] == 0 and not api.seen


def test_a_failing_provider_costs_one_request_and_then_waits(tmp_path):
    pair, now = ready(tmp_path)
    api = Api(pair, status=500)
    assert "no usable answer" in go(tmp_path, api, now)["words"][0]
    go(tmp_path, api, now + timedelta(minutes=5))
    assert len(api.seen) == 1


def test_no_engine_pair_or_line_changes(tmp_path):
    pair, now = ready(tmp_path)
    skip = ("helper", "usage")
    before = {p: p.read_bytes() for p in tmp_path.rglob("*.json") if not set(skip) & set(p.parts)}
    go(tmp_path, Api(pair), now)
    assert {p: p.read_bytes() for p in tmp_path.rglob("*.json") if not set(skip) & set(p.parts)} == before
    readers = {p.name for p in REPO.glob("*.py") if "import v68_last" in p.read_text(encoding="utf-8")}
    assert readers == {"v68_check.py", "v68_unofficial.py"}


def test_a_changed_record_is_noticed_and_a_sealed_one_wins_on_main(tmp_path, monkeypatch):
    pair, now = ready(tmp_path)
    go(tmp_path, Api(pair), now)
    p = Z.path(tmp_path, "line-ups", pair[0]["fixture_id"])
    assert not Z.faults(tmp_path)
    rec = C.read(p)
    C.write(p, {**rec, "home": None})
    assert Z.faults(tmp_path) and Z.known(tmp_path, pair[0]["fixture_id"])["line_ups"] is None
    monkeypatch.chdir(tmp_path)
    (tmp_path/"data/v68/helper/last/line-ups").mkdir(parents=True)
    (tmp_path/"data/v68/helper/last/line-ups/1.json").write_text("{}")
    assert W.theirs("data/v68/helper/last/line-ups/1.json") and not W.theirs("data/v68/helper/last/state.json")
