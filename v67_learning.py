"""From a repeated error to a tested idea, and to a written yes or no. Nothing here changes a forecast.

``zz-audit`` calls ``run`` after results came in. It reads only matches that were sealed before their kickoff and have a verified
score. The path of one idea:

1. **Found.** The records themselves point at it (``found``): another fixed weight, a kind of score that is forecast too often or
   too rarely, grids that are too sharp or too flat.
2. **Tested in order of time** (``walk``). Its number is fitted each day on earlier days and used on that day only.
3. **Rejected**, with the numbers and the reason, or **on trial**: its number is frozen, and from now on only matches of later days
   count. These days nobody has seen when the idea was made.
4. After 400 matches and 28 days on trial: **rejected**, or **for review**. Review means that a person looks at it. There is no
   further step in this file, and no other file reads what it writes.

A range is widened for every idea of the same run. An idea that was rejected is not tested again until ``AGAIN`` new matches
have come or ``METHOD`` has changed, and the earlier answer stays in its file.
"""
import math

import numpy as np

import v67_config as C
import v67_math as X

METHOD = "v67-learning-1"
NEED, DAYS, TRAIN, AGAIN = 400, 28, 200, 400
STATES = ("rejected", "on trial", "for review")
EVENTS = {"draw": X.H == X.A, "home win": X.H > X.A, "away win": X.H < X.A, "one goal in all": X.H + X.A == 1, "clean sheet": (X.H == 0) | (X.A == 0), "four or more goals": X.H + X.A >= 4, "0-0": (X.H == 0) & (X.A == 0), "1-0": (X.H == 1) & (X.A == 0), "0-1": (X.H == 0) & (X.A == 1),
          "1-1": (X.H == 1) & (X.A == 1)}
SUSPICIOUS = 2.                              # standard errors between said and seen that make an error worth a test
WEIGHTS = (.4, .5, .6, .7, .8, .9, .95)


def identity(kind, what):
    """The same idea always has the same number, whatever the day."""
    return C.digest({"kind": kind, "what": what, "method": METHOD})[:16]


def path_of(root, number):
    return C.folder(root) / "candidates" / f"{number}.json"


def saved(root, number):
    rec = C.read(path_of(root, number))
    return rec if C.intact(rec) else None


# ------------------------------------------------------------------ the evidence

class Evidence:
    """Settled matches in the order of their days: the grid in use, both sources and the real cell of each."""

    def __init__(self, rows):
        rows = sorted((r for r in rows if r.get("grids")), key=lambda r: (r["day"], r["id"]))
        self.ids, self.day = [[r["day"], r["id"], *r["score"]] for r in rows], np.array([r["day"] for r in rows])
        self.n = len(rows)
        if rows:
            self.f, self.m, self.q = (np.array([r["grids"][i] for r in rows], dtype=float) for i in range(3))
            self.quoted = np.array([r["quoted"] for r in rows], dtype=bool)
            goals = np.minimum(np.array([r["score"] for r in rows], dtype=int), 10)
            self.real = goals[:, 0], goals[:, 1]
        self.mark = C.digest(self.ids)

    def loss(self, q, some=slice(None)):
        i, j = (x[some] for x in self.real)
        return -np.log(np.maximum(q[np.arange(len(q)), i, j], 1e-12))

    def mixed(self, w):
        inside, held = (np.where(self.quoted, x, 0).sum((1, 2))[:, None, None] for x in (self.m, self.f))
        q = np.where(self.quoted, (1 - w)*self.f + w*held*self.m/np.maximum(inside, 1e-15), self.f)
        return q/q.sum((1, 2), keepdims=True)


def found(ev):
    """[(kind, what, why it was looked at)] that these records point at."""
    out = []
    if ev.n < NEED:
        return out
    base = ev.loss(ev.q)
    for w in WEIGHTS:
        gain = float((base - ev.loss(ev.mixed(w))).mean())
        if gain > 0:
            out.append(("weight", w, f"{w:.0%} bookmakers would have been {gain:.4f} a match better"))
    for name, mask in EVENTS.items():
        said, seen = ev.q[:, mask].sum(1), mask[ev.real]
        z = float((seen - said).sum()/math.sqrt(max((said*(1 - said)).sum(), 1e-9)))
        if abs(z) >= SUSPICIOUS:
            out.append(("tilt", name, f"{name}: said {said.mean():.1%}, seen {seen.mean():.1%}, {z:+.1f} standard errors"))
    top = ev.q[:, X.EXACT].max(1)
    hit = ev.q[np.arange(ev.n), *ev.real] >= top - 1e-15
    z = float((hit - top).sum()/math.sqrt(max((top*(1 - top)).sum(), 1e-9)))
    if abs(z) >= SUSPICIOUS:
        out.append(("sharpness", "one exponent", f"the likeliest score: said {top.mean():.1%}, seen {hit.mean():.1%}, {z:+.1f} standard errors"))
    return out


# ------------------------------------------------------------------ one idea

LADDER = {"tilt": np.linspace(-.3, .3, 25), "sharpness": np.linspace(.8, 1.25, 19)}


def changed(ev, kind, what, value):
    """The grids in use with the idea applied at one value."""
    if kind == "weight":
        return ev.mixed(value)
    q = ev.q*np.exp(value*EVENTS[what]) if kind == "tilt" else np.maximum(ev.q, 1e-15)**value
    return q/q.sum((1, 2), keepdims=True)


