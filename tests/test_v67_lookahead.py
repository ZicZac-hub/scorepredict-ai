"""No fact counts before it arrived, in any replay, fit or table. Each test changes something from the future of a forecast and
finds the forecast unchanged, and then shows that a later forecast does use it."""
from datetime import timedelta
import json
import sys
from types import SimpleNamespace

import numpy as np
import pytest

import v67_config as C
import v67_football as F
import v67_select as S
from test_v67_repair import past, scored
from v67_world import DAY, MIDNIGHT, NAMING, REPO, feed, prices, put, results, settings, world

sys.path.insert(0, str(REPO / "research" / "v67"))
import replay as Y                                          # noqa: E402
import study as T                                           # noqa: E402

HOUR, DAYS = 3600, 86400


def asked(t, fid=901, home=1, away=4):
    return (t + Y.KNOWN_AFTER, t, fid, home, away, 1, 1, 1, None, None)


def said(rows, start, fid=901, **how):
    how = {"extra": {}, "batch": 0, **how}
    return next(x[1:] for x in Y.walk_features("nowhere", sorted(rows, key=lambda r: (r[1], r[2])), start, **how) if x[0][2] == fid)


# ------------------------------------------------------------------ one walk, one late fact at a time

LOW, HIGH = (.2, .1, 1., 0.), (4.5, 3.9, 14., 12.)


@pytest.mark.parametrize("batch", [0, 6*HOUR])
def test_expected_goals_that_arrive_three_days_late(batch):
    rows, t = past()
    rows.append((t + Y.KNOWN_AFTER, t, 900, 1, 2, 2, 1, 1, None, None))
    log = lambda x: {"900": [(t + 3*DAYS, x)]}                                                              # noqa: E731
    soon, later = [*rows, asked(t + 2*DAYS)], [*rows, asked(t + 5*DAYS)]
    without = said(soon, t, batch=batch)
    assert said(soon, t, extra=log(LOW), batch=batch) == without == said(soon, t, extra=log(HIGH), batch=batch)
    assert said(later, t, extra=log(LOW), batch=batch) != said(later, t, extra=log(HIGH), batch=batch) != said(later, t, batch=batch)
    assert said(soon, t, extra=log(HIGH), batch=batch, receipts=False) != without                      # the rule that was replaced: this test can fail


def test_revised_shots_count_from_their_own_receipt():
    rows, t = past()
    rows.append((t + Y.KNOWN_AFTER, t, 900, 1, 2, 2, 1, 1, None, None))
    first = [(t + 2*HOUR, LOW)]
    for days, same in ((3, True), (5, False)):
        one, two = (said([*rows, asked(t + days*DAYS)], t, extra={"900": x}) for x in (first, [*first, (t + 4*DAYS, HIGH)]))
        assert (one == two) is same


def test_a_corrected_result_counts_from_its_own_receipt_and_the_first_one_until_then():
    rows, t = past()
    final, was = (t + 4*DAYS, t, 900, 1, 2, 0, 5, 1, None, None), (t + Y.KNOWN_AFTER, t, 900, 1, 2, 3, 0, 1, None, None)
    plain = lambda r: said([*rows, r, asked(t + 2*DAYS)], t)                                                 # noqa: E731
    assert said([*rows, final, asked(t + 2*DAYS)], t, before=[was]) == plain(was) != plain(scored(was, 0, 5))
    after = said([*rows, final, asked(t + 6*DAYS)], t, before=[was])
    assert after == said([*rows, scored(was, 0, 5), asked(t + 6*DAYS)], t)                                   # the first score has left no trace


def test_a_team_sheet_counts_from_its_own_receipt():
    rows, t = past()

    class Sheets:
        def __init__(self, at):
            self.eleven = "new" if at >= t + DAYS else "old"

        def learn(self, r, expected):
            pass

        def before(self, r):
            return self.eleven
    how = {"watch": Sheets, "sheets": [t + DAYS]}
    assert said([*rows, asked(t + DAYS - HOUR)], t, **how)[2] == "old" and said([*rows, asked(t + 2*DAYS)], t, **how)[2] == "new"


