"""The nightly forward tests of V59: build the matches, test every idea, compare the pair policies.

    python v59_run.py [--root data] [--out data/zz_agents/research/v59.json] [--report FILE.md]

Reads stored files only: no provider request, no pick, no model weight. ``v59_research`` has the
rules. The agents read the report (``zz-scores.ideas``) and grade its doubles again from the raw
result files (``zz-audit.ideas_check``). A replayed double is never a live win.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import json
from multiprocessing import Pool
import os
from pathlib import Path

import numpy as np

import v47_archive as archive
import v47_pro_five as V
import v49_dc_challenger as C
import v51_full_evidence as F
import v51_model as M
import v51_research as R
import v51_sources as S
import v53_replay as replay
import v59_research as E

MINUTE = timedelta(minutes=1)
LEADS = {"g720": 720, "g360": 360, "g60": 60, "g25": 25}
STARTERS = 11
_ROOT, _ARCHIVE = None, {}


def _grid_at(r, lead):
    """The plain bookmaker grid usable ``lead`` minutes before kickoff, or None."""
    ko, fid = V.utc(r["kickoff_utc"]), r["fixture_id"]
    if r["source"] == "live":
        quotes, public = V.load_quotes(_ROOT, fid), False
    elif fid in _ARCHIVE:
        quotes, public = archive._archive_quotes(fid, _ARCHIVE[fid]), True
    else:
        return None
    got = V.market_distribution(quotes, cutoff=ko - lead*MINUTE, kickoff=ko, publication_only=public, coherent=True)
    return M.to_matrix(C.smooth(got["probs"])) if got and len(got["bookmakers"]) >= 3 else None


def _keepers(r, games, xi):
    """(1 or 0, 1 or 0): whether each side's goalkeeper differs from its previous match."""
    out = []
    for team, side in zip(r["teams"], ("home", "away")):
        past = [g for g in games if str(team) in (str(g["home_id"]), str(g["away_id"]))
                and V.utc(g["kickoff_utc"]) < V.utc(r["kickoff_utc"])]
        if not past or len((xi.get(side) or {}).get("ids") or ()) != STARTERS:
            return None
        last = max(past, key=lambda g: V.utc(g["kickoff_utc"]))["fixture_id"]
        before = (((S.cached(_ROOT, f"lineup_{last}") or {}).get("teams") or {}).get(str(team)) or {}).get("ids") or []
        if len(before) != STARTERS:
            return None
        out.append(int(str(before[0]) != str(xi[side]["ids"][0])))       # the provider lists the goalkeeper first
    return tuple(out)


def one(r):
    ko, fixture = V.utc(r["kickoff_utc"]), R._fixture(r)
    out = {k: r[k] for k in ("fixture_id", "day", "actual", "teams", "big", "n_books", "league_id", "kickoff_utc")}
    try:
        out["grid"] = M.to_matrix(C.smooth(r["probs"]))
        out.update({name: _grid_at(r, lead) for name, lead in LEADS.items()})
        ev = S.evidence(_ROOT, fixture, ko - 60*MINUTE, league_id=r["league_id"], backfilled=True)
        comps, _ = F.components(_ROOT, out["grid"], ev, fixture, ko - 60*MINUTE, 180)
        out["comps"] = {k: v for k, v in comps.items() if v is not None}
        # Confirmed line-ups, stored after the match for older games: only for tests of a decision
        # taken once they are out, never for the 60-minute grid.
        late = S.evidence(_ROOT, fixture, ko - 25*MINUTE, league_id=r["league_id"], backfilled=True, backfilled_lineups=True)
        out["late"] = F.feats_of(late, fixture)
        xi = (S.latest_part(_ROOT, r["fixture_id"], "lineups", ko - 25*MINUTE, backfilled=True) or {}).get("teams") or {}
        out["gk"] = _keepers(r, ev["games"], xi)
    except V.BAD:
        return None
    return out


