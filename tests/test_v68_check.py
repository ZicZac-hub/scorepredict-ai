"""The data check of every chosen match: what is there, what is missing or old, what Claude found for it, and no hand on any pick."""
from datetime import timedelta
import hashlib
import json

import pytest

import v68_agents as A
import v68_ai as ai
import v68_check as K
import v68_collect as Q
import v68_config as C
import v68_helper as H
import v68_results as R
import v68_select as S
import v68_unofficial as U
from test_v68_helper import AWAY, FIX, HOME, NOW, Claude, helped, page
from v68_world import DAY, LOCK, MIDNIGHT, decided, finish, first_day, ticking, world68      # noqa: F401


def named(root, ids):
    """V65's own saved official record, in the parts that are read from it."""
    rows = {str(f["id"]): S.fixture(f) for f in S.S67.open_matches(root, LOCK, DAY)}
    path = root/"zz_agents/exact_five_big/decisions"/f"{DAY}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"legs": [{"fixture": rows[i]} for i in ids], "lines": [["1-0", "1-0"]]*5, "coverage": .07, "cutoff": LOCK.isoformat(), "issued": LOCK.isoformat(), "prediction_engine": "V65"}))
    return [rows[i] for i in ids]


def item(card, name):
    return next(x for x in card["items"] if x["item"] == name)


def card_of(root, fixture, at):
    return K.build(root, DAY, [(fixture, ["V65 official"])], at)[0]


# ------------------------------------------------------------------ which matches

def test_every_chosen_match_is_checked_once_and_says_whose_it_is(tmp_path):
    rows, rec = decided(tmp_path)
    own = [f["fixture_id"] for f in rec["fixtures"]]
    other = next(r["fixture_id"] for r in rows if r["fixture_id"] not in own)
    named(tmp_path, [own[0], other])
    got = K.subjects(tmp_path, DAY, LOCK + timedelta(minutes=2))
    assert {f["fixture_id"]: who for f, who in got} == {own[0]: ["V65 official", "V68"], other: ["V65 official"], own[1]: ["V68"]} and got[0][1][0] == "V65 official"


def test_the_owners_own_pair_gets_the_same_help(tmp_path, monkeypatch):
    import v59_owner_pair as owner
    world68(tmp_path)
    a, b = [S.fixture(f) for f in S.S67.open_matches(tmp_path, LOCK, DAY)][:2]
    monkeypatch.setattr(owner, "extras", lambda day: [("unofficial", {"asked": LOCK.isoformat(), "games": tuple({k: f[k] for k in ("home_team_id", "away_team_id", "home_team", "away_team")} for f in (a, b))})] if day == DAY else [])
    assert {f["fixture_id"]: who for f, who in K.subjects(tmp_path, DAY, LOCK - timedelta(minutes=5))} == {a["fixture_id"]: ["V65 unofficial"], b["fixture_id"]: ["V65 unofficial"]}


# ------------------------------------------------------------------ present, missing, old

def test_an_empty_injury_answer_means_not_known_and_never_that_nobody_is_out(tmp_path):
    _, rec = decided(tmp_path)
    f = rec["fixtures"][0]
    Q.keep_part(tmp_path, "injuries", f, {"teams": {"home": [], "away": []}, "rows": 0}, LOCK - timedelta(hours=1))
    c = card_of(tmp_path, f, LOCK + timedelta(minutes=2))
    for name in ("injuries", "suspensions"):
        x = item(c, name)
        assert x["state"] == "missing" and x["words"].startswith("not known")
    assert "nobody" not in json.dumps(c).casefold() and "everybody" not in json.dumps(c).casefold()


def test_the_card_names_each_item_with_its_state_source_and_time(tmp_path):
    _, rec = decided(tmp_path)
    f, at = rec["fixtures"][0], LOCK + timedelta(minutes=2)
    Q.keep_part(tmp_path, "injuries", f, {"teams": {"home": [{"id": "9", "name": "A. Keeper", "type": "Missing Fixture", "reason": "Knee Injury"}], "away": [{"id": "8", "name": "B. Back", "type": "Missing Fixture", "reason": "Red Card"}]}, "rows": 2}, LOCK - timedelta(hours=1))
    c = card_of(tmp_path, f, at)
    assert [x["item"] for x in c["items"]] == list(K.ITEMS) and {x["state"] for x in c["items"]} <= {"present", "missing", "old", "conflict"}
    assert item(c, "injuries")["state"] == "present" and "A. Keeper" in item(c, "injuries")["words"] and "B. Back" in item(c, "suspensions")["words"] and item(c, "injuries")["source"] == "API-Football"
    assert item(c, "prices")["state"] == "present" and item(c, "kickoff time")["state"] == "present" and item(c, "teams")["state"] == "present" and item(c, "line-ups")["state"] == "missing"
    assert all(x["at"] for x in c["items"] if x["state"] == "present") and c["weight_in_any_forecast"] == 0
    late = card_of(tmp_path, f, LOCK + timedelta(hours=5, minutes=30))
    assert item(late, "prices")["state"] == "old"


