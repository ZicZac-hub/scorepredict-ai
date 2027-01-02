"""The two calculations do not touch each other's evidence, and V67 needs and changes no other engine. Proved by the
files that are really opened and the modules that are really loaded, not by a description."""
import hashlib
import json
import re
import shutil
import subprocess
import sys

import numpy as np
import pytest

import v67_config as C
import v67_football as F
import v67_market as K
import v67_math as X
import v67_select as S
import v67_worker as W
from v67_world import DAY, MIDNIGHT, NAMING, REPO, fixtures, prices, put, true_rates, world
from datetime import timedelta

WATCH = """
import json, os, sys, datetime, pathlib
root, seen = os.path.realpath(sys.argv[1]), set()
def note(event, args):
    if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
        path = os.path.realpath(os.fsdecode(args[0]))
        if path.startswith(root + os.sep) and os.path.isfile(path):
            seen.add(os.path.relpath(path, root))
import v67_config as C
%s
print(json.dumps({"files": sorted(seen), "modules": sorted(m for m in sys.modules if "." not in m)}))
"""
FOOTBALL = """
import v67_football as F
sys.addaudithook(note)
at = datetime.datetime.fromisoformat(sys.argv[2])
s = C.settings(pathlib.Path(root))["football"]
seen.clear()
got, why = F.Football(root, at, s).answer(json.loads(sys.argv[3]))
assert got, why
"""
MARKET = """
import v67_market as K
sys.addaudithook(note)
at = datetime.datetime.fromisoformat(sys.argv[2])
s = C.settings(pathlib.Path(root))["market"]
seen.clear()
got, why = K.answer(root, json.loads(sys.argv[3]), at, s)
assert got, why
"""


def watched(code, root, at, fixture):
    out = subprocess.run([sys.executable, "-c", WATCH % code, str(root), at.isoformat(), json.dumps(fixture)], capture_output=True, text=True, cwd=REPO)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.splitlines()[-1])


def one(root, rows, i=0):
    f = next(f for f in S.slate(root, NAMING)[0].values() if str(f["id"]) == rows[i]["fixture_id"])
    return f, S.wide(f)


def test_the_football_engine_opens_no_price_and_knows_no_price_module(tmp_path):
    rows = world(tmp_path)
    f, _ = one(tmp_path, rows)
    got = watched(FOOTBALL, tmp_path, NAMING, f)
    allowed = re.compile(r"^(v47_pro_five/v51/cache_\w+/(league|team|stats)_[\w.]+\.json|zz_agents/v66/(raw|teams)/[\w.-]+\.json|v67/fixtures/[\w.-]+\.json)$")
    assert got["files"] and [x for x in got["files"] if not allowed.match(x)] == []
    mine = {m for m in got["modules"] if (REPO / f"{m}.py").exists()}
    assert mine == {"v64_model", "v65_1_model", "v65_model", "v66_data", "v66_model", "v67_config", "v67_football", "v67_math"}


def test_the_bookmaker_engine_opens_nothing_but_prices(tmp_path):
    rows = world(tmp_path)
    _, w = one(tmp_path, rows)
    got = watched(MARKET, tmp_path, NAMING, w)
    allowed = re.compile(r"^(v47_pro_five/odds/\d+/|v24_market_catalog/fixtures/\d+/|v21_sources/|v67/bookmakers/odds/\d+/)")
    assert got["files"] and [x for x in got["files"] if not allowed.match(x)] == []


def test_1_without_any_price_the_football_forecast_is_the_same(tmp_path):
    rows = world(tmp_path)
    s = C.settings(tmp_path)["football"]
    f, _ = one(tmp_path, rows)
    before = F.Football(tmp_path, NAMING, s).answer(f)[0]
    shutil.rmtree(tmp_path / "v47_pro_five" / "odds")
    put(tmp_path / "zz_agents/v66/market_locks/2026-12-31.json", {"force": 1})
    after = F.Football(tmp_path, NAMING, s).answer(f)[0]
    assert before["rates"] == after["rates"] and np.array_equal(before["grid"], after["grid"])


def test_2_without_any_team_fact_the_bookmaker_forecast_is_the_same(tmp_path):
    rows = world(tmp_path)
    s = C.settings(tmp_path)["market"]
    _, w = one(tmp_path, rows)
    before = K.answer(tmp_path, w, NAMING, s)[0]
    shutil.rmtree(tmp_path / "v47_pro_five" / "v51")
    other = {**w, "home_team": "Other", "away_team": "Names", "home_team_id": "999", "league_id": 7}
    after = K.answer(tmp_path, other, NAMING, s)[0]
    assert before["rates"] == after["rates"] and np.array_equal(before["grid"], after["grid"])


