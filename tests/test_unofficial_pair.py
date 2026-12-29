"""The second pair the owner follows (24 Dec 2026): same rules, separate record, never official."""
import json
from datetime import timedelta
from types import SimpleNamespace

import pytest

import matchday_site as M
import unofficial_pair as U
import v57_big_five as D
import v59_owner_pair as O
import v61_owner_lock as L
import zz_agent_watch as watch
from test_v61_owner_lock import DAY, GAMES, KO, MIDNIGHT, MIN, base, named  # noqa: F401
from test_zz_agent_v57 import context

pytestmark = pytest.mark.v56_site
CHOSEN = {"asked": (MIDNIGHT - timedelta(hours=5)).isoformat(), "games": GAMES}


@pytest.fixture
def extra(named, monkeypatch):                                                        # noqa: F811
    """The same two matches, now named as the unofficial pair only."""
    asked, fixtures = [], named["fixtures"]
    rows = L.rows
    monkeypatch.setattr(O, "PAIRS", {})
    monkeypatch.setattr(O, "EXTRAS", {DAY: CHOSEN})
    monkeypatch.setattr(O, "EXTRAS_2", {})
    monkeypatch.setattr(O, "listed", lambda root, day, found=None: fixtures if day == DAY and found else [])
    monkeypatch.setattr(L, "rows", lambda root, now, day, found=None: asked.append(found) or rows(root, now, day))
    monkeypatch.setattr(U.official, "sources_problem", lambda root, leg, cutoff: None)

    def lock(now):
        named["clock"]["now"] = now
        return U.lock(context(named["root"], now))
    named.update(lock=lock, asked=asked)
    return named


def saved(root):
    return base.read(U.path_of(root, DAY))


def test_it_locks_in_the_same_window_and_is_written_once(extra):
    assert extra["lock"](MIDNIGHT - MIN)[0]["state"] == "waiting" and saved(extra["root"]) is None
    assert extra["lock"](MIDNIGHT) == [{"day": DAY, "state": "locked"}]
    rec = saved(extra["root"])
    assert rec["official"] is False and rec["research_only"] is True and len(rec["lines"]) == 5
    assert U.valid(rec, DAY) and extra["asked"] == [CHOSEN]
    assert abs(sum(rec["chances"]) - rec["coverage"]) < 1e-5
    extra["updated"] = MIDNIGHT + 60*MIN
    extra["lock"](MIDNIGHT + 90*MIN)
    assert saved(extra["root"]) == rec


def test_old_prices_or_a_passed_deadline_lock_nothing(extra):
    extra["updated"] = MIDNIGHT - 361*MIN
    assert extra["lock"](MIDNIGHT)[0]["state"] == "waiting"
    assert extra["lock"](KO - 19*MIN)[0]["state"] == "closed"
    assert saved(extra["root"]) is None
    assert U.view(extra["root"], KO, DAY, {})["state"] == "closed"


def test_it_never_reaches_an_official_record(extra):
    extra["lock"](MIDNIGHT)
    root = extra["root"]
    assert not (D.folder(root) / "decisions").exists()
    assert D.audit(context(root, MIDNIGHT))["metrics"]["verified"] == 0
    assert D.audit(context(root, MIDNIGHT))["metrics"]["pending"] == 0
    assert O.pair(DAY) is None and O.record(DAY) is None
    assert not O.matches(extra["fixtures"][0]) and O.wanted(extra["fixtures"][0])
    # The publisher treats it like every other record made once.
    assert [p.name for p in watch.write_once(root / "zz_agents") if "unofficial_pairs" in p.parts] == [DAY + ".json"]


def test_a_changed_record_is_refused(extra):
    extra["lock"](MIDNIGHT)
    path = U.path_of(extra["root"], DAY)
    for change in ({"official": True}, {"lines": [["0-0", "0-0"]]*5}, {"issued": (KO - MIN).isoformat()}):
        rec = {k: v for k, v in saved(extra["root"]).items() if k != "record_sha256"}
        assert not U.valid(base.seal({**rec, **change}), DAY)
    path.write_text(json.dumps({**saved(extra["root"]), "coverage": .9}))
    assert U.view(extra["root"], MIDNIGHT, DAY, {})["state"] == "invalid"
    assert extra["lock"](MIDNIGHT + MIN)[0]["state"] == "invalid"


@pytest.mark.parametrize("hit", [True, False])
def test_the_result_is_graded_apart(extra, monkeypatch, hit):
    extra["lock"](MIDNIGHT)
    line = saved(extra["root"])["lines"][2] if hit else ["7-0", "0-7"]
    scores = iter(line)
    monkeypatch.setattr(U.settle, "leg_state", lambda *a: {"state": "verified", "score": next(scores), "reason": "final"})
    out = U.view(extra["root"], KO + timedelta(hours=5), DAY, {})
    assert (out["state"], out["won"], out["scores"]) == ("verified", hit, line)


