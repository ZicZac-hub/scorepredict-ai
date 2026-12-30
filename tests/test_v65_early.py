"""V65 alone names the day's two official matches, 30 to 54 hours ahead; the scores still lock at midnight through the one lock."""
from datetime import timedelta
import json
from pathlib import Path

import pytest

import matchday_site as M
import v47_pro_five as V
import v47_worldwide as W
import v50_big_games as big
import v56_official as site
import v57_big_five as D
import v59_owner_pair as O
import v61_owner_lock as L
import v63_double as v63
import v65_early as E
import zz_agent_diagnosis as diagnosis
import zz_agent_tools as tools
from test_v61_owner_lock import DAY, GAMES, KO, MIDNIGHT, MIN, named                      # noqa: F401
from test_zz_agent_v57 import context
from v65_help import put, release, sealed, v65
from zz_agent_tools import read

pytestmark = pytest.mark.v56_site
HOUR = timedelta(hours=1)
OPENS = MIDNIGHT - 30*HOUR
GRID = [[1/121]*11 for _ in range(11)]


def grid(first):
    """A proper score grid whose likeliest score is worth ``first``."""
    import numpy as np
    q = np.zeros((11, 11))
    q[0, 0], q[1, 0], q[0, 1], q[1, 1], q[2, 0] = first, first*.9, first*.8, first*.7, first*.6
    q[3, 3] = 0
    rest = np.argwhere(q == 0)
    q[tuple(rest.T)] = (1 - q.sum())/len(rest)
    return q.tolist()


def leg(i, first, ko=None, home=None, reliability=.7):
    f = {"fixture_id": str(i), "home_team_id": home or str(2*i), "away_team_id": str(2*i + 1), "home_team": f"Team {home or 2*i}", "away_team": f"Team {2*i + 1}",
         "kickoff_utc": (ko or KO).isoformat(), "league_id": 41, "competition": "England · League One"}
    return {"fixture": f, "grid": grid(first), "state": "combined", "reliability": reliability, "as_of": (OPENS + HOUR).isoformat(), "bookmakers": 7}


@pytest.fixture
def ahead(named, monkeypatch):                                                            # noqa: F811
    """The two matches of ``named`` (5 and 6) are V65's own choice, not the owner's, among four worked-out matches."""
    root = named["root"]
    monkeypatch.setattr(O, "PAIRS", {})
    monkeypatch.setattr(E, "FIRST", DAY)
    monkeypatch.setattr(E, "DATA", root)
    put(root / "v65/early.json", {"mode": "on", "approved_by_owner": "2026-12-28"})
    release(root, monkeypatch, DAY)
    legs = [leg(5, .16), leg(6, .15, KO + HOUR), leg(7, .10), leg(8, .11)]
    count = {"listed": 40, "without_recent_prices": 25, "priced": 15, "refused": {}}
    monkeypatch.setattr(E, "legs", lambda r, now, day, **k: (named.get("legs", legs) if day == DAY else [], dict(count)))
    monkeypatch.setattr(E, "lock_near", lambda r, now: named.get("busy", False))

    def pick(at, env=None):
        ctx = context(root, at)
        if env:
            ctx.env = {**ctx.env, **env}
        named["ctx"] = ctx
        return E.task(ctx)
    named.update(pick=pick, all=legs, path=root / "zz_agents/v65/nominations" / f"{DAY}.json")
    return named


def test_the_name_is_given_a_day_ahead_once_and_never_changed(ahead):
    assert E.opens(DAY) == OPENS
    assert not ahead["pick"](OPENS - MIN)["metrics"]["days"] and not ahead["path"].exists()
    assert ahead["pick"](OPENS + HOUR)["metrics"]["days"] == {DAY: "waiting"}              # the collector is still working
    out = ahead["pick"](OPENS + E.WAIT)
    rec = read(ahead["path"])
    assert out["metrics"]["days"] == {DAY: "named"} and "Team 10 v Team 11 and Team 12 v Team 13" in out["summary"]
    assert [g["fixture_id"] for g in rec["games"]] == ["5", "6"] and rec["by"] == "V65" and len(rec["provisional_lines"]) == 5
    assert rec["coverage"] == pytest.approx(sum(x["joint_probability"] for x in rec["provisional_lines"])) and rec["coverage"] >= .05
    assert O.by(DAY) == "V65" and O.early(DAY) and D.floor(DAY) == .05 and D.pool_of(DAY) == O.POOL
    # Better pairs that appear later change nothing: the two matches stay.
    ahead["legs"] = [leg(5, .10), leg(6, .10), leg(7, .16), leg(8, .17)]
    ahead["pick"](OPENS + 5*HOUR)
    assert read(ahead["path"]) == rec


