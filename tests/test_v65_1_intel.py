"""The football blocks: each by itself, only from earlier matches, missing values named and never made up."""
from types import SimpleNamespace

import numpy as np
import pytest

import v65_1_intel as I

STRENGTH = {"fade": 8e-5, "goals_per_shot": .31, "league_var": .1, "link": .85, "shot_share": .7, "team_var": .05, "xg_share": .85}
LEAGUE = 39
TEAMS = [str(n) for n in range(10)]


def evidence(**more):
    empty = {"stats": {}, "players": {}, "elevens": {}, "halftime": {}, **more}
    e = SimpleNamespace(**empty)
    e.eleven = lambda fid, team: e.elevens.get((str(fid), str(team)))
    return e


def season(seed=1, rounds=14):
    """A league in which everybody meets everybody, one round a week."""
    rng, out, day = np.random.default_rng(seed), [], 20000.
    for r in range(rounds):
        order = TEAMS[:1] + list(np.roll(TEAMS[1:], r))
        for i in range(5):
            home, away = (order[i], order[9 - i]) if (r + i) % 2 else (order[9 - i], order[i])
            out.append((f"{r}_{i}", day, home, away, int(rng.poisson(1.5)), int(rng.poisson(1.1)), LEAGUE, None))
        day += 7
    return out, day


def learned(games, ev=None):
    past = I.Past(STRENGTH, ev or evidence())
    for g in games:
        past.learn(g)
    return past


def value(got, name, side=0):
    return got[0][I.AT[name], side] if got[1][I.AT[name], side] else None


def test_every_value_belongs_to_one_block_with_a_plain_name():
    assert set(I.BLOCKS) == set("ABCDEF") and len(I.NAMES) == len(set(I.NAMES)) == I.WIDTH == sum(len(c) for c in I.COLUMNS.values())
    assert all(len(why) > 10 for why in I.NOT_COLLECTED.values()) and any("weather" in k for k in I.NOT_COLLECTED)


def test_looking_changes_nothing_and_later_matches_are_never_seen():
    games, day = season()
    past = learned(games)
    first = past.match("1", "2", LEAGUE, day)
    assert (past.match("1", "2", LEAGUE, day)[0] == first[0]).all() and np.isfinite(first[0]).all()
    cut = 40
    changed = [g if i < cut else (*g[:4], 9, 9, *g[6:]) for i, g in enumerate(games)]
    a, b = (learned(gs[:cut]).match("1", "2", LEAGUE, games[cut][1]) for gs in (games, changed))
    assert (a[0] == b[0]).all()


def test_goals_are_compared_with_what_the_opponent_led_one_to_expect():
    games, day = season()
    scorer = [(*g[:4], g[4] + 3*(g[2] == "3"), g[5] + 3*(g[3] == "3"), *g[6:]) for g in games]
    got = learned(scorer).match("3", "4", LEAGUE, day)
    assert value(got, "att5") > .2 and value(got, "att20") > .2 and value(got, "blank") < 0


def test_a_new_side_has_no_form_instead_of_an_average_one():
    games, day = season()
    got = learned(games).match("newcomer", "2", LEAGUE, day)
    assert value(got, "new") == 1 and value(got, "att5") is None and value(got, "short") is None and value(got, "att5", 1) is not None
    words = I.describe(*got)
    assert "attack, last 5" in words["A"]["home"]["missing"] and "attack, last 5" in words["A"]["away"]["values"]


def _squad(team, changed=()):
    ids = [f"{team}p{n}" for n in range(11)]
    for old, new in changed:
        ids[ids.index(old)] = new
    return tuple(ids), "4-4-2"


def with_players(games):
    """Player 9 scores everything, player 0 keeps goal, player 12 replaces and never scores."""
    ev = evidence()
    for fid, _, home, away, hg, ag, *_ in games:
        for team, goals in ((home, hg), (away, ag)):
            ev.elevens[fid, team] = _squad(team)
            ev.players[fid, team] = [(f"{team}p{n}", "Goalkeeper" if n == 0 else "Defender" if n < 5 else "Attacker" if n > 8 else "Midfielder", 90, float(goals)*(n == 9), goals*(n == 9)) for n in range(11)]
    return ev


