"""Beside V65's official five: the "Balanced five" and the "second five" (pairs ranked 6 to 10). Each has its own record.

Owner, 31 December 2026. The official lines are not touched: they are read from the sealed decision, never written.

* **Balanced five.** The same two matches and the same grids, with the rule of ``balanced_five``: in neither match may all five
  lines need one result or leave one team without a goal. Where that is too dear the official five stand.
* **Second five.** The pairs ranked 6 to 10 by the same grids. It answers whether the real scores often fall just behind.

The critic seals one record a day (``data/zz_agents/v65/beside/<day>.json``) after it has seen a real official lock and before the
first kickoff. A day without one is not counted and never filled in afterwards. The audit works the record out again before it
grades it. Nothing here changes a pick by itself.
"""
from datetime import datetime, timezone
from pathlib import Path

import balanced_five as rule
import v65_model as X

VERSION = "v65-beside-1"
KINDS = ("official", "balanced", "second")


def _text(rows):
    return [[X.text(a), X.text(b)] for _, a, b in rows]


def _coverage(grids, lines):
    a, b = map(X.grid, grids)
    return round(sum(float(a[X.cell(x)]*b[X.cell(y)]) for x, y in lines), 10)


def fives(grids, lines):
    """{official, balanced, second: lines and stated chance} from the two sealed grids and the official lines."""
    rows, step = rule.five(*grids)
    balanced, second = _text(rows) if rows else [list(x) for x in lines], _text(rule.ranked(*grids, 10)[5:])
    return {"official": {"lines": [list(x) for x in lines], "coverage": _coverage(grids, lines)}, "balanced": {"lines": balanced, "coverage": _coverage(grids, balanced), "step": step, "rule": rule.VERSION},
            "second": {"lines": second, "coverage": _coverage(grids, second), "ranks": [6, 10]}}


def path(root, day):
    return Path(root)/"zz_agents"/"v65"/"beside"/f"{day}.json"


def _body(rec, at):
    import v65_double as v65
    from zz_agent_tools import utc
    legs = rec["legs"]
    if not (v65.is_v65(rec) and rec.get("status") == "frozen" and not rec.get("research_only") and len(legs) == 2 and len(rec["lines"]) == 5
            and utc(rec["cutoff"]) <= utc(rec["issued"]) <= at < min(utc(x["fixture"]["kickoff_utc"]) for x in legs)):
        return None
    return {"version": VERSION, "day": rec["day"], "at": at.isoformat(), "research_only": True, "is_the_pick": False, "source": rec["record_sha256"],
            "fixtures": [str(x["fixture"]["fixture_id"]) for x in legs], "fives": fives([x["grid"] for x in legs], rec["lines"])}


def capture(root, item, now):
    """Write once, only for a real official lock of V65 that is seen before the first kickoff. ``item``: ``zz_agent_v65.sets``."""
    from v56_double import read, slate
    if not (item["locked"] and item["track"] == "official" and item["engine"] == "V65" and now < item["first"]):
        return
    target = path(root, item["day"])
    if target.exists():
        return
    rec = read(Path(root)/"zz_agents"/"exact_five_big"/"decisions"/target.name)
    if not slate.intact(rec) or rec["record_sha256"] != item["sha256"] or rec["day"] != item["day"]:
        return
    body = _body(rec, max(now, datetime.now(timezone.utc)))         # the pass began before this worker did
    if body:
        slate._once(target, body)


def saved(root, rec):
    """The day's sealed record, checked against the decision it belongs to, or None. A changed one raises."""
    from v56_double import read, slate
    from zz_agent_tools import utc
    target = path(root, rec["day"])
    if not target.exists():
        return None
    x = read(target)
    if not slate.intact(x):
        raise ValueError("a damaged record beside the official five")
    if _body(rec, utc(x["at"])) != {k: v for k, v in x.items() if k != "record_sha256"}:
        raise ValueError("the record beside the official five does not follow from the decision")
    return x


def grade(root, rec, scores):
    """Which of the three held the two verified scores. Called only after the audit has verified both."""
    x = saved(root, rec)
    return x and {**{k: list(scores) in x["fives"][k]["lines"] for k in KINDS}, "coverage": {k: x["fives"][k]["coverage"] for k in KINDS}, "changed": x["fives"]["balanced"]["lines"] != x["fives"]["official"]["lines"]}


def table(rows):
    """The running record of the finished days that have a sealed record. Gained and lost: against the official five."""
    out = {"days": len(rows), "changed": sum(bool(r.get("changed")) for r in rows)}
    for k in KINDS:
        out[k] = {"hits": sum(r[k] for r in rows), "expected": round(sum(r["coverage"][k] for r in rows), 6)}
        if k != "official":
            out[k].update(gained=sum(r[k] and not r["official"] for r in rows), lost=sum(r["official"] and not r[k] for r in rows))
    return out


# ------------------------------------------------------------------ the page

def of_grids(grids, lines):
    """The balanced five of a preview, which can change until the lock."""
    x = fives(grids, lines)
    return {**{k: x["balanced"][k] for k in ("lines", "coverage", "step")}, "same": x["balanced"]["lines"] == x["official"]["lines"], "is_the_pick": False, "provisional": True, "result": None, "record": None}


def view(root, rec, scores=None):
    """What the page shows beside a locked official five, or None when nothing was sealed for that day."""
    from zz_agent_tools import read
    try:
        x = saved(root, rec)
    except (ValueError, KeyError, TypeError):
        return None
    if not x:
        return None
    t, b = (read(Path(root)/"zz_agents"/"v65"/"scoreboard.json") or {}).get("beside") or {}, x["fives"]["balanced"]
    known = scores and all(scores)
    record = {"won": t["balanced"]["hits"], "lost": t["days"] - t["balanced"]["hits"], "official_won": t["official"]["hits"], "expected": t["balanced"]["expected"]} if t.get("days") else None
    return {**{k: b[k] for k in ("lines", "coverage", "step")}, "same": b["lines"] == x["fives"]["official"]["lines"], "is_the_pick": False, "provisional": False,
            "result": None if not known else "won" if list(scores) in b["lines"] else "lost", "record": record}