def test_claude_is_asked_only_for_what_is_missing(tmp_path):
    _, rec = decided(tmp_path)
    f = rec["fixtures"][0]
    c = card_of(tmp_path, f, LOCK + timedelta(minutes=2))
    assert K.missing(c) == ["injuries", "suspensions", "goalkeepers"]
    Q.keep_part(tmp_path, "injuries", f, {"teams": {"home": [{"id": "9", "name": "A. Keeper", "type": "Missing Fixture", "reason": "Knee Injury"}], "away": [{"id": "8", "name": "B. Back", "type": "Missing Fixture", "reason": "Red Card"}]}, "rows": 2}, LOCK - timedelta(hours=1))
    assert K.missing(card_of(tmp_path, f, LOCK + timedelta(minutes=2))) == ["goalkeepers"]
    claude = Claude()
    A.run_agent(A.Work(tmp_path, ticking(LOCK + timedelta(seconds=30), .01), {}), "pair-selection")
    helped(tmp_path, LOCK + timedelta(minutes=2), claude)
    words = [b["messages"][0]["content"] for b in claude.sent if "who will miss" in b["messages"][0]["content"]]
    assert len(words) == 2 and sorted("Look only for: goalkeepers." in w for w in words) == [False, True] and any("Look only for: injuries, suspensions, goalkeepers." in w for w in words)


# ------------------------------------------------------------------ what Claude says beyond absences

def said(**more):
    return {"opened": ["https://one.example/a", "https://two.example/b"], "absent": [], "pages": [], **more}


PAGES = {"https://one.example/a": page("Farid Chaal in goal", "kick-off 20:00", "Mellala is fit"), "https://two.example/b": page("Mellala is out", "kick-off 21:00")}


def test_goalkeepers_kickoffs_and_conflicts_count_only_when_they_stand_on_opened_pages():
    x = said(goalkeepers=[{"side": "home", "latin": "Farid Chaal", "pages": [[1, "Farid Chaal"]]}, {"side": "away", "latin": "Invented One", "pages": [[2, "Invented One"]]}],
             kickoff=[[1, "19:00", "20:00"], [2, "20:00", "21:00"], [2, "18:00", "22:15"]],
             conflicts=[{"about": "Is Mellala fit?", "one": [1, "Mellala is fit"], "other": [2, "Mellala is out"]}, {"about": "made up", "one": [1, "not there"], "other": [2, "Mellala is out"]}, {"about": "one site twice", "one": [1, "Mellala is fit"], "other": [1, "Farid Chaal in goal"]}],
             favourite_could_fail="x"*500)
    got, left = H.checked_news(x, PAGES, FIX, NOW)
    assert [(g["side"], g["name"], g["sites"]) for g in got["goalkeepers"]] == [("home", "Farid Chaal", ["one.example"])]
    assert [(k["utc"], k["site"]) for k in got["kickoff"]] == [("19:00", "one.example"), ("20:00", "two.example")]
    assert [c["about"] for c in got["conflicts"]] == ["Is Mellala fit?"] and got["conflicts"][0]["sites"] == ["one.example", "two.example"]
    assert len(got["favourite_could_fail"]) <= 220 and left["names that do not stand on the page"] >= 1


def test_another_kickoff_time_on_a_page_is_a_conflict_on_the_card(tmp_path):
    _, rec = decided(tmp_path)
    f = rec["fixtures"][0]
    ours = C.utc(f["kickoff_utc"])
    ask = {"kind": "news", "received": (LOCK + timedelta(minutes=2)).isoformat(), "found": {"absent": [], "expected": [], "goalkeepers": [], "conflicts": [], "favourite_could_fail": "", "kickoff": [{"utc": (ours + timedelta(hours=1)).strftime("%H:%M"), "as_written": "21:00", "site": "one.example"}]}, "pages": [], "dollars": .02, "model": "m"}
    c = K.with_finds(card_of(tmp_path, f, LOCK + timedelta(minutes=3)), [ask])
    assert item(c, "kickoff time")["state"] == "conflict" and "one.example" in item(c, "kickoff time")["words"]


# ------------------------------------------------------------------ inside the worker