def test_the_page_calls_it_unofficial(extra):
    extra["lock"](MIDNIGHT)
    row, = M._unofficial(extra["root"], MIDNIGHT, {})
    assert row["state"] == "locked" and len(row["lines"]) == 5 and "version" not in row
    script = (M.Path(M.__file__).parent / "matchday_web" / "app.js").read_text(encoding="utf-8")
    assert "Not the official pick, which V65 chooses alone. It never counts in the official record." in script


def test_prices_continue_after_the_official_lock(extra, monkeypatch):
    """The official pair locks an hour earlier; the unofficial one still needs fresh prices then."""
    import v51_sources as S
    seen = []
    monkeypatch.setattr(O, "fixtures", lambda root, now, day, found=None: extra["fixtures"] if day == DAY and found else [])
    monkeypatch.setattr(O, "_last_request", lambda root, fid: (None, False))
    monkeypatch.setattr(O, "_newest_update", lambda *a: None)
    monkeypatch.setattr(O, "_note", lambda *a, **k: None)
    monkeypatch.setattr(S, "refresh_odds", lambda root, api, f, now: seen.append(f["fixture_id"]) or True)
    monkeypatch.setattr(S, "collect_leg", lambda *a, **k: {"new_lists": 0, "new_parts": []})
    official = D.folder(extra["root"]) / "decisions" / (DAY + ".json")
    official.parent.mkdir(parents=True, exist_ok=True)
    official.write_text("{}")
    api = SimpleNamespace(ready=True, calls=0, priority=False)
    assert O.prepare(extra["root"], MIDNIGHT - 30*MIN, api)["named"] == 2 and seen == ["5", "6"]
    extra["lock"](MIDNIGHT)
    assert O.prepare(extra["root"], MIDNIGHT + 5*MIN, api)["named"] == 0


def test_the_two_pairs_of_christmas_day():
    names = lambda found: [g["home_team"] for g in found["games"]]             # noqa: E731
    assert names(O.pair("2026-12-25")) == ["Olympique Béja", "Al Ittihad"]
    assert names(O.extra("2026-12-25")) == ["Göztepe", "Beşiktaş"]
    first = O._utc("2026-12-24T13:00:00Z")
    assert O.lock_opens("2026-12-25", first).isoformat() == "2026-12-24T12:00:00+00:00"


def test_the_two_pairs_of_boxing_day():
    """The owner changed the official choice at 17:19 Sydney on 25 Dec, before any lock. The first one stays, unofficial."""
    day, names = "2026-12-26", lambda found: [g["home_team"] for g in found["games"]]             # noqa: E731
    assert names(O.pair(day)) == ["Al Nasr", "Kawkab Marrakech"] and names(O.extra(day)) == ["CA Bizertin", "Stade Tunisien"]
    assert O.lock_opens(day, O._utc("2026-12-25T15:45:00Z")).isoformat() == "2026-12-25T13:00:00+00:00"
    assert O.lock_opens(day, O._utc("2026-12-25T13:00:00Z"), O.extra(day)).isoformat() == "2026-12-25T12:00:00+00:00"


# ------------------------------------------------------------------ two pairs a day, with the official pair's share of the work

SECOND = "unofficial_2"


@pytest.fixture
def both(extra, monkeypatch):
    """The same two matches named as both unofficial pairs of the day."""
    monkeypatch.setattr(O, "EXTRAS_2", {DAY: {**CHOSEN, "asked": (MIDNIGHT - timedelta(hours=4)).isoformat()}})
    return extra


def test_the_second_pair_has_its_own_record_and_grade(both):
    import hit_miss as H
    assert both["lock"](MIDNIGHT) == [{"day": DAY, "state": "locked"}, {"day": DAY, "track": SECOND, "state": "locked"}]
    root = both["root"]
    first, second = saved(root), base.read(U.path_of(root, DAY, SECOND))
    assert U.valid(first, DAY, root) and U.valid(second, DAY, root, SECOND)
    assert not U.valid(second, DAY, root) and not U.valid(first, DAY, root, SECOND)              # neither may stand in for the other
    assert [p.parent.parent.name for p in (U.path_of(root, DAY), U.path_of(root, DAY, SECOND))] == ["unofficial_pairs", "unofficial_pairs_2"]
    kept = H.update(context(root, MIDNIGHT + MIN))
    assert kept["unofficial"]["PENDING"] == kept[SECOND]["PENDING"] == 1 and kept["official"]["PENDING"] == 0 and not kept["not_saved"]
    assert {r.split(",")[1] for r in (H.folder(root) / "record.csv").read_text().splitlines()[1:]} == {"unofficial", SECOND}
    assert [r["track"] for r in M._unofficial(root, MIDNIGHT, {})] == ["unofficial", SECOND]
    assert {(t, n) for t, n in watch.made(root)} == {("unofficial", DAY + ".json"), (SECOND, DAY + ".json")}


