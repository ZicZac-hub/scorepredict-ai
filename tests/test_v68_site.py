"""V68's page says what the records say, marks V65 as the official pick, and shows no score of a damaged record."""
from datetime import timedelta
import json
import re
import shutil
import subprocess

import pytest

import v68_config as C
import v68_results as R
import v68_select as S
import v68_site as W
import v68_worker as K
from v67_world import put
from v68_world import DAY, LOCK, MIDNIGHT, REPO, decided, finish, first_day, ticking, world68  # noqa: F401

LATER = MIDNIGHT + timedelta(hours=14)


@pytest.fixture(autouse=True)
def empty_memory():
    W._CACHE.clear()


def shown(root, now, day=None):
    W._CACHE.clear()
    out = W.payload(root, now, day)
    json.dumps(out, allow_nan=False)
    return out


def test_a_day_without_a_pair_shows_no_scores_and_says_why(tmp_path):
    world68(tmp_path)
    p = shown(tmp_path, MIDNIGHT - timedelta(hours=8))
    assert p["day"]["day"] == DAY and p["day"]["state"] == "researching" and "double" not in p["day"] and p["day"]["lock_at"] == MIDNIGHT.isoformat()
    assert p["day"]["official"] == {"state": "none", "why": "V65 has no saved official double for this day yet"}
    assert p["record"]["history"] == [] and len(p["system"]["agents"]) == 27 and {a["state"] for a in p["system"]["agents"]} == {"not started"} and p["system"]["database"] is None
    assert p["system"]["claude_today"] == {"day": (MIDNIGHT - timedelta(hours=8)).date().isoformat(), "V65": 0., "V68": 0., "total": 0., "limit": 5., "left": 5.}
    assert p["system"]["integrity"] == {"summary": None, "problems": None, "finished": None} == p["system"]["auditor"]      # the page reads these before the first pass


def test_a_provisional_pair_is_marked_as_one(tmp_path):
    world68(tmp_path)
    at = MIDNIGHT - timedelta(seconds=50)
    S.outlooks(tmp_path, [DAY], ticking(at), C.settings(tmp_path))
    d = shown(tmp_path, at + timedelta(seconds=10))["day"]
    assert d["state"] == "ready" and d["locked"] is False and len(d["double"]["lines"]) == 5 and not d["seal"]
    assert next(r["a"] for r in d["why_this"] if "locked" in r["q"]).startswith("Not yet")


def test_the_locked_pick_is_the_record_and_nothing_else(tmp_path):
    _, rec = decided(tmp_path)
    p = shown(tmp_path, LOCK + timedelta(minutes=5))
    d = p["day"]
    assert d["state"] == "locked" and d["seal"] == rec["sha256"] and [[x["a"], x["b"]] for x in d["double"]["lines"]] == rec["lines"] and d["double"]["coverage"] == rec["coverage"]
    for x in d["double"]["lines"]:
        for k in C.ENGINES:
            assert x["votes"][k] is ([x["a"], x["b"]] in rec["engines"][k]["lines"])
        assert x["agree"] == sum(x["votes"].values())
    assert len(d["alternatives"]) >= 5 and len(d["left_out"]) == 15 and {w["name"] for w in d["ways"]} >= set("ABCDEFGHI")
    want = ("How many matches", "How many pairs", "left out", "Why these two", "likelier pair", "V65 say", "V66 say", "V67 say", "Claude", "weighted", "goals", "exact scores", "the five likeliest", "break every line", "less certain", "missing", "locked")
    asked = " ".join(r["q"] for r in d["why_this"])
    assert [w for w in want if w not in asked] == []
    claude = next(r["a"] for r in d["why_this"] if "Claude" in r["q"])
    assert "Nothing yet" in claude                                    # no research is claimed that was not done


def test_a_whole_pass_fills_every_part_of_the_page(tmp_path):
    world68(tmp_path)
    K.run(tmp_path, ticking(LOCK, .01), {})
    p = shown(tmp_path, LOCK + timedelta(minutes=3))
    r = p["day"]["research"]
    assert len(r) == 2 and all(m["dossier"] and m["dossier"]["courses"]["draws"] >= 100_000 and [x["name"] for x in m["models"]] == list(W.ALL) for m in r)
    assert {a["state"] for a in p["system"]["agents"]} == {"running"} and p["system"]["telegram"]["mode"] == "dry run" and p["system"]["telegram"]["log"]
    assert p["record"]["protocol"]["needed"]["promotion"]["matches"] == 1000 and p["ahead"][0]["matches"]


def test_the_result_the_review_and_the_record(tmp_path):
    rows, rec = decided(tmp_path)
    got = {f["fixture_id"]: tuple(map(int, s.split("-"))) for f, s in zip(rec["fixtures"], rec["lines"][1])}
    finish(tmp_path, rows, got, LATER)
    K.run(tmp_path, ticking(LATER, .01), {}, only=["result-settlement", "accuracy"])
    p = shown(tmp_path, LATER + timedelta(minutes=2), DAY)
    assert p["day"]["state"] == "won" and [x["hit"] for x in p["day"]["double"]["lines"]] == [False, True, False, False, False] and [m["score"] for m in p["day"]["double"]["matches"]] == rec["lines"][1]
    assert p["day"]["review"]["winning_line"] == 2 and p["record"]["history"][0]["state"] == "won" and p["record"]["board"]["main"]["won"] == 1


