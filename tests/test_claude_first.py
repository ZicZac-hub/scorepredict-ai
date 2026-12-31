"""Claude checks both matches, then the scores lock (owner, 31 December 2026). A lock waits half an hour at most, and the pick stays the same."""
from datetime import timedelta
import json

import pytest

import claude_costs as money
import claude_first as F
import matchday_site as site
import unofficial_pair as own
import v56_official as page
import v59_owner_pair as owner
import v68_agents as A
import v68_ai as ai
import v68_check as K
import v68_collect as Q
import v68_config as C
import v68_helper as H
import v68_select as S
import v68_unofficial as U
from test_v61_owner_lock import DAY as DAY65, GAMES, KO, MIDNIGHT as MIDNIGHT65, MIN, decision, named, pytestmark      # noqa: F401
from test_unofficial_pair import extra, saved                                              # noqa: F401
from test_v68_helper import KEY, Claude, helped
from v68_world import DAY, LOCK, decided, first_day, ticking, world68                       # noqa: F401


@pytest.fixture(autouse=True)
def now_on(monkeypatch):
    monkeypatch.setattr(F, "FROM_DAY", "2026-01-01")
    monkeypatch.delenv("CLAUDE_FIRST", raising=False)


FOUND = {"absent": [{"side": "home", "name": "A. Scorer", "why": "suspension", "sure": True, "sites": ["one.example"], "sources": []}], "expected": [], "goalkeepers": [], "kickoff": [], "conflicts": [], "favourite_could_fail": ""}


def answered(root, day, fixture, at, n=1, found=None, **more):
    """Claude's sealed answer about one match, as ``v68_helper.ask`` writes it."""
    body = {"day": day, "fixture_id": str(fixture["fixture_id"]), "fixture": {k: fixture[k] for k in ("fixture_id", "kickoff_utc", "home_team_id", "away_team_id", "home_team", "away_team")},
            "kind": "news", "n": n, "received": at.isoformat(), "found": {**FOUND, **(found or {})}, "pages": [], "dollars": .02, "model": "m", **more}
    C.write(H.ask_path(root, day, fixture["fixture_id"], "news", n), C.seal(body))


# ------------------------------------------------------------------ reading the answers

def test_the_seal_is_the_one_v68_writes():
    rec = C.seal({"b": 1.5, "a": ["é", None]})
    assert F.intact(rec) and F.seal(rec) == rec and not F.intact({**rec, "b": 2})


def test_only_an_intact_fresh_answer_about_this_very_match_counts(tmp_path):
    f = {"fixture_id": "5", "kickoff_utc": KO.isoformat(), "home_team_id": "10", "away_team_id": "11", "home_team": "A", "away_team": "B"}
    at = MIDNIGHT65
    assert F.answer(tmp_path, DAY65, f, at) is None
    answered(tmp_path, DAY65, f, at - timedelta(hours=2))
    assert F.answer(tmp_path, DAY65, f, at)["n"] == 1
    for other in ({"kickoff_utc": (KO + timedelta(hours=1)).isoformat()}, {"away_team_id": "12"}, {"fixture_id": "6"}):
        assert F.answer(tmp_path, DAY65, {**f, **other}, at) is None
    assert F.answer(tmp_path, DAY65, f, at - timedelta(hours=3)) is None and F.answer(tmp_path, DAY65, f, at + timedelta(hours=5)) is None      # not received yet, and too old
    path = H.ask_path(tmp_path, DAY65, "5", "news", 1)
    path.write_text(path.read_text().replace("A. Scorer", "B. Scorer"))
    assert F.answer(tmp_path, DAY65, f, at) is None


