"""The report on V65's three fixed challengers. It only reads. No program changes V65: the owner decides.

    python research/v65/challengers.py data             writes challengers_report.json and CHALLENGERS.md beside this file

The conditions are in ``challengers.json`` and were fixed on 31 December 2026. Only live matches count: a sealed register row made
before the kickoff, and one verified 90-minute score. The gains are worked out here by own arithmetic from the stored grids and then
compared with the audit's code (``zz_agent_v65.match_table`` and ``v68_results.match_table``). ``v65-research.yml`` runs it every Monday.
"""
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
RULES = json.loads((HERE/"challengers.json").read_text(encoding="utf-8"))
SHARES = {"0.40 V63 + 0.60 V64": (.4, .6), "V64 alone": (0., 1.)}
DRAWS = 6000


# ------------------------------------------------------------------ the matches

def cell(score):
    return tuple(min(10, int(n)) for n in score.split("-"))


def chance(flat, score):
    """The stored grid's chance of the real score, the grid brought to one first."""
    total = math.fsum(flat)
    h, a = cell(score)
    return flat[11*h + a]/total


def from_register(rows, score_of):
    """{challenger: [(day, V65's chance, its chance)]} of every match with all grids and a verified score. A match counts once."""
    out, seen = {k: [] for k in SHARES}, set()
    for r in rows:
        if r["fixture"] in seen or r.get("v64") is None:
            continue
        score = score_of(r)
        if score is None:
            continue
        seen.add(r["fixture"])
        v63, v64, v65 = (chance(r[k], score) for k in ("v63", "v64", "v65"))
        for k, (x, y) in SHARES.items():
            out[k].append((r["day"], v65, x*v63 + y*v64))
    return out


def from_v68(root, now):
    """[(day, V65's chance, V68's chance)] of the matches that every engine answered at V68's midnight, once each."""
    import v68_config as C
    import v68_results as R
    import v68_select as S
    found, out, seen = R.Scores(root, now), [], set()
    for path in sorted((C.folder(root)/"decisions").glob("????-??-??.json")):
        rec = C.read(path)
        if not S.valid(rec):
            continue
        used = rec["weights"]["used"]
        answers = {k: (C.read(C.path_of(root, "engines", path.stem, f"{C.MAIN}-{k}")) or {}).get("answers") or {} for k in C.ENGINES}
        for f in (C.read(C.path_of(root, "slates", path.stem)) or {}).get("matches") or ():
            fid = f["fixture_id"]
            if fid in seen or not all(answers[k].get(fid) for k in C.ENGINES):
                continue
            state, score = found.of(f, rec["issued"])
            if state != "finished":
                continue
            seen.add(fid)
            text = f"{score[0]}-{score[1]}"
            p = {k: chance([x for row in answers[k][fid]["grid"] for x in row], text) for k in C.ENGINES}
            out.append((path.stem, p["V65"], math.fsum(used[k]*p[k] for k in C.ENGINES)))
    return out


# ------------------------------------------------------------------ the arithmetic

def _mean(rows):
    return math.fsum(math.log(max(q, 1e-12)) - math.log(max(p, 1e-12)) for _, p, q in rows)/len(rows)


def compared(rows, fixed):
    """Matches, days, mean gain and its ranges when whole days are drawn again. ``fresh``: only the days after ``fixed``."""
    days = sorted({d for d, *_ in rows})
    out = {"matches": len(rows), "days": len(days), "gain": None, "low": None, "high": None, "low_983": None, "high_983": None}
    if rows:
        out["gain"] = _mean(rows)
        out["log_loss"] = {"V65": round(-math.fsum(math.log(max(p, 1e-12)) for _, p, _ in rows)/len(rows), 5), "challenger": round(-math.fsum(math.log(max(q, 1e-12)) for *_, q in rows)/len(rows), 5)}
    if len(days) > 1:
        by = {d: [r for r in rows if r[0] == d] for d in days}
        total, size = np.array([_mean(by[d])*len(by[d]) for d in days]), np.array([len(by[d]) for d in days], dtype=float)
        times = np.random.default_rng(65).multinomial(len(days), np.full(len(days), 1/len(days)), size=DRAWS)
        means = (times@total)/(times@size)
        out.update(zip(("low", "high", "low_983", "high_983"), (float(x) for x in np.quantile(means, (.025, .975, .05/6, 1 - .05/6)))))
    fresh = [r for r in rows if r[0] > fixed]
    out["fresh"] = {"after": fixed, "matches": len(fresh), "days": len({d for d, *_ in fresh}), "gain": _mean(fresh) if fresh else None}
    return out


def agrees(x, other):
    """Does the audit's own code give the same number of matches and the same mean? It rounds to five decimals."""
    return bool(other) and other.get("mean") is not None and x["gain"] is not None and other.get("n") == x["matches"] and abs(other["mean"] - x["gain"]) < 2e-5


