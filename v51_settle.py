"""One fixture identity and kickoff policy for V51: ingestion, grading, voids and states.

Every V51 record (double, worldwide double, one-game pick, every-game lock) is
settled by the same rules, and the website and the records archive read the
same frozen record through ``grade_pair_dir`` / ``leg_state``.

Identity
    Provider API-Football, the same fixture id and the same home and away team
    ids as the frozen leg. A result for the same id with other teams is never
    used (``identity_mismatch``: stays pending and is reported).

Kickoff
    The verified kickoff may differ from the frozen one by at most
    KICKOFF_CORRECTION (small corrections by the provider). The prediction must
    still be strictly before the real kickoff. A larger move is a reschedule:
    the leg is void. A void status (postponed, cancelled, abandoned, awarded,
    walkover) is void.

Score
    The regulation (90-minute) score only: ``score.fulltime`` for matches that
    went to extra time or penalties (FT, AET, PEN), stored as
    ``score_basis: regulation``.

A double is verified only when both legs have verified regulation scores; it
is void when either leg is void; otherwise pending.
"""
from datetime import timedelta
import json
from pathlib import Path

import v47_pro_five as V

KICKOFF_CORRECTION = timedelta(minutes=30)
FINISHED = ("FT", "FINISHED", "AET", "PEN")
VOID_STATUSES = ("PST", "CANC", "ABD", "AWD", "WO")


def _void_record(root, fixture_id, kickoff, now):
    """A void status recorded for this fixture at (about) this kickoff. A void of an
    earlier date does not void a leg frozen for the rescheduled date."""
    path = Path(root) / V.OUT_NAME / "void" / f"{fixture_id}.json"
    try:
        rec = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    try:
        if (rec.get("provider") == "API-Football" and str(rec["fixture_id"]) == str(fixture_id)
                and rec["status"] in VOID_STATUSES and V.utc(rec["recorded_at_utc"]) <= V.utc(now)
                and abs(V.utc(rec["original_kickoff_utc"]) - V.utc(kickoff)) <= KICKOFF_CORRECTION):
            return rec
    except (KeyError, *V.BAD):
        return None
    return None


def _known_steps(row, now):
    return [s for s in ((row or {}).get("score_history") or {}).get("steps") or () if V.utc(s["at"]) <= V.utc(now)]


def _restored(row, void, now):
    """A score confirmed after the match was recorded as void counts again."""
    known = _known_steps(row, now) if isinstance(row, dict) else []
    return bool(known) and known[-1]["to"] != "void" and V.utc(known[-1]["at"]) > V.utc(void["recorded_at_utc"])


def _as_known(row, now):
    """The final as it stood at ``now``: later corrections taken back, earlier ones in force. None when
    it had been voided by then. Rows without a stored correction history are returned as they are."""
    history = row.get("score_history")
    if not history:
        return row
    known = _known_steps(row, now)
    if known and known[-1]["to"] == "void":
        return None
    home, away, status = history["first"]
    row = {k: v for k, v in row.items() if k != "corrected_at_utc"}
    row.update(home_goals=home, away_goals=away, status=status)
    if known:
        row.update(home_goals=known[-1]["goals"][0], away_goals=known[-1]["goals"][1], corrected_at_utc=known[-1]["at"],
                   status=known[-1]["status"] or status)
    return row


def leg_state(root, leg, predicted_at, finals, now):
    """{"state": verified | pending | void, "score": "h-a" | None, "reason": ...} for one frozen leg."""
    fid = str(leg["fixture_id"])
    void = _void_record(root, fid, leg["kickoff_utc"], now)
    row = finals.get(("API-Football", fid))
    if void is not None and not _restored(row, void, now):
        return {"state": "void", "score": None, "reason": "provider_" + void["status"]}
    if not isinstance(row, dict):
        return {"state": "pending", "score": None, "reason": "awaiting_result"}
    try:
        if (str(row.get("provider")) != "API-Football" or str(row["fixture_id"]) != fid
                or str(row["home_team_id"]) != str(leg["home_team_id"])
                or str(row["away_team_id"]) != str(leg["away_team_id"])):
            return {"state": "pending", "score": None, "reason": "identity_mismatch"}
        row = _as_known(row, now)
        if row is None:
            return {"state": "void", "score": None, "reason": "provider_void_correction"}
        if row.get("score_basis") != "regulation" or row.get("status") not in FINISHED:
            return {"state": "pending", "score": None, "reason": "no_regulation_final"}
        frozen, actual = V.utc(leg["kickoff_utc"]), V.utc(row["kickoff_utc"])
        if abs(actual - frozen) > KICKOFF_CORRECTION:
            return {"state": "void", "score": None, "reason": "rescheduled",
                    "kickoff_moved_minutes": round((actual - frozen).total_seconds() / 60.0)}
        if not V.utc(predicted_at) < actual:
            return {"state": "void", "score": None, "reason": "kicked_off_before_prediction"}
        verified = row.get("verified_at_utc")
        if not verified:
            return {"state": "pending", "score": None, "reason": "missing_receipt"}
        if not actual < V.utc(verified) <= V.utc(now):
            return {"state": "pending", "score": None, "reason": "not_yet_verified"}
        corrected = row.get("corrected_at_utc")
        if corrected and V.utc(corrected) > V.utc(now):
            return {"state": "pending", "score": None, "reason": "later_correction"}
        # Two stored finals disagree: neither counts until a correction confirmed after both of them.
        rivals = [V.utc(d["at"]) for d in row.get("disputed_by") or () if V.utc(d["at"]) <= V.utc(now)]
        if rivals and not (corrected and V.utc(corrected) >= max(*rivals, V.utc(verified))):
            return {"state": "pending", "score": None, "reason": "disputed_result"}
        goals = (row["home_goals"], row["away_goals"])
        if not all(type(g) is int and g >= 0 for g in goals):
            return {"state": "pending", "score": None, "reason": "no_regulation_final"}
    except (KeyError, TypeError, *V.BAD):
        return {"state": "pending", "score": None, "reason": "unreadable_result"}
    out = {"state": "verified", "score": f"{goals[0]}-{goals[1]}", "status": row.get("status")}
    if actual != frozen:
        out["kickoff_corrected_minutes"] = round((actual - frozen).total_seconds() / 60.0, 1)
    return out


