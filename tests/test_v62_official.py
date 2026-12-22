"""Official decisions: the fixture as it is now, one winner, honest states, reproducible legs (23 Dec 2026)."""
from datetime import timedelta
import hashlib
import json
import subprocess

import pytest

import v59_owner_pair as O
import v61_owner_lock as L
import v62_official as X
import zz_agent_diagnosis as diagnosis
import zz_agent_tools as tools
import zz_agent_watch as W
from test_v61_owner_lock import DAY, GAMES, KO, MIDNIGHT, MIN, D, base, context, decision, named, shown  # noqa: F401
from test_zz_agent_v57 import PROBS
from zz_agent_tools import read, write

pytestmark = pytest.mark.v56_site
SEC = timedelta(seconds=1)
PATH = "zz_agents/exact_five_big/decisions/" + DAY + ".json"


def resealed(rec, **change):
    return base.seal({k: v for k, v in {**rec, **change}.items() if k != "record_sha256"})


def with_leg(rec, i, game=None, **change):
    """The record with leg ``i`` (and its match forecast) changed and everything sealed again."""
    legs, games = [dict(x) for x in rec["legs"]], list(rec["games"])
    if game:
        games[i] = resealed(games[i], **game)
        legs[i]["source"] = games[i]["record_sha256"]
    legs[i].update(change)
    return resealed(rec, legs=legs, games=games)


# ------------------------------------------------------------------ the fixture as it is now

def test_a_valid_candidate_is_refused_once_its_fixture_is_not(named, monkeypatch):
    first, second = named["fixtures"]
    everything = []
    monkeypatch.setattr(X, "newest_rows", lambda root: {f["fixture_id"]: (f, MIDNIGHT) for f in everything})
    swap = {"home_team_id": "13", "away_team_id": "12", "home_team": "Team 13", "away_team": "Team 12"}
    cases = {
        "postponed": ([first, {**second, "status": "PST"}], [], "postponed or called off"),
        "cancelled": ([first, {**second, "status": "CANC"}], [], "postponed or called off"),
        "abandoned": ([{**first, "status": "ABD"}, second], [], "postponed or called off"),
        "awarded": ([{**first, "status": "AWD"}, second], [], "postponed or called off"),
        "walkover": ([{**first, "status": "WO"}, second], [], "postponed or called off"),
        "twice": ([first, second, {**second, "fixture_id": "9"}], [], "listed 2 times"),
        "started": ([{**first, "status": "1H"}, second], [], "already started"),
        "missing": ([first], [], "not in the fixture list"),
        "swapped": ([first], [{**second, **swap}], "other way round"),
        "moved": ([first], [{**second, "kickoff_utc": (KO + timedelta(days=2)).isoformat()}], "moved to another day"),
    }
    for name, (rows, other, words) in cases.items():
        monkeypatch.setattr(O, "listed", lambda root, day, rows=rows: rows if day == DAY else [])
        everything[:] = rows + other
        out = named["run"](MIDNIGHT)
        assert out["status"] == "waiting" and out["retry"] and words in out["reason"], name
        assert not decision(named["root"]), name                       # never another match instead
    # One called-off entry beside one active fixture of the same match is still exactly one match.
    monkeypatch.setattr(O, "listed", lambda root, day: [first, second, {**second, "fixture_id": "9", "status": "PST"}] if day == DAY else [])
    assert named["run"](MIDNIGHT)["status"] == "saved"


def test_a_recorded_void_beats_an_old_list(named):
    write(named["root"] / "v47_pro_five/void/6.json", {"provider": "API-Football", "fixture_id": "6", "status": "PST",
          "original_kickoff_utc": named["fixtures"][1]["kickoff_utc"], "recorded_at_utc": (MIDNIGHT - MIN).isoformat()})
    assert "called off" in named["run"](MIDNIGHT)["reason"]
    ctx = context(named["root"], MIDNIGHT - timedelta(hours=9), agent="zz-data")
    named["clock"]["now"] = ctx.now
    diagnosis.named_pair(ctx)
    assert not ctx.found                                               # not recorded yet at that time
    late = context(named["root"], MIDNIGHT, agent="zz-data")
    named["clock"]["now"] = MIDNIGHT
    diagnosis.named_pair(late)
    assert {i["level"] for i in late.found} == {"fail"}


