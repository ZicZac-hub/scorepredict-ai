from datetime import datetime, timedelta, timezone

import numpy as np
import v52_wdl_research as W


def test_probabilities_and_missing_sources():
    p = [0.48, 0.27, 0.25]
    x, offset = W.features(p, {})
    assert np.isfinite(x).all()
    assert np.allclose(W.predict(p, {}, np.zeros((len(x), 3))), p)
    assert W.probabilities([0.4, -0.2, 0.8]) is None


def test_fit_learns_draw_when_supported():
    data = []
    base = [0.4, 0.25, 0.35]
    x, off = W.features(base, {})
    for i in range(180):
        data.append({"x": x, "offset": off, "actual": i % 6 // 3 + (1 if i % 6 == 5 else 0),
                     "day": "2026-12-11" if i < 90 else "2026-12-12"})
    w = W.fit(data)
    assert w is not None
    p = W.predict(base, {}, w)
    assert np.isclose(sum(p), 1)
    assert p[1] > base[1]


def test_never_approve_small_or_missing_sample():
    assert not W.approval([])["approved"]
    r = {"day": "2026-12-12", "actual": 1, "base": [0.5, 0.3, 0.2],
         "market": [0.5, 0.3, 0.2]}
    assert not W.approval([(r, [0.1, 0.8, 0.1])] * 500)["approved"]


def test_walk_forward_does_not_use_late_results(monkeypatch):
    now = datetime(2026, 12, 13, tzinfo=timezone.utc)
    d = [{"day": "2026-12-12", "issued": now - timedelta(days=1),
          "verified": now + timedelta(hours=1)},
         {"day": "2026-12-13", "issued": now, "verified": now + timedelta(hours=3)}]
    calls = []
    monkeypatch.setattr(W, "fit", lambda data: calls.append(data) or None)
    assert W.walk_forward(d) == []
    assert calls == [[], []]


def test_future_weights_are_not_used(tmp_path):
    import json
    now = datetime(2026, 12, 13, tzinfo=timezone.utc)
    folder = W._dir(tmp_path) / "weights_history"
    folder.mkdir(parents=True)
    (folder / "future.json").write_text(json.dumps({"version": W.VERSION,
        "fitted_at_utc": (now + timedelta(minutes=1)).isoformat(), "weights": []}))
    assert W.shadow(tmp_path, now, [0.4, 0.3, 0.3], {})["status"] == "insufficient_training"
