"""Every reader of a final score agrees on what counts and on what was known when (23 Dec 2026)."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

import pytest

import result_recheck
import v47_pro_five as V
import v51_settle as settle
import v53_slate as slate
import v62_late_locks as late
import zz_agent_tasks as T
from zz_agent_tools import write

REAL = Path(__file__).resolve().parents[1] / "data"
KO = datetime(2026, 12, 20, 15, tzinfo=timezone.utc)
HOUR = timedelta(hours=1)
NOW = KO + 48*HOUR
LEG = {"provider": "API-Football", "fixture_id": "10", "home_team_id": "1", "away_team_id": "2", "home_team": "A", "away_team": "B",
       "kickoff_utc": KO.isoformat()}


def final(h=1, a=1, *, seen=2, fid="10", **change):
    return {"provider": "API-Football", "fixture_id": fid, "home_team_id": "1", "away_team_id": "2", "home_goals": h, "away_goals": a,
            "status": "FT", "score_basis": "regulation", "kickoff_utc": KO.isoformat(),
            "verified_at_utc": (KO + seen*HOUR).isoformat(), **change}


def store(root, *rows):
    for row in rows:
        write(root / "v47_pro_five/results" / f"{row['fixture_id']}.json", row)


def settled_elsewhere(root, row, name="s"):
    write(root / "prospective_ledger/settlements" / f"{name}.json", row)


def corrected(root, *steps, fid="10"):
    write(root / "v47_pro_five/result_corrections" / f"{fid}.json", {"fixture_id": fid, "provider": "API-Football", "history": [
        {"from": "1-1", "to": to, "provider_status": status, "confirmed_at_utc": (KO + at*HOUR).isoformat() if type(at) in (int, float) else at}
        for at, to, status in steps]})


def voided(root, at, fid="10"):
    write(root / "v47_pro_five/void" / f"{fid}.json", {"provider": "API-Football", "fixture_id": fid, "status": "ABD",
          "original_kickoff_utc": KO.isoformat(), "recorded_at_utc": (KO + at*HOUR).isoformat()})


def both(root, now=NOW, leg=LEG):
    """The engine's reader (website, records, official grading) and the audit's own, as (state, score)."""
    got = settle.leg_state(root, leg, (KO - HOUR).isoformat(), V._results(root), now)
    raw = T.leg_final(root, leg, T.raw_finals(root, now)[0], now)
    engine = got["state"], got["score"]
    assert engine == (raw if raw[0] != "mismatch" else ("pending", None)), (got, raw)
    return engine


def test_a_plain_final_and_its_receipt(tmp_path):
    store(tmp_path, final())
    assert both(tmp_path) == ("verified", "1-1") and both(tmp_path, KO + HOUR) == ("pending", None)
    assert both(tmp_path, KO + 2*HOUR) == ("verified", "1-1")
    assert both(tmp_path, leg={**LEG, "kickoff_utc": (KO + 31*timedelta(minutes=1)).isoformat()}) == ("void", None)
    assert both(tmp_path, leg={**LEG, "kickoff_utc": (KO + 30*timedelta(minutes=1)).isoformat()}) == ("verified", "1-1")


@pytest.mark.parametrize("change", [
    {"home_goals": None}, {"home_goals": -1}, {"home_goals": True}, {"away_goals": "1"}, {"away_goals": 1.0},
    {"verified_at_utc": None}, {"verified_at_utc": "soon"}, {"verified_at_utc": KO.isoformat()}, {"verified_at_utc": (KO - HOUR).isoformat()},
    {"provider": "Other"}, {"score_basis": "penalties"}, {"score_basis": "extra_time"}, {"status": "2H"}, {"status": "NS"},
    {"home_team_id": "9"}, {"home_team_id": "2", "away_team_id": "1"}, {"kickoff_utc": "?"}])
def test_an_unusable_final_counts_nowhere_and_stops_no_other_match(tmp_path, change):
    store(tmp_path, final(**change), final(2, 0, fid="11"))
    assert both(tmp_path) == ("pending", None)
    assert both(tmp_path, leg={**LEG, "fixture_id": "11"}) == ("verified", "2-0")


def test_a_correction_counts_from_its_confirmation(tmp_path):
    store(tmp_path, final())
    corrected(tmp_path, (6, "2-1", "FT"))
    assert both(tmp_path, KO + 5*HOUR) == ("verified", "1-1") and both(tmp_path, KO + 6*HOUR) == ("verified", "2-1")


def test_a_malformed_correction_hides_nothing(tmp_path):
    store(tmp_path, final())
    for bad in ("2:1", "-1-2", "", "2-1-0", "x-1"):
        corrected(tmp_path, (6, "2-1", "FT"), (8, bad, "FT"))
        assert both(tmp_path) == ("verified", "2-1"), bad
        corrected(tmp_path, (6, bad, "FT"))
        assert both(tmp_path) == ("verified", "1-1"), bad
    corrected(tmp_path, ("yesterday", "3-3", "FT"), (6, "2-1", "FT"))
    assert both(tmp_path) == ("verified", "2-1")


def test_corrections_are_applied_in_time_order_with_a_void_and_a_return(tmp_path):
    store(tmp_path, final())
    corrected(tmp_path, (12, "2-2", "FT"), (6, "2-1", "FT"), (9, "void", "ABD"))       # stored out of order
    voided(tmp_path, 9)
    seen = [both(tmp_path, KO + h*HOUR) for h in (3, 7, 10, 13)]
    assert seen == [("verified", "1-1"), ("verified", "2-1"), ("void", None), ("verified", "2-2")]


def test_a_later_void_does_not_reach_back(tmp_path):
    store(tmp_path, final())
    voided(tmp_path, 20)
    assert both(tmp_path, KO + 10*HOUR) == ("verified", "1-1") and both(tmp_path) == ("void", None)


def test_two_finals_that_disagree_count_for_neither(tmp_path):
    store(tmp_path, final(1, 1, seen=2))
    settled_elsewhere(tmp_path, final(1, 2, seen=5))
    assert both(tmp_path, KO + 3*HOUR) == ("verified", "1-1")          # the second did not exist yet
    assert both(tmp_path) == ("pending", None)
    assert settle.leg_state(tmp_path, LEG, (KO - HOUR).isoformat(), V._results(tmp_path), NOW)["reason"] == "disputed_result"
    assert [p[0] for p in T.raw_finals(tmp_path, NOW)[1]] == ["result_conflict"]
    corrected(tmp_path, (7, "1-2", "FT"))
    assert both(tmp_path) == ("verified", "1-2")                       # settled by the provider's confirmed answer


def test_a_later_copy_does_not_hide_an_earlier_receipt(tmp_path):
    store(tmp_path, final(seen=40))
    settled_elsewhere(tmp_path, final(seen=2))
    assert both(tmp_path, KO + 3*HOUR) == ("verified", "1-1")


def test_the_recheck_still_corrects_and_keeps_its_fields():
    rows = {("API-Football", "10"): final()}
    rec = {"fixture_id": "10", "history": [{"from": "1-1", "to": "2-1", "confirmed_at_utc": NOW.isoformat(), "provider_status": "AET"}]}
    assert [s["goals"] for s in result_recheck.steps(rec)] == [(2, 1)] and rows


def test_every_stored_final_reads_the_same_both_ways():
    now = datetime.now(timezone.utc)
    raw, problems = T.raw_finals(REAL, now)
    engine = {fid: (r["home_goals"], r["away_goals"]) for (p, fid), r in V._results(REAL).items() if p == "API-Football"}
    assert not problems and len(raw) > 3000 and {f: r[:2] for f, r in raw.items()} == engine


# ------------------------------------------------------------------ sets made after an official deadline

def test_the_unofficial_set_of_23_december():
    before = {p: p.read_bytes() for p in (REAL / late.FOLDER).glob("*.json")}
    out = late.report(REAL, "2026-12-23T00:00:00+00:00")
    row = next(r for r in out["rows"] if r["day"] == "2026-12-23")
    assert row["scores"] == ["1-1", "1-2"] and row["ranks"] == [1, 7] and row["joint_rank"] == 15
    assert row["estimated_coverage"] == .053378 and row["hit"] is False and row["lines_right"] == 0
    assert [m[0] for m in row["line_matches"]] == [True, True, False, True, False] and not any(m[1] for m in row["line_matches"])
    assert (out["sets"], out["settled"], out["hits"], out["missed"], out["official_decisions_added"]) == (1, 1, 0, 1, 0)
    assert not out["official"] and not (REAL / "zz_agents/exact_five_big/decisions/2026-12-23.json").exists() or \
        json.loads((REAL / "zz_agents/exact_five_big/decisions/2026-12-23.json").read_text())["status"] == "skipped"
    waiting = late.report(REAL, "2026-12-22T21:45:00+00:00")["rows"][0]     # only the first final was in
    assert waiting["status"] == "pending" and waiting["hit"] is None and "ranks" not in waiting
    assert before == {p: p.read_bytes() for p in (REAL / late.FOLDER).glob("*.json")}


def test_a_set_that_claims_to_be_official_or_came_after_kickoff_is_not_reported(tmp_path):
    rec = json.loads((REAL / late.FOLDER / "2026-12-23.json").read_text())
    for fid in ("1564324", "1643514"):
        name = f"v47_pro_five/v52_game_sets/2026-12-23/{fid}.json"
        write(tmp_path / name, json.loads((REAL / name).read_text()))
    def status(**change):
        body = {k: v for k, v in {**rec, **change}.items() if k != "record_sha256"}
        write(tmp_path / late.FOLDER / "2026-12-23.json", {**body, "record_sha256": V.digest(body)})
        return late.report(tmp_path, NOW + timedelta(days=9), {})["rows"][0]["status"]
    assert status() == "pending"
    for change in ({"official_decision": True}, {"counts_in_official_record": True}, {"locked_at_utc": "2026-12-22T19:50:00+00:00"},
                   {"lines": rec["lines"][:4]}, {"lines": [rec["lines"][0]]*5}, {"locked_at_utc": "2026-12-22T18:00:00+00:00"}):
        assert status(**change) == "invalid", change
    assert slate.intact(rec)
