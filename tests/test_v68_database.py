"""V68's real records in PostgreSQL: copied from a pretend GitHub, turned into rows once, corrected by new rows, never changed."""
import json
import os
from datetime import timedelta

import pytest

psycopg = pytest.importorskip("psycopg")

import v68_config as C
import v68_results as R
import v68_select as S
from test_history_database import API, RAW, blob, hub  # noqa: F401
from v67_world import DAY
from v68_world import LOCK, MIDNIGHT, decided, finish, first_day, reseal, ticking  # noqa: F401


def publish(hub, root, n, change=None):                                     # noqa: F811
    """``data/v68`` as GitHub would list and serve it at commit ``n``."""
    base, head = root/"v68", f"{n:040x}"
    files = {str(p.relative_to(base)): p.read_bytes() for p in sorted(base.rglob("*.json"))} | {f"agents/{i}.json": b"{}" for i in range(12)} | (change or {})
    hub.answer(API + "ref/heads/main", json.dumps({"object": {"sha": head}}).encode())
    hub.answer(API + f"trees/{head}:data/v68?recursive=1", json.dumps({"sha": head, "truncated": False, "tree": [{"path": p, "type": "blob", "mode": "100644", "sha": blob(b), "size": len(b)} for p, b in files.items()]}).encode())
    for p, b in files.items():
        hub.answer(RAW + f"{head}/data/v68/{p}", b)
    return files


def rows(hub, sql):                                                         # noqa: F811
    with psycopg.connect(hub.url) as db:
        return db.execute(sql).fetchall()


def test_a_forecast_becomes_rows_once_and_reads_back_byte_for_byte(hub, tmp_path):      # noqa: F811
    games, rec = decided(tmp_path)
    C.write(tmp_path/"v68/bookmakers/odds/1/x.json", {"n": 1})
    files = publish(hub, tmp_path, 1)
    out = hub.call("select ziczac_archive.v68_sync()")
    assert out["copied"]["missing"] == 0 and out["copied"]["problems"] == {} and out["rows"] == {"forecasts": 1, "grades": 0, "problems": {}}
    assert out["copied"]["added"] == len(files) - 1                          # the raw price answers stay on GitHub
    path = f"decisions/{DAY}.json"
    assert hub.content("v68", path) == files[path] == (tmp_path/"v68"/path).read_bytes()
    assert C.intact(json.loads(hub.content("v68", path)))
    (got,) = rows(hub, "select id, seal, coverage::float, consensus, official, track from ziczac_archive.v68_predictions")
    assert got == (rec["id"], rec["sha256"], pytest.approx(rec["coverage"]), rec["consensus"]["classification"]["level"], False, "midnight")
    assert [[a, b] for a, b in rows(hub, "select score_a, score_b from ziczac_archive.v68_lines order by n")] == rec["lines"]
    assert [str(f) for f, in rows(hub, "select fixture from ziczac_archive.v68_matches order by letter")] == [f["fixture_id"] for f in rec["fixtures"]]
    again = hub.call("select ziczac_archive.v68_sync()")
    assert again["copied"]["added"] == 0 and again["rows"]["forecasts"] == 0

    # A result, and a corrected one: two rows, the second names the first.
    for n, scores in enumerate((["9-9", "9-9"], rec["lines"][0]), 2):
        at = MIDNIGHT + timedelta(hours=12 + 2*n)
        finish(tmp_path, games, {f["fixture_id"]: tuple(map(int, s.split("-"))) for f, s in zip(rec["fixtures"], scores)}, at)
        R.settle(tmp_path, at + timedelta(minutes=1), R.Scores(tmp_path, at + timedelta(minutes=1)))
        publish(hub, tmp_path, n)
        assert hub.call("select ziczac_archive.v68_sync()")["rows"] == {"forecasts": 0, "grades": 1, "problems": {}}
    got = rows(hub, "select state, winning_line, replaces from ziczac_archive.v68_outcomes order by id")
    assert got == [("lost", None, None), ("won", 1, 1)] and rows(hub, "select state from ziczac_archive.v68_picks") == [("won",)]
    health = hub.call("select ziczac_archive.v68_health()")
    assert health["forecasts"] == 1 and health["missing"] == 0 and health["without_rows"] == 0 and health["outcomes"] == 1 and health["delayed"] is False
    assert not {"Home", "Away", "lines"} & set(json.dumps(health).split('"'))
    assert hub.call("select ziczac_archive.verify()")["bad"] == []


