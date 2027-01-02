"""V65.1's shadow: one selection a day, three frozen stages, nothing after the first kickoff, results kept apart."""
from datetime import timedelta
import json
from types import SimpleNamespace

import numpy as np
import pytest

import v47_pro_five as V
import v59_owner_pair as O
import v64_model as M
import v65_1_collect as collector
import v65_1_config as C
import v65_1_page as page
import v65_1_record as R
import v65_1_report as report
import v65_1_select as S
import v65_1_worker as W

MIN, HOUR = timedelta(minutes=1), timedelta(hours=1)
DAY = "2027-01-10"
MIDNIGHT = O.midnight(DAY)
CHOSEN = W.early.opens(DAY) + W.early.WAIT                       # V65 named nothing: the end of its time
KO = MIDNIGHT + 5*HOUR
SHAPE = {"size": 43.7, "rho": -.035}
RATES = {1: (.9, .7), 2: (1., .8), 3: (1.4, 1.1), 4: (1.5, 1.2), 5: (1.6, 1.3)}


def fixture(i, ko=None, **more):
    return {"fixture_id": str(i), "home_team_id": str(10*i), "away_team_id": str(10*i + 1), "home_team": f"Home {i}", "away_team": f"Away {i}", "kickoff_utc": (ko or KO + i*10*MIN).isoformat(),
            "league_id": 39, "competition": "England · Premier League", "provider": "API-Football", **more}


def answer(f, cutoff, rates, **more):
    q = lambda k: np.round(M.goal_grid(rates[0]*k, rates[1], SHAPE), 9).tolist()                              # noqa: E731
    return {"fixture": {k: f.get(k) for k in S.KEEP}, "cutoff": cutoff.isoformat(), "v63": q(1), "v64": q(1.1), "v64_why": None, "market": q(1), "state": "combined", "reliability": .7, "lineup": False,
            "injury_list": True, "gap": .02, "bookmakers": 5, "newest_update": (cutoff - 60*MIN).isoformat(), "newest_receipt": (cutoff - 5*MIN).isoformat(), "prices_sha256": f"{f['fixture_id']}{cutoff}", "missing": [], **more}


@pytest.fixture
def root(tmp_path, monkeypatch):
    """Five listed matches with prices. ``state`` changes what the stored files would say."""
    state = {"fixtures": {str(i): fixture(i) for i in RATES}, "refuse": {}, "rates": dict(RATES), "finals": {}, "asked": [], "official": None}
    (tmp_path / "v65_1").mkdir()
    (tmp_path / "v65_1/switch.json").write_text(json.dumps({"mode": "shadow"}))
    monkeypatch.setattr(S, "listed", lambda r, cutoff, day: {k: f for k, f in state["fixtures"].items() if V.sydney_day(f["kickoff_utc"]) == day and V.utc(f["kickoff_utc"]) > cutoff})
    monkeypatch.setattr(S, "known", lambda r, cutoff, ids: {k: f for k, f in state["fixtures"].items() if k in set(map(str, ids)) and V.utc(f["kickoff_utc"]) > cutoff})
    monkeypatch.setattr(S, "moments", lambda r, cutoff, pool: {k: cutoff - 30*MIN for k in pool})

    def work_out(r, f, cutoff, second):
        fid = f["fixture_id"]
        state["asked"].append((fid, cutoff))
        return (None, state["refuse"][fid]) if fid in state["refuse"] else (answer(f, cutoff, state["rates"][int(fid)]), None)
    monkeypatch.setattr(S, "work_out", work_out)
    monkeypatch.setattr(S.adapters, "Second", lambda *a, **k: None)
    monkeypatch.setattr(W, "official_pair", lambda r, day: state["official"] if day == DAY else None)
    monkeypatch.setattr(V, "_results", lambda r: state["finals"])
    monkeypatch.setattr(W.early, "saved", lambda r, day: None)
    state["root"] = tmp_path

    def go(at):
        return W.run(tmp_path, at.isoformat(), {})
    state["go"] = go
    return state


def saved(state, *parts):
    return W.read(state["root"] / "v65_1" / "/".join(parts))


