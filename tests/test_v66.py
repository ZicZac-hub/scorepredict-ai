import os, math
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from itertools import product
import pytest
import numpy as np
import v66_data as D
import v66_model as M
import v66_live as L
import v66_site
import zz_agent_v66 as agents

T = D.utc("2026-12-28T13:03:00Z")


def seed(root):
    rows = [
        [
            str(i),
            (T - timedelta(days=i + 1)).isoformat(),
            str(1 + i % 4),
            str(1 + (i + 1) % 4),
            i % 3,
            i % 2,
            1,
        ]
        for i in range(1, 30)
    ]
    raw = dict(
        games=rows,
        key="league_1_2026",
        fetched_at_utc=(T - timedelta(hours=2)).isoformat(),
        halftime={g[0]: [0, 0] for g in rows},
    )
    D.save(root / "v47_pro_five/v51/cache_live/league_1_2026.json", raw)
    games = [
        dict(
            fixture_id=100 + i,
            kickoff_utc=(T + timedelta(hours=i + 2)).isoformat(),
            home_team_id=2 * i + 1,
            away_team_id=2 * i + 2,
            home_team="Test " + str(i),
            away_team="Other",
            league="League",
            league_id=1,
            status="NS",
        )
        for i in range(2)
    ]
    D.save(
        D.folder(root) / "raw/a.json",
        dict(
            date="2026-12-28",
            fixtures=games,
            fetched_at_utc=(T - timedelta(minutes=4)).isoformat(),
        ),
    )
    return games


def run(root):
    L.decide(root, T, lambda: T)
    return D.read(D.folder(root) / "decisions/2026-12-29.json")


def test_no_price_or_other_model_influence(tmp_path):
    for i in ("a", "b"):
        seed(tmp_path / i)
    b = tmp_path / "b"
    for path in [
        "v47_pro_five/week",
        "v47_pro_five/odds",
        "v47_pro_five/fixtures",
        "zz_agents/exact_five_big/decisions",
        "v64/locks",
        "v65",
        "v58",
        "llm_research",
    ]:
        D.save(b / path / "2026-12-29.json", {"fixture_id": 999, "prob": 1})
    for p in list(b.rglob("*.json")):
        d = D.read(p)
        for r in [d, *d.get("fixtures", [])]:
            r.update(
                odds=45,
                v65="force",
                rating=-1,
                expected_goals=19,
                ai="force",
                market_grid=[1],
                books=100,
            )
        D.save(p, d)
    x, y = run(tmp_path / "a"), run(b)
    assert x == y and x["pair"]["ids"] == [100, 101] and agents.reproduce(x)
    assert len(x["pair"]["lines"]) == 5
    assert not any(g["aux"]["lineups"] for g in x["games"])


@pytest.mark.parametrize("arm", ["A", "B", "C", "D", "E", "F", "BP"])
def test_grid(tmp_path, arm):
    seed(tmp_path)
    obs, _ = D.history(tmp_path, T)
    fit = M.Fit(D.known(obs, T.timestamp()), T.timestamp(), arm == "E")
    f = dict(h=1, a=2, l=1)
    q = fit.matrix(f, arm)
    g = M.describe(q)
    assert (
        np.array_equal(q, fit.matrix(f, arm))
        and q.min() >= 0
        and math.isclose(q.sum(), 1)
    )
    assert (
        len(g["grid"]) == 11
        and math.isclose(sum(g["wdl"]), 1)
        and math.isclose(sum(g["totals"]), 1)
    )
    assert g["grid"][10][10] == pytest.approx(q[10:, 10:].sum())
    assert len(g["top"]) == 5


def test_brute_force_and_ties():
    a = M.fold(np.outer(M.pmf(0.3), M.pmf(0.35)))
    b = M.fold(np.outer(M.pmf(1.71), M.pmf(0.8)))
    ranked = sorted(
        (-a[i, j] * b[k, l], f"{i}-{j}", f"{k}-{l}")
        for i, j, k, l in product(range(10), repeat=4)
    )
    got = M.joint(a, b)
    assert got == [[s, t, -p] for p, s, t in ranked[:5]]
    assert got[0][0] == "0-0" and len(set(x[0] for x in got)) < 5
    assert len(set((x, y) for x, y, _ in M.joint(np.ones((11, 11)) / 121, a))) == 5


