"""The permanent hit/miss record of the daily exact five doubles.

Owner, 27 Dec 2026: "store this all hit miss data information to keep safe in my repo for future".

One file per pick, ``data/zz_agents/hit_miss/<official|unofficial|unofficial_2>/<day>.json``, and one table of all of
them, ``data/zz_agents/hit_miss/record.csv``. The decisions and finals stay where they are; this is a second,
readable copy that no clean-up removes and that never drops an old day:

* a pick is copied from its sealed decision, and graded with the same rules as the live audit;
* a corrected final replaces the grade, and the earlier grade is kept in the same file under ``earlier``;
* a decision that is missing or fails its checks later never deletes or changes a saved row;
* it reads and writes nothing else, so no prediction, lock or official count can change.
"""
import csv
import io
import os
from pathlib import Path

import unofficial_pair as unofficial
import v47_pro_five as V
import v53_slate as slate
import v56_double as base
import v57_big_five as daily
from v56_double import settle
from zz_agent_tools import DIR, OWN_TRACKS, write

FOLDER = "hit_miss"
KINDS = ("official", *OWN_TRACKS)          # "unofficial_2": the owner's second pair of a day
RESULT = {"void": "VOID", "pending": "PENDING", "skipped": "NO PICK"}
FIELDS = ("day", "kind", "result", "match_1", "score_1", "match_2", "score_2", "winning_line", "line_1", "line_2", "line_3",
          "line_4", "line_5", "chance_any_line", "locked_at", "engine", "note", "decision_sha256")


def folder(root):
    return Path(root) / DIR / FOLDER


def decisions(root, kind):
    where = daily.folder(root) if kind == "official" else Path(root) / DIR / OWN_TRACKS[kind]
    return sorted((where / "decisions").glob("*.json"))


def _chances(rec):
    a, b = (base.shape.grid(leg["grid"]) for leg in rec["legs"])
    at = lambda grid, score: float(grid[tuple(int(n) for n in score.split("-"))])      # noqa: E731
    return [round(at(a, u) * at(b, v), 6) for u, v in rec["lines"]]


def grade(root, kind, day, rec, finals, now):
    """One pick as it stands at ``now``, taken only from its decision and the stored finals."""
    row = {"day": day, "kind": kind, "engine": rec["version"], "decision_sha256": rec["record_sha256"]}
    if rec.get("status") == "skipped":
        return {**row, "result": RESULT["skipped"], "note": rec["reason"]}
    fixtures = [leg["fixture"] for leg in rec["legs"]]
    states = [settle.leg_state(root, f, rec["issued"], finals, now) for f in fixtures]
    status = settle.pair_state(states)
    row.update(locked_at=rec["issued"], lines=rec["lines"], chances=_chances(rec), chance_any_line=round(rec["coverage"], 6),
               matches=[{"fixture_id": str(f["fixture_id"]), "home": f["home_team"], "away": f["away_team"],
                         "kickoff": f["kickoff_utc"], "score": s["score"]} for f, s in zip(fixtures, states)])
    if status != "verified":
        why = sorted({s["reason"] for s in states if s["state"] == status and s.get("reason")})
        return {**row, "result": RESULT[status], "note": ", ".join(why)}
    scores = [s["score"] for s in states]
    hit = scores in rec["lines"]
    return {**row, "result": "HIT" if hit else "MISS", "winning_line": rec["lines"].index(scores) + 1 if hit else None}


def _checked(ctx, kind, day, rec, registration):
    if kind in OWN_TRACKS:
        return unofficial.valid(rec, day, ctx.root, kind)
    return daily.validate(ctx.root, rec, day, registration, ctx.now, archive=True)


def table(rows):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(FIELDS)
    for r in sorted(rows, key=lambda r: (r["day"], r["kind"])):
        flat = dict(r)
        for n, m in enumerate(r.get("matches") or (), 1):
            flat.update({f"match_{n}": f"{m['home']} v {m['away']}", f"score_{n}": m["score"]})
        flat.update({f"line_{n}": " & ".join(pair) for n, pair in enumerate(r.get("lines") or (), 1)})
        writer.writerow(["" if flat.get(k) is None else flat[k] for k in FIELDS])
    return out.getvalue()


def update(ctx):
    """Save every pick that is new or whose result changed. Returns the totals."""
    root, base_dir, finals = ctx.root, folder(ctx.root), V._results(ctx.root)
    registration, bad = base.read(daily.folder(root) / "registration.json"), []
    for kind in KINDS:
        for path in decisions(root, kind):
            day, target = path.stem, base_dir / kind / path.name
            saved, rec = base.read(target), base.read(path)
            try:
                if not slate.intact(rec):
                    raise ValueError("changed decision")
                row = grade(root, kind, day, rec, finals, ctx.now)
                old = {k: v for k, v in (saved or {}).items() if k not in ("saved_at", "earlier")}
                if old == row:
                    continue
                if old and old["decision_sha256"] != row["decision_sha256"]:
                    raise ValueError("another decision")
                # A verified grade is never lost to a final that is only missing or in dispute.
                if old.get("result") in ("HIT", "MISS") and row["result"] == "PENDING":
                    continue
                if not _checked(ctx, kind, day, rec, registration):
                    raise ValueError("invalid decision")
            except (*base.BAD, IndexError):
                bad.append(f"{kind} {day}")
                continue
            earlier = list((saved or {}).get("earlier") or ())
            if old.get("result") in ("HIT", "MISS", "VOID"):
                earlier.append({k: old.get(k) for k in ("result", "matches", "winning_line")} | {"saved_at": saved["saved_at"]})
            write(target, {**row, "saved_at": ctx.now.isoformat(), "earlier": earlier})
    rows = [base.read(p) for kind in KINDS for p in sorted((base_dir / kind).glob("*.json"))]
    text, path = table([r for r in rows if r]), base_dir / "record.csv"
    if rows and (not path.exists() or path.read_text(encoding="utf-8") != text):
        tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)
    count = {kind: {name: sum(r["kind"] == kind and r["result"] == name for r in rows if r)
                    for name in ("HIT", "MISS", "VOID", "PENDING", "NO PICK")} for kind in KINDS}
    return {"saved": len(rows), "not_saved": bad, **count}
