"""Score research: calibration checks, the all-pairs Bet 1 metric, score models,
selection methods, chronological fitting, margins and team profiles."""
from datetime import datetime, timedelta, timezone
import itertools

import numpy as np

import v47_pro_five as v47
import v51_full_evidence as F
import v51_model as M
import v51_score_research as SR
import v51_sources as S


def _grid(lh, la):
    return M.dc_matrix(lh, la)


def test_calibration_flags_a_scoreline_that_comes_in_too_often():
    rng = np.random.default_rng(1)
    m = _grid(1.4, 1.1)
    cells = [(h, a) for h in range(M.G) for a in range(M.G)]
    draws = rng.choice(len(cells), size=3000, p=m.ravel())
    honest = [(m, cells[i]) for i in draws]
    rows = {x["score"]: x for x in SR.scoreline_calibration(honest)}
    assert all(abs(x["z"]) < 4 for x in rows.values() if x["z"] is not None)
    skewed = honest + [(m, (2, 0))] * 200
    assert {x["score"]: x for x in SR.scoreline_calibration(skewed)}["2-0"]["z"] > 4


def test_all_pairs_bet1_matches_brute_force():
    rng = np.random.default_rng(7)
    games = []
    for _ in range(9):
        m = _grid(rng.uniform(0.6, 2.2), rng.uniform(0.5, 1.8))
        games.append((m, (int(rng.integers(0, 3)), int(rng.integers(0, 3)))))
    pairs, hits, expected = SR.all_pairs_bet1(games)
    bh, be = 0, 0.0
    for (m1, a1), (m2, a2) in itertools.combinations(games, 2):
        joint = np.outer(m1.ravel(), m2.ravel()).ravel()
        top = np.sort(joint)[::-1][:5]
        be += top.sum()
        bh += m1[a1] * m2[a2] >= top[4] - 1e-15
    assert pairs == 36 and hits == bh and abs(expected - be) < 1e-9


def test_bivariate_poisson_keeps_the_means_and_reduces_to_independence():
    m = SR.bivariate_poisson(1.5, 1.1, 0.0)
    assert np.allclose(m, np.outer(SR._pois(1.5), SR._pois(1.1)), atol=1e-12)
    mc = SR.bivariate_poisson(1.5, 1.1, 0.3)
    eh, ea = M.expected_goals(mc)
    assert abs(mc.sum() - 1) < 1e-9 and abs(eh - 1.5) < 0.01 and abs(ea - 1.1) < 0.01
    assert np.trace(mc) > np.trace(m)                 # a common component adds draws


def test_selection_methods_give_five_unique_lines_and_top5_is_the_live_rule():
    g = {"v49": (_grid(1.6, 0.9), _grid(1.1, 1.2)), "v47": (_grid(1.7, 0.9), _grid(1.1, 1.3)),
         "dc": (_grid(1.5, 0.9), _grid(1.0, 1.2)), "nb": (_grid(1.6, 1.0), _grid(1.1, 1.1)),
         "biv": (_grid(1.6, 0.8), _grid(1.2, 1.2))}
    for name, fn in SR.SELECTION.items():
        lines = fn(g)
        assert len(lines) == 5 and len(set(lines)) == 5, name
    live, _ = v47.optimal_five(M.to_probs(g["v49"][0]), M.to_probs(g["v49"][1]), k=5)
    assert [(tuple(map(int, x["score1"].split("-"))), tuple(map(int, x["score2"].split("-")))) for x in live] \
        == SR.lines_top5(g, "v49")
    div = SR.lines_diversified(g, "v49", 2)
    assert max(sum(1 for a, _ in div if a == s) for s, _ in div) <= 2