@pytest.mark.parametrize("bad", [None, "", 0, -2, True, "-2", 1.1, "0"])
def test_bad_team(tmp_path, bad):
    row = seed(tmp_path)[0]
    row["home_team_id"] = bad
    with pytest.raises((TypeError, ValueError)):
        D.fixture(row, T)


def test_cutoff(tmp_path):
    seed(tmp_path)
    o, _ = D.history(tmp_path, T)
    assert not D.known(o, T.timestamp() - 7201)
    with pytest.raises(ValueError):
        M.Fit(o, T.timestamp() - 7201)
    with pytest.raises(ValueError):
        D.utc("2026-12-30")
    assert (
        D.day("2026-12-28T13:00:00Z") == "2026-12-29"
        and D.day("2026-06-28T13:00:00Z") == "2026-06-28"
    )
    assert (
        L.window(T, 0) == "midnight"
        and L.window(T + timedelta(minutes=10), 0) == "late-start"
    )
    assert L.window(T + timedelta(hours=18), 2) == "preferred"
    for n in (120, 60, 30):
        assert L.window(T, 0, T.timestamp() + 60 * n) == f"T-{n}"


@pytest.mark.parametrize("state", ["CANC", "PST", "ABD", "FT", "LIVE", "1H"])
def test_ineligible_and_void(tmp_path, state):
    rows = seed(tmp_path)
    rec = run(tmp_path)
    rows[0]["status"] = state
    f = D.fixture(rows[0], T + timedelta(hours=4))
    grade = L.settle(rec, {100: f})
    assert grade["state"] == ("void" if state in D.VOID else "pending")
    f["ko"] += 3600
    assert L.settle(rec, {100: f})["state"] == "void"
    D.save(
        D.folder(tmp_path) / "raw/b.json",
        dict(
            date="2026-12-28", fixtures=[*rows, rows[0]], fetched_at_utc=T.isoformat()
        ),
    )
    assert len(D.slate(D.lists(tmp_path)[0], T.timestamp())) == 2


def test_only_same_line_wins(tmp_path):
    rows = seed(tmp_path)
    rec = run(tmp_path)
    lines = rec["pair"]["lines"]
    for a, b, _ in lines:
        current = {
            i: D.fixture(row, T + timedelta(hours=6)) for i, row in enumerate(rows, 100)
        }
        for r, s in zip(current.values(), (a, b)):
            r.update(status="PEN", score=list(map(int, s.split("-"))))
        assert L.settle(rec, current)["state"] == "win"
    current[100]["score"] = [10, 0]
    assert L.settle(rec, current)["state"] == "loss"
    rec["games"][0]["grid"][0][0] = 1
    with pytest.raises(ValueError):
        L.verify(rec)


def test_concurrent_no_replacement_or_late_write(tmp_path):
    seed(tmp_path)
    L.decide(tmp_path, T, lambda: T + timedelta(hours=3))
    assert v66_site.view(tmp_path, "2026-12-29") is None
    with ThreadPoolExecutor(max_workers=3) as pool:
        records = list(pool.map(run, [tmp_path] * 3))
    assert records[0] == records[1] == records[2]
    assert v66_site.view(tmp_path, "2026-12-29")["sha"] == records[0]["sha"]
    assert not v66_site.view(tmp_path, "2026-12-28")
    assert D.save(D.folder(tmp_path) / "decisions/2026-12-29.json", {}, True) is False


def test_all_handlers(tmp_path):
    import zz_agent_tasks as tasks
    from zz_agent_tools import AGENTS

    seed(tmp_path)
    run(tmp_path)
    for name in AGENTS:
        ctx = SimpleNamespace(
            agent=name,
            root=tmp_path,
            now=T + timedelta(seconds=30),
            o=SimpleNamespace(fixed=True),
        )
        result = tasks.HANDLERS[name, "v66"](ctx)
        assert (
            result["metrics"]["research_only"]
            and D.read(D.folder(tmp_path) / "agents" / (name + ".json"))["work"]
        )
    assert (D.folder(tmp_path) / "tactics/2026-12-29.json").exists()


