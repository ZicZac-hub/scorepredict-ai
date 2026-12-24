"""A pair the owner named locks at midnight Sydney (owner, 23 Dec 2026), or keeps trying and says so."""
from datetime import timedelta

import pytest

import matchday_site as M
import v50_big_games as big
import v56_official as site
import v57_big_five as D
import v59_owner_pair as O
import v61_owner_lock as L
import website_routing as routing
import zz_agent_diagnosis as diagnosis
import zz_agent_tools as tools
import zz_agent_watch as watch
from test_zz_agent_v57 import GRID, PROBS, base, context, lineups
from zz_agent_tools import read

DAY = "2026-12-26"
MIDNIGHT = O.midnight(DAY)                      # 13:00 UTC on the 25th
KO = MIDNIGHT + timedelta(hours=7)
MIN = base.MINUTE
GAMES = ({"home_team_id": "10", "away_team_id": "11", "home_team": "Team 10", "away_team": "Team 11"},
         {"home_team_id": "12", "away_team_id": "13", "home_team": "Team 12", "away_team": "Team 13"})

pytestmark = pytest.mark.v56_site


@pytest.fixture
def named(tmp_path, monkeypatch):
    """Two listed matches an hour apart, whose prices were last updated at ``state["updated"]``."""
    state = {"updated": MIDNIGHT - 60*MIN, "asked": MIDNIGHT - timedelta(hours=4), "seen": None, "books": 3}
    fixtures = [{**g, "fixture_id": str(5 + i), "kickoff_utc": (KO + i*60*MIN).isoformat(), "status": "NS",
                 "provider": "API-Football", "league_id": 41, "big": False} for i, g in enumerate(GAMES)]
    monkeypatch.setattr(O, "PAIRS", {DAY: {"asked": state["asked"].isoformat(), "games": GAMES}})
    monkeypatch.setattr(O, "EXTRAS", {})
    monkeypatch.setattr(O, "listed", lambda root, day: fixtures if day == DAY else [])
    lineups(monkeypatch, confirmed=())
    clock = {}

    def quotes(root, fid):
        ko = fixtures[int(fid) - 5]["kickoff_utc"]
        return [{"market": "correct_score_90min", "kickoff_utc": ko, "bookmaker": f"book {i}", "score": score,
                 "observed_at_utc": (state["seen"] or max(state["updated"], clock["now"] - 5*MIN)).isoformat(),
                 "updated_at_utc": state["updated"].isoformat(), "decimal_odds": .9/p}
                for i in range(state["books"]) for score, p in PROBS.items()]
    monkeypatch.setattr(base.V, "load_quotes", quotes)
    monkeypatch.setattr(L, "rows", lambda root, now, day: [{"forecast": f, "probs": PROBS} for f in fixtures])

    def forecast(root, row, now):
        return base.seal({"fixture": row["forecast"], "sydney_date": DAY, "status": "frozen", "prospective": True,
                          "cutoff_utc": now.isoformat(), "predicted_at_utc": now.isoformat(), "v52_grid": GRID,
                          "prediction_engine": "V58", "v58": {"engine": "V58", "cutoff_utc": now.isoformat(), "adjusted": False},
                          "evidence": {"core_evidence": True}})
    monkeypatch.setattr(L, "forecast", forecast)

    def run(now):
        clock["now"] = now
        slates = D.select(context(tmp_path, now))["metrics"]["slates"]
        return next((s for s in slates if s["day"] == DAY), None)
    state.update(root=tmp_path, run=run, clock=clock, fixtures=fixtures)
    clock["now"] = MIDNIGHT
    return state


def decision(root):
    return read(D.folder(root) / "decisions" / (DAY + ".json"))


def shown(state, now):
    state["clock"]["now"] = now
    return M._v56_doubles(state["root"], now, {}, D.V, big)[DAY]


def test_midnight_is_sydney_midnight_in_summer_and_winter():
    assert O.midnight("2026-12-26").isoformat() == "2026-12-25T13:00:00+00:00"
    assert O.midnight("2027-06-26").isoformat() == "2027-06-25T14:00:00+00:00"


