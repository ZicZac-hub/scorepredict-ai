"""One price check for the page, the agents and the lock (23 Dec 2026). Offline, synthetic quotes only."""
from datetime import datetime, timedelta

import pytest

import v47_pro_five as V
import v50_big_games as v50
import v53_market as market
import v56_double as base
import v59_owner_pair as O
import v61_owner_lock as L
import v62_official as official
import v62_prices as P
from correct_score_market import parse_correct_score_quotes
from test_zz_agent_v57 import PROBS

MIN, SEC = timedelta(minutes=1), timedelta(seconds=1)
DAY = "2026-12-26"
NOW = O.midnight(DAY)
KO = NOW + timedelta(hours=7)
HOME = {k: p for k, p in zip(PROBS, sorted(PROBS.values(), reverse=True))}
AWAY = {(a, h): p for (h, a), p in HOME.items()}


def book(name, provider=120, receipt=5, probs=PROBS, margin=.9, now=NOW, **extra):
    """One bookmaker's full list, ``provider`` and ``receipt`` minutes old (or timedeltas)."""
    updated, seen = (now - (x if isinstance(x, timedelta) else x*MIN) for x in (provider, receipt))
    return [{"market": "correct_score_90min", "fixture_id": "5", "kickoff_utc": KO.isoformat(), "bookmaker": name, "score": list(s),
             "updated_at_utc": updated.isoformat(), "observed_at_utc": seen.isoformat(), "decimal_odds": margin/p, **extra}
            for s, p in probs.items()]


def books(n=3, **kw):
    return [q for i in range(n) for q in book(f"book {i}", **kw)]


def check(quotes, now=NOW):
    return P.evaluate(quotes, cutoff=now, kickoff=KO, fixture_id="5")


def reasons(ev):
    return {r["key"]: (r["state"], r["reason"]) for r in ev["lists"]}


@pytest.mark.parametrize("receipt, state", [(89, P.READY), (90, P.READY), (91, P.RECEIPT_EXPIRED),
                                            (90*MIN + SEC, P.RECEIPT_EXPIRED), (90*MIN - SEC, P.READY)])
def test_receipt_age_limit(receipt, state):
    ev = check(books(receipt=receipt))
    assert ev["state"] == state and ev["ok"] == (state == P.READY) and ev["accepted"] == (3 if ev["ok"] else 0)
    assert (P.consensus(ev) is not None) == ev["ok"]


@pytest.mark.parametrize("provider, state", [(269, P.READY), (270, P.AGEING), (359, P.AGEING), (360, P.AGEING), (361, P.PROVIDER_EXPIRED),
                                             (360*MIN + SEC, P.PROVIDER_EXPIRED), (360*MIN - SEC, P.AGEING)])
def test_provider_age_limit_and_warning(provider, state):
    ev = check(books(provider=provider, receipt=1))
    assert ev["state"] == state and ev["ok"] == (state in P.USABLE)


def test_the_third_latest_expiry_ends_the_match():
    quotes = [q for name, p, r in zip("abcd", (120, 100, 101, 101), (88, 89, 90, 91)) for q in book(name, p, r)]
    ev = check(quotes)
    assert ev["accepted"] == 3 and ev["stored"] == 4 and ev["ok"] and ev["expires"] == NOW
    assert reasons(ev)["d"] == (P.RECEIPT_EXPIRED, "receipt_expired")
    later = check(quotes, NOW + SEC)
    assert later["accepted"] == 2 and not later["ok"] and later["state"] == P.RECEIPT_EXPIRED and later["expires"] is None
    # min(update + 360, received + 90), one per list, and the provider's limit can come first.
    by = {r["key"]: r["expires"] for r in check(book("x", 300, 5) + book("y", 20, 5))["lists"]}
    assert by == {"x": NOW + 60*MIN, "y": NOW + 85*MIN}


def test_a_refused_bookmaker_changes_nothing_at_all(tmp_path, monkeypatch):
    """Three accepted lists, then the same three plus one updated 400 minutes ago, with any prices."""
    three = book("a", probs=HOME) + book("b", probs=PROBS, margin=.93) + book("c", probs=PROBS, margin=.85)
    results = []
    for extra in ([], book("old", 400, 5, AWAY), book("old", 400, 5, PROBS, margin=.7), book("late", 100, 91, AWAY)):
        monkeypatch.setattr(V, "load_quotes", lambda *_: three + extra)
        fc = {"fixture_id": "5", "kickoff_utc": KO.isoformat(), "home_team": "A", "away_team": "B", "home_team_id": "1",
              "away_team_id": "2", "competition": "x", "league_id": 41, "model_key": "market_only"}
        ev = P.for_fixture(tmp_path, fc, NOW)
        row = V.candidate(tmp_path, fc, NOW, market=P.consensus(ev))
        grid = base.model.to_matrix(v50.smoothed(row))
        top = base.slate._leg_top(grid/grid.sum())
        results.append((set(ev["books"]), P.digest(ev), row["probs"], grid.tolist(), base.slate.five_of(top, top)))
    assert all(r == results[0] for r in results)
    # The stored-quotes reader did let that fourth list in: this is the fault being repaired.
    old, new = (market.distribution(q, cutoff=NOW, kickoff=KO)["probs"] for q in (three, three + book("old", 400, 5, AWAY)))
    assert max(abs(old[k] - new.get(k, 0)) for k in old) > .001


