"""Re-check verified results with the provider and apply confirmed corrections everywhere.

Owner's request (13 Dec 2026): when a result changes (provider correction, a
re-scored match), the website must show the new score; check, and where it
differs, replace it.

Before this module a final was stored once ("never overwrite") and never asked
for again, so a score the provider corrected later stayed wrong on the website
and in every win/loss count.

How it works
============
* **Schedule.** Every stored API-Football final is asked for again 2 hours,
  12 hours, 2 days and 7 days after it was first verified, at most 60 games
  per live cycle (3 requests of 20) and 120 requests a UTC day from the V47
  daily bucket, never from the live bucket that fetches new finals; games in
  prediction records first.
* **Confirmation.** A different regulation score (or a void status) is not
  applied on first sight: it is asked for again after 15 minutes and applied
  only if the provider gives the same answer twice. A difference that goes away
  is dropped.
* **History, never deletion.** The original result files stay as they are. A
  correction is written to ``result_corrections/<fixture>.json`` with every
  change (from, to, when, provider status), and ``apply`` lays the newest
  confirmed score over the stored result wherever results are read
  (``v47_pro_five._results``), so the website, the hit/loss counts and every
  win rate use the corrected score from the next refresh. A correction to
  postponed, cancelled, abandoned or awarded is written as a void record.
* Predictions are never touched: a locked pick stays exactly as it was made;
  only the result it is graded against changes.
"""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

SCHEDULE = (timedelta(hours=2), timedelta(hours=12), timedelta(days=2), timedelta(days=7))
WINDOW = timedelta(days=8)
CONFIRM_AFTER = timedelta(minutes=15)
GROUP = 20
MAX_GROUPS = 3          # requests per live cycle
DAILY_REQUESTS = 120    # per UTC day, from the V47 daily bucket (kind "recheck"), never the live bucket
CHECK_DIR = "result_checks"
CORRECTION_DIR = "result_corrections"
PRIORITY_DIRS = ("v52_sets", "v52_world_sets", "v52_single_sets",
                 "v51_sets", "v51_world_sets", "v51_single_sets", "pair_sets", "custom_sets", "sets",
                 "v49_sets", "v50_big_sets", "v50_board_sets", "v50_cl_pro_sets")


def _v():
    import v47_pro_five
    return v47_pro_five


def _w():
    import v47_worldwide
    return v47_worldwide


def _utc(value):
    dt = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _base(root):
    return Path(root) / _v().OUT_NAME


def _read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _write(path, obj):
    _w()._write(Path(path), obj)


def corrections(root):
    """{fixture id: correction record} for every confirmed correction."""
    out = {}
    for path in (_base(root) / CORRECTION_DIR).glob("*.json"):
        rec = _read(path)
        if isinstance(rec, dict) and rec.get("fixture_id") and rec.get("history"):
            out[str(rec["fixture_id"])] = rec
    return out


def steps(rec):
    """The readable corrections of one match, oldest first: {"at", "to", "goals", "status"}. One that
    cannot be read is left out by itself; the score before it and the ones after it still count."""
    out = []
    for item in rec.get("history") or []:
        try:
            to = str(item["to"])
            goals = None if to == "void" else tuple(int(x) if x.isdecimal() else None for x in to.split("-"))
            if goals is not None and (len(goals) != 2 or None in goals):
                continue
            if datetime.fromisoformat(str(item["confirmed_at_utc"]).replace("Z", "+00:00")).tzinfo is None:
                continue
            out.append({"at": item["confirmed_at_utc"], "to": to, "goals": goals, "status": item.get("provider_status"),
                        "source": item.get("source")})
        except (KeyError, TypeError, ValueError):
            continue
    return sorted(out, key=lambda s: _utc(s["at"]))


def apply(root, finals):
    """Lay the newest confirmed correction over the stored finals (in place; returns finals).
    ``score_history`` keeps what was known before it, so an earlier instant can still be graded
    with the score of that time (``v51_settle.leg_state``)."""
    for fid, rec in corrections(root).items():
        key = ("API-Football", fid)
        if key not in finals:
            continue
        good = steps(rec)
        if not good:
            continue
        history = {"score_history": {"first": [finals[key].get("home_goals"), finals[key].get("away_goals"),
                                               finals[key].get("status")], "steps": good}}
        last = good[-1]
        if last["to"] == "void":
            finals[key] = dict(finals[key], **history)
            continue           # handled by the void record graders already read
        h, a = last["goals"]
        row = dict(finals[key], **history)
        row.update(home_goals=h, away_goals=a, corrected_from=rec["history"][0]["from"],
                   corrected_at_utc=last["at"], correction_count=len(rec["history"]),
                   correction_source=last.get("source"))
        if last["status"]:
            row["status"] = last["status"]
        finals[key] = row
    return finals


def _priority(root):
    ids = set()
    for d in PRIORITY_DIRS:
        for path in (_base(root) / d).glob("*.json"):
            rec = _read(path) or {}
            legs = rec.get("fixtures") or ([rec["fixture"]] if isinstance(rec.get("fixture"), dict) else [])
            ids.update(str(leg.get("fixture_id")) for leg in legs if isinstance(leg, dict))
    for path in [*(_base(root) / "v52_game_sets").glob("*/*.json"), *(_base(root) / "v51_game_sets").glob("*/*.json")]:
        rec = _read(path) or {}
        for leg in rec.get("fixtures") or ([rec["fixture"]] if isinstance(rec.get("fixture"), dict) else []):
            if isinstance(leg, dict):
                ids.add(str(leg.get("fixture_id")))
    return ids