def test_quota_and_errors(tmp_path):
    ctx = SimpleNamespace(root=tmp_path, now=T, env={"API_FOOTBALL_KEY": "test"})

    def refuse(*args, **kw):
        raise TimeoutError()

    assert "quota" in D.collect(ctx, refuse)["state"]

    def full(key, endpoint, *args, **kw):
        assert endpoint == "/status"
        return dict(
            data=dict(
                subscription=dict(active=True),
                requests=dict(current=7500, limit_day=7500),
            )
        )

    assert "quota" in D.collect(ctx, full)["state"]
    assert not D.lists(tmp_path)[0]


def test_raw_collection(tmp_path):
    ctx = SimpleNamespace(root=tmp_path, now=T, env={"API_FOOTBALL_KEY": "test"})

    def fetch(key, endpoint, params, **kw):
        if endpoint == "/status":
            return dict(
                data=dict(
                    subscription=dict(active=True),
                    requests=dict(current=1, limit_day=7500),
                )
            )
        assert endpoint == "/fixtures" and set(params) == {"date"}
        return dict(
            metadata=dict(retrieved_at_utc=T.isoformat(), fetched_at_utc=T.isoformat()),
            data=[
                dict(
                    fixture=dict(
                        id=99,
                        date=params["date"] + "T15:00:00Z",
                        status=dict(short="NS"),
                    ),
                    teams=dict(home=dict(id=1, name="A"), away=dict(id=2, name="B")),
                    league=dict(id=1, name="L"),
                )
            ],
        )

    assert D.collect(ctx, fetch)["dates"] == 3


def test_site(tmp_path):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    seed(tmp_path)
    run(tmp_path)
    at = AppTest.from_string(
        f"from pathlib import Path\nimport streamlit as st,v66_site\nv66_site.render(st,Path({str(tmp_path)!r}))"
    ).run()
    assert not at.exception
    at.date_input[0].set_value(T.astimezone(D.SYD).date()).run()
    assert not at.exception and len(at.table[0].value) == 5
    for page in v66_site.PAGES:
        at.selectbox[0].select(page).run()
        assert not at.exception


def test_db_error(tmp_path, monkeypatch):
    import psycopg, v66_store

    monkeypatch.setattr(
        psycopg, "connect", lambda *a, **kw: (_ for _ in ()).throw(ConnectionError())
    )
    with pytest.raises(ConnectionError):
        v66_store.mirror(tmp_path, "unavailable")


@pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"), reason="needs isolated test Postgres"
)
def test_db(tmp_path):
    import v66_store

    seed(tmp_path)
    run(tmp_path)
    url = os.environ["TEST_DATABASE_URL"]
    first = v66_store.mirror(tmp_path, url)
    second = v66_store.mirror(tmp_path, url)
    assert first["total"] >= 2 and second["inserted"] == 0


def test_auxiliary_receipts_and_future_leakage(tmp_path):
    games = seed(tmp_path)
    f = D.fixture(games[0], T)
    cache = tmp_path / "v47_pro_five/v51"
    doc = dict(
        fixture_id="100",
        job="live",
        part="injuries",
        teams={
            "home": [dict(id="2", type="Missing Fixture", reason="Suspended")],
            "away": [],
        },
    )

    def put(at):
        doc["seen_at_utc"] = at.isoformat()
        D.save(
            cache / "evidence/100/injuries_a.json",
            dict(doc, record_sha256=D.digest(doc)),
        )

    put(T + timedelta(seconds=1))
    assert L.evidence(tmp_path, f, T.timestamp())["injuries"] is None
    put(T)
    assert L.evidence(tmp_path, f, T.timestamp())["injuries"]["reported"][0][0][
        "suspension"
    ]
    from v66_evidence import measured

    obs, _ = D.history(tmp_path, T)
    row = obs[0]
    key = f"stats_{row[2]}"
    raw = dict(
        key=key,
        source="api_football",
        fetched_at_utc=T.isoformat(),
        teams={"home": {"xg": 1.3}, "away": {"xg": 0.0}},
    )
    D.save(cache / "cache_live" / (key + ".json"), raw)
    assert measured(cache, [row], row[3], T.timestamp() - 1)["measured_xg"] == 0
    report = measured(cache, [row], row[3], T.timestamp())
    assert report["games"][0]["xg_against"] == 0 and "shots" not in report["games"][0]