def test_the_pair_locks_at_midnight_and_never_before(named):
    before = named["run"](MIDNIGHT - MIN)
    assert before["status"] == "waiting" and "saved" in before["reason"] and not decision(named["root"])
    assert named["run"](MIDNIGHT)["status"] == "saved"
    rec = decision(named["root"])
    assert rec["version"] == L.VERSION and rec["pool"] == O.POOL and rec["owner_pair"] == O.record(DAY)
    assert len({tuple(x) for x in rec["lines"]}) == 5 and rec["research_only"] is False
    assert D.validate(named["root"], rec, DAY, None, MIDNIGHT)
    # Written once: a later run, with other prices, changes nothing.
    named["updated"] = MIDNIGHT + 60*MIN
    named["run"](MIDNIGHT + 90*MIN)
    assert decision(named["root"]) == rec


def test_a_pair_named_after_midnight_locks_on_the_next_run(named, monkeypatch):
    late = MIDNIGHT + timedelta(hours=3)
    monkeypatch.setattr(O, "PAIRS", {DAY: {"asked": late.isoformat(), "games": GAMES}})
    named["updated"] = late - 30*MIN
    assert named["run"](late - MIN)["status"] == "waiting"
    assert named["run"](late + 2*MIN)["status"] == "saved"
    assert D.validate(named["root"], decision(named["root"]), DAY, None, late + 5*MIN)


def test_old_prices_are_retried_until_the_deadline_and_reported(named):
    named["updated"] = MIDNIGHT - timedelta(hours=6, minutes=48)       # what happened on 23 Dec 2026
    out = named["run"](MIDNIGHT)
    assert out["status"] == "waiting" and "6-hour" in out["reason"] and not decision(named["root"])
    ctx = context(named["root"], MIDNIGHT, agent="zz-data")
    report = diagnosis.named_pair(ctx)
    assert "saved, not locked, 0 of 2" in report["summary"]            # never "2 of 2 ready" again
    assert {i["level"] for i in ctx.found} == {"fail"} and "6 h 48 min" in ctx.found[0]["text"]
    page = shown(named, MIDNIGHT + MIN)
    assert not page["locked"] and page["named"]["state"] == "trying" and len(page["named"]["problems"]) == 2
    named["updated"] = MIDNIGHT + timedelta(hours=2)                   # the provider's next update
    assert named["run"](MIDNIGHT + timedelta(hours=2, minutes=5))["status"] == "saved"


def test_no_lock_after_the_deadline_and_no_fallback(named):
    named["books"] = 2
    named["run"](MIDNIGHT)
    named["books"], named["updated"] = 3, KO - 60*MIN
    assert "deadline" in named["run"](KO - 19*MIN)["reason"] and not decision(named["root"])
    page = shown(named, KO - 19*MIN)
    assert page["status"] == "owner_no_pair" and page["named"]["state"] == "closed" and "No pick" in page["note"]
    D.select(context(named["root"], MIDNIGHT + timedelta(days=1)))
    rec = decision(named["root"])
    assert rec["status"] == "skipped" and D.validate(named["root"], rec, DAY, None, MIDNIGHT + timedelta(days=1))


def test_the_warning_comes_before_the_limit(named):
    named["updated"] = MIDNIGHT - timedelta(hours=5)
    ctx = context(named["root"], MIDNIGHT - 30*MIN, agent="zz-data")
    named["clock"]["now"] = MIDNIGHT - 30*MIN
    diagnosis.named_pair(ctx)
    assert {i["level"] for i in ctx.found} == {"warn"} and "close to the 6-hour limit" in ctx.found[0]["text"]
    early = context(named["root"], MIDNIGHT - timedelta(hours=5), agent="zz-data")
    named["updated"], named["clock"]["now"] = MIDNIGHT - timedelta(hours=10), MIDNIGHT - timedelta(hours=5)
    diagnosis.named_pair(early)
    assert not early.found                                             # an update is still due before the lock


def test_the_page_says_saved_then_locked(named):
    page = shown(named, MIDNIGHT - timedelta(hours=2))
    assert page["named"]["state"] == "saved" and not page["locked"] and "not locked yet" in page["note"]
    assert page["named"]["opens"] == MIDNIGHT.isoformat() and page["named"]["closes"] == (KO - 20*MIN).isoformat()
    named["run"](MIDNIGHT)
    page = shown(named, MIDNIGHT + 5*MIN)
    assert page["locked"] and page["status"] == "locked" and page["issued"] == MIDNIGHT.isoformat()
    assert page["engine"] == "V58" and len(page["lines"]) == 5 and not page.get("named")
    assert site.rows(named["root"], MIDNIGHT + 5*MIN, {})[0]["status"] == "locked"


