"""Read-only report on the unofficial sets in ``data/owner_late_locks``.

The owner can ask for lines after an official deadline has passed. Such a set is saved before kickoff
and says ``official_decision: false``. This report shows how it did, apart from every official count:
it writes nothing, adds nothing to a record and never feeds a model or a later pick.

A hit is both 90-minute scores on the SAME line in the right order.

    python v62_late_locks.py [--root data] [--at 2026-12-23T00:00:00+00:00]
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

FOLDER = "owner_late_locks"


def _set(root, path, now, finals):
    import v47_pro_five as V
    import v51_settle as settle
    import v53_slate as slate
    import v59_research as research
    from zz_agent_diagnosis import WORDS
    from zz_agent_tools import read
    rec = read(path)
    if (not isinstance(rec, dict) or not slate.intact(rec) or rec.get("day") != path.stem or rec.get("kind") != "owner_late_lock"
            or rec.get("official_decision") is not False or rec.get("counts_in_official_record") is not False
            or rec.get("score_basis") != "regulation" or len(rec.get("fixtures") or []) != 2
            or len({tuple(x) for x in rec.get("lines") or []}) != 5):
        return {"day": path.stem, "status": "invalid", "official": False}
    saved, grids, legs, missing = V.utc(rec["locked_at_utc"]), [], [], []
    if saved > now:
        return None
    for f in rec["fixtures"]:
        name = f"{f['home_team']} v {f['away_team']}"
        game = read(Path(root) / V.OUT_NAME / "v52_game_sets" / rec["day"] / f"{f['fixture_id']}.json")
        if not slate.intact(game) or game["record_sha256"] != f["grid_record_sha256"]:
            return {"day": rec["day"], "status": "invalid", "official": False, "why": f"{name}: its frozen forecast is missing or changed"}
        if not V.utc(game["predicted_at_utc"]) <= saved < V.utc(f["kickoff_utc"]) == V.utc(game["fixture"]["kickoff_utc"]):
            return {"day": rec["day"], "status": "invalid", "official": False, "why": f"{name}: not saved between its forecast and kickoff"}
        grids.append(game["v52_grid"])
        legs.append(game["fixture"])
        missing += [f"{name}: {w}" for w in _missing(game["evidence"])]
    states = [settle.leg_state(root, leg, rec["locked_at_utc"], finals, now) for leg in legs]
    status, scores = settle.pair_state(states), [s["score"] for s in states]
    out = {"day": rec["day"], "status": status, "official": False, "saved_at": rec["locked_at_utc"], "lines": rec["lines"],
           "teams": [f"{f['home_team']} v {f['away_team']}" for f in rec["fixtures"]],
           "fixture_ids": [str(f["fixture_id"]) for f in rec["fixtures"]], "estimated_coverage": rec["estimated_coverage"],
           "scores": scores, "states": [s.get("reason") or s["state"] for s in states], "missing_evidence": missing, "hit": None}
    if status != "verified":
        return out
    got = research.why_missed(grids, [tuple(x) for x in rec["lines"]], [tuple(map(int, s.split("-"))) for s in scores])
    return {**out, "hit": scores in rec["lines"], "lines_right": sum(line == scores for line in rec["lines"]),
            "line_matches": [[line[0] == scores[0], line[1] == scores[1]] for line in rec["lines"]],
            "ranks": [x["rank"] for x in got["legs"]], "chances": [round(x["chance"], 4) for x in got["legs"]],
            "joint_rank": got["joint_rank"], "joint_chance": round(got["joint_chance"], 5),
            "why_missed": WORDS.get(got["reason"])}


def _missing(evidence):
    words = []
    if evidence.get("injury_status") not in ("reported", "none_reported"):
        words.append("no usable injury report")
    if evidence.get("lineups_confirmed") is not True:
        words.append("line-ups not confirmed")
    return words


def report(root, now=None, finals=None):
    import v47_pro_five as V
    now = V.utc(now or datetime.now(timezone.utc))
    files = sorted((Path(root) / FOLDER).glob("*.json"))
    finals = (V._results(Path(root)) if files else {}) if finals is None else finals
    rows = []
    for path in files:
        try:
            row = _set(root, path, now, finals)
            if row is not None:
                rows.append(row)
        except (KeyError, TypeError, IndexError, *V.BAD):
            rows.append({"day": path.stem, "status": "invalid", "official": False})
    done = [r for r in rows if r["status"] == "verified"]
    return {"official": False, "sets": len(rows), "settled": len(done), "hits": sum(r["hit"] for r in done),
            "missed": sum(not r["hit"] for r in done), "official_decisions_added": 0,
            **{k: sum(r["status"] == k for r in rows) for k in ("pending", "void", "invalid")}, "rows": rows}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--root", default=str(Path(__file__).resolve().parent / "data"))
    p.add_argument("--at")
    args = p.parse_args(argv)
    print(json.dumps(report(Path(args.root), args.at), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