def test_what_was_not_found_is_not_confirmed_and_never_that_nobody_is_out(tmp_path):
    f = {"fixture_id": "5", "kickoff_utc": "2026-12-25T20:00:00+00:00", "home_team_id": "10", "away_team_id": "11", "home_team": "A", "away_team": "B"}
    answered(tmp_path, DAY65, f, MIDNIGHT65, found={"kickoff": [{"utc": "20:03", "site": "one.example"}, {"utc": "21:00", "site": "two.example"}], "goalkeepers": [{"side": "home", "name": "K", "sites": ["one.example"]}]})
    r = F.look(tmp_path, DAY65, [f], MIDNIGHT65, MIDNIGHT65)["matches"][0]
    assert r["not_confirmed"] == ["injuries", "goalkeepers"] and r["out"][0]["team"] == "A" and r["other_kickoff"] == ["21:00 UTC on two.example"]
    none = F.look(tmp_path, DAY65, [{**f, "fixture_id": "9"}], MIDNIGHT65, MIDNIGHT65)
    assert none["state"] == "not checked" and none["matches"][0]["not_confirmed"] == list(F.ITEMS)
    text = json.dumps([r, F.said(none), F.why(none)]).casefold()
    assert "nobody" not in text and "everybody" not in text


# ------------------------------------------------------------------ the official lock

def both(state, at, **more):
    for f in state["fixtures"]:
        answered(state["root"], DAY65, f, at, **more)


def test_the_official_lock_waits_for_the_check_and_then_locks(named):                          # noqa: F811
    out = named["run"](MIDNIGHT65)
    assert out["status"] == "waiting" and out["retry"] and "Claude" in out["reason"] and "00:30" in out["reason"] and not decision(named["root"])
    answered(named["root"], DAY65, named["fixtures"][0], MIDNIGHT65 + 3*MIN)
    out = named["run"](MIDNIGHT65 + 4*MIN)
    assert out["status"] == "waiting" and "Team 12 v Team 13" in out["reason"] and "Team 10" not in out["reason"]        # one match is not both
    answered(named["root"], DAY65, named["fixtures"][1], MIDNIGHT65 + 5*MIN)
    out = named["run"](MIDNIGHT65 + 6*MIN)
    assert out["status"] == "saved" and decision(named["root"]) and "Claude checked both matches" in out["reason"]
    note = F.kept(named["root"], DAY65)
    assert note["state"] == "checked" and note["decision_sha256"] == decision(named["root"])["record_sha256"] and "goalkeepers" in note["said"] and note["weight_in_the_pick"] == 0


def test_a_check_made_before_midnight_costs_no_minute(named):                                  # noqa: F811
    both(named, MIDNIGHT65 - timedelta(hours=2))
    assert named["run"](MIDNIGHT65)["status"] == "saved"


def test_after_half_an_hour_the_official_lock_goes_on_without_the_check(named):               # noqa: F811
    for minutes in (0, 10, 29):
        assert named["run"](MIDNIGHT65 + minutes*MIN)["status"] == "waiting"
    out = named["run"](MIDNIGHT65 + 30*MIN)
    assert out["status"] == "saved" and "without Claude" in out["reason"] and F.kept(named["root"], DAY65)["state"] == "not checked"


def test_the_check_changes_no_part_of_the_official_pick(named, monkeypatch):                   # noqa: F811
    import shutil
    switch = named["root"]/"claude_first.json"
    switch.write_text('{"mode": "off"}')
    assert named["run"](MIDNIGHT65)["status"] == "saved"
    plain, folder = decision(named["root"]), named["root"]/"zz_agents"
    assert not F.note_path(named["root"], DAY65).exists()
    shutil.rmtree(folder)
    switch.unlink()
    both(named, MIDNIGHT65 - MIN, found={"absent": [{"side": s, "name": f"P{n}", "why": "injury", "sure": True, "sites": ["one.example"], "sources": []} for s in ("home", "away") for n in range(6)]})
    assert named["run"](MIDNIGHT65)["status"] == "saved"
    assert decision(named["root"]) == plain                                                    # to the last digit and its seal