def finish(state, scores, received=None):
    for fid, score in scores.items():
        f, (h, a) = state["fixtures"][fid], map(int, score.split("-"))
        state["finals"]["API-Football", fid] = {**{k: f[k] for k in ("fixture_id", "home_team_id", "away_team_id", "kickoff_utc")}, "provider": "API-Football", "home_goals": h, "away_goals": a, "status": "FT",
                                                "score_basis": "regulation", "verified_at_utc": (received or V.utc(f["kickoff_utc"]) + 2*HOUR).isoformat()}


def whole_day(state):
    state["go"](CHOSEN + 5*MIN)
    first = V.utc(saved(state, "selection", f"{DAY}.json")["pair"][0]["kickoff_utc"])
    for at in (MIDNIGHT, first - 60*MIN, first - 25*MIN):
        state["go"](at + 5*MIN)
    return first


# ------------------------------------------------------------------ choosing

def test_every_priced_match_is_worked_out_once_and_every_other_named(root):
    root["refuse"]["5"] = "prices: PROVIDER_EXPIRED"
    root["fixtures"]["6"] = fixture(6, MIDNIGHT + 30*MIN)
    assert root["go"](CHOSEN)["days"][DAY]["selection"] == W.WAITING                             # data received by then may still be on its way
    assert root["go"](CHOSEN + 5*MIN)["days"][DAY]["selection"] == W.DONE
    rec = saved(root, "selection", f"{DAY}.json")
    assert rec["listed"] == 6 and rec["worked_out"] == 4 and rec["pairs_possible"] == 6 == rec["pairs_eligible"]
    assert rec["reasons"] == {"prices: PROVIDER_EXPIRED": 1, "starts too soon after midnight": 1} and {r["fixture_id"] for r in rec["refused"]} == {"5", "6"}
    assert [f["fixture_id"] for f in rec["pair"]] == ["1", "2"] and rec["official"] is False and W.intact(rec)      # the two with the fewest goals
    assert sorted(root["asked"]) == [(str(i), CHOSEN - 30*MIN) for i in range(1, 6)]              # each once
    grids = saved(root, "grids", f"{DAY}.json")
    assert len(grids["matches"]) == 4 and all(np.array(m["v63"]).shape == (11, 11) for m in grids["matches"]) and rec["grids_sha256"] == grids["record_sha256"]
    root["rates"][5], root["refuse"] = (.3, .3), {}
    root["go"](CHOSEN + 30*MIN)
    assert saved(root, "selection", f"{DAY}.json") == rec                                          # written once


def test_the_three_rules_are_written_side_by_side(root):
    rows = [answer(fixture(i), CHOSEN, RATES[i], reliability=.2 if i == 1 else .9) for i in RATES]
    order = S.rank(rows)
    pair = lambda rule: {rows[k]["fixture"]["fixture_id"] for k in order[rule][0][2:]}             # noqa: E731
    assert pair("wide_coverage") == {"1", "2"} and pair("wide") == pair("shortlist") == {"2", "3"}   # the hand-set discount changes the choice
    assert order["wide_coverage"][0][1] >= order["wide"][0][1]


def test_only_the_shortlist_is_short(monkeypatch):
    rows = [answer(fixture(i), CHOSEN, (1 + i*.01, .9)) for i in range(1, 21)]
    order = S.rank(rows)
    assert len(order["shortlist"]) == 14*13//2 and len(order["wide"]) == len(order["wide_coverage"]) == 20*19//2


def test_no_limit_is_lowered_to_get_a_pair(root):
    root["refuse"] = {"4": "prices: MISSING", "5": "prices: MISSING"}
    root["go"](CHOSEN + 5*MIN)
    rec = saved(root, "selection", f"{DAY}.json")
    assert rec["pair"] is None and "at least 4 are needed" in rec["why"]
    root["go"](MIDNIGHT + 5*MIN)
    assert not (root["root"] / "v65_1/forecasts").exists() and DAY in R.board(root["root"], KO)["skipped_days"]
    rows = [answer({**fixture(i), "home_team_id": "7"}, CHOSEN, RATES[i]) for i in RATES]              # every match with the same team
    assert S.choose(rows, {"listed": 5})["pair"] is None
    rows = [answer(fixture(i), CHOSEN, (3.4, 3.1)) for i in RATES]                                     # five lines worth less than 5%
    assert "reached 5%" in S.choose(rows, {"listed": 5})["why"]


