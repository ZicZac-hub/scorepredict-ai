"""What V70 accepts as evidence (``v70_validation``): both times of every price, the very same match, the newest answer alone, and the same prices at the seal."""
from datetime import timedelta
import itertools
import json

import numpy as np
import pytest

import v69_model as N
import v70_config as C
import v70_model as M
import v70_validation as V
import v70_worker as W
from v66_data import digest
from v67_world import answer, price_lists, put
from v70_world import DAY, MINE, at, finish, go, lists, locked, low_limit, odds, scores_of, world  # noqa: F401  low_limit works by being here

NIGHT = C.midnight(DAY)
SECOND, MINUTE, HOUR = timedelta(seconds=1), timedelta(minutes=1), timedelta(hours=1)
S20 = 20*SECOND
LOW = (.9, .8)


def save(root, row, received, *, updated=None, rates=LOW, name=None, books=(MINE,), change=None, place="v47_pro_five/odds", seal=True):
    """One stored answer. ``change``: a function that alters it before it gets its checksum, or after it with ``seal`` False."""
    rec = answer(row, price_lists(rates, books=books), received, updated=updated or received - 30*MINUTE)
    if change:
        change(rec)
    if seal:
        rec["record_sha256"] = digest({k: v for k, v in rec.items() if k != "record_sha256"})
    put(root/place/row["fixture_id"]/(name or f"{received.strftime('%Y%m%dT%H%M%SZ')}_late.json"), rec)
    return rec


def two(root, **kw):
    """A day with two matches and no price yet."""
    return world(root, count=2, priced=lambda rows: [], **kw)


def quotes(rec, **new):
    for q in rec["correct_score_market_quotes"]:
        q.update(new)


def look(root, moment=NIGHT):
    return W.look(root, DAY, moment, C.settings(root))


def seen(root, row, moment=NIGHT, books=()):
    f = {"id": int(row["fixture_id"]), "ko": C.utc(row["kickoff_utc"]).timestamp(), "h": int(row["home_team_id"]), "a": int(row["away_team_id"]), "l": row["league_id"], "season": row["season"]}
    return V.evidence(root, f, moment, books)


def read(root, name):
    return json.loads((root/"v70"/name).read_text())


# ------------------------------------------------------------------ the seven cases of the audit of 2 January 2027

@pytest.mark.parametrize("case", ["valid", "old_all", "old_exact_only", "suspended", "wrong_kickoff", "main_price_change", "exact_price_change"])
def test_the_audits_seven_cases(tmp_path, case, monkeypatch):
    monkeypatch.setattr(C, "LEAST_CHANCE", .10)
    rows, old = two(tmp_path), (NIGHT - 18*HOUR).isoformat()

    def first(rec):
        if case == "suspended":
            quotes(rec, suspended=True)
        if case in ("old_all", "old_exact_only"):
            quotes(rec, updated_at_utc=old)
        if case == "old_all":
            for market in rec["other_markets"][MINE].values():
                market["update_utc"] = old
        if case == "wrong_kickoff":
            for q in rec["correct_score_market_quotes"]:
                q["kickoff_utc"] = (C.utc(q["kickoff_utc"]) + 15*MINUTE).isoformat()

    def second(rec):
        if case == "exact_price_change":
            for q in rec["correct_score_market_quotes"]:
                q["decimal_odds"] = round(q["decimal_odds"]*1.1, 2)
    for r in rows:
        save(tmp_path, r, NIGHT - MINUTE, updated=NIGHT - HOUR, change=first)
    found, s = look(tmp_path), C.settings(tmp_path)
    assert (found["state"] == "card") == (case in ("valid", "main_price_change", "exact_price_change"))
    if case in ("main_price_change", "exact_price_change"):
        assert found["card"]["coverage"] == pytest.approx(.1940, abs=1e-4)
        for r in rows:
            save(tmp_path, r, NIGHT + 10*SECOND, updated=NIGHT + 5*SECOND, rates=(2., 1.8) if case == "main_price_change" else LOW, change=second)
    if found["state"] == "card":
        done, why = W.seal_card(tmp_path, DAY, found, s, at(NIGHT + S20), "midnight")
        assert done == (case == "valid") and (done or "moved after the look" in why)
    assert C.path_of(tmp_path, "decisions", DAY).exists() == (case == "valid")
    go(tmp_path, NIGHT + S20)                                               # and a whole pass does the same
    assert W.saved(tmp_path, DAY)[0] == ("card" if case in ("valid",) else None)
    if case == "valid":
        rec = read(tmp_path, f"decisions/{DAY}.json")
        assert W.faults(rec) == [] and W.check(tmp_path, NIGHT + HOUR) == [] and rec["validation"]["version"] == V.VERSION and rec["validation"]["files"] == V.manifest()