def test_one_refreshed_score_does_not_revive_a_stale_list():
    stale = book("c", 400, 5)
    stale[0]["updated_at_utc"] = (NOW - 10*MIN).isoformat()
    ev = check(books(2) + stale)
    assert not ev["ok"] and reasons(ev)["c"][0] == P.PROVIDER_EXPIRED
    assert market.snapshots(stale, cutoff=NOW, kickoff=KO)["books"]["c"]["provider_update"] == NOW - 10*MIN   # archive reader: unchanged


def test_two_captures_are_never_joined_into_one_list():
    part = book("c")
    early, late = [dict(q, observed_at_utc=(NOW - 20*MIN).isoformat()) for q in part[:8]], part[8:]
    ev = check(books(2) + early + late)
    assert ev["accepted"] == 2 and reasons(ev)["c"] == (P.INVALID, "incomplete_list") and not ev["ok"]


def test_a_withdrawn_book_is_out_before_its_age_is_looked_at():
    ev = check(books(2, receipt=5) + book("d", receipt=5) + book("gone", 60, 40))
    assert ev["ok"] and "gone" not in ev["books"] and reasons(ev)["gone"] == (P.WITHDRAWN, "withdrawn")
    short = check(books(2, receipt=200, provider=300) + book("x", 300, 200) + book("y", 300, 260))
    assert reasons(short)["y"][0] == P.WITHDRAWN and not short["ok"]


@pytest.mark.parametrize("change, reason", [
    ({"decimal_odds": float("nan")}, "invalid_price"), ({"decimal_odds": -3}, "invalid_price"), ({"decimal_odds": 1}, "invalid_price"),
    ({"decimal_odds": True}, "invalid_price"), ({"decimal_odds": "x"}, "malformed"), ({"score": [-1, 0]}, "malformed"),
    ({"updated_at_utc": (NOW - MIN).isoformat()}, "updated_after_receipt"), ({"updated_at_utc": "yesterday"}, "malformed"),
    ({"kickoff_utc": (KO + timedelta(days=1)).isoformat()}, "other_kickoff")])
def test_one_impossible_quote_refuses_the_whole_list(change, reason):
    bad = book("c")
    bad[3].update(change)
    ev = check(books(2) + bad)
    assert not ev["ok"] and reasons(ev)["c"] == (P.INVALID, reason) and ev["state"] == P.INVALID


def test_contradictory_suspended_and_too_small_lists():
    twice = book("c") + [dict(q, decimal_odds=q["decimal_odds"] + 1) for q in book("c")[:1]]
    assert reasons(check(books(2) + twice))["c"] == (P.INVALID, "contradictory_prices")
    assert reasons(check(books(2) + book("c", margin=1.3)))["c"] == (P.INVALID, "no_margin")
    ev = check(books(2) + book("c", suspended=True))
    assert ev["state"] == P.SUSPENDED and reasons(ev)["c"] == (P.SUSPENDED, "suspended")
    assert check([])["state"] == P.MISSING and check(books(2))["state"] == P.INSUFFICIENT
    raw = [{"fixture": {"id": 5}, "bookmakers": [{"name": "b", "bets": [{"name": "Correct Score", "values": [
        {"value": "1:0", "odd": "6"}, {"value": "2:0", "odd": "7", "suspended": True}]}]}]}]
    got = parse_correct_score_quotes(raw, {"id": "5", "provider": "API-Football", "utcDate": KO.isoformat()}, observed_at=NOW,
                                     verified_provider_fetched_at=NOW)["quotes"]
    assert [bool(q.get("suspended")) for q in got] == [False, True]


def test_names_are_real_and_counted_once():
    same = book("Bet 365") + book(" bet  365 ") + book("BET 365") + book("b")
    assert check(same)["accepted"] == 2
    for name in ("", "   ", None, True):
        ev = check(books(2) + book(name))
        assert ev["accepted"] == 2 and not ev["ok"] and ev["unnamed_quotes"] == len(PROBS)


def test_a_repeated_download_keeps_the_bookmakers_own_time():
    first = check(books(provider=100, receipt=50))
    again = check(books(provider=100, receipt=50) + books(provider=100, receipt=2))
    assert [r["provider_update"] for r in again["lists"]] == [r["provider_update"] for r in first["lists"]] == [NOW - 100*MIN]*3
    assert again["expires"] == NOW + 88*MIN and first["expires"] == NOW + 40*MIN


def test_what_arrives_later_never_changes_an_earlier_answer():
    base_answer = check(books() + book("d", 100, 91))
    future = [q for q in book("e", -1, -2)] + [q for q in book("a", 5, -1, AWAY)] + book("f", 5, -1, suspended=True)
    assert check(books() + book("d", 100, 91) + future) == base_answer
    other = [dict(q, fixture_id="6") for q in book("g")]
    assert check(books() + book("d", 100, 91) + other) == base_answer


