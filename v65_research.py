"""The football questions of V65's study: windows, chance creation, game states and price movement.

Called by ``v65_train.py --study``. Every idea is tested twice on matches that come after the ones it was
fitted on: alone (added to team strength) and beside V65's grid (added once the prices are in). An idea may
move a live score only when both ranges, widened for the number of ideas, lie above zero. Inputs that nobody
delivers are listed with the reason and never filled in.
"""
from collections import defaultdict, deque
from datetime import timedelta
import json
import math
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v51_sources as S
import v53_market as lists_of
import v64_data as data
import v64_model as M
import v64_train as T
import v65_model as X
import v65_state as G

WINDOWS = (5, 10, 20, 50)
PULL = 4.                                 # goals' worth of shrinkage towards what was expected
NOT_AVAILABLE = {
    "set-piece goals and expected goals from set pieces": "the provider's match statistics have no split by phase of play. Corners are tested instead",
    "counterattacks": "no provider in this project reports them",
    "big chances": "not in the provider's statistics",
    "tactical and manager changes": "coaches are not collected. A change of formation is tested from stored line-ups",
    "substitutions and bench strength": "the bench is not collected. Minutes played show substitutions only after a match",
    "replacement quality": "no verified measure of a replacement player exists here",
    "travel and weather": "not collected"}
COLUMNS = {**{f"attack over the last {n}": (i,) for i, n in enumerate(WINDOWS)}, **{f"defence over the last {n}": (4 + i,) for i, n in enumerate(WINDOWS)},
           "attack at this venue, last 10": (8,), "defence at this venue, last 10": (9,), "against similar opponents": (10, 11),
           "finishing: goals against measured xG": (12,), "corners for and against": (13, 14), "new to this competition": (15,),
           "4 days' rest or less": (16,), "4 or more matches in 14 days": (17,), "head to head": (18,), "goals conceded late in the half-time split": (19,)}
NEEDS = {12: 0, 13: 1, 14: 1, 19: 2}
WIDTH = 20


def _halftime(root):
    out = {}
    for folder in S._cache_dirs(root):
        for path in [*folder.glob("team_*.json"), *folder.glob("league_*.json"), *folder.glob("h2h_*.json")]:
            for k, v in ((data._json(path) or {}).get("halftime") or {}).items():
                if isinstance(v, (list, tuple)) and len(v) == 2 and all(type(x) is int and x >= 0 for x in v):
                    out[str(k)] = v
    return out


def _corners(root):
    out = {}
    for folder in S._cache_dirs(root):
        for path in folder.glob("stats_*.json"):
            sides = (data._json(path) or {}).get("teams") or {}
            got = tuple(data._number((sides.get(side) or {}).get("corners")) for side in ("home", "away"))
            if None not in got:
                out[path.stem[6:]] = got
    return out


def ratio(rows, real, expected, pull=PULL):
    """How far goals ran above what the opponents' strength led one to expect, shrunk, as a log ratio."""
    return math.log((sum(r[real] for r in rows) + pull)/(sum(r[expected] for r in rows) + pull)) if rows else 0.


