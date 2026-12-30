"""Offline V68 diagnostics. Run from the repository root with python research/v68/later_days.py.

Never writes a forecast. Price inventory is at one Sydney midnight. The separate T-60
study is a reconstruction of single matches, not a simultaneous daily ticket.
"""
from collections import Counter
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory

import numpy as np

import engines_study as study
import v64_data as news
import v67_football as football
import v67_market as market
import v67_results as results
import v67_select as prior
import v68_config as C
import v68_engines as engines
import v68_math as M
import v68_select as selection
from v68_view import View

ROOT = Path("data")
SETTINGS = C.settings(ROOT)
MARKET = C.read(ROOT / "v67/market.json")


def inventory():
    """No replacement quotes. Identify prices a filename-only screen would skip."""
    with View(ROOT) as view:
        for day in [f"2026-12-{d}" for d in range(21, 32)] + [C.FIRST_DAY]:
            lock = C.midnight(day)
            preview = C.utc(C.read(ROOT / "v68/outlook" / f"{C.FIRST_DAY}.json")["at"])
            at = min(lock, preview)
            fixtures, refused, _ = engines.Moment(view.root, at).matches(day)
            counts, usable, blind = Counter(), [], []
            for f in fixtures:
                fixture = prior.wide(f)
                fid = fixture["fixture_id"]
                answer, why = market.answer(view.root, fixture, at, MARKET, until=at + C.PRICE_LEAD)
                counts[why or "usable"] += 1
                if answer:
                    usable.append(fid)
                when = lock - timedelta(minutes=14)
                if at == lock and f["seen"] <= when.timestamp():
                    saved = [q for q in market.quotes(view.root, fid)
                             if lock - timedelta(minutes=55) <= C.utc(q["observed_at_utc"]) <= when]
                    if saved:
                        old, _ = market.answer(view.root, fixture, when, MARKET, until=lock + C.PRICE_LEAD)
                        if not old:
                            blind.append(fid)
            print("PRICE", day, at.isoformat(), len(fixtures), refused, dict(counts),
                  "eligible", usable, "receipt blind spots", blind, flush=True)


def common_cutoff():
    """First complete cutoff after the training freeze, evaluated even if some results are pending."""
    day = "2026-12-31"
    at = C.midnight(day) + timedelta(minutes=36)
    assert at > C.utc(SETTINGS["training_cutoff"])
    _, games, reports, _ = selection.ask_all(ROOT, day, lambda: at)
    rows, excluded = selection.rows_of(games, reports, SETTINGS)
    print("POST-FIT", at, len(games), len(rows), Counter(x["why"] for x in excluded),
          {k: r.get("error") for k, r in reports.items()})
    scores = results.Scores(ROOT, C.utc(C.read(ROOT / "v68/agents/pair-selection.json")["finished"]))
    found = [scores.of(r["fixture"], at) for r in rows]
    print("RESULTS", Counter(x[0] for x in found))
    full = [i for i, r in enumerate(rows) if r["engines"]["V65"] and r["engines"]["V66"]
            and r["engines"]["V65"]["parts"]["V64"]]
    if len(full) < 2:
        return
    q = [r["engines"] for r in rows]
    arms = variants(*[np.array([q[i][k]["grid"] for i in full]) for k in C.ENGINES],
                    np.array([q[i]["V65"]["parts"]["V64"] for i in full]),
                    np.array([q[i]["V67"]["parts"]["bookmakers"] for i in full]),
                    np.array([rows[i]["grid"] for i in full]), SETTINGS["weights"]["V65"] / (1-SETTINGS["weights"]["V66"]))
    for name, grids in arms.items():
        pairs, _ = M.best_pairs(grids, [selection.teams(rows[i]) for i in full])
        if pairs:
            _, _, i, j = pairs[0]
            actual = [found[full[k]] for k in (i, j)]
            lines = M.write(grids[i], grids[j], "B", floor=C.LEAST)
            hit = (tuple(tuple(x[1]) for x in actual) in {r[1:] for r in lines}
                   if lines and all(x[0] == "finished" for x in actual) else None)
            print("COMMON", name, len(full), [rows[full[k]]["fixture"]["fixture_id"] for k in (i, j)], actual, hit)


def variants(a, b, c, v64, books, base, w):
    return {"V68": base, "V67": c, "V67+V64": .5*(c+v64), "books+V64": .5*(books+v64),
            "no V66": w*a+(1-w)*c, "market": books, "V64": v64}