def test_time_that_runs_out_is_written_down_not_hidden(monkeypatch, tmp_path):
    clock = iter([0., 0., 1., 500., 500., 500.])
    monkeypatch.setattr(S.adapters, "Second", lambda *a, **k: None)
    monkeypatch.setattr(S, "work_out", lambda r, f, at, second: (answer(f, at, (1., .8)), None))
    pool = {str(i): fixture(i) for i in range(1, 5)}
    rows, about = S.evaluate(tmp_path, CHOSEN, DAY, seconds=100, clock=lambda: next(clock), pool=pool)
    assert len(rows) == 2 and about["complete"] is False and about["reasons"] == {S.LATE: 2}


# ------------------------------------------------------------------ three stages

def test_three_stages_are_frozen_once_each_from_what_was_known_then(root):
    first = whole_day(root)
    assert first == KO + 10*MIN
    for stage, at in (("1", MIDNIGHT), ("2", first - 60*MIN), ("3", first - 25*MIN)):
        rec = saved(root, "forecasts", DAY, f"own_{stage}.json")
        assert W.valid(rec, DAY) and V.utc(rec["cutoff"]) == at and at <= V.utc(rec["made"]) < first and rec["official"] is False
        assert [f["fixture_id"] for f in rec["fixtures"]] == ["1", "2"]                            # the same pair at every stage
        for arm, a in rec["arms"].items():
            assert len({tuple(x) for x in a["lines"]}) == 5, arm
        assert set(rec["arms"]) == {"control", "cap3", "blend_40_60", "v63", "v64"} and rec["matches"][0]["intel"]["why"] == "no usable coefficients"
    assert saved(root, "forecasts", DAY, "own_1.json")["since_last_stage"] is None and saved(root, "forecasts", DAY, "own_2.json")["since_last_stage"]["lines_kept"] == 5
    before = {p: p.read_bytes() for p in (root["root"] / "v65_1/forecasts").rglob("*.json")}
    root["rates"] = {i: (2.5, .4) for i in RATES}
    root["go"](first - 10*MIN)
    assert {p: p.read_bytes() for p in before} == before
    assert W.check(root["root"]) == []


def test_a_later_stage_uses_the_new_prices_and_says_what_moved(root):
    root["go"](CHOSEN + 5*MIN)
    root["go"](MIDNIGHT + 5*MIN)
    root["rates"][1] = (1.9, .5)
    root["go"](KO + 10*MIN - 55*MIN)
    new = saved(root, "forecasts", DAY, "own_2.json")["since_last_stage"]
    assert new["matches"][0]["moved"] > .05 and new["matches"][0]["new_prices"] and new["matches"][1]["moved"] == 0 and new["lines_kept"] < 5


def test_nothing_is_made_after_the_earlier_kickoff_even_when_the_second_match_is_hours_away(root):
    root["fixtures"]["2"] = fixture(2, KO + 9*HOUR)
    root["go"](CHOSEN + 5*MIN)
    root["go"](MIDNIGHT + 5*MIN)
    assert root["go"](KO + 11*MIN)["days"][DAY]["own"] == {"1": "frozen", "2": W.MISSED, "3": W.MISSED}      # the first match has begun
    late = saved(root, "forecasts", DAY, "own_3.json")
    assert late["status"] == "no_forecast" and "no pass ran" in late["why"] and not W.valid(late, DAY)
    rec = saved(root, "forecasts", DAY, "own_1.json")
    body = {k: v for k, v in rec.items() if k != "record_sha256"}
    assert not W.valid(W.seal({**body, "made": (KO + 11*MIN).isoformat()}), DAY)                       # made too late
    assert not W.valid(W.seal({**body, "stage": "3"}), DAY)                                            # another stage's cutoff
    spoiled = json.loads(json.dumps(body))
    spoiled["matches"][1]["newest_receipt"] = (KO + HOUR).isoformat()                                  # a later answer inside an earlier forecast
    assert not W.valid(W.seal(spoiled), DAY)
    spoiled = json.loads(json.dumps(body))
    spoiled["matches"][1]["intel"]["about"] = {"lineups_received": (KO + HOUR).isoformat()}            # the second match's later line-up
    assert not W.valid(W.seal(spoiled), DAY)