def _checks(root, fid):
    return _read(_base(root) / CHECK_DIR / f"{fid}.json") or {"fixture_id": str(fid), "checks": []}


def due(root, finals, now, priority=None):
    """Fixture ids whose next re-check is due (pending confirmations first, then records' games)."""
    now = _utc(now)
    priority = _priority(root) if priority is None else priority
    pending, regular = [], []
    for (provider, fid), res in finals.items():
        if provider != "API-Football":
            continue
        state = _checks(root, fid)
        if state.get("pending"):
            if now >= _utc(state["pending"]["first_seen_at_utc"]) + CONFIRM_AFTER:
                pending.append(fid)
            continue
        try:
            verified = _utc(res["verified_at_utc"])
        except (KeyError, TypeError, ValueError):
            continue
        checks = state.get("checks") or []
        n = len(checks)
        if now - verified > WINDOW or n >= len(SCHEDULE) or now < verified + SCHEDULE[n]:
            continue
        # A backlog game (first asked long after verification) keeps the schedule's spacing.
        if n and now < _utc(checks[-1]["at_utc"]) + (SCHEDULE[n] - SCHEDULE[n - 1]):
            continue
        regular.append((fid in priority, verified, fid))
    regular.sort(reverse=True)
    return pending + [fid for _, _, fid in regular]


def compare(root, item, stored, now):
    """Record one provider answer for a stored final; returns "corrected", "pending",
    "confirmed_same", "reverted" or None (answer not usable)."""
    w = _w()
    now = _utc(now)
    try:
        rec = w._compact(item)
    except Exception:  # noqa: BLE001
        return None
    fid = str(stored.get("fixture_id"))
    if rec["fixture_id"] != fid or any(str(stored.get(k)) != str(rec[k]) for k in ("home_team_id", "away_team_id")
                                       if stored.get(k)):
        return None
    status = rec["status"]
    score = rec.get("regulation_score") or {}
    if status in w.FINISHED and all(type(score.get(s)) is int and score[s] >= 0 for s in ("home", "away")):
        seen = f"{score['home']}-{score['away']}"
    elif status in w.VOID:
        seen = "void"
    else:
        return None
    current = f"{stored['home_goals']}-{stored['away_goals']}"
    path = _base(root) / CHECK_DIR / f"{fid}.json"
    state = _checks(root, fid)
    pending = state.get("pending")
    if seen == current:
        state.pop("pending", None)
        state["checks"] = (state.get("checks") or []) + [{"at_utc": now.isoformat(), "score": seen, "status": status}]
        _write(path, state)
        return "reverted" if pending else "confirmed_same"
    if not pending or pending.get("score") != seen:
        state["pending"] = {"score": seen, "status": status, "first_seen_at_utc": now.isoformat()}
        _write(path, state)
        return "pending"
    if now - _utc(pending["first_seen_at_utc"]) < CONFIRM_AFTER:
        return "pending"
    # Seen twice, at least CONFIRM_AFTER apart: apply.
    cpath = _base(root) / CORRECTION_DIR / f"{fid}.json"
    corr = _read(cpath) or {"fixture_id": fid, "provider": "API-Football", "home_team": stored.get("home_team"),
                            "away_team": stored.get("away_team"), "kickoff_utc": stored.get("kickoff_utc"),
                            "history": []}
    corr["history"].append({"from": current, "to": seen, "provider_status": status,
                            "first_seen_at_utc": pending["first_seen_at_utc"], "confirmed_at_utc": now.isoformat(),
                            "source": "API-Football /fixtures?ids, score.fulltime (re-check)"})
    _write(cpath, corr)
    if seen == "void":
        w.accept_void(root, item, {"fixture_id": fid, "kickoff_utc": stored.get("kickoff_utc")}, now)
    state.pop("pending", None)
    state["checks"] = (state.get("checks") or []) + [{"at_utc": now.isoformat(), "score": seen, "status": status,
                                                       "corrected_from": current}]
    _write(path, state)
    return "corrected"


def run(root, finals, now, fetch, report, *, max_groups=MAX_GROUPS):
    """One cycle: ask the provider again for due finals (20 per request) and record what it says.
    ``fetch(params)`` returns the /fixtures items or None."""
    ids = due(root, finals, now)
    report.setdefault("result_rechecks", {"asked": 0, "corrected": 0, "pending": 0, "same": 0})
    out = report["result_rechecks"]
    for i in range(0, min(len(ids), GROUP * max_groups), GROUP):
        group = ids[i:i + GROUP]
        items = fetch({"ids": "-".join(group)})
        if items is None:
            break
        out["asked"] += len(group)
        for item in items or []:
            fid = str((item.get("fixture") or {}).get("id"))
            stored = finals.get(("API-Football", fid))
            if fid not in group or stored is None:
                continue
            got = compare(root, item, stored, now)
            if got == "corrected":
                out["corrected"] += 1
            elif got == "pending":
                out["pending"] += 1
            elif got in ("confirmed_same", "reverted"):
                out["same"] += 1
    return out