def test_the_collector_can_finish_earlier(ahead):
    at = OPENS + HOUR
    put(ahead["root"] / V.OUT_NAME / E.COLLECTED, {"day": DAY, "at": (at - 5*MIN).isoformat(), "left": 3})
    assert ahead["pick"](at)["metrics"]["days"] == {DAY: "waiting"}
    put(ahead["root"] / V.OUT_NAME / E.COLLECTED, {"day": "2026-12-25", "at": (at - 4*MIN).isoformat(), "left": 0})
    assert ahead["pick"](at)["metrics"]["days"] == {DAY: "waiting"}
    put(ahead["root"] / V.OUT_NAME / E.COLLECTED, {"day": DAY, "at": (at - 3*MIN).isoformat(), "left": 0})
    assert ahead["pick"](at)["metrics"]["days"] == {DAY: "named"}


def test_nothing_is_named_from_too_little_evidence_or_beside_a_lock(ahead):
    at = OPENS + E.WAIT
    ahead["busy"] = True
    assert "a lock comes first" in ahead["pick"](at)["summary"] and not ahead["path"].exists()
    ahead["busy"] = False
    for legs in (ahead["all"][:3], [leg(i, .04) for i in (5, 6, 7, 8)], [leg(i, .16, home="99") for i in (5, 6, 7, 8)]):
        ahead["legs"] = legs                                # three matches, no pair of 5%, every match with the same team
        assert "no pair yet" in ahead["pick"](at)["summary"] and not ahead["path"].exists()
    assert O.pair(DAY) is None and D.pool_of(DAY) == "every_league" and D.floor(DAY) == .05
    ahead["legs"] = ahead["all"]
    ahead["pick"](MIDNIGHT + MIN)                           # the day itself has begun: never named afterwards
    assert not ahead["path"].exists()


@pytest.mark.parametrize("where", ["PAIRS", "EXTRAS"])
def test_a_pair_the_owner_gives_is_unofficial_wherever_it_is_written(ahead, monkeypatch, where):
    mine = {"asked": OPENS.isoformat(), "games": GAMES[::-1]}
    monkeypatch.setattr(O, where, {DAY: mine})
    assert O.pair(DAY) is None and O.extra(DAY) == mine and O.extra_days() == [DAY] and D.pool_of(DAY) == "every_league"
    ahead["pick"](OPENS + E.WAIT)
    assert O.by(DAY) == "V65" and O.pair(DAY) != mine and O.extra(DAY) == mine
    assert ahead["pick"](OPENS + 5*HOUR)["metrics"]["days"] == {DAY: "named"}                  # it never replaces V65's pair
    both = {**mine, "asked": (OPENS + HOUR).isoformat()}
    monkeypatch.setattr(O, "EXTRAS" if where == "PAIRS" else "PAIRS", {DAY: both})
    assert O.extra(DAY) == both                                                               # the later of two


def test_earlier_days_keep_the_owners_official_pair():
    assert E.FIRST == "2026-12-30" and max(O.PAIRS) < E.FIRST, "V65 alone chooses the official pair now: put the owner's matches into EXTRAS"
    assert O.by("2026-12-29") == O.by("2026-12-28") == "owner" and O.pair("2026-12-28") == O.PAIRS["2026-12-28"] and O.floor("2026-12-29") == 0.
    assert O.extra("2026-12-29") == O.EXTRAS["2026-12-29"]


def _start(state):
    folder = D.folder(state["root"])
    v65.start(state["root"], folder, OPENS)
    v63.registration(folder, OPENS)
    state["pick"](OPENS + E.WAIT)