@pytest.mark.parametrize("field,value", [("lines", [["9-9", "9-9"]]*5), ("coverage", .9)])
def test_a_changed_forecast_fails_its_check_and_is_not_counted(root, field, value):
    whole_day(root)
    path = root["root"] / "v65_1/forecasts" / DAY / "own_1.json"
    rec = json.loads(path.read_text())
    rec["arms"]["control"][field] = value
    path.write_text(json.dumps(rec))
    assert W.check(root["root"]) == [f"{DAY}/own_1.json fails its own check"]
    path.write_text(json.dumps(W.seal({k: v for k, v in rec.items() if k != "record_sha256"})))       # sealed again: still not what the grids say
    assert not W.valid(json.loads(path.read_text()), DAY) and R.board(root["root"], KO)["failed_checks"] == 1


def test_a_refused_stage_waits_for_stored_data_and_then_says_why(root):
    root["go"](CHOSEN + 5*MIN)
    root["refuse"]["1"] = "prices: RECEIPT_EXPIRED"
    assert root["go"](MIDNIGHT + 5*MIN)["days"][DAY]["own"]["1"].startswith(W.OPEN)
    assert not (root["root"] / "v65_1/forecasts").exists()
    root["refuse"] = {}
    assert root["go"](MIDNIGHT + 15*MIN)["days"][DAY]["own"]["1"] == "frozen"                          # the answer had only reached the archive late
    root["refuse"]["1"] = "prices: RECEIPT_EXPIRED"
    root["go"](KO + 10*MIN - 55*MIN)
    root["go"](KO + 11*MIN)
    rec = saved(root, "forecasts", DAY, "own_2.json")
    assert rec["status"] == "no_forecast" and rec["why"] == "Home 1 v Away 1: prices: RECEIPT_EXPIRED"


def test_a_moved_match_has_no_forecast(root):
    root["go"](CHOSEN + 5*MIN)
    root["fixtures"]["1"] = fixture(1, KO + 4*HOUR)
    assert "started, or moved" in root["go"](MIDNIGHT + 5*MIN)["days"][DAY]["own"]["1"]


def test_an_early_kickoff_has_no_midnight_stage():
    assert set(W.cutoffs(DAY, [fixture(1, MIDNIGHT + HOUR), fixture(2)])) == {"2", "3"}
    assert W.cutoffs(DAY, [fixture(1), fixture(2)]) == {"1": MIDNIGHT, "2": KO - 50*MIN, "3": KO - 15*MIN}


def test_without_the_second_engine_the_record_says_degraded(root, monkeypatch):
    real = S.work_out
    monkeypatch.setattr(S, "work_out", lambda *a: ({**real(*a)[0], "v64": None, "v64_why": "V64 took too long", "state": "degraded"}, None))
    whole_day(root)
    rec = saved(root, "forecasts", DAY, "own_1.json")
    assert rec["degraded"] and W.valid(rec, DAY) and "v64" not in rec["arms"] and rec["arms"]["control"]["lines"] == rec["arms"]["v63"]["lines"]


def test_a_failing_football_block_costs_its_own_arm_only(root, monkeypatch):
    names, zero = list(W.intel.NAMES), [0.]*W.intel.WIDTH
    (root["root"] / "v65_1/intel_weights.json").write_text(json.dumps(W.seal({"intel": W.intel.VERSION, "names": names, "own": zero, "other": zero, "strength": 1., "team_strength": {}})))
    monkeypatch.setattr(W.intel, "learned", lambda *a: (_ for _ in ()).throw(RuntimeError("no history")))
    whole_day(root)
    rec = saved(root, "forecasts", DAY, "own_1.json")
    assert W.valid(rec, DAY) and "intel" not in rec["arms"] and rec["matches"][0]["intel"]["why"] == "could not be worked out: RuntimeError"
    broken = json.loads((root["root"] / "v65_1/intel_weights.json").read_text())
    (root["root"] / "v65_1/intel_weights.json").write_text(json.dumps({**broken, "strength": 9.}))
    assert W.weights(root["root"]) is None                                                            # changed after it was sealed


