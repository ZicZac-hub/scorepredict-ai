"""The model alone, without any stored data."""
from datetime import datetime, timedelta, timezone
import itertools
import json
from pathlib import Path
import sys

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import v69_model as N                                                          # noqa: E402

GOLDEN = json.loads((HERE/"v69_golden_tables.json").read_text(encoding="utf-8"))
AT = datetime(2027, 1, 1, 13, tzinfo=timezone.utc)                             # midnight in Sydney at the start of 2 January


def quote(score, odds, book="Bet365", hours=1):
    return {"bookmaker": book, "observed_at_utc": (AT - timedelta(hours=hours)).isoformat(), "decimal_odds": odds, "score": list(score)}


def every_score(odds=6., **more):
    return [quote((h, a), odds, **more) for h in range(6) for a in range(6)]


def season(teams=8, rounds=40, start=1_700_000_000):
    """A made-up league, two matches a day."""
    rng, rows, n = np.random.default_rng(69), [], 0
    for r in range(rounds):
        order = rng.permutation(teams)
        for i in range(0, teams, 2):
            n += 1
            kickoff = start + 86400*(3*r + i//4)
            rows.append((kickoff + 7200, kickoff, n, int(order[i]) + 1, int(order[i + 1]) + 1, int(rng.poisson(1.5)), int(rng.poisson(1.1)), 39))
    return rows


@pytest.mark.parametrize("row", GOLDEN, ids=lambda r: r["day"])
def test_the_saved_tables_and_lines_come_out_again(row):
    q, _ = N.score_tables(row["inputs"], N.settings())
    p, c = N.top_scores(q)
    for m in (0, 1):
        assert [f"{x//10}-{x % 10}" for x in c[m][:5]] == [s for s, _ in row["top"][m]]
        assert p[m][:5] == pytest.approx([v for _, v in row["top"][m]], abs=1e-8)
    got = N.five_lines(q[0], q[1])
    assert [[f"{s[0]}-{s[1]}", f"{t[0]}-{t[1]}"] for s, t, _ in got] == [x[:2] for x in row["lines"]]
    assert [v for _, _, v in got] == pytest.approx([x[2] for x in row["lines"]], abs=1e-8)


def test_every_table_is_a_distribution_and_the_average_is_plain():
    q, four = N.score_tables([x for r in GOLDEN for x in r["inputs"]], N.settings())
    assert len(four) == 4 and np.allclose(q, sum(four.values())/4) and (q >= 0).all() and np.allclose(q.sum((1, 2)), 1)


def test_five_different_lines_are_the_five_likeliest_of_all():
    q, _ = N.score_tables(GOLDEN[0]["inputs"], N.settings())
    got = N.five_lines(q[0], q[1])
    brute = sorted((q[0][s]*q[1][t] for s in itertools.product(range(10), repeat=2) for t in itertools.product(range(10), repeat=2)), reverse=True)[:5]
    assert len({(s, t) for s, t, _ in got}) == 5 and [v for _, _, v in got] == pytest.approx(brute)


def test_the_best_pair_is_found_without_a_shortlist_and_has_four_teams():
    q, _ = N.score_tables([x for r in GOLDEN for x in r["inputs"]], N.settings())
    home, away = [1, 3, 5, 7, 9, 11, 13, 1, 17, 19][:len(q)], [2, 4, 6, 8, 10, 12, 14, 16, 18, 20][:len(q)]
    a, b, c = N.ranked_pairs(q, home, away)
    fair = {(i, j): sum(v for _, _, v in N.five_lines(q[i], q[j])) for i, j in itertools.combinations(range(len(q)), 2) if len({home[i], away[i], home[j], away[j]}) == 4}
    assert len(a) == len(fair) and c[0] == pytest.approx(max(fair.values())) and fair[int(a[0]), int(b[0])] == pytest.approx(c[0])
    assert all(len({home[i], away[i], home[j], away[j]}) == 4 for i, j in zip(a, b))


def test_a_result_that_arrives_after_the_lock_changes_nothing():
    rows = season()
    kickoff = rows[-1][1] + 3*86400
    lock = N.midnight(N.match_day(kickoff))
    ask = [(kickoff, 9999, 1, 2, 39)]
    before = N.walk(rows, ask, lock)[9999]
    late = [(lock + 60, lock - 7200, 5000, 1, 3, 9, 0, 39)]
    assert N.walk(rows + late, ask, lock)[9999] == before
    early = [(lock - 60, lock - 7200, 5000, 1, 3, 9, 0, 39)]
    assert N.walk(rows + early, ask, lock)[9999] != before


def test_an_early_lock_knows_less_than_midnight():
    rows = season()
    kickoff = rows[-1][1] + 3*86400
    lock = N.midnight(N.match_day(kickoff))
    ask, between = [(kickoff, 9999, 1, 2, 39)], [(lock - 1800, lock - 9000, 5000, 1, 3, 9, 0, 39)]
    assert N.walk(rows + between, ask, lock - 3600)[9999] == N.walk(rows, ask, lock - 3600)[9999] != N.walk(rows + between, ask, lock)[9999]


def test_midnight_is_sydneys_on_both_sides_of_daylight_saving():
    for day, utc in (("2027-01-02", "2027-01-01T13:00"), ("2027-04-04", "2027-04-03T13:00"), ("2027-04-05", "2027-04-04T14:00"), ("2027-10-04", "2027-10-03T13:00")):
        assert N.midnight(day) == datetime.fromisoformat(utc).replace(tzinfo=timezone.utc).timestamp(), day


def test_the_newest_list_decides_and_old_lists_do_not_count():
    old, new = every_score(6., hours=5), [quote((0, 0), 7., hours=1)]
    got = N.newest_lists(old + new, AT, timedelta(hours=12))
    assert got["Bet365"][1] == {(0, 0): 7.}
    assert N.newest_lists(old, AT, timedelta(hours=4)) == {} and N.newest_lists([quote((0, 0), 7., hours=-1)], AT) == {}
    assert N.newest_lists([quote((0, 0), bad) for bad in (1., 0., float("nan"), None)], AT) == {}


def test_a_card_needs_all_five_lines_at_one_bookmaker_you_use():
    q, _ = N.score_tables(GOLDEN[0]["inputs"], N.settings())
    lines = N.five_lines(q[0], q[1])
    full, other = N.newest_lists(every_score(), AT), N.newest_lists(every_score(book="BetVictor"), AT)
    got = N.offer(lines, full, full)
    assert got["bookmaker"] == "Bet365" and got["odds"] == [36.]*5 and got["needs"] == pytest.approx(5/36)
    assert N.offer(lines, full, other) is None                                 # never one leg here and one there
    assert N.offer(lines, other, other, {"Bet365"}) is None
    gap = N.newest_lists([x for x in every_score() if tuple(x["score"]) != lines[4][0]], AT)
    assert N.offer(lines, gap, full) is None


def test_the_card_is_the_likeliest_pair_with_odds_and_the_best_of_all_is_kept_beside_it():
    q, _ = N.score_tables([x for r in GOLDEN[:3] for x in r["inputs"]], N.settings())
    n = len(q)
    home, away, ko = list(range(1, n + 1)), list(range(101, 101 + n)), [AT.timestamp() + 7200 + i for i in range(n)]
    a, b, c = N.ranked_pairs(q, home, away)
    with_odds = set(range(n)) - {int(a[0])}
    lists = [N.newest_lists(every_score(), AT) if i in with_odds else {} for i in range(n)]
    card, top = N.choose(q, home, away, ko, lists, {"Bet365"}, AT.timestamp())
    want = next(v for x, y, v in zip(a, b, c) if {int(x), int(y)} <= with_odds)
    assert card["chance"] == pytest.approx(want) and top["chance"] == pytest.approx(c[0]) and card["offer"] and top["offer"] is None
    assert N.choose(q, home, away, ko, [{}]*n, None, AT.timestamp())[0] is None
    assert N.choose(q[:3], home[:3], away[:3], ko[:3], lists[:3]) == (None, None)
    assert N.choose(q, home, away, [AT.timestamp() + 1800]*n, lists, None, AT.timestamp()) == (None, None)      # within an hour of the lock


def test_only_both_scores_on_the_same_line_win():
    lines = [((0, 0), (1, 0), .1), ((1, 0), (0, 0), .1)]
    assert N.grade(lines, (0, 0), (1, 0)) and not N.grade(lines, (0, 0), (0, 0))


@pytest.mark.parametrize("country, league, fid, good", [("England", "Premier League", 39, True), ("England", "FA Cup", 45, False), ("World", "Friendlies Clubs", 667, False),
                                                       ("Brazil", "Copa do Brasil U20", 1, False), ("England", "FA WSL", 44, False), ("Spain", None, 7, False)])
def test_only_named_senior_leagues_count(country, league, fid, good):
    assert N.senior(country, league, fid) is good


def test_a_team_listed_twice_within_two_days_is_doubtful():
    t = AT.timestamp()
    listed = [(1, t, 10, 11, "NS"), (2, t + 86400, 12, 10, "NS"), (3, t + 86400, 20, 11, "PST")]
    assert N.doubtful((1, t, 10, 11), listed) and not N.doubtful((1, t, 10, 11), listed[:1] + listed[2:])