def test_the_scores_lock_at_midnight_with_the_prices_of_that_moment(ahead):
    _start(ahead)
    assert ahead["run"](MIDNIGHT - MIN)["status"] == "waiting" and ahead["run"](MIDNIGHT)["status"] == "saved"
    rec = read(D.folder(ahead["root"]) / "decisions" / f"{DAY}.json")
    assert rec["version"] == v65.NAMED and rec["prediction_engine"] == "V65" and [x["fixture"]["fixture_id"] for x in rec["legs"]] == ["5", "6"]
    assert rec["owner_pair"]["by"] == "V65" and rec["owner_pair"]["nomination"] == read(ahead["path"])["record_sha256"] and rec["coverage"] >= .05
    assert D.validate(ahead["root"], rec, DAY, None, MIDNIGHT) and site.named_by(DAY, rec) == "V65"
    # Nothing written later can take the name from a decision that was made with it.
    put(ahead["path"].with_name(f"{DAY}.withdrawn.json"), {"reason": "late"})
    put(ahead["root"] / "v65/early.json", {"mode": "off"})
    assert O.by(DAY) == "V65" and D.validate(ahead["root"], rec, DAY, None, MIDNIGHT)
    page = M._v56_doubles(ahead["root"], MIDNIGHT + MIN, {}, D.V, big)[DAY]
    assert page["locked"] and page["standing"]["pool"] == M.NAMED_POOLS["V65"] and page["standing"]["made"]["issued_by"] == "V65"
    assert ahead["pick"](MIDNIGHT + 5*MIN)["metrics"]["days"].get(DAY) is None             # decided: left alone


def test_a_changed_or_foreign_name_makes_the_lock_invalid(ahead):
    _start(ahead)
    ahead["run"](MIDNIGHT)
    rec = read(D.folder(ahead["root"]) / "decisions" / f"{DAY}.json")
    saved = read(ahead["path"])
    put(ahead["path"], {**saved, "asked": OPENS.isoformat()})                               # no longer its own seal
    assert O.pair(DAY) is None and not D.validate(ahead["root"], rec, DAY, None, MIDNIGHT)
    body = {k: v for k, v in saved.items() if k != "record_sha256"}
    put(ahead["path"], sealed({**body, "games": body["games"][::-1]}))                      # another sealed name
    assert O.pair(DAY) is None and not D.validate(ahead["root"], rec, DAY, None, MIDNIGHT)


def test_five_lines_below_the_floor_are_not_locked(ahead, monkeypatch):
    _start(ahead)
    monkeypatch.setattr(O, "floor", lambda day: .99)
    out = ahead["run"](MIDNIGHT)
    assert out["status"] == "waiting" and "the least is 99%" in out["reason"]
    assert not (D.folder(ahead["root"]) / "decisions" / f"{DAY}.json").exists()


@pytest.mark.parametrize("what,reason", [("off", "postponed or called off"), ("moved", "has moved to another day"), ("deadline", "before the deadline")])
def test_a_name_that_cannot_lock_goes_back_to_the_automatic_rule(ahead, monkeypatch, what, reason):
    _start(ahead)
    at = OPENS + 6*HOUR
    if what == "off":
        ahead["fixtures"][0]["status"] = "PST"
    elif what == "moved":
        gone = ahead["fixtures"].pop(0)
        import v62_official
        monkeypatch.setattr(v62_official, "newest_rows", lambda root: {"5": ({**gone, "kickoff_utc": (KO + 48*HOUR).isoformat()}, at)})
    else:
        at = KO - 19*MIN
        assert ahead["pick"](KO - 21*MIN)["metrics"]["days"][DAY] == "named"
    assert ahead["pick"](at)["metrics"]["days"] .get(DAY) == "withdrawn"
    gone = read(ahead["path"].with_name(f"{DAY}.withdrawn.json"))
    assert reason in gone["reason"] and gone["record_sha256"] and any(i["code"] == "v65_early" for i in ahead["ctx"].found)
    assert O.pair(DAY) is None and not O.early(DAY) and D.pool_of(DAY) == "every_league" and D.allowed({"fixture_id": "1"}, DAY)
    assert ahead["pick"](at + 5*MIN)["metrics"]["days"][DAY] == "withdrawn" and not ahead["ctx"].found      # said once, never named again
    assert E.about(ahead["root"], DAY)["state"] == "withdrawn"


def test_a_damaged_name_is_reported_and_taken_back(ahead):
    _start(ahead)
    put(ahead["path"], {**read(ahead["path"]), "coverage": .9})
    assert ahead["pick"](OPENS + 5*HOUR)["metrics"]["days"][DAY] == "withdrawn" and "damaged" in ahead["ctx"].found[0]["text"]
    assert O.pair(DAY) is None and E.preview(ahead["root"], DAY) is None


