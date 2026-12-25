"""Offline tests of ideas for V63's weak spots, on matches whose forecasts were frozen before kickoff.

    python v63_research.py [--root data] [--at <UTC time>] [--out FILE.json] [--report FILE.md] [--archive]

Reads stored files, writes only the report it is asked for. No live module imports it, so nothing here can
reach a pick. The questions came from the losses of 25 and 26 December 2026; the answers may not be fitted to
them. Rules, ideas, settings and the final period are fixed in ``research/v63_repair_protocol.json``.

* **Sample**: every prospective frozen match with a verified 90-minute score, once (``v62_shadow.games``).
  The baseline is V63 as registered: half the V58 grid, half the bookmaker grid frozen beside it.
* **Walk-forward**: a day's setting is chosen only from matches of earlier Sydney days whose results and
  corrections had been received before that day's first cutoff.
* **Forced change**: every fold may keep V63 when no other setting is clearly better on earlier matches. So
  that "it kept V63" is not mistaken for "it was not tested", the best *changed* setting is scored as well.
* **Archive** (``--archive``, about two minutes): the same ideas on every settled league match with usable
  prices an hour before kickoff. There the first half is the grid before V52's layer, so it is close to V63 and
  not V63. More matches, weaker match. Results count as public 2 h 15 min after kickoff.
* **Final period**: the days from ``FINAL_FROM`` on are reported apart. No idea, setting or stopping rule
  was changed after they were scored.
* **Uncertainty**: whole Sydney days are resampled, because matches of one day share conditions. With eight
  ideas tried, the strict range allows for all of them. "Better" needs the strict range above zero in the
  earlier period and a gain in the final one. Everything else is "not proven".
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v52_score_shape as shape
import v53_slate as slate
import v59_research as E
import v62_shadow as shadow
import v56_double as base
from zz_agent_tools import read, wilson

VERSION = "v63-research-1"
PROTOCOL = Path(__file__).with_name("research") / "v63_repair_protocol.json"
FINAL_FROM = "2026-12-22"
MIN_TRAIN, MIN_DAYS = 200, 5
H, A = shape.H, shape.A
PENALTY = 2.0                 # log-likelihood points a changed setting must win back in training


def norm(q):
    q = np.maximum(np.asarray(q, dtype=float), 1e-15)
    return q/q.sum()


# ------------------------------------------------------------------ ideas: (settings, change); the first is V63

def outer(r, w):
    """Another share of bookmaker prices in the outer blend."""
    return (1-w)*r["v58"] + w*r["market"]


def zero_goals(r, s):
    """Make "this team does not score" more or less likely, for both teams alike."""
    return norm(r["v63"]*np.exp(s*((H == 0).astype(float) + (A == 0)))) if s else r["v63"]


def low_scores(r, s):
    """Separate factors for 0-0, the two one-goal wins, and 1-1."""
    if not any(s):
        return r["v63"]
    out = r["v63"].copy()
    for cells, x in ((((0, 0),), s[0]), (((1, 0), (0, 1)), s[1]), (((1, 1),), s[2])):
        for c in cells:
            out[c] *= np.exp(x)
    return norm(out)


def _towards(r, rates, s):
    if not s or not rates:
        return r["v63"]
    own = [float((r["v63"]*side).sum()) for side in (H, A)]
    move = [s*np.log(min(max(x/y, .5), 2.)) for x, y in zip(rates, own)]
    return norm(r["v63"]*np.exp(move[0]*np.minimum(H, 5) + move[1]*np.minimum(A, 5)))


def form(r, s):
    """Lean towards goals scored and conceded in both teams' own matches (attack and defence)."""
    return _towards(r, r["history"], s)


def venue(r, s):
    """The same from the home side's home matches and the away side's away matches."""
    return _towards(r, r["venue"], s)


def spread(r, s):
    """Allow the match to be slower or livelier than expected: more 0-0 and more high scores."""
    if not s:
        return r["v63"]
    t = np.minimum(H + A, 8)
    return (norm(r["v63"]*np.exp(s*t)) + norm(r["v63"]*np.exp(-s*t)))/2