def test_a_missing_player_is_compared_with_the_one_who_really_starts():
    games, day = season()
    past = learned(games, with_players(games))
    full = past.match("1", "2", LEAGUE, day, (_squad("1"), _squad("2")))
    assert value(full, "gone") == value(full, "gone_goals") == value(full, "keeper_new") == value(full, "scorer_gone") == value(full, "replace") == 0
    out = past.match("1", "2", LEAGUE, day, (_squad("1", [("1p9", "1p12")]), _squad("2")))
    assert value(out, "gone") == 1 and value(out, "scorer_gone") == 1 and value(out, "gone_goals") > .5 and value(out, "replace") < -.3 and value(out, "keeper_new") == 0
    keeper = past.match("1", "2", LEAGUE, day, (_squad("1", [("1p0", "1p12")]), _squad("2")))
    assert value(keeper, "keeper_new") == 1 and value(keeper, "gone_defence") > 0 and value(keeper, "gone_goals") == 0
    assert (out[0][:, 1] == full[0][:, 1]).all()                                              # the other side is not touched
    assert value(past.match("1", "2", LEAGUE, day), "gone") is None                           # no line-up: unknown, not "nobody missing"


def test_possible_elevens_hold_only_players_who_really_started():
    games, day = season()
    ev = with_players(games)
    last = [g for g in games if "1" in g[2:4]][-1]
    ev.elevens[last[0], "1"] = _squad("1", [("1p9", "1p12")])
    past = learned(games, ev)
    found = I.scenarios(past, "1")
    assert sum(p for p, _ in found) == pytest.approx(1) and len(found) == 2 and found[0][0] < 1
    assert I.scenarios(past, "1", ["1p9"]) and all("1p9" not in ids and len(set(ids)) == 11 for _, ids in I.scenarios(past, "1", ["1p9"]))
    known = {i for ids, _ in past.used["1"] for i in ids}
    assert all(set(ids) <= known for _, ids in found) and I.scenarios(past, "nobody") == []
    x, seen, options = I.expected(past, "1", "2", LEAGUE, day, (None, _squad("2")))
    assert options == (2, 1) and 0 < x[I.AT["scorer_gone"], 0] < 1 and seen[I.AT["gone"], 0]    # the mean of both possible elevens
    assert not seen[I.AT["shape_new"], 0]                                                      # a formation is not guessed


def test_rest_and_congestion_count_only_played_matches():
    games, day = season()
    extra = [("x1", day - 5, "1", "7", 0, 0, 2, None), ("x2", day - 3, "8", "1", 0, 0, 2, None)]
    got = learned(sorted(games + extra, key=lambda g: g[1])).match("1", "2", LEAGUE, day)
    assert value(got, "short") == 1 and value(got, "in7") == 2 and value(got, "midweek") == 1
    assert value(learned(games).match("1", "2", LEAGUE, day), "short") == 0


def test_the_table_measures_what_can_still_be_reached():
    table, day = I.Table(), 100.
    for r in range(16):                                                                       # ten sides, 18 rounds: team 0 wins all, team 9 loses all
        for i in range(5):
            home, away = str((r + i) % 10), str((r - i - 1) % 10)
            hg, ag = (2, 0) if home == "0" or away == "9" else (0, 2) if away == "0" or home == "9" else (1, 1)
            table.add(day, home, away, hg, ag)
        day += 7
    top, drop, dead = table.place("0", day)
    assert top == 0 and drop > 0 and table.place("9", day)[0] > 1 and table.place("0", day + 60) is None and table.place("nobody", day) is None