def dataset(root, *, workers=2):
    global _ROOT, _ARCHIVE
    _ROOT, _ARCHIVE = Path(root), {}
    rows = R.settled(_ROOT)
    for path in sorted((archive._dir(_ROOT) / "odds").glob("*.json")):
        _ARCHIVE.update((archive._read(path, {}) or {}).get("fixtures") or {})
    order = sorted(rows, key=lambda r: (r["league_id"] or 0, r["kickoff_utc"]))
    if workers > 1:
        with Pool(workers) as pool:
            built = pool.map(one, order, chunksize=16)
    else:
        built = [one(r) for r in order]
    out = [dict(r, ko=V.utc(r["kickoff_utc"])) for r in built if r]
    return sorted(out, key=lambda r: (r["ko"], r["fixture_id"]))


def _round(value, n=5):
    return round(value, n) if isinstance(value, float) else value


def _picks(found):
    return [{"day": p["legs"][0]["day"], "fixtures": [r["fixture_id"] for r in p["legs"]], "mass": round(p["mass"], 5),
             "lines": [[f"{a[0]}-{a[1]}", f"{b[0]}-{b[1]}"] for a, b in p["lines"]], "hit": bool(p["hit"])} for p in found]


def _tally(name, found, days, note=""):
    t = E.tally(found, days)
    return {"name": name, "note": note, **{k: _round(v, 4) for k, v in t.items() if k != "range"},
            "range": t["range"] and [round(x, 4) for x in t["range"]], "picks": _picks(found), "count": len(found)}


def study(rows):
    starts = {day: replay.day_start(day) for day in {r["day"] for r in rows}}
    ideas, k = [], len(E.IDEAS)
    for name in E.IDEAS:
        _, gains, chosen = E.walk(rows, starts, name)
        normal, strict = E.day_range(gains), E.day_range(gains, level=.05/k)
        ideas.append({"name": name, **({"games": normal["games"], "days": normal["days"], "gain": _round(normal["gain"]),
                      "low": _round(normal["low"]), "high": _round(normal["high"]),
                      "strict_low": _round(strict["low"]), "strict_high": _round(strict["high"])} if normal else {"games": 0}),
                      "days_left_unchanged": sum(s == E.IDEAS[name][1][0] for s in chosen.values()),
                      "last_setting": str(list(chosen.values())[-1]) if chosen else None})

    timing = []
    for label, a, b in (("12 hours to 1 hour before", "g720", "g60"), ("6 hours to 1 hour before", "g360", "g60"),
                        ("1 hour to 25 minutes before", "g60", "g25"),
                        ("adding result and goal markets, 1 hour before", "g60", "grid")):
        gains = defaultdict(list)
        for r in rows:
            if r.get(a) is not None and r.get(b) is not None:
                gains[r["day"]].append(E.logp(r[b], r) - E.logp(r[a], r))
        got = E.day_range(gains)
        if got:
            timing.append({"name": label, **{x: _round(v) for x, v in got.items()}})

    def by_day(rows):
        out = defaultdict(list)
        for r in rows:
            if r["n_books"] >= C.MIN_BOOKS:
                out[r["day"]].append(r)
        return dict(sorted(out.items()))
    grids = {r["fixture_id"]: r["grid"] for r in rows}
    every = {d: E.pairs(v, grids) for d, v in by_day(rows).items()}
    big = {d: E.pairs(v, grids) for d, v in by_day([r for r in rows if r["big"]]).items()}
    some = lambda found: [p for p in found if p]  # noqa: E731
    waits, bars = E.waiting(every, starts)
    policies = [
        _tally("Big leagues, first pair over 5%", some(E.first_over(v, E.FLOOR) for v in big.values()), len(every), "V57's rule"),
        _tally("Every league, first pair over 5%", some(E.first_over(v, E.FLOOR) for v in every.values()), len(every), "V58's trial"),
        _tally("Every league, best pair of the day", [max(v, key=lambda p: p["mass"]) for v in every.values() if v], len(every),
               "needs the whole day's prices at once, so it is an upper mark for waiting"),
        _tally("Same days: first pair over 5%", some(x["first"] for x in waits.values()), len(waits)),
        _tally("Same days: wait for a stronger pair", some(x["wait"] for x in waits.values()), len(waits),
               "the bar is learned from earlier days"),
        _tally("Big leagues, ten best pairs a day", [p for v in big.values() for p in E.disjoint(v, 10)], len(every)),
        _tally("Every league, ten best pairs a day", [p for v in every.values() for p in E.disjoint(v, 10)], len(every)),
    ]
    everything = [p for v in every.values() for p in E.disjoint(v, 10**6)]
    bands = [{x: _round(v, 4) if not isinstance(v, list) else [round(y, 4) for y in v] for x, v in b.items()}
             for b in E.calibration(everything)]
    return {"games": len(rows), "days": len(starts), "first_day": min(starts), "last_day": max(starts), "ideas": ideas,
            "timing": timing, "policies": policies, "bars": bars, "calibration": bands,
            "calibration_total": {"pairs": len(everything), "hits": sum(p["hit"] for p in everything),
                                  "expected": round(sum(p["mass"] for p in everything), 1)},
            "coverage": {"xg": sum("xg_provider" in r["comps"] for r in rows), "history": sum("history" in r["comps"] for r in rows),
                         "lineups": sum(bool(r["late"]["has_lineups"]) for r in rows), "keepers": sum(r["gk"] is not None for r in rows),
                         "players": sum(bool(r["late"]["has_players"]) for r in rows)}}


