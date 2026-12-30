"""Time-bound evidence for V65 nominations. Never reads a later dossier or changes a goal grid."""
from datetime import timedelta

from zz_agent_tools import utc

POLICY = "early-evidence-1"
# Additional selection discounts, after the original reliability calculation.
# These are policy settings, not fitted probabilities.
DISCOUNT = {"injuries": .90, "measured_xg": .90, "players": .95}
FIELDS = ("prices", "history", *DISCOUNT)


def fresh(row, at, age):
    try:
        return row.get("usable") is True and timedelta(0) <= utc(at) - utc(row["received_at_utc"]) <= age
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
        return False


def profile(game, at, *, prices):
    """Use only the model's input receipts, including each side's xG sample.
    Confirmed XIs are shown separately: they are rarely out at nomination.
    """
    import v63_evidence as E
    from v51_model import MIN_XG_GAMES

    raw = game.get("input_states")
    inputs = raw.get("inputs") if isinstance(raw, dict) else None
    inputs = inputs if isinstance(inputs, dict) else {}
    injury, xg, players = (inputs[k] if isinstance(inputs.get(k), dict) else {} for k in DISCOUNT)
    ev = game.get("evidence") or {}
    injury_ok = injury.get("state") in E.USABLE and fresh(injury, at, E.MAX_AGE["injuries"])
    # An archived match-level player summary is also usable when the model
    # supplied both teams from its cutoff-bound history instead of season lists.
    player_ok = (players.get("both_teams") is True and players.get("state") == E.REPORTED and
                 (fresh(players, at, E.MAX_AGE["players"]) if players.get("received_at_utc")
                  else players.get("usable") is True))
    measured = False
    if xg.get("state") == E.REPORTED and xg.get("receipts_verified") is True and xg.get("both_teams") is True and xg.get("usable") is True:
        try:
            groups = xg["fixtures"]
            measured = all(len(set(groups[k])) == len(groups[k]) >= MIN_XG_GAMES and
                           all(utc(xg["receipts"][fid]["at"]) <= utc(at) and
                               len(xg["receipts"][fid]["sha256"]) == 64 and
                               all(c in "0123456789abcdef" for c in xg["receipts"][fid]["sha256"]) for fid in groups[k])
                           for k in ("h", "a"))
        except (KeyError, TypeError, AttributeError, ValueError, OverflowError):
            measured = False
    checks = {"prices": bool(prices), "history": ev.get("core_evidence") is True,
              "injuries": injury_ok, "measured_xg": measured, "players": player_ok}
    return {"checks": checks, "complete": all(checks.values()), "available": sum(checks.values()),
            "lineups": ev.get("lineups_confirmed") is True,
            "injury_status": injury.get("state") if injury_ok or injury.get("state") not in E.USABLE else "stale"}


def factor(evidence):
    value = 1.
    for name, weight in DISCOUNT.items():
        if not evidence["checks"][name]:
            value *= weight
    return round(value, 6)


def screen(f, at, market):
    """Every listed match stays visible, even when rejected before full modelling."""
    return {"id": str(f["fixture_id"]), "match": f"{f['home_team']} v {f['away_team']}",
            "as_of": at.isoformat(), "checks": {"prices": bool(market)},
            "stage": "outside shortlist" if market else "no usable prices"}


def late_row(game, leg, at):
    """Show the same checks in the automatic fallback window. Rejected legs do not enter the ranker."""
    f = game["fixture"]
    row = screen(f, at, bool(leg))
    check = profile(game, at, prices=bool(leg))
    if not leg:
        check["checks"].pop("prices")  # May have been excluded before prices were checked.
        return {**row, "checks": check["checks"], "stage": "failed input checks"}
    check["lineups"] = leg["lineup"]
    return {**row, **check, "stage": "modelled", "books": len(leg["books"]), "factor": factor(check)}


def late_rank(root, day, legs, now, least, second, weights, candidates):
    """Use discounted copies for selection. Keep legacy reliability and the replayable lock intact."""
    import v65_double
    copies, originals = [], {}
    for ko, item, top in legs:
        fid = str(item["fixture"]["fixture_id"])
        originals[fid] = item
        adjusted = item["reliability"] * candidates[fid]["factor"]
        copies.append((ko, {**item, "reliability": adjusted}, top))
    best, answers, why = v65_double.rank(root, day, copies, now, least, second, weights)
    if best:
        ids = [str(x["fixture"]["fixture_id"]) for x in best["legs"]]
        a, b = [originals[i] for i in ids]
        details = {"policy": POLICY, "candidates": list(candidates.values()), "selected": ids,
                   "adjusted_score": best["ranking_score"]}
        best = {**best, "legs": [a, b], "ranking_score": best["coverage"]*a["reliability"]*b["reliability"],
                "late_evidence": details}
    return best, answers, why


def top_scores(q):
    return sorted(((float(q[h, a]), h, a) for h in range(10) for a in range(10)),
                  key=lambda x: (-x[0], x[1], x[2]))[:5]


def candidate(leg):
    from v65_model import grid
    f = leg["fixture"]
    top = top_scores(grid(leg["grid"]))
    return {**screen(f, utc(leg["as_of"]), True), **leg["evidence"], "stage": "modelled",
            "fixture": {k: f[k] for k in ("fixture_id", "home_team_id", "away_team_id", "kickoff_utc")},
            "top": [f"{h}-{a}" for _, h, a in top], "mass": sum(p for p, _, _ in top),
            "books": leg["bookmakers"], "base_reliability": leg["base_reliability"],
            "factor": factor(leg["evidence"]), "reliability": leg["reliability"]}