def test_a_late_fact_is_never_taken_in_before_its_batch():
    rows, t = past()
    rows.append((t + Y.KNOWN_AFTER, t, 900, 1, 2, 2, 1, 1, None, None))
    edge = np.ceil((t + 2*DAYS)/Y.BATCH)*Y.BATCH
    log = {"900": [(edge + 1, HIGH)]}                                       # one second after a batch closed: seen from the next one on
    for hours, same in ((1.5, True), (5, True), (8, False)):
        rows_ = [*rows, asked(edge + hours*HOUR)]
        assert (said(rows_, t, extra=log, batch=Y.BATCH) == said(rows_, t, batch=Y.BATCH)) is same


def test_the_weekly_tables_of_an_early_monday_match_are_those_of_the_week_before():
    """Before, a match at half past midnight used tables that already held results of the last hour before it."""
    monday = C.midnight("2026-11-02").timestamp()
    rows, last = past()
    move = monday - 2*DAYS - last
    rows = [(r[0] + move, r[1] + move, *r[2:]) for r in rows]
    just = (monday - 60, monday - 60 - 2*HOUR, 900, 1, 2, 8, 0, 1, None, None)
    early, midday = asked(monday + 1800, 901), asked(monday + 12*HOUR, 902)
    table = lambda r: Y.walk_tables(sorted([*rows, r, early, midday], key=lambda r: (r[1], r[2])), C.midnight("2026-10-12").timestamp())       # noqa: E731
    a, b = table(just), table(scored(just, 0, 8))
    assert a[901] == b[901] and a[902] != b[902]


# ------------------------------------------------------------------ the whole chain: features, tables, every month's fit, forecast

CUT = C.utc("2026-12-02T00:00:00Z")


def archive(root, change=()):
    """A season of a made-up league with measured statistics that arrived three hours after each match. ``change``: what else came."""
    settings(root)
    games = results(root, NAMING)
    rng = np.random.default_rng(5)
    for i, g in enumerate(games):
        at = C.utc(g[1]) + timedelta(hours=3)
        rec = {"key": f"stats_{g[0]}", "fetched_at_utc": at.isoformat(), "teams": {s: {"xg": round(float(rng.gamma(3, .5)), 2), "shots_on_target": float(rng.integers(1, 9))} for s in ("home", "away")}, "players": {}}
        put(root / f"v47_pro_five/v51/cache_live/stats_{g[0]}.json", rec)
    game = next(g for g in games if C.utc(g[1]) > CUT - timedelta(days=9))
    path = root / f"v47_pro_five/v51/cache_live/stats_{game[0]}.json"
    if "late statistic" in change:
        old = json.loads(path.read_text())
        put(path, {**old, "fetched_at_utc": (CUT + timedelta(days=2)).isoformat(), "teams": {s: {"xg": 4.8, "shots_on_target": 15.} for s in ("home", "away")}, "versions": [{k: old[k] for k in ("fetched_at_utc", "teams")}]})
    if "late correction" in change:
        league = root / "v47_pro_five/v51/cache_live/league_1_2026.json"
        doc = json.loads(league.read_text())
        doc["seen"] = {game[0]: (C.utc(game[1]) + timedelta(hours=4)).isoformat()}
        put(league, doc)
        put(root / "zz_agents/v66/raw" / f"{game[1][:10]}-20261204T000000000000.json", {"date": game[1][:10], "provider": "API-Football", "fetched_at_utc": (CUT + timedelta(days=2)).isoformat(), "fixtures": [
            {"fixture_id": game[0], "kickoff_utc": game[1], "home_team_id": game[2], "away_team_id": game[3], "home_team": "H", "away_team": "A", "league": "First", "league_id": 1, "country": "T", "season": 2026, "status": "FT", "regulation_score": {"home": 7, "away": 7}}]})
    if "another December" in change:
        league = root / "v47_pro_five/v51/cache_live/league_1_2026.json"
        doc = json.loads(league.read_text())
        doc["games"] = [[*g[:4], 5, 0, g[6]] if C.utc(g[1]) >= CUT - timedelta(hours=2) else g for g in doc["games"]]
        put(league, doc)
    return root


def chain(root, work, **how):
    Y._marks.clear()
    foot = Y.Football(root, work, **how)
    return foot, foot.forecast()


@pytest.fixture(scope="module")
def plain(tmp_path_factory):
    base = tmp_path_factory.mktemp("plain")
    root = archive(base / "data")
    return root, base / "work", chain(root, base / "work")