def test_the_page_the_agents_and_the_lock_give_one_answer(monkeypatch, tmp_path):
    fixture = {"fixture_id": "5", "kickoff_utc": KO.isoformat(), "home_team_id": "10", "away_team_id": "11", "home_team": "T10",
               "away_team": "T11", "status": "NS"}
    game = {k: fixture[k] for k in ("home_team_id", "away_team_id", "home_team", "away_team")}
    monkeypatch.setattr(O, "PAIRS", {DAY: {"asked": (NOW - timedelta(hours=4)).isoformat(), "games": (game, game)}})
    monkeypatch.setattr(O, "listed", lambda *_: [fixture])
    for quotes in (books(), books(receipt=90), books(receipt=91), books(provider=360), books(provider=361), books(2), [],
                   books(provider=361, receipt=100), book("a", 1, 95) + books(2)):
        monkeypatch.setattr(V, "load_quotes", lambda *_: quotes)
        row = O.readiness(tmp_path, NOW, DAY)[0]
        assert (row["state"] in ("ready", "ageing")) == bool(base.prices(tmp_path, fixture, NOW)) == check(quotes)["ok"]
        assert row["price_state"] == check(quotes)["state"] and (row["good_until"] is None) == (not check(quotes)["ok"])


def test_a_frozen_forecast_is_judged_at_its_own_cutoff(tmp_path, monkeypatch):
    game = {"fixture": {"fixture_id": "5", "kickoff_utc": KO.isoformat()}, "cutoff_utc": NOW.isoformat()}
    for quotes, words in ((books(), None), (books(receipt=91), "without three"), (books() + book("old", 400, 5), "outside the limits"),
                          (books() + books(receipt=-30, provider=-20), None)):
        monkeypatch.setattr(V, "load_quotes", lambda *_: quotes)
        why = P.frozen_grid_problem(tmp_path, game)
        assert why is None if words is None else words in why


def test_a_frozen_forecast_that_names_its_lists_is_judged_by_them(tmp_path, monkeypatch):
    monkeypatch.setattr(V, "load_quotes", lambda *_: pytest.fail("the archive is not needed"))
    def named(*ages, name=None):
        rows = [{"bookmaker": name or f"b{i}", "provider_update_utc": (NOW - p*MIN).isoformat(), "receipt_utc": (NOW - r*MIN).isoformat()}
                for i, (p, r) in enumerate(ages)]
        return P.frozen_grid_problem(tmp_path, {"fixture": {"fixture_id": "5", "kickoff_utc": KO.isoformat()}, "cutoff_utc": NOW.isoformat(),
                                                "v51_inputs": {"odds": {"used": {"books": rows}}}})
    assert named((360, 90), (10, 5), (10, 5)) is None
    assert "outside the limits" in named((361, 5), (10, 5), (10, 5), (10, 5)) and "without three" in named((361, 5), (10, 5), (10, 5))
    assert "without three" in named((10, 91), (10, 5), (10, 5)) and "without three" in named((10, 5), (10, 5), (10, 5), name=" ")


def test_the_limits_are_the_registered_ones():
    assert (P.PROVIDER_LIMIT/MIN, P.RECEIPT_LIMIT/MIN, P.MIN_BOOKS) == tuple(
        base.RULES[k] for k in ("max_provider_minutes", "max_receipt_minutes", "min_books")) == tuple(
        L.RULES[k] for k in ("max_provider_minutes", "max_receipt_minutes", "min_books")) == tuple(
        official.RULES[k] for k in ("max_provider_minutes", "max_receipt_minutes", "min_books"))


def test_the_real_prices_of_23_december():
    """Inter v Lazio: received 06:17:50 Sydney, last updated by all five bookmakers at 23:32:12, so
    unusable from 05:32:12. The official refusal was right. Three V58 forecasts had no usable list."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "data"
    inter = {"fixture_id": "1643514", "kickoff_utc": "2026-12-22T20:00:00+00:00"}
    for text in ("2026-12-22T19:20:03+00:00", "2026-12-22T19:24:50+00:00"):
        ev = P.for_fixture(root, inter, datetime.fromisoformat(text))
        assert ev["state"] == P.PROVIDER_EXPIRED and ev["stored"] == 5 and ev["accepted"] == 0
        assert {r["provider_update"].isoformat() for r in ev["lists"]} == {"2026-12-22T12:32:12+00:00"}
        assert {r["expires"].isoformat() for r in ev["lists"]} == {"2026-12-22T18:32:12+00:00"}
        assert {r["receipt"].strftime("%H:%M:%S") for r in ev["lists"]} == {"19:17:50"}
    for fid in ("1576568", "1643514", "1654476"):
        path = next((root / "v47_pro_five" / "v52_game_sets").glob(f"*/{fid}.json"))
        import json
        game = json.loads(path.read_text())
        assert game["prediction_engine"] == "V58" and P.frozen_grid_problem(root, game)
        assert P.for_fixture(root, game["fixture"], V.utc(game["cutoff_utc"]))["accepted"] == 0