def test_the_official_pair_is_followed_apart(root):
    root["official"] = [fixture(3), fixture(4)]
    whole_day(root)
    root["go"](KO + 30*MIN - 55*MIN)
    assert [f["fixture_id"] for f in saved(root, "forecasts", DAY, "official_1.json")["fixtures"]] == ["3", "4"]
    finish(root, {"1": "1-0", "2": "0-0", "3": "1-1", "4": "1-1"})
    board = R.board(root["root"], KO + 5*HOUR)
    assert board["tracks"]["own"]["verified"] == board["tracks"]["official"]["verified"] == 1
    assert [e for e in board["engines"] if e["engine"] == "V65.1"][0]["picks"] == 1                   # V65's pair is no V65.1 pick


# ------------------------------------------------------------------ switches

def test_the_switches_stop_everything_or_one_part(root):
    path = root["root"] / "v65_1/switch.json"
    assert W.run(root["root"], (CHOSEN + 5*MIN).isoformat(), {"V65_1_SHADOW": "off"}) is None
    for text in ('{"mode": "off"}', "broken", '{"mode": "official"}'):
        path.write_text(text)
        assert root["go"](CHOSEN + 5*MIN) is None
    path.unlink()
    assert root["go"](CHOSEN + 5*MIN) is None and [p.name for p in (root["root"] / "v65_1").iterdir()] == []
    path.write_text(json.dumps({"mode": "shadow", "parts": {"selection": "off"}}))
    assert "selection" not in root["go"](CHOSEN + 5*MIN)["days"][DAY] and not (root["root"] / "v65_1/selection").exists()


def test_a_broken_part_is_written_down_and_stops_nothing_else(root, monkeypatch):
    root["official"] = [fixture(3), fixture(4)]
    monkeypatch.setattr(W, "make_selection", lambda *a: (_ for _ in ()).throw(ValueError("bad file")))
    assert any("bad file" in p for p in root["go"](CHOSEN + 5*MIN)["problems"]) and W.check(root["root"])     # the workflow then ends in red
    assert root["go"](MIDNIGHT + 5*MIN)["days"][DAY]["official"]["1"] == "frozen"


def test_the_worker_sleeps_until_something_is_due(root):
    root["go"](CHOSEN - 5*HOUR)                                                                       # the day before gets its pair
    assert W.next_due(root["root"], CHOSEN - 4*HOUR) == CHOSEN + C.STORE_WAIT
    root["go"](CHOSEN + 5*MIN)
    assert W.next_due(root["root"], CHOSEN + 6*MIN) == O.midnight("2027-01-09") + C.STORE_WAIT         # the midnight choice of the day between
    (root["root"] / "v65_1/switch.json").write_text(json.dumps({"mode": "shadow", "parts": {"midnight": "off"}}))
    assert W.next_due(root["root"], CHOSEN + 6*MIN) == MIDNIGHT + C.STORE_WAIT
    (root["root"] / "v65_1/switch.json").write_text(json.dumps({"mode": "shadow"}))
    whole_day(root)
    assert W.next_due(root["root"], KO + 9*MIN) > KO + 9*MIN                                          # the days after


# ------------------------------------------------------------------ results

def test_only_the_main_arm_at_midnight_on_its_own_pair_is_a_result(root):
    whole_day(root)
    lines = saved(root, "forecasts", DAY, "own_1.json")["arms"]["control"]["lines"]
    before = R.board(root["root"], KO)
    own = lambda b: next(e for e in b["engines"] if e["engine"] == "V65.1")                           # noqa: E731
    assert own(before)["locked"] == 1 and own(before)["wins"] == own(before)["losses"] == 0
    finish(root, {"1": lines[2][0]})
    assert own(R.board(root["root"], KO + 4*HOUR))["pending"] == 1                                    # one final is not a result
    finish(root, {"2": lines[2][1]})
    board = R.board(root["root"], KO + 4*HOUR)
    assert own(board)["wins"] == 1 and own(board)["picks"] == 1 and own(board)["hit_rate"] == 1 and board["days"][0]["result"] == "hit"
    assert board["tracks"]["own"]["stages"]["2"]["control"]["doubles"] == 1 and board["tracks"]["own"]["all_three_stages"]["days"] == 1
    assert board["claim"]["state"].startswith("Not proven") and board["claim"]["statistics_met"] is False and board["matches"]["compared"] == 0      # no football coefficients here
    review = saved(root, "reviews", f"{DAY}_own.json")
    assert review["result"] == "hit" and review["changes_weights"] is False and "proves no skill" in review["points"][-1]["text"]
    text = (root["root"] / "v65_1/SHADOW_REPORT.md")
    root["go"](KO + 4*HOUR)
    assert "Nothing here is an official pick" in text.read_text() and "hit" in text.read_text()