# ------------------------------------------------------------------ the two times

def test_both_sides_of_the_twelve_hours(tmp_path):
    rows = two(tmp_path)
    for n, (age, good) in enumerate(((12*HOUR, True), (12*HOUR + SECOND, False))):
        root = tmp_path/str(n)
        for r in world(root, count=2, priced=lambda rows: []):
            save(root, r, NIGHT - HOUR, updated=NIGHT - age)
        assert (look(root)["state"] == "card") == good
    assert rows


def test_an_age_that_runs_out_between_the_look_and_the_seal(tmp_path):
    for r in two(tmp_path):
        save(tmp_path, r, NIGHT - HOUR, updated=NIGHT - 12*HOUR + 10*SECOND)
    s, found = C.settings(tmp_path), look(tmp_path)
    assert found["state"] == "card"
    assert W.seal_card(tmp_path, DAY, found, s, at(NIGHT + 11*SECOND), "midnight")[0] is False and not W.closed(tmp_path, DAY)
    assert W.seal_card(tmp_path, DAY, found, s, at(NIGHT + 9*SECOND), "midnight") == (True, None)


@pytest.mark.parametrize("value", ["2027-01-08T12:00:00", "", None, 1799000000, "yesterday", (NIGHT + HOUR).isoformat(), (NIGHT - 30*MINUTE).isoformat()])
def test_a_time_that_is_missing_unclear_or_impossible(tmp_path, value):
    """Without an offset it is ambiguous. Later than the receipt it is impossible."""
    row = two(tmp_path)[0]
    save(tmp_path, row, NIGHT - HOUR, change=lambda rec: quotes(rec, updated_at_utc=value))
    got = seen(tmp_path, row)
    assert got["state"] == "ok" and got["lists"] == {} and got["offers"][MINE]["refused"]

    def main(rec):
        rec["other_markets"][MINE]["over_under"]["update_utc"] = value
    save(tmp_path, row, NIGHT - HOUR, change=main)
    got = seen(tmp_path, row)
    assert got["state"] == "failed" and got["main"] is None and got["lists"]


def test_a_price_without_the_bookmakers_own_time_does_not_count(tmp_path):
    row = two(tmp_path)[0]
    save(tmp_path, row, NIGHT - HOUR, change=lambda rec: quotes(rec, timestamp_basis="api_response_fetched_at"))
    assert seen(tmp_path, row)["lists"] == {}


def test_what_was_received_after_the_look_is_not_seen(tmp_path):
    row = two(tmp_path)[0]
    save(tmp_path, row, NIGHT - HOUR)
    save(tmp_path, row, NIGHT + SECOND, rates=(2., 2.))
    assert seen(tmp_path, row)["main"]["received"] == (NIGHT - HOUR).isoformat() and seen(tmp_path, row, NIGHT + SECOND)["main"]["received"] == (NIGHT + SECOND).isoformat()


# ------------------------------------------------------------------ the newest answer alone