def test_one_pair_that_fails_never_stops_the_other(both, monkeypatch):
    scan = L.scan
    monkeypatch.setattr(U.midnight, "scan", lambda root, now, day, found: 1/0 if found == O.EXTRAS[DAY] else scan(root, now, day, found))
    rows = both["lock"](MIDNIGHT)
    assert rows[0] == {"day": DAY, "state": "error", "reason": "ZeroDivisionError"} and rows[1]["state"] == "locked"
    assert saved(both["root"]) is None


def test_the_agents_review_a_preview_and_the_lock_replaces_it(both, monkeypatch):
    import zz_agent_v65 as Z
    root, at = both["root"], MIDNIGHT - 3*60*MIN
    monkeypatch.setattr(U.v65, "active", lambda *a: {"record_sha256": "x"})
    monkeypatch.setattr(U.v65, "weights", lambda root: {"mode": "baseline", "form": "linear", "weights": {"v63": .65, "v64": .35}})
    monkeypatch.setattr(U.v65, "answers_for", lambda second, legs, leagues: [(None, "no answer")]*2)
    monkeypatch.setattr(U.v65, "league_ids", lambda *a: {})
    monkeypatch.setattr(O, "days_ahead", lambda now: [DAY])
    monkeypatch.setattr(O, "readiness", lambda *a: [{"state": "too_old", "text": "Prices are old"}])
    both["clock"]["now"], both["updated"] = at, at
    rows = U.preview(context(root, at))
    assert [(r["track"], r["state"], len(r.get("lines", ()))) for r in rows] == [("unofficial", "preview only", 5), (SECOND, "preview only", 5)]
    seen = Z.sets(root, at + MIN)
    assert [(s["track"], s["locked"], len(s["lines"])) for s in seen] == [("unofficial", False, 5), (SECOND, False, 5)]
    shown = U.view(root, at + MIN, DAY, {}, SECOND)
    assert shown["state"] == "waiting" and shown["provisional"] and len(shown["lines"]) == 5 and shown["problems"] == ["Prices are old"]
    assert not U.path_of(root, DAY).exists() and U.open_preview(root, "unofficial", at + 91*MIN) is None      # it runs out with its prices
    path = U._preview_path(root, SECOND)
    good = path.read_text()
    path.write_text(json.dumps({**json.loads(good), "coverage": .9}))
    assert U.open_preview(root, SECOND, at + MIN) is None                                                      # changed: shown nowhere
    path.write_text(good)
    write = U.path_of(root, DAY, SECOND)
    write.parent.mkdir(parents=True)
    write.write_text("{}")
    assert [s["track"] for s in Z.sets(root, at + MIN)] == ["unofficial"]                                      # decided: no preview any more


def test_every_pair_gets_its_prices_and_a_turn_in_one_cycle(tmp_path, monkeypatch):
    import v51_sources as S
    now = KO - timedelta(hours=9)
    game = lambda i: {"fixture_id": str(i), "home_team": f"H{i}", "away_team": f"A{i}", "home_team_id": str(2*i), "away_team_id": str(2*i + 1),      # noqa: E731
                      "kickoff_utc": KO.isoformat(), "league_id": 1}
    pools = {"official": [game(1), game(2)], "unofficial": [game(3), game(4)], SECOND: [game(5), game(6)]}
    named = {t: {"asked": (now - 60*MIN).isoformat(), "games": (), "track": t} for t in pools}
    monkeypatch.setattr(O, "PAIRS", {DAY: named["official"]})
    monkeypatch.setattr(O, "EXTRAS", {DAY: named["unofficial"]})
    monkeypatch.setattr(O, "EXTRAS_2", {DAY: named[SECOND]})
    monkeypatch.setattr(O, "days_ahead", lambda at: [DAY])
    monkeypatch.setattr(O, "fixtures", lambda root, at, day, found=None: pools[(found or named["official"])["track"]])
    monkeypatch.setattr(O, "first_kickoff", lambda root, day, found=None: KO)
    prices, turns, compared = [], [], []
    monkeypatch.setattr(S, "refresh_odds", lambda root, api, f, at: prices.append(f["fixture_id"]) or True)
    monkeypatch.setattr(S, "collect_leg", lambda root, f, at, **k: turns.append(f["fixture_id"]) or {"new_lists": 0, "new_parts": []})
    api = SimpleNamespace(ready=True, calls=0, priority=False)
    assert O.prepare(tmp_path, now, api)["named"] == 6
    assert prices == ["1", "2", "3", "4", "5", "6"] and turns == ["1", "3", "5"] and api.priority is False
    O.prepare(tmp_path, now + 5*MIN, api)
    assert turns[3:] == ["2", "4", "6"]
    # After the locks every pair is compared once more, never from the reserve.
    monkeypatch.setattr(O, "after_lock", lambda root, at, api, games, log=None: compared.append((games[0]["fixture_id"], api.priority)) or {"lineups": 1, "prices": 1})
    for sub in ("exact_five_big", "unofficial_pairs", "unofficial_pairs_2"):
        path = tmp_path / "zz_agents" / sub / "decisions" / (DAY + ".json")
        path.parent.mkdir(parents=True)
        path.write_text("{}")
    got = O.prepare(tmp_path, now + 10*MIN, api)
    assert got["named"] == 0 and got["after_lock"] == {"lineups": 3, "prices": 3} and compared == [("1", False), ("3", False), ("5", False)]