def test_a_match_listed_twice_is_tried_again_not_taken_back(ahead):
    _start(ahead)
    ahead["fixtures"].append({**ahead["fixtures"][0], "fixture_id": "9"})
    assert ahead["pick"](OPENS + 5*HOUR)["metrics"]["days"][DAY] == "named" and O.pair(DAY)


@pytest.mark.parametrize("how", ["file", "variable", "engine"])
def test_switched_off_it_gives_the_day_back(ahead, how):
    _start(ahead)
    env = {"variable": {"V65_EARLY": "off"}, "engine": {"V65_ENGINE": "off"}}.get(how)
    if how == "file":
        put(ahead["root"] / "v65/early.json", {"mode": "off", "approved_by_owner": "2026-12-28"})
        assert O.pair(DAY) is None
    ahead["pick"](OPENS + 5*HOUR, env)
    assert O.pair(DAY) is None and "switched off" in read(ahead["path"].with_name(f"{DAY}.withdrawn.json"))["reason"]
    assert "switched off" in ahead["pick"](OPENS + 6*HOUR, env)["summary"]


def test_the_page_says_named_and_not_locked(ahead):
    assert DAY not in M._v56_doubles(ahead["root"], OPENS + HOUR, {}, D.V, big)            # two days ahead: shown once it is named
    comparing = M._v56_doubles(ahead["root"], OPENS + 7*HOUR, {}, D.V, big)[DAY]
    assert comparing["ahead"]["state"] == "comparing" and not comparing["lines"]
    _start(ahead)
    ahead["clock"]["now"] = at = OPENS + 4*HOUR
    page = M._v56_doubles(ahead["root"], at, {}, D.V, big)[DAY]
    assert not page["locked"] and page["named_by"] == "V65" and page["ahead"]["state"] == "named" and page["ahead"]["listed"] == 40 and len(page["lines"]) == 5
    assert page["named"]["by"] == "V65" and "V65 has named the two matches" in page["named"]["note"] and [g["id"] for g in page["games"]] == ["5", "6"]
    assert page["engine"] == "V65" and page["preview_only"]
    assert json.loads(json.dumps(page))
    text = (Path(M.__file__).parent / "matchday_web/app.js").read_text(encoding="utf-8")
    assert "Named a day ahead by V65" in text and "not a promise" in text


def test_the_agents_treat_it_as_a_named_pair(ahead):
    _start(ahead)
    ctx = context(ahead["root"], OPENS + 4*HOUR, agent="zz-data")
    assert "saved, not locked" in diagnosis.named_pair(ctx)["summary"]
    assert tools.big_five_pending(ahead["root"], ahead["fixtures"][0]) and not tools.big_five_pending(ahead["root"], {**ahead["fixtures"][0], "home_team_id": "77"})
    assert tools.big_five_window_open(ahead["root"], MIDNIGHT + MIN)


# ------------------------------------------------------------------ prices a day earlier

def _listed(root, rows):
    for date in {r["kickoff_utc"][:10] for r in rows}:
        put(root / V.OUT_NAME / "fixtures" / f"{date}.json", {"date": date, "fetched_at_utc": (OPENS - HOUR).isoformat(), "fixtures": [r for r in rows if r["kickoff_utc"][:10] == date]})


def _row(i, lg, ko, **more):
    return {"fixture_id": str(i), "kickoff_utc": ko.isoformat(), "league_id": lg, "league": f"League {lg}", "country": "X", "season": 2026, "status": "NS",
            "home_team": f"H{i}", "home_team_id": str(2*i), "away_team": f"A{i}", "away_team_id": str(2*i + 1), **more}