def both_of(root, rows, i=0):
    s = C.settings(root)
    row, why = S.both(root, one(root, rows, i)[0], F.Football(root, NAMING, s["football"]), s)
    assert why is None, why
    return row


def test_3_and_4_the_combination_answers_to_each_side_alone(tmp_path):
    rows = world(tmp_path)
    before = both_of(tmp_path, rows)
    path = tmp_path / "v47_pro_five/v51/cache_live/league_1_2026.json"
    doc = json.loads(path.read_text())
    for g in doc["games"][-120:]:                              # the home side has been scoring three a match
        if g[2] == rows[0]["home_team_id"]:
            g[4], doc["halftime"][g[0]] = 3, [0, 0]
        if g[3] == rows[0]["home_team_id"]:
            g[5], doc["halftime"][g[0]] = 3, [0, 0]
    put(path, doc)
    football = both_of(tmp_path, rows)
    assert football["football"]["rates"][0] > before["football"]["rates"][0]*1.1 and football["market"]["grid"] == before["market"]["grid"]
    assert X.X.moved(football["_grid"], before["_grid"]) > .01
    lh, la = true_rates(int(rows[0]["home_team_id"]), int(rows[0]["away_team_id"]))
    prices(tmp_path, rows[0], NAMING - timedelta(minutes=5), rates=(lh*1.35, la*.9))
    market = both_of(tmp_path, rows)
    assert market["football"]["rates"] == football["football"]["rates"] and X.X.moved(market["_grid"], football["_grid"]) > .01


def test_5_it_works_when_every_older_worker_is_off(tmp_path):
    """No older engine's folder exists, and the raw lists and prices are V67's own."""
    nine = C.opens(DAY) + timedelta(hours=3)
    rows = world(tmp_path)
    for r in rows:
        prices(tmp_path, r, nine - timedelta(minutes=10))
    shutil.copytree(tmp_path / "zz_agents/v66/raw", tmp_path / "v67/fixtures")
    shutil.copytree(tmp_path / "v47_pro_five/odds", tmp_path / "v67/bookmakers/odds")
    shutil.rmtree(tmp_path / "zz_agents")
    shutil.rmtree(tmp_path / "v47_pro_five/odds")
    (tmp_path / "v47_pro_five/ahead_prices.json").unlink()
    states, _ = W.run(tmp_path, lambda: nine, {})
    assert all(x["status"] == "successful" for x in states.values()), states
    assert S.nomination(tmp_path, DAY)["worked_out"] == len(rows)


def test_no_older_engines_forecast_or_choice_is_read(tmp_path):
    rows = world(tmp_path / "a")
    world(tmp_path / "b")
    ids = [rows[0]["fixture_id"], rows[1]["fixture_id"]]
    for place in ("zz_agents/v65/nominations", "zz_agents/v66/decisions", "zz_agents/v66/previews", "zz_agents/exact_five_big/decisions", "v64/locks", "v65_1/selection", "zz_agents/v65/weekly"):
        put(tmp_path / "b" / place / f"{DAY}.json", {"pair": ids, "ids": ids, "force": True})
    got = []
    for name in ("a", "b"):
        W.run(tmp_path / name, lambda: NAMING, {}, only=["zz-pairs"])
        got.append(S.nomination(tmp_path / name, DAY))
    assert got[0] == got[1] and got[0] is not None


def test_9_nothing_outside_its_own_folder_is_ever_written(tmp_path):
    world(tmp_path)
    put(tmp_path / "zz_agents/exact_five_big/decisions/2026-12-30.json", {"official": True})
    mark = lambda: {str(p.relative_to(tmp_path)): hashlib.sha256(p.read_bytes()).hexdigest() for p in tmp_path.rglob("*") if p.is_file() and "v67" not in p.relative_to(tmp_path).parts}     # noqa: E731
    before = mark()
    W.run(tmp_path, lambda: NAMING, {})
    W.run(tmp_path, lambda: MIDNIGHT + timedelta(minutes=1), {})
    assert mark() == before
    with pytest.raises(PermissionError):
        C.write(tmp_path / "zz_agents/exact_five_big/decisions/2026-12-31.json", {})


def test_no_official_module_reads_v67():
    """Only the page's door, the archive, V67 itself and the V68 test that compares it may name it. Nobody official reads V68:
    tests/test_v68_select.py."""
    allowed = {"matchday_site.py"}
    for path in REPO.glob("*.py"):
        if not path.name.startswith(("v67_", "v68_", "v69_", "v70_")) and path.name not in allowed:
            assert "v67" not in path.read_text(encoding="utf-8").casefold(), path.name