@pytest.mark.parametrize("change", ["late statistic", "late correction", "another December"])
def test_nothing_that_came_later_moves_any_earlier_step(tmp_path, plain, change):
    _, _, (a, before) = plain
    b, after = chain(archive(tmp_path / "data", [change]), tmp_path / "work")
    assert [r[2] for r in a.rows] == [r[2] for r in b.rows]
    early = a.t - Y.FROZEN <= CUT.timestamp()
    assert early.sum() > 100 and np.array_equal(a.D[early], b.D[early]) and np.array_equal(a.old[early], b.old[early]) and np.array_equal(before[early], after[early], equal_nan=True)
    assert not np.array_equal(a.D[~early], b.D[~early])                               # and later forecasts do use it


def test_with_and_without_saved_steps_the_answer_is_the_same_and_new_data_is_noticed(plain, tmp_path):
    root, work, (a, before) = plain
    b, again = chain(root, work)                                                      # everything from the saved steps
    assert np.array_equal(a.D, b.D) and np.array_equal(before, again, equal_nan=True)
    here = archive(tmp_path / "data")
    c, _ = chain(here, tmp_path / "work")
    assert np.array_equal(a.D, c.D)
    archive(here, ["late statistic"])                                                 # the same work folder, newer data
    d, _ = chain(here, tmp_path / "work")
    assert not np.array_equal(c.D, d.D)
    e, _ = chain(here, tmp_path / "work", name="reconstructed", receipts=False)       # another rule never reads this one's steps
    assert not np.array_equal(d.D, e.D)


def test_a_reconstruction_is_not_the_replay(plain):
    root, work, (a, _) = plain
    b, _ = chain(root, work, name="reconstructed", receipts=False)
    assert a.D.shape == b.D.shape


def test_the_other_walks_of_the_study_keep_the_same_rule(plain, tmp_path):
    pytest.importorskip("scipy")                                                      # the running engine has none. The repository's own check installs it
    import repair as Z
    root, _, (a, _) = plain
    b, _ = chain(archive(tmp_path / "data", ["late statistic", "late correction"]), tmp_path / "work")
    early = a.t - Y.FROZEN <= CUT.timestamp()
    elo = [T.elo(f)[early] for f in (a, b)]
    assert np.array_equal(*elo, equal_nan=True)
    out = []
    for where, foot in ((root, a), (tmp_path / "data", b)):
        args, got = SimpleNamespace(root=where, work=tmp_path / where.parent.name), {}
        keep, Z.gain = Z.gain, lambda *x, **k: None
        real = Y.kept

        def spy(path, make, *x, **k):
            got[path.name] = real(path, make, *x, **k)
            return got[path.name]
        Y.kept = spy
        try:
            Z.new_facts(args, foot, foot.forecast(), {r[2] for r in foot.rows})
        finally:
            Z.gain, Y.kept = keep, real
        out.append(got["new_facts.pkl"])
    ids = [r[2] for r, ok in zip(a.rows, early) if ok]
    assert all(out[0][i] == out[1][i] for i in ids) and any(out[0][i] != out[1][i] for i in out[0] if i not in set(ids))


# ------------------------------------------------------------------ the running engine at an earlier cutoff

def named_at(root, at=NAMING):
    s = C.settings(root)
    made, why = S.name_pair(root, DAY, F.Football(root, at, s["football"]), s, lambda: at)
    assert why is None
    return {k: v for k, v in made[0].items() if k not in ("sha256", "grids_sha256")}, made[1]["matches"]


@pytest.mark.parametrize("what", ["price", "result", "statistic", "line-up", "absence", "fixture list"])
def test_nothing_between_the_naming_and_midnight_reaches_the_naming(tmp_path, what):
    rows, between = world(tmp_path), NAMING + timedelta(hours=9)
    before = named_at(tmp_path)
    first = rows[0]
    if what == "price":
        for r in rows:
            prices(tmp_path, r, between, rates=(3.3, .3))
    elif what == "result":
        done = {**first, "fixture_id": "77", "kickoff_utc": (NAMING - timedelta(hours=2)).isoformat(), "status": "FT", "regulation_score": {"home": 9, "away": 0}}
        put(tmp_path / "zz_agents/v66/raw" / f"{NAMING.date()}-{between.strftime('%Y%m%dT%H%M%S%f')}.json", {"date": str(NAMING.date()), "provider": "API-Football", "fetched_at_utc": between.isoformat(), "fixtures": [done]})
    elif what == "statistic":
        put(tmp_path / "v47_pro_five/v51/cache_live/stats_550.json", {"key": "stats_550", "fetched_at_utc": between.isoformat(), "teams": {s: {"xg": 6., "shots_on_target": 20.} for s in ("home", "away")}})
    elif what in ("line-up", "absence"):
        part, body = ("lineups", {"teams": {}, "source": "api_football"}) if what == "line-up" else ("injuries", {"teams": {}, "rows": 0})
        import v67_collect as Q
        Q.keep_part(tmp_path, part, S.wide(S.day_list(tmp_path, NAMING, DAY)[0][0]), body, between)
    else:
        feed(tmp_path, [{**r, "status": "PST"} for r in rows], between)
    assert named_at(tmp_path) == before