def sharpen(r, s):
    return norm(r["v63"]**s) if s != 1 else r["v63"]


def thin_evidence(r, s):
    """Flatten or sharpen only matches with little evidence at the lock."""
    return sharpen(r, s) if r["evidence"] == "low" else r["v63"]


IDEAS = {
    "Share of bookmaker prices": ((.5, 0., .25, .75, 1.), outer),
    "Zero-goal chance": ((0., -.2, -.15, -.1, -.05, .05, .1, .15, .2), zero_goals),
    "0-0, 1-0 and 1-1 separately": (tuple((a, b, c) for a in (0., -.15, .15) for b in (0., -.1, .1) for c in (0., -.1, .1)), low_scores),
    "Attack and defence form": ((0., .05, .1, .2, .3), form),
    "Home and away form": ((0., .05, .1, .2, .3), venue),
    "Slower or livelier match": ((0., .05, .1, .15, .2), spread),
    "Sharper or flatter scores": ((1., .9, .95, 1.05, 1.1), sharpen),
    "Thin evidence": ((1., .8, .9, 1.1), thin_evidence),
}


# ------------------------------------------------------------------ sample

def _rates(value):
    try:
        pair = [float(x) for x in value]
        return pair if len(pair) == 2 and all(.05 < x < 8 for x in pair) else None
    except (TypeError, ValueError):
        return None


def cup(f):
    text = str(f.get("competition") or "").casefold()
    return any(w in text for w in ("cup", "copa", "coupe", "pokal", "taça", "trophy", "coppa", "beker", "super"))


def sample(root, now):
    """The frozen matches of ``v62_shadow.games`` with V63's blend and the evidence stored with each."""
    rows = shadow.games(root, now, V._results(Path(root)))
    folder = Path(root) / V.OUT_NAME / "v52_game_sets"
    for r in rows:
        ev = (read(folder / r["day"] / (r["id"] + ".json")) or {}).get("evidence") or {}
        r.update(v63=(r["v58"] + r["market"])/2, history=_rates(ev.get("history_expected_goals")),
                 venue=_rates(ev.get("venue_expected_goals")), evidence=(ev.get("evidence_quality") or {}).get("label"),
                 lineups=bool(ev.get("lineups_confirmed")), cup=cup(r["fixture"]))
    return rows


# ------------------------------------------------------------------ measures

EVENTS = {"0-0": (H == 0) & (A == 0), "1-0": (H == 1) & (A == 0), "0-1": (H == 0) & (A == 1), "1-1": (H == 1) & (A == 1),
          "home team scores 0": H == 0, "away team scores 0": A == 0, "0 or 1 goal": H + A < 2, "up to 2 goals": H + A < 3,
          "5 or more goals": H + A > 4}


def calibration(rows, name):
    """Expected and real number of matches with each low-score event, and how surprising the difference is."""
    out = {}
    for label, mask in EVENTS.items():
        p = np.array([float(r[name][mask].sum()) for r in rows])
        real, sd = sum(bool(mask[r["score"]]) for r in rows), float(np.sqrt((p*(1-p)).sum()))
        out[label] = {"expected": round(float(p.sum()), 1), "real": int(real), "z": round((real - float(p.sum()))/sd, 2) if sd else None}
    return out


def measures(rows, name):
    if not rows:
        return {"games": 0}
    got = shadow.single(rows, name)
    brier = np.mean([1 + float((r[name]**2).sum()) - 2*float(r[name][r["score"]]) for r in rows])
    return {**{k: got[k] for k in ("games", "log_loss", "exact", "top_five", "top_five_expected", "median_rank")},
            "brier": round(float(brier), 5), "days": len({r["day"] for r in rows})}


