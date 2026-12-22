"""V53: coherent prices, GOAL line-ups, point-in-time replay, slates, diagnosis, website facts."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

import numpy as np
import pytest

import matchday_site
import v47_pro_five as V
import v47_worldwide as W
import v51_full_evidence as F
import v51_sources as S
import v52_failures as FA
import v52_live as live
import v53_diagnostics as D
import v53_market as K
import v53_replay as P
import v53_research as R
import v53_slate as Z

ROOT = Path(__file__).resolve().parents[1] / "data"
NOW = datetime(2026, 12, 20, 9, tzinfo=timezone.utc)
KICK = NOW + timedelta(hours=1)
SCORES = [(h, a) for h in range(5) for a in range(5)]


import v50_big_games  # noqa: E402
import website_routing  # noqa: E402

# conftest switches V52 off for older tests; these are the values the live service uses.
LIVE = ((website_routing, "V52_FROM_DAY", website_routing.V52_FROM_DAY),
        (website_routing, "V52_START_UTC", website_routing.V52_START_UTC),
        (live.E, "REGISTERED_FROM_DAY", live.E.REGISTERED_FROM_DAY), (live.E, "WEBSITE_FROM_DAY", live.E.WEBSITE_FROM_DAY),
        (V, "DAILY_LOCK_SYDNEY", V.DAILY_LOCK_SYDNEY),
        (v50_big_games, "BIG_OFFICIAL_FROM_DAY", v50_big_games.BIG_OFFICIAL_FROM_DAY))


@pytest.fixture
def live_settings(monkeypatch):
    for module, name, value in LIVE:
        monkeypatch.setattr(module, name, value)


def book(name, when, price=12.0, n=20, updated=None, **scores):
    out = []
    for i, (h, a) in enumerate(SCORES[:n]):
        out.append({"market": "correct_score_90min", "fixture_id": "1", "kickoff_utc": KICK.isoformat(),
                    "bookmaker": name, "score": [h, a], "decimal_odds": price + i / 10,
                    "updated_at_utc": (updated or when).isoformat(), "observed_at_utc": when.isoformat()})
    return out


# --------------------------------------------------------------- bookmaker price lists

def test_one_new_price_is_never_mixed_into_twelve_old_ones():
    old, new = book("Alpha", NOW - timedelta(hours=8), price=8.0, n=12), book("Alpha", NOW - timedelta(minutes=5), price=3.0, n=1)
    mixed = V.market_distribution(old + new, cutoff=NOW, kickoff=KICK, coherent=False)
    clean = V.market_distribution(old + new, cutoff=NOW, kickoff=KICK, coherent=True)
    only_old = V.market_distribution(old, cutoff=NOW, kickoff=KICK, coherent=True)
    assert mixed["probs"] != only_old["probs"]                 # the defect: 12 old prices and 1 new one
    assert mixed["newest_observed_utc"] == (NOW - timedelta(minutes=5)).isoformat()
    assert clean["probs"] == only_old["probs"]
    assert clean["newest_observed_utc"] == (NOW - timedelta(hours=8)).isoformat()


def test_a_bookmaker_missing_from_the_newest_full_reply_has_withdrawn():
    early = [q for b in ("A", "B", "C", "Gone") for q in book(b, NOW - timedelta(hours=29))]
    late = [q for b in ("A", "B", "C") for q in book(b, NOW - timedelta(minutes=13))]
    got = V.market_distribution(early + late, cutoff=NOW, kickoff=KICK, coherent=True)
    assert got["bookmakers"] == ["A", "B", "C"]
    assert got["quality"]["oldest_receipt_age_minutes"] == 13.0
    assert got["quality"]["left_out"][0]["bookmaker"] == "Gone" and got["quality"]["left_out"][0]["reason"] == "withdrawn"
    assert "Gone" in V.market_distribution(early + late, cutoff=NOW, kickoff=KICK, coherent=False)["bookmakers"]


def test_a_partial_newest_reply_withdraws_nobody():
    early = [q for b in ("A", "B", "C") for q in book(b, NOW - timedelta(hours=3))]
    got = K.distribution(early + book("A", NOW - timedelta(minutes=5)), cutoff=NOW, kickoff=KICK)
    assert got["bookmakers"] == ["A", "B", "C"]
    ages = {b["bookmaker"]: b["receipt_age_minutes"] for b in got["quality"]["books"]}
    assert ages == {"A": 5.0, "B": 180.0, "C": 180.0}


def test_contradictory_late_and_marginless_prices_are_not_used():
    good = book("A", NOW - timedelta(hours=2))
    clash = book("A", NOW - timedelta(hours=1))
    clash.append({**clash[0], "decimal_odds": 99.0})
    got = K.snapshots(good + clash, cutoff=NOW, kickoff=KICK)
    assert got["books"]["a"]["receipt"] == NOW - timedelta(hours=2)
    assert got["left_out"][0]["reason"] == "contradictory_prices"
    assert K.distribution(book("A", NOW + timedelta(minutes=1)), cutoff=NOW, kickoff=KICK) is None
    assert K.distribution(book("A", NOW - timedelta(hours=1), price=500.0), cutoff=NOW, kickoff=KICK) is None


def test_names_differing_in_case_or_spaces_are_one_bookmaker():
    quotes = book("Bet365", NOW - timedelta(hours=1)) + book(" BET365 ", NOW - timedelta(hours=1))
    assert len(K.snapshots(quotes, cutoff=NOW, kickoff=KICK)["books"]) == 1
    assert K.book_key(True) is None and K.book_key("  ") is None


def test_the_selector_changes_new_locks_only():
    before = datetime.fromisoformat(K.COHERENT_FROM_UTC) - timedelta(seconds=1)
    assert not K.active(before) and K.active(K.COHERENT_FROM_UTC)
    assert V.sydney_day(K.COHERENT_FROM_UTC) == "2026-12-19"     # 11pm: the first lock window of the 20th
    assert P.day_start("2026-12-20") == datetime.fromisoformat(K.COHERENT_FROM_UTC)


def test_frozen_quote_digests_still_verify():
    rows = matched = 0
    for day in ("14", "15", "16", "17", "18"):
        rec = json.loads((ROOT / V.OUT_NAME / "v52_sets" / f"2026-12-{day}.json").read_text())
        for leg in rec["fixtures"]:
            ref = F.odds_reference(ROOT, leg, rec["decision_cutoff_utc"])
            rows += ref["quotes_eligible"]
            matched += ref["quotes_sha256"] == leg["v51_inputs"]["odds"]["quotes_sha256"]
    assert (rows, matched) == (19368, 10)


# --------------------------------------------------------------- GOAL API line-ups

def goal_body(goal_id="g1", count=11):
    def side(name):
        return {"startingLineups": [{"lineupPlayer": f"{name} {i}", "playerId": f"{name}{i}", "team": name,
                                     "type": "startingLineup", "fixtureId": goal_id, "player": None} for i in range(count)],
                "substitutes": [{"lineupPlayer": f"{name} sub {i}", "team": name, "type": "substitute"} for i in range(9)],
                "coach": [{"lineupPlayer": f"{name} coach", "team": name, "type": "coach"}], "missingPlayers": []}
    return {"success": True, "fixtureId": goal_id, "source": "cache",
            "data": {"hasLineups": True, "home": side("home"), "away": side("away"), "homeFormation": "4-3-3"}}


def test_nested_goal_lineups_are_read():
    got = S.goal_lineups(goal_body(), "g1")
    assert [len(got[s]["names"]) for s in ("home", "away")] == [11, 11]
    assert got["home"]["names"][0] == "home 0" and "ids" not in got["home"]      # GOAL ids are not API-Football ids
    nested = goal_body()
    for p in nested["data"]["home"]["startingLineups"]:
        p["player"] = {"name": p.pop("lineupPlayer"), "id": p.pop("playerId")}
    assert S.goal_lineups(nested, "g1")["home"]["names"][10] == "home 10"


@pytest.mark.parametrize("damage, reason", [
    (lambda b: b["data"]["home"]["startingLineups"].pop(), "not_eleven"),
    (lambda b: b["data"]["home"]["startingLineups"][3].update(lineupPlayer="home 2"), "repeated_player"),
    (lambda b: b["data"]["home"]["startingLineups"][3].update(playerId="home2"), "repeated_player"),
    (lambda b: b["data"]["home"]["startingLineups"][3].update(team="away"), "wrong_side"),
    (lambda b: b["data"]["home"]["startingLineups"][3].update(fixtureId="other"), "wrong_fixture"),
    (lambda b: b["data"]["home"]["startingLineups"][3].update(type="substitute"), "not_a_starter"),
    (lambda b: b["data"]["home"]["startingLineups"][3].update(lineupPlayer=None), "unnamed_player")])
def test_an_unconfirmed_eleven_is_rejected(damage, reason):
    body = goal_body()
    damage(body)
    assert S.goal_lineups(body, "g1", explain=True) == ({}, {"home": reason})


def test_goal_lineups_need_the_right_fixture_and_tolerate_missing_ids():
    assert S.goal_lineups(goal_body("other"), "g1") == {}
    body = goal_body()
    for p in body["data"]["away"]["startingLineups"]:
        p.pop("playerId")
    assert "goal_player_ids" not in S.goal_lineups(body, "g1")["away"]
    kept = S.compact_goal_lineups(body)
    assert S.goal_lineups(kept, "g1") and len(json.dumps(kept)) < 8000


def test_a_goal_eleven_without_a_bench_is_probable_not_confirmed():
    """The provider publishes a probable XI about two hours early, with no substitutes."""
    for empty in ([], None, "none", [{"type": "substitute"}], [{"lineupPlayer": "home coach", "type": "coach"}]):
        body = goal_body()
        for side in ("home", "away"):
            body["data"][side]["substitutes"] = empty
        want = ({}, {"home": "no_bench_probable_xi", "away": "no_bench_probable_xi"})
        assert S.goal_lineups(body, "g1", explain=True) == want
        assert S.goal_lineups(S.compact_goal_lineups(body), "g1", explain=True) == want
    body = goal_body()
    body["data"]["away"]["substitutes"] = []
    assert S.goal_lineups(body, "g1", explain=True) == ({}, {"away": "no_bench_probable_xi"})


def test_captured_probable_goal_eleven_is_not_confirmed():
    path = ROOT / V.OUT_NAME / "v51" / "evidence" / "1557522" / "goal_api_20261219T133404Z.json"
    rec = json.loads(path.read_text())
    assert rec["lineups_raw"]["data"]["home"]["startingLineups"]
    assert S.goal_lineups(rec["lineups_raw"], rec["goal_fixture"]["id"]) == {}


def test_captured_goal_reply_without_a_lineup_stays_empty():
    folder = ROOT / V.OUT_NAME / "v51" / "evidence" / "1636436"
    for path in folder.glob("goal_api_*.json"):
        rec = json.loads(path.read_text())
        assert rec["lineups_raw"]["data"]["hasLineups"] is False
        assert S.goal_lineups(rec["lineups_raw"], rec["goal_fixture"]["id"]) == {}


def test_a_lineup_received_after_the_lock_is_never_used():
    lock = datetime(2026, 12, 17, 19, tzinfo=timezone.utc)
    assert not S.latest_part(ROOT, "1636458", "lineups", lock)["teams"]
    later = S.latest_part(ROOT, "1636458", "lineups", lock + timedelta(minutes=45))
    assert later["teams"] and V.utc(later["seen_at_utc"]) > lock


@pytest.mark.parametrize("ours, theirs, same", [
    ("FC Nordsjaelland", "Nordsjælland", True), ("Wisla Plock", "Wisła Płock", True),
    ("Heart Of Midlothian", "Hearts", True), ("FC Copenhagen", "København", True), ("Al-Hazm", "Al Hazem", True),
    ("Al-Fayha", "Al Amir Dongola", False), ("Arsenal", "Arsenal U21", False), ("Juventus W", "Juventus", False),
    ("Java United", "Malut United", False), ("Leeds United U21", "West Ham United U21", False)])
def test_club_names_across_providers(ours, theirs, same):
    assert bool(S.club_similarity(ours, theirs)) is same


# --------------------------------------------------------------- point in time

def test_fixture_lists_are_read_as_received(tmp_path):
    def listing(status, at):
        return {"date": "2026-12-20", "fetched_at_utc": at.isoformat(), "fixtures": [
            {"fixture_id": "7", "status": status, "kickoff_utc": KICK.isoformat(), "home_team": "A", "away_team": "B",
             "home_team_id": "1", "away_team_id": "2", "league_id": "9", "league": "L", "country": "C"}]}
    for status, at in (("NS", NOW - timedelta(hours=5)), ("FT", NOW + timedelta(hours=5))):
        W.keep_fixture_list(tmp_path, listing(status, at))
    W._write(tmp_path / V.OUT_NAME / "fixtures" / "2026-12-20.json", listing("FT", NOW + timedelta(hours=5)))
    assert W.world_fixture_index(tmp_path)["7"]["status"] == "FT"
    assert W.world_fixture_index(tmp_path, as_of=NOW)["7"]["status"] == "NS"
    assert "7" in W.world_forecasts(tmp_path, NOW, set())
    assert W.world_fixture_index(tmp_path, as_of=NOW - timedelta(hours=6)) == {}


def test_a_list_without_a_receipt_time_never_enters_a_replay(tmp_path):
    item = {"fixture_id": "7", "status": "FT", "kickoff_utc": KICK.isoformat()}
    W._write(tmp_path / V.OUT_NAME / "fixtures" / "2026-12-20.json", {"date": "2026-12-20", "fixtures": [item]})
    assert "7" in W.world_fixture_index(tmp_path) and W.world_fixture_index(tmp_path, as_of=NOW) == {}


def test_a_damaged_old_list_does_not_stop_the_refresh(tmp_path):
    path = tmp_path / V.OUT_NAME / "fixtures" / "2026-12-20.json"
    W._write(path, {"date": "../../escape", "fetched_at_utc": "not a time", "fixtures": []})
    assert W.refresh_fixture_lists(tmp_path, NOW, lambda params: [], set()) >= 1
    assert json.loads(path.read_text())["fetched_at_utc"] == NOW.isoformat()
    with pytest.raises(ValueError):
        W.keep_fixture_list(tmp_path, {"date": "../../escape", "fetched_at_utc": NOW.isoformat()})


def test_lists_with_nothing_in_common_give_no_market():
    low = [(0, i) for i in range(12)], [(1, i) for i in range(12)], [(2, i) for i in range(12)]
    quotes = []
    for name, cells in zip("ABC", low):
        rows = book(name, NOW - timedelta(minutes=5), price=8.0, n=12)
        quotes += [{**q, "score": list(c)} for q, c in zip(rows, cells)]
    assert K.distribution(quotes, cutoff=NOW, kickoff=KICK) is None


def test_every_fetched_list_is_kept_with_its_own_receipt(tmp_path):
    ticks = iter([NOW + timedelta(seconds=20), NOW + timedelta(seconds=40)])
    W.refresh_fixture_lists(tmp_path, NOW, lambda params: [], set(), clock=lambda: next(ticks, NOW + timedelta(minutes=1)))
    stamps = [json.loads(p.read_text())["fetched_at_utc"]
              for p in sorted((tmp_path / V.OUT_NAME / W.LIST_HISTORY).glob("*/*.json"))]
    assert stamps and min(stamps) >= (NOW + timedelta(seconds=20)).isoformat()


@pytest.mark.parametrize("day", ["2026-12-17", "2026-12-18"])
def test_worldwide_locks_replay_exactly_from_received_inputs(day, live_settings):
    out = P.official_replay(ROOT, day)
    assert out["reproduced"], out
    assert out["eligible_pairs"] == {"2026-12-17": 21, "2026-12-18": 153}[day]


def test_a_rule_switched_off_later_does_not_change_an_older_lock(tmp_path):
    path = tmp_path / V.OUT_NAME / V.EXACT_RULES
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"temper_off": True, "decisions": {"temper_off": {"decided_at_utc": NOW.isoformat()}}}))
    assert V.exact_temper(tmp_path, NOW - timedelta(seconds=1)) == V.EXACT_TEMPER_AT
    assert V.exact_temper(tmp_path, NOW) is None and V.exact_temper(tmp_path) is None
    assert V.multi_market_on(tmp_path, NOW)


def test_prices_received_after_the_lock_change_nothing():
    lock = datetime(2026, 12, 14, 19, tzinfo=timezone.utc)
    for fid in ("1557512", "1570487"):
        quotes = V.load_quotes(ROOT, fid)
        late = [q for q in quotes if V.utc(q["observed_at_utc"]) > lock]
        kick = next(q["kickoff_utc"] for q in quotes)
        assert late                                                   # the 19:07:25 capture exists
        known = [q for q in quotes if V.utc(q["observed_at_utc"]) <= lock]
        for coherent in (False, True):
            assert V.market_distribution(quotes, cutoff=lock, kickoff=kick, coherent=coherent) == \
                V.market_distribution(known, cutoff=lock, kickoff=kick, coherent=coherent)


def test_training_uses_the_live_lead_and_only_public_results():
    import v51_research
    assert P.LEAD == timedelta(minutes=60) == v51_research.LOCK_BEFORE
    import inspect
    assert inspect.signature(v51_research.settled).parameters["lead"].default == P.LEAD
    start = P.day_start("2026-12-18")
    rows = [{"day": "2026-12-17", "kickoff_utc": (start - timedelta(hours=h)).isoformat()} for h in (1, 3)]
    assert P.earlier(rows, "2026-12-18") == rows[1:]                  # the late game was still being played


# --------------------------------------------------------------- slates and shadow arms

def slate_leg(fid, hours, strong=2.0):
    import v51_model as M
    return ({"fixture_id": fid, "kickoff_utc": (NOW + timedelta(hours=hours)).isoformat(), "home_team": f"H{fid}",
             "away_team": f"A{fid}", "home_team_id": f"1{fid}", "away_team_id": f"2{fid}"}, M.dc_matrix(strong, 0.5))


def test_every_pair_is_ranked_and_close_kickoffs_can_be_required():
    made = {f: slate_leg(f, h, s) for f, h, s in (("1", 1, .6), ("2", 2, 1.2), ("3", 20, .5), ("4", 21, 2.5))}
    legs, grids = {k: v[0] for k, v in made.items()}, {k: v[1] for k, v in made.items()}
    ranked = Z.ranked_pairs(legs, grids)
    assert len(ranked) == 6 and ranked == sorted(ranked, key=lambda r: (-r[0], r[1], r[2]))
    close = Z.ranked_pairs(legs, grids, close=timedelta(hours=3))
    assert {r[1:3] for r in close} == {("1", "2"), ("3", "4")}
    import v52_5_strength_shape as strength
    chance, a, b, joint = ranked[0]
    lines, coverage = strength.exact_five(grids[a], grids[b])
    assert [(x, y) for _, x, y, _, _ in joint] == lines and abs(coverage - chance) < 1e-12
    assert len({(x, y) for _, x, y, _, _ in joint}) == 5


def test_the_five_lines_match_a_search_of_all_ten_thousand_combinations():
    rng = np.random.default_rng(3)
    qa, qb = (rng.dirichlet(np.ones(121) * .3).reshape(11, 11) for _ in range(2))
    for q in (qa, qb):
        q[10, :], q[:, 10] = 1e-9, 1e-9
        q /= q.sum()
    every = np.sort(np.outer(qa[:10, :10].ravel(), qb[:10, :10].ravel()).ravel())[::-1]
    assert len(every) == 10000
    chance, _ = Z.five_of(Z._leg_top(qa), Z._leg_top(qb))
    assert abs(chance - every[:5].sum()) < 1e-12
    qa[10, 10] = 5.0
    assert Z.five_of(Z._leg_top(qa / qa.sum()), Z._leg_top(qb)) is None      # a folded tail could outrank a line


def test_retempering_keeps_a_probability_distribution():
    _, q = slate_leg("1", 1)
    flat = Z.retemper(q, q, dict.fromkeys(Z.FEATURES, 0.0))
    assert np.allclose(flat, q / q.sum(), atol=1e-9)
    sharp = Z.retemper(q, q, {"constant": .2, "concentration": 0, "disagreement": 0})
    assert abs(sharp.sum() - 1) < 1e-12 and sharp.max() > q.max()


def frozen(root, day, legs, lines, *, at=NOW, chance=.1):
    body = {"sydney_date": day, "status": "frozen", "official": True, "official_frozen": True, "prospective": True,
            "fixtures": legs, "decision_cutoff_utc": at.isoformat(), "predicted_at_utc": at.isoformat(),
            "five": {"lines": lines, "estimated_coverage": chance}, "ten": {"lines": lines, "estimated_coverage": chance}}
    Z._once(root / V.OUT_NAME / "v52_sets" / f"{day}.json", body)
    return json.loads((root / V.OUT_NAME / "v52_sets" / f"{day}.json").read_text())


def lines(*pairs):
    return [{"score1": a, "score2": b, "first_probability": .1, "second_probability": .1, "joint_probability": .01}
            for a, b in pairs]


FIVE = (("1-0", "1-0"), ("1-0", "2-0"), ("2-0", "1-0"), ("0-0", "1-0"), ("1-1", "1-0"))


def final(leg, score, at):
    h, a = map(int, score.split("-"))
    return {("API-Football", leg["fixture_id"]): {
        "provider": "API-Football", "fixture_id": leg["fixture_id"], "home_team_id": leg["home_team_id"],
        "away_team_id": leg["away_team_id"], "kickoff_utc": leg["kickoff_utc"], "home_goals": h, "away_goals": a,
        "score_basis": "regulation", "status": "FT", "verified_at_utc": at.isoformat()}}


def test_shadow_pairs_settle_as_whole_lines_and_never_promote(tmp_path):
    legs = {f: slate_leg(f, 1)[0] for f in ("1", "2", "3")}
    rec = frozen(tmp_path, "2026-12-20", [legs["1"], legs["2"]], lines(*FIVE))
    arm = {"status": "frozen", "fixture_ids": ["1", "3"], "estimated_coverage": .12, "lines": lines(*FIVE)}
    Z._once(Z.base(tmp_path) / "slates" / "2026-12-20.json", {
        "status": "frozen", "sydney_date": "2026-12-20", "written_at_utc": NOW.isoformat(), "fixtures": legs,
        "official_record_sha256": rec["record_sha256"], "official_fixture_ids": ["1", "2"], "eligible_pairs": 3,
        "official_rank_in_every_league_pool": 2, "arms": {"K_big_games_first": arm,
                                                          "N_close_kickoffs": {**arm, "fixture_ids": ["2", "3"]},
                                                          "M_every_league_reliability": {"status": "no_reliability_fit"}}})
    at = NOW + timedelta(hours=4)
    finals = {**final(legs["1"], "1-0", at), **final(legs["2"], "3-3", at), **final(legs["3"], "2-0", at)}
    import v51_settle
    rows, invalid = v51_settle.grade_pair_dir(tmp_path, "v52_sets", at, finals)
    out = Z.grade(tmp_path, finals, at, rows)
    assert not invalid and out["promotion_allowed"] is False and out["window_accuracy"].startswith("sealed")
    assert out["pair_arms"]["K_big_games_first"]["hits"] == 1                    # 1-0 & 2-0 is one line
    assert out["pair_arms"]["N_close_kickoffs"]["hits"] == 0                  # 3-3 & 2-0 is on none
    assert out["pair_arms"]["M_every_league_reliability"]["unavailable"] == 1
    assert out["pair_arms"]["K_big_games_first"]["official_hits_same_days"] == 0


def test_a_slate_is_frozen_before_kickoff_or_recorded_as_skipped(tmp_path, monkeypatch):
    legs = [slate_leg(f, 1)[0] for f in ("1", "2")]
    rec = frozen(tmp_path, "2026-12-20", legs, lines(*FIVE))
    monkeypatch.setattr(Z, "build_slate", lambda root, record, now: {"status": "frozen", "sydney_date": "2026-12-20",
                                                                     "official_record_sha256": rec["record_sha256"]})
    assert Z.freeze_slates(tmp_path, NOW) == [("2026-12-20", "frozen")]
    assert Z.freeze_slates(tmp_path, NOW) == []                                # once only
    other = tmp_path / "late"
    frozen(other, "2026-12-20", legs, lines(*FIVE))
    assert Z.freeze_slates(other, NOW + timedelta(hours=2)) == [("2026-12-20", "skipped")]


def test_missed_decision_windows_are_recorded_not_filled_in(tmp_path):
    frozen(tmp_path, "2026-12-20", [slate_leg(f, 1)[0] for f in ("1", "2")], lines(*FIVE))
    assert Z.freeze_windows(tmp_path, NOW) == []
    done = Z.freeze_windows(tmp_path, NOW + timedelta(minutes=55))
    assert [x[2] for x in done] == ["skipped", "skipped"]


# --------------------------------------------------------------- events and diagnosis

def test_official_v52_legs_come_first_for_match_events(tmp_path):
    made = {f: slate_leg(f, -5)[0] for f in ("1", "2", "3", "4")}
    for folder, pair in (("v51_sets", ("1", "3")), ("v52_sets", ("1", "2")), ("v52_world_sets", ("2", "4"))):
        Z._once(tmp_path / V.OUT_NAME / folder / "2026-12-19.json", {"fixtures": [made[f] for f in pair]})
    assert [x["fixture_id"] for x in F.finished_pick_legs(tmp_path, NOW)] == ["1", "2", "4", "3"]


class Provider:
    """The live client with a scripted provider behind it."""

    def __new__(cls, root, used, limit, replies=None, now=NOW):
        ledger = S.Ledger(root, now, "live", {"api_football": limit, "goal_api": 0})
        ledger.counts["api_football"] = used
        made = []

        def request(key, endpoint, params, **_):
            made.append((endpoint, params))
            return {"data": (replies or {}).get(endpoint, []), "metadata": {}}
        api = S.ApiFootball("key", ledger, request=request, max_calls=F.CALLS_PER_CYCLE, reserve=F.DAILY_RESERVE,
                            cycle_reserve=F.CYCLE_RESERVE)
        api.made = made
        return api


def test_the_lock_keeps_its_own_requests_when_background_work_used_the_day(tmp_path):
    import v52_coverage as coverage
    api = Provider(tmp_path, 1600, 1600)
    assert api.get("/odds", {"fixture": 1}) is None
    allowance = {"shared_headroom": 1300, "can_expand": False}
    assert coverage.protect_lock(api, allowance) == 120 == allowance["lock_calls"]
    assert coverage.protect_lock(api, allowance) == 120 and api.ledger.limit["api_football"] == 1720    # not twice
    assert api.get("/odds", {"fixture": 1}) is None                  # background still cannot reach them
    api.priority = True
    assert api.get("/odds", {"fixture": 1}) == [] and len(api.made) == 1
    poor = Provider(tmp_path, 1561, 1600)
    assert coverage.protect_lock(poor, {"shared_headroom": 60}) == 21     # never beyond the shared account
    assert coverage.protect_lock(poor, {"base": 800}) == 0               # nor without a verified account status
    assert coverage.protect_lock(None, None) == 0


def test_official_events_are_fetched_when_only_the_reserve_is_left(tmp_path):
    made = {f: slate_leg(f, -5)[0] for f in ("1", "2", "3", "4")}
    for folder, pair in (("v52_sets", ("1", "2")), ("v52_world_sets", ("3", "4"))):
        Z._once(tmp_path / V.OUT_NAME / folder / "2026-12-19.json", {"fixtures": [made[f] for f in pair]})
    goal = {"time": {"elapsed": 76}, "team": {"id": 9}, "type": "Goal", "detail": "Penalty"}
    api = Provider(tmp_path, 1561, 1600, {"/fixtures/events": [goal]})
    report = {"errors": [], "odds_refreshed": 0}
    F.collect(tmp_path, NOW, {"big": {}, "world": {}}, {"params": {}, "half_life": 365}, api, None, report)
    assert [p["fixture"] for e, p in api.made if e == "/fixtures/events"] == [1, 2] and report["events"] == 2
    waiting = V._Attempts(S.base(tmp_path) / "requests_live" / "events", NOW)
    assert set(waiting.rows) == {"1", "2"}                           # refused requests leave no cooldown


def test_archive_and_grader_agree_on_every_stored_final():
    import exact_five_history
    archive, grader = exact_five_history.Results(ROOT), V._results(ROOT)
    differ = [k for k, row in grader.items() if k not in archive.conflicts
              and archive.get(k).get("verified_at_utc") != row.get("verified_at_utc")]
    assert len(grader) > 2000 and not differ


def test_the_first_confirmation_of_a_final_is_its_receipt(tmp_path):
    leg = slate_leg("1", -5)[0]
    early, late = NOW - timedelta(hours=2), NOW + timedelta(days=4)
    row = {**final(leg, "1-1", early)[("API-Football", "1")], "evidence_version": 2}
    W._write(tmp_path / V.OUT_NAME / "results" / "1.json", row)
    W._write(tmp_path / "prematch" / "verified_results.json", {"1": {**row, "verified_at_utc": late.isoformat()}})
    assert V._results(tmp_path)[("API-Football", "1")]["verified_at_utc"] == early.isoformat()
    changed = {**row, "verified_at_utc": late.isoformat(), "home_goals": 2}
    assert V._first_receipt(changed, row) is changed                  # another score keeps its own time
    fixed = {**row, "verified_at_utc": late.isoformat(), "corrected_at_utc": late.isoformat()}
    assert V._first_receipt(fixed, row) is fixed                      # a correction is never backdated
    assert V._first_receipt(row, {**row, "verified_at_utc": late.isoformat()}) is row


def test_late_match_events_add_a_revision_and_leave_the_first_report_alone(tmp_path, monkeypatch):
    day = "2026-12-18"
    rec = json.loads((ROOT / V.OUT_NAME / "v52_sets" / f"{day}.json").read_text())
    original = json.loads((ROOT / V.OUT_NAME / "v52_failures" / "big" / f"{day}.json").read_text())
    for folder, body in (("v52_sets", rec), ("v52_failures/big", original)):
        path = tmp_path / V.OUT_NAME / folder / f"{day}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(body))
    import v51_settle
    finals = V._results(ROOT)
    before, after = V.utc("2026-12-17T22:02:44+00:00"), V.utc("2026-12-18T00:20:00+00:00")
    rows, _ = v51_settle.grade_pair_dir(tmp_path, "v52_sets", after, finals)
    assert D.update(tmp_path, rows, finals, before) == [[day, 1, "first diagnosis"]]
    assert D.update(tmp_path, rows, finals, before) == []
    source = ROOT / V.OUT_NAME / "v51" / "evidence" / "1636458" / "events_20261218T001544Z.json"
    target = tmp_path / source.relative_to(ROOT)
    target.parent.mkdir(parents=True)
    target.write_text(source.read_text())
    assert D.update(tmp_path, rows, finals, after) == [[day, 2, "match events arrived"]]
    last = D.latest(tmp_path)[day]
    assert last["legs"][1]["events"]["penalties"] == 1 and last["events_outstanding"] == ["1636436"]
    assert last["joint_rank"] == 64 and [x["rank"] for x in last["legs"]] == [3, 10]
    assert last["fifth_minus_actual"] == round(last["fifth_line_probability"] - last["actual_probability"], 6)
    assert last["pair_choice"]["status"] == "no_frozen_slate"                 # never rebuilt afterwards
    assert json.loads((tmp_path / V.OUT_NAME / "v52_failures" / "big" / f"{day}.json").read_text()) == original
    shown = FA.reports(tmp_path, "big")[day]
    assert "match_events" in shown["reasons"] and shown["record_sha256"] == rec["record_sha256"]


def test_one_unreadable_day_does_not_hide_the_others(tmp_path, monkeypatch):
    legs = [slate_leg(f, 1)[0] for f in ("1", "2")]
    rows = []
    for day in ("2026-12-20", "2026-12-21"):
        rec = frozen(tmp_path, day, legs, lines(*FIVE))
        rows.append({"day": day, "status": "verified", "record_sha256": rec["record_sha256"], "actual_scores": ["0-0", "0-0"]})

    def diagnose(root, row, record, finals, cutoff):
        if row["day"] == "2026-12-20":
            raise KeyError("damaged")
        return {"actual": row["actual_scores"], "events_outstanding": []}
    monkeypatch.setattr(D, "diagnose", diagnose)
    assert D.update(tmp_path, rows, {}, NOW) == [["2026-12-21", 1, "first diagnosis"]]


@pytest.mark.parametrize("day, ranks, joint, chance", [
    ("2026-12-14", [8, 9], 110, .08730), ("2026-12-15", [11, 1], 55, .07664), ("2026-12-16", [1, 11], 82, .11408),
    ("2026-12-17", [12, 10], 228, .10606), ("2026-12-18", [3, 10], 64, .09047)])
def test_the_five_audited_losses(day, ranks, joint, chance):
    rec = json.loads((ROOT / V.OUT_NAME / "v52_sets" / f"{day}.json").read_text())
    finals = V._results(ROOT)
    actual = [f"{r['home_goals']}-{r['away_goals']}" for r in
              (finals[("API-Football", str(f["fixture_id"]))] for f in rec["fixtures"])]
    got = FA.analyse(rec, actual)
    assert [x["rank"] for x in got["legs"]] == ranks and got["combination"]["rank"] == joint and not got["hit"]
    assert abs(rec["five"]["estimated_coverage"] - chance) < 1e-5
    grids = [np.array(f["v52_grid"]) for f in rec["fixtures"]]
    _, found = Z.five_of(*[Z._leg_top(q) for q in grids])
    assert [(f"{a[0]}-{a[1]}", f"{b[0]}-{b[1]}") for _, a, b, _, _ in found] == \
        [(x["score1"], x["score2"]) for x in rec["five"]["lines"]]


def test_surprise_separates_ordinary_misses_from_model_errors():
    _, q = slate_leg("1", 1, 1.4)
    assert D.surprise(q, "2-2")["ordinary"] and not D.surprise(q, "0-6")["ordinary"]


# --------------------------------------------------------------- research

def test_reliability_fit_recovers_an_overconfident_grid():
    import v51_model as M
    rng = np.random.default_rng(1)
    games = []
    for i in range(1500):
        truth = M.dc_matrix(rng.uniform(.8, 2.2), rng.uniform(.6, 1.8))
        told = truth ** 1.4
        cell = rng.choice(121, p=truth.ravel() / truth.sum())
        games.append({"grids": {"V52 (production)": told / told.sum(), "Market, smoothed": told / told.sum()},
                      "actual": divmod(int(cell), 11)})
    fitted = R.fit_reliability(games)
    q = games[0]["grids"]["V52 (production)"]
    assert Z.retemper(q, q, fitted).max() < q.max()


def test_single_score_table_is_corrected_for_many_looks():
    _, q = slate_leg("1", 1, 1.4)
    games = [{"grids": {"V52 (production)": q}, "actual": (1, 0)} for _ in range(200)]
    table = R.score_calibration(games)
    assert table["1-0"]["off_after_correction"] and table["1-0"]["observed"] == 200


# --------------------------------------------------------------- website

def test_pick_details_name_the_engine_and_the_exact_shortfall():
    leg = {"home_team": "A", "away_team": "B", "bookmakers": ["x", "y"], "prices_observed_utc": NOW.isoformat(),
           "v51_evidence": {"lineups": {"found": False}, "evidence_quality": {"checks": {"a": 1, "b": 0}, "missing": ["b"]}}}
    waiting = [{"check": "validation_games", "actual": 44, "minimum": 50},
               {"check": "validation_gain_vs_v52", "actual": -.002124, "minimum": .001}]
    got = matchday_site._standing([leg, leg], NOW + timedelta(minutes=13), V, waiting=waiting)
    assert got["engine"] == "V52" and got["waiting_engine"] == "V52.5" and not got["checked_at_lock"]
    assert got["blockers"] == ["later games to test on: 44 of 50 needed",
                               "accuracy against the current engine: -0.0021, needs +0.0010"]
    assert got["matches"][0]["prices"] == {"books": 2, "newest": 13.0, "oldest": None}
    # A pick locked before list ages were frozen: never imply that every price was as fresh as the newest.
    stale = {"market": {"withdrawn_but_counted": [{"bookmaker": "x", "receipt_age_minutes": 1738.4}]}}
    old = matchday_site._standing([leg, leg], NOW + timedelta(minutes=13), V, record={"record_sha256": "a"},
                                  diagnosis={"pick_record_sha256": "a", "legs": [stale, stale]})
    assert old["matches"][0]["prices"] == {"books": 2, "newest": 13.0, "oldest": None, "stale": 1, "stale_age": 1738.4}
    leg = {**leg, "market_quality": {"books": [{}] * 5, "newest_receipt_age_minutes": 12.6, "oldest_receipt_age_minutes": 30.0}}
    assert matchday_site._prices(leg, NOW, V) == {"books": 5, "newest": 12.6, "oldest": 30.0}


def test_website_backend_and_ledger_agree_on_every_official_double(live_settings):
    status = json.loads((ROOT / V.OUT_NAME / "v52" / "status.json").read_text())
    checked = V.utc(status["cycle"]["checked_at_utc"])       # compare both at the backend's own instant
    payload = matchday_site.build(root=ROOT, now=checked)
    shown = {d["day"]: d for d in payload["doubles"] if d["day"] >= "2026-12-14" and d["locked"]}
    for rec in status["record"]["official_five"]:
        d = shown[rec["day"]]
        assert [[x[0], x[2]] for x in d["lines"][:5]] == [x[:2] for x in rec["lines"]]
        assert d["finals"] == rec["actual"] and d["won5"] == rec["hit"]
        assert d["standing"]["engine"] == rec["engine"]
    service = payload["service"]
    assert service["settled"] == sum(isinstance(d["won5"], bool) for d in shown.values()) and service["engine"] == "V52"


def test_protocol_is_registered_before_its_first_day():
    protocol = json.loads(Z.PROTOCOL.read_text())
    assert protocol["from_day"] == Z.FROM_DAY and protocol["review_day"] == Z.REVIEW_DAY
    assert V.utc(protocol["registered_at_utc"]) < P.day_start(Z.FROM_DAY)
    assert set(Z.PAIR_ARMS) < set(protocol["arms"])
    assert V.utc(protocol["amended_at_utc"]) < P.day_start(Z.FROM_DAY) and live.EVERY_LEAGUE_FROM_DAY == Z.FROM_DAY
    assert [x["made_before_any_test_day"] for x in protocol["amendments"]] == [True, True]


def test_nothing_in_the_shadow_step_can_write_an_official_record():
    source = Path(Z.__file__).read_text() + Path(D.__file__).read_text() + Path(R.__file__).read_text()
    for folder in ("v52_sets", "v52_world_sets", "v52_game_sets", "v52_outcomes"):
        for line in source.splitlines():
            assert not (folder in line and ("_once(" in line or "write" in line)), line
    assert live.VERSION == "v52-calibrated-ensemble-v1" and live.L.PRODUCTION_ARM == "E_v52_calibrated_joint"


def test_market_quality_is_frozen_with_the_leg():
    row = {"forecast": {"fixture_id": "1", "home_team": "A", "away_team": "B", "home_team_id": "1", "away_team_id": "2",
                        "kickoff_utc": KICK.isoformat(), "model_key": "market_only", "captured_at_utc": NOW.isoformat()},
           "probs": {(1, 0): .5, (0, 0): .5}, "market": {"bookmakers": ["A"], "newest_observed_utc": NOW.isoformat()}}
    assert "market_quality" not in V._leg(deepcopy(row))
    row["market"]["quality"] = {"books": []}
    assert V._leg(row)["market_quality"] == {"books": []}


def test_a_confirmed_starter_is_never_missing(tmp_path):
    """Provider lists keep players as "Inactive" who then start (62 of 519 matches to 22 Dec 2026)."""
    kick, seen = datetime(2026, 12, 22, 19, 45, tzinfo=timezone.utc), datetime(2026, 12, 22, 18, 50, tzinfo=timezone.utc)
    fixture = {"fixture_id": "5", "kickoff_utc": kick.isoformat(), "home_team_id": "1", "away_team_id": "2"}
    squad = [{"id": str(i), "name": f"P{i}", "pos": "Attacker" if i > 8 else "Defender", "minutes": 1000,
              "goals": 5 if i > 8 else 0, "assists": 0, "apps": 12} for i in range(1, 13)]
    S.save_part(tmp_path, "live", "5", "players", {"teams": {s: {"season": 2026, "players": squad} for s in ("home", "away")}}, seen)
    row = lambda i: {"id": str(i), "name": f"P{i}", "type": "Missing Fixture", "reason": "Inactive"}  # noqa: E731
    S.save_part(tmp_path, "live", "5", "injuries", {"teams": {"home": [row(9), row(12)], "away": []}, "rows": 2}, seen)
    before = S.evidence(tmp_path, fixture, seen + timedelta(minutes=1))["players"]["home"]
    assert {p["name"] for p in before["missing_players"]} == {"P9", "P12"}
    eleven = {"ids": [str(i) for i in range(1, 12)], "names": [f"P{i}" for i in range(1, 12)], "formation": "4-4-2"}
    S.save_part(tmp_path, "live", "5", "lineups", {"teams": {"home": eleven, "away": eleven}, "source": "api_football"}, seen)
    after = S.evidence(tmp_path, fixture, seen + timedelta(minutes=1))["players"]["home"]
    assert {p["name"] for p in after["missing_players"]} == {"P12"}
    assert after["attack_share_missing"] < before["attack_share_missing"]