def test_a_wait_never_costs_the_pick(named, monkeypatch):                                      # noqa: F811
    # The price list that expires first ends the wait: updated 5 h 40 min before midnight, it counts for 20 minutes more.
    named["updated"] = MIDNIGHT65 - timedelta(hours=5, minutes=40)
    assert named["run"](MIDNIGHT65)["status"] == "waiting" and named["run"](MIDNIGHT65 + 11*MIN)["status"] == "waiting"
    assert named["run"](MIDNIGHT65 + 12*MIN)["status"] == "saved"


def test_a_late_pair_does_not_wait_into_its_deadline():
    assert F.until(MIDNIGHT65, (MIDNIGHT65 + 25*MIN, F.LEAVE), (None, F.PRICES)) == MIDNIGHT65 + 15*MIN
    assert F.until(MIDNIGHT65, (MIDNIGHT65 + timedelta(hours=9), F.LEAVE)) == MIDNIGHT65 + F.WAIT


@pytest.mark.parametrize("how", ["file", "day", "fault"])
def test_switched_off_or_broken_the_lock_is_made_at_midnight(named, monkeypatch, how):         # noqa: F811
    if how == "file":
        (named["root"]/"claude_first.json").write_text('{"mode": "off"}')
    elif how == "day":
        monkeypatch.setattr(F, "FROM_DAY", "2027-01-01")
    else:
        monkeypatch.setattr(F, "answer", lambda *a: {}["nothing"])
    assert named["run"](MIDNIGHT65)["status"] == "saved"


def test_the_repository_variable_reaches_the_worker_that_locks(tmp_path):
    from zz_agent_worker import worker_env
    env = worker_env("zz-pairs", "five_select", {"CLAUDE_FIRST": "off", "ANTHROPIC_API_KEY": "k"})
    assert not F.on(tmp_path, DAY65, env) and F.on(tmp_path, DAY65, {}) and "ANTHROPIC_API_KEY" not in env


def test_a_note_that_cannot_be_written_costs_no_lock(named, monkeypatch):                      # noqa: F811
    both(named, MIDNIGHT65 - MIN)
    monkeypatch.setattr(F, "keep", lambda *a: (_ for _ in ()).throw(OSError()))
    assert named["run"](MIDNIGHT65)["status"] == "saved"


def test_the_page_says_why_a_pair_waits_and_what_was_checked(named, monkeypatch):              # noqa: F811
    monkeypatch.setattr(owner, "resolve", lambda root, now, day, found=None: [(g, f, None) for g, f in zip(GAMES, named["fixtures"])])
    monkeypatch.setattr(owner, "readiness", lambda root, now, day, found=None: [{"state": "ready", "text": "", "good_until": KO.isoformat()}]*2)
    got = page.owner_status(named["root"], MIDNIGHT65 + MIN, DAY65)
    assert got["state"] == "trying" and len(got["problems"]) == 1 and "Claude" in got["problems"][0]
    assert page.owner_status(named["root"], MIDNIGHT65 - MIN, DAY65)["problems"] == []
    both(named, MIDNIGHT65 + MIN)
    assert page.owner_status(named["root"], MIDNIGHT65 + 2*MIN, DAY65)["problems"] == []
    named["run"](MIDNIGHT65 + 2*MIN)
    shown = site._data_check(named["root"], MIDNIGHT65 + 3*MIN)
    assert shown["first"][DAY65]["state"] == "checked" and "Not confirmed" in shown["first"][DAY65]["said"]


def test_only_these_know_the_rule():
    from pathlib import Path
    home = Path(F.__file__).parent
    users = sorted(p.name for p in home.glob("*.py") if "import claude_first" in p.read_text(encoding="utf-8"))
    assert users == ["matchday_site.py", "unofficial_pair.py", "v56_official.py", "v61_owner_lock.py", "v68_pairs.py", "v68_select.py", "v68_unofficial.py"]


# ------------------------------------------------------------------ the owner's own pairs: the official pair's priority