def spoil(kind):
    def change(rec):
        if kind == "suspended":
            quotes(rec, suspended=True)
            for x in rec["other_markets"][MINE].values():
                x["suspended"] = True
        elif kind == "withdrawn":
            rec["correct_score_market_quotes"], rec["other_markets"] = [q for q in rec["correct_score_market_quotes"] if q["bookmaker"] != MINE], {"Bravo": rec["other_markets"]["Bravo"]}
        elif kind == "status":
            rec["market_status"] = {MINE: {"correct_score": {"suspended": True}, "1x2": {"suspended": True}}}
        elif kind == "another match":
            rec["fixture_id"] = "999"
        elif kind == "stale":
            quotes(rec, updated_at_utc=(NIGHT - 20*HOUR).isoformat())
            for x in rec["other_markets"][MINE].values():
                x["update_utc"] = (NIGHT - 20*HOUR).isoformat()
        elif kind == "price":
            quotes(rec, decimal_odds=-3.)
    return change


@pytest.mark.parametrize("kind", ["suspended", "withdrawn", "status", "another match", "stale", "price", "changed", "unreadable"])
def test_a_bad_newer_answer_never_brings_an_older_one_back(tmp_path, kind):
    row = two(tmp_path)[0]
    save(tmp_path, row, NIGHT - 3*HOUR, books=(MINE, "Bravo"))
    assert seen(tmp_path, row, books=[MINE])["lists"]
    if kind == "unreadable":
        (tmp_path/"v47_pro_five/odds"/row["fixture_id"]/f"{(NIGHT - HOUR).strftime('%Y%m%dT%H%M%SZ')}_late.json").write_text("{")
    elif kind == "changed":
        save(tmp_path, row, NIGHT - HOUR, books=(MINE, "Bravo"), change=lambda rec: quotes(rec, decimal_odds=9.), seal=False)
    else:
        save(tmp_path, row, NIGHT - HOUR, books=(MINE, "Bravo"), change=spoil(kind))
    got = seen(tmp_path, row, books=[MINE, "Bravo"])
    assert MINE not in got["lists"]
    assert got["state"] == {"withdrawn": "missing", "price": "ok"}.get(kind, "failed")


def test_a_partial_newer_list_is_not_filled_up(tmp_path):
    rows = two(tmp_path)
    for r in rows:
        save(tmp_path, r, NIGHT - 3*HOUR)
        save(tmp_path, r, NIGHT - HOUR, change=lambda rec: rec.update(correct_score_market_quotes=[q for q in rec["correct_score_market_quotes"] if q["score"] != [0, 0]]))
    got = look(tmp_path)
    assert got["state"] == "no card" and "no pair of two matches" in got["why"][-1] and (0, 0) not in seen(tmp_path, rows[0])["lists"][MINE][1]


def test_two_answers_of_one_moment_that_disagree(tmp_path):
    row = two(tmp_path)[0]
    save(tmp_path, row, NIGHT - HOUR)
    save(tmp_path, row, NIGHT - HOUR, place="v67/bookmakers/odds")          # the same answer twice is one
    assert seen(tmp_path, row)["state"] == "ok"
    save(tmp_path, row, NIGHT - HOUR, place="v68/bookmakers/odds", rates=(2., 1.))
    got = seen(tmp_path, row)
    assert got["state"] == "failed" and "disagree" in got["why"] and got["lists"] == {}


def test_one_score_with_two_prices_is_left_out(tmp_path):
    row = two(tmp_path)[0]
    save(tmp_path, row, NIGHT - HOUR, change=lambda rec: rec["correct_score_market_quotes"].append({**rec["correct_score_market_quotes"][0], "decimal_odds": 77.}))
    got = seen(tmp_path, row)
    assert (0, 0) not in got["lists"][MINE][1] and (1, 0) in got["lists"][MINE][1] and got["offers"][MINE]["refused"] == {"two prices for one score": 1}


def test_an_answer_for_other_bookmakers_says_nothing_about_this_one(tmp_path):
    row = two(tmp_path)[0]
    save(tmp_path, row, NIGHT - 2*HOUR)
    save(tmp_path, row, NIGHT - HOUR, books=("Bravo",), change=lambda rec: rec.update(query={"fixture": 1, "bookmaker": 3}))
    assert seen(tmp_path, row)["main"]["received"] == (NIGHT - 2*HOUR).isoformat()


