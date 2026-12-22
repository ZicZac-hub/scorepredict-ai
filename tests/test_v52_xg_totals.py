"""New signals remain separate from primary V52/V52.5 forecasts."""
from copy import deepcopy
from datetime import timedelta
import json

import numpy as np
import pytest

import v52_live as live
import v52_xg_totals as X

V = X.V
AT = V.utc("2026-12-17T19:00:00Z")
KO = AT + timedelta(hours=1)
Q = live.M.dc_matrix(1.2, 1.1)
EVIDENCE = {"core_evidence": True, "sources_with_weight": ["venue"], "win_draw_win": {
    "history": {"home": .40, "draw": .30, "away": .30},
    "xg_provider": {"home": .50, "draw": .30, "away": .20}}}


def leg(fid="17"):
    return dict(fixture_id=fid, provider="API-Football", home_team_id=fid + "1", away_team_id=fid + "2",
                home_team="East" + fid, away_team="West" + fid, competition="Senior League",
                kickoff_utc=KO.isoformat(), prices_observed_utc=AT.isoformat(),
                bookmakers=list("ABCD"), v52_grid=live._round(Q), v51_evidence=deepcopy(EVIDENCE))


def capture(root, name="one", *, seen=AT, bad_digest=False, books="ABCD", update=None, kickoff=KO,
            identity="17", incomplete=False):
    prices = {"Under 1.5": 3., "Over 1.5": 1.4, "Under 4.5": 1.15, "Over 4.5": 6.}
    if incomplete:
        prices.pop("Over 4.5")
    markets = {b: {"over_under": {"prices": prices, "update_utc": (update or seen).isoformat()}} for b in books}
    quote = {"provider": "API-Football", "fixture_id": identity,
             "kickoff_utc": kickoff.isoformat(), "observed_at_utc": seen.isoformat()}
    rec = {"observed_at_utc": seen.isoformat(), "fixture_id": "17", "other_markets": markets,
           "correct_score_market_quotes": [quote]}
    rec["record_sha256"] = "tampered" if bad_digest else V.digest(rec)
    p = root / V.OUT_NAME / "odds" / "17" / (name + ".json")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rec))
    return rec["record_sha256"]


@pytest.mark.parametrize("args", [
    {"seen": AT + timedelta(microseconds=1)}, {"update": AT + timedelta(minutes=1)},
    {"seen": AT - timedelta(hours=49)}, {"update": AT - timedelta(days=4)},
    {"kickoff": KO + timedelta(hours=1)}, {"identity": "999"},
    {"bad_digest": True}, {"books": ["A", "B", "C", " c "]}, {"incomplete": True}])
def test_reject_bad_receipt(tmp_path, args):
    capture(tmp_path, **args)
    assert X.totals(tmp_path, leg(), AT) is None


def test_withdrawn_prices_and_newer_after_lock(tmp_path):
    d = capture(tmp_path, seen=AT-timedelta(minutes=2))
    capture(tmp_path, "late", seen=AT+timedelta(seconds=1), incomplete=True)
    fair = X.totals(tmp_path, leg(), AT)
    assert fair["capture_sha256"] == [d] and fair["books"] == 4
    assert 0 < fair["under_1_5"] < fair["under_4_5"] < 1
    capture(tmp_path, "new", seen=AT, books=["B"], incomplete=True)
    assert X.totals(tmp_path, leg(), AT) is None


def test_adjustment_is_bounded_and_preserves_tail(tmp_path):
    capture(tmp_path)
    signal = X.inputs(tmp_path, leg(), AT, EVIDENCE)
    assert signal["relative_xg"] == pytest.approx([1.25, 1., 2/3])
    original = Q.copy()
    p = X.adjust(Q, signal)
    assert not np.allclose(Q, p) and np.all(p>=0) and np.isclose(p.sum(), 1.)
    assert np.allclose(p[~X.shape.EXACT], Q[~X.shape.EXACT])
    np.testing.assert_array_equal(original, Q)
    assert np.allclose(X.adjust(Q, {}), Q)
    assert X._relative_xg(dict(EVIDENCE, sources_with_weight=["xg_provider"])) is None
    assert X._relative_xg({"win_draw_win": {"history": {"home": 0}}}) is None
    with pytest.raises(ValueError):
        X.adjust(Q, {"relative_xg": [1, 1, float("nan")]})