def test_the_owners_own_pair_waits_and_locks_like_the_official_one(extra):                     # noqa: F811
    row = extra["lock"](MIDNIGHT65)[0]
    assert row["state"] == "waiting" and "Claude" in row["reason"] and "00:30" in row["reason"] and saved(extra["root"]) is None
    both(extra, MIDNIGHT65 + 2*MIN)
    assert extra["lock"](MIDNIGHT65 + 3*MIN)[0]["state"] == "locked"
    rec, note = saved(extra["root"]), F.kept(extra["root"], DAY65, "unofficial")
    assert own.valid(rec, DAY65) and note["decision_sha256"] == rec["record_sha256"] and note["state"] == "checked"
    assert F.kept(extra["root"], DAY65) is None                                                # never taken for the official one's
    assert "Not confirmed" in site._data_check(extra["root"], MIDNIGHT65 + 4*MIN)["first"][f"{DAY65} unofficial"]["said"]


def test_the_owners_own_pair_locks_without_the_check_after_half_an_hour_with_the_same_lines(extra):      # noqa: F811
    switch = extra["root"]/"claude_first.json"
    switch.write_text('{"mode": "off"}')
    at = MIDNIGHT65 + 30*MIN
    assert extra["lock"](at)[0]["state"] == "locked"
    plain = saved(extra["root"])
    own.path_of(extra["root"], DAY65).unlink()
    switch.unlink()
    assert extra["lock"](MIDNIGHT65 + 29*MIN)[0]["state"] == "waiting" and extra["lock"](at)[0]["state"] == "locked"
    assert saved(extra["root"]) == plain and F.kept(extra["root"], DAY65, "unofficial")["state"] == "not checked"


def test_the_order_is_official_then_the_owners_then_v68s(tmp_path, monkeypatch):
    at = LOCK - timedelta(hours=2)
    world68(tmp_path, at=at - timedelta(minutes=1))
    rows = [S.fixture(f) for f in S.S67.open_matches(tmp_path, LOCK, DAY)][:6]
    monkeypatch.setattr(K, "subjects", lambda root, day, now: [(rows[0], ["V65 official"]), (rows[1], ["V68"]), (rows[2], ["V68", "V65 official"]), (rows[3], ["V65 unofficial 2"]), (rows[4], ["V65 unofficial"]), (rows[5], ["V68", "V65 unofficial"])])
    ids = lambda: [q[2]["fixture_id"] for q in U.before_the_lock(tmp_path, at, DAY, C.midnight(DAY))]                                              # noqa: E731
    assert ids() == [rows[n]["fixture_id"] for n in (0, 2, 4, 5, 3, 1)]
    path = tmp_path/"zz_agents/unofficial_pairs/decisions"/f"{DAY}.json"
    path.parent.mkdir(parents=True)
    path.write_text("{}")                                                                      # locked: only V68 still waits for this match
    assert ids() == [rows[n]["fixture_id"] for n in (0, 2, 5, 3, 1)]


# ------------------------------------------------------------------ V68's lock

def look(root, at, route="midnight"):
    return S.decide(root, DAY, route, ticking(at, .01), C.settings(root))


