"""Price-supported V65 coverage for an authorised pair and a separate pre-kickoff comparison.

Only the critic records a trial for other pairs. The audit never backfills one.
"""
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

import v65_model as X

VERSION = "v65-coverage-1"


def _risks(cells):
    """Events that defeat every line. Do not exchange one of these for a new one."""
    risks = set()
    for i in (0, 1):
        scores = [pair[i] for pair in cells]
        if all(h + a <= 2 for h, a in scores):
            risks.add((i, "over 2.5 goals"))
        for k, name in enumerate(("home goal", "away goal")):
            if all(s[k] == 0 for s in scores):
                risks.add((i, name))
        sides = {(h > a) - (h < a) for h, a in scores}
        if len(sides) == 1:
            risks.add((i, "result other than " + {1: "home win", 0: "draw", -1: "away win"}[sides.pop()]))
    return risks


def compare(grids, lines, parts):
    """Keep four lines and the existing result protection. Test only a price-supported near tie.

    The lowest coverage from the three component grids must rise. They share inputs, so
    counting votes or averaging their estimates as independent evidence would mislead.
    """
    from v65_double import FIFTH_FLOOR, FIFTH_RATIO
    cells = [tuple(map(X.cell, pair)) for pair in lines]
    risks = _risks(cells)
    if not risks:
        return None
    sources = ("V63", "V64", "exact-score prices")
    if len(parts) != 2 or not all(all(k in part for k in sources) for part in parts):
        return None
    a, b = map(X.grid, grids)
    joint = np.outer(a.ravel(), b.ravel())
    def probability(pair):
        return float(a[pair[0]] * b[pair[1]])
    before = sum(map(probability, cells))
    old = probability(cells[4])
    tail = max(a[~X.EXACT].max()*b.max(), b[~X.EXACT].max()*a.max())
    def support(pair):
        return np.array([x[pair[0]] * y[pair[1]] for x, y in models])
    models = [(X.grid(parts[0][k]), X.grid(parts[1][k])) for k in sources]
    held = sum(map(support, cells[:4]))
    base = held + support(cells[4])
    possible = np.argwhere((joint >= old*FIFTH_RATIO) & (joint > tail))
    best = None
    for x, y in possible:
        pair = (divmod(int(x), X.G), divmod(int(y), X.G))
        if pair in cells:
            continue
        remaining = _risks(cells[:4] + [pair])
        if not remaining < risks:
            continue
        mass = before - old + probability(pair)
        other = held + support(pair)
        if mass < FIFTH_FLOOR or other[-1] <= base[-1] + 1e-12 or other.min() <= base.min() + 1e-12:
            continue
        key = (-mass, -float(other.min()), pair)
        if best is None or key < best[0]:
            best = (key, {"line": list(map(X.text, pair)), "instead_of": list(lines[4]),
                          "covered_events": [[i, event] for i, event in sorted(risks - remaining)],
                          "before": round(before, 10), "after": round(mass, 10),
                          "lowest_before": round(float(base.min()), 10), "lowest_after": round(float(other.min()), 10)})
    return best and best[1]


def _path(root, day):
    return Path(root) / "zz_agents" / "v65" / "coverage_trial" / (day + ".json")


def _body(rec, at):
    import v65_double as v65
    from zz_agent_tools import utc
    fixtures = [leg["fixture"] for leg in rec["legs"]]
    if not (rec["prediction_engine"] == "V65" and rec.get("status") == "frozen"
            and not rec.get("research_only") and len(fixtures) == 2 and len(rec["lines"]) == 5
            and rec["version"] in (v65.NAMED, v65.VERSION) and rec["v65"]["state"] == v65.COMBINED
            and utc(rec["cutoff"]) <= utc(rec["issued"]) <= at < min(utc(f["kickoff_utc"]) for f in fixtures)):
        return None
    if v65.coverage_approved(rec["day"], fixtures, rec["version"]):
        return None  # Already graded as an official fifth-line decision. Never count it as a trial.
    swap = None
    if not rec["v65"].get("fifth_line", {}).get("changed"):
        swap = compare([leg["grid"] for leg in rec["legs"]], rec["lines"], v65.parts_of(rec))
    return {"version": VERSION, "day": rec["day"], "at": at.isoformat(), "research_only": True,
            "source": rec["record_sha256"], "fixtures": [str(f["fixture_id"]) for f in fixtures],
            "swap": swap}


def capture(root, item, now):
    """Write once, only on a real official lock seen before the first kickoff."""
    from v56_double import read, slate
    if not (item["locked"] and item["track"] == "official" and item["engine"] == "V65" and now < item["first"]):
        return
    path = _path(root, item["day"])
    if path.exists():
        return
    rec = read(Path(root) / "zz_agents" / "exact_five_big" / "decisions" / path.name)
    if not slate.intact(rec) or rec["record_sha256"] != item["sha256"] or rec["day"] != item["day"]:
        return
    # The scheduler's timestamp can predate the actual start of this worker.
    body = _body(rec, max(now, datetime.now(timezone.utc)))
    if body:
        slate._once(path, body)


def grade(root, rec, scores):
    """Called only after the official audit verifies both regulation scores."""
    from v56_double import read, slate
    from zz_agent_tools import utc
    path = _path(root, rec["day"])
    if not path.exists():
        return None
    trial = read(path)
    if not slate.intact(trial):
        raise ValueError("damaged trial")
    expected = _body(rec, utc(trial["at"]))
    if not expected or expected != {k: v for k, v in trial.items() if k != "record_sha256"}:
        raise ValueError("trial does not reproduce")
    swap = trial["swap"]
    actual = scores in rec["lines"]
    tested = scores in rec["lines"][:4] + [swap["line"]] if swap else actual
    return {"changed": bool(swap), "official_hits": actual, "trial_hits": tested,
            "gained": tested and not actual, "lost": actual and not tested}