def walk(rows, name, *, forced=False):
    """Adds the idea's grid to every row of a day with enough earlier evidence. Returns the settings used.

    ``forced``: V63 itself is not allowed as an answer (stored under ``name + " forced"``)."""
    settings, change = IDEAS[name]
    table = np.array([[-np.log(max(float(change(r, s)[r["score"]]), 1e-12)) for s in settings] for r in rows])
    used = {}
    for day in sorted({r["day"] for r in rows}):
        held = [i for i, r in enumerate(rows) if r["day"] == day]
        first = min(rows[i]["cutoff"] for i in held)
        past = [i for i, r in enumerate(rows) if r["day"] < day and r["known"] < first]
        if len(past) < MIN_TRAIN or len({rows[i]["day"] for i in past}) < MIN_DAYS:
            continue
        cost = table[past].sum(0) + PENALTY*(np.arange(len(settings)) > 0)
        if forced:
            cost[0] = np.inf
        best = int(cost.argmin())
        used[day] = settings[best]
        for i in held:
            rows[i][name + " forced" if forced else name] = change(rows[i], settings[best])
    return used


def gain(rows, name, level):
    groups = defaultdict(list)
    for r in rows:
        groups[r["day"]].append(float(np.log(max(r[name][r["score"]], 1e-12)) - np.log(max(r["v63"][r["score"]], 1e-12))))
    return E.day_range(groups, level=level) if len(groups) > 1 else None


def tested(rows, names=None):
    out = []
    for name in names or IDEAS:
        settings = IDEAS[name][0]
        used, forced = walk(rows, name), walk(rows, name, forced=True)
        held = [r for r in rows if name in r]
        early, final = ([r for r in held if (r["day"] >= FINAL_FROM) is late] for late in (False, True))
        row = {"name": name, "settings_tried": len(settings), "days_left_as_v63": sum(s == settings[0] for s in used.values()),
               "last_setting": used[max(used)] if used else None, "last_forced_setting": forced[max(forced)] if forced else None}
        for label, part in (("earlier", early), ("final", final)):
            normal, strict = gain(part, name, .05), gain(part, name, .05/len(IDEAS))
            other = gain(part, name + " forced", .05)
            row[label + "_forced"] = other and {k: round(v, 5) if isinstance(v, float) else v for k, v in other.items()}
            row[label] = normal and {**{k: round(v, 5) if isinstance(v, float) else v for k, v in normal.items()},
                                     "strict_low": round(strict["low"], 5), "strict_high": round(strict["high"], 5),
                                     "doubles": shadow.doubles(part, name), "doubles_v63": shadow.doubles(part, "v63")}
        a, b = row["earlier"], row["final"]
        keeps = bool(used) and row["days_left_as_v63"] == len(used)
        row["verdict"] = ("V63 kept on every day" if keeps and a else"not enough data" if not a or not b else "better, needs forward days" if a["strict_low"] > 0 and b["gain"] > 0
                          else "worse" if a["high"] < 0 else "not proven")
        out.append(row)
    return out


# ------------------------------------------------------------------ concentration of the five lines

def capped(a, b, most):
    """The five likeliest lines with no single score of one match on more than ``most`` of them."""
    (ta, _, _), (tb, _, _) = slate._leg_top(a), slate._leg_top(b)
    picked, count = [], Counter()
    for p, x, y in sorted(((pa*pb, x, y) for pa, x in ta for pb, y in tb), key=lambda c: (-c[0], c[1], c[2])):
        if count["a", x] < most and count["b", y] < most:
            picked.append((p, x, y))
            count["a", x] += 1
            count["b", y] += 1
        if len(picked) == 5:
            break
    return picked