def test_the_newest_list_counts_not_the_latest_date(tmp_path):
    row = {"fixture_id": "7", "home_team_id": "1", "away_team_id": "2", "status": "NS"}
    for date, at, ko in (("2026-12-25", MIDNIGHT, KO), ("2026-12-26", MIDNIGHT - timedelta(hours=5), KO + timedelta(days=1))):
        write(tmp_path / f"v47_pro_five/fixtures/{date}.json", {"date": date, "fetched_at_utc": at.isoformat(),
              "fixtures": [{**row, "kickoff_utc": ko.isoformat()}]})
    assert X.newest_rows(tmp_path)["7"][0]["kickoff_utc"] == KO.isoformat()
    fixture = {**row, "kickoff_utc": KO.isoformat()}
    assert X.fixture_problem(tmp_path, fixture, MIDNIGHT) is None
    assert "kick-off has changed" in X.fixture_problem(tmp_path, {**fixture, "kickoff_utc": (KO + 6*MIN).isoformat()}, MIDNIGHT)
    assert "other teams" in X.fixture_problem(tmp_path, {**fixture, "home_team_id": "2", "away_team_id": "1"}, MIDNIGHT)
    assert X.fixture_problem(tmp_path, {**fixture, "fixture_id": "8"}, MIDNIGHT) is None      # a league outside the lists


def test_the_candidate_comes_from_the_listed_kickoff_and_accepted_prices(named, monkeypatch):
    import v47_worldwide as W47
    monkeypatch.undo()
    root, listed = named["root"], [dict(f, provider="API-Football") for f in named["fixtures"]]
    monkeypatch.setattr(O, "PAIRS", {DAY: {"asked": MIDNIGHT.isoformat(), "games": GAMES}})
    monkeypatch.setattr(O, "listed", lambda *_: listed)
    plain = {f["fixture_id"]: {**f, "model_key": "market_only", "captured_at_utc": MIDNIGHT.isoformat()} for f in listed}
    stale = {**plain["6"], "kickoff_utc": (KO - 60*MIN).isoformat(), "model_key": "old"}
    monkeypatch.setattr(base.V, "latest_forecasts", lambda *a, **k: {"5": {**plain["5"], "model_key": "v8"}, "6": stale})
    monkeypatch.setattr(W47, "world_forecasts", lambda *a, **k: plain)
    seen = {}
    monkeypatch.setattr(base.V, "candidate", lambda root, f, now, market=None: seen.update({f["fixture_id"]: (f["model_key"], market)})
                        or {"forecast": f, "probs": PROBS})
    monkeypatch.setattr(base.V, "load_quotes", lambda root, fid: [q for name, upd in (("a", 5), ("b", 5), ("c", 5), ("old", 400))
        for q in [{"market": "correct_score_90min", "fixture_id": fid, "kickoff_utc": plain[fid]["kickoff_utc"], "bookmaker": name, "score": s,
                   "updated_at_utc": (MIDNIGHT - upd*MIN).isoformat(), "observed_at_utc": (MIDNIGHT - 2*MIN).isoformat(),
                   "decimal_odds": .9/p} for s, p in PROBS.items()]])
    assert [r["forecast"]["fixture_id"] for r in L.rows(root, MIDNIGHT, DAY)] == ["5", "6"]
    assert seen["5"][0] == "v8" and seen["6"][0] == "market_only"      # the forecast for the old kickoff is superseded
    assert all(sorted(m["bookmakers"]) == ["a", "b", "c"] for _, m in seen.values())


# ------------------------------------------------------------------ when the lock may be made

def test_the_deadline_to_the_second(named):
    named["run"](MIDNIGHT - MIN)
    named["updated"] = KO - 60*MIN
    close = KO - 20*MIN
    out = named["run"](close + SEC)
    assert out["status"] == "closed" and out["retry"] is False and out["phase"] == X.EXPIRED and not decision(named["root"])
    assert not tools.big_five_window_open(named["root"], close + SEC) and tools.big_five_window_open(named["root"], close)
    assert W.next_window(named["root"], close + SEC) is None
    closed = diagnosis.named_pair(context(named["root"], close + SEC, agent="zz-data"))
    assert closed["state"] == "EXPIRED" and "No further try" in closed["summary"]
    assert named["run"](close)["status"] == "saved"


