"""The permanent hit/miss record (27 Dec 2026): complete, never shortened, and unable to change a pick."""
import csv
import io
from datetime import timedelta

import pytest

import hit_miss as H
import unofficial_pair as U
from test_unofficial_pair import extra, saved                                             # noqa: F401
from test_v61_owner_lock import DAY, KO, MIDNIGHT, base, named                            # noqa: F401
from test_zz_agent_v57 import context

pytestmark = pytest.mark.v56_site
LATER = KO + timedelta(hours=5)


def finals(monkeypatch, scores, state="verified"):
    """Both matches of every pick end with these scores, in order."""
    ends = []

    def leg_state(*_):
        ends[:] = ends or list(scores)
        return {"state": state, "score": ends.pop(0) if state == "verified" else None, "reason": "awaiting_result"}
    monkeypatch.setattr(U.settle, "leg_state", leg_state)


def row(root):
    return base.read(H.folder(root) / "unofficial" / (DAY + ".json"))


@pytest.fixture
def pick(extra):                                                                          # noqa: F811
    extra["lock"](MIDNIGHT)
    return extra["root"]


@pytest.mark.parametrize("line", [2, None])
def test_a_pick_is_saved_with_its_result(pick, monkeypatch, line):
    before = saved(pick)
    scores = before["lines"][line] if line is not None else ["7-0", "0-7"]
    finals(monkeypatch, scores)
    out = H.update(context(pick, LATER))
    got = row(pick)
    assert got["result"] == ("MISS" if line is None else "HIT") and out["unofficial"][got["result"]] == 1
    assert got["winning_line"] == (None if line is None else line + 1)
    assert [m["score"] for m in got["matches"]] == scores and got["lines"] == before["lines"]
    assert got["chances"] == pytest.approx(before["chances"], abs=2e-6)
    assert saved(pick) == before                       # the decision itself is only read
    shown = list(csv.DictReader(io.StringIO((H.folder(pick) / "record.csv").read_text(encoding="utf-8"))))
    assert [(r["day"], r["kind"], r["result"]) for r in shown] == [(DAY, "unofficial", got["result"])]


def test_waiting_then_final_then_unchanged(pick, monkeypatch):
    finals(monkeypatch, (), "pending")
    H.update(context(pick, KO))
    assert row(pick)["result"] == "PENDING"
    finals(monkeypatch, saved(pick)["lines"][0])
    H.update(context(pick, LATER))
    first = row(pick)
    assert first["result"] == "HIT" and first["earlier"] == []
    H.update(context(pick, LATER + timedelta(hours=1)))
    assert row(pick) == first


def test_a_corrected_final_replaces_the_grade_and_keeps_the_old_one(pick, monkeypatch):
    finals(monkeypatch, saved(pick)["lines"][0])
    H.update(context(pick, LATER))
    finals(monkeypatch, ["7-0", "0-7"])
    H.update(context(pick, LATER + timedelta(hours=1)))
    got = row(pick)
    assert got["result"] == "MISS" and [e["result"] for e in got["earlier"]] == ["HIT"]


def test_a_saved_result_outlives_its_sources(pick, monkeypatch):
    finals(monkeypatch, saved(pick)["lines"][0])
    H.update(context(pick, LATER))
    kept, path = row(pick), U.path_of(pick, DAY)
    finals(monkeypatch, (), "pending")                 # the stored final went missing
    H.update(context(pick, LATER))
    assert row(pick) == kept
    changed = {k: v for k, v in saved(pick).items() if k != "record_sha256"} | {"lines": [["0-0", "0-0"]]*5}
    path.write_text(__import__("json").dumps(base.seal(changed)), encoding="utf-8")
    assert H.update(context(pick, LATER))["not_saved"] == ["unofficial " + DAY] and row(pick) == kept
    path.unlink()
    assert H.update(context(pick, LATER))["unofficial"]["HIT"] == 1 and row(pick) == kept


def test_an_invalid_decision_is_never_added(pick, monkeypatch):
    finals(monkeypatch, ["0-0", "0-0"])
    changed = {k: v for k, v in saved(pick).items() if k != "record_sha256"} | {"lines": [["0-0", "0-0"]]*5}
    U.path_of(pick, DAY).write_text(__import__("json").dumps(base.seal(changed)), encoding="utf-8")
    assert H.update(context(pick, LATER))["not_saved"] == ["unofficial " + DAY] and row(pick) is None