def test_a_void_match_is_neither_won_nor_lost(root, monkeypatch):
    whole_day(root)
    finish(root, {"1": "1-0"})
    finish(root, {"2": "0-0"})
    root["finals"]["API-Football", "2"]["kickoff_utc"] = (KO + 30*HOUR).isoformat()                   # played another day
    root["finals"]["API-Football", "2"]["verified_at_utc"] = (KO + 33*HOUR).isoformat()
    own = next(e for e in R.board(root["root"], KO + 40*HOUR)["engines"] if e["engine"] == "V65.1")
    assert own["void"] == 1 and own["wins"] == own["losses"] == 0 and own["hit_rate"] is None


def test_a_miss_is_explained_without_blaming_chance_on_the_model(root):
    whole_day(root)
    finish(root, {"1": "4-3", "2": "0-0"})
    root["go"](KO + 5*HOUR)
    review = saved(root, "reviews", f"{DAY}_own.json")
    kinds = {(p["kind"], p["topic"]) for p in review["points"]}
    assert review["result"] == "miss" and ("chance", "many goals") in kinds and ("chance", "result") in kinds and review["avoidable"] == [] and review["rank"] > 5
    assert review["singles"][0]["on_a_line"] is False and review["singles"][1]["score"] == "0-0"
    degraded = json.loads(json.dumps(saved(root, "forecasts", DAY, "own_1.json")))
    degraded["matches"][0].update(v64=None, v64_why="V64 took too long")
    assert R.review(degraded, [], ["4-3", "0-0"])["avoidable"] == ["engine"]                           # this project's own failure


def test_questions_need_many_matches_and_change_nothing():
    single = lambda i, real: {"match": f"m{i}", "events": {"draw": [.25, real]}}                      # noqa: E731
    body = lambda n, every: [{"day": str(i), "singles": [single(i, i % every == 0)]} for i in range(n)]    # noqa: E731
    assert R.candidates(body(59, 2)) == [] and R.candidates(body(200, 4)) == []
    found = R.candidates(body(200, 2))
    assert found[0]["event"] == "draw" and found[0]["z"] > 2.5 and "test it" in found[0]["next"]


def test_the_claim_needs_its_numbers_and_its_statistics(monkeypatch):
    table = {"days": 60, "matches": 0, "compared": 1000}
    day = lambda i: f"d{i:03d}"                                                                       # noqa: E731
    own = lambda wins: [{"day": day(i), "state": "verified", "arms": {"control": {"hit": i < wins}}} for i in range(60)]        # noqa: E731
    picks = [{"day": day(i), "track": "official", "engine": "V65", "state": "verified", "hit": 50 <= i < 53} for i in range(60)]
    assert R.claim(own(3), picks, table)["statistics_met"] is False
    hits = R.claim(own(12), picks, table)                                                             # V65's own grid: ahead by its matches alone
    assert hits["more_hits"] and not hits["statistics_met"] and "not better chances" in hits["state"]
    monkeypatch.setattr(C, "MAIN", "blend_40_60")
    both, more = [{**r, "arms": {"blend_40_60": r["arms"]["control"]}} for r in own(12)], {**table, "gain_on_v65": {"blend_40_60": {"low": .001}}}
    good = R.claim(both, picks, more)
    assert good["statistics_met"] and good["gained"] == 12 and good["lost"] == 3 and good["independent_reproduction"] is False and "owner's decision" in good["state"]
    assert not R.claim(both, picks, {**more, "compared": 999})["statistics_met"] and not R.claim(both, picks, {**table, "gain_on_v65": {"blend_40_60": {"low": -.001}}})["statistics_met"]
    assert R.sign(5, 0) < .05 < R.sign(4, 0) and R.sign(0, 0) == 1