def snapshot(made, screened, pairs, day):
    """Seal the field and one pair per group before outcomes. No new official lines."""
    import v65_double
    rows = {str(x["fixture"]["fixture_id"]): candidate(x) for x in made if "evidence" in x}
    others = [x for x in screened.values() if x["id"] not in rows]
    trials = {}
    for _, _, _, a, b in pairs:
        ids = [str(x["fixture"]["fixture_id"]) for x in (a, b)]
        if any(i not in rows for i in ids):
            continue
        group = "full" if all(rows[i]["complete"] for i in ids) else "partial"
        if group not in trials:
            ordered = sorted((a, b), key=lambda x: (x["fixture"]["kickoff_utc"], str(x["fixture"]["fixture_id"])))
            ids = [str(x["fixture"]["fixture_id"]) for x in ordered]
            mass, lines, _ = v65_double.published_five(ordered, day)
            trials[group] = {"ids": ids, "lines": lines, "mass": mass}
        if len(trials) == 2:
            break
    return {"policy": POLICY, "discounts": DISCOUNT, "candidates": list(rows.values()) + others,
            "comparison": trials}


def for_page(snapshot):
    """Leave private research lines and team IDs out of the website."""
    return [{k: v for k, v in item.items() if k not in ("top", "fixture", "mass")}
            for item in (snapshot or {}).get("candidates", [])]


def _counts():
    return {"verified": 0, "hits": 0, "expected": 0., "pending": 0, "void": 0}


def _add(counts, state, mass, hit):
    counts[state] += 1
    if state == "verified":
        counts["hits"] += int(hit)
        counts["expected"] += mass


def registered(counts, seen, row, rec, q, score):
    """Separate near-kickoff sample. Only intact registered grids with their original input report.
    live_v63 admitted these matches only after a successful price consensus.
    """
    try:
        fid = str(row["fixture"])
        inputs = rec["input_states"]["inputs"]
        if (fid in seen or fid != str(rec["fixture"]["fixture_id"]) or rec.get("prospective") is not True
                or rec.get("status") != "frozen" or utc(row["cutoff"]) != utc(rec["cutoff_utc"])
                or utc(row["kickoff"]) != utc(rec["fixture"]["kickoff_utc"])
                or "core_evidence" not in rec["evidence"] or not all(k in inputs for k in DISCOUNT)):
            return
        group = "full" if profile(rec, row["cutoff"], prices=True)["complete"] else "partial"
        top = top_scores(q)
        _add(counts[group], "verified", sum(p for p, _, _ in top), score in [f"{h}-{a}" for _, h, a in top])
        seen.add(fid)
    except (KeyError, TypeError, ValueError, AttributeError, IndexError, OverflowError):
        return


def compare(root, now, finals):
    """Score precommitted candidates and matched-day doubles, apart from actual locks."""
    import v65_early as early
    import v51_settle as settle
    import v47_pro_five as V

    now = utc(now)
    groups = ("full", "partial")
    matches, doubles = ({k: _counts() for k in groups} for _ in range(2))
    excluded = unpaired = pending_days = 0
    seen = set()
    for path in sorted(early._folder(root).glob("????-??-??.json")):
        rec = early.saved(root, path.stem)
        if not rec:
            excluded += 1
            continue
        snap = rec.get("field") or {}
        if not isinstance(snap, dict) or snap.get("policy") != POLICY or early.withdrawn(root, path.stem):
            continue
        try:
            issued = utc(rec["asked"])
            if issued > now:
                continue
            rows = [x for x in snap["candidates"] if x["stage"] == "modelled"]
            states, buckets, scores = {}, {}, []
            for x in rows:
                fid, f = x["id"], x["fixture"]
                if (str(f["fixture_id"]) != fid or fid in states or fid in seen or
                        not utc(x["as_of"]) <= issued < utc(f["kickoff_utc"]) or
                        V.sydney_day(f["kickoff_utc"]) != path.stem or len(set(x["top"])) != 5 or
                        x["complete"] != all(x["checks"][k] for k in FIELDS)):
                    raise ValueError("candidate identity, cutoff or checks")
                states[fid] = got = settle.leg_state(root, f, rec["asked"], finals, now)
                buckets[fid] = "full" if x["complete"] else "partial"
                scores.append((buckets[fid], got["state"], float(x["mass"]), got["score"] in x["top"]))
            results = {}
            for key, test in snap["comparison"].items():
                a, b = test["ids"]
                lines = test["lines"]
                if (a == b or key != ("full" if buckets[a] == buckets[b] == "full" else "partial")
                        or len({tuple(line) for line in lines}) != 5 or any(len(line) != 2 for line in lines)):
                    raise ValueError("invalid comparison pair")
                got = [states[a], states[b]]
                results[key] = (settle.pair_state(got), float(test["mass"]), [x["score"] for x in got] in lines)
        except (KeyError, ValueError, TypeError, IndexError, AttributeError, OverflowError):
            excluded += 1
            continue
        seen.update(states)
        for key, state, mass, hit in scores:
            _add(matches[key], state, mass, hit)
        if len(results) < 2:
            unpaired += 1
        elif any(v[0] != "verified" for v in results.values()):
            pending_days += 1
        else:
            for key, result in results.items():
                _add(doubles[key], *result)
    return {"policy": POLICY, "matches": matches, "doubles": doubles, "excluded": excluded,
            "unpaired_days": unpaired, "unsettled_days": pending_days, "research_only": True}