def test_a_damaged_record_shows_no_scores(tmp_path):
    _, rec = decided(tmp_path)
    (tmp_path/"v68/decisions"/f"{DAY}.json").write_text(json.dumps({**rec, "lines": [["5-5", "5-5"]]*5}))
    d = shown(tmp_path, LOCK + timedelta(minutes=5))["day"]
    assert d["state"] == "invalid" and "double" not in d and "withheld" in d["why"][0]


def test_a_pair_v65_has_only_named_shows_no_scores(tmp_path, monkeypatch):
    import v65_early
    world68(tmp_path)
    monkeypatch.setattr(v65_early, "nomination", lambda day, root=None: {"asked": "2026-12-29T07:00:00+00:00", "games": [{"home_team": "Home 1", "away_team": "Away 1"}, {"home_team": "Home 2", "away_team": "Away 2"}]} if day == DAY else None)
    o = shown(tmp_path, MIDNIGHT - timedelta(hours=8))["day"]["official"]
    assert o == {"state": "named", "matches": ["Home 1 v Away 1", "Home 2 v Away 2"], "asked": "2026-12-29T07:00:00+00:00"}


def test_v65_stands_as_the_official_pick(tmp_path):
    _, rec = decided(tmp_path)
    put(tmp_path/"zz_agents/exact_five_big/decisions"/f"{DAY}.json", {"legs": [{"fixture": f} for f in rec["fixtures"]], "lines": rec["lines"], "coverage": .1, "cutoff": rec["cutoff"], "issued": rec["issued"], "prediction_engine": "V65"})
    o = shown(tmp_path, LOCK + timedelta(minutes=5))["day"]["official"]
    assert o["engine"] == "V65" and o["lines"] == rec["lines"] and o["state"] == "pending"


@pytest.mark.parametrize("day", ["2026-13-45", "<script>", "", None, "../../etc", "1999-01-01"])
def test_a_strange_day_in_the_address_breaks_nothing(tmp_path, day):
    world68(tmp_path)
    p = shown(tmp_path, MIDNIGHT - timedelta(hours=8), day)
    assert p["day"]["day"] in (DAY, "1999-01-01") and (p["day"]["state"] == "off") is (day == "1999-01-01")


class Page:
    """As much of Streamlit as ``render`` touches."""

    def __init__(self, asked=None, params=None):
        self.session_state, self.query_params, self.said = {"ziczac_v68": asked} if asked else {}, params or {}, []

    def markdown(self, text, unsafe_allow_html=False):
        self.said.append(text)


def test_an_open_page_gets_only_what_changed(tmp_path, monkeypatch):
    decided(tmp_path)
    sent = []
    monkeypatch.setattr(W, "_component", lambda: lambda **kw: sent.append(kw))
    W.render(Page(), tmp_path)
    whole = sent[0]["data"]
    W.render(Page({"at": 5, "have": whole["mark"], "day": whole["day"]["day"]}), tmp_path)
    assert set(sent[1]["data"]) == {"same", "mark", "now", "answers"} and sent[1]["data"]["answers"] == 5
    (tmp_path/"v68/weights.json").write_text("{}")
    W._CACHE.clear()
    W.render(Page(), tmp_path)
    assert "could not be read" in sent[2]["data"]["problem"] and "ValueError" in sent[2]["data"]["problem"]


def test_the_page_puts_no_text_in_as_markup_and_asks_nobody_else():
    script = (REPO/"v68_web/app.js").read_text(encoding="utf-8")
    for word in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "fetch(", "XMLHttpRequest", "localStorage"):
        assert word not in script, word
    page = (REPO/"v68_web/index.html").read_text(encoding="utf-8") + (REPO/"v68_web/app.css").read_text(encoding="utf-8")
    assert not re.search(r"https?://", page) and (REPO/"v68_web/fonts/anton.woff").exists()
    assert "Gamble responsibly" in script and "stays the official pick" in script


def test_the_page_never_writes(tmp_path):
    decided(tmp_path)
    before = {p: p.stat().st_mtime_ns for p in tmp_path.rglob("*") if p.is_file()}
    shown(tmp_path, LOCK + timedelta(minutes=5))
    assert {p: p.stat().st_mtime_ns for p in tmp_path.rglob("*") if p.is_file()} == before
    assert R and S


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_the_page_script_can_be_read_by_a_browser(tmp_path):
    """One apostrophe in a sentence leaves the whole page empty, and no other test here runs the script."""
    copy = tmp_path/"app.mjs"
    copy.write_bytes((REPO/"v68_web/app.js").read_bytes())
    got = subprocess.run(["node", "--check", str(copy)], capture_output=True, text=True, timeout=60)
    assert got.returncode == 0, got.stderr
