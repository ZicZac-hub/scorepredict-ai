"""V52: calibration layer maths, leakage-safe selection, live records, settlement and queue fixes."""
from datetime import timedelta
import json

import numpy as np
import pytest

import v47_pro_five as v47
import v47_worldwide as world
import v50_big_games as v50
import v51_full_evidence as F
import v51_model as M
import v51_settle as T
import v52_failures as FA
import v52_model as L
import website_routing
from test_v47_pro_five import NOW
from test_v50 import slate
from test_v51 import _games_for


def _grid(lh=1.4, la=1.1):
    return M.to_matrix({(h, a): p for (h, a), p in np.ndenumerate(np.outer(L._pois(lh), L._pois(la)))})


# --------------------------------------------------------------- maths

def test_zero_cells_never_make_nan():
    """Regression (V52-B03): frozen grids are rounded to 6 decimals and contain exact zeros;
    a term at weight 0 must not turn the grid into NaN."""
    base = np.round(_grid(), 6)
    assert (base == 0).any()
    comps = {"dc": _grid(1.5, 1.0), "nb": base, "biv": base}
    q = L.apply(base, comps, {"w_dc": 0.35, "w_nb": 0.0})
    assert np.all(np.isfinite(q)) and abs(q.sum() - 1) < 1e-12
    assert L.consistency(q)["valid"]


def test_layer_without_terms_is_the_base_and_markets_add_up():
    base = _grid()
    q = L.apply(base, L.components(base), {})
    assert np.allclose(q, base / base.sum())
    mk = L.markets(q)
    assert abs(mk["home_win"] + mk["draw"] + mk["away_win"] - 1) < 1e-5
    assert abs(mk["low_goal"]["under_2_5"] + mk["high_goal"]["over_2_5"] - 1) < 1e-5
    assert abs(mk["low_goal"]["home_clean_sheet"] - mk["low_goal"]["away_fails_to_score"]) < 1e-9
    assert mk["high_goal"]["folded_tail_10_plus"] >= 0


def _dataset(n_days=12, per_day=60, seed=3, same_components=True):
    rng = np.random.default_rng(seed)
    X, lb, y, days = [], [], [], []
    for d in range(n_days):
        for _ in range(per_day):
            base = _grid(rng.uniform(0.8, 2.0), rng.uniform(0.6, 1.6))
            comps = {"dc": base, "nb": base, "biv": base} if same_components else L.components(base)
            x, l = L.design(base, comps)
            X.append(x)
            lb.append(l)
            y.append(int(rng.choice(L.CELLS, p=base.ravel())))
            days.append(f"2032-07-{d + 1:02d}")
    return {"X": np.array(X), "lb": np.array(lb), "y": np.array(y), "days": days}


def test_no_term_is_switched_on_without_a_gain_on_unseen_days():
    data = _dataset()
    sel = L.select_and_fit(data, groups=("pool_dc", "pool_nb", "pool_biv"))
    assert sel["groups"] == [] and sel["params"] == {}
    assert sel["inner"]["gain_per_game"] <= L.MIN_GAIN


def test_too_few_games_means_no_layer():
    data = _dataset(n_days=3, per_day=20)
    sel = L.select_and_fit(data)
    assert sel["params"] == {} and "too few" in sel["reason"]


def test_walk_forward_fits_only_on_earlier_days():
    import v52_research as R
    data = _dataset(n_days=10, per_day=60, same_components=False)
    rng = np.random.default_rng(1)
    ds = {**data, "bases": [], "comps": [], "meta": []}
    for i, day in enumerate(data["days"]):
        base = np.exp(data["lb"][i]).reshape(L.G, L.G)
        ds["bases"].append(base)
        ds["comps"].append({"dc": base, "nb": base, "biv": base})
        h, a = divmod(int(data["y"][i]), L.G)
        ds["meta"].append({"fixture_id": str(i), "day": day, "big": bool(rng.integers(2)), "n_books": 6,
                           "actual": [h, a], "kickoff_utc": day + "T12:00:00+00:00"})
    wf = R.walk_forward(ds, min_train=200, arms=False)
    for day, fit in wf["fits"].items():
        assert fit["games"] == sum(d < day for d in ds["days"])      # never the day itself or later
    assert {g["day"] for g in wf["per_game"]} == set(wf["test_days"])