# ------------------------------------------------------------------ the few requests

class Api:
    ready_, urgent_only, cycle_reserve = True, False, 0

    def __init__(self):
        self.calls, self.max_calls = 0, None

    @property
    def ready(self):
        return self.max_calls is None or self.calls < self.max_calls


def test_prices_are_asked_for_just_before_a_stage_and_capped(root, monkeypatch):
    import v51_sources as sources
    sent, api = [], Api()

    def one(what, f):
        api.calls += 1
        sent.append((what, str(f["fixture_id"])))
    monkeypatch.setattr(V, "_last_capture", lambda out, fid: None)
    monkeypatch.setattr(sources, "refresh_odds", lambda r, a, f, now: one("prices", f) or True)
    monkeypatch.setattr(sources, "capture_lineups", lambda r, f, now, **k: one("line-ups", f) or {"checks": 1})
    monkeypatch.setattr(sources, "collect_leg", lambda r, f, now, **k: one("absences", f) or {"new_parts": ["injuries"]})
    ask = lambda at, account=None: collector.collect(root["root"], at, api, account)                  # noqa: E731
    root["go"](CHOSEN + 5*MIN)
    assert ask(MIDNIGHT - HOUR) == {} and ask(MIDNIGHT + 5*MIN) == {} and sent == []
    assert ask(MIDNIGHT - 10*MIN)["requests"] == 4 and set(sent) == {(w, i) for w in ("prices", "absences") for i in ("1", "2")}
    assert ask(MIDNIGHT - 10*MIN, {"used_today": 7000, "limit_day": 7500}) == {}                      # the account's day is nearly over
    sent.clear()
    assert ask(KO - 20*MIN)["line_ups"] == 2 and ("absences", "1") not in sent                        # stage 3
    monkeypatch.setattr(collector, "PER_DAY", api.calls + 1)
    assert ask(KO - 20*MIN)["requests"] <= 1 and ask(KO - 20*MIN) == {} and api.max_calls is None      # the day's limit, and the client as it was
    (root["root"] / "v65_1/switch.json").write_text('{"mode": "off"}')
    monkeypatch.setattr(collector, "PER_DAY", 1000)
    assert ask(KO - 20*MIN) == {}


def test_a_match_of_the_official_pair_is_not_asked_for_twice(root, monkeypatch):
    monkeypatch.setattr(V, "_last_capture", lambda out, fid: None)
    root["go"](CHOSEN + 5*MIN)
    root["official"] = [fixture(1), fixture(4)]
    assert [f["fixture_id"] for f, _ in collector.due(root["root"], MIDNIGHT - 10*MIN)] == ["2"]


# ------------------------------------------------------------------ the owner's page

class Screen:
    def __init__(self):
        self.said, self.tables = [], []

    def __getattr__(self, name):
        def call(value=None, **k):
            (self.tables if name == "dataframe" else self.said).append(value)
        return call


def test_the_private_page_shows_every_kind_apart(root, monkeypatch):
    root["official"] = [fixture(3), fixture(4)]
    whole_day(root)
    finish(root, {"1": "1-0", "2": "4-4", "3": "0-0", "4": "1-1"})
    root["go"](KO + 5*HOUR)
    screen = Screen()
    page.show(screen, page.read([root["root"], root["root"] / "missing"]))
    engines = screen.tables[0]
    row = next(r for r in engines if r["Engine"] == "V65.1")
    assert row["Kind"] == "Private shadow" and row["Picks"] == 1 and row["Won"] + row["Lost"] == 1
    assert any("V65 makes the official pick" in str(s) for s in screen.said) and any("Sydney" in str(s) for s in screen.said)
    rows = next(t for t in screen.tables if t and "Pair" in t[0])
    assert {r["Pair"] for r in rows} == {"Chosen by V65.1", "V65's official pair"} and all(r["Stages"] for r in rows)
    page.show(screen, None)
    assert "not published" in screen.said[-1]


def test_the_page_stays_shut_without_the_owners_password(monkeypatch):
    shown = []
    monkeypatch.setattr(page, "show", lambda *a: shown.append(1))
    monkeypatch.setattr(page.admin, "allowed", lambda st: False)
    page.render(SimpleNamespace())
    assert shown == []