def test_a_newer_list_in_the_older_archives_can_stop_a_price_and_never_give_one(tmp_path):
    row = two(tmp_path)[0]
    rec = save(tmp_path, row, NIGHT - 2*HOUR)
    mine = [{**q, "observed_at_utc": (NIGHT - HOUR).isoformat()} for q in rec["correct_score_market_quotes"]]
    place = tmp_path/"v24_market_catalog/fixtures"/row["fixture_id"]/"a.json"
    put(place, {"correct_score_market_quotes": mine})
    assert len(seen(tmp_path, row)["lists"][MINE][1]) == 49
    mine[0] = {**mine[0], "decimal_odds": 99.}
    put(place, {"correct_score_market_quotes": mine})
    assert len(seen(tmp_path, row)["lists"][MINE][1]) == 48
    for p in (tmp_path/"v47_pro_five/odds"/row["fixture_id"]).glob("*.json"):
        p.unlink()
    assert seen(tmp_path, row)["lists"] == {}


def test_one_answer_in_an_unknown_form_costs_its_own_match_only(tmp_path):
    rows = world(tmp_path, count=3)
    save(tmp_path, rows[0], NIGHT - HOUR, change=lambda rec: rec.update(correct_score_market_quotes={"a": 1}, other_markets=[1]))
    got = look(tmp_path)
    assert got["state"] == "card" and got["counts"]["refused"] == 1 and {f["fixture_id"] for f in got["card"]["fixtures"]} == {"101", "102"}


# ------------------------------------------------------------------ the very same match

@pytest.mark.parametrize("said, good", [({}, True), ({"home_team_id": "1", "away_team_id": "2", "league_id": 1, "season": 2026}, True), ({"home_team_id": "2", "away_team_id": "1"}, False), ({"provider_league_id": 7}, False), ({"provider_season": 2025}, False),
                                        ({"provider_kickoff_utc": (NIGHT + 7*HOUR).isoformat()}, False)])
def test_teams_league_season_and_kickoff_where_the_answer_names_them(tmp_path, said, good):
    row = two(tmp_path)[0]
    save(tmp_path, row, NIGHT - HOUR, change=lambda rec: rec.update(match_identity=said) if said else None)
    got = seen(tmp_path, row)
    assert (got["state"] == "ok") == good and bool(got["lists"]) == good


def test_teams_that_changed_sides_stop_the_seal(tmp_path):
    rows = two(tmp_path)
    for r in rows:
        save(tmp_path, r, NIGHT - HOUR)
    found = look(tmp_path)
    lists(tmp_path, DAY, [{**rows[0], "home_team_id": rows[0]["away_team_id"], "away_team_id": rows[0]["home_team_id"]}, rows[1]], NIGHT + SECOND)
    done, why = W.seal_card(tmp_path, DAY, found, C.settings(tmp_path), at(NIGHT + S20), "midnight")
    assert not done and "other teams" in why


@pytest.mark.parametrize("new", [{"market": "correct_score_1st_half"}, {"fixture_id": "5"}, {"provider": "another"}, {"closed": True}, {"active": False}, {"in_play": True}, {"decimal_odds": 1.0}, {"decimal_odds": "7.5"}, {"decimal_odds": True}, {"decimal_odds": None}, {"score": [1]}, {"score": ["0", "0"]}])
def test_only_an_open_90_minute_price_of_this_match(tmp_path, new):
    row = two(tmp_path)[0]
    save(tmp_path, row, NIGHT - HOUR, change=lambda rec: quotes(rec, **new))
    assert seen(tmp_path, row)["lists"] == {}


# ------------------------------------------------------------------ the football forecast

def test_football_stands_in_for_missing_prices_and_never_for_bad_ones(tmp_path):
    for name, change, source in (("missing", lambda rec: rec.update(other_markets={}), 2), ("one market", lambda rec: rec["other_markets"][MINE].pop("over_under"), 2), ("suspended", lambda rec: rec["other_markets"][MINE]["1x2"].update(suspended=True), 0),
                                 ("old", lambda rec: rec["other_markets"][MINE]["1x2"].update(update_utc=(NIGHT - 13*HOUR).isoformat()), 0)):
        root = tmp_path/name
        for r in world(root, count=2, priced=lambda rows: []):
            save(root, r, NIGHT - HOUR, change=change)
        got = look(root)
        assert got["counts"]["from_football"] == source and got["counts"]["refused"] == 2 - source and (got["card"] is not None) == bool(source), name
        assert source or "failed a check" in got["why"][-1]