def test_v68_holds_its_pair_until_claude_has_checked_it(tmp_path):
    world68(tmp_path)
    state, why = look(tmp_path, LOCK)
    assert state == "not yet" and "Claude" in why and S.decision(tmp_path, DAY) is None
    pair = [f["fixture_id"] for f in S.held(tmp_path, DAY)]
    assert len(pair) == 2 and S.due(tmp_path, DAY, LOCK + timedelta(minutes=1))[0] is None and S.due(tmp_path, DAY, LOCK + S.CLAUDE_AGAIN)[0] == "late"
    # The next step of V68 is three minutes away: every other question waits, this one is what the step waits for.
    claude = Claude()
    A.run_agent(A.Work(tmp_path, ticking(LOCK + timedelta(seconds=20), .01), {}), "pair-selection")
    helped(tmp_path, LOCK + timedelta(minutes=1), claude)
    assert sorted(f for f in pair if F.answer(tmp_path, DAY, next(x for x in S.held(tmp_path, DAY) if x["fixture_id"] == f), LOCK + timedelta(minutes=3))) == sorted(pair)
    assert claude.sent and all("who will miss" in b["messages"][0]["content"] for b in claude.sent if b["max_tokens"] > 1)
    assert look(tmp_path, LOCK + timedelta(minutes=5), "late") == ("decided", None)
    rec = S.decision(tmp_path, DAY)
    assert rec["claude_check"]["state"] == "checked" and rec["claude_check"]["weight_in_the_pick"] == 0 and S.valid(rec, C.settings(tmp_path)) and not S.held(tmp_path, DAY)


def test_v68_locks_without_the_check_after_half_an_hour_and_another_pair_starts_no_new_wait(tmp_path):
    world68(tmp_path)
    look(tmp_path, LOCK)
    began = C.read(S.waiting(tmp_path, DAY))["claude_since"]
    assert look(tmp_path, LOCK + timedelta(minutes=12), "late")[0] == "not yet" and C.read(S.waiting(tmp_path, DAY))["claude_since"] == began
    note = C.read(S.waiting(tmp_path, DAY))
    C.write(S.waiting(tmp_path, DAY), {**note, "claude": {**note["claude"], "fixtures": note["claude"]["fixtures"][::-1]}})
    assert look(tmp_path, LOCK + timedelta(minutes=31), "late") == ("decided", None)
    assert S.decision(tmp_path, DAY)["claude_check"]["state"] == "not checked"