def test_selection_arms_give_five_distinct_lines_and_E_is_the_top_product():
    qa, qb = _grid(1.2, 1.2), _grid(1.6, 0.8)
    arms = L.selection_arms(qa, qb, ens_a=[qa, _grid(1.3, 1.1)], ens_b=[qb, _grid(1.5, 0.9)])
    assert set(arms) == set(L.ARMS)
    for name, lines in arms.items():
        assert len(lines) == 5 and len(set(lines)) == 5, name
    joint = np.outer(qa.ravel(), qb.ravel()).ravel()
    best = sorted(range(joint.size), key=lambda i: -joint[i])[:5]
    expect = {((i // L.CELLS) // L.G, (i // L.CELLS) % L.G, (i % L.CELLS) // L.G, (i % L.CELLS) % L.G) for i in best}
    assert {(a[0], a[1], b[0], b[1]) for a, b in arms["E_v52_calibrated_joint"]} == expect
    for lines in (arms["B_v13_diversified_cap2"], arms["B3_diversified_cap3"]):
        assert not L.concentration(lines)["depends_on_one_outcome"]


# --------------------------------------------------------------- settlement, queue, budget

LEG = {"provider": "API-Football", "home_team_id": "10", "away_team_id": "11", "home_team": "H", "away_team": "A"}


def _final(fid, kickoff, h, a):
    return {("API-Football", fid): {"provider": "API-Football", "fixture_id": fid, "home_team_id": "10",
                                    "away_team_id": "11", "kickoff_utc": kickoff.isoformat(), "home_goals": h,
                                    "away_goals": a, "status": "FT", "score_basis": "regulation",
                                    "verified_at_utc": (kickoff + timedelta(hours=2)).isoformat()}}


def _double(root, folder, day, ko1, ko2, five):
    legs = [{**LEG, "fixture_id": "901", "kickoff_utc": ko1.isoformat()},
            {**LEG, "fixture_id": "902", "kickoff_utc": ko2.isoformat(), "home_team_id": "10", "away_team_id": "11"}]
    lines = [{"score1": a, "score2": b, "joint_probability": 0.01, "first_probability": 0.1,
              "second_probability": 0.1} for a, b in five]
    rec = {"sydney_date": day, "predicted_at_utc": (ko1 - timedelta(hours=1)).isoformat(), "fixtures": legs,
           "five": {"lines": lines, "estimated_coverage": 0.05}, "ten": {"lines": lines, "estimated_coverage": 0.05}}
    rec["record_sha256"] = v47.digest(rec)
    path = root / v47.OUT_NAME / folder / f"{day}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec))
    return rec


def test_early_elimination_is_separate_from_settlement(tmp_path):
    """V52-B02: first leg verified 0-0, no line has 0-0 for it: the double is lost early but stays
    pending (never counted) until the second leg is verified."""
    ko1, ko2 = NOW - timedelta(hours=6), NOW + timedelta(hours=1)
    day = v47.sydney_day(ko1)
    _double(tmp_path, "v52_sets", day, ko1, ko2, [("1-1", "1-0"), ("1-1", "1-1"), ("1-1", "2-0"),
                                                  ("1-1", "2-1"), ("1-0", "1-0")])
    finals = _final("901", ko1, 0, 0)
    rows, _ = T.grade_pair_dir(tmp_path, "v52_sets", NOW, finals)
    row = rows[0]
    assert row["status"] == "pending" and row["five"]["hit"] is None
    assert row["early_elimination"] == {"five": True, "ten": True}
    # Still possible after a first leg that appears on a line: not eliminated.
    rows, _ = T.grade_pair_dir(tmp_path, "v52_sets", NOW, _final("901", ko1, 1, 1))
    assert rows[0]["early_elimination"]["five"] is False
    # Both verified: settled; elimination is only a pending state.
    both = {**_final("901", ko1, 0, 0), **_final("902", ko2, 1, 0)}
    rows, _ = T.grade_pair_dir(tmp_path, "v52_sets", ko2 + timedelta(hours=3), both)
    assert rows[0]["status"] == "verified" and rows[0]["five"]["hit"] is False
    assert rows[0]["early_elimination"] == {"five": False, "ten": False}
    assert "second match awaiting final settlement" in T.EARLY_LOSS_NOTE["five"]


def test_finals_fall_back_to_the_daily_bucket(tmp_path):
    """V52-B01: on 12 Dec the 60-request live bucket was spent by 16:02 UTC and no final could be
    fetched for the rest of the UTC day. Finals may now use the daily bucket (own cap)."""
    budget = v47._Budget(tmp_path, NOW, limit=600, live_limit=2)
    assert budget.take("live") and budget.take("live") and not budget.take("live")
    taken = sum(budget.take("finals") for _ in range(v47.FINALS_FALLBACK + 5))
    assert taken == v47.FINALS_FALLBACK
    assert budget.used == v47.FINALS_FALLBACK and budget.live == 2
    assert budget.take("early")                       # pricing keeps its own daily bucket
    small = v47._Budget(tmp_path / "x", NOW, limit=3, live_limit=0)
    assert sum(small.take("finals") for _ in range(10)) == 3     # never beyond the daily limit


def test_v52_records_are_in_the_result_queue(tmp_path):
    out = tmp_path / v47.OUT_NAME
    old = NOW - timedelta(hours=5)

    def leg(fid):
        return {"provider": "API-Football", "fixture_id": str(fid), "home_team_id": str(fid * 10),
                "away_team_id": str(fid * 10 + 1), "kickoff_utc": old.isoformat()}
    for folder, fids in (("v52_sets", (1, 2)), ("v51_sets", (3, 4)), ("v52_single_sets", (5,))):
        (out / folder).mkdir(parents=True)
        (out / folder / "2032-07-03.json").write_text(json.dumps({"fixtures": [leg(f) for f in fids]}))
    (out / "v52_game_sets" / "2032-07-03").mkdir(parents=True)
    (out / "v52_game_sets" / "2032-07-03" / "99.json").write_text(json.dumps({"fixture": leg(99)}))
    live, _ = world.due_results(tmp_path, NOW, {})
    ids = [fid for fid, _ in live]
    assert set(ids[:4]) == {"1", "2", "3", "4"} and {"5", "99"} <= set(ids)
    import result_recheck
    assert {"1", "2", "5", "99"} <= result_recheck._priority(tmp_path)


def test_failure_categories_from_the_frozen_record_only():
    g1, g2 = _grid(1.2, 1.2), _grid(1.6, 0.9)
    rec = {"fixtures": [{"home_team": "Cagliari", "away_team": "Venezia", "v52_grid": g1.tolist()},
                        {"home_team": "Como", "away_team": "Bologna", "v52_grid": g2.tolist()}],
           "five": {"lines": [{"score1": "1-1", "score2": s} for s in ("1-0", "1-1", "2-0", "2-1")]
                    + [{"score1": "1-0", "score2": "1-0"}]}}
    res = FA.analyse(rec, ["0-0", "1-0"])
    assert not res["hit"]
    assert "combination_outside_selected_lines" in res["categories"]
    assert "excessive_score_concentration" in res["categories"]           # four lines on Cagliari 1-1
    assert res["legs"][0]["rank"] <= 5 and res["combination"]["rank"] > 5
    assert FA.analyse(rec, ["1-1", "1-0"])["categories"] == []           # a hit has no failure category


# --------------------------------------------------------------- live V52 records

@pytest.fixture()
def v52_live(monkeypatch):
    import v52_live
    monkeypatch.setattr(website_routing, "V52_FROM_DAY", "2000-01-01")
    monkeypatch.setattr(website_routing, "V52_START_UTC", "2000-01-01T00:00:00+00:00")
    monkeypatch.setattr(v52_live.E, "REGISTERED_FROM_DAY", "2000-01-01")
    monkeypatch.setattr(v52_live.E, "WEBSITE_FROM_DAY", "2000-01-01")
    monkeypatch.setattr(F, "REGISTERED_FROM_DAY", "2000-01-01")
    v50._SMOOTH.clear()
    return v52_live


def _pair(tmp_path, a=761, b=762):
    ko1, ko2 = NOW + timedelta(minutes=95), NOW + timedelta(hours=3)
    slate(tmp_path, {a: (1.3, 1.1, ko1, "CL"), b: (1.4, 1.2, ko2, "CL")})
    for fid in (a, b):
        _games_for(tmp_path, fid, str(fid * 10), str(fid * 10 + 1), ko1)
    return ko1, ko2, v47.sydney_day(ko1)


def _layer(root, fitted_at, params):
    import v52_research as R
    R.write_weights(root, {"version": "v52-layer-v1", "fitted_at_utc": fitted_at.isoformat(), "params": params,
                           "groups": ["pool_dc"] if params else [], "file_sha256": "x"})


def test_v52_locks_its_own_double_with_both_models_numbers(tmp_path, v52_live):
    ko1, _, day = _pair(tmp_path)
    lock = ko1 - timedelta(minutes=60)
    _layer(tmp_path, NOW - timedelta(days=1), {"w_dc": 0.35})
    scan = v52_live.freeze(root=tmp_path, now=lock + timedelta(minutes=2))
    assert scan["days"][day]["status"] == "frozen"
    rec = json.loads((tmp_path / v47.OUT_NAME / "v52_sets" / f"{day}.json").read_text())
    body = {k: v for k, v in rec.items() if k != "record_sha256"}
    assert v47.digest(body) == rec["record_sha256"]
    assert rec["version"] == v52_live.VERSION and rec["decision_cutoff_utc"] == lock.isoformat()
    assert rec["model_identity"]["series"] == website_routing.V52_BIG and rec["official"] is True
    assert rec["v52"]["selection_arm"] == L.PRODUCTION_ARM and set(rec["v52"]["selection_arms"]) == set(L.ARMS)
    for leg in rec["fixtures"]:
        g52, g51 = np.array(leg["v52_grid"]), np.array(leg["v51_grid"])
        assert abs(g52.sum() - 1) < 1e-4 and abs(g51.sum() - 1) < 1e-4
        assert leg["v52_layer"]["status"] == "applied" and leg["v52_layer"]["params"] == {"w_dc": 0.35}
        assert leg["v52_prediction"]["top_scores"] and leg["v51_prediction"]["top_scores"]
        assert "low_goal" in leg["v52_markets"] and "high_goal" in leg["v52_markets"]
    five = [[x["score1"], x["score2"]] for x in rec["five"]["lines"]]
    assert five == rec["v52"]["selection_arms"][L.PRODUCTION_ARM]["five"]
    # V51 keeps running untouched beside it, in its own folders.
    assert not (tmp_path / v47.OUT_NAME / "v51_sets" / f"{day}.json").exists()
    F.freeze(root=tmp_path, now=lock + timedelta(minutes=2), collect_evidence=False)
    v51 = json.loads((tmp_path / v47.OUT_NAME / "v51_sets" / f"{day}.json").read_text())
    assert v51["version"] == F.VERSION and "v52" not in v51


def test_layer_in_force_is_the_one_fitted_by_the_cutoff(tmp_path, v52_live):
    ko1, _, day = _pair(tmp_path)
    lock = ko1 - timedelta(minutes=60)
    _layer(tmp_path, lock + timedelta(minutes=1), {"w_dc": 0.9})      # fitted after the cutoff: never used
    v52_live.freeze(root=tmp_path, now=lock + timedelta(minutes=3))
    rec = json.loads((tmp_path / v47.OUT_NAME / "v52_sets" / f"{day}.json").read_text())
    for leg in rec["fixtures"]:
        assert leg["v52_layer"]["status"] == "no_layer_in_force"
        assert np.allclose(leg["v52_grid"], leg["v51_grid"], atol=2e-6)


def test_games_locking_before_v52_started_are_never_v52s(tmp_path, v52_live, monkeypatch):
    ko1, ko2, day = _pair(tmp_path)
    monkeypatch.setattr(website_routing, "V52_START_UTC", (ko1 - timedelta(minutes=30)).isoformat())
    scan = v52_live.freeze(root=tmp_path, now=ko1 - timedelta(minutes=55))
    base = tmp_path / v47.OUT_NAME
    assert not (base / "v52_game_missed" / day / "761.json").exists()     # locked before V52 started: not V52's
    assert not (base / "v52_game_sets" / day / "761.json").exists()
    assert scan["games"]["games"] == 1                                     # only the later game is V52's


def test_missed_v52_lock_is_recorded_and_never_graded(tmp_path, v52_live):
    ko1, _, day = _pair(tmp_path)
    scan = v52_live.freeze(root=tmp_path, now=ko1 - timedelta(minutes=15))
    assert scan["days"][day]["status"] == "missed_lock"
    assert not (tmp_path / v47.OUT_NAME / "v52_sets" / f"{day}.json").exists()
    assert (tmp_path / v47.OUT_NAME / "v52_outcomes" / "big" / f"{day}.json").exists()


@pytest.mark.v52_site
def test_website_shows_v52_records_and_the_early_loss(tmp_path, v52_live, monkeypatch):
    import matchday_site
    monkeypatch.setattr(F, "WEBSITE_FROM_DAY", "0000")
    ko1, ko2, day = _pair(tmp_path)
    lock = ko1 - timedelta(minutes=60)
    v52_live.freeze(root=tmp_path, now=lock + timedelta(minutes=2))
    data = matchday_site.build(tmp_path, lock + timedelta(minutes=3))
    dbl = next(d for d in data["doubles"] if d["day"] == day)
    rec = json.loads((tmp_path / v47.OUT_NAME / "v52_sets" / f"{day}.json").read_text())
    assert dbl["locked"] and [l[0] for l in dbl["lines"][:5]] == [x["score1"] for x in rec["five"]["lines"]]
    # First leg ends with a score on no line: lost early, still pending.
    first = rec["fixtures"][0]
    used = {x["score1"] for x in rec["ten"]["lines"]}
    score = next(f"{h}-{a}" for h in range(9) for a in range(9) if f"{h}-{a}" not in used)
    h, a = map(int, score.split("-"))
    finals = {("API-Football", str(first["fixture_id"])): {
        "provider": "API-Football", "fixture_id": str(first["fixture_id"]), "home_team_id": first["home_team_id"],
        "away_team_id": first["away_team_id"], "kickoff_utc": first["kickoff_utc"], "home_goals": h,
        "away_goals": a, "status": "FT", "score_basis": "regulation",
        "verified_at_utc": (ko1 + timedelta(hours=2)).isoformat()}}
    monkeypatch.setattr(v47, "_results", lambda root: finals)
    later = matchday_site.build(tmp_path, ko1 + timedelta(hours=2, minutes=5))
    dbl = next(d for d in later["doubles"] if d["day"] == day)
    assert dbl["status"] == "pending" and dbl["won5"] is None and dbl["eliminated5"] is True
    assert dbl["note"] == T.EARLY_LOSS_NOTE["five"]
    assert later["performance"]["five"]["settled"] == 0               # an early loss is never counted


def test_double_preview_shows_v52_top_scores(tmp_path, v52_live):
    ko1, _, day = _pair(tmp_path)
    _layer(tmp_path, NOW - timedelta(days=1), {"w_dc": 0.9})
    scan = v52_live.freeze(root=tmp_path, now=ko1 - timedelta(hours=1, minutes=20), publish=False)
    prev = scan["days"][day]["preview"]
    slates = v52_live.E.Slates(tmp_path)
    for f in prev["fixtures"]:
        row = next(r for r in slates.all_rows_at(ko1 - timedelta(hours=1, minutes=20))
                   if str(r["forecast"]["fixture_id"]) == str(f["fixture_id"]))
        m = slates.model(row, ko1 - timedelta(hours=1, minutes=20))
        assert f["top_scores"] == F._prediction(m)["top_scores"][:5]
        assert f["v51_top_scores"] == F._prediction({"matrix": m["v51_matrix"]})["top_scores"][:5]


def test_score_shape_shadow_runs_only_when_pair_locks(tmp_path, v52_live, monkeypatch):
    ko1, _, day = _pair(tmp_path)
    lock = ko1 - timedelta(minutes=60)
    calls = []
    def shadow(root, date, cutoff, qa, qb):
        calls.append(cutoff)
        return {"status": "insufficient_history", "research_only": True}
    monkeypatch.setattr(v52_live, "_score_shape_shadow", shadow)
    preview = v52_live.freeze(root=tmp_path, now=lock - timedelta(minutes=5), publish=False)
    assert preview["days"][day]["status"] == "preview"
    assert calls == []
    settled = v52_live.freeze(root=tmp_path, now=lock + timedelta(minutes=2))
    assert settled["days"][day]["status"] == "frozen"
    assert calls and set(calls) == {lock}
    rec = json.loads((tmp_path / v47.OUT_NAME / "v52_sets" / f"{day}.json").read_text())
    assert rec["v52"]["score_shape_research"]["research_only"] is True
    assert rec["v52"]["selection_arm"] == L.PRODUCTION_ARM
    assert set(rec["v52"]["selection_arms"]) == set(L.ARMS)


def test_v525_candidate_policy_removes_only_legacy_score_exclusion(tmp_path, v52_live, monkeypatch):
    from datetime import datetime
    activation = datetime.fromisoformat(F.V52_SCORE_NEUTRAL_FROM_UTC)
    ko = activation + timedelta(hours=8)

    def row(fid, score, *, books=4, pool=True, league=39):
        return {"forecast": {"fixture_id": str(fid), "kickoff_utc": ko.isoformat(),
                             "league_id": league},
                "market": {"bookmakers": list(range(books))}, "exact_pool": pool,
                "probs": {score: .6, (1, 1): .4}}

    rows = [row(1, (2, 0)), row(2, (0, 2)), row(3, (1, 0)),
            row(4, (2, 0), books=3), row(5, (0, 2), pool=False),
            row(6, (2, 0), league=99999)]
    monkeypatch.setattr(v47, "candidate_rows", lambda *a, **kw: rows)
    monkeypatch.setattr(F, "_concentration", lambda row: .5)
    day = v47.sydney_day(ko)

    def ids(slate, universe):
        return {r["forecast"]["fixture_id"] for r in slate[universe][day]}

    before = v52_live._candidates(tmp_path, activation - timedelta(seconds=1))
    after = v52_live._candidates(tmp_path, activation)
    legacy = F._candidates(tmp_path, activation)
    assert ids(before, "big") == ids(legacy, "big") == {"3"}
    assert ids(after, "big") == {"1", "2", "3"}
    assert ids(after, "world") == {"1", "2", "3", "6"}
    assert v52_live.E._candidates is v52_live._candidates


def test_v525_preview_does_not_claim_challenger_approval(tmp_path, v52_live):
    ko1, _, day = _pair(tmp_path)
    scan = v52_live.freeze(root=tmp_path, now=ko1 - timedelta(minutes=80), publish=False)
    preview = scan["days"][day]["preview"]
    status = preview["v525_primary"]
    assert status["status"] == "not_evaluated_preview"
    assert status["preview_engine"] == "v52"
    assert status["minimum_training_days"] == 5
    assert status["minimum_training_games"] == 200
    assert len(preview["five"]["lines"]) == 5