def test_football_does_not_make_a_suspended_exact_score_usable(tmp_path):
    for r in two(tmp_path):
        save(tmp_path, r, NIGHT - HOUR, change=lambda rec: (rec.update(other_markets={}), quotes(rec, suspended=True)))
    got = look(tmp_path)
    assert got["counts"]["from_football"] == 2 and got["card"] is None


# ------------------------------------------------------------------ the seal

def test_a_moved_price_drops_the_card_and_the_whole_day_is_ranked_again(tmp_path):
    rows = world(tmp_path, count=4, priced=lambda rows: [])
    for r in rows:
        save(tmp_path, r, NIGHT - HOUR, rates=LOW if r in rows[:2] else (1.2, .9))
    for r in rows[:2]:
        save(tmp_path, r, NIGHT + 10*SECOND, updated=NIGHT + 5*SECOND, rates=(2.2, 1.9))
    go(tmp_path, NIGHT + S20)
    p = read(tmp_path, f"previews/{DAY}.json")
    first = p["looks"][-1]
    assert not W.closed(tmp_path, DAY) and p["card"] is None and [f["fixture_id"] for f in p["dropped"]["fixtures"]] == ["100", "101"] and first["state"] == "failed" and first["pair"] == ["100", "101"]
    assert [m["fixture_id"] for m in first["moved"]] == ["100", "101"] and first["moved"][0]["before"]["main"]["prices"] != first["moved"][0]["now"]["main"]["prices"]
    assert first["moved"][0]["before"]["answers"][0]["sha256"] != first["moved"][0]["now"]["answer"]["sha256"] and first["moved"][0]["now"]["exact"]
    go(tmp_path, NIGHT + 5*MINUTE)                                          # the moment of the look is fixed for ten minutes: nothing yet
    assert not W.closed(tmp_path, DAY)
    go(tmp_path, NIGHT + 11*MINUTE)
    rec = read(tmp_path, f"decisions/{DAY}.json")
    assert [f["fixture_id"] for f in rec["fixtures"]] == ["102", "103"] and rec["route"] == "retry" and C.utc(rec["cutoff"]) == NIGHT + 11*MINUTE and W.faults(rec) == []


def test_a_newer_answer_with_the_same_prices_is_no_change(tmp_path):
    for r in two(tmp_path):
        save(tmp_path, r, NIGHT - HOUR)
        save(tmp_path, r, NIGHT + 10*SECOND)
    go(tmp_path, NIGHT + S20)
    rec = read(tmp_path, f"decisions/{DAY}.json")
    assert rec["odds_received"] == [(NIGHT - HOUR).isoformat()]*2 and W.faults(rec) == []


def test_prices_that_appear_after_a_football_forecast_stop_it(tmp_path):
    rows = two(tmp_path)
    for r in rows:
        save(tmp_path, r, NIGHT - HOUR, change=lambda rec: rec.update(other_markets={}))
    found = look(tmp_path)
    save(tmp_path, rows[0], NIGHT + SECOND)
    done, why = W.seal_card(tmp_path, DAY, found, C.settings(tmp_path), at(NIGHT + S20), "midnight")
    assert found["card"]["sources"][0]["source"] == "football" and not done and "was made without them" in why


def test_a_midnight_match_whose_price_moves_at_11_pm_is_lost_and_said_so(tmp_path):
    eleven = C.early(DAY)
    rows = world(tmp_path, count=2, hours=0, priced=lambda rows: [])
    for r in rows:
        save(tmp_path, r, eleven - HOUR)
        save(tmp_path, r, eleven + 10*SECOND, updated=eleven + SECOND, rates=(1., .8))
    for moment in (S20, 11*MINUTE, 21*MINUTE, HOUR + S20, 5*HOUR + S20):
        go(tmp_path, eleven + moment)
    rec = read(tmp_path, f"skips/{DAY}.json")
    assert W.skip_faults(rec) == [] and "moved after the look" in json.dumps(rec["looks"][0]) and rec["looks"][1]["state"] == "no card" and rec["validation"]["version"] == V.VERSION