def test_prices_are_asked_once_per_league_page_and_only_while_a_day_is_due(ahead):
    root = ahead["root"]
    _listed(root, [_row(1, 10, KO), _row(2, 10, KO + HOUR), _row(3, 11, KO), _row(4, 12, KO, league="Women League"), _row(5, 13, KO, status="PST"),
                   _row(6, 14, KO + 24*HOUR), _row(7, 15, KO, season=None)])
    put(root / V.OUT_NAME / "league_profile.json", {"leagues": {"11": {"mean_top_score_probability": .2}, "10": {"mean_top_score_probability": .1}}})
    sent, seen = [], set()

    def fetch(query, rows):
        sent.append((query["league"], len(rows)))
        seen.add(query["league"])
        return True
    asked = lambda q: q["league"] in seen                                                  # noqa: E731
    assert E.collect(root, OPENS - 2*HOUR, fetch, asked, 100) == {} and not sent
    note = E.collect(root, OPENS, fetch, asked, 1)
    assert sent == [(11, 1)] and note == {"day": DAY, "at": OPENS.isoformat(), "asked": 1, "left": 1, "allowance_used": True}
    assert E.collected(root, OPENS + MIN, DAY)                                             # nothing left to spend: do not wait for more
    note = E.collect(root, OPENS + 5*MIN, fetch, asked, 100)
    assert sent == [(11, 1), (10, 2)] and note["left"] == 0 and E.collected(root, OPENS + 10*MIN, DAY)
    E.collect(root, OPENS + 10*MIN, fetch, asked, 100)
    assert len(sent) == 2                                                                  # never the same page again
    assert E.collect(root, OPENS + E.WAIT, fetch, asked, 100) == {}
    put(root / "v65/early.json", {"mode": "off"})
    assert E.price_targets(root, OPENS) == (None, []) and E.list_horizon(root, OPENS) == 30*HOUR


def test_a_capture_from_before_the_range_leaves_the_ordinary_one_in_place(tmp_path):
    out, f = tmp_path / V.OUT_NAME, {"fixture_id": "1", "kickoff_utc": KO.isoformat()}
    put(out / "odds/1/a.json", {"observed_at_utc": (KO - 45*HOUR).isoformat()})
    assert V._priced_recently(out, f, KO - 40*HOUR) and not V._priced_recently(out, f, KO - 29*HOUR)
    put(out / "odds/1/b.json", {"observed_at_utc": (KO - 29*HOUR).isoformat()})
    assert V._priced_recently(out, f, KO - 15*HOUR) and not V._priced_recently(out, f, KO - 9*HOUR)


def test_the_live_loop_collects_ahead_inside_its_budget(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "FIRST", DAY)
    monkeypatch.setattr(O, "PAIRS", {})
    put(tmp_path / "v65/early.json", {"mode": "on", "approved_by_owner": "2026-12-28"})
    ko, asked = KO, []

    def item(i, league):
        return {"fixture": {"id": i, "date": ko.isoformat(), "status": {"short": "NS"}}, "league": {"id": league, "name": f"League {league}", "country": "X", "season": 2026},
                "teams": {"home": {"id": 2*i, "name": f"H{i}"}, "away": {"id": 2*i + 1, "name": f"A{i}"}}, "goals": {}, "score": {"fulltime": {"home": None, "away": None}}}

    def request(key, endpoint, params, **_):
        asked.append((endpoint, dict(params)))
        rows = [item(i, 39) for i in (1, 2)] if endpoint == "/fixtures" and params.get("date") == ko.date().isoformat() else []
        return {"data": rows, "metadata": {"fetched_at_utc": OPENS.isoformat()}}
    report = V.capture_odds(root=tmp_path, now=OPENS, api_key="k", environ={"V47_ARCHIVE": "false"}, request=request)
    assert not report["errors"] and report["ahead"]["day"] == DAY and report["ahead"]["asked"] == 1
    assert [p for e, p in asked if e == "/odds"] == [{"league": 39, "season": 2026, "date": ko.date().isoformat()}]
    used = json.loads((tmp_path / V.OUT_NAME / "requests" / f"{OPENS.date()}.json").read_text())
    assert used["by_kind"]["ahead"] == 1
    monkeypatch.setattr(E, "collect", lambda *a: 1/0)
    assert V.capture_odds(root=tmp_path, now=OPENS + 5*MIN, api_key="k", environ={"V47_ARCHIVE": "false"}, request=request)["status"] == "ok"


def test_the_archive_keeps_every_name():
    from archive_tools import history, integrity
    path = f"data/zz_agents/v65/nominations/{DAY}.json"
    assert integrity.LOCKED.match(path) and "nominations" in Path(history.__file__).read_text(encoding="utf-8")
    assert ("zz-pairs", "early_pick") in tools.TIMEOUTS and W.refresh_fixture_lists.__defaults__[-1] == 30*HOUR
