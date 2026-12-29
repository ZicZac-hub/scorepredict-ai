"""V67's day from the naming to the grade: one decision, its times, its refusals, its workers."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import shutil

import numpy as np
import pytest

import v67_agents as A
import v67_collect as Q
import v67_config as C
import v67_football as F
import v67_market as K
import v67_math as X
import v67_players as P
import v67_results as R
import v67_select as S
import v67_worker as W
from v67_world import DAY, MIDNIGHT, NAMING, REPO, answer, feed, finish, fixtures, price_lists, prices, put, true_rates, world
from v66_data import digest

LOCK = MIDNIGHT + timedelta(minutes=2)


def fresh(root, rows, at):
    for r in rows:
        prices(root, r, at)


def named(tmp_path, **kw):
    rows = world(tmp_path, **kw)
    states, _ = W.run(tmp_path, lambda: NAMING, {}, only=["zz-pairs"])
    assert states["zz-pairs"]["status"] == "successful", states
    return rows


def locked(tmp_path, at=LOCK, **kw):
    rows = named(tmp_path, **kw)
    feed(tmp_path, rows, MIDNIGHT - timedelta(minutes=30))
    fresh(tmp_path, rows, MIDNIGHT - timedelta(minutes=12))
    W.run(tmp_path, lambda: at, {}, only=["zz-pairs"])
    return rows, S.decision(tmp_path, DAY)


# ------------------------------------------------------------------ the naming

def test_the_naming_shows_two_matches_and_no_scores(tmp_path):
    rows = named(tmp_path)
    rec = S.nomination(tmp_path, DAY)
    assert len(rec["pair"]) == 2 and rec["pairs_compared"] == len(rows)*(len(rows) - 1)//2 and rec["coverage"] >= .05
    assert not {"lines", "chances", "provisional_lines"} & set(rec) and rec["official"] is False
    assert not (tmp_path / "v67/decisions").exists()
    import v67_site
    card = v67_site.card(tmp_path, DAY, NAMING)
    assert card["state"] == "named" and card["lines"] is None
    grids = C.read(tmp_path / "v67/selections" / f"{DAY}.json")
    assert grids["sha256"] == rec["grids_sha256"] and len(grids["matches"]) == len(rows)
    # The named pair is the best one of all, worked out again here by brute force from the saved grids.
    s = C.settings(tmp_path)
    best = max(((sum(r[0] for r in X.five(S.grids_of(a, s)[2], S.grids_of(b, s)[2], "A"))*a["reliability"]["value"]*b["reliability"]["value"], {a["fixture"]["fixture_id"], b["fixture"]["fixture_id"]})
                for i, a in enumerate(grids["matches"]) for b in grids["matches"][i + 1:]), key=lambda x: x[0])
    assert {f["fixture_id"] for f in rec["pair"]} == best[1] and rec["ranking"]["value"] == pytest.approx(best[0])


def test_no_naming_before_six_and_none_with_three_matches(tmp_path):
    world(tmp_path, count=3, at=C.opens(DAY))
    W.run(tmp_path, lambda: C.opens(DAY) - timedelta(minutes=1), {}, only=["zz-pairs"])
    assert A.day_state(A.Work(tmp_path, lambda: C.opens(DAY) - timedelta(minutes=1), {}), DAY)[0] == "too early"
    state, why, _ = A.day_state(A.Work(tmp_path, lambda: C.opens(DAY) + timedelta(minutes=1), {}), DAY)
    assert state == "no pair yet" and "at least 4" in why and not S.nomination(tmp_path, DAY)


def test_the_naming_waits_for_the_days_prices_but_not_past_nine(tmp_path):
    rows = world(tmp_path)
    put(tmp_path / "v47_pro_five/ahead_prices.json", {"day": DAY, "at": NAMING.isoformat(), "asked": 20, "left": 31})
    state, why, again = A.day_state(A.Work(tmp_path, lambda: NAMING, {}), DAY)
    assert state == "no pair yet" and "still arriving" in why and again == NAMING + timedelta(minutes=10) and not S.nomination(tmp_path, DAY)
    nine = C.opens(DAY) + timedelta(hours=3)
    fresh(tmp_path, rows, nine - timedelta(minutes=10))
    assert nine.astimezone(C.SYDNEY).hour == 21 and A.day_state(A.Work(tmp_path, lambda: nine, {}), DAY)[0] == "named"


def test_every_listed_match_is_worked_out_or_refused_with_a_reason(tmp_path):
    rows = world(tmp_path, priced=lambda r: r[:5])
    odd = [{**rows[0], "fixture_id": "200", "home_team_id": "17", "away_team_id": "18", "league": "Womens League"}, {**rows[0], "fixture_id": "201", "home_team_id": "900", "away_team_id": "901"}, {**rows[0], "fixture_id": "202", "home_team_id": "19", "away_team_id": "20", "status": "PST"}]
    feed(tmp_path, rows + odd, NAMING - timedelta(minutes=5))
    W.run(tmp_path, lambda: NAMING, {}, only=["zz-data", "zz-pairs"])          # without a provider key nothing is waited for
    rec = S.nomination(tmp_path, DAY)
    assert rec["listed"] == 11 and rec["worked_out"] == 5 and rec["football_only"] == 3 and len(rec["refused_matches"]) == 6
    why = {r["fixture_id"]: r["why"] for r in rec["refused_matches"]}
    assert "women" in why["200"] and "known matches" in why["201"] and "PST" in why["202"] and why["105"].startswith("prices")


# ------------------------------------------------------------------ the decision

def test_10_one_decision_with_five_different_lines_from_both_engines(tmp_path):
    _, rec = locked(tmp_path)
    s = C.settings(tmp_path)
    assert S.valid(rec, s) and rec["route"] == "named" and rec["official"] is False and rec["testing"] is True
    assert len(rec["lines"]) == 5 == len({tuple(x) for x in rec["lines"]}) and rec["coverage"] >= .05
    assert C.utc(rec["cutoff"]) >= MIDNIGHT and len({t for f in rec["fixtures"] for t in (f["home_team_id"], f["away_team_id"])}) == 4
    for m in rec["matches"]:
        assert 0 < m["weight"]["football"] and 0 < m["weight"]["bookmakers"] and len(m["market"]["bookmakers"]) >= 3
    assert A.reproduce(rec, s) == []
    import v67_site
    card = v67_site.card(tmp_path, DAY, LOCK)
    assert card["state"] == "pending" and len(card["lines"]) == 5 and v67_site.card_html(card).count('class="s"') == 10
    assert [p.name for p in (tmp_path / "v67/decisions").iterdir()] == [f"{DAY}.json"]
    private = C.read(tmp_path / "v67/comparisons" / DAY / "lock.json")
    assert private["published"] is False and set(private["rules"]) == set("ABCDEF") and "lines" not in private


def test_6_many_runs_at_once_leave_one_decision(tmp_path):
    rows = named(tmp_path)
    feed(tmp_path, rows, MIDNIGHT - timedelta(minutes=30))
    fresh(tmp_path, rows, MIDNIGHT - timedelta(minutes=12))
    s, made = C.settings(tmp_path), []
    foot = F.Football(tmp_path, LOCK, s["football"])
    for i in range(6):                                          # six complete, different records of the same day
        clock = lambda i=i: LOCK + timedelta(seconds=i)                                                    # noqa: E731
        made.append(S.make_decision(tmp_path, DAY, S.nomination(tmp_path, DAY)["pair"], foot, None, s, clock, "named")[0][0])
    assert len({m["sha256"] for m in made}) == 6
    with ThreadPoolExecutor(6) as pool:
        won = list(pool.map(lambda m: C.write(S.path_of(tmp_path, "decisions", DAY), m, once=True), made))
    assert sum(won) == 1
    first = S.decision(tmp_path, DAY)
    for n in range(3):
        W.run(tmp_path, lambda n=n: LOCK + timedelta(minutes=3 + n), {}, only=["zz-pairs"])
    assert S.decision(tmp_path, DAY) == first and len(list((tmp_path / "v67/decisions").iterdir())) == 1


@pytest.mark.parametrize("branch", ["prices", "football"])
def test_7_without_one_engine_there_is_no_decision(tmp_path, branch):
    rows = named(tmp_path)
    feed(tmp_path, rows, MIDNIGHT - timedelta(minutes=30))
    fresh(tmp_path, rows, MIDNIGHT - timedelta(minutes=12))
    one = S.nomination(tmp_path, DAY)["pair"][0]
    if branch == "prices":
        shutil.rmtree(tmp_path / "v47_pro_five/odds" / one["fixture_id"])
    else:
        path = tmp_path / "v47_pro_five/v51/cache_live/league_1_2026.json"
        doc = json.loads(path.read_text())
        put(path, {**doc, "games": [g for g in doc["games"] if one["home_team_id"] not in g[2:4]]})
    state, why, again = A.day_state(A.Work(tmp_path, lambda: LOCK, {}), DAY)
    assert state == "waiting to lock" and branch[:5] in why and S.decision(tmp_path, DAY) is None and again > LOCK
    assert S.nomination(tmp_path, DAY) and not S.withdrawn(tmp_path, DAY)          # tried again, not given up


def test_old_prices_do_not_lock_and_are_tried_until_the_deadline(tmp_path):
    rows = named(tmp_path)
    feed(tmp_path, rows, MIDNIGHT - timedelta(minutes=30))
    fresh(tmp_path, rows, MIDNIGHT - timedelta(minutes=95))
    assert "receipt expired" in A.day_state(A.Work(tmp_path, lambda: LOCK, {}), DAY)[1]
    first = S.first_kickoff(S.nomination(tmp_path, DAY)["pair"])
    late = first - timedelta(minutes=21)
    feed(tmp_path, rows, late - timedelta(minutes=30))
    fresh(tmp_path, rows, late - timedelta(minutes=5))
    assert A.day_state(A.Work(tmp_path, lambda: late, {}), DAY)[0] == "locked"
    assert C.utc(S.decision(tmp_path, DAY)["issued"]) <= first - timedelta(minutes=20)


def test_after_the_deadline_the_name_is_withdrawn_and_nothing_is_locked(tmp_path):
    named(tmp_path)
    first = S.first_kickoff(S.nomination(tmp_path, DAY)["pair"])
    A.day_state(A.Work(tmp_path, lambda: first - timedelta(minutes=19), {}), DAY)
    assert "deadline" in S.withdrawn(tmp_path, DAY)["why"] and S.decision(tmp_path, DAY) is None


@pytest.mark.parametrize("change, words", [({"status": "PST"}, "called off"), ({"kickoff_utc": (MIDNIGHT + timedelta(hours=9)).isoformat()}, "moved"), ({"home_team_id": "24"}, "other teams")])
def test_a_changed_match_ends_the_name(tmp_path, change, words):
    rows = named(tmp_path)
    fid = S.nomination(tmp_path, DAY)["pair"][0]["fixture_id"]
    feed(tmp_path, [{**r, **change} if r["fixture_id"] == fid else r for r in rows], MIDNIGHT - timedelta(minutes=30))
    A.day_state(A.Work(tmp_path, lambda: LOCK, {}), DAY)
    assert words in S.withdrawn(tmp_path, DAY)["why"] and S.decision(tmp_path, DAY) is None


def test_the_automatic_route_only_in_its_five_minutes(tmp_path):
    rows = world(tmp_path, count=8, at=NAMING, priced=lambda r: [])               # no prices: no name
    W.run(tmp_path, lambda: NAMING, {}, only=["zz-pairs"])
    assert not S.nomination(tmp_path, DAY)
    first = C.utc(rows[0]["kickoff_utc"])
    feed(tmp_path, rows, first - timedelta(hours=1))
    fresh(tmp_path, rows, first - timedelta(minutes=40))
    assert A.day_state(A.Work(tmp_path, lambda: first - timedelta(minutes=30), {}), DAY)[0] == "automatic route"
    assert S.decision(tmp_path, DAY) is None
    assert A.day_state(A.Work(tmp_path, lambda: first - timedelta(minutes=24), {}), DAY)[0] == "locked"
    rec = S.decision(tmp_path, DAY)
    two = [C.utc(f["kickoff_utc"]) for f in rec["fixtures"]]
    assert rec["route"] == "automatic" and max(two) - min(two) <= C.FALLBACK_GAP and S.valid(rec)


def test_a_day_without_a_pick_is_written_down(tmp_path):
    world(tmp_path, priced=lambda r: [])
    C.write(tmp_path / "v67/decisions/2026-12-30.json", {"day": "2026-12-30"}, once=True)
    W.run(tmp_path, lambda: MIDNIGHT + timedelta(days=1, minutes=5), {}, only=["zz-pairs"])
    note = C.read(tmp_path / "v67/skips" / f"{DAY}.json")
    assert C.intact(note) and note["state"] == "no pick" and note["why"]
    assert R.pair_table(tmp_path, MIDNIGHT)["states"]["no pick"] == 1


def test_an_early_kickoff_locks_before_midnight(tmp_path):
    first = MIDNIGHT + timedelta(minutes=30)
    assert S.lock_opens(DAY, first) == first - timedelta(minutes=60) and S.lock_opens(DAY, MIDNIGHT + timedelta(hours=5)) == MIDNIGHT


def test_a_changed_decision_is_never_shown_or_replaced(tmp_path):
    _, rec = locked(tmp_path)
    path = S.path_of(tmp_path, "decisions", DAY)
    rec["lines"][0] = ["9-9", "9-9"]
    path.write_text(json.dumps(rec))
    with pytest.raises(ValueError):
        S.decision(tmp_path, DAY)
    import v67_site
    assert v67_site.card(tmp_path, DAY, LOCK)["state"] == "invalid" and v67_site.card(tmp_path, DAY, LOCK)["lines"] is None
    assert any("decisions" in x for x in W.check(tmp_path))
    before = path.read_bytes()
    W.run(tmp_path, lambda: LOCK + timedelta(minutes=5), {}, only=["zz-pairs"])
    assert path.read_bytes() == before


# ------------------------------------------------------------------ times

def test_sydney_days_on_both_nights_the_clocks_change():
    assert C.midnight("2027-04-04") == datetime(2027, 4, 3, 13, tzinfo=timezone.utc) and C.midnight("2027-04-05") == datetime(2027, 4, 4, 14, tzinfo=timezone.utc)      # the 4th has 25 hours
    assert C.midnight("2026-10-04") == datetime(2026, 10, 3, 14, tzinfo=timezone.utc) and C.midnight("2026-10-05") == datetime(2026, 10, 4, 13, tzinfo=timezone.utc)      # the 4th has 23 hours
    for day in ("2027-04-04", "2027-04-05", "2027-04-06", "2026-10-04", "2026-10-05", "2026-10-06"):
        assert C.opens(day).astimezone(C.SYDNEY).hour == 18 and C.sydney_day(C.midnight(day)) == day and C.sydney_day(C.midnight(day) - timedelta(seconds=1)) == C.later(day, -1)


# ------------------------------------------------------------------ prices

def lists_of(rows, **kw):
    r = rows[0]
    return r, price_lists(true_rates(1, 2), **kw)


@pytest.mark.parametrize("fault, words", [("stale", "provider expired"), ("future", "missing"), ("other match", "missing"), ("bad price", "invalid"), ("two books", "insufficient"), ("suspended", "suspended"), ("one feed", "fewer than three different")])
def test_prices_that_do_not_count(tmp_path, fault, words):
    rows = world(tmp_path, priced=lambda r: [])
    r, lists = lists_of(rows)
    w, at, updated, suspended = S.wide(next(f for f in S.slate(tmp_path, NAMING)[0].values() if f["id"] == 100)), NAMING - timedelta(minutes=10), None, ()
    if fault == "stale":
        updated = NAMING - timedelta(hours=6, minutes=5)
    if fault == "future":
        at = NAMING + timedelta(minutes=1)
    if fault == "bad price":
        for scores, _ in lists.values():
            scores[1, 1] = .9
    if fault == "two books":
        lists = dict(list(lists.items())[:2])
    if fault == "suspended":
        suspended = tuple(lists)
    if fault == "one feed":
        same = next(iter(lists.values()))
        lists = {k: same for k in lists}
    rec = answer(r, lists, at, updated, suspended)
    if fault == "other match":
        for q in rec["correct_score_market_quotes"]:
            q["fixture_id"] = "999"
        rec = {k: v for k, v in rec.items() if k != "record_sha256"}
        rec["record_sha256"] = digest(rec)
    put(tmp_path / "v47_pro_five/odds/100/x.json", rec)
    got, why = K.answer(tmp_path, w, NAMING, C.settings(tmp_path)["market"])
    assert got is None and words in why


def test_the_margin_is_removed_and_no_unquoted_score_is_impossible(tmp_path):
    rows = world(tmp_path, priced=lambda r: [])
    r = rows[0]
    real = K.M.goal_grid(1.6, 1.0, {"size": 40., "rho": -.03})
    prices(tmp_path, r, NAMING - timedelta(minutes=10), rates=(1.6, 1.0), spread=.004, most=4)
    got, _ = K.answer(tmp_path, S.wide(next(f for f in S.slate(tmp_path, NAMING)[0].values() if f["id"] == 100)), NAMING, C.settings(tmp_path)["market"])
    assert abs(got["grid"].sum() - 1) < 1e-9 and got["rates"] == pytest.approx([1.6, 1.0], abs=.06)
    assert np.abs(got["grid"] - real).max() < .012 and got["grid"][6, 1] > 0 and not got["quoted"][6, 1]
    doubt, without = K.doubts(got, C.settings(tmp_path)["market"])
    assert set(without) == set(got["lists"]) and doubt["largest_move_without_one"] < .05


def test_the_moment_list_never_borrows_a_later_price(tmp_path):
    rows = world(tmp_path, priced=lambda r: [])
    w = S.wide(next(f for f in S.slate(tmp_path, NAMING)[0].values() if f["id"] == 100))
    kickoff = C.utc(w["kickoff_utc"])
    prices(tmp_path, rows[0], kickoff - timedelta(minutes=70))
    move = K.movement(tmp_path, w, kickoff - timedelta(minutes=1), C.settings(tmp_path)["market"])
    found = {m["moment"]: "rates" in m for m in move["moments"]}
    assert found == {"48 h": False, "24 h": False, "12 h": False, "6 h": False, "3 h": False, "120 min": False, "60 min": True, "30 min": True, "25 min": True}


# ------------------------------------------------------------------ players

def sheet(base, off=0):
    return {"ids": [str(base + i) for i in range(11 + off)][off:], "formation": "4-4-2", "names": [f"P{base + i}" for i in range(11 + off)][off:]}


def squads_world(root, matches=10):
    rows, games = world(root), json.loads((root / "v47_pro_five/v51/cache_live/league_1_2026.json").read_text())["games"]
    mine = [g for g in games if "1" in g[2:4]][-matches:]
    for g in mine:
        side = "home" if g[2] == "1" else "away"
        other = g[3] if side == "home" else g[2]
        put(root / f"v47_pro_five/v51/cache_live/lineup_{g[0]}.json", {"key": "x", "fetched_at_utc": (C.utc(g[1]) + timedelta(hours=3)).isoformat(), "teams": {"1": sheet(1000), other: sheet(5000 + 20*int(other))}})
        put(root / f"v47_pro_five/v51/cache_live/stats_{g[0]}.json", {"key": f"stats_{g[0]}", "fetched_at_utc": (C.utc(g[1]) + timedelta(hours=3)).isoformat(), "teams": {},
                                                                       "players": {"1": [[str(1000 + i), f"P{i}", "Goalkeeper" if i == 0 else "Defender" if i < 5 else "Midfielder" if i < 9 else "Attacker", 90, int(i == 10), int(i == 7)] for i in range(11)]}})
    return rows


def part(root, name, fixture, body, at):
    rec = {"fixture_id": fixture, "part": name, "seen_at_utc": at.isoformat(), "job": "live", **body}
    put(root / f"v47_pro_five/v51/evidence/{fixture}/{name}_{at.strftime('%Y%m%dT%H%M%SZ')}.json", {**rec, "record_sha256": digest(rec)})


def test_missing_players_are_named_and_change_only_the_research_rates(tmp_path):
    squads_world(tmp_path)
    squads = P.Squads(tmp_path, NAMING)
    F.Football(tmp_path, NAMING, C.settings(tmp_path)["football"], squads)
    full = squads.side(1, sheet(1000)["ids"])
    assert not full["top_scorer_absent"] and full["regulars_absent"] == 0
    without = lambda *gone: [str(1000 + i) for i in range(11) if i not in gone] + [str(9000 + i) for i in gone]      # noqa: E731
    assert squads.side(1, without(10))["top_scorer_absent"] and squads.side(1, without(10))["forward_absent"]
    assert squads.side(1, without(0))["goalkeeper_absent"] and squads.side(1, without(7))["playmaker_absent"]
    three = squads.side(1, without(1, 2, 3))
    assert three["same_position"] and three["defender_absent"] and three["regulars_absent"] == 3
    got = squads.squad(1, [{"id": "1010", "name": "P10", "state": "confirmed", "reason": "Knee"}])
    top = {r["id"]: r for r in got}
    assert top["1010"]["start_chance"] == 0 and top["1010"]["absence"] == "confirmed" and top["1000"]["start_chance"] == 1 and top["1005"]["minutes"] > 0


def test_a_predicted_lineup_is_never_called_confirmed(tmp_path):
    rows = squads_world(tmp_path)
    fid, s = rows[0]["fixture_id"], C.settings(tmp_path)
    squads = P.Squads(tmp_path, NAMING)
    F.Football(tmp_path, NAMING, s["football"], squads)
    w = S.wide(next(f for f in S.slate(tmp_path, NAMING)[0].values() if str(f["id"]) == fid))
    report, _ = P.report(tmp_path, squads, w, NAMING)
    assert report["home"]["lineup"] == "predicted" and report["absences"]["state"] == "unknown" and report["lineups_received"] is None
    part(tmp_path, "lineups", fid, {"teams": {"home": sheet(1000), "away": sheet(5040)}}, NAMING + timedelta(minutes=1))
    assert P.published(tmp_path, w, NAMING)[0] is None                          # received after the cutoff
    assert P.report(tmp_path, squads, w, NAMING + timedelta(minutes=2))[0]["home"]["lineup"] == "confirmed"


@pytest.mark.parametrize("home, away", [(sheet(1000), sheet(1005)), ({**sheet(1000), "ids": ["1000"]*11}, sheet(5000)), ({**sheet(1000), "ids": sheet(1000)["ids"][:10]}, sheet(5000))])
def test_an_impossible_lineup_is_refused(tmp_path, home, away):
    rows = world(tmp_path)
    part(tmp_path, "lineups", rows[0]["fixture_id"], {"teams": {"home": home, "away": away}}, NAMING - timedelta(minutes=1))
    w = S.wide(next(f for f in S.slate(tmp_path, NAMING)[0].values() if f["id"] == 100))
    assert P.published(tmp_path, w, NAMING) == (None, None)


def test_absences_keep_their_state_and_count_once(tmp_path):
    rows = world(tmp_path)
    fid, w = rows[0]["fixture_id"], S.wide(next(f for f in S.slate(tmp_path, NAMING)[0].values() if f["id"] == 100))
    two = [{"id": "7", "name": "A", "type": "Missing Fixture", "reason": "Red Card"}, {"id": "7", "name": "A", "type": "Questionable", "reason": "Knock"}, {"id": "8", "name": "B", "type": "Questionable", "reason": "Knock"}]
    part(tmp_path, "injuries", fid, {"teams": {"home": two, "away": []}, "rows": 3}, NAMING - timedelta(minutes=3))
    got = P.absences(tmp_path, w, NAMING)
    assert [(a["id"], a["state"], a["kind"]) for a in got["home"]] == [("7", "confirmed", "suspension"), ("8", "doubtful", "injury or other")]
    part(tmp_path, "injuries", fid, {"teams": {"home": [], "away": []}, "rows": 0}, NAMING - timedelta(minutes=1))
    empty = P.absences(tmp_path, w, NAMING)
    assert empty["state"] == "unknown" and "does not mean" in empty["why"]
    put(tmp_path / "v47_pro_five/v51/league_coverage/20261201T000000Z.json", {"received_at_utc": "2026-12-01T00:00:00+00:00", "leagues": {"1": {"injuries": False}}})
    assert P.absences(tmp_path, w, NAMING)["state"] == "unsupported by provider"


# ------------------------------------------------------------------ research moments, results, reviews

def test_later_moments_are_kept_apart_and_change_nothing(tmp_path):
    rows, rec = locked(tmp_path)
    first = C.utc(rec["first_kickoff"])
    before = S.path_of(tmp_path, "decisions", DAY).read_bytes()
    for minutes in (120, 60, 30, 25):
        at = first - timedelta(minutes=minutes)
        feed(tmp_path, rows, at - timedelta(minutes=20))
        for r in rows:
            prices(tmp_path, r, at - timedelta(minutes=8), rates=(2.4, .6))
        W.run(tmp_path, lambda at=at: at + timedelta(minutes=1), {}, only=["zz-pairs"])
        snap = C.read(S.path_of(tmp_path, "comparisons", DAY, f"T-{minutes}"))
        assert C.intact(snap) and snap["published"] is False and C.utc(snap["cutoff"]) < first and snap["status"] == "forecast"
    assert S.path_of(tmp_path, "decisions", DAY).read_bytes() == before
    W.run(tmp_path, lambda: first + timedelta(minutes=1), {}, only=["zz-pairs"])
    assert len(list((tmp_path / "v67/comparisons" / DAY).glob("T-*.json"))) == 4


def scores_for(rec, first, second):
    return dict(zip((f["fixture_id"] for f in rec["fixtures"]), (tuple(map(int, x.split("-"))) for x in (first, second))))


@pytest.mark.parametrize("kind", ["won", "crossed", "lost"])
def test_a_win_needs_both_scores_on_one_line(tmp_path, kind):
    rows, rec = locked(tmp_path)
    after = C.utc(rec["fixtures"][1]["kickoff_utc"]) + timedelta(hours=4)
    lines = [tuple(x) for x in rec["lines"]]
    crossed = next(((a, b) for a, _ in lines for _, b in lines if (a, b) not in lines), None)
    real = {"won": lines[2], "crossed": crossed, "lost": ("7-6", "6-7")}[kind]
    assert real, "these grids give no crossed pair"
    finish(tmp_path, rows, scores_for(rec, *real), after - timedelta(minutes=5))
    W.run(tmp_path, lambda: after, {}, only=["zz-audit"])
    grade, review = (C.read(S.path_of(tmp_path, k, DAY)) for k in ("results", "reviews"))
    assert grade["state"] == ("won" if kind == "won" else "lost") and grade["scores"] == list(real)
    assert grade["line"] == (3 if kind == "won" else None)
    assert review["kind"] == {"won": "won", "crossed": "both correct scores were on different lines", "lost": "neither correct score was on a line"}[kind]
    assert (review["causes"] == []) == (kind == "won")
    import v67_site
    assert v67_site.card(tmp_path, DAY, after)["state"] == grade["state"]
    board = C.read(tmp_path / "v67/scoreboard/board.json")
    assert board["pairs"]["settled"] == 1 and board["pairs"]["won"] == int(kind == "won")


@pytest.mark.parametrize("status, state", [("PST", "postponed"), ("CANC", "cancelled"), ("ABD", "abandoned"), ("AWD", "void")])
def test_called_off_matches_are_no_loss(tmp_path, status, state):
    rows, rec = locked(tmp_path)
    after = C.utc(rec["first_kickoff"]) + timedelta(hours=4)
    fid = rec["fixtures"][0]["fixture_id"]
    feed(tmp_path, [{**r, "status": status} if r["fixture_id"] == fid else r for r in rows], after)
    W.run(tmp_path, lambda: after, {}, only=["zz-audit"])
    assert C.read(S.path_of(tmp_path, "results", DAY))["state"] == state
    table = R.pair_table(tmp_path, after)
    assert table["settled"] == 0 and table["states"] == {state: 1, "no pick": 1}      # the day before the made-up one had no pick


def test_extra_time_does_not_count_and_two_sources_can_dispute(tmp_path):
    rows, rec = locked(tmp_path)
    after = C.utc(rec["fixtures"][1]["kickoff_utc"]) + timedelta(hours=4)
    done = finish(tmp_path, rows, scores_for(rec, *rec["lines"][0]), after - timedelta(minutes=5))
    feed(tmp_path, [{**r, "status": "PEN"} if r["status"] == "FT" else r for r in done], after - timedelta(minutes=4))      # the feed's score is the 90-minute one
    W.run(tmp_path, lambda: after, {}, only=["zz-audit"])
    assert C.read(S.path_of(tmp_path, "results", DAY))["state"] == "won"
    f = rec["fixtures"][0]
    put(tmp_path / f"v47_pro_five/results/{f['fixture_id']}.json", {"provider": "API-Football", "score_basis": "regulation", "status": "FT", "kickoff_utc": f["kickoff_utc"], "verified_at_utc": after.isoformat(), "home_goals": 8, "away_goals": 8,
                                                                    "home_team_id": f["home_team_id"], "away_team_id": f["away_team_id"]})
    assert R.outcome(rec, R.Scores(tmp_path, after + timedelta(minutes=1)))["state"] == "disputed"
    R.settle(tmp_path, after + timedelta(minutes=1))
    assert C.read(S.path_of(tmp_path, "results", DAY))["state"] == "won"       # a dispute takes no verified result back


def test_a_corrected_score_changes_the_grade_and_keeps_the_earlier_one(tmp_path):
    rows, rec = locked(tmp_path)
    after = C.utc(rec["fixtures"][1]["kickoff_utc"]) + timedelta(hours=4)
    finish(tmp_path, rows, scores_for(rec, *rec["lines"][0]), after - timedelta(minutes=5))
    R.settle(tmp_path, after)
    finish(tmp_path, rows, scores_for(rec, "7-7", "7-7"), after + timedelta(minutes=5))
    R.settle(tmp_path, after + timedelta(minutes=10))
    got = C.read(S.path_of(tmp_path, "results", DAY))
    assert got["state"] == "lost" and got["corrections"][0]["state"] == "won" and S.decision(tmp_path, DAY) == rec


def test_the_register_is_sealed_before_kickoff_and_compares_both_engines(tmp_path):
    rows, rec = locked(tmp_path)
    W.run(tmp_path, lambda: LOCK, {}, only=["zz-scores"])
    saved = C.read(S.path_of(tmp_path, "combined", DAY))
    assert C.intact(saved) and len(saved["matches"]) == len(rows) and all(C.utc(m["fixture"]["kickoff_utc"]) > C.utc(saved["issued"]) for m in saved["matches"])
    after = MIDNIGHT + timedelta(hours=14)
    finish(tmp_path, rows, {r["fixture_id"]: (1, i % 3) for i, r in enumerate(rows)}, after)
    W.run(tmp_path, lambda: after + timedelta(minutes=1), {}, only=["zz-audit"])
    board = C.read(tmp_path / "v67/scoreboard/board.json")
    assert board["same_matches"]["football"]["matches"] == board["same_matches"]["bookmakers"]["matches"] == len(rows) and board["weights"]["in_use"] == C.settings(tmp_path)["weights"]["bookmaker"]
    assert set(board["others"]) >= {"V63", "V64", "V65", "V65.1", "V66"} and board["bias"]["findings"] == []


# ------------------------------------------------------------------ the audit's own arithmetic

@pytest.mark.parametrize("fault, words", [("line", "five lines"), ("grid", "combined grid"), ("price", "fingerprint"), ("time", "outside its time")])
def test_the_audit_finds_a_wrong_record_even_with_a_good_seal(tmp_path, fault, words):
    _, rec = locked(tmp_path)
    rec = json.loads(json.dumps(rec))
    if fault == "line":
        rec["lines"][4] = ["5-5", "5-5"]
    if fault == "grid":
        rec["matches"][0]["grid"][1][0] += .01
    if fault == "price":
        name = next(iter(rec["matches"][0]["prices"]["scores"]))
        rec["matches"][0]["prices"]["scores"][name]["1-1"] = 2.
    if fault == "time":
        rec["issued"] = rec["first_kickoff"]
    assert any(words in x for x in A.reproduce(C.seal(rec), C.settings(tmp_path)))


def test_a_saved_record_can_be_rebuilt_from_what_it_stores(tmp_path):
    """Recovery: only the sealed file and the settings are left. The same grids and lines come out."""
    _, rec = locked(tmp_path)
    kept, s = json.loads(S.path_of(tmp_path, "decisions", DAY).read_text()), C.settings(tmp_path)
    for name in ("v47_pro_five", "zz_agents"):
        shutil.rmtree(tmp_path / name)
    grids = []
    for m in kept["matches"]:
        q, quoted = K.rebuilt(*K.from_plain(m["prices"]), s["market"])
        grids.append(X.combine(F.rebuilt(m["football"]["rates"], s["football"]["shape"]), q, quoted, m["weight"]["bookmakers"])[0])
    assert X.D.text(X.five(*grids, "B")) == rec["lines"] and A.reproduce(kept, s) == []


# ------------------------------------------------------------------ workers

def test_all_ten_workers_run_and_report(tmp_path):
    world(tmp_path)
    states, after = W.run(tmp_path, lambda: NAMING, {})
    assert set(states) == set(A.AGENTS) and len(states) == 10 and {x["status"] for x in states.values()} == {"successful"}, states
    for agent in A.AGENTS:
        rec = C.read(A.report_path(tmp_path, agent))
        assert rec["last_success"] and rec["duties"] and A.liveness(rec, NAMING) == "running"
        assert A.liveness(rec, NAMING + timedelta(hours=2)) in ("stale", "successful") and A.liveness(rec, NAMING + timedelta(hours=7)) == "disconnected"
    assert after == MIDNIGHT or after > NAMING


def test_a_failing_worker_stops_no_other_and_comes_back(tmp_path, monkeypatch):
    world(tmp_path)
    real, faults = A.JOBS["zz-market"], []

    def broken(w):
        faults.append(w.now)
        raise RuntimeError("no connection")
    monkeypatch.setitem(A.JOBS, "zz-market", broken)
    states, _ = W.run(tmp_path, lambda: NAMING, {})
    assert states["zz-market"]["status"] == "failed" and all(v["status"] == "successful" for k, v in states.items() if k != "zz-market") and S.nomination(tmp_path, DAY)
    rec = C.read(A.report_path(tmp_path, "zz-market"))
    assert rec["error"] == "RuntimeError: no connection" and rec["last_success"] is None and A.liveness(rec, NAMING) == "failed"
    assert not A.due(tmp_path, "zz-market", NAMING + timedelta(minutes=1)) and A.due(tmp_path, "zz-market", NAMING + timedelta(minutes=2))
    monkeypatch.setitem(A.JOBS, "zz-market", real)
    states, _ = W.run(tmp_path, lambda: NAMING + timedelta(minutes=3), {})
    assert states["zz-market"]["status"] == "successful" and C.read(A.report_path(tmp_path, "zz-market"))["failures"] == 0


@pytest.mark.parametrize("env, file", [({"V67_ENGINE": "off"}, "shadow"), ({"V67_ENGINE": "live"}, "shadow"), ({}, "off"), ({"V67_ENGINE": "shadow"}, "off")])
def test_the_switch_stops_everything(tmp_path, env, file):
    world(tmp_path)
    put(tmp_path / "v67/switch.json", {"mode": file})
    before = sorted(p.name for p in (tmp_path / "v67").iterdir())
    assert C.mode(tmp_path, env) == "off" and W.run(tmp_path, lambda: NAMING, env) == (None, None)
    assert sorted(p.name for p in (tmp_path / "v67").iterdir()) == before


def test_damaged_settings_are_refused(tmp_path):
    world(tmp_path)
    rec = C.read(tmp_path / "v67/weights.json")
    put(tmp_path / "v67/weights.json", {**rec, "bookmaker": .3})
    with pytest.raises(ValueError):
        C.settings(tmp_path)
    put(tmp_path / "v67/weights.json", C.seal({**rec, "bookmaker": 1}))
    with pytest.raises(ValueError, match="positive weight"):
        C.settings(tmp_path)


def test_the_weight_in_use_is_the_owners_and_the_earlier_file_is_kept():
    now = C.settings((REPO / "data"))["weights"]
    assert now["bookmaker"] == .9 and .5 in now["compared"] and .9 not in now["compared"]
    before = [r for r in map(C.read, sorted(((REPO / "data") / "v67/versions").glob("weights-*.json"))) if r["sha256"] == now["before"]]
    assert len(before) == 1 and C.intact(before[0]) and before[0]["bookmaker"] == .5


# ------------------------------------------------------------------ requests

class Provider:
    def __init__(self, rows, used=100, at=None):
        self.rows, self.used, self.asked, self.at = rows, used, [], at

    def __call__(self, key, endpoint, params, with_metadata=False, max_cache_age_seconds=None):
        if endpoint == "/status":
            return {"data": {"subscription": {"active": True}, "requests": {"current": self.used, "limit_day": 7500}}, "metadata": {}}
        self.asked.append((endpoint, dict(params)))
        data = []
        if endpoint == "/odds":
            r = next(r for r in self.rows if r["fixture_id"] == str(params["fixture"]))
            lists = price_lists(true_rates(int(r["home_team_id"]), int(r["away_team_id"])))
            stamp = (self.at - timedelta(minutes=10)).isoformat()
            data = [{"fixture": {"id": int(r["fixture_id"]), "date": r["kickoff_utc"]}, "update": stamp, "bookmakers": [{"name": n, "bets": [{"name": "Exact Score", "values": [{"value": f"{h}:{a}", "odd": str(p)} for (h, a), p in s.items()]},
                      {"name": "Match Winner", "values": [{"value": k, "odd": str(v)} for k, v in o["1x2"].items()]}, {"name": "Goals Over/Under", "values": [{"value": k, "odd": str(v)} for k, v in o["over_under"].items()]}]} for n, (s, o) in lists.items()]}]
        return {"data": data, "metadata": {"retrieved_at_utc": self.at.isoformat(), "fetched_at_utc": self.at.isoformat(), "stale": False}}


def test_it_asks_for_its_open_pair_first_and_locks_with_its_own_answer(tmp_path):
    rows = named(tmp_path)
    at = MIDNIGHT - timedelta(minutes=20)
    feed(tmp_path, rows, at - timedelta(minutes=5))
    ask = Provider(rows, at=at)
    got = Q.collect(tmp_path, at, {"API_FOOTBALL_KEY": "test"}, ask)
    pair = {f["fixture_id"] for f in S.nomination(tmp_path, DAY)["pair"]}
    odds = [str(p["fixture"]) for e, p in ask.asked if e == "/odds"]
    assert set(odds[:2]) == pair and len(odds) == len(set(odds)) and got["sent"] == len(ask.asked) <= Q.PER_PASS      # the others are for the day's register
    assert {p.name for p in (tmp_path / "v67/bookmakers/odds").iterdir()} == set(odds)
    again = Provider(rows, at=at + timedelta(minutes=4))
    Q.collect(tmp_path, at + timedelta(minutes=4), {"API_FOOTBALL_KEY": "test"}, again)
    assert not {str(p["fixture"]) for e, p in again.asked if e == "/odds"} & set(odds) and not [e for e, _ in again.asked if e == "/injuries"]        # nothing is asked twice
    W.run(tmp_path, lambda: LOCK, {}, only=["zz-pairs"])
    assert S.decision(tmp_path, DAY)["route"] == "named"


@pytest.mark.parametrize("env, used, words", [({}, 0, "no provider key"), ({"API_FOOTBALL_KEY": "test"}, 7000, "kept for official work")])
def test_it_leaves_the_official_allowance_alone(tmp_path, env, used, words):
    rows = named(tmp_path)
    at = MIDNIGHT - timedelta(minutes=20)
    ask = Provider(rows, used=used, at=at)
    got = Q.collect(tmp_path, at, env, ask)
    assert got["sent"] == 0 and not ask.asked and words in got["why_not"]


def test_its_own_daily_limit_holds(tmp_path):
    rows = named(tmp_path)
    at = MIDNIGHT - timedelta(minutes=20)
    C.write(tmp_path / "v67/usage" / f"{at.date()}.json", {"day": str(at.date()), "sent": Q.PER_DAY, "by": {}})
    ask = Provider(rows, at=at)
    assert Q.collect(tmp_path, at, {"API_FOOTBALL_KEY": "test"}, ask)["sent"] == 0 and not ask.asked


def test_a_provider_fault_is_written_down_and_costs_nothing_else(tmp_path):
    rows = named(tmp_path)

    def down(key, endpoint, params, **kw):
        if endpoint == "/status":
            return Provider(rows)(key, endpoint, params)
        raise ConnectionError("down")
    got = Q.collect(tmp_path, MIDNIGHT - timedelta(minutes=20), {"API_FOOTBALL_KEY": "test"}, down)
    assert got["faults"] and "ConnectionError" in got["faults"][0]


def test_fixture_rows_of_the_wrong_day_are_not_used(tmp_path):
    rows = world(tmp_path)
    tomorrow = fixtures(MIDNIGHT + timedelta(days=1), 4, first_id=300)
    feed(tmp_path, rows + tomorrow, NAMING - timedelta(minutes=2))
    got, _ = S.day_list(tmp_path, NAMING, DAY)
    assert {str(f["id"]) for f in got} == {r["fixture_id"] for r in rows}