def features(matches, settings, halftime, corners):
    """Every side's own features before each match, from its earlier matches only."""
    model = M.Strength(settings["strength"])
    x, full = np.zeros((len(matches), WIDTH, 2)), np.zeros((len(matches), 3, 2), dtype=bool)
    past, met, seen = defaultdict(lambda: deque(maxlen=50)), defaultdict(lambda: deque(maxlen=6)), defaultdict(int)
    for n, m in enumerate(matches):
        fid, t, home, away, hg, ag, league, extra = m
        power = {team: (lambda row: row[0] + row[1])(model._team(team, t)) for team in (home, away)}
        for side, (team, other) in enumerate(((home, away), (away, home))):
            rows, v = list(past[team]), x[n, :, side]
            for i, w in enumerate(WINDOWS):
                v[i], v[4 + i] = ratio(rows[-w:], 2, 3), ratio(rows[-w:], 4, 5)
            here = [r for r in rows if r[1] == side][-10:]
            v[8], v[9] = ratio(here, 2, 3), ratio(here, 4, 5)
            alike = [r for r in rows if abs(r[6] - power[other]) <= .2][-10:]
            v[10], v[11] = ratio(alike, 2, 3), ratio(alike, 4, 5)
            shots = [r for r in rows if r[7] is not None][-10:]
            if len(shots) >= 5:
                full[n, 0, side], v[12] = True, ratio(shots, 2, 7)
            flags = [r for r in rows if r[8] is not None][-10:]
            if len(flags) >= 5:
                full[n, 1, side] = True
                v[13], v[14] = (math.log((sum(r[i] for r in flags) + 5)/(5*len(flags) + 5)) for i in (8, 9))
            v[15] = seen[team, league] < 5
            if rows:
                v[16], v[17] = t - rows[-1][0] < 4.2, sum(t - r[0] < 14 for r in rows) >= 4
            v[18] = ratio(met[team, other], 0, 1)
            late = [r for r in rows if r[10] is not None][-20:]
            if len(late) >= 10:
                full[n, 2, side] = True
                v[19] = math.log((sum(r[10] for r in late) + PULL)/(.556*sum(r[4] for r in late) + PULL))
        lh, la = model.learn(m)
        xh, xa = extra[:2] if extra and extra[0] is not None and extra[1] is not None else (None, None)
        ch, ca = corners.get(fid, (None, None))
        ht = halftime.get(fid)
        ht = ht if ht and ht[0] <= hg and ht[1] <= ag else None
        past[home].append((t, 0, hg, lh, ag, la, power[away], xh, ch, ca, ag - ht[1] if ht else None))
        past[away].append((t, 1, ag, la, hg, lh, power[home], xa, ca, ch, hg - ht[0] if ht else None))
        met[home, away].append((hg, lh))
        met[away, home].append((ag, la))
        seen[home, league] += 1
        seen[away, league] += 1
    return x, full


def _own_and_other(x, columns):
    c = list(columns)
    return np.concatenate([x[:, c, 0], x[:, c, 1]], 1), np.concatenate([x[:, c, 1], x[:, c, 0]], 1)


def alone(h, expected, x, full):
    """Does an idea improve the goals expected from team strength? Fitted March to September, judged October on."""
    a, b = T._day("2026-03-01"), T._day("2026-10-01")
    usable = (h.league != M.FRIENDLY) & (expected[:, 4] >= M.KNOWN_MATCHES) & (expected[:, 5] >= M.KNOWN_MATCHES)
    fit, test, size, out = usable & (h.time >= a) & (h.time < b), usable & (h.time >= b), 40., []

    def table(m, columns):
        home, away = _own_and_other(x[m], columns)
        one, zero = np.ones((m.sum(), 1)), np.zeros((m.sum(), 1))
        return (np.vstack([np.hstack([one, zero, expected[m][:, [0]], zero, home]), np.hstack([zero, one, zero, expected[m][:, [2]], away])]),
                np.concatenate([h.goals[m, 0], h.goals[m, 1]]).astype(float))

    def solve(z, y):
        w = np.zeros(z.shape[1])
        w[2:4] = 1
        pull = np.r_[np.zeros(4), np.full(len(w) - 4, 20.)] + 1e-9
        for _ in range(12):
            rate = np.exp(np.clip(z@w, -4, 3))
            w = w + np.linalg.solve((z*(rate/(1 + rate/size))[:, None]).T@z + np.diag(pull), z.T@((y - rate)/(1 + rate/size)) - pull*w)
        return w
    for name, columns in COLUMNS.items():
        need = full[:, NEEDS[columns[0]]].all(1) if columns[0] in NEEDS else np.ones(len(x), dtype=bool)
        f, g = fit & need, test & need
        (z0, y), (z1, _), (t0, real), (t1, _) = table(f, ()), table(f, columns), table(g, ()), table(g, columns)
        w = solve(z1, y)
        got = T._count_loss(np.exp(t1@w), real, size) - T._count_loss(np.exp(t0@solve(z0, y)), real, size)
        spread = T.spread(got[:g.sum()] + got[g.sum():], np.floor(h.time[g]), .05/len(COLUMNS))
        out.append({"idea": name, "fitted_on": int(f.sum()), "coefficients": np.round(w[4:], 4).tolist(), **spread, "helps": spread["low"] > 0})
    return out