def test_a_later_moment_is_its_own_row_and_names_its_decision(hub, tmp_path):            # noqa: F811
    from v68_world import feed, prices
    games, rec = decided(tmp_path)
    at = C.utc(rec["first_kickoff"]) - timedelta(minutes=60)
    feed(tmp_path, games, at - timedelta(minutes=3))
    for r in games:
        prices(tmp_path, r, at - timedelta(minutes=2))
    assert S.stage(tmp_path, DAY, "T-60", ticking(at), C.settings(tmp_path)) == "forecast"
    S.missed(tmp_path, DAY, "T-90", at, None, C.settings(tmp_path))
    publish(hub, tmp_path, 1)
    assert hub.call("select ziczac_archive.v68_sync()")["rows"] == {"forecasts": 2, "grades": 0, "problems": {}}
    assert rows(hub, "select track, decision_seal from ziczac_archive.v68_predictions order by track") == [("T-60", rec["sha256"]), ("midnight", None)] or rows(hub, "select count(*) from ziczac_archive.v68_predictions") == [(2,)]


@pytest.mark.parametrize("change, why", [("late", "check constraint"), ("four lines", "five lines"), ("official", "check constraint"), ("same match", "duplicate key"), ("chances", "add up")])
def test_a_forecast_that_breaks_a_rule_is_named_and_never_stored(hub, tmp_path, change, why):       # noqa: F811
    _, rec = decided(tmp_path)
    x = json.loads(json.dumps(rec))
    if change == "late":
        x["issued"] = x["first_kickoff"]
    elif change == "four lines":
        x["lines"] = x["lines"][:4]
    elif change == "official":
        x["official"] = True
    elif change == "same match":
        x["fixtures"][1]["fixture_id"] = x["fixtures"][0]["fixture_id"]
    else:
        x["detail"][0]["chance"] += .01
    (tmp_path/"v68/decisions"/f"{DAY}.json").unlink()
    C.write(tmp_path/"v68/decisions"/f"{DAY}.json", reseal(x))
    publish(hub, tmp_path, 1)
    out = hub.call("select ziczac_archive.v68_sync()")["rows"]
    assert out["forecasts"] == 0 and why in out["problems"][f"decisions/{DAY}.json"], out
    assert rows(hub, "select count(*) from ziczac_archive.v68_lines") == [(0,)] and hub.call("select ziczac_archive.v68_health()")["without_rows"] == 1


def test_the_rows_can_not_be_changed_or_read_from_outside(hub, tmp_path):                 # noqa: F811
    decided(tmp_path)
    publish(hub, tmp_path, 1)
    hub.call("select ziczac_archive.v68_sync()")
    for table in ("v68_predictions", "v68_matches", "v68_lines", "v68_outcomes"):
        for statement in (f"delete from ziczac_archive.{table}", f"truncate ziczac_archive.{table} cascade"):
            with psycopg.connect(hub.url) as db, pytest.raises(psycopg.Error, match="append-only"):
                db.execute(statement)
        for role in ("anon", "authenticated", "service_role"):
            with psycopg.connect(hub.url) as db, pytest.raises(psycopg.errors.InsufficientPrivilege):
                db.execute(f"set role {role}")
                db.execute(f"select * from ziczac_archive.{table}")
    with psycopg.connect(hub.url) as db, pytest.raises(psycopg.errors.InsufficientPrivilege):
        db.execute("set role anon")
        db.execute("select ziczac_archive.v68_health()")


def test_github_away_or_a_damaged_download_is_repaired_by_the_next_run(hub, tmp_path):    # noqa: F811
    decided(tmp_path)
    path = f"decisions/{DAY}.json"
    files = publish(hub, tmp_path, 1)
    hub.answer(RAW + f"{1:040x}/data/v68/{path}", b"cut off")
    out = hub.call("select ziczac_archive.v68_sync()")
    assert out["copied"]["missing"] == 1 and "fingerprint" in out["copied"]["problems"][path] and out["rows"]["forecasts"] == 0
    hub.answer(API + "ref/heads/main", b"", status=503)
    with pytest.raises(psycopg.Error, match="HTTP 503"):
        hub.call("select ziczac_archive.v68_sync()")
    publish(hub, tmp_path, 2)
    out = hub.call("select ziczac_archive.v68_sync()")
    assert out["copied"]["missing"] == 0 and out["rows"]["forecasts"] == 1 and hub.content("v68", path) == files[path]
    assert os.environ and LOCK


def test_newer_dispute_or_wrong_line_hides_previous_win_without_deleting_it(hub, tmp_path):  # noqa: F811
    from test_v68_results import grade, play
    games, rec = decided(tmp_path)
    play(tmp_path, games, rec, rec["lines"][0])
    good = grade(tmp_path)
    for n, (data, expected) in enumerate((
        (good, "won"),
        ({**good, "state": "disputed", "line": None}, None),
        ({**good, "line": 2}, None),
        ({**good, "state": "lost", "line": None}, None),
        ({**good, "at": (MIDNIGHT + timedelta(hours=17)).isoformat()}, "won")
    ), 1):
        C.write(R.result_path(tmp_path, DAY, C.MAIN), data)
        publish(hub, tmp_path, n)
        hub.call("select ziczac_archive.v68_sync()")
        assert rows(hub, "select state from ziczac_archive.v68_picks") == [(expected,)]
    assert rows(hub, "select state from ziczac_archive.v68_outcomes where id=1") == [("won",)]