def test_main_is_fetched_again_right_before_the_seal(tmp_path, monkeypatch):
    rows = two(tmp_path)
    for r in rows:
        save(tmp_path, r, NIGHT - HOUR)
    monkeypatch.setattr(W, "AGAIN", lambda: save(tmp_path, rows[0], NIGHT + 10*SECOND, updated=NIGHT + SECOND, rates=(2., 2.)))
    go(tmp_path, NIGHT + S20)
    assert not W.closed(tmp_path, DAY) and "moved after the look" in read(tmp_path, f"previews/{DAY}.json")["why"][0]

    def dead():
        raise RuntimeError("no connection")
    monkeypatch.setattr(W, "AGAIN", dead)
    go(tmp_path, NIGHT + 11*MINUTE)
    assert read(tmp_path, f"decisions/{DAY}.json")["prices_fetched_again"] is False


def test_both_sides_of_the_ten_percent(tmp_path, monkeypatch):
    for r in two(tmp_path):
        save(tmp_path, r, NIGHT - HOUR)
    chance = look(tmp_path)["card"]["coverage"]
    monkeypatch.setattr(C, "LEAST_CHANCE", chance)
    assert look(tmp_path)["state"] == "card"
    monkeypatch.setattr(C, "LEAST_CHANCE", float(np.nextafter(chance, 1)))
    assert look(tmp_path)["state"] == "no card"


def test_two_bookmakers_are_never_put_together(tmp_path):
    rows = two(tmp_path)
    C.write(tmp_path, tmp_path/"v70/settings.json", C.make_settings([MINE, "Bravo"], DAY, NIGHT - 30*HOUR, leagues=C.settings(tmp_path)["leagues"]))
    for r, gone in zip(rows, (MINE, "Bravo")):
        save(tmp_path, r, NIGHT - HOUR, books=(MINE, "Bravo"), change=lambda rec: rec.update(correct_score_market_quotes=[q for q in rec["correct_score_market_quotes"] if q["bookmaker"] != gone]))
    assert look(tmp_path)["state"] == "no card"


# ------------------------------------------------------------------ the five lines

def test_the_five_lines_are_the_best_of_all_10000(tmp_path):
    rng = np.random.default_rng(3)
    for _ in range(25):
        q = [M.tables([{"1x2": dict(zip(M.RESULT, 1/(1.05*p))), "over_under": dict(zip(M.GOALS, 1/(1.05*g)))}], M.shape())[0][0] for p, g in ((rng.dirichlet((6, 4, 5)), rng.dirichlet((9, 9))) for _ in range(2))]
        assert all(np.isfinite(g).all() and (g >= 0).all() and abs(g.sum() - 1) < 1e-9 and g.shape == (11, 11) for g in q)
        every = sorted(((q[0][a, b]*q[1][c, d], (a, b), (c, d)) for a, b, c, d in itertools.product(range(10), repeat=4)), key=lambda x: -x[0])
        got = N.five_lines(*q)
        assert len(every) == 10000 and [(s, t) for s, t, _ in got] == [(s, t) for _, s, t in every[:5]] and np.allclose([c for *_, c in got], [c for c, *_ in every[:5]], rtol=1e-13)
        assert N.ranked_pairs(np.stack(q), [1, 3], [2, 4])[2][0] == pytest.approx(sum(c for c, *_ in every[:5]))


def test_equal_chances_always_give_the_same_pair(tmp_path):
    """Four matches with the same prices: the order in which the files are found must not matter."""
    got = []
    for n, turn in enumerate((1, -1)):
        root = tmp_path/str(n)
        rows = world(root, count=4, priced=lambda rows: [])
        lists(root, DAY, rows[::turn], NIGHT - 2*HOUR)
        for r in rows[::turn]:
            save(root, r, NIGHT - HOUR)
        got.append([f["fixture_id"] for f in look(root)["card"]["fixtures"]])
    assert got[0] == got[1] == ["100", "101"]