def concentration(rows):
    """Do lines that repeat one score hit less often than their own estimate? Would a cap help?

    Pairs kick off together and are formed by fixture id alone, each match once."""
    groups = defaultdict(list)
    for r in rows:
        groups[r["day"], r["kickoff"]].append(r)
    out = defaultdict(lambda: {"doubles": 0, "expected": 0., "hits": 0})
    for _, group in sorted(groups.items()):
        ordered = sorted(group, key=lambda r: r["id"])
        for a, b in zip(ordered[::2], ordered[1::2]):
            if not base.distinct(a["fixture"], b["fixture"]):
                continue
            real = (a["score"], b["score"])
            got = slate.five_of(slate._leg_top(a["v63"]), slate._leg_top(b["v63"]))
            if not got:
                continue
            most = max(Counter(x[1] for x in got[1]).most_common(1)[0][1], Counter(x[2] for x in got[1]).most_common(1)[0][1])
            sets = {"all": got[1], "one score on 4 or 5 lines" if most >= 4 else "one score on at most 3 lines": got[1],
                    **{f"capped at {n}": capped(a["v63"], b["v63"], n) for n in (2, 3)}}
            for label, lines in sets.items():
                out[label]["doubles"] += 1
                out[label]["expected"] += sum(x[0] for x in lines)
                out[label]["hits"] += any((x[1], x[2]) == real for x in lines)
    return {k: {**v, "expected": round(v["expected"], 2), "range": wilson(v["hits"], v["doubles"])} for k, v in out.items()}


def favourite_scores(rows):
    """How often each score leads a match's own list, and how often it then came in."""
    seen = defaultdict(lambda: [0, 0., 0])
    for r in rows:
        p, cell = slate._leg_top(r["v63"])[0][0]
        row = seen[f"{cell[0]}-{cell[1]}"]
        row[0], row[1], row[2] = row[0] + 1, row[1] + p, row[2] + (r["score"] == cell)
    return {k: {"matches": n, "expected": round(p, 1), "came_in": w} for k, (n, p, w) in sorted(seen.items(), key=lambda x: -x[1][0])}


def archive_sample(root):
    """Every settled league match with prices usable 60 minutes before kickoff, in the form of ``sample``."""
    import v47_archive as archive
    import v49_dc_challenger as C
    import v51_model as M
    import v51_research as R
    import v59_run as nightly
    from datetime import timedelta
    nightly._ROOT = Path(root)
    for path in sorted((archive._dir(Path(root)) / "odds").glob("*.json")):
        nightly._ARCHIVE.update((archive._read(path, {}) or {}).get("fixtures") or {})
    rows = []
    for r in R.settled(Path(root)):
        try:
            market = nightly._grid_at(r, 60)
            if market is None:
                continue
            ko = V.utc(r["kickoff_utc"])
            first, market = shape.grid(M.to_matrix(C.smooth(r["probs"]))), shape.grid(market)
            rows.append({"id": str(r["fixture_id"]), "day": r["day"], "cutoff": ko - timedelta(minutes=60), "kickoff": ko,
                         "known": ko + E.KNOWN_AFTER, "score": E.score_index(r), "v58": first, "market": market,
                         "v63": (first + market)/2, "history": None, "venue": None, "evidence": None,
                         "fixture": {"fixture_id": str(r["fixture_id"]), "home_team_id": r["teams"][0], "away_team_id": r["teams"][1],
                                     "home_team": str(r["teams"][0]), "away_team": str(r["teams"][1])}})
        except V.BAD:
            continue
    return sorted(rows, key=lambda r: (r["cutoff"], r["id"]))


ARCHIVE_IDEAS = ("Share of bookmaker prices", "Zero-goal chance", "0-0, 1-0 and 1-1 separately", "Slower or livelier match",
                 "Sharper or flatter scores")


def archive_report(root):
    rows = archive_sample(root)
    days = sorted({r["day"] for r in rows})
    return {"note": "close to V63, not V63: its first half is the grid before V52's layer", "games": len(rows), "days": len(days),
            "from": days[0], "to": days[-1], "calibration": {"all": calibration(rows, "v63")}, "concentration": concentration(rows),
            "ideas": tested(rows, ARCHIVE_IDEAS)}


# ------------------------------------------------------------------ report