def _tilted(logs, home, away):
    z = logs + home[:, None, None]*np.minimum(X.H, 6) + away[:, None, None]*np.minimum(X.A, 6)
    q = np.exp(z - z.max((1, 2), keepdims=True))
    return q/q.sum((1, 2), keepdims=True)


def beside(m, place, x, full):
    """Does an idea still help beside V65's own grid? Fitted on the first walk-forward days, judged on the later ones."""
    days = sorted(set(m.day[m.tested]))
    cut = days[len(days)//2]
    at = np.array([place.get(r["id"], -1) for r in m.rows])
    logs, out = np.log(np.maximum(m.v65, X.FLOOR)), []
    fit, test = m.tested & (at >= 0) & (m.day < cut), m.tested & (at >= 0) & (m.day >= cut)
    for name, columns in COLUMNS.items():
        need = full[at, NEEDS[columns[0]]].all(1) if columns[0] in NEEDS else np.ones(len(at), dtype=bool)
        home, away = _own_and_other(x[at], columns)
        f, g = fit & need, test & need
        if f.sum() < 100 or g.sum() < 100:
            out.append({"idea": name, "matches": int(g.sum()), "gain": None, "why": "too few matches with this input", "helps": False})
            continue
        w = _slope(logs[f], home[f], away[f], m.score[f])
        q = _tilted(logs[g], home[g]@w, away[g]@w)
        spread = _gain(q, m.v65[g], m.score[g], m.day[g], .05/len(COLUMNS))
        out.append({"idea": name, "fitted_on": int(f.sum()), "coefficients": np.round(w, 4).tolist(), **spread, "helps": spread["low"] > 0})
    return out, str(cut)


def _slope(logs, home, away, score, pull=20.):
    """Newton steps on the penalised likelihood of a tilt by ``home@w`` goals of the home side and ``away@w`` of the away side."""
    w = np.zeros(home.shape[1])
    th, ta = np.minimum(X.H, 6).astype(float), np.minimum(X.A, 6).astype(float)
    n = np.arange(len(score))
    for _ in range(25):
        q = _tilted(logs, home@w, away@w)
        eh, ea = (q*th).sum((1, 2)), (q*ta).sum((1, 2))
        vh, va, c = (q*th*th).sum((1, 2)) - eh*eh, (q*ta*ta).sum((1, 2)) - ea*ea, (q*th*ta).sum((1, 2)) - eh*ea
        slope = home.T@(th[score[n, 0], score[n, 1]] - eh) + away.T@(ta[score[n, 0], score[n, 1]] - ea) - 2*pull*w
        bend = (home*vh[:, None]).T@home + (away*va[:, None]).T@away + (home*c[:, None]).T@away + (away*c[:, None]).T@home + 2*pull*np.eye(len(w))
        move = np.linalg.solve(bend, slope)
        w = w + move
        if np.abs(move).max() < 1e-8:
            break
    return w


def _gain(q, base, score, days, level=.05):
    n = np.arange(len(score))
    f = lambda g: np.log(np.maximum(g[n, score[:, 0], score[:, 1]], 1e-12))                       # noqa: E731
    return T.spread(f(q) - f(base), days, level)


# ------------------------------------------------------------------ game states

def _goal_minutes(root):
    """Minutes of recorded goals from stored match events, own goals and penalties included, shoot-outs not."""
    from zz_agent_tools import DIR
    out, reds, matches = [], 0, 0
    for path in sorted((Path(root) / DIR / "player_games").glob("*.json")):
        events = (data._json(path) or {}).get("events") or []
        matches += bool(events)
        for e in events:
            if e.get("type") == "Goal" and e.get("detail") != "Missed Penalty" and type(e.get("minute")) is int:
                out.append(e["minute"])
            reds += e.get("type") == "Card" and "Red" in str(e.get("detail"))
    return out, {"matches_with_events": matches, "red_cards": reds}


def game_states(root, h, expected, settings, m):
    halftime, line = _halftime(root), settings["strength_line"]
    known = [halftime.get(r[0]) for r in h.matches]
    full = np.array([[r[4], r[5]] for r in h.matches], dtype=float)
    ok = np.array([k is not None and k[0] <= r[4] and k[1] <= r[5] for k, r in zip(known, h.matches)])
    ok &= (h.league != M.FRIENDLY) & (expected[:, 4] >= M.KNOWN_MATCHES) & (expected[:, 5] >= M.KNOWN_MATCHES)
    first = np.array([k if good else (0, 0) for k, good in zip(known, ok)], dtype=float)
    rates = np.stack([np.exp(line[0] + line[1]*expected[:, 0]), np.exp(line[2] + line[3]*expected[:, 2])], 1)
    fit = ok & (h.time >= T._day("2025-08-01")) & (h.time < T._day("2026-10-01"))
    test = ok & (h.time >= T._day("2026-10-01"))
    model = G.fit(rates[fit], first[fit], (full - first)[fit])
    dynamic, neutral = G.final_grids(rates[test], model), G.final_grids(rates[test], model, neutral=True)
    static = np.array([M.goal_grid(a, b, settings["shape"]) for a, b in rates[test]])
    corrected = static*dynamic/np.maximum(neutral, 1e-15)
    corrected /= corrected.sum((1, 2), keepdims=True)
    score, days = np.minimum(full[test].astype(int), X.G - 1), np.floor(h.time[test])
    loss = lambda q: round(-float(np.log(np.maximum(q[np.arange(len(score)), score[:, 0], score[:, 1]], 1e-12)).mean()), 5)      # noqa: E731
    minutes, seen = _goal_minutes(root)
    shape, profile = G.minute_shape(minutes)
    # Beside V65: does the part of the final score that comes from game states still help once the prices are in?
    at = np.flatnonzero(m.tested)
    lam = np.array([((q*X.H).sum(), (q*X.A).sum()) for q in m.v65[at]])/model["level"]
    effect = np.log(np.maximum(G.final_grids(lam, model), 1e-15)) - np.log(np.maximum(G.final_grids(lam, model, neutral=True), 1e-15))
    moved = np.log(np.maximum(m.v65[at], X.FLOOR)) + effect
    moved = np.exp(moved - moved.max((1, 2), keepdims=True))
    moved /= moved.sum((1, 2), keepdims=True)
    beside_v65 = _gain(moved, m.v65[at], m.score[at], m.day[at])
    alone_gain = _gain(corrected, static, score, days)
    example = (1.45, 1.05)
    exact, (drawn, about) = G.chain(example, model, shape), G.simulate(example, model, shape)
    return {"fitted": model, "minute_shape": [round(float(x), 5) for x in shape], "minutes": {**profile, **seen, "note": "added time is stored as minute 45 or 90 and left out"},
            "test_matches": int(test.sum()), "log_loss": {"static goal model": loss(static), "half-time model with score effects": loss(dynamic),
                                                         "half-time model without them": loss(neutral), "static model corrected for score effects": loss(corrected)},
            "score_effects_against_none": _gain(dynamic, neutral, score, days), "half_time_model_against_static": _gain(dynamic, static, score, days),
            "correction_alone": alone_gain, "correction_beside_v65": beside_v65, "live_weight": 1. if alone_gain["low"] > 0 and beside_v65["low"] > 0 else 0.,
            "simulation_check": {"rates": example, **about, "largest_difference_from_exact": round(float(np.abs(exact - drawn).max()), 5),
                                 "within_four_standard_errors": bool(np.abs(exact - drawn).max() <= 4*about["largest_standard_error"])}}


# ------------------------------------------------------------------ price movement

LEADS = (120, 360, 720)


def movement(root, m, settings):
    """Is where the prices came from worth more than where they are? The move from 2, 6 or 12 hours before kickoff
    to one hour before is added to V65's grid with one fitted strength. Below zero: moves are partly taken back."""
    logs, out = np.log(np.maximum(m.v65, X.FLOOR)), {}
    late, early = {}, {lead: {} for lead in LEADS}
    for i in np.flatnonzero(m.tested):
        r = m.rows[i]
        quotes = V.load_quotes(Path(root), r["id"])
        for lead in (60, *LEADS):
            found = lists_of.snapshots(quotes, cutoff=r["kickoff"] - timedelta(minutes=lead), kickoff=r["kickoff"])["books"]
            if len(found) >= data.MIN_BOOKS:
                # The same bookmakers at both times, or a change of bookmakers would look like a move.
                (late if lead == 60 else early[lead])[i] = {k: b["prices"] for k, b in found.items()}
    cut = sorted(set(m.day[m.tested]))[len(set(m.day[m.tested]))//2]
    for lead in LEADS:
        rows, step = [], []
        for i, then in early[lead].items():
            both = sorted(set(then) & set(late.get(i, ())))
            if len(both) < data.MIN_BOOKS:
                continue
            a, b = (M.score_grid([x[k] for k in both], settings["margin_method"], settings["shape"]) for x in (then, late[i]))
            rows.append(i)
            step.append(np.log(np.maximum(b, 1e-9)) - np.log(np.maximum(a, 1e-9)))
        rows, step = np.array(rows, dtype=int), np.array(step)
        f = m.day[rows] < cut if len(rows) else np.zeros(0, dtype=bool)
        if f.sum() < 100 or (~f).sum() < 100:
            out[f"{lead} minutes"] = {"matches": int((~f).sum()), "gain": None, "why": "too few matches priced at both times by the same three bookmakers"}
            continue
        ladder = np.linspace(-1, 1, 41)

        def value(w, keep):
            z = logs[rows[keep]] + w*step[keep]
            q = np.exp(z - z.max((1, 2), keepdims=True))
            return q/q.sum((1, 2), keepdims=True)
        n = lambda keep: (np.arange(keep.sum()), m.score[rows[keep], 0], m.score[rows[keep], 1])      # noqa: E731
        total = [np.log(np.maximum(value(w, f)[n(f)], 1e-12)).sum() - 20*w*w for w in ladder]
        best = float(ladder[int(np.argmax(total))])
        size = np.abs(step).mean((1, 2))
        out[f"{lead} minutes"] = {"fitted_on": int(f.sum()), "strength": round(best, 2), "mean_absolute_log_move": round(float(size.mean()), 4),
                                  "unmoved": int((size < 1e-9).sum()), **_gain(value(best, ~f), m.v65[rows[~f]], m.score[rows[~f]], m.day[rows[~f]], .05/len(LEADS))}
    return {"judged_from": str(cut), "leads": out, "live_weight": 0. if not all((r.get("low") or 0) > 0 for r in out.values()) else 1.}


def study(root, m, more):
    h, settings, _ = more
    expected = T.replay(h.matches, settings["strength"])
    x, full = features(h.matches, settings, _halftime(root), _corners(root))
    place = {r[0]: i for i, r in enumerate(h.matches)}
    one = alone(h, expected, x, full)
    two, cut = beside(m, place, x, full)
    both = {r["idea"] for r in one if r["helps"]} & {r["idea"] for r in two if r["helps"]}
    return {"ideas_alone": one, "ideas_beside_v65": two, "ideas_beside_judged_from": cut, "ideas_used": sorted(both),
            "game_states": game_states(root, h, expected, settings, m), "price_movement": movement(root, m, settings), "not_available": NOT_AVAILABLE}


# ------------------------------------------------------------------ report

def _table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + " --- |"*len(head), *("| " + " | ".join(str(c) for c in r) + " |" for r in rows), ""]


def _span(g):
    return f"{g['gain']:+.4f} ({g['low']:+.4f} to {g['high']:+.4f})" if g and g.get("gain") is not None else (g or {}).get("why") or "not tested"


def report(r):
    c, s, p = r["combination"], r["game_states"], r["price_movement"]
    d, w = c["decision"], c["walk_forward"]
    fit = c["final_fit"]
    out = ["# V65: tests of the combined engine", "", f"Made {r['made'][:16].replace('T', ' ')} UTC by `python v65_train.py --study`. Rules: `protocol.json`, written before any combination "
           "was scored. Numbers: `results.json`. Training matches: `manifest.json`.", "",
           "**All of this is exploratory.** The days had been looked at when V64 was built, and two forms of the combination were tried. A replay is not a live result. "
           "Better accuracy than V63 is **not proven**. It needs fresh days after 28 December 2026.", "",
           "A gain is the difference in log probability of the real score per match. Above zero is better. Ranges are 95% and resample whole days.", "",
           "## The combination", "", f"{w['matches']} matches on {w['days']} days, {w['from']} to {w['through']}. Every day used weights fitted on earlier days.", ""]
    out += _table(("Form, in the protocol's order", "Gain on V63", "Allowed"), [(t["form"].replace("_", "-"), _span(t["gain_on_v63"]), "yes" if t["passes"] else "no") for t in d["tried"]])
    out += [f"**Used: {fit['form'].replace('_', '-')}, {fit['weights']['v63']:.0%} V63 and {fit['weights']['v64']:.0%} V64.** Drawing whole days again moves V64's share between "
            f"{fit['range_95_resampling_days']['linear']['v64']['low']:.0%} and {fit['range_95_resampling_days']['linear']['v64']['high']:.0%}, so the exact share is uncertain. "
            f"On average the combination moves {fit['mean_moved_from_v63']:.1%} of V63's chance mass to other scores.", ""] if d["mode"] == "combined" else ["**No form passed. V65 uses V63's grid unchanged.**", ""]
    out += _table(("Engine", "Log loss", "Brier", "Real score among its five likeliest (expected)"),
                  [(k.upper() if k != "market" else "Exact-score prices alone", v["log_loss"], v["brier"], f"{v['in_five_likeliest']} ({v['expected_in_five']})") for k, v in c["arms"].items()])
    out += _table(("V65 against", "Gain", "Chance of no gain, corrected for three looks"),
                  [(k.upper() if k != "market" else "Exact-score prices alone", _span(c["gains_by_form"][fit["form"]][k]), c["holm"][k]["corrected"]) for k in ("v63", "v64", "market")])
    lowest = min(c["arms"], key=lambda k: c["arms"][k]["log_loss"])
    out += [*([f"{lowest.upper() if lowest != 'market' else 'The exact-score prices'} alone had the lowest log loss on these days, not V65.", ""] if lowest != "v65" else []), "### Doubles: same kick-off, paired by fixture number, each match once", ""]
    b = c["doubles"]
    out += _table(("Engine", "Hits of " + str(b["doubles"]), "Expected", "95% range of the hit rate"),
                  [(k.upper() if k != "market" else "Prices alone", v["hits"], v["expected"], f"{v['hit_rate_range'][0]:.1%} to {v['hit_rate_range'][1]:.1%}") for k, v in b["arms"].items()])
    out += [f"V65 gained {b['gained_on_v63']} and lost {b['lost_to_v63']} hits against V63 and shares {b['mean_shared_lines_with_v63']:.2f} of 5 lines with it.", "",
            f"Dependence between the two matches: a shared goal climate, fitted on earlier days, changed the joint log probability by {_span(c['dependence'])} per pair on "
            f"{c['dependence']['judged_pairs']} later pairs. Strength on all days: {c['dependence']['tie_on_all_days']:+.2f}, where 0 is independence. It is not used. The two matches are treated as independent.", "",
            "### Rejected ideas again", ""]
    out += _table(("Rule for the five lines", "Hits", "Expected"), [(k, f"{v['hits']} of {v['doubles']}", v["expected"]) for k, v in sorted(c["line_rules"].items(), key=lambda x: -x[1]["expected"])])
    five, others = c["line_rules"]["five likeliest pairs"], {k: v for k, v in c["line_rules"].items() if k != "five likeliest pairs"}
    more = [k for k, v in others.items() if v["hits"] > five["hits"]]
    out += [f"The likeliest five stay: every other rule expects fewer hits. {'Hit more often in this sample: ' + ', '.join(more) + '. ' if more else 'No other rule hit more often. '}"
            "Differences of a few hits are what chance alone produces.", "", "### Low scores, away wins, underdogs, heavy wins", ""]
    out += _table(("Event", "Real", "V63 expected (z)", "V65 expected (z)"), [(k, v["real"], f"{c['calibration']['v63'][k]['expected']} ({c['calibration']['v63'][k]['z']:+.1f})", f"{v['expected']} ({v['z']:+.1f})")
                                                                            for k, v in c["calibration"]["v65"].items()])
    for name, g in c["subgroups"]["v65"].items():
        out.append(f"* **{name}** ({g['matches']} matches): " + ", ".join(f"{k} {v['real']} against {v['expected']} expected" for k, v in g.items() if isinstance(v, dict)) + ".")
    odd = [k for k, v in c["calibration"]["v65"].items() if abs(v["z"]) >= 2]
    out += ["", ("More than two standard errors away: " + ", ".join(odd) + ". One of many events checked, so it is watched and not corrected by hand." if odd else
                 "None is more than two standard errors away, so no score is raised or lowered by hand."), "", "## Football ideas", "",
            f"Ranges are widened for {len(r['ideas_alone'])} ideas. Alone: added to team strength, fitted March to September, judged from October. Beside V65: fitted before {r['ideas_beside_judged_from']} "
            "and judged from that day.", ""]
    two = {x["idea"]: x for x in r["ideas_beside_v65"]}
    out += _table(("Idea", "Alone", "Beside V65", "Used"), [(x["idea"], _span(x), _span(two[x["idea"]]), "yes" if x["idea"] in r["ideas_used"] else "no") for x in r["ideas_alone"]])
    f = s["fitted"]
    out += ["## Game states", "", f"Second-half goals of {2*f['matches']:,} sides, each compared with what its strength and its own first half led one to expect.", ""]
    out += _table(("At half-time a side is", "Goals against expectation", "Standard error", "Before strength is separated", "Sides"),
                  [(k, f"{f['multiplier'][k]:.3f}", f["standard_error"][k], f"{f['without_separating_strength'][k]:.3f}", f"{f['sides'][k]:,}") for k in G.STATES])
    behind, level, ahead = (f["multiplier"][k] - 1 for k in ("behind by 1", "level", "ahead by 2 or more"))
    out += [f"Against its own strength a side that is one behind scores {behind:+.1%}, a level side {level:+.1%} and a side two or more ahead {ahead:+.1%}. The fourth column shows "
            "the same numbers when strength is not separated first: they mix the effect of the score with which side is better.", ""]
    out += _table((f"Model on {s['test_matches']:,} later matches", "Log loss"), list(s["log_loss"].items()))
    out += [f"* Score effects against none: {_span(s['score_effects_against_none'])}.", f"* Correcting the static goal model by them: {_span(s['correction_alone'])}.",
            f"* Correcting V65's grid by them: {_span(s['correction_beside_v65'])}. Live weight: {s['live_weight']:g}.",
            f"* Goal minutes: {s['minutes']['goals']} goals from {s['minutes']['matches_with_events']} matches with stored events, and {s['minutes']['red_cards']} red cards. Too few to "
            "measure windows after 60 or 75 minutes, first goals or red cards by themselves.",
            f"* Simulation against the exact calculation: {s['simulation_check']['draws']:,} draws, largest difference {s['simulation_check']['largest_difference_from_exact']}, "
            f"largest standard error {s['simulation_check']['largest_standard_error']}.", "", "## Price movement", "",
            f"The move from an earlier moment to one hour before kick-off, by the same bookmakers, added to V65's grid. Judged from {p['judged_from']}.", ""]
    out += _table(("From", "Fitted strength", "Gain", "Matches"), [(k, v.get("strength", ""), _span(v), v.get("matches", "")) for k, v in p["leads"].items()])
    out += [f"Live weight: {p['live_weight']:g}.", "", "## Not available", ""]
    out += [f"* **{k}**: {v}." for k, v in r["not_available"].items()]
    return "\n".join(out) + "\n"