def verdict(x, rules, today, confirmed):
    need = rules["needs"]
    missing = [w for w, open_ in ((f"the report is due on {rules['report_on']}", today < rules["report_on"]), (f"{x['days']} of {need['days']} days", x["days"] < need["days"]), (f"{x['matches']} of {need['matches']} matches", x["matches"] < need["matches"])) if open_]
    if missing:
        return {"state": "waiting", "recommend": False, "why": missing}
    why = [w for w, bad in (("the 95% range contains zero or lies below it", not x["low"] > 0), ("the matches after it was fixed do not point the same way", not (x["fresh"]["gain"] or 0) > 0), ("the separate code does not give the same numbers", not confirmed)) if bad]
    return {"state": "ready", "recommend": not why, "why": why or ["every fixed condition holds. The owner decides"]}


# ------------------------------------------------------------------ the report

def report(root, today=None):
    import v47_pro_five as V
    import v51_settle as settle
    import v68_results as R68
    import zz_agent_v65 as audit
    from v53_slate import intact
    from zz_agent_tools import read, utc
    root, now = Path(root), datetime.now(timezone.utc)
    today, finals = today or V.sydney_day(now), V._results(root)

    def score_of(row):
        rec = read(root/V.OUT_NAME/"v52_game_sets"/row["day"]/(row["fixture"] + ".json"))
        if row.get("inputs") != audit.INPUTS or not intact(rec) or rec["record_sha256"] != row["source_sha256"] or not utc(row["cutoff"]) <= utc(row["made"]) < utc(row["kickoff"]):
            return None
        got = settle.leg_state(root, rec["fixture"], row["made"], finals, now)
        return got["score"] if got["state"] == "verified" else None
    rows = {**from_register(audit.register_rows(root), score_of), "V68's grid": from_v68(root, now)}
    theirs = audit.match_table(root, now, finals)
    v64 = (theirs.get("gain_on") or {}).get("v64")
    second = {"0.40 V63 + 0.60 V64": (theirs.get("challenger") or {}).get("gain_on_v65"), "V64 alone": v64 and {**v64, "mean": -v64["mean"]}}
    if rows["V68's grid"]:
        import v68_config as C
        table = R68.match_table(R68.register(root, R68.Scores(root, now), C.settings(root))[0])
        gain = ((table.get("arms") or {}).get("V65") or {}).get("gain_of_V68") or {}
        second["V68's grid"] = {"mean": gain.get("mean"), "n": table["matches"]}
    out = {"made": now.isoformat(timespec="seconds"), "day": today, "kind": "live matches only, each forecast sealed before its kickoff", "changes_nothing": True, "rules": RULES, "challengers": {}}
    for name, some in rows.items():
        x = compared(some, RULES["challengers"][name]["fixed"])
        ok = agrees(x, second.get(name))
        out["challengers"][name] = {**{k: round(v, 6) if isinstance(v, float) else v for k, v in x.items()}, "confirmed_by_the_audits_code": ok, "verdict": verdict(x, RULES, today, ok)}
    return out


def words(out):
    f = lambda x: "–" if x is None else f"{x:+.4f}"                                          # noqa: E731
    lines = ["# V65 against its fixed challengers", "", f"Sydney day {out['day']}. {out['kind'].capitalize()}. Above zero means the challenger was better. V65 stays as it is until the owner decides.", "",
             "| Challenger | Matches | Days | Gain a match | 95% range | Only after it was fixed | Separate code agrees | Change recommended |", "| --- | ---: | ---: | ---: | --- | --- | --- | --- |"]
    for name, x in out["challengers"].items():
        v = x["verdict"]
        lines.append(f"| {name} | {x['matches']} | {x['days']} | {f(x['gain'])} | {f(x['low'])} to {f(x['high'])} | {f(x['fresh']['gain'])} on {x['fresh']['matches']} | {'yes' if x['confirmed_by_the_audits_code'] else 'no' if x['matches'] else '–'} | {'Not yet: ' + ', '.join(v['why']) if v['state'] == 'waiting' else ('**Yes.** ' if v['recommend'] else 'No: ') + ', '.join(v['why'])} |")
    return "\n".join([*lines, "", f"Fixed on {out['rules']['fixed']}: {out['rules']['why']}. The first decision is on {out['rules']['report_on']}, after {out['rules']['needs']['days']} days and {out['rules']['needs']['matches']} matches.", ""])


if __name__ == "__main__":
    got = report(Path(sys.argv[1] if len(sys.argv) > 1 else "data"))
    (HERE/"challengers_report.json").write_text(json.dumps(got, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (HERE/"CHALLENGERS.md").write_text(words(got), encoding="utf-8")
    print(words(got))