def audit(args):
    m, _, foot = study.gathered(args)
    p = study.chances(m)
    weights = np.zeros_like(p)
    held = []
    for day in sorted(set(m.day)):
        past = (m.day < day) & (m.known < C.midnight(day).timestamp())
        if past.sum() < study.LEAST:
            continue
        # Nested prior selection sees earlier days and earlier received results only.
        prior_days = [d for d in held if (past & (m.day == d)).any()]
        strength = study.STRENGTH
        if len(prior_days) >= 2:
            def loss(s):
                out = []
                for d in prior_days:
                    train = (m.day < d) & (m.known < C.midnight(d).timestamp())
                    w = study.fit(p[train], strength=s, steps=20000)
                    out.extend(-np.log(p[past & (m.day == d)] @ w))
                return np.mean(out)
            strength = min(study.STRENGTHS, key=loss)
        weights[m.day == day] = study.fit(p[past], strength=strength, steps=20000)
        held.append(day)
    ids = np.flatnonzero(np.isin(m.day, held))
    print("HELD", len(ids), held)
    if not len(ids):
        return
    w = weights[:, 0, None, None] / np.maximum(1-weights[:, 1, None, None], 1e-12)
    q = variants(*(m.q[k] for k in C.ENGINES), m.q["V64"], m.q["Bookmakers alone"], study.pooled(m, weights), w)
    # No fixed all-sample V68 weights in the historical comparison.
    pairs = study.separate(m, ids)
    base = study.played(m, q["V68"], pairs, "B")[0]
    for name, grids in q.items():
        hits, _ = study.played(m, grids, pairs, "B")
        print("ENGINE", name, len(ids), round(float(-np.log(grids[ids, *m.at[ids].T]).mean()), 6),
              sum(hits), len(hits), study.paired(hits, base))
    for name in M.STRATEGIES:
        hits, _ = study.played(m, q["V68"], pairs, name)
        print("LINES", name, sum(hits), len(hits), study.paired(hits, base))
    for keep in (.9, .925, .975, .99):
        hits, _ = study.played(m, q["V68"], pairs, "B", keep)
        print("KEEP", keep, sum(hits), len(hits), study.paired(hits, base))
    features(m, foot, q["V68"], ids)


def features(m, foot, grids, ids):
    history = football.statistics_log(ROOT)
    groups = {}
    for i in ids:
        ko = C.stamp(m.t[i])
        cutoff = ko - timedelta(hours=1)
        league = m.league[i]
        before = (foot.known < C.midnight(m.day[i]).timestamp()) & (foot.t >= m.t[i]-365*86400)
        same = [r for r in np.flatnonzero(before) if foot.rows[r][7] == league]
        low = len(same) >= 30 and foot.goals[same].sum()/len(same) < 2.4
        small = len(same) < 100
        recent = [foot.rows[r] for r in np.flatnonzero(before) if set(foot.rows[r][3:5]) & set(m.teams[i])][-10:]
        xg = sum(any(at <= cutoff.timestamp() and None not in values[:2] for at, values in history.get(str(r[2]), ())) for r in recent)
        f = {"fixture_id": str(m.ids[i]), "league_id": league, "kickoff_utc": ko.isoformat()}
        n = news.team_news(ROOT, f, cutoff)
        earlier, _ = market.answer(ROOT, f, ko-timedelta(hours=6), MARKET)
        flags = {"low": low, "small": small, "lineup": n["lineups_confirmed"], "injuries": n["missing"] is not None,
                 "xG5": xg >= 5, "two prices": bool(earlier)}
        g = grids[i]
        top = np.argsort(-g[M.EXACT], kind="stable")[:5]
        for label, yes in flags.items():
            groups.setdefault((label, bool(yes)), []).append((int(tuple(m.at[i]) in {M.CELLS[j] for j in top}), g[M.EXACT][top].sum()))
        if earlier:
            # Fixed, modest continuation of the observed six-hour to one-hour move.
            delta = m.q["Bookmakers alone"][i] - earlier["grid"]
            alt = np.maximum(g + .1*delta, 1e-12)
            alt /= alt.sum()
            groups.setdefault(("movement log gain", True), []).append((1, np.log(alt[tuple(m.at[i])]/g[tuple(m.at[i])])))
    for k, rows in groups.items():
        print("GROUP", k, len(rows), sum(x[0] for x in rows), round(float(sum(x[1] for x in rows)), 5))


if __name__ == "__main__":
    inventory()
    common_cutoff()
    with TemporaryDirectory() as scratch:
        audit(SimpleNamespace(root=ROOT, work=Path(scratch)))
