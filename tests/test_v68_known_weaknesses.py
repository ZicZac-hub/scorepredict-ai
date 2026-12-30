"""The V65 and V65.1 faults that were still on main on 31 December 2026. Each test failed before its repair.

Numbers are those of section 16 of the V68 brief. The faults of the engine's own rules (the shortlist, the discounts, the
different cutoffs, unquoted scores, shared requirements, unequal comparisons) are measured in ``research/v68`` and avoided in
V68. V65's official rules stay as the owner approved them.
"""
from datetime import timedelta
import json

import numpy as np
import pytest

import v51_sources as S
import v64_data as data
import v64_worker as v64
import v65_1_worker as W
import v65_early as E
import v65_site as site
import v67_select as S67
import zz_agent_v65 as Z65
from test_v61_owner_lock import DAY, MIN, named                                                  # noqa: F401
from test_v64_worker import KO, fixture
from test_v65_agents import _register_row
from test_v65_early import OPENS, _listed, _row, KO as EARLY_KO, ahead                          # noqa: F401
from test_v65_1_worker import CHOSEN, root                                                       # noqa: F401
from v65_help import put
from zz_agent_tools import write

pytestmark = pytest.mark.v56_site
HOUR = timedelta(hours=1)


# ------------------------------------------------------------------ 1. V65.1 missed its checkpoints

def test_1_the_shadow_worker_stays_until_its_next_checkpoint(root, monkeypatch):                    # noqa: F811
    """GitHub started the timer 7 times in 60 hours. A run that ended because nothing was due within 75 minutes left
    midnight, 60 and 25 minutes before kickoff to the next one, which came hours later."""
    clock = {"now": CHOSEN + 5*MIN, "mono": 0.}

    def sleep(seconds):
        clock["now"] += timedelta(seconds=seconds)
        clock["mono"] += seconds
    monkeypatch.setattr(W, "_now", lambda: clock["now"])
    monkeypatch.setattr(W.time, "monotonic", lambda: clock["mono"])
    monkeypatch.setattr(W.time, "sleep", sleep)
    monkeypatch.setattr(W, "_git", lambda *a: type("R", (), {"returncode": 0, "stdout": ""})())
    monkeypatch.setattr(W, "publish", lambda: True)
    real, passes = W.run, []

    def run():
        passes.append(clock["now"])
        return real(root["root"], clock["now"].isoformat(), {})
    monkeypatch.setattr(W, "run", run)
    assert W.next_due(root["root"], clock["now"]) - clock["now"] < 40*HOUR
    assert W.watch(280) is True                              # something is still to come: the next run goes on
    assert clock["mono"] >= 270*60 and len(passes) < 90      # it waited its whole time, and did not work without need


# ------------------------------------------------------------------ 2. and 3. an answer without coverage is no injury list

def _injuries(tmp_path, monkeypatch, coverage, rows=0, teams=None):
    S.save_part(tmp_path, "live", "5", "injuries", {"rows": rows, "teams": teams or {"home": [], "away": []}}, KO - HOUR)
    monkeypatch.setattr(S, "league_coverage", lambda *a: {} if coverage is None else {"injuries": coverage})
    return data.team_news(tmp_path, {**fixture("5"), "league_id": 39}, KO)


@pytest.mark.parametrize("coverage, status, known", [(False, "feed_not_covered", False), (None, "feed_unknown", False), (True, "none_reported", True)])
def test_2_an_empty_answer_counts_as_a_list_only_where_the_provider_has_one(tmp_path, monkeypatch, coverage, status, known):
    news = _injuries(tmp_path, monkeypatch, coverage)
    assert news["injury_status"] == status and (news["missing"] is not None) is known
    label = dict(v64.EVIDENCE)["injury list"]
    assert bool(label({"scores": 1, "offered": 1, "measured": 9}, 1, news)) is known


def test_2_a_listed_player_counts_whatever_the_coverage_says(tmp_path, monkeypatch):
    news = _injuries(tmp_path, monkeypatch, False, 1, {"home": [{"id": "9", "type": "Missing Fixture"}], "away": []})
    assert news["injury_status"] == "reported" and news["missing"] == {"home": 1, "away": 0}


