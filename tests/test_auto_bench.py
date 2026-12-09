"""The auto-research bench picks, grades and splits days the way the owner's rules say."""
import importlib.util
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "auto_bench", Path(__file__).resolve().parents[1] / "research" / "auto" / "bench.py")
bench = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bench)


def _game(fid, day, teams, top, p_top, actual, books=5, keep=True):
    probs = {(h, a): 0.01 for h in range(4) for a in range(4)}
    probs[top] = p_top
    total = sum(probs.values())
    probs = {k: v / total for k, v in probs.items()}
    return {"fixture_id": fid, "day": day, "actual": actual, "teams": teams, "league": "1",
            "n_books": books, "raw": probs, "fitted": probs, "v49": probs, "keep": keep,
            "dispersion": 0.05}


def _slate(day, hit=True):
    return [
        _game(f"{day}-a", day, ("1", "2"), (1, 1), 0.5, (1, 1) if hit else (3, 3)),
        _game(f"{day}-b", day, ("3", "4"), (1, 0), 0.5, (1, 0)),
        _game(f"{day}-c", day, ("5", "6"), (0, 0), 0.2, (0, 0)),
        _game(f"{day}-d", day, ("7", "8"), (2, 0), 0.6, (2, 0), keep=False),   # skipped 2-0 favourite
        _game(f"{day}-e", day, ("9", "10"), (2, 2), 0.6, (2, 2), books=3),     # too few bookmakers
    ]


def test_full_day_pick_follows_v49_rules_and_grades():
    data = _slate("2026-12-08") + _slate("2026-12-01", hit=False)
    report = bench.run(data, reps=20, today="2026-12-09")
    day = report["days"]["2026-12-08"]
    assert sorted(day["v49"]["pair"]) == ["2026-12-08-a", "2026-12-08-b"]
    assert day["v49"]["five"] is True and day["v49"]["ten"] is True
    assert report["days"]["2026-12-01"]["v49"]["five"] is False
    assert report["parts"]["UNSEEN"]["days"] == 1 and report["parts"]["BUILD"]["days"] == 1


def test_half_slates_are_repeatable_and_partial_day_not_counted():
    data = _slate("2026-12-08") + _slate("2026-12-09")
    one = bench.run(data, reps=30, today="2026-12-09")
    two = bench.run(data, reps=30, today="2026-12-09")
    assert one["parts"]["UNSEEN"]["v49"] == two["parts"]["UNSEEN"]["v49"]
    assert one["parts"]["PARTIAL"]["days"] == 1 and one["parts"]["UNSEEN"]["days"] == 1


def test_promotion_needs_ten_unseen_days():
    data = _slate("2026-12-08")
    report = bench.run(data, reps=10, today="2026-12-09")
    for verdict in report["promotion"].values():
        assert verdict["promote"] is False
        assert verdict["checks"]["unseen_days_at_least_10"] is False