def _rows(days=12, per_day=30, seed=3):
    rng = np.random.default_rng(seed)
    out, fid = [], 1
    start = datetime(2032, 1, 1, tzinfo=timezone.utc)
    for d in range(days):
        day = (start + timedelta(days=d)).date().isoformat()
        for _ in range(per_day):
            lh, la = rng.uniform(0.7, 2.0), rng.uniform(0.6, 1.6)
            m = _grid(lh, la)
            cells = [(h, a) for h in range(M.G) for a in range(M.G)]
            actual = cells[rng.choice(len(cells), p=m.ravel())]
            probs = M.to_probs(m)
            out.append({"fixture_id": str(fid), "day": day, "kickoff_utc": f"{day}T12:00:00+00:00",
                        "actual": actual, "probs": probs, "probs_plain": probs, "league_id": 39 + fid % 3,
                        "n_books": 6, "big": fid % 4 == 0, "teams": (str(2 * fid), str(2 * fid + 1))})
            fid += 1
    return out


def test_learned_models_only_see_earlier_days(monkeypatch):
    seen = []
    real = SR.Learned.fit

    def spy(self, rows, base):
        seen.append(max(r["day"] for r in rows))
        return real(self, rows, base)
    monkeypatch.setattr(SR.Learned, "fit", spy)
    rows = _rows()
    summary, _, raw = SR.model_comparison(rows, min_train=150, final_days=3)
    days = summary["test_days"]
    assert len(seen) == len(days) * len(SR.LEARNED)
    for d, latest in zip(np.repeat(days, len(SR.LEARNED)), seen):
        assert latest < d
    assert summary["models"]["all"][SR.BASELINE]["games"] == sum(r["day"] in days for r in rows)


def test_daily_selection_is_deterministic_and_reports_every_rule():
    rows = _rows(days=6, per_day=12)
    a, b = SR.daily_selection(rows, final_days=2), SR.daily_selection(rows, final_days=2)
    assert a["picks"] == b["picks"]
    assert set(a["rules"]) == {"big_v49_rule", "big_no_20_rule", "world_v49_rule", "world_no_20_rule",
                               "world_8_books", "world_reliability"}
    assert a["rules"]["world_v49_rule"]["all"]["slates"] == 6


def test_margins_add_up():
    mg = F.margins(_grid(1.5, 1.0))
    total = mg["draw"] + sum(mg[f"{s}_by_{k}"] for s in ("home", "away") for k in ("1", "2", "3", "4+"))
    assert abs(total - 1) < 1e-4
    assert 0 < mg["home_clean_sheet_win"] < mg["home_by_1"] + mg["home_by_2"] + mg["home_by_3"] + mg["home_by_4+"]
    assert mg["upset"] == round(min(M.outcome(_grid(1.5, 1.0))[0], M.outcome(_grid(1.5, 1.0))[2]), 5)


def test_team_profile_windows_statistics_and_half_time():
    games = [[str(i), f"2032-01-{i + 1:02d}T12:00:00+00:00", "10" if i % 2 else "20", "20" if i % 2 else "10",
              i % 3, 1, 39] for i in range(20)]
    stats = {"5": {"teams": {"home": {"xg": 1.2, "shots_on_target": 4}, "away": {"xg": 0.8, "shots_on_target": 2}}}}
    prof = S.team_profile(games, "10", "2032-02-01T00:00:00+00:00", stats=stats, halftime={"5": [1, 0]},
                          windows=(5, 10, 20))
    assert prof["games_available"] == 20 and prof["last_20"]["games"] == 20
    assert prof["last_5"]["games"] == 5 and sum(prof["last_10"]["scored_share"].values()) == 1.0
    assert prof["last_20"]["games_with_xg"] == 1
    assert S.parse_statistics([{"team": {"id": 1}, "statistics": [{"type": "Ball Possession", "value": "55%"},
                                                                    {"type": "expected_goals", "value": "1.43"}]},
                               {"team": {"id": 2}, "statistics": []}], 1, 2)["home"] == {"possession": 0.55,
                                                                                            "xg": 1.43}
    assert S.halftime_of({"score": {"halftime": {"home": 1, "away": 0}}}) == [1, 0]
    assert S.halftime_of({"score": {"halftime": {"home": None, "away": 0}}}) is None