def report(root, now):
    rows = sample(root, now)
    early, final = ([r for r in rows if (r["day"] >= FINAL_FROM) is late] for late in (False, True))
    parts = {"leagues": [r for r in rows if not r["cup"]], "cups": [r for r in rows if r["cup"]],
             **{f"evidence {k}": [r for r in rows if r["evidence"] == k] for k in ("low", "medium", "high")},
             "line-ups confirmed": [r for r in rows if r["lineups"]], "no line-ups": [r for r in rows if not r["lineups"]],
             "0-0 chance 9% or more": [r for r in rows if r["v63"][0, 0] >= .09]}
    days = sorted({r["day"] for r in rows})
    return {"version": VERSION, "research_only": True, "live_change": False, "as_of": now.isoformat(), "games": len(rows),
            "days": len(days), "from": days[0] if days else None, "to": days[-1] if days else None, "final_from": FINAL_FROM,
            "models": {label: {k: measures(part, k) for k in ("v58", "market", "v63")}
                       for label, part in (("all", rows), ("earlier", early), ("final", final))},
            "calibration": {label: calibration(part, "v63") for label, part in (("all", rows), ("earlier", early), ("final", final))},
            "groups": {k: {**measures(part, "v63"), "calibration": calibration(part, "v63") if part else None} for k, part in parts.items()},
            "favourite_scores": favourite_scores(rows), "concentration": concentration(rows), "ideas": tested(rows)}


def _ideas_table(ideas):
    L = ["", "| Idea | Days that kept V63 | Forced change: gain per match, earlier days | Final days, 95% range | Verdict |",
         "| --- | --- | --- | --- | --- |"]
    for r in ideas:
        a, b = r["earlier_forced"], r["final_forced"]
        cell = lambda x: f"{x['gain']:+.4f} ({x['low']:+.4f} to {x['high']:+.4f})" if x else "not enough days"  # noqa: E731
        days = (r["earlier"] or {}).get("days", 0) + (r["final"] or {}).get("days", 0)
        L.append(f"| {r['name']} | {r['days_left_as_v63']} of {days} | {cell(a)} | {cell(b)} | {r['verdict']} |")
    return L


def markdown(rep):
    L = [f"{rep['games']:,} matches frozen before kickoff, {rep['from']} to {rep['to']} ({rep['days']} Sydney days). "
         f"Days from {rep['final_from']} are the final period. Replays only: none of these is a live result.", "",
         "| Event | Expected | Real | Final period, expected | Real |", "| --- | --- | --- | --- | --- |"]
    for k, a in rep["calibration"]["all"].items():
        b = rep["calibration"]["final"][k]
        L.append(f"| {k} | {a['expected']} | {a['real']} | {b['expected']} | {b['real']} |")
    L += _ideas_table(rep["ideas"])
    L += ["", "| Five lines | Doubles | Expected hits | Hits |", "| --- | --- | --- | --- |"]
    L += [f"| {k} | {v['doubles']} | {v['expected']} | {v['hits']} |" for k, v in rep["concentration"].items()]
    more = rep.get("archive")
    if more:
        L += ["", f"Archive: {more['games']:,} matches, {more['from']} to {more['to']} ({more['days']} days). The grid here is {more['note']}.", "",
              "| Event | Expected | Real |", "| --- | --- | --- |"]
        L += [f"| {k} | {v['expected']} | {v['real']} |" for k, v in more["calibration"]["all"].items()]
        L += _ideas_table(more["ideas"])
        L += ["", "| Five lines | Doubles | Expected hits | Hits |", "| --- | --- | --- | --- |"]
        L += [f"| {k} | {v['doubles']} | {v['expected']} | {v['hits']} |" for k, v in more["concentration"].items()]
    return "\n".join(L) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--root", default=str(V.ROOT))
    p.add_argument("--at")
    p.add_argument("--out")
    p.add_argument("--report")
    p.add_argument("--archive", action="store_true", help="also test on every settled league match (two minutes)")
    args = p.parse_args(argv)
    rep = report(args.root, V.utc(args.at) if args.at else datetime.now(timezone.utc))
    if args.archive:
        rep["archive"] = archive_report(args.root)
    if args.out:
        from zz_agent_tools import write
        write(args.out, json.loads(json.dumps(rep, default=str)))
    if args.report:
        Path(args.report).write_text(markdown(rep), encoding="utf-8")
    print(markdown(rep))


if __name__ == "__main__":
    main()