def test_a_worker_that_is_late_writing_does_not_lock(named, monkeypatch):
    named["updated"] = KO - 60*MIN
    monkeypatch.setattr(base, "now_at_write", lambda ctx: KO - 20*MIN + SEC)
    out = named["run"](KO - 21*MIN)
    assert out["status"] == "closed" and not out["retry"] and not decision(named["root"])


def test_the_last_chance_is_watched_without_the_later_match(named):
    """The preview and the frozen games hold neither match here; the fixture list is enough."""
    opens, closes, first, day = W.next_window(named["root"], MIDNIGHT + W.STAY + SEC)
    assert (closes, first, day) == (KO - 20*MIN, KO, DAY) and opens == closes - W.LAST
    assert tools.big_five_window_open(named["root"], KO - 30*MIN)


def test_a_changed_kickoff_moves_the_deadline(named):
    named["fixtures"][0]["kickoff_utc"] = (KO - 120*MIN).isoformat()
    named["updated"] = KO - 180*MIN
    assert named["run"](KO - 139*MIN)["status"] == "closed"
    named["fixtures"][0]["kickoff_utc"] = (KO + 30*MIN).isoformat()
    assert named["run"](KO - 139*MIN)["closes"] == (KO + 10*MIN).isoformat() and decision(named["root"])


def test_midnight_across_the_clock_changes():
    assert O.midnight("2027-04-04").isoformat() == "2027-04-03T13:00:00+00:00"      # the day summer time ends
    assert O.midnight("2027-04-05").isoformat() == "2027-04-04T14:00:00+00:00"
    assert O.midnight("2026-10-04").isoformat() == "2026-10-03T14:00:00+00:00"      # the day it starts
    assert O.midnight("2026-10-05").isoformat() == "2026-10-04T13:00:00+00:00"


# ------------------------------------------------------------------ one winner, and what a file really is

@pytest.mark.parametrize("content", ["{", "[]", "null", '{"status": "frozen"}', '{"status": "frozen", "day": "2026-12-26", "version": "v58-primary-1"}'])
def test_a_damaged_file_is_never_a_lock_and_never_replaced(named, content):
    path = named["root"] / PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    ctx = context(named["root"], MIDNIGHT)
    slate = next(s for s in D.select(ctx)["metrics"]["slates"] if s["day"] == DAY)
    assert slate["status"] == "invalid" and slate["phase"] == X.INVALID and path.read_text() == content
    assert any(i["code"] == "five_record" and i["level"] == "fail" for i in ctx.found)
    data = context(named["root"], MIDNIGHT, agent="zz-data")
    said = diagnosis.named_pair(data)
    assert not said["decided"] and "is locked" not in said["summary"] and data.found[0]["level"] == "fail"
    assert W.decided(named["root"], DAY) and W.lock_state(named["root"], DAY, MIDNIGHT) == X.INVALID
    page = shown(named, MIDNIGHT + MIN)
    assert not page["locked"] and page["status"] == "v56_invalid"


def test_a_skipped_day_is_not_called_locked(named):
    D.select(context(named["root"], MIDNIGHT - timedelta(days=1)))
    D.select(context(named["root"], MIDNIGHT + timedelta(days=1)))
    end = MIDNIGHT + timedelta(days=1)
    assert X.state(named["root"], DAY, end)["state"] == X.SKIPPED and W.lock_state(named["root"], DAY, end) not in W.LOCKED


def test_losing_the_race_to_an_identical_or_a_different_winner(named, monkeypatch):
    named["run"](MIDNIGHT)
    path, rec = named["root"] / PATH, decision(named["root"])
    kept = path.read_bytes()
    valid = lambda r: L.validate(r, DAY, D.folder(named["root"]), KO)  # noqa: E731
    assert X.record_once(path, rec, valid) == "same" and path.read_bytes() == kept
    again = resealed(rec, issued=(MIDNIGHT + SEC).isoformat())
    assert X.record_once(path, again, valid) == "same"                 # the same five lines, a second later
    other = resealed(rec, lines=rec["lines"][::-1])
    assert X.record_once(path, other, valid) == "conflict" and path.read_bytes() == kept
    # The same through the lock itself: another worker saved first, after this one looked.
    ctx = context(named["root"], MIDNIGHT)
    out = L.publishable(ctx, D.folder(named["root"]), DAY, resealed(rec, lines=[["9-9", "9-9"]]*5), lambda r: True)
    assert out["status"] == "conflict" and out["phase"] == X.CONFLICT and ctx.found[0]["code"] == "decision_conflict"
    path.write_text("{")
    assert X.record_once(path, rec, valid) == "invalid" and path.read_text() == "{"