def test_a_second_leg_knows_the_lead_of_both_sides():
    games, day = season()
    cup = [(f"c{i}", day - 40 + i, f"a{i}", f"b{i}", 2, 0, 5, None) for i in range(8)] + [("leg1", day - 10, "2", "1", 3, 1, 5, None)]
    got = learned(sorted(games + cup, key=lambda g: g[1])).match("1", "2", 5, day)
    assert value(got, "cup") == 1 and value(got, "leg2") == 1 and value(got, "aggregate") == -2 and value(got, "aggregate", 1) == 2
    assert value(got, "to_top") is None and value(learned(games).match("1", "2", LEAGUE, day), "leg2") is None


def test_both_sides_share_one_set_of_coefficients():
    x = np.arange(2*I.WIDTH*2, dtype=float).reshape(2, I.WIDTH, 2)
    home, away = I.own_and_other(x, (0, 3))
    assert (home[:, :2] == x[:, [0, 3], 0]).all() and (home[:, 2:] == x[:, [0, 3], 1]).all() and (away[:, :2] == home[:, 2:]).all()


def test_nothing_received_after_the_cutoff_is_read(tmp_path):
    import json
    from datetime import datetime, timezone
    folder = tmp_path / "v47_pro_five/v51/cache_live"
    folder.mkdir(parents=True)
    ids = [str(n) for n in range(11)]
    for fid, at in (("1", "2027-01-01T10:00:00+00:00"), ("2", "2027-01-02T10:00:00+00:00")):
        (folder / f"lineup_{fid}.json").write_text(json.dumps({"fetched_at_utc": at, "teams": {"7": {"ids": ids, "formation": "4-4-2"}}}))
        (folder / f"stats_{fid}.json").write_text(json.dumps({"fetched_at_utc": at, "teams": {s: {"xg": 1.2, "shots_on_target": 4, "possession": .5} for s in ("home", "away")}, "players": {}}))
    cut = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)
    assert set(I.Evidence(tmp_path, cut).elevens) == {("1", "7")} and set(I.Evidence(tmp_path, cut).stats) == {"1"} and len(I.Evidence(tmp_path).stats) == 2


def test_coach_bench_and_ground_are_kept_without_a_request(tmp_path):
    """The batch answer always held them. They were thrown away."""
    import json
    from datetime import datetime, timezone
    from types import SimpleNamespace
    import v51_sources as S
    side = lambda t: {"team": {"id": t}, "formation": "4-4-2", "coach": {"id": 90 + t, "name": f"Coach {t}"}, "startXI": [{"player": {"id": 100*t + n, "name": "x"}} for n in range(11)],   # noqa: E731
                      "substitutes": [{"player": {"id": 100*t + 50 + n, "name": "y"}} for n in range(3)] + [{"player": None}]}
    item = {"fixture": {"id": 5, "status": {"short": "FT"}, "venue": {"id": 7, "name": "Ground", "city": "Town"}}, "teams": {"home": {"id": 1}, "away": {"id": 2}}, "league": {"round": "Final"},
            "lineups": [side(1), side(2)], "statistics": [], "players": []}
    got = S._match_context(item)
    assert got == {"coach": {"1": ["91", "Coach 1"], "2": ["92", "Coach 2"]}, "bench": {"1": ["150", "151", "152"], "2": ["250", "251", "252"]}, "venue": ["7", "Ground", "Town"], "round": "Final"}
    assert S._match_context({"lineups": [None], "fixture": None}) == {} == S._match_context({})
    now = datetime(2027, 1, 1, tzinfo=timezone.utc)
    api = SimpleNamespace(ready=True, PROVIDER="api_football", calls=0, get=lambda path, params, max_age: [item], last={"outcome": "usable"})
    S.fixture_details(tmp_path, api, ["5"], now)
    saved = json.loads(next(tmp_path.rglob("stats_5.json")).read_text())
    assert saved["context"] == got and set(I.Evidence(tmp_path).elevens) == {("5", "1"), ("5", "2")}