# ------------------------------------------------------------------ older records, and since when

def test_a_card_from_before_survives_byte_for_byte_and_keeps_its_own_rules(tmp_path):
    rows, rec = locked(tmp_path)
    for name in ("validation.json", f"results/{DAY}.json"):                 # as the first version left it
        (tmp_path/"v70"/name).unlink()
    old = C.seal({k: v for k, v in rec.items() if k not in ("validation", "risk", "team_news", "prices_fetched_again")})
    path = C.path_of(tmp_path, "decisions", DAY)
    path.write_bytes(C.encode(old) + b"\n")
    before = path.read_bytes()
    finish(tmp_path, DAY, rows, scores_of(old, old["lines"][1]), NIGHT + 12*HOUR)
    for moment in (HOUR, 13*HOUR):
        go(tmp_path, NIGHT + moment)
    assert path.read_bytes() == before and W.saved(tmp_path, DAY) == ("card", old) and read(tmp_path, f"results/{DAY}.json")["card"]["state"] == "won" and W.check(tmp_path, NIGHT + 14*HOUR) == []
    assert V.since(tmp_path) == NIGHT + HOUR


def test_a_new_card_without_its_evidence_is_no_genuine_one(tmp_path):
    _, rec = locked(tmp_path)
    path = C.path_of(tmp_path, "decisions", DAY)
    path.write_bytes(C.encode(C.seal({k: v for k, v in rec.items() if k != "validation"})) + b"\n")
    assert W.saved(tmp_path, DAY) == ("damaged", None) and any(V.VERSION in x for x in W.check(tmp_path, NIGHT + HOUR))


@pytest.mark.parametrize("harm, word", [(lambda e: e["exact"][next(iter(e["exact"]))].update(updated=(NIGHT - 13*HOUR).isoformat()), "too old"), (lambda e: e["exact"][next(iter(e["exact"]))].update(odds=99.), "not the ones of its evidence"),
                                        (lambda e: e["main"].update(updated=(NIGHT - 2*HOUR).isoformat()), "do not fit together"), (lambda e: e.update(fixture_id="1"), "other matches"), (lambda e: e["exact"].popitem(), "evidence of its own lines")])
def test_the_check_reads_the_evidence_of_a_card(tmp_path, harm, word):
    _, rec = locked(tmp_path)
    harm(rec["validation"]["evidence"][0])
    assert any(word in x for x in W.faults(C.seal(rec)))


def test_the_rules_come_into_force_once(tmp_path):
    world(tmp_path)
    go(tmp_path, C.opens(DAY) - HOUR)
    path = tmp_path/"v70/validation.json"
    before = path.read_bytes()
    go(tmp_path, C.opens(DAY) + S20)
    assert path.read_bytes() == before and json.loads(before)["effective_from"] == (C.opens(DAY) - HOUR).isoformat()
    path.write_text(json.dumps({**json.loads(before), "effective_from": NIGHT.isoformat()}))
    with pytest.raises(ValueError):
        go(tmp_path, C.opens(DAY) + HOUR)
    assert any("validation.json" in x for x in W.check(tmp_path, NIGHT))


def test_a_preview_of_older_code_is_made_again_once(tmp_path, monkeypatch):
    world(tmp_path)
    monkeypatch.setattr(W, "CODE", "older")
    go(tmp_path, C.opens(DAY) + S20)
    monkeypatch.setattr(W, "CODE", "newer")
    for n in (5, 6, 7):
        go(tmp_path, C.opens(DAY) + n*MINUTE)
    p = read(tmp_path, f"previews/{DAY}.json")
    assert [x["code"] for x in p["looks"]] == ["older", "newer"] and p["code"] == "newer" and not W.closed(tmp_path, DAY)


def test_results_that_came_late_are_named_as_reconstructed(tmp_path):
    world(tmp_path)
    got = V.received_late(tmp_path, NIGHT)
    assert got["reconstructed"] and got["results"] > got["reconstructed"] and C.utc(got["newest_receipt"]) <= NIGHT and look(tmp_path)["history"] == got
