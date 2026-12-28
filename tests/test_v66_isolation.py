"""V66 decides without any price. Proved by the files and modules a decision really uses, not by its description."""
import json
from pathlib import Path
import re
import subprocess
import sys

from test_v66 import T, run, seed
import v66_data as D

ALLOWED = re.compile(
    r"^(v47_pro_five/v51/cache_[a-z]+/(league|team|lineup|stats)_\d+(_\d+)?\.json"      # results, team sheets, measured statistics
    r"|v47_pro_five/v51/evidence/\d+/(lineups|injuries)_[\w.-]+\.json"
    r"|zz_agents/v66/(raw|decisions|previews|training|skips|teams)/[\w.-]+(/[\w.-]+)?)$")

WATCH = """
import json, os, sys
root, seen = os.path.realpath(sys.argv[1]), set()
def note(event, args):
    if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
        path = os.path.realpath(os.fsdecode(args[0]))
        if path.startswith(root + os.sep) and os.path.isfile(path):
            seen.add(os.path.relpath(path, root))
import datetime
import v66_live
sys.addaudithook(note)
at = datetime.datetime.fromisoformat(sys.argv[2])
v66_live.decide(__import__("pathlib").Path(root), at, lambda: at)
files = sorted(seen)
print(json.dumps({"files": files, "modules": sorted(m for m in sys.modules if "." not in m)}))
"""


def watched(root, at):
    out = subprocess.run([sys.executable, "-c", WATCH, str(root), at.isoformat()], capture_output=True, text=True, check=True, cwd=Path(__file__).parents[1])
    return json.loads(out.stdout.splitlines()[-1])


def test_a_decision_opens_no_price_no_other_engine_and_no_comparison(tmp_path):
    seed(tmp_path)
    for path in ("v47_pro_five/odds/100/a.json", "v47_pro_five/week/2026-12-29.json", "zz_agents/exact_five_big/decisions/2026-12-29.json",
                 "zz_agents/v65/week.json", "zz_agents/v66/market_locks/2026-12-29.json", "zz_agents/v66/market_previews/2026-12-30.json",
                 "zz_agents/v66/market_status.json", "zz_agents/v66/scoreboard.json", "zz_agents/v66/comparisons/x.json", "zz_agents/findings/zz-market.json"):
        D.save(tmp_path / path, {"fixture_id": 100, "force": True})
    got = watched(tmp_path, T)
    used = [f for f in got["files"] if not f.rsplit("/", 1)[-1].startswith("tmp")]
    assert any("/raw/" in f for f in used) and any("cache_" in f for f in used)
    assert [f for f in used if not ALLOWED.match(f)] == []
    assert D.read(D.folder(tmp_path) / "decisions/2026-12-29.json")["pair"]


def test_the_forecaster_does_not_load_a_price_or_another_engine():
    code = "import json, sys, v66_live, v66_model, v66_data, v66_evidence; print(json.dumps(sorted(sys.modules)))"
    loaded = json.loads(subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True, cwd=Path(__file__).parents[1]).stdout)
    mine = {m for m in loaded if (Path(__file__).parents[1] / (m + ".py")).exists()}
    assert mine == {"v66_live", "v66_model", "v66_data", "v66_evidence"}


def test_the_price_arm_cannot_change_a_v66_record(tmp_path):
    """The same inputs with and without every price file give the same sealed decision."""
    for name in ("a", "b"):
        seed(tmp_path / name)
    for i in range(3):
        D.save(tmp_path / f"b/v47_pro_five/odds/10{i}/x.json", {"books": 9, "prices": {"0-0": 1.01}})
        D.save(tmp_path / "b/zz_agents/v66/market_locks/2026-12-29.json", {"games": [], "pair": None})
    assert run(tmp_path / "a") == run(tmp_path / "b")


def test_a_team_without_prices_gets_its_history_from_v66_itself(tmp_path):
    """Nothing about prices decides which teams V66 knows: it asks for the results of those it had to leave out."""
    from datetime import timedelta
    from types import SimpleNamespace
    import v66_live as L

    games = seed(tmp_path)
    games.append(dict(games[0], fixture_id=102, home_team_id=77, away_team_id=78, home_team="No", away_team="Prices", kickoff_utc=(T + timedelta(hours=5)).isoformat()))
    raw = D.folder(tmp_path) / "raw/a.json"
    raw.unlink()
    fixtures = dict(fixtures=games, fetched_at_utc=T.isoformat())
    for i in range(-1, 9):
        day = str(T.date() + timedelta(days=i))
        D.save(D.folder(tmp_path) / f"raw/{day}.json", dict(fixtures, date=day, fixtures=games if i == 0 else []))
    L.decide(tmp_path, T, lambda: T, days=1)
    first = D.read(D.folder(tmp_path) / "decisions/2026-12-29.json")
    assert first["skipped"] == {"102": "missing team history"} and D.without_history(tmp_path, T) == [77, 78]
    asked, used = [], [1]

    def fetch(key, endpoint, params, **kw):
        if endpoint == "/status":
            return dict(data=dict(subscription=dict(active=True), requests=dict(current=used[0], limit_day=7500)))
        asked.append(params)
        past = [dict(fixture=dict(id=9000 + 10 * params["team"] + n, date=(T - timedelta(days=n + 2)).isoformat(), status=dict(short="FT")), goals=dict(home=1, away=0),
                     score=dict(fulltime=dict(home=1, away=0)), league=dict(id=1), teams=dict(home=dict(id=params["team"]), away=dict(id=500 + n))) for n in range(5)]
        return dict(metadata=dict(retrieved_at_utc=T.isoformat(), fetched_at_utc=T.isoformat()), data=past)

    ctx = SimpleNamespace(root=tmp_path, now=T + timedelta(minutes=1), env={"API_FOOTBALL_KEY": "test"})
    used[0] = 5000                                                   # the account is busy: official work keeps the rest
    assert "quota" in D.collect(ctx, fetch)["state"] and not asked
    used[0] = 1
    assert D.collect(ctx, fetch) == {"state": "current", "teams": 2} and asked == [{"team": 77, "last": 60}, {"team": 78, "last": 60}]
    assert D.collect(ctx, fetch) == {"state": "current"} and len(asked) == 2        # known now, not asked again
    at = T + timedelta(minutes=2)
    obs, _ = D.history(tmp_path, at)
    fit = L.Fit(D.known(obs, at.timestamp()), at.timestamp())
    assert {77, 78} <= set(fit.hist) and len(fit.hist[77]) == 5
    made = L.make(tmp_path, fit, [f for f in D.slate(D.lists(tmp_path)[0], at.timestamp()).values()], at, {})
    assert {g["id"] for g in made["games"]} == {100, 101, 102} and not made["skipped"]
    assert D.read(D.folder(tmp_path) / "decisions/2026-12-29.json") == first        # what was sealed stays sealed