def sh(cwd, *args):
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True).stdout


@pytest.fixture
def two_clones(tmp_path, monkeypatch):
    hub, mine, rival = tmp_path / "hub.git", tmp_path / "mine", tmp_path / "rival"
    sh(tmp_path, "git", "init", "-q", "--bare", "-b", "main", str(hub))
    for place in (mine, rival):
        sh(tmp_path, "git", "clone", "-q", str(hub), str(place))
        sh(place, "git", "config", "user.name", "t")
        sh(place, "git", "config", "user.email", "t@example.com")
    write(rival / "data/zz_agents/state.json", {"v": 1})
    sh(rival, "git", "checkout", "-q", "-B", "main"); sh(rival, "git", "add", "-A"); sh(rival, "git", "commit", "-qm", "one")
    sh(rival, "git", "push", "-q", "origin", "main")
    sh(mine, "git", "fetch", "-q"); sh(mine, "git", "checkout", "-q", "-B", "main", "origin/main")
    monkeypatch.setattr(W, "HERE", mine)
    def push(name, obj):
        sh(rival, "git", "pull", "-q", "origin", "main")
        write(rival / "data" / name, obj)
        sh(rival, "git", "add", "-A"); sh(rival, "git", "commit", "-qm", "rival"); sh(rival, "git", "push", "-q", "origin", "main")
    return hub, mine, push


def test_another_decision_on_github_is_never_overwritten(two_clones):
    hub, mine, push = two_clones
    write(mine / "data" / PATH, {"lines": "ours"})
    write(mine / "data/zz_agents/state.json", {"v": 2})
    push(PATH, {"lines": "theirs"})
    with pytest.raises(W.Conflict):
        W.publish(mine / "data")
    assert "theirs" in sh(hub, "git", "show", "main:data/" + PATH) and '"v": 2' in sh(hub, "git", "show", "main:data/zz_agents/state.json")
    assert X.published(mine / "data" / PATH) and read(mine / "data" / PATH) == {"lines": "theirs"}


def test_local_and_published_are_told_apart_and_read_back(two_clones, tmp_path):
    hub, mine, push = two_clones
    path, note = mine / "data" / PATH, tmp_path / "new.json"
    write(path, {"lines": "ours"})
    assert X.published(path) is False and X.published(tmp_path / "elsewhere.json") is None
    assert W.main(["--root", str(mine / "data"), "--remember", str(note)]) == 0
    assert read(note) == {PATH.split("/", 1)[1]: hashlib.sha256(path.read_bytes()).hexdigest()}
    assert W.main(["--root", str(mine / "data"), "--verify", str(note)]) == 1               # not sent yet
    assert W.publish(mine / "data") and X.published(path)
    assert W.main(["--root", str(mine / "data"), "--verify", str(note)]) == 0
    push(PATH, {"lines": "changed afterwards"})
    assert W.main(["--root", str(mine / "data"), "--verify", str(note)]) == 1


def test_a_watch_that_meets_a_conflict_says_so(named, monkeypatch):
    clock = {"now": MIDNIGHT}
    def ask(_):
        named["run"](MIDNIGHT)
        return True
    def refuse(_):
        raise W.Conflict(PATH)
    out = W.watch(named["root"], clock=lambda: clock["now"], sleep=lambda s: None, refresh=lambda: None, ask=ask,
                  confirm=lambda _: None, publish=refuse)
    assert out["state"] == "CONFLICT" and not out["locked"] and not out["published"]


# ------------------------------------------------------------------ a record must follow from its own evidence