def test_neutral_ground_turns_the_grid_with_the_teams(tmp_path):
    world(tmp_path)
    foot = F.Football(tmp_path, NAMING, C.settings(tmp_path)["football"])
    f = {"h": 1, "a": 2, "l": 1, "ko": MIDNIGHT.timestamp() + 6*3600, "neutral": True}
    there, back = foot.answer(f)[0], foot.answer({**f, "h": 2, "a": 1})[0]
    assert np.allclose(there["grid"], np.array(back["grid"]).T) and there["rates"] == pytest.approx(back["rates"][::-1])
    home, away = foot.answer({**f, "neutral": False})[0], foot.answer({**f, "h": 2, "a": 1, "neutral": False})[0]
    assert home["rates"][0] > there["rates"][0] > away["rates"][1]           # at home a side is expected to score more


def test_a_strong_away_side_is_the_favourite(tmp_path):
    world(tmp_path)
    foot = F.Football(tmp_path, NAMING, C.settings(tmp_path)["football"])
    from v67_world import TEAMS, strength
    order = sorted(range(1, TEAMS + 1), key=strength)
    got = foot.answer({"h": order[0], "a": order[-1], "l": 1, "ko": MIDNIGHT.timestamp() + 6*3600})[0]
    v = X.view(got["grid"])
    assert v["favourite"] == "away" and v["result"]["away"] > .45 and v["expected_goals"][1] > v["expected_goals"][0]


def test_the_shared_features_agree_with_the_tested_older_ones(tmp_path):
    """V67 codes the three useful groups again without the price modules. Both must give the same numbers."""
    import v65_1_intel as I
    s = C.settings(REPO / "data")["football"]
    rng = np.random.default_rng(4)

    class Nothing:
        stats, halftime, players = {}, {}, {}

        def eleven(self, *a):
            return None
    new, old = F.Past(s["strength"]), I.Past(s["strength"], Nothing())
    t = 20000.
    for n in range(700):
        h, a = (int(x) for x in rng.choice(18, 2, replace=False))
        t += float(rng.exponential(.7))
        league = int(rng.choice([1, 1, 1, 2]))
        if n > 200:
            x, known = old.match(h, a, league, t)
            for side, got in enumerate(new.features(h, a, league, t)):
                assert set(got) == {k for k in F.FEATURES if known[I.AT[k], side]}
                assert all(got[k] == pytest.approx(x[I.AT[k], side]) for k in got)
        m = (str(n), t, h, a, int(rng.poisson(1.5)), int(rng.poisson(1.1)), league, None)
        new.learn(m)
        old.learn(m)


def test_later_information_changes_no_earlier_answer(tmp_path):
    rows = world(tmp_path)
    s = C.settings(tmp_path)
    f, w = one(tmp_path, rows)
    before = F.Football(tmp_path, NAMING, s["football"]).answer(f)[0]["rates"], K.answer(tmp_path, w, NAMING, s["market"])[0]["prices_sha256"]
    prices(tmp_path, rows[0], NAMING + timedelta(minutes=1), rates=(4., .2))
    late = {"key": "team_1_9", "fetched_at_utc": (NAMING + timedelta(hours=1)).isoformat(), "games": [["9001", (NAMING - timedelta(hours=5)).isoformat(), "1", "9", 9, 0, 1]]}
    put(tmp_path / "v47_pro_five/v51/cache_live/team_1_9.json", late)
    assert (F.Football(tmp_path, NAMING, s["football"]).answer(f)[0]["rates"], K.answer(tmp_path, w, NAMING, s["market"])[0]["prices_sha256"]) == before


def test_fixture_rows_helper_has_four_teams_a_pair():
    assert len({r[k] for r in fixtures(MIDNIGHT, 8) for k in ("home_team_id", "away_team_id")}) == 16


def test_the_gate_before_a_new_version_needs_only_what_the_engine_has():
    """The workflow runs these tests with ``requirements.txt`` alone. A test that cannot even be loaded there stops the engine."""
    only_for_research = {"scipy", "sklearn"}
    for path in [*(REPO / "tests").glob("test_v67_*.py"), *REPO.glob("v67_*.py"), *((REPO / "research" / "v67") / f"{n}.py" for n in ("replay", "study", "asof"))]:
        first = {m.split(".")[0] for m in re.findall(r"^(?:from|import) ([\w.]+)", path.read_text(encoding="utf-8"), re.M)}
        assert not first & only_for_research and "repair" not in first, path.name
