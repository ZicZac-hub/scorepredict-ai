"""The published V65.1 fifth-line policy, separately checked against the original shadow trial."""
import json
from pathlib import Path

import numpy as np

import v65_1_choices as trial
import v65_double as engine
import v65_early as early
import v65_site as site
import zz_agent_v65 as audit

DAY = "2026-12-30"
ROOT = Path(__file__).resolve().parents[1] / "data"


def grid(entries):
    q = np.zeros((11, 11))
    for cell, p in entries.items():
        q[cell] = p
    return q/q.sum()


def sample(away=.282, folded=0.):
    a = grid({(0, 0): .303, (1, 1): .296, (0, 1): away, (1, 0): .17, (2, 0): .13, (10, 1): folded})
    b = grid({(1, 0): .31, (0, 0): .307, (1, 1): .304, (0, 1): .079})
    return a, b


def checked(a, b):
    legs = [{"grid": a}, {"grid": b}]
    old, lines = engine.five(legs)
    mass, issued, policy = engine.published_five(legs, DAY)
    experiment = trial.compare({"control": a}, {"control": b})["variants"]["fifth"]
    assert issued == experiment["lines"] and len(set(map(tuple, issued))) == 5
    assert issued[:4] == lines[:4] and abs(mass - experiment["coverage"]) < 1e-9
    meta = policy["fifth_line"]
    assert meta["original"] == lines[-1] and meta["original_coverage"] == old
    assert meta["changed"] == (issued != lines) == experiment["changed"]
    return meta


def test_swaps_in_either_leg_and_keeps_the_safety_checks():
    a, b = sample()
    for pair in ((a, b), (b, a)):
        assert checked(*pair)["selected_rank"] == 7
    assert not checked(*sample(away=.2))["changed"]
    assert not checked(*sample(folded=.285))["changed"]
    assert not checked(b, b)["changed"]
    assert engine.published_five([{"grid": grid({(10, 0): 1})}, {"grid": b}], DAY) is None


def test_coverage_floor_cannot_be_crossed_even_with_a_near_tie():
    a = np.zeros((11, 11))
    a[:10, :10] = (1 - 5*.1003 - .096)/94
    for i in range(5):
        a[i, i] = .1003
    a[0, 1] = .096
    b = np.zeros((11, 11))
    b[:10, :10] = .9/99
    b[0, 0] = .1
    assert (4*.1003 + .096)*.1 < .05 < 5*.1003*.1
    assert not checked(a, b)["changed"]


def test_published_policy_matches_shadow_on_other_grids():
    rng = np.random.default_rng(3012)
    for _ in range(60):
        qs = []
        for _ in range(2):
            q = np.zeros((11, 11))
            q[:5, :5] = rng.dirichlet(np.full(25, .2)).reshape(5, 5)
            qs.append(q)
        checked(*qs)


def make_decision(version):
    legs = [{"fixture": {"fixture_id": str(i), "kickoff_utc": "2026-12-30T04:00:00+00:00"},
             "grid": q.tolist(), "reliability": .9, "lineup": False, "player_adjustment": None}
            for i, q in enumerate(sample())]
    extra = {"chances": [], "official": False} if version == engine.UNOFFICIAL else {}
    ref = engine.seal(dict(day=DAY, legs=legs, prediction_engine="V63", cutoff="2026-12-29T13:00:00+00:00",
                           issued="2026-12-29T13:00:04+00:00", **extra))
    folder = ROOT / "zz_agents/exact_five_big"
    rec = engine.promote(ref, engine.registration(folder), engine.weights(ROOT), [(None, "missing")] * 2, version=version)
    assert engine.unwrap(rec, folder, DAY, version=version) == ref
    return rec


def test_official_named_and_unofficial_locks_audit_the_actual_lines():
    for version in (engine.VERSION, engine.NAMED, engine.UNOFFICIAL):
        rec = make_decision(version)
        note = rec["v65"]["fifth_line"]
        assert rec["lines"][4] == ["0-1", "1-0"] and note["changed"]
        assert "away" not in rec["risk"][0]["uncovered_results"]
        assert audit.reproduce(rec) is None
        assert abs(rec["ranking_score"] - rec["coverage"]*.81) < 1e-12
        if version == engine.UNOFFICIAL:
            assert abs(sum(rec["chances"]) - rec["coverage"]) < 3e-6
        rows = [audit._row(DAY, rec, result) for result in (rec["lines"][4], note["original"], rec["lines"][0])]
        assert [r["arms"]["v65"]["hit"] for r in rows] == [True, False, True]
        assert audit.pair_table(rows)["fifth_line"] == {"verified": 3, "changed": 3, "gained": 1, "lost": 1}
        altered = {k: v for k, v in rec.items() if k != "record_sha256"}
        altered["lines"] = rec["lines"][:4] + [note["original"]]
        assert audit.reproduce(engine.seal(altered))
        assert "Line 5" in site._line_notes(rec["v65"], [])[0]
        preview = early.described(*rec["legs"], day=DAY)
        assert [[x["score1"], x["score2"]] for x in preview["provisional_lines"]] == rec["lines"]
        assert abs(preview["coverage"] - rec["coverage"]) < 1e-12


def test_first_v65_locks_reproduce_without_a_policy_or_a_rewrite():
    folder = ROOT / "zz_agents/exact_five_big"
    for where in (folder, ROOT / "zz_agents/unofficial_pairs"):
        path = where / "decisions/2026-12-29.json"
        rec = json.loads(path.read_text(encoding="utf-8"))
        assert "fifth_line" not in rec["v65"] and audit.reproduce(rec) is None
        assert engine.unwrap(rec, folder, rec["day"], version=rec["version"]) == rec["v63_reference"]