def pair_state(legs):
    """Both legs verified -> verified; any void -> void; else pending."""
    if any(x["state"] == "void" for x in legs):
        return "void"
    if all(x["state"] == "verified" for x in legs):
        return "verified"
    return "pending"


def _intact(rec, stem):
    body = {k: v for k, v in rec.items() if k != "record_sha256"}
    if V.digest(body) != rec["record_sha256"] or rec["sydney_date"] != stem:
        raise ValueError("record_integrity")
    legs = rec.get("fixtures") or [rec["fixture"]]
    if not V.utc(rec["predicted_at_utc"]) < min(V.utc(f["kickoff_utc"]) for f in legs):
        raise ValueError("not_pre_kickoff")
    return legs


def grade_pair_dir(root, folder, now, finals=None):
    """Rows for every frozen double in ``folder`` (V51's or V51 worldwide), V49 row shape plus leg states."""
    root = Path(root)
    finals = V._results(root) if finals is None else finals
    rows, invalid = [], 0
    for path in sorted((root / V.OUT_NAME / folder).glob("*.json")):
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
            legs = _intact(rec, path.stem)
            states = [leg_state(root, leg, rec["predicted_at_utc"], finals, now) for leg in legs]
        except (ValueError, KeyError, TypeError, OSError, *V.BAD):
            invalid += 1
            continue
        status = pair_state(states)
        scores = [s["score"] for s in states]
        row = {"day": path.stem, "status": status, "actual_scores": scores, "legs": states,
               "fixtures": [{k: f.get(k) for k in ("fixture_id", "home_team", "away_team", "kickoff_utc",
                                                   "competition")} for f in legs],
               "decision_cutoff_utc": rec.get("decision_cutoff_utc") or rec.get("cutoff_utc"),
               "version": rec.get("version"), "record_sha256": rec["record_sha256"]}
        row["early_elimination"] = {}
        for name in ("five", "ten"):
            bet = rec[name]
            lines = [(p["score1"], p["score2"]) for p in bet["lines"]]
            hit = (tuple(scores) in lines) if status == "verified" else None
            row[name] = {"hit": hit, "estimated_coverage": bet["estimated_coverage"],
                         "lines": [f"{a} & {b}" for a, b in lines], "money": None}
            row["early_elimination"][name] = eliminated(lines, states) if status == "pending" else False
        rows.append(row)
    return rows, invalid


def eliminated(lines, states):
    """Early mathematical elimination (V52, 13 Dec 2026): True when a leg is already
    verified and its regulation score appears in that leg's position on none of the
    lines. The double is then certainly lost, but it is NOT settled: the other leg is
    still awaiting its verified result, and the row stays ``pending`` until both legs
    are verified (``pair_state``). A void or unverified leg never eliminates."""
    if any(s.get("state") == "void" for s in states):
        return False
    for i, s in enumerate(states):
        if s.get("state") == "verified" and s.get("score") is not None:
            if all(line[i] != s["score"] for line in lines):
                return True
    return False


EARLY_LOSS_NOTE = {"five": "Five-double lost — second match awaiting final settlement.",
                   "ten": "Ten-double lost — second match awaiting final settlement."}


def outcomes(root, universe, folder=None):
    """Missed locks and no-picks recorded for a universe: {day: record}. ``folder``:
    the outcome folder (V51's ``v51_outcomes`` by default, ``v52_outcomes`` for V52)."""
    if folder is None:
        import v51_full_evidence as F
        folder = F.OUTCOME_DIR
    out = {}
    for path in sorted((Path(root) / V.OUT_NAME / folder / universe).glob("*.json")):
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
            body = {k: v for k, v in rec.items() if k != "record_sha256"}
            if V.digest(body) == rec["record_sha256"] and rec["sydney_date"] == path.stem:
                out[path.stem] = rec
        except (OSError, ValueError, KeyError):
            continue
    return out


def slate_table(rows, outcome_map, *, previews=None):
    """Every Sydney day's state for one universe: verified / pending / void / missed_lock /
    no_eligible_pair / no_pick_insufficient_evidence (and preview days if given)."""
    table = {r["day"]: r["status"] for r in rows}
    for day, rec in outcome_map.items():
        table.setdefault(day, rec["status"])
    for day in previews or ():
        table.setdefault(day, "preview")
    return dict(sorted(table.items()))