def test_2_no_answer_is_not_checked(tmp_path):
    assert data.team_news(tmp_path, fixture("5"), KO)["injury_status"] == "not_checked"


def test_3_the_page_does_not_repeat_a_wrong_label_of_an_older_record():
    leg = {"fixture": {"home_team": "A", "away_team": "B"}, "injury_feed": False}
    note = {"state": "combined", "why": None, "moved_from_v63": .01, "v64": {"evidence": {"have": ["exact-score prices", "goal prices", "injury list"]}}}
    said = site._evidence(note, leg)
    assert "injury list" not in said["without_weight"] and any(x.startswith("injury list") for x in said["missing"])
    assert "injury list" in site._evidence(note, {**leg, "injury_feed": True})["without_weight"]


# ------------------------------------------------------------------ 4. an empty allowance is not an empty list

def test_4_pages_left_over_when_the_allowance_is_used_are_said(ahead):                              # noqa: F811
    store = ahead["root"]
    _listed(store, [_row(1, 10, EARLY_KO), _row(2, 11, EARLY_KO), _row(3, 12, EARLY_KO)])
    sent = []

    def fetch(query, rows):
        sent.append(query["league"])
        return True
    note = E.collect(store, OPENS, fetch, lambda q: q["league"] in sent, 1)
    assert note["asked"] == 1 and note["left"] == 2 and note["allowance_used"] is True              # it said nothing was left
    assert E.collected(store, OPENS + MIN, DAY)                                                    # nobody waits for what cannot come
    monkey = {"day": DAY, "at": (OPENS + MIN).isoformat(), "asked": 1, "left": 2, "allowance_used": False}
    put(store / "v47_pro_five" / E.COLLECTED, monkey)
    assert not E.collected(store, OPENS + 2*MIN, DAY)


def test_4_the_testing_engine_reads_the_same_note(tmp_path):
    at = S67.C.opens("2027-01-10") + timedelta(minutes=20)
    note = {"day": "2027-01-10", "at": (at - MIN).isoformat(), "asked": 1, "left": 2}
    put(tmp_path / "v47_pro_five/ahead_prices.json", note)
    assert not S67.prices_in(tmp_path, "2027-01-10", at)
    put(tmp_path / "v47_pro_five/ahead_prices.json", {**note, "allowance_used": True})
    assert S67.prices_in(tmp_path, "2027-01-10", at)


# ------------------------------------------------------------------ 5. one match is one observation

def test_5_a_match_registered_twice_is_compared_once(tmp_path, monkeypatch):
    import v47_pro_five as V
    saved = Z65.base.seal({"fixture": fixture("5")})
    write(tmp_path / "v47_pro_five/v52_game_sets/2027-01-03/5.json", saved)

    def row(made):
        body = {k: v for k, v in _register_row(source=saved["record_sha256"], made=made).items() if k != "sha256"}
        body.update(inputs=Z65.INPUTS, v63=body["v64"], market=body["v64"])
        return {**body, "sha256": V.digest(body)}
    monkeypatch.setattr(Z65.settle, "leg_state", lambda *a: {"state": "verified", "score": "1-1"})
    path = tmp_path / "zz_agents/v65/register/2027-01-03.jsonl"
    path.parent.mkdir(parents=True)
    path.write_text("\n".join(json.dumps(row(KO - n*MIN)) for n in (30, 20, 30)))
    got = Z65.match_table(tmp_path, KO + timedelta(days=1), {})
    assert got["compared"] == 1 and got["issued"]["matches"] == 1 and got["states"]["duplicate"] == 2


# ------------------------------------------------------------------ 10. a score nobody quotes is not impossible

def test_10_v68s_sources_keep_a_chance_for_every_exact_score():
    import v67_math as X
    f = X.grid(np.outer([.3, .3, .2, .1, .05, .03, .01, .005, .003, .001, .001], [.35, .3, .2, .1, .03, .01, .005, .002, .001, .001, .001]))
    quoted = np.zeros((11, 11), dtype=bool)
    quoted[:3, :3] = True
    q, how = X.combine(f, f, quoted, .9)
    assert how == "quoted scores" and (q[X.EXACT] > 0).all()