def test_a_later_naming_does_use_newer_prices(tmp_path):
    rows, between = world(tmp_path), NAMING + timedelta(minutes=30)
    before = named_at(tmp_path)
    for r in rows:
        prices(tmp_path, r, between, spread=.1)
    assert named_at(tmp_path, between + timedelta(minutes=1))[1] != before[1]


# ------------------------------------------------------------------ whole days with the engine's clock set back

def whole(tmp_path, change=None):
    import asof
    root = tmp_path / "data"
    rows = world(root)
    feed(root, rows, MIDNIGHT - timedelta(minutes=30))
    for r in rows:
        prices(root, r, MIDNIGHT - timedelta(minutes=12))
    if change:
        change(root, rows)
    place = asof.stage(root, tmp_path / "work", C.settings(root)["football"]["coefficients"])
    asof.played(place, NAMING - timedelta(minutes=30), MIDNIGHT + timedelta(hours=30), say=lambda *x: None)
    return root, rows, place


def test_a_replayed_day_is_the_engines_own_day(tmp_path):
    root, rows, place = whole(tmp_path)
    named, rec = S.nomination(place, DAY), S.decision(place, DAY)
    assert rec["route"] == "named" and rec["nomination"] == named["sha256"] and S.valid(rec) and C.utc(named["made"]) < MIDNIGHT - timedelta(hours=20) and C.utc(rec["issued"]) >= MIDNIGHT
    assert not (root / "v67/decisions").exists() and not (root / "v67/nominations").exists()              # the archive is not touched
    import v67_tracks as Tr
    assert all(Tr.saved(place, DAY, t) for t in Tr.TRACKS) and C.FIRST_DAY == "2026-12-30" and set(C.STAGES) == {"T-120", "T-60", "T-30", "T-25"}


def test_the_naming_of_a_replayed_day_knows_nothing_of_the_evening_after_it(tmp_path):
    def later(root, rows):
        between = NAMING + timedelta(hours=12)
        for r in rows:
            prices(root, r, between, spread=.3)
        for n in range(1, 40):
            put(root / f"v47_pro_five/v51/cache_live/stats_{500 + n}.json", {"key": f"stats_{500 + n}", "fetched_at_utc": between.isoformat(), "teams": {s: {"xg": 5.5, "shots_on_target": 19.} for s in ("home", "away")}})
    a, b = whole(tmp_path / "a")[2], whole(tmp_path / "b", later)[2]
    names = [S.nomination(x, DAY) for x in (a, b)]
    assert names[0]["pair"] == names[1]["pair"] and names[0]["coverage"] == names[1]["coverage"] and names[0]["training"] == names[1]["training"]
    grids = [C.read(S.path_of(x, "selections", DAY))["matches"] for x in (a, b)]
    assert [m["football"] for m in grids[0]] == [m["football"] for m in grids[1]]
    locks = [S.decision(x, DAY)["matches"][0]["football"]["rates"] for x in (a, b)]
    assert locks[0] != locks[1]                                                        # and the lock does know it


def test_a_replayed_day_withdraws_a_match_only_when_it_was_called_off(tmp_path):
    off = {}

    def called_off(root, rows):
        off["at"] = MIDNIGHT - timedelta(hours=8)
        feed(root, [{**r, "status": "PST"} if int(r["fixture_id"]) < 106 else r for r in rows], off["at"])
    _, _, place = whole(tmp_path, called_off)
    rec, gone = S.nomination(place, DAY), S.withdrawn(place, DAY)
    hit = any(int(f["fixture_id"]) < 106 for f in rec["pair"])                         # it was named while everything was fine
    assert bool(gone) == hit and (not hit or C.utc(gone["at"]) >= off["at"] and "called off" in gone["why"])