def test_a_record_that_does_not_follow_from_its_evidence_is_refused(named):
    named["run"](MIDNIGHT)
    rec, folder = decision(named["root"]), D.folder(named["root"])
    ok = lambda r: L.validate(r, DAY, folder, KO)  # noqa: E731
    assert ok(rec) and rec["input_rules"] == X.VERSION and L.validate(rec, DAY, folder, KO, root=named["root"])
    leg = rec["legs"][0]
    books = leg["books"]
    flat = base.shape.grid(base.np.ones((11, 11))/121).tolist()
    away = base.np.zeros((11, 11)); away[0, 1:] = .1
    bad = {
        "a blank third bookmaker": with_leg(rec, 0, books=[*books[:2], {**books[2], "bookmaker": "  "}]),
        "no third bookmaker": with_leg(rec, 0, books=[*books[:2], {**books[2], "bookmaker": None}]),
        "the same one twice": with_leg(rec, 0, books=[*books[:2], {**books[2], "bookmaker": books[0]["bookmaker"].upper()}]),
        "a price one second too old": with_leg(rec, 0, books=[*books[:2], {
            **books[2], "provider_update_utc": (MIDNIGHT - 360*MIN - SEC).isoformat()}]),
        "a price from the future": with_leg(rec, 0, books=[*books[:2], {**books[2], "receipt_utc": (MIDNIGHT + SEC).isoformat()}]),
        "a recorded gap of 0.98": with_leg(rec, 0, gap=.98),
        "a wrong small gap": with_leg(rec, 0, gap=leg["gap"] + .01),
        "prices that disagree": with_leg(rec, 0, market_grid=away.tolist(), gap=.2),
        "an adjustment without a line-up": with_leg(rec, 0, player_adjustment=True),
        "a line-up without its time": with_leg(rec, 0, lineup=True),
        "a line-up from the future": with_leg(rec, 0, lineup=True, lineup_at=(MIDNIGHT + SEC).isoformat()),
        "another grid": with_leg(rec, 0, grid=flat),
        "an invented reliability": with_leg(rec, 0, reliability=1.),
        "another engine": with_leg(rec, 0, game={"prediction_engine": "V52"}),
        "no engine trace": with_leg(rec, 0, game={"v58": None}),
        "the adjustment twice": with_leg(rec, 0, game={"xg_totals": {"inputs": {}, "grid_sha256": "x"}}),
        "an invented rank": resealed(rec, ranking_score=.5),
        "no rules": resealed(rec, input_rules=None),
        "the matches the other way round": resealed(rec, legs=rec["legs"][::-1], games=rec["games"][::-1],
                                                    lines=[x[::-1] for x in rec["lines"]]),
        "a line twice": resealed(rec, lines=[rec["lines"][0]]*2 + rec["lines"][2:]),
    }
    for name, other in bad.items():
        assert not ok(other), name
    assert not L.validate(with_leg(rec, 0, prices_sha256="x"), DAY, folder, KO, root=named["root"])


def test_a_price_file_published_after_the_lock_does_not_undo_it(named, monkeypatch):
    """The live loop received it a minute before the lock and sent it to GitHub a minute after."""
    named["run"](MIDNIGHT)
    rec, folder, stored = decision(named["root"]), D.folder(named["root"]), base.V.load_quotes
    def archive(root, fid):
        late = [dict(q, observed_at_utc=(MIDNIGHT - MIN).isoformat(), updated_at_utc=(MIDNIGHT - 2*MIN).isoformat(),
                     decimal_odds=q["decimal_odds"]*1.01) for q in stored(root, fid)]
        return stored(root, fid) + late
    named["clock"]["now"] = MIDNIGHT
    monkeypatch.setattr(base.V, "load_quotes", archive)
    assert L.validate(rec, DAY, folder, KO, root=named["root"])
    monkeypatch.setattr(base.V, "load_quotes", lambda root, fid: [dict(q, decimal_odds=q["decimal_odds"]*1.01) for q in stored(root, fid)])
    assert not L.validate(rec, DAY, folder, KO, root=named["root"])      # other prices at the recorded times
    monkeypatch.setattr(base.V, "load_quotes", lambda root, fid: [])
    assert not L.validate(rec, DAY, folder, KO, root=named["root"])


