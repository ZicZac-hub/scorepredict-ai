from datetime import datetime
import numpy as np

import v52_score_shape as S


def uniform():
    return np.full((11, 11), 1 / 121)


def test_shape_keeps_wdl_and_tail():
    q = uniform()
    out = S.apply(q, [0.8, 0.8, 1.3, 0.8, 1.35, 1.0])
    assert np.isclose(out.sum(), 1)
    for mask in S.OUTCOMES:
        assert np.isclose(out[mask].sum(), q[mask].sum())
    assert np.allclose(out[~S.EXACT], q[~S.EXACT])
    assert out[2, 2] > q[2, 2]
    assert out[2, 0] > q[2, 0]
    assert np.allclose(out, out.T)


def test_five_lines_never_include_folded_tail():
    q = np.full((11, 11), 0.5 / 120)
    q[10, 10] = 0.5
    lines = S.five_lines(q, q)
    assert len(lines) == len(set(lines)) == 5
    assert all(max(a + b) < 10 for a, b in lines)
    assert lines == S.five_lines(q, q)


def test_fit_is_shrunk_and_insufficient_history_abstains():
    q = uniform()
    rows = [("2026-12-14", q, (2, 2))] * 20
    ratio = S.fit(rows)
    assert ratio[2] > ratio[0]
    assert np.all((ratio >= 0.75) & (ratio <= 1.35))
    p, meta = S.calibrate(rows)
    assert p is None and meta["status"] == "insufficient_history"


def test_gate_uses_earlier_days():
    q = uniform()
    rows = [(f"2026-12-{day:02}", q, (2, 2))
            for day in range(14, 20) for _ in range(60)]
    p, meta = S.calibrate(rows)
    assert p is not None
    assert meta["status"] == "shadow_eligible"
    assert meta["validation_from"] == "2026-12-18"
    assert meta["validation_log_loss_gain"] > 0


def test_gate_does_not_accept_no_gain():
    q = uniform()
    rows = [(f"2026-12-{day:02}", q, (0, 0) if day < 18 else (2, 2))
            for day in range(14, 20) for _ in range(60)]
    p, meta = S.calibrate(rows)
    assert p is None
    assert meta["status"] == "chronological_gate_failed"


def test_receipt_time_corrections_and_duplicates_fail_closed():
    utc = datetime.fromisoformat
    cutoff = utc("2026-12-15T00:00:00+00:00")
    rec = {"fixture": {"fixture_id": "1", "kickoff_utc": "2026-12-13T14:00:00+00:00"},
           "status": "frozen", "prospective": True, "sydney_date": "2026-12-14",
           "predicted_at_utc": "2026-12-13T13:00:00+00:00", "v52_grid": uniform()}
    item = {"record": rec, "final": "2-0", "leg_state": {"state": "verified"}}
    final = {"verified_at_utc": "2026-12-13T16:00:00+00:00"}
    key = ("API-Football", "1")
    def run(items, result, day="2026-12-15"):
        return S.training_rows(items, {key: result}, day, cutoff, utc)
    assert len(run([item], final)) == 1
    assert not run([item, item], final)
    assert not run([item], final, "2026-12-14")
    assert not run([item], {})
    assert not run([item], {**final, "corrected_at_utc": "2026-12-15T01:00:00+00:00"})
    assert not run([item], {"verified_at_utc": "2026-12-15T01:00:00+00:00"})