def test_draws_reproduce_exact_probabilities():
    a, b = 1.44, 0.91
    q = M.fold(np.outer(M.pmf(a), M.pmf(b)))

    def simulate():
        draw = np.minimum(
            np.random.default_rng(66).poisson([a, b], size=(100000, 2)), 10
        )
        return np.bincount(draw[:, 0] * 11 + draw[:, 1], minlength=121) / len(draw)

    hist = simulate()
    assert np.array_equal(hist, simulate()) and np.max(abs(hist - q.ravel())) < 0.005


def test_replay_after_collector_replaces_history(tmp_path):
    seed(tmp_path)
    rec = run(tmp_path)
    (tmp_path / "v47_pro_five/v51/cache_live/league_1_2026.json").unlink()
    rows = D.frozen_training(tmp_path, rec["training"])
    assert len(rows) == 29
    assert D.digest(rows) == rec["training"]["digest"]
    for name in ("zz-scores", "zz-tactics", "zz-update", "zz-data"):
        ctx = SimpleNamespace(root=tmp_path, agent=name, now=T + timedelta(minutes=11))
        result = agents.task(ctx)
        assert "error" not in result["summary"].lower()
        assert "{" not in result["summary"]
        if name in ("zz-scores", "zz-tactics"):
            assert result["metrics"]["grids"] == 2
    path = next((D.folder(tmp_path) / "training").glob("*.json"))
    body = D.read(path)
    body["n"] += 1
    D.save(path, body)
    with pytest.raises(ValueError, match="snapshot mismatch"):
        agents.task(
            SimpleNamespace(
                root=tmp_path, agent="zz-scores", now=T + timedelta(minutes=20)
            )
        )
    assert D.read(D.folder(tmp_path) / "agents/zz-scores.json")["error"] == "ValueError"
    assert D.read(D.folder(tmp_path) / "decisions/2026-12-29.json") == rec


def test_cross_python_total_preserves_exact_line_checks(tmp_path):
    seed(tmp_path)
    r = run(tmp_path)
    pair = r["pair"]
    terms = [line[2] for line in pair["lines"]]
    seq = 0.0
    for x in terms:
        seq += x

    def reseal():
        r["sha"] = D.digest({k: v for k, v in r.items() if k != "sha"})

    for total in (seq, math.fsum(terms)):
        pair.update(coverage=total, miss=1 - total)
        reseal()
        assert L.verify(r)
    pair["lines"][0][2] = math.nextafter(terms[0], 1.0)
    reseal()
    with pytest.raises(ValueError, match="joint ranking"):
        L.verify(r)


def test_only_overdue_results_refresh_when_discovery_pauses(tmp_path):
    seed(tmp_path)
    rec = run(tmp_path)
    ctx = SimpleNamespace(
        root=tmp_path, now=T + timedelta(hours=5), env={"API_FOOTBALL_KEY": "test"}
    )
    requested = []

    def fetch(key, endpoint, params, **kw):
        if endpoint == "/status":
            return dict(
                data=dict(
                    subscription=dict(active=True),
                    requests=dict(current=5000, limit_day=7500),
                )
            )
        requested.append(params)
        return dict(data=[], metadata={})

    D.collect(ctx, fetch)
    assert requested == [{"date": "2026-12-28"}]
    D.save(
        D.folder(tmp_path) / "results/2026-12-29.json",
        L.settle(
            rec,
            {
                g["id"]: dict(g, status="FT", score=[1, 1], seen=ctx.now.timestamp())
                for g in rec["games"]
            },
        ),
    )
    assert "quota" in D.collect(ctx, fetch)["state"]
    assert len(requested) == 1
    detail = agents.evaluate(
        SimpleNamespace(agent="zz-scores", now=ctx.now, root=tmp_path)
    )
    assert detail["mode"] == "retrospective replay"