def test_a_player_adjustment_needs_its_line_up_and_inputs_and_happens_once(named, monkeypatch):
    impact = {"found": True, "home": {"attack_share_missing": .4, "defence_share_missing": .1},
              "away": {"attack_share_missing": 0., "defence_share_missing": .5}}
    monkeypatch.setattr(base.sources, "evidence", lambda *a, **k: {
        "lineups": {"found": True, "seen_at_utc": (MIDNIGHT - MIN).isoformat(), "source": "api_football"},
        "injuries": {"found": True, "status": "reported"}, "players": impact})
    assert named["run"](MIDNIGHT)["status"] == "saved"
    rec, folder = decision(named["root"]), D.folder(named["root"])
    leg = rec["legs"][0]
    assert leg["player_adjustment"] and leg["player_inputs"]["home"]["attack_share_missing"] == .4 and L.validate(rec, DAY, folder, KO)
    more = {**leg["player_inputs"], "home": {**leg["player_inputs"]["home"], "attack_share_missing": .9}}
    twice = base.tilt(base.shape.grid(leg["grid"]), leg["player_inputs"]).round(12).tolist()
    for change in ({"player_inputs": None}, {"player_inputs": more}, {"player_adjustment": False}, {"grid": twice},
                   {"lineup": False, "lineup_at": None}, {"player_inputs": {**leg["player_inputs"], "lineup_source": "goal_api"}}):
        assert not L.validate(with_leg(rec, 0, **change), DAY, folder, KO), change
    known = {"evidence": {"core_evidence": True, "sources_with_weight": ["player_impact"]}}
    assert not L.validate(with_leg(rec, 0, game=known), DAY, folder, KO)


def test_a_version_one_record_counts_only_from_before_version_two(named):
    named["run"](MIDNIGHT)
    rec, folder = decision(named["root"]), D.folder(named["root"])
    early = L.registration(folder, MIDNIGHT - timedelta(hours=1), version=L.FIRST["version"])
    old = resealed({k: v for k, v in rec.items() if k != "input_rules"}, version=L.FIRST["version"], registration=early["record_sha256"])
    assert not L.validate(old, DAY, folder, KO)                        # version 2 was already in force
    (folder / L.FILE).unlink()
    assert L.validate(old, DAY, folder, KO)


def test_real_decisions_still_validate_and_are_unchanged():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "data"
    registration = read(D.folder(root) / "registration.json")
    import v47_pro_five as V
    for day, status in (("2026-12-21", "skipped"), ("2026-12-22", "frozen")):
        path = D.folder(root) / "decisions" / (day + ".json")
        rec = json.loads(path.read_text())
        assert rec["status"] == status and D.validate(root, rec, day, registration, V.utc("2026-12-23T00:00:00+00:00"))


def test_attempts_and_the_next_request_are_visible(named, monkeypatch):
    import v51_sources as S
    from types import SimpleNamespace
    root, at = named["root"], MIDNIGHT - 50*MIN
    named["clock"]["now"] = at
    monkeypatch.setattr(O, "fixtures", lambda *a: named["fixtures"])
    monkeypatch.setattr(S, "collect_leg", lambda *a, **kw: {"new_lists": 0, "new_parts": []})
    monkeypatch.setattr(base.V, "_last_capture", lambda *a: None)
    api = SimpleNamespace(ready=True, calls=0, priority=False)
    def refuse(*a):
        api.calls += 1
        return False
    monkeypatch.setattr(S, "refresh_odds", refuse)
    O.prepare(root, at, api)
    assert O.attempt(root, "5")["outcome"] == "no_usable_answer" and api.calls == 2
    O.prepare(root, at + 4*MIN, api)
    assert api.calls == 2                                              # a failure is not repeated every cycle
    row = O.readiness(root, at + 4*MIN, DAY)[0]
    assert row["last_attempt"] == at.isoformat() and row["next_retry"] == (at + O.PRICES_LATE).isoformat() and row["no_retry"] is None
    monkeypatch.setattr(S, "refresh_odds", lambda *a: True)
    O.prepare(root, at + 13*MIN, api)
    assert O.attempt(root, "5")["outcome"] == "same_prices_again"      # an answer is not yet a new price
    named["clock"]["now"] = KO - 20*MIN
    assert O.next_retry(root, KO - 20*MIN, DAY, "5")[0] is None and O.prepare(root, KO - 20*MIN, api)["named"] == 0

