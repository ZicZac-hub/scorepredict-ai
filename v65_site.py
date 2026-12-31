"""What the website shows about the engine that makes the picks now. Reads saved records, writes nothing.

* ``release``: since when it decides, how the two score models are combined, how it was tested and what is not
  proven, its own record and the next check.
* ``of_day``: for one decided or previewed day: which engine really issued it, whether both models answered, what the
  model used and what was unavailable, the critic's points, and after both finals the review.

The private comparison's own lines and numbers are never part of this. If anything here fails the page stays as it was.
"""
from datetime import timedelta
from pathlib import Path

import v65_double as v65
from v56_double import V, read, slate
from zz_agent_tools import BIG_FIVE_DIR, DIR, TRACKS

SOURCES = {"exact-score prices": "exact-score prices", "goal prices": "win/draw/win and goal prices", "team strengths": "team strength from past matches",
           "measured expected goals": "measured expected goals", "injury list": "injury list", "confirmed line-ups": "confirmed line-ups"}
NOT_SCORED = ("injury list", "confirmed line-ups")          # shown, tested, and without weight in the second model


def _folder(root):
    return Path(root) / DIR / BIG_FIVE_DIR


def _words(form, w):
    if form == "linear":
        return f"{round(100*w['v63'])}% blend of match model and prices, {round(100*w['v64'])}% second model with its own team strengths and prices"
    return f"both score models multiplied with the powers {w['v63']:.2f} and {w['v64']:.2f}"


def release(root, now):
    """The release facts for the page, or None while this engine does not decide."""
    if not v65.enabled(root):
        return None
    w, reg = v65.weights(root), v65.registration(_folder(root))
    if not reg:
        return None
    first, last = w["training"]["from_day"], w["training"]["through_day"]
    tried = w["decision"]["tried"][-1]["gain_on_v63"] if w["decision"]["tried"] else None
    board = read(Path(root) / DIR / "v65" / "scoreboard.json") or {}
    pairs = {}
    for track in TRACKS:
        t = (board.get("pairs") or {}).get(track) or {}
        arms = t.get("arms") or {}
        pairs[track] = {"compared": t.get("compared", 0), "pending": (t.get("states") or {}).get("pending", 0), "void": (t.get("states") or {}).get("void", 0),
                        "skipped": (t.get("states") or {}).get("skipped", 0), "hits": (arms.get("v65") or {}).get("hits"), "expected": (arms.get("v65") or {}).get("expected"),
                        "before_hits": (arms.get("v63") or {}).get("hits"), "range": (arms.get("v65") or {}).get("range"),
                        "issued": {k: (t.get("issued") or {}).get(k, 0) for k in ("picks", "hits")}}
    return {"engine": "V65", "since": reg["started"], "from_day": v65.FIRST, "mode": w["mode"], "how": _words(w["form"], w["weights"]) if w["mode"] == "combined" else
            "the blend of match model and prices alone, until a combination passes its test", "trained": [first, last, w["training"]["matches"]],
            "tested": {"matches": tried["matches"], "days": tried["days"], "gain": tried["gain"], "low": tried["low"], "high": tried["high"]} if tried else None,
            "proven_better": bool(w.get("superiority_proven")), "pairs": pairs, "matches_compared": (board.get("matches") or {}).get("compared", 0), "checked": board.get("checked_at")}


def _evidence(note, leg):
    """What stood behind one match: used, known without weight, and missing with the reason."""
    a = note.get("v64")
    have = set((a or {}).get("evidence", {}).get("have") or ())
    if not leg.get("injury_feed"):               # records before 31 December 2026 called an empty answer a list
        have.discard("injury list")
    used = ["match model", SOURCES["exact-score prices"]] + [SOURCES[k] for k in list(SOURCES)[1:] if k in have and k not in NOT_SCORED]
    seen = [SOURCES[k] for k in NOT_SCORED if k in have]
    missing = [SOURCES[k] + (" (no usable list from the provider)" if k == "injury list" else "") for k in SOURCES if a and k not in have]
    if a is None:
        missing.append(f"second model ({(note.get('why') or 'no answer').replace('V64: ', '').replace('V64 ', 'it ')})")
    f = leg["fixture"]
    return {"match": f"{f['home_team']} v {f['away_team']}", "state": note["state"], "used": used, "without_weight": seen, "missing": missing, "moved": round(100*note["moved_from_v63"], 2)}


def _critic(root, day, track, kind, sha):
    r = read(Path(root) / DIR / "v65" / "critic" / f"{day}_{track}_{kind}.json") or {}
    return r.get("text") if r.get("source_sha256") == sha else None