def table(ev, kind, what):
    """(the values that may be chosen, their loss of every match)."""
    values = [what] if kind == "weight" else list(LADDER[kind])
    return values, np.array([ev.loss(changed(ev, kind, what, v)) for v in values])


def walk(ev, kind, what):
    """(the gain of every match of a tested day, its day, the value fitted on everything). Each day's value comes from the days
    before it, with at least ``TRAIN`` matches."""
    values, losses = table(ev, kind, what)
    base, days, gain, at = ev.loss(ev.q), sorted(set(ev.day)), [], []
    for d in days:
        past, held = ev.day < d, ev.day == d
        if past.sum() < TRAIN:
            continue
        best = int(np.argmin(losses[:, past].sum(1)))
        gain += list(base[held] - losses[best, held])
        at += [d]*int(held.sum())
    return np.array(gain), at, float(values[int(np.argmin(losses.sum(1)))])


def judged(gain, days, ideas):
    """{mean, low, high, matches, days} with a range over whole Sydney days, widened for the number of ideas."""
    names, at = np.unique(days, return_inverse=True)
    out = {"mean": round(float(np.mean(gain)), 5), "low": None, "high": None, "matches": len(gain), "days": len(names), "ideas": ideas}
    if len(names) > 1:
        total, count = np.bincount(at, gain), np.bincount(at)
        pick = np.random.default_rng(67).integers(0, len(names), (4000, len(names)))
        low, high = np.quantile(total[pick].sum(1)/count[pick].sum(1), [.025/ideas, 1 - .025/ideas])
        out.update(low=round(float(low), 5), high=round(float(high), 5))
    return out


def verdict(x):
    """Why an idea fails, or None. A range that touches zero is no proof."""
    if x["matches"] == 0:
        return "no day had enough earlier matches"
    if x["mean"] <= 0:
        return f"no gain on later days: {x['mean']:+.4f} a match"
    if x["low"] is None or x["low"] <= 0:
        return f"the gain of {x['mean']:+.4f} a match is not certain: its range starts at {x['low']}"
    return None


# ------------------------------------------------------------------ the register of ideas

def keep(root, rec, state, test, why, now):
    body = {**rec, "state": state, "why": why, "applied": False, "at": C.utc(now).isoformat(), "tests": [*rec.get("tests", ()), {"at": C.utc(now).isoformat(), "state": state, "why": why, **test}]}
    C.write(path_of(root, rec["id"]), C.seal(body))
    return state


def run(root, now, rows, s):
    """[(number, idea, state)] of what was tested now. Sleeps until there are ``NEED`` settled matches."""
    ev, out = Evidence(rows), []
    if ev.n < NEED:
        return out
    last = max(ev.day.tolist())
    for path in sorted((C.folder(root) / "candidates").glob("*.json")):
        rec = saved(root, path.stem)
        if not rec or rec.get("state") != "on trial":
            continue
        if rec["settings"] != s["weights"]["sha256"]:
            out.append((rec["id"], rec["idea"], keep(root, rec, "rejected", {"evidence": ev.mark, "matches_then": ev.n}, "the settings in use changed during the trial", now)))
            continue
        later = ev.day > rec["frozen_after"]
        if later.sum() < NEED or len(set(ev.day[later])) < DAYS:
            continue
        gain = (ev.loss(ev.q) - ev.loss(changed(ev, rec["kind"], rec["what"], rec["value"])))[later]
        x = judged(gain, ev.day[later], rec["ideas"])
        why = verdict(x)
        out.append((rec["id"], rec["idea"], keep(root, rec, "rejected" if why else "for review", {"evidence": ev.mark, "matches_then": ev.n, "only_days_after": rec["frozen_after"], "gain": x}, why or "a gain on days nobody had seen. A person decides, nothing changes by itself", now)))
    todo = []
    for kind, what, why in found(ev):
        number = identity(kind, what)
        old = saved(root, number)
        if old and (old["state"] != "rejected" or ev.n - (old["tests"][-1].get("matches_then") or 0) < AGAIN):
            continue                                       # on trial, for review, or already answered on nearly the same evidence
        todo.append((number, kind, what, why, old))
    for number, kind, what, why, old in todo:
        gain, days, value = walk(ev, kind, what)
        x = judged(gain, days, len(todo)) if len(gain) else {"matches": 0}
        no = verdict(x)
        rec = {"id": number, "kind": kind, "what": what, "idea": f"{kind}: {what}", "method": METHOD, "found_by": why, "value": value, "ideas": len(todo), "frozen_after": last, "settings": s["weights"]["sha256"], "tests": (old or {}).get("tests", [])}
        test = {"evidence": ev.mark, "matches_then": ev.n, "data_until": last, "found_by": why, "value": value, "gain": x}
        out.append((number, rec["idea"], keep(root, rec, "rejected" if no else "on trial", test, no or f"a gain in the order of time. Its number is frozen, and only matches after {last} count from now on", now)))
    return out


def listed(root):
    """Every idea with its state and reason, the newest first, for the board."""
    rows = [r for r in (saved(root, p.stem) for p in (C.folder(root) / "candidates").glob("*.json")) if r and r.get("state") in STATES]
    return [{"idea": r["idea"], "state": r["state"], "why": r["why"], "found_by": r["found_by"], "at": r["at"], "tests": len(r["tests"]), "gain": (r["tests"][-1].get("gain") if r["tests"] else None), "applied": False} for r in sorted(rows, key=lambda r: r["at"], reverse=True)]


__all__ = ["Evidence", "METHOD", "found", "identity", "judged", "listed", "run", "saved", "walk"]
