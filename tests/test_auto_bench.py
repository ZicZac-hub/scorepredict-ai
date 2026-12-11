"""The auto-research bench picks, grades and splits days the way the owner's rules say."""
import importlib.util
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "auto_bench", Path(__file__).resolve().parents[1] / "research" / "auto" / "bench.py")
bench = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bench)


def _game(fid, day, teams, top, p_top, actual, books=5, keep=True, league_id=1):
    probs = {(h, a): 0.01 for h in range(4) for a in range(4)}
    probs[top] = p_top
    total = sum(probs.values())
    probs = {k: v / total for k, v in probs.items()}
    return {"fixture_id": fid, "day": day, "actual": actual, "teams": teams, "league": "1",
            "league_id": league_id, "n_books": books, "raw": probs, "fitted": probs, "v49": probs, "keep": keep,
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


def _big_slate(day):
    """The best two games are from small leagues (and win); the two big games lose."""
    return [
        _game(f"{day}-a", day, ("1", "2"), (1, 1), 0.5, (1, 1)),
        _game(f"{day}-b", day, ("3", "4"), (1, 0), 0.5, (1, 0)),
        _game(f"{day}-c", day, ("5", "6"), (1, 1), 0.3, (3, 3), league_id=2),
        _game(f"{day}-d", day, ("7", "8"), (1, 0), 0.3, (3, 2), league_id=39),
    ]


def test_big_games_method_uses_big_leagues_only():
    report = bench.run(_big_slate("2026-12-08"), reps=20, today="2026-12-10")
    day = report["days"]["2026-12-08"]
    assert sorted(day["v49"]["pair"]) == ["2026-12-08-a", "2026-12-08-b"]
    assert sorted(day["big_games"]["pair"]) == ["2026-12-08-c", "2026-12-08-d"]


def test_methods_are_compared_with_v49_on_the_same_days_only():
    # 8 Dec has a big-game pair; 9 Dec has none, so V49's win that day must not count against big games.
    report = bench.run(_big_slate("2026-12-08") + _slate("2026-12-09"), reps=40, today="2026-12-10")
    block = report["parts"]["UNSEEN"]
    assert block["v49"]["full_day"]["five_wins"] == 2
    same = block["big_games"]["vs_v49"]
    assert same["full_days"] == 1 and report["promotion"]["big_games"]["unseen_days"] == 1
    assert same["five_wins"] == 0 and same["v49_five_wins"] == 1
    assert same["gap_five"] == round(same["half_five"] - same["v49_half_five"], 4) < 0
    assert report["promotion"]["big_games"]["checks"]["full_day_five_wins_not_worse"] is False
    # A method that can pick every day is compared on every day.
    assert block["temperature"]["vs_v49"]["full_days"] == 2


def test_method_without_a_pair_is_never_promoted():
    report = bench.run(_slate("2026-12-08"), reps=10, today="2026-12-09")
    assert report["days"]["2026-12-08"]["big_games"] is None
    assert report["promotion"]["big_games"]["unseen_days"] == 0
    assert report["promotion"]["big_games"]["promote"] is False


def test_league_temperatures_use_build_days_only_and_shrink():
    build = [_game(f"b{n}", "2026-12-01", (str(2 * n), str(2 * n + 1)), (1, 1), 0.5, (1, 1), league_id=7)
             for n in range(20)]
    later = [_game(f"u{n}", "2026-12-09", (str(2 * n), str(2 * n + 1)), (1, 1), 0.5, (3, 3), league_id=7)
             for n in range(20)]
    small = [_game("s0", "2026-12-01", ("x", "y"), (1, 1), 0.5, (1, 1), league_id=8)]
    temps = bench.league_temperatures(build + later + small)
    assert 8 not in temps                       # too few BUILD games: unchanged
    assert 0.7 <= temps[7] < 1.0                # sharpened (top score always came in), but shrunk
    assert temps[7] > 0.7 + 1e-9
    assert temps == bench.league_temperatures(build + small)   # later days never used


def test_v51_walk_forward_uses_earlier_days_only(monkeypatch):
    import v51_model as M
    seen = []

    def fake_fit(rows, active=None, **_):
        seen.append(max(r["day"] for r in rows))
        return {"params": {p: 0.0 for p in M.PARAMS}}

    monkeypatch.setattr(M, "fit", fake_fit)
    monkeypatch.setattr(M, "active_params", lambda rows, *a, **k: ["w_venue"])
    monkeypatch.setattr(M, "MIN_ROWS", 1)
    monkeypatch.setattr(M, "combine", lambda market, *a, **k: market)
    data = _slate("2026-12-08") + _slate("2026-12-09")
    v51_rows = [{"fixture_id": f, "day": d, "comps": {}, "feats": {}}
                for f, d in (("old", "2026-12-07"), ("2026-12-08-a", "2026-12-08"), ("2026-12-09-a", "2026-12-09"))]
    info = bench.attach_v51(data, v51_rows)
    assert seen and all(d < "2026-12-09" for d in seen)
    assert max(seen) == "2026-12-08"            # the 9 Dec fit saw 8 Dec but not 9 Dec
    # games without V51 evidence keep V49's probabilities exactly
    other = next(r for r in data if r["fixture_id"] == "2026-12-08-b")
    assert other["v51_all"] is other["v49"] and other["v51_venue"] is other["v49"]
    assert info["games_with_v51_evidence"] == 2
    hit = next(r for r in data if r["fixture_id"] == "2026-12-09-a")
    assert abs(hit["v51_all"][(1, 1)] - hit["v49"][(1, 1)]) < 1e-9   # zero weights: V49 unchanged