def test_the_report_reads_plainly(root):
    whole_day(root)
    text = report.shadow(R.board(root["root"], KO), "shadow")
    assert "V65 is the official engine" in text and "0 of 60 finished doubles" in text and "Home 1 v Away 1" in text


def test_unofficial_kept_separate_and_variants_recomputed(root, monkeypatch):
    monkeypatch.setattr(W, "unofficial_pair", lambda folder, day: [fixture(3), fixture(4)] if day == DAY else None)
    whole_day(root)
    rec = saved(root, "forecasts", DAY, "unofficial_1.json")
    assert W.valid(rec, DAY) and rec["official"] is False and rec["choices"]["v64_available"]
    for trial in rec["choices"]["variants"].values():
        assert trial["lines"][:4] == rec["arms"]["control"]["lines"][:4] and len(set(map(tuple, trial["lines"]))) == 5
    finish(root, {"3": "1-0", "4": "0-1"})
    board = R.board(root["root"], KO + 5*HOUR)
    assert board["tracks"]["unofficial"]["calibration"]["1"]["paired"]["fifth"]["doubles"] == 1
    assert not board["tracks"]["official"]["verified"] and not board["tracks"]["own"]["verified"]
    assert page.alternatives(board) and page.comparison_rows(board) and page.calibration_rows(board)
    rec["choices"]["variants"]["fifth"]["lines"][-1] = ["9-9", "9-9"]
    assert not W.valid(W.seal({k: v for k, v in rec.items() if k != "record_sha256"}), DAY)


def test_only_second_fixture_missing_v64_still_freezes(root, monkeypatch):
    real = S.work_out
    def partial(folder, f, at, second):
        row, problem = real(folder, f, at, second)
        if f["fixture_id"] == "2":
            row.update(v64=None, v64_why="late", state="degraded")
        return row, problem
    monkeypatch.setattr(S, "work_out", partial)
    whole_day(root)
    row = saved(root, "forecasts", DAY, "own_1.json")
    assert W.valid(row, DAY) and row["degraded"] and not row["choices"]["v64_available"]
    assert "underdog" not in row["choices"]["variants"]


def test_sources_respect_receipts_and_missing_injury_coverage(tmp_path):
    import v51_sources as sources
    import v65_1_intel as football
    f = fixture(1)
    teams = {"home": {"ids": list(range(1, 12))}, "away": {"ids": list(range(12, 23))}}
    sources.save_part(tmp_path, "live", "1", "lineups", {"teams": teams}, MIDNIGHT)
    assert football.lineups_at(tmp_path, f, MIDNIGHT - MIN)[1] is None
    assert V.utc(football.lineups_at(tmp_path, f, MIDNIGHT)[1]) == MIDNIGHT
    sources.save_part(tmp_path, "live", "1", "lineups", {"teams": {"away": teams["home"], "home": teams["home"]}}, MIDNIGHT + MIN)
    assert football.lineups_at(tmp_path, f, MIDNIGHT + MIN)[1] is None
    sources.save_part(tmp_path, "live", "1", "injuries", {"rows": 0, "teams": {"home": [], "away": []}}, MIDNIGHT)
    assert football.absent_at(tmp_path, f, MIDNIGHT) == ((None, None), None)
    item = {"id": "25", "type": "Missing Fixture"}
    sources.save_part(tmp_path, "live", "1", "injuries", {"rows": 2, "teams": {"away": [item, item]}}, MIDNIGHT + MIN)
    assert football.absent_at(tmp_path, f, MIDNIGHT + MIN)[0] == ([], ["25"])


def test_collector_counts_provider_calls_even_after_error(root, monkeypatch):
    import v51_sources as sources
    api = Api()
    def raises(*args):
        api.calls += 1
        raise ValueError("bad response")
    monkeypatch.setattr(collector, "due", lambda *args: [(fixture(1), {"prices"})])
    monkeypatch.setattr(sources, "refresh_odds", raises)
    with pytest.raises(ValueError):
        collector.collect(root["root"], MIDNIGHT, api)
    assert collector._spent(root["root"], MIDNIGHT) == 1 and api.max_calls is None