def test_the_lock_of_every_pair_is_watched(both, monkeypatch):
    root = both["root"]
    monkeypatch.setattr(O, "days_ahead", lambda now: [DAY])
    opens, closes, first, day, track = watch.next_window(root, MIDNIGHT - 15*MIN)
    assert (opens, closes, first, day, track) == (MIDNIGHT, MIDNIGHT + watch.STAY, KO, DAY, "unofficial")
    clock, sent = {"now": MIDNIGHT - 15*MIN}, []

    def sleep(seconds):
        clock["now"] += timedelta(seconds=seconds)

    def one(root):                                                                      # the second pair locks first
        track = SECOND if not U.path_of(root, DAY, SECOND).exists() else "unofficial"
        path = U.path_of(root, DAY, track)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}")
        return True
    monkeypatch.setattr(U, "valid", lambda rec, day, root=None, track="unofficial": True)
    out = watch.watch(root, clock=lambda: clock["now"], sleep=sleep, refresh=lambda: None, ask=one, confirm=lambda root: None,
                      publish=lambda root: sent.append(len(watch.made(root))) or True)
    assert out["track"] == "unofficial" and out["locked"] and sent[0] == 1 and len(sent) == 3
    assert watch.next_window(root, MIDNIGHT + MIN) is None


def test_the_outside_panel_takes_the_next_pair_when_one_is_answered():
    import llm_research_panel as P
    import zz_agent_shadow as shadow
    pairs = [([{"fixture_id": "1"}, {"fixture_id": "2"}], {"kind": "official preview"}), ([{"fixture_id": "3"}, {"fixture_id": "4"}], {"kind": "unofficial preview"})]
    row = lambda i: {"provider": "API-Football", "fixture_id": str(i)}                                                                             # noqa: E731
    with pytest.MonkeyPatch.context() as m:
        m.setattr(shadow, "open_pairs", lambda root, now: pairs)
        m.setattr(P, "_shared_pair", lambda clock, rows, frozen, slots, targets, bound:
                  ([], {"state": "pair_not_eligible_or_already_frozen", "bound_to": bound}) if ("API-Football", targets[0]["fixture_id"]) in frozen else ([row(targets[0]["fixture_id"])], {"bound_to": bound}))
        assert P.shared_pair(None, None, {}, set(), 2)[1]["bound_to"]["kind"] == "official preview"
        assert P.shared_pair(None, None, {}, {("API-Football", "1")}, 2)[1]["bound_to"]["kind"] == "unofficial preview"
        rows, status = P.shared_pair(None, None, {}, {("API-Football", "1"), ("API-Football", "3")}, 2)
        assert rows == [] and status["bound_to"]["kind"] == "official preview"


def test_the_pairs_of_30_december():
    names = lambda found: [g["home_team"] for g in found["games"]]             # noqa: E731
    day = "2026-12-30"
    assert [(t, names(f)) for t, f in O.extras(day)] == [("unofficial", ["ASM Oran", "Masr"]), (SECOND, ["Hull City", "Tottenham"])]
    assert [t for t, _ in O.locking(day)][-2:] == ["unofficial", SECOND]
    assert O.lock_opens(day, O._utc("2026-12-29T19:30:00Z"), O.extra(day, SECOND)).isoformat() == "2026-12-29T13:00:00+00:00"