def test_v68s_pick_is_the_same_with_and_without_the_check(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_FIRST", "off")
    _, plain = decided(tmp_path/"a")
    monkeypatch.delenv("CLAUDE_FIRST")
    world68(tmp_path/"b")
    for f in plain["fixtures"]:
        answered(tmp_path/"b", DAY, f, LOCK - timedelta(hours=1))
    assert look(tmp_path/"b", LOCK) == ("decided", None)
    rec = S.decision(tmp_path/"b", DAY)
    assert "claude_check" not in plain and rec["claude_check"]["state"] == "checked"
    assert all(rec[k] == plain[k] for k in ("fixtures", "lines", "coverage", "detail"))


def test_a_pair_that_starts_just_after_midnight_is_tried_again_before_midnight(tmp_path):
    world68(tmp_path)
    at = C.midnight(DAY) - timedelta(minutes=50)
    C.write(S.waiting(tmp_path, DAY), {"route": "early", "at": at.isoformat(), "claude": {"fixtures": []}})
    S_opens = S.opens
    try:
        S.opens = lambda root, day, now: (at - timedelta(minutes=5), C.midnight(DAY))
        assert S.due(tmp_path, DAY, at + timedelta(minutes=1)) == (None, at + S.CLAUDE_AGAIN) and S.due(tmp_path, DAY, at + S.CLAUDE_AGAIN)[0] == "early"
        C.write(S.waiting(tmp_path, DAY), {"route": "early", "at": at.isoformat()})
        assert S.due(tmp_path, DAY, at + S.CLAUDE_AGAIN) == (None, C.midnight(DAY))
    finally:
        S.opens = S_opens


# ------------------------------------------------------------------ what Claude is asked, and what it may cost

def nominated(root, monkeypatch):
    """V65 has named two matches of the day, nothing is locked yet."""
    import v65_early
    rows = [S.fixture(f) for f in S.S67.open_matches(root, LOCK, DAY)][:2]
    monkeypatch.setattr(v65_early, "nomination", lambda day, *a: {"games": rows, "asked": LOCK.isoformat()} if str(day) == DAY else None)
    return rows


def test_the_official_pair_is_checked_first_and_also_when_nothing_is_missing(tmp_path, monkeypatch):
    at = LOCK - timedelta(hours=2)
    world68(tmp_path, at=at - timedelta(minutes=1))
    rows = nominated(tmp_path, monkeypatch)
    Q.keep_part(tmp_path, "injuries", rows[0], {"teams": {"home": [{"id": "9", "name": "A. Keeper", "type": "Missing Fixture", "reason": "Knee Injury"}], "away": [{"id": "8", "name": "B. Back", "type": "Missing Fixture", "reason": "Red Card"}]}, "rows": 2}, at - timedelta(minutes=5))
    due = U.wanted(tmp_path, at, [DAY], lambda d: C.midnight(d))
    assert [q[2]["fixture_id"] for q in due[:2]] == [r["fixture_id"] for r in rows] and all(q[2]["first"] and q[2]["missing"] == ["injuries", "suspensions", "goalkeepers"] for q in due[:2])
    assert U.before_the_lock(tmp_path, LOCK - timedelta(hours=4), DAY, C.midnight(DAY)) == []
    for r in rows:
        answered(tmp_path, DAY, r, at)
    assert [q for q in U.before_the_lock(tmp_path, at, DAY, C.midnight(DAY))] == []


def test_an_answer_that_cannot_be_used_is_asked_for_three_times_at_most(tmp_path, monkeypatch):
    at = LOCK - timedelta(hours=2)
    world68(tmp_path, at=at - timedelta(minutes=1))
    rows = nominated(tmp_path, monkeypatch)
    for n, left in ((1, True), (2, True), (3, False)):
        C.write(H.state_path(tmp_path), {"state": "ready", "tried": {f"{DAY} {r['fixture_id']} news": n for r in rows}})
        assert bool(U.before_the_lock(tmp_path, at, DAY, C.midnight(DAY))) is left


def test_two_lost_answers_say_why_and_the_third_question_asks_for_a_shorter_one(tmp_path, monkeypatch):
    """31 December 2026, Millwall v Wolves: both answers were lost, nobody could say why, and no third question was asked."""
    at = LOCK - timedelta(hours=2)
    world68(tmp_path, at=at - timedelta(minutes=1))
    rows = nominated(tmp_path, monkeypatch)
    lost = rows[0]["fixture_id"]

    class Breaks(Claude):
        """The first two answers about one match hold a quotation mark that ends a text too soon."""
        count = 0

        def __call__(self, url, headers, json, timeout, allow_redirects):
            got = super().__call__(url, headers, json, timeout, allow_redirects)
            if json["max_tokens"] > 1 and f"Match number: {lost}\n" in json["messages"][0]["content"]:
                self.count += 1
                if self.count < 3:
                    got.body["content"][-1]["text"] = '{"opened": ["https://one.example/n"], "absent": [{"side": "home", "latin": "Gary "the wall" Back"}]}'
            return got
    claude, words = Breaks(), []
    for k in range(3):
        rec, _ = helped(tmp_path, at + timedelta(minutes=5*k), claude)
        words.append(rec["summary"])
        assert bool(F.answer(tmp_path, DAY, rows[0], at + timedelta(minutes=5*k + 4))) is (k == 2)
    assert claude.count == 3 and "broken JSON" in words[0] and "broken JSON" in words[1] and "broken JSON" not in words[2]
    asked = [b["messages"][0]["content"] for b in claude.sent if b["max_tokens"] > 1 and f"Match number: {lost}\n" in b["messages"][0]["content"]]
    assert [H.SHORTER in a for a in asked] == [False, True, True] and sum(H.SHORTER in b["messages"][0]["content"] for b in claude.sent) == 2      # no other match is told that
    note = C.read(H.rejected_path(tmp_path, DAY, lost, "news", 1))
    assert C.intact(note) and "the wall" in note["near"] and note["stopped"] == "end_turn" and note["dollars"] > 0 and KEY["ANTHROPIC_API_KEY"] not in json.dumps(note)


def test_the_check_still_runs_after_a_dear_day_and_both_together_stay_below_the_limit(tmp_path, monkeypatch):
    at, day = LOCK - timedelta(hours=2), LOCK.date().isoformat()
    world68(tmp_path, at=at - timedelta(minutes=1))
    nominated(tmp_path, monkeypatch)
    (tmp_path/"llm_research").mkdir()
    (tmp_path/"llm_research/status.json").write_text(json.dumps({"claude_spend": {day: .014}}))
    C.write(ai.state_path(tmp_path), {"services": {}, "spent": {day: money.DAILY_USD - .33055}, "questions": {}})         # as on the evening of 31 December 2026: 33 cents are left
    assert [H.affordable(tmp_path, day, k) for k in ("news", "prices", "line-ups")] == [0, 0, 0] and H.affordable(tmp_path, day, "news", True) == 2
    claude = Claude()
    helped(tmp_path, at, claude)
    assert len([b for b in claude.sent if b["max_tokens"] > 1]) == 2 and H.asks(tmp_path, DAY, S.fixture(S.S67.open_matches(tmp_path, LOCK, DAY)[0])["fixture_id"], "news")
    spent = H.spent(tmp_path, day)
    assert spent > money.DAILY_USD - .33 and ai.day_record(tmp_path, day)["total"] <= money.DAILY_USD
    assert money.panel_limit(tmp_path/"llm_research", day) == pytest.approx(money.DAILY_USD - max(money.SHARES["V68"], spent))
    C.write(ai.state_path(tmp_path), {"services": {}, "spent": {day: money.DAILY_USD - .1}, "questions": {}})
    assert H.affordable(tmp_path, day, "news", True) == 0 and money.panel_limit(tmp_path/"llm_research", day) == pytest.approx(.1)
    assert money.panel_limit(tmp_path/"llm_research", "2026-12-01") == pytest.approx(money.SHARES["V65"])


def test_names_that_api_football_does_not_have_are_added_to_its_list(tmp_path):
    """31 December 2026: API-Football named one absent Wolves player, the web four, among them the suspended top scorer."""
    world68(tmp_path)
    f = S.fixture(S.S67.open_matches(tmp_path, LOCK, DAY)[0])
    Q.keep_part(tmp_path, "injuries", f, {"teams": {"home": [], "away": [{"id": "8", "name": "R. Jiménez", "type": "Missing Fixture", "reason": "Knee Injury"}]}, "rows": 1}, LOCK - timedelta(hours=1))
    away = lambda name, why: {"side": "away", "name": name, "why": why, "sure": True, "sites": ["one.example"], "sources": []}                     # noqa: E731
    answered(tmp_path, DAY, f, LOCK, found={"absent": [away("Raúl Jiménez", "injury"), away("Ladislav Krejčí", "injury"), away("Adam Armstrong", "suspension")]})
    card = K.build(tmp_path, DAY, [(f, ["V65 official"])], LOCK + timedelta(minutes=2))[0]
    got = {x["item"]: x for x in card["items"]}
    assert "Also found by Claude: Ladislav Krejčí (away, out)" in got["injuries"]["words"] and got["injuries"]["words"].count("Jiménez") == 1 and got["injuries"]["source"] == "API-Football, one.example"
    assert "Adam Armstrong" in got["suspensions"]["words"] and got["suspensions"]["source"] == "one.example"


def test_both_workflows_pass_the_switch_and_start_again_on_a_change():
    from pathlib import Path
    home = Path(F.__file__).parent/".github/workflows"
    for name in ("zz-agents.yml", "v68-testing.yml"):
        text = (home/name).read_text(encoding="utf-8")
        assert "CLAUDE_FIRST: ${{ vars.CLAUDE_FIRST }}" in text and "'claude_first.py'" in text and "tests/test_claude_first.py" in text
    import zz_agent_watch as watch
    assert "data/v68/helper" in watch.FRESH and KEY