def test_pair_unavailable_or_uncertified(tmp_path):
    a, b = leg(), leg("18")
    assert X.pair(tmp_path, [a,a], AT) is None
    assert X.pair(tmp_path, [a,b], KO) is None
    a["v51_evidence"] = b["v51_evidence"] = {}
    assert X.pair(tmp_path, [a,b], AT) is None
    capture(tmp_path)
    b["v52_grid"] = np.eye(11)[-1:, :].T @ np.eye(11)[-1:, :]
    assert X.pair(tmp_path, [a,b], AT) is None


def test_game_prospectively_scored_only_from_frozen_inputs(tmp_path, monkeypatch):
    capture(tmp_path)
    body = dict(mode="v52_every_game", fixture=leg(), sydney_date=X.FROM_DAY, evidence=EVIDENCE,
                cutoff_utc=AT.isoformat(), predicted_at_utc=AT.isoformat(), v52_grid=live._round(Q),
                v52_prediction={"top_scores": [{"score": "1-1"}]})
    samples = [((X.FROM_DAY, X.shape.grid(body["v52_grid"]), (1,1)), body, KO)]
    assert X.game_scores(samples)["matched"] == 0
    body["xg_totals"] = X.freeze_game(tmp_path, body, AT)
    monkeypatch.setattr(X, "totals", lambda *a: pytest.fail("re-read mutable prices"))
    report = X.game_scores(samples)
    assert report["matched"] == report["with_xg"] == report["with_totals"] == 1
    assert report["v52"]["top_score_hits"] == 1
    body["xg_totals"]["grid_sha256"] = "mismatch"
    assert X.game_scores(samples)["invalid"] == 1


def test_lock_and_settlement_use_only_official_fixture_results(monkeypatch, tmp_path):
    capture(tmp_path)
    finals = {}
    monkeypatch.setattr(live.V, "_results", lambda root: finals)
    monkeypatch.setattr(live.E, "grade_games", lambda *a, **kw: [])
    legs = [leg(),leg("18")]
    models = [dict(matrix=Q, market=Q, row={"forecast": f}) for f in legs]
    lines = [dict(score1="0-0", score2=f"0-{i}", first_probability=.1,
                  second_probability=.1, joint_probability=.01) for i in range(5)]
    bet = dict(lines=lines, estimated_coverage=.05)
    base = dict(fixtures=legs, five=bet, ten=bet, v52={"selection_arms":{}}, official=True,
                official_frozen=True, sydney_date=X.FROM_DAY, decision_cutoff_utc=AT.isoformat())
    monkeypatch.setattr(live,"_body",lambda *a:deepcopy(base))
    def freeze():
        return live._freeze_pair_body(tmp_path, X.FROM_DAY, [(0,*models,[])], AT, {}, 60)
    body = freeze()
    arm = body["v52"]["selection_arms"][X.ARM]
    assert len(set(map(tuple, arm["five"]))) == 5
    assert not arm["promotion_allowed"] and body["five"] == bet
    rec = live.E._locked(body, AT, AT+timedelta(minutes=1))
    path = tmp_path / V.OUT_NAME / live.SET_DIR / f"{X.FROM_DAY}.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(rec))
    later = KO+timedelta(hours=3)
    for i, (f, score) in enumerate(zip(legs, arm["five"][0])):
        h,a = map(int, score.split("-"))
        finals["API-Football", f["fixture_id"]] = dict(
            **f, status="FT", score_basis="regulation", home_goals=h, away_goals=a,
            verified_at_utc=later.isoformat())
        summary = live.evaluate(tmp_path,now=later)["xg_totals"]["official_pair_comparison"]
        assert summary["matched_days"] == i
    assert summary["challenger_hits"] == 1
    finals["API-Football","17"]["corrected_at_utc"] = (later+timedelta(hours=1)).isoformat()
    assert not live.evaluate(tmp_path,now=later)["xg_totals"]["official_pair_comparison"]["matched_days"]
    assert json.loads(path.read_text()) == rec
    def broken(*a):
        raise ValueError("source unavailable")
    monkeypatch.setattr(X, "pair", broken)
    assert freeze()["five"] == bet