def markdown(rep):
    pct = lambda x: f"{100*x:.1f}%"  # noqa: E731
    L = [f"Made {rep['made_at'][:16]} UTC from {rep['games']:,} settled matches, {rep['first_day']} to {rep['last_day']} "
         f"({rep['days']} Sydney days). Replays only: none of these is a live result.", "",
         "| Idea | Matches tested | Days | Gain per match | 95% range | Range allowing for all ideas | Verdict |",
         "| --- | --- | --- | --- | --- | --- | --- |"]
    for r in rep["ideas"]:
        if not r["games"]:
            L.append(f"| {r['name']} | 0 | 0 | | | | Not enough matches |")
            continue
        verdict = "Better" if r["strict_low"] > 0 else "Worse" if r["high"] < 0 else (
            "Never beat the unchanged grid in training" if r["days_left_unchanged"] == r["days"] else "Not proven")
        L.append(f"| {r['name']} | {r['games']:,} | {r['days']} | {r['gain']:+.4f} | {r['low']:+.4f} to {r['high']:+.4f} | "
                 f"{r['strict_low']:+.4f} to {r['strict_high']:+.4f} | {verdict} |")
    L += ["", "| Prices | Matches | Gain per match | 95% range |", "| --- | --- | --- | --- |"]
    L += [f"| {r['name']} | {r['games']:,} | {r['gain']:+.4f} | {r['low']:+.4f} to {r['high']:+.4f} |" for r in rep["timing"]]
    L += ["", "| Way of choosing the pair | Days | Doubles | Hits | Hit rate | 95% range | Expected hits |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    L += [f"| {p['name']}{' (' + p['note'] + ')' if p['note'] else ''} | {p['days']} | {p['count']} | {p['hits']} | {pct(p['rate']) if p['count'] else ''} | "
          f"{pct(p['range'][0]) + ' to ' + pct(p['range'][1]) if p['range'] else ''} | {p['expected']:.1f} |" for p in rep["policies"]]
    L += ["", "| Estimated chance | Doubles | Expected | Observed | 95% range |", "| --- | --- | --- | --- | --- |"]
    L += [f"| {pct(b['from'])} to {pct(b['to'])} | {b['pairs']} | {pct(b['expected'])} | {pct(b['observed'])} | "
          f"{pct(b['range'][0])} to {pct(b['range'][1])} |" for b in rep["calibration"]]
    t = rep["calibration_total"]
    return "\n".join(L + ["", f"All {t['pairs']:,} separate doubles together: {t['hits']} hits, {t['expected']} expected.", ""])


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--root", default=str(V.ROOT))
    p.add_argument("--out", default=str(Path(V.ROOT) / "zz_agents" / "research" / "v59.json"))
    p.add_argument("--report")
    args = p.parse_args(argv)
    made = datetime.now(timezone.utc)
    rep = {"version": "v59-forward-tests-1", "made_at": made.isoformat(), "research_only": True, "live_change": False,
           **study(dataset(args.root, workers=os.cpu_count() or 1))}
    from zz_agent_tools import write
    write(args.out, json.loads(json.dumps(rep, default=str)))
    if args.report:
        Path(args.report).write_text(markdown(rep), encoding="utf-8")
    print(markdown(rep))


if __name__ == "__main__":
    main()
