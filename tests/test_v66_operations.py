"""Regression checks for the separate market arm, immutable history and real PostgreSQL."""

from datetime import timedelta
from pathlib import Path
import os
import numpy as np
import pytest
from test_v66 import seed, run, T
from test_v62_prices import books
import v47_pro_five as source
import v66_data as d
import v66_books as m
import v66_store as store
from zz_agent_v66 import reproduce


def test_both_picks_market_cannot_overwrite(tmp_path, monkeypatch):
    games = seed(tmp_path)
    first = run(tmp_path)
    base = d.folder(tmp_path)
    now = T + timedelta(minutes=4)

    def quotes(root, fid):
        f = next(g for g in games if str(g["fixture_id"]) == str(fid))
        return [
            dict(q, fixture_id=str(fid), kickoff_utc=f["kickoff_utc"])
            for q in books(now=now)
        ]

    monkeypatch.setattr(source, "load_quotes", quotes)
    m.tick(tmp_path, now, lambda: now)
    path = base / "market_locks/2026-12-29.json"
    rec = d.read(path)
    assert rec["version"] == "V66-M.2" and rec["football_sha"] == first["sha"]
    assert len(rec["pair"]["lines"]) == 5 and rec["pair"] != first["pair"]
    for g in rec["games"]:
        assert len(g["prices"]["accepted"]) == 3
        assert np.isclose(np.sum(g["grid"]), 1)
        assert g["grid"][8][8] == g["football_grid"][8][8]
    monkeypatch.setattr(source, "load_quotes", lambda *args: [])
    m.tick(tmp_path, now, lambda: now)
    assert rec == d.read(path)
    assert reproduce(first) and first == d.read(base / "decisions/2026-12-29.json")
    scores = rec["pair"]["lines"][0]
    m.grade(
        tmp_path,
        {
            g["id"]: dict(
                g, score=list(map(int, s.split("-"))), status="FT", seen=g["ko"] + 7500
            )
            for g, s in zip(rec["games"], scores)
        },
    )
    assert d.read(base / "market_results/2026-12-29.json")["state"] == "win"


def test_a_preview_follows_a_new_weight_or_rule_but_not_a_repeat(tmp_path, monkeypatch):
    """The preview of 30 December 2026 kept its even split after the learned weight was released."""
    games = seed(tmp_path)
    run(tmp_path)
    base = d.folder(tmp_path)
    ahead = d.read(base / "decisions/2026-12-29.json")
    d.save(base / "previews/2026-12-29-preview.json", ahead)
    (base / "decisions/2026-12-29.json").unlink()
    now = T - timedelta(minutes=10)                    # still 28 December in Sydney, so this is tomorrow's preview
    made = dict(ahead, created=now.isoformat(), issued=now.isoformat())
    for g in made["games"]:
        g["seen"] = now.timestamp() - 60
    made["sha"] = d.digest({k: v for k, v in made.items() if k != "sha"})
    d.save(base / "previews/2026-12-29-preview.json", made)

    def quotes(root, fid):
        f = next(g for g in games if str(g["fixture_id"]) == str(fid))
        return [dict(q, fixture_id=str(fid), kickoff_utc=f["kickoff_utc"]) for q in books(now=now)]

    monkeypatch.setattr(source, "load_quotes", quotes)
    monkeypatch.setattr(m, "slate", lambda *args: {g["id"]: dict(g, status="NS") for g in made["games"]})
    path = base / "market_previews/2026-12-29.json"
    monkeypatch.setattr(m, "share_for", lambda root, day: (0.5, {}))
    m.tick(tmp_path, now, lambda: now)
    first = d.read(path)
    assert first["share"] == 0.5
    later = now + timedelta(minutes=1)
    m.tick(tmp_path, later, lambda: later)
    assert d.read(path) == first
    monkeypatch.setattr(m, "share_for", lambda root, day: (0.9, {}))
    m.tick(tmp_path, later, lambda: later)
    assert d.read(path)["share"] == 0.9
    monkeypatch.setattr(m, "VERSION", "next")
    m.tick(tmp_path, later, lambda: later)
    assert d.read(path)["version"] == "next"


@pytest.mark.parametrize("cnt,age", [(0, 5), (2, 5), (3, 91)])
def test_no_forced_market_pick(tmp_path, monkeypatch, cnt, age):
    games = seed(tmp_path)
    run(tmp_path)

    def quotes(root, fid):
        f = next(g for g in games if str(g["fixture_id"]) == str(fid))
        return [
            dict(q, fixture_id=str(fid), kickoff_utc=f["kickoff_utc"])
            for q in books(cnt, now=T, receipt=age)
        ]

    monkeypatch.setattr(source, "load_quotes", quotes)
    m.tick(tmp_path, T, lambda: T)
    assert not list(d.folder(tmp_path).glob("market_locks/*.json"))


def test_recover_prior_versions_and_detect_corruption(tmp_path):
    p = d.folder(tmp_path) / "agents/zz-data.json"
    for n in [1, 2, 3, 3]:
        d.save(p, dict(n=n))
    assert sorted(v["n"] for _, v in store.records(tmp_path)) == [1, 2, 3]
    hist = next(d.folder(tmp_path).glob("history/**/*.json"))
    hist.write_text("{}")
    with pytest.raises(ValueError, match="hash mismatch"):
        list(store.records(tmp_path))


@pytest.mark.skipif(
    not os.environ.get("TEST_DATABASE_URL"), reason="isolated PostgreSQL required"
)
def test_full_production_restore(monkeypatch):
    import psycopg

    root = Path(__file__).parents[1] / "data"
    if not d.folder(root).is_dir():
        pytest.skip("no production records in sparse checkout")
    url = os.environ["TEST_DATABASE_URL"]
    # A disposable test schema isolates the real journal from synthetic test decisions.
    import uuid

    schema = "restore_" + uuid.uuid4().hex
    connect = psycopg.connect
    with connect(url, autocommit=True) as db:
        db.execute("CREATE SCHEMA " + schema)

        def isolated(*args, **kwargs):
            kwargs["options"] = kwargs.get("options", "") + " -c search_path=" + schema
            return connect(*args, **kwargs)

        try:
            monkeypatch.setattr(psycopg, "connect", isolated)
            a = store.mirror(root, url)
            b = store.mirror(root, url)
            assert a["locks"] and a["confirmed"] == b["total"] and b["inserted"] == 0
            assert a["manifest"] == b["manifest"]
        finally:
            db.execute("DROP SCHEMA " + schema + " CASCADE")
