"""Append-only diagnosis of every settled official V52 double, won or lost.

The original failure report (``v52_failures/big/<day>.json``) is written once, minutes after
settlement, often before the provider's match events arrive: for 18 Dec 2026 it says the
events were unchecked, and the 76th-minute penalty of FC Nordsjaelland v KuPS only arrived
two hours later. This module never rewrites that file. It writes numbered revisions to
``data/v47_pro_five/v53/diagnostics/<day>.<n>.json``, a new one only when what is known has
changed, each naming the revision it follows.

Causes are kept apart:

* ``score_model``  how surprising each real score was, in standard deviations of the surprise
  the model itself expected. Within two is ordinary variation, not evidence of an error.
* ``pair_choice``  whether other eligible pairs would have won and where they ranked (only from
  a slate frozen at the lock, ``v53_slate``; never rebuilt later).
* ``evidence`` / ``market``  what was missing at the lock and how old each price list was.
* ``match_events``  red cards, penalties and own goals, which no pre-match model knows.
"""
from datetime import timedelta
import json
import math
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v51_sources as S
import v52_failures as FA
import v53_market
import v53_slate as Z

VERSION = "v53-diagnosis-v1"
ORDINARY = 2.0
SLATE_RESULTS_AFTER = timedelta(hours=48)      # by then every match of the slate should be settled
OPEN_DAYS = 14                                 # how long late match events are still waited for


def folder(root):
    return Z.base(root) / "diagnostics"


def surprise(grid, score):
    """-ln p of the real score, its expectation under the grid, and the distance in sd."""
    cell = FA._cell(score)
    q = np.asarray(grid, dtype=float)
    p = float(q[cell]) if cell is not None else 0.0
    flat = q.ravel()[q.ravel() > 0]
    info = -np.log(flat)
    mean = float((flat * info).sum())
    sd = math.sqrt(max(float((flat * info ** 2).sum()) - mean ** 2, 1e-12))
    if p <= 0:
        return {"probability": p, "surprise": None, "expected_surprise": round(mean, 4), "sd_above_expected": None,
                "ordinary": False}
    z = (-math.log(p) - mean) / sd
    return {"probability": round(p, 6), "surprise": round(-math.log(p), 4), "expected_surprise": round(mean, 4),
            "sd_above_expected": round(z, 2), "ordinary": z <= ORDINARY}


def market_state(root, leg, cutoff):
    """Age of every bookmaker list the old selector would have used, and which had been withdrawn."""
    quotes = V.load_quotes(root, leg["fixture_id"])
    snap = v53_market.snapshots(quotes, cutoff=cutoff, kickoff=leg["kickoff_utc"])
    quality = v53_market.quality(snap, cutoff)
    withdrawn = [{"bookmaker": x["bookmaker"],
                  "receipt_age_minutes": round((V.utc(cutoff) - V.utc(x["receipt_utc"])).total_seconds() / 60, 1)}
                 for x in snap["left_out"] if x["reason"] == "withdrawn"]
    return {"bookmakers_at_lock": len(leg.get("bookmakers") or []), "bookmakers_still_offering": len(quality["books"]),
            "newest_receipt_age_minutes": quality["newest_receipt_age_minutes"],
            "oldest_provider_update_age_minutes": quality["oldest_provider_update_age_minutes"],
            "withdrawn_but_counted": withdrawn}


def pair_choice(root, day, finals, cutoff, record):
    """Winning pairs inside the slate frozen at the lock, with their ranks."""
    import v51_settle as settle
    slate = S._read(Z.base(root) / "slates" / f"{day}.json")
    if not Z.intact(slate) or slate.get("status") != "frozen" \
            or slate.get("official_record_sha256") != record["record_sha256"]:
        return {"status": "no_frozen_slate"}
    written = V.utc(slate["written_at_utc"])
    if cutoff < V.utc(slate["cutoff_utc"]) + SLATE_RESULTS_AFTER:
        return {"status": "waiting_for_the_other_results"}
    scores = {}
    for fid, leg in slate["fixtures"].items():
        state = settle.leg_state(root, leg, written, finals, cutoff)
        if state["state"] == "verified":
            scores[fid] = state["score"]
    pool = {fid: f for fid, f in slate["fixtures"].items() if f["core_evidence"]}
    ranked = Z.ranked_pairs(pool, {fid: np.asarray(f["v52_grid"]) for fid, f in pool.items()})
    settled = [(i, r) for i, r in enumerate(ranked, 1) if r[1] in scores and r[2] in scores]
    won = [i for i, (_, a, b, joint) in settled
           if any((f"{x[0]}-{x[1]}", f"{y[0]}-{y[1]}") == (scores[a], scores[b]) for _, x, y, _, _ in joint)]
    return {"status": "from_frozen_slate", "pairs": len(ranked), "pairs_settled": len(settled),
            "winning_pairs": len(won), "winning_ranks": won[:10],
            "expected_winning_pairs": round(sum(r[0] for _, r in settled), 2),
            "official_rank": slate["official_rank_in_every_league_pool"]}