def test_a_changed_record_is_refused(named):
    named["run"](MIDNIGHT)
    rec, now = decision(named["root"]), MIDNIGHT + MIN
    other = base.seal({**{k: v for k, v in rec["games"][0].items() if k != "record_sha256"}, "sydney_date": "2026-12-27"})
    for change in ({"lines": rec["lines"][::-1]}, {"pool": "every_league"}, {"owner_pair": None}, {"coverage": .7},
                   {"cutoff": (MIDNIGHT - MIN).isoformat()}, {"issued": (KO - MIN).isoformat()},
                   {"games": rec["games"][::-1]}, {"games": [other, rec["games"][1]]}, {"weight": .15},
                   {"version": D.PRIMARY["version"]}):
        body = {k: v for k, v in {**rec, **change}.items() if k != "record_sha256"}
        assert not D.validate(named["root"], base.seal(body), DAY, None, KO + timedelta(days=1)), change
    assert D.validate(named["root"], rec, DAY, None, now)


def test_the_agents_are_awake_for_the_midnight_lock(named):
    root = named["root"]
    assert not tools.big_five_window_open(root, MIDNIGHT - 5*MIN) and tools.big_five_window_open(root, MIDNIGHT + 5*MIN)
    opens, closes, first, day = watch.next_window(root, MIDNIGHT - 15*MIN)
    assert (opens, closes, first, day) == (MIDNIGHT, MIDNIGHT + watch.STAY, KO, DAY)
    named["run"](MIDNIGHT)
    assert not tools.big_five_window_open(root, MIDNIGHT + 5*MIN) and watch.next_window(root, MIDNIGHT) is None


def test_only_named_days_from_the_start_day_change(named, monkeypatch):
    assert not O.early("2026-12-23") and not O.early("2026-12-27") and O.early(DAY)
    assert routing.v58("2026-12-27") and D.floor("2026-12-27") == D.RULES["min_coverage"]


def test_a_kickoff_just_after_midnight_locks_an_hour_before():
    pairs = O.PAIRS
    try:
        O.PAIRS = {DAY: {"asked": (MIDNIGHT - timedelta(days=1)).isoformat(), "games": GAMES}}
        assert O.lock_opens(DAY, MIDNIGHT + 15*MIN) == MIDNIGHT - 45*MIN
        assert O.lock_opens(DAY, MIDNIGHT + 300*MIN) == MIDNIGHT
    finally:
        O.PAIRS = pairs


def test_prices_are_asked_for_often_before_midnight(named, monkeypatch):
    import v51_sources as S
    from types import SimpleNamespace
    monkeypatch.setattr(O, "fixtures", lambda *a: named["fixtures"])
    monkeypatch.setattr(S, "refresh_odds", lambda *a: True)
    monkeypatch.setattr(S, "collect_leg", lambda *a, **kw: {"new_lists": 0, "new_parts": []})
    api = SimpleNamespace(ready=True, calls=0, priority=False)
    monkeypatch.setattr(base.V, "_last_capture", lambda *a: MIDNIGHT - 45*MIN)
    assert O.prepare(named["root"], MIDNIGHT - 30*MIN, api)["prices"] == 2
    monkeypatch.setattr(base.V, "_last_capture", lambda *a: MIDNIGHT - timedelta(hours=4, minutes=15))
    assert O.prepare(named["root"], MIDNIGHT - timedelta(hours=4), api)["prices"] == 0


def test_a_finished_pair_is_reported_and_does_not_hide_the_next_one(named, monkeypatch):
    named["run"](MIDNIGHT)
    done = diagnosis.named_pair(context(named["root"], MIDNIGHT + 60*MIN, agent="zz-data"))
    assert done["decided"] and "is locked" in done["summary"]
    monkeypatch.setattr(O, "PAIRS", {**O.PAIRS, "2026-12-27": O.PAIRS[DAY]})
    after = diagnosis.named_pair(context(named["root"], MIDNIGHT + 60*MIN, agent="zz-data"))
    assert after["day"] == "2026-12-27" and not after["decided"]