def _line_notes(details, points):
    note = details.get("fifth_line")
    if not note or not note["changed"]:
        return points
    swap = note.get("coverage_swap")
    if swap:
        return [f"Line 5 now covers {' and '.join(swap['line'])} instead of {' and '.join(note['original'])}. "
                f"Exact-score prices favour the change. V65 estimates {swap['after']:.2%} for all five lines combined, "
                f"down from {swap['before']:.2%}.", *points]
    return [f"Line 5 covers a different match result. Its original scores were {' and '.join(note['original'])}.", *points]


def of_record(root, day, rec, track="official", scores=None):
    """A saved decision of any engine: V65 details only when V65 issued it. The review exists for earlier ones too."""
    out = {"issued_by": rec.get("prediction_engine") or None}
    if v65.is_v65(rec):
        import zz_agent_critic as critic
        own, ref = rec["v65"], rec["v63_reference"]
        points = _critic(root, day, track, "lock", rec["record_sha256"])
        if points is None:
            r = critic.review([x["fixture"] for x in rec["legs"]], [x["grid"] for x in rec["legs"]], rec["lines"], v65.parts_of(rec))
            points = critic.sentences(r)
        out.update(state=own["state"], how=_words(own["form"], own["weights"]) if own["state"] == v65.COMBINED else "a match without the second model keeps the earlier blend",
                   matches=[_evidence(n, x) for n, x in zip(own["matches"], rec["legs"])], points=_line_notes(own, points), assumption=own["assumption"],
                   shared_lines=len({tuple(x) for x in rec["lines"]} & {tuple(x) for x in ref["lines"]}), cutoff=rec["cutoff"])
        if track == "official":
            import v65_beside
            out["balanced"] = v65_beside.view(root, rec, scores)
    review = read(Path(root) / DIR / "v65" / "reviews" / track / f"{day}.json")
    if review and review.get("decision_sha256") == rec.get("record_sha256"):
        out["review"] = {"result": review["result"], "rank": review["rank_of_real_pair"], "chance": round(100*review["chance_of_real_pair"], 2),
                         "before": [{"match": m["match"], "goals": m["expected_goals"], "lineup": m["lineup_confirmed"]} for m in review["known_before_kickoff"]["matches"]],
                         "needs": review["known_before_kickoff"]["needs"], "after": [_after(f) for f in review["facts"]],
                         "why": [{"kind": e["kind"], "sure": e["status"] == "finding", "text": e["text"]} for e in review["explanations"]], "next": review["next_test"]}
    return out


def _after(f):
    s = f.get("statistics") or {}
    return {"xg": [s.get(side, {}).get("xg") for side in ("home", "away")] if s else None, "shots": [s.get(side, {}).get("shots") for side in ("home", "away")] if s else None,
            "red_cards": len(f["red_cards"]) if "red_cards" in f else None, "missing": f["missing"]}


def preview(root, now, day):
    """The open V65 preview of a day, for ``v56_official.outlook``, or None when it expired or belongs to another pair."""
    view = read(_folder(root) / v65.PREVIEW) or {}
    try:
        if not (view["day"] == day and slate.intact(view) and view["prediction_engine"] == "V65" and view["preview_only"] is True
                and v65.preview_open(view, now) and v65.active(root, _folder(root), day, V.utc(view["as_of"]))):
            return None
    except (KeyError, TypeError, ValueError, AttributeError):
        return None
    return view


def of_preview(view):
    import zz_agent_critic as critic
    c = view["combination"]
    names = [f"{f['home_team']} v {f['away_team']}" for f in view["fixtures"]]
    import v65_beside
    return {"issued_by": None, "balanced": v65_beside.of_grids(view["grids"], [[x["score1"], x["score2"]] for x in view["lines"]]), "state": c["state"], "how": _words(c["form"], c["weights"]), "expires": view["expires"], "as_of": view["as_of"], "points": _line_notes(c, critic.sentences(view["critic"])),
            "assumption": "the two matches are independent", "shared_lines": len({(x["score1"], x["score2"]) for x in view["lines"]} & {tuple(x) for x in view["v63_lines"]}),
            "matches": [{"match": n, "state": m["state"], "used": ["match model and exact-score prices"] + (["second model"] if m["state"] == v65.COMBINED else []), "without_weight": [],
                         "missing": [] if m["state"] == v65.COMBINED else [f"second model ({(m['why'] or 'no answer').replace('V64: ', '').replace('V64 ', 'it ')})"],
                         "moved": round(100*m["moved_from_v63"], 2)} for n, m in zip(names, c["matches"])]}


def skipped(root, day):
    """Why a day without a pick had none, in plain facts, or None."""
    r = read(Path(root) / DIR / "v65" / "skips" / f"{day}.json")
    return r and {k: r.get(k) for k in ("last_check", "last_reason", "could_data_have_arrived_in_time", "recovery")} | {"checks": (r.get("checks") or {}).get("checks", 0)}
