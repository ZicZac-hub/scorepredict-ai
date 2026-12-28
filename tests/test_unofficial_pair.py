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