@pytest.mark.v52_site
@pytest.mark.parametrize("engine", ["V52", "V58"])
def test_real_freeze_records_the_same_prices_on_game_and_pair(tmp_path, monkeypatch, engine):
    start = "9999-01-01" if engine == "V52" else "2000-01-01"
    monkeypatch.setattr(live.website_routing, "V58_START_UTC", start + "T00:00:00+00:00")
    from test_v52 import _pair
    from v50_big_games import _SMOOTH
    _SMOOTH.clear()
    ko, _, day = _pair(tmp_path, a=17, b=18)
    cutoff = ko-timedelta(hours=1)
    digest = capture(tmp_path, seen=cutoff, kickoff=ko)
    live.freeze(root=tmp_path, now=cutoff+timedelta(minutes=2))
    base = tmp_path/V.OUT_NAME
    record = json.loads((base/live.SET_DIR/f"{day}.json").read_text())
    game = json.loads((base/live.GAME_DIR/day/"17.json").read_text())
    arm = record["v52"]["selection_arms"][X.ARM]
    signal = next(s for s in arm["inputs"] if s["fixture_id"] == "17")
    assert signal["totals"]["capture_sha256"] == [digest]
    frozen = X.frozen_signal(game)
    assert signal == frozen["inputs"]
    assert frozen["research_only"]
    if engine == "V52":
        assert frozen == game["xg_totals"] and "v58" not in game
    else:
        assert frozen == game["v58"]["xg_totals"] and "xg_totals" not in game
        raw = game["v58"]["base_grid"]
        full = X.adjust(raw, signal)
        assert V.digest(full.round(10).tolist()) == frozen["grid_sha256"]
        assert np.allclose(game["v52_grid"], .5 * (X.shape.grid(raw) + full), atol=1e-6)
    assert record["v52"]["selection_arm"] == live.L.PRODUCTION_ARM
    assert "_source_context" not in json.dumps([record,game])
    _SMOOTH.clear()


def test_v58_research_uses_original_grid_and_frozen_receipt_once(tmp_path, monkeypatch):
    capture(tmp_path)
    body = dict(mode="v52_every_game", fixture=leg(), sydney_date=X.FROM_DAY, evidence=EVIDENCE,
                cutoff_utc=AT.isoformat(), predicted_at_utc=AT.isoformat(), v52_grid=live._round(Q),
                v52_prediction={"top_scores": [{"score": "1-1"}]})
    frozen = X.freeze_game(tmp_path, body, AT)
    raw = body["v52_grid"]
    full = X.adjust(raw, frozen["inputs"])
    half = .5 * (X.shape.grid(raw) + full)
    trace = dict(engine="V58", cutoff_utc=AT.isoformat(), adjusted=True, base_grid=raw, xg_totals=frozen)
    body.update(v58=trace, v52_grid=live._round(half))
    samples = [((X.FROM_DAY, half, (1, 1)), body, KO)]
    monkeypatch.setattr(X, "totals", lambda *a: pytest.fail("re-read mutable prices"))
    report = X.game_scores(samples)
    assert report["matched"] == 1 and report["invalid"] == 0
    assert report[X.ARM]["log_loss"] == pytest.approx(-np.log(full[1, 1]))
    assert report["v52"]["log_loss"] == pytest.approx(-np.log(half[1, 1]))
    body["xg_totals"] = frozen
    assert X.game_scores(samples)["invalid"] == 1
    del body["xg_totals"]
    trace["cutoff_utc"] = (AT+timedelta(seconds=1)).isoformat()
    assert X.game_scores(samples)["invalid"] == 1
    trace["cutoff_utc"] = AT.isoformat()
    trace["base_grid"] = live._round(live.M.dc_matrix(2., 1.5))
    assert X.game_scores(samples)["invalid"] == 1