def diagnose(root, row, record, finals, cutoff):
    """Everything asked of a settled double, from the frozen record and receipts so far."""
    res = FA.analyse(record, row["actual_scores"], root=root, cutoff=cutoff)
    at = V.utc(record["decision_cutoff_utc"])
    fifth = float(record["five"]["lines"][4]["joint_probability"])
    real = (res.get("combination") or {}).get("probability")
    legs, unresolved = [], []
    for leg, out, score in zip(record["fixtures"], res["legs"], row["actual_scores"]):
        grid, _ = FA._grid(leg, ("v525_grid", "v52_grid", "v51_grid"))
        events = out.get("events")
        if not (events or {}).get("checked"):
            unresolved.append(str(leg["fixture_id"]))
        legs.append({"fixture_id": str(leg["fixture_id"]), "match": out["match"], "actual": score,
                     "rank": out.get("rank"), "score_model": surprise(grid, score),
                     "goal_error": out.get("goal_error"), "evidence_missing": out.get("evidence_missing"),
                     "lineups_at_lock": out.get("lineups_at_lock"), "market": market_state(root, leg, at),
                     "events": events})
    unusual = [x["match"] for x in legs if not x["score_model"]["ordinary"]]
    stale = [x["match"] for x in legs if x["market"]["withdrawn_but_counted"]]
    played = [x["match"] for x in legs if x["events"] and any(x["events"][k] for k in ("red_cards", "penalties", "own_goals"))]
    coverage = float(record["five"]["estimated_coverage"])
    return {"hit": bool(row["five"]["hit"]), "actual": list(row["actual_scores"]), "estimated_coverage": coverage,
            "chance_of_a_miss": round(1 - coverage, 6), "joint_rank": (res.get("combination") or {}).get("rank"),
            "actual_probability": real, "fifth_line_probability": round(fifth, 6),
            "fifth_minus_actual": round(fifth - real, 6) if real is not None else None,
            "legs": legs, "pair_choice": pair_choice(root, row["day"], finals, cutoff, record),
            "categories": res["categories"], "reasons": FA.website_reasons(res),
            "combination": res.get("combination"),
            "causes": {"score_unlike_the_model": unusual, "withdrawn_prices_used": stale, "match_events": played,
                       "lineups_missing": [x["match"] for x in legs if x["lineups_at_lock"] is False],
                       "ordinary_variation": not row["five"]["hit"] and not unusual},
            "events_outstanding": unresolved}


def revisions(root, day=None):
    """{day: [revisions oldest first]}; a damaged file is ignored."""
    out = {}
    for path in folder(root).glob("*.json"):
        name, _, number = path.stem.rpartition(".")
        if not number.isdigit() or (day and name != day):
            continue
        rec = S._read(path)
        if Z.intact(rec) and rec.get("sydney_date") == name and rec.get("revision") == int(number):
            out.setdefault(name, []).append(rec)
    return {d: sorted(v, key=lambda r: r["revision"]) for d, v in out.items()}


def _may_change(last, row, cutoff):
    """Only look again while something can still arrive: events, other results or a correction."""
    if last["version"] != VERSION or last["actual"] != list(row["actual_scores"]):
        return True
    if cutoff > V.utc(row["decision_cutoff_utc"]) + timedelta(days=OPEN_DAYS):
        return False
    return bool(last["events_outstanding"]) or last["pair_choice"]["status"] == "waiting_for_the_other_results"


def update(root, rows, finals, cutoff, *, publish=True):
    """Add a revision for each settled official double whose diagnosis is new or has changed."""
    root, written = Path(root), []
    known = revisions(root)
    for row in rows:
        if row.get("status") != "verified":
            continue
        try:
            done = _revise(root, row, known.get(row["day"], []), finals, cutoff, publish)
        except (*V.BAD, IndexError):      # one unreadable day never hides the others
            continue
        if done:
            written.append(done)
    return written


def _revise(root, row, past, finals, cutoff, publish):
    record = S._read(root / V.OUT_NAME / "v52_sets" / f"{row['day']}.json")
    if not Z.intact(record) or record["record_sha256"] != row["record_sha256"]:
        return None
    if past and not _may_change(past[-1], row, cutoff):
        return None
    body = json.loads(json.dumps(diagnose(root, row, record, finals, cutoff), allow_nan=False, default=float))
    signature = V.digest({"version": VERSION, "pick": record["record_sha256"], "body": body})
    if past and past[-1]["signature"] == signature:
        return None
    number = len(past) + 1
    why = ("first diagnosis" if not past else "score corrected" if past[-1]["actual"] != body["actual"]
           else "match events arrived" if past[-1]["events_outstanding"] != body["events_outstanding"]
           else "more results or a newer method")
    rec = {"version": VERSION, "sydney_date": row["day"], "revision": number, "why": why, "signature": signature,
           "follows_sha256": past[-1]["record_sha256"] if past else None,
           "pick_record_sha256": record["record_sha256"], "written_at_utc": V.utc(cutoff).isoformat(),
           "note": "Explains a settled pick from what was frozen; the pick and earlier revisions never change.",
           **body}
    return [row["day"], number, why] if publish and Z._once(folder(root) / f"{row['day']}.{number}.json", rec) else None


def latest(root):
    return {day: recs[-1] for day, recs in revisions(root).items()}


def summary(root):
    """Short public view for the status file: expected against actual, and what each miss was."""
    recs = [r for _, r in sorted(latest(root).items())]
    if not recs:
        return {"settled": 0}
    expected = sum(r["estimated_coverage"] for r in recs)
    none = math.prod(1 - r["estimated_coverage"] for r in recs)
    return {"settled": len(recs), "hits": sum(r["hit"] for r in recs), "expected_hits": round(expected, 3),
            "chance_of_no_hit_so_far": round(none, 4),
            "days": [{"day": r["sydney_date"], "hit": r["hit"], "joint_rank": r["joint_rank"],
                      "ranks": [x["rank"] for x in r["legs"]], "actual_probability": r["actual_probability"],
                      "fifth_line_probability": r["fifth_line_probability"], "causes": r["causes"],
                      "winning_pairs_in_slate": r["pair_choice"].get("winning_pairs"),
                      "events_outstanding": r["events_outstanding"], "revision": r["revision"]} for r in recs[-14:]]}