def test_v65s_pair_gets_news_and_lineups_and_nothing_official_changes(tmp_path):
    rows, rec = decided(tmp_path)
    own = [f["fixture_id"] for f in rec["fixtures"]]
    others = named(tmp_path, [r["fixture_id"] for r in rows if r["fixture_id"] not in own][:2])
    prints = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in tmp_path.rglob("*") if p.is_file() and "helper" not in p.parts and "agents" not in p.parts and "usage" not in p.parts}
    A.run_agent(A.Work(tmp_path, ticking(LOCK + timedelta(seconds=30), .01), {}), "pair-selection")
    for n in range(3):
        helped(tmp_path, LOCK + timedelta(minutes=2 + 5*n), Claude())
    for f in others:
        assert H.asks(tmp_path, DAY, f["fixture_id"], "news")
        c = C.read(K.path(tmp_path, DAY, f["fixture_id"]))
        assert item(c, "injuries")["state"] == "present" and item(c, "injuries")["source"] == "one.example" and c["for"] == ["V65 official"] and c["cost"] > 0
    first = min(C.utc(f["kickoff_utc"]) for f in others)
    at = first - timedelta(minutes=51)
    A.run_agent(A.Work(tmp_path, ticking(at - timedelta(seconds=9), .01), {}), "pair-selection")
    helped(tmp_path, at, Claude())
    f = next(f for f in others if C.utc(f["kickoff_utc"]) == first)
    x = item(C.read(K.path(tmp_path, DAY, f["fixture_id"])), "line-ups")
    assert x["state"] == "present" and x["source"] == "one.example, two.example"
    assert {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in prints} == prints and S.decision(tmp_path, DAY) == rec


def test_a_card_never_changes_after_the_kickoff_and_is_compared_with_the_score(tmp_path):
    rows, rec = decided(tmp_path)
    fs = named(tmp_path, [f["fixture_id"] for f in rec["fixtures"]])
    A.run_agent(A.Work(tmp_path, ticking(LOCK + timedelta(seconds=30), .01), {}), "pair-selection")
    helped(tmp_path, LOCK + timedelta(minutes=2), Claude())
    path = K.path(tmp_path, DAY, fs[0]["fixture_id"])
    before, card = path.read_bytes(), C.read(path)
    late = MIDNIGHT + timedelta(hours=14)
    side = card["favourite"]["side"]
    finish(tmp_path, rows, {r["fixture_id"]: (0, 2) if side == "home" else (2, 0) for r in rows}, late)
    helped(tmp_path, late + timedelta(minutes=5), Claude())
    assert path.read_bytes() == before
    x = C.read(U.compared_path(tmp_path, DAY, fs[0]["fixture_id"], "score"))
    assert x["favourite"] == side and x["favourite_won"] is False and x["score"] in ("0-2", "2-0") and x["missing_at_kickoff"]
    assert U.record(tmp_path)["score"]["matches"] == 2 and U.record(tmp_path)["score"]["favourite_failed"] == 2


# ------------------------------------------------------------------ the two pages

def test_both_pages_show_found_missing_source_time_and_cost(tmp_path):
    import matchday_site as site
    import v68_site as page68
    rows, rec = decided(tmp_path)
    named(tmp_path, [f["fixture_id"] for f in rec["fixtures"]])
    A.run_agent(A.Work(tmp_path, ticking(LOCK + timedelta(seconds=30), .01), {}), "pair-selection")
    helped(tmp_path, LOCK + timedelta(minutes=2), Claude())
    page68._CACHE.clear()
    day = page68.payload(tmp_path, LOCK + timedelta(minutes=4), DAY)["day"]
    own = site._data_check(tmp_path, LOCK + timedelta(minutes=4))
    json.dumps([day, own], allow_nan=False)
    assert len(day["helper"]["checks"]) == 2 and own["days"][DAY] == [c for c in day["helper"]["checks"] if "V65 official" in c["for"]]
    c = own["days"][DAY][0]
    assert "injuries" in c["found"] and "line-ups" in c["still_missing"] and all({"item", "state", "words", "source", "at"} == set(x) for x in c["items"]) and c["cost"] > 0
    assert own["today"]["limit"] == 5. and own["today"]["total"] > 0
    for text in ((page68.WEB/"app.js").read_text(), (page68.WEB.parent/"matchday_web/app.js").read_text()):
        assert "Data check" in text and "not known" in text


def test_a_page_without_any_card_still_opens(tmp_path):
    import matchday_site as site
    assert site._data_check(tmp_path, LOCK)["days"] == {}


def test_one_confirmed_team_is_said_and_the_other_stays_missing():
    card = {"items": [{"item": k, "state": "missing", "words": "", "source": None, "at": None} for k in K.ITEMS], "fixture": {"kickoff_utc": "2026-12-31T19:00:00+00:00"}, "conflicts": [], "favourite_could_fail": None, "expected_line_ups": []}
    ask = {"kind": "line-ups", "received": "2026-12-31T18:10:00+00:00", "model": "m", "dollars": .1, "pages": [], "found": {"state": "one team confirmed by two sites", "home": ["a"]*11, "away": None, "sites": ["one.example", "two.example"], "pages": []}}
    x = item(K.with_finds(card, [ask]), "line-ups")
    assert x["state"] == "missing" and x["words"] == "one team's is confirmed by two sites, the other team's is not"
