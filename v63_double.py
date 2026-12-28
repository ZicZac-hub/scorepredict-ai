"""Exact Five Double. One official set, with the unblended same-pair forecast for audit.

V58 supplies the match model including any confirmed player adjustment. The other half
comes from the V62 accepted price consensus at this exact cutoff. No fit on results.
"""
import math
from itertools import combinations
from math import log

import v56_double as base
from v56_double import V, read, seal, shape, slate, strings

FILE = "v63_registration.json"
VERSION = "v63-double-1"
NAMED = "v63-owner-1"
FIRST = "2026-12-24"
RULES = dict(version=VERSION, named_version=NAMED, from_day=FIRST,
             market_share=.5, comparator="V58 on identical fixtures and cutoff",
             selector="V58 first eligible window, maximum reliability-weighted coverage",
             selector_shadow="rank by hybrid on the same window, research only",
             reference_floor=True, minimum_paired_days=28, minimum_settled_doubles=1000)


def registration(folder, start=None):
    path = folder / FILE
    if start is not None:
        V._once(path, seal({**RULES, "started": start.isoformat()}))
    if not path.exists():
        return None
    rec = read(path)
    if not (isinstance(rec, dict) and slate.intact(rec)
            and all(rec.get(k) == v for k, v in RULES.items()) and rec.get("started")):
        raise ValueError("Invalid V63 registration")
    if start is not None and V.utc(rec["started"]) > start:
        raise ValueError("V63 registration is in the future")
    return rec


def active(folder, day, at):
    reg = registration(folder) if day >= FIRST else None
    return reg if reg and V.utc(reg["started"]) <= at else None


def blend(leg):
    q, m = (shape.grid(leg[k]) for k in ("grid", "market_grid"))
    return {**leg, "grid": ((q + m) / 2).round(12).tolist()}


NONE_PASSED = "No pair passed V63 exact-score and coverage checks"


def rank(legs, now, least):
    """V58's best pair among those that reach the coverage floor on both models.

    Fixture selection stays V58's. Normally its leading pair passes both checks and nothing else is
    looked at. Until 23 Dec 2026 a leading pair below V63's floor also blocked every other pair."""
    best, reason = base.rank(legs, now, shadow=True, least=least)
    if best:
        joint = slate.five_of(*(slate._leg_top(blend(x)["grid"]) for x in best["legs"]))
        if not joint or joint[0] < least:
            return _best(legs, now, least, lambda ref, joint: ref["ranking_score"])
    return best, reason


def shadow_rank(legs, now, least):
    """Which pair would hybrid ranking choose in this same window? Diagnostic only."""
    candidate, reason = base.rank(legs, now, shadow=True, least=least)
    if not candidate:
        return None, reason
    return _best(legs, now, least, lambda ref, joint:
                 joint[0]*ref["legs"][0]["reliability"]*ref["legs"][1]["reliability"])


def _best(legs, now, least, score):
    """The highest ``score`` among pairs that pass both models' floors. The earliest pair wins a tie."""
    rows = sorted(legs, key=lambda x: (x[0], str(x[1]["fixture"]["fixture_id"])))
    tops = [slate._leg_top(blend(leg)["grid"]) for _, leg, _ in rows]
    best, high = None, -1.
    for i, j in combinations(range(len(rows)), 2):
        ref, _ = base.rank((rows[i], rows[j]), now, shadow=True, least=least)
        joint = slate.five_of(tops[i], tops[j]) if ref else None
        if joint and joint[0] >= least and score(ref, joint) > high:
            best, high = ref, score(ref, joint)
    return best, NONE_PASSED


def checks_file(folder, day):
    return folder.parent / "v63_selector" / "checks" / (day + ".json")


def note_check(folder, status, reason, now):
    """Why a decision window ended without a lock. A research log, never read by a decision.

    One row for every five minutes. It lets the audit say whether prices or history cost a day its pick."""
    if not status["checked"]:
        return
    from zz_agent_tools import write
    path = checks_file(folder, status["day"])
    old = read(path) or {}
    rows = dict(old["checks"]) if isinstance(old.get("checks"), dict) else {}
    rows[now.replace(minute=now.minute//5*5, second=0, microsecond=0).isoformat()] = {
        "reason": reason, **{k: status[k] for k in ("checked", "eligible", "confirmed", "excluded")}}
    write(path, {"day": status["day"], "research_only": True, "checks": rows})


PRICE_REASONS = ("fewer than three recent price lists", "the saved match forecast was made without three recent price lists",
                 "the saved match forecast also used prices outside the limits")


def skipped_why(folder, day):
    """What stood between a skipped day and its pick: match checks refused for prices, and for all else."""
    try:
        rows = read(checks_file(folder, day))["checks"].values()
        refused = [(why, n) for r in rows for why, n in r["excluded"].items()]
        prices = sum(n for why, n in refused if why in PRICE_REASONS)
        return {"day": day, "checks": len(rows), "eligible_at_most": max(r["eligible"] for r in rows),
                "refused_for_prices": prices, "refused_for_other_reasons": sum(n for _, n in refused) - prices}
    except base.BAD:
        return {"day": day, "checks": 0}


def trial_file(folder, day):
    return folder.parent / "v63_selector" / "decisions" / (day + ".json")


def save_trial(folder, lock, alternative, eligibility=None):
    """Store the challenger outside all official readers. Bind it to one immutable lock."""
    V._once(trial_file(folder, lock["day"]), seal(dict(
        version="v63-selector-study-1", research_only=True, day=lock["day"],
        cutoff=lock["cutoff"], issued=lock["issued"], official_sha=lock["record_sha256"],
        alternative=alternative, eligibility=eligibility)))


def grade_trial(root, rec, now, finals):
    """Apply identical model weights and timing, varying only which pair was selected."""
    import v57_big_five as daily
    day, folder = rec["day"], daily.folder(root)
    try:
        study = read(trial_file(folder, day))
        if not study:
            return {"state": "missing"}
        if (not slate.intact(study) or study["official_sha"] != rec["record_sha256"]
                or study["research_only"] is not True or study["day"] != day
                or study["issued"] != rec["issued"] or study["cutoff"] != rec["cutoff"]):
            return {"state": "invalid"}
        alt = study["alternative"]
        if set(alt) != {"legs","lines","coverage","ranking_score"}:
            return {"state": "invalid"}
        ref = seal({**{k:v for k,v in rec["v58_reference"].items() if k!="record_sha256"}, **alt})
        candidate = promote(ref, registration(folder))
        if not daily.validate(root, candidate, day, None, now, archive=True):
            return {"state": "invalid"}
        states = [base.settle.leg_state(root, x["fixture"], rec["issued"], finals, now) for x in alt["legs"]]
        state = base.settle.pair_state(states)
        if state != "verified":
            return {"state": state}
        return dict(state=state, changed={x["source"] for x in rec["legs"]} != {x["source"] for x in alt["legs"]},
                    hit=[r["score"] for r in states] in candidate["lines"])
    except base.BAD + (OSError,):
        return {"state": "invalid"}


def risk(leg, lines, index):
    q = shape.grid(leg["grid"])
    codes = ("home", "draw", "away")
    chances = [round(float(q[mask].sum()), 6) for mask in
               (shape.H > shape.A, shape.H == shape.A, shape.H < shape.A)]
    picked = {tuple(map(int, row[index].split("-"))) for row in lines}
    covered = {"home" if h > a else "away" if a > h else "draw" for h, a in picked}
    return {"uncovered_results": {k: p for k, p in zip(codes, chances) if k not in covered},
            "distinct_scores": len(picked), "confirmed_lineup": leg["lineup"],
            "player_adjusted": leg["player_adjustment"]}


REPEATED = 4                      # of five lines: the same score of one match this often is worth saying


def concentration(legs, lines):
    """What the five lines need together, worked out from any lock or preview and never stored in a lock.

    For each match: how much of its score distribution the lines hold, what they leave out by result, a
    score used on four or five lines, and a team that must score the same number of goals on all of them."""
    out = {"matches": []}
    for i, leg in enumerate(legs):
        q, f = shape.grid(leg["grid"]), leg["fixture"]
        picked = [tuple(map(int, row[i].split("-"))) for row in lines]
        distinct = sorted(set(picked), key=lambda s: (-float(q[s]), s))
        covered = sum(float(q[s]) for s in distinct)
        left = {name: float(q[mask].sum()) - sum(float(q[s]) for s in distinct if mask[s]) for name, mask in
                (("home", shape.H > shape.A), ("draw", shape.H == shape.A), ("away", shape.H < shape.A))}
        fixed = []
        for side, axis in (("home", 0), ("away", 1)):
            goals = {s[axis] for s in picked}
            if len(goals) == 1:
                n, by_goals = goals.pop(), q.sum(axis=1 - axis)
                fixed.append({"team": f[side + "_team"], "goals": n, "chance": round(float(by_goals[n]), 6),
                              "no_goal_chance": round(float(by_goals[0]), 6)})
        out["matches"].append({
            "match": f"{f['home_team']} v {f['away_team']}", "scores": [f"{h}-{a}" for h, a in distinct],
            "covered": round(covered, 6), "left_out": round(1 - covered, 6),
            "left_out_by_result": {k: round(max(p, 0.), 6) for k, p in left.items()},
            "repeated": [{"score": f"{h}-{a}", "lines": picked.count((h, a))} for h, a in distinct if picked.count((h, a)) >= REPEATED],
            "same_goals_on_every_line": fixed})
    a, b = (shape.grid(leg["grid"]) for leg in legs)
    mass = sum(float(a[tuple(map(int, x.split("-")))] * b[tuple(map(int, y.split("-")))]) for x, y in lines)
    return {**out, "any_line": round(mass, 6), "no_line": round(1 - mass, 6)}


def pattern(fixtures, lines):
    """The same warning for a preview that only holds the five likeliest scores of each match, not its grid:
    what the lines hold and repeat. The chance of a team's goal count is not known there and is left out."""
    out = {"matches": []}
    for i, (f, score, chance) in enumerate(zip(fixtures, ("score1", "score2"), ("first_probability", "second_probability"))):
        picked = [row[score] for row in lines]
        known = {row[score]: float(row[chance]) for row in lines}
        goals = [tuple(map(int, s.split("-"))) for s in picked]
        out["matches"].append({
            "match": f"{f['home_team']} v {f['away_team']}", "scores": sorted(known, key=lambda s: (-known[s], s)),
            "covered": round(sum(known.values()), 6), "left_out": round(1 - sum(known.values()), 6), "left_out_by_result": {},
            "repeated": [{"score": s, "lines": picked.count(s)} for s in known if picked.count(s) >= REPEATED],
            "same_goals_on_every_line": [{"team": f[side + "_team"], "goals": goals[0][axis], "chance": None, "no_goal_chance": None}
                                         for side, axis in (("home", 0), ("away", 1)) if len({g[axis] for g in goals}) == 1]})
    mass = sum(float(row["joint_probability"]) for row in lines)
    return {**out, "any_line": round(mass, 6), "no_line": round(1 - mass, 6)}


def promote(ref, reg, *, named=False):
    if not reg:
        return ref
    legs = [blend(x) for x in ref["legs"]]
    joint = slate.five_of(*(slate._leg_top(x["grid"]) for x in legs))
    if not joint:
        return None
    mass, top = joint
    lines = [strings(u, v) for _, u, v, _, _ in top]
    body = {k: v for k, v in ref.items() if k != "record_sha256"}
    return seal({**body, "version": NAMED if named else VERSION, "prediction_engine": "V63",
                 "v63_registration": reg["record_sha256"], "market_share": RULES["market_share"],
                 "v58_reference": ref, "legs": legs, "lines": lines, "coverage": mass,
                 "ranking_score": mass*legs[0]["reliability"]*legs[1]["reliability"],
                 "risk": [risk(x, lines, i) for i, x in enumerate(legs)]})


def _same(saved, rebuilt, top=True):
    """Equal in every field; two decimals may differ by rounding only (one part in 10**12).

    Python 3.12 adds decimals more exactly than 3.11, so the same lock can end in another 17th digit on
    another machine (25 Dec 2026: 0.10674773744766401 and ...403). The seal of the saved record covers
    its exact digits and is checked by the caller, so the rebuilt copy's own seal is not compared."""
    if isinstance(saved, dict) and isinstance(rebuilt, dict):
        return saved.keys() == rebuilt.keys() and all(_same(saved[k], rebuilt[k], False) for k in saved
                                                      if not (top and k == "record_sha256"))
    if isinstance(saved, (list, tuple)) and isinstance(rebuilt, (list, tuple)):
        return len(saved) == len(rebuilt) and all(_same(a, b, False) for a, b in zip(saved, rebuilt))
    if type(saved) is float and type(rebuilt) is float:
        return math.isclose(saved, rebuilt, rel_tol=1e-12, abs_tol=1e-15)
    return type(saved) is type(rebuilt) and saved == rebuilt


def unwrap(rec, folder, day, base_version, *, named=False, least=0.):
    """Rebuild every V63 field before the old validator checks all reference inputs."""
    if rec.get("status") == "skipped":
        return rec
    reg = active(folder, day, V.utc(rec["cutoff"]))
    if not reg:
        if "v58_reference" in rec or rec.get("prediction_engine") == "V63":
            raise ValueError("Premature V63 decision")
        return rec
    ref = rec["v58_reference"]
    if (ref["version"] != base_version or "v58_reference" in ref or "prediction_engine" in ref
            or not slate.intact(ref) or not slate.intact(rec) or rec["coverage"] < least
            or not _same(rec, promote(ref, reg, named=named))):
        raise ValueError("V63 cannot reproduce this lock")
    return ref


MISSES = {"first_score_not_on_the_lines": "match A's score missing", "second_score_not_on_the_lines": "match B's score missing",
          "both_scores_not_on_the_lines": "both scores missing",
          "both_scores_on_the_lines_but_not_together": "both scores picked, never on one line"}
UNLIKELY = .25                    # a home win, draw or away win the model gave less than this


def diagnose(rec, scores):
    """Where the real scores stood in the locked V63 grids. One match cannot prove a wrong probability,
    so ``unexpected`` only names results the model called unlikely; calibration needs many matches."""
    from zz_agent_diagnosis import explain              # the audit's own reading of every daily double
    found = explain([x["grid"] for x in rec["legs"]], rec["lines"], scores)
    goals, chances = [tuple(map(int, s.split("-"))) for s in scores], []
    for leg, (h, a) in zip(rec["legs"], goals):
        q = shape.grid(leg["grid"])
        chances.append(round(float(q[shape.H > shape.A if h > a else shape.H < shape.A if h < a else shape.H == shape.A].sum()), 5))
    return dict(miss=MISSES.get(found["reason"]), score_ranks=found["ranks"], score_chances=found["chances"],
                joint_rank=found["joint_rank"], joint_chance=found["joint_chance"], result_chances=chances,
                unexpected=[p < UNLIKELY for p in chances],
                lineups_confirmed=sum(x["lineup"] for x in rec["legs"]),
                books=[len(x["books"]) for x in rec["legs"]])


def compare(rec, scores):
    """A single matched observation. Only call after both results have been verified."""
    ref = rec["v58_reference"]
    won, old = scores in rec["lines"], scores in ref["lines"]
    missing = [i+1 for i, score in enumerate(scores) if all(r[i] != score for r in rec["lines"])]
    def loss(record):
        values = [shape.grid(x["grid"])[tuple(min(shape.G-1, n) for n in map(int, s.split("-")))]
                  for x, s in zip(record["legs"], scores)]
        return round(-sum(log(max(float(p), 1e-15)) for p in values), 6)
    # Expected versus realised frequency by score, with one observation per leg.
    # Counts are diagnostic only. They never feed this day's model.
    forecast = sum(shape.grid(x["grid"]) for x in rec["legs"])
    cells = {f"{a}-{b}": [float(forecast[a,b]), scores.count(f"{a}-{b}")]
             for a in range(4) for b in range(4)}
    return dict(calibration=cells, day=rec["day"], named=rec["version"] == NAMED, v63_hit=won, v58_hit=old,
                changed=set(map(tuple, rec["lines"])) != set(map(tuple, ref["lines"])),
                v63_expected=rec["coverage"], v58_expected=ref["coverage"],
                v63_log_loss=loss(rec), v58_log_loss=loss(ref),
                reason="hit" if won else "missing score" if missing else "missing combination",
                missing_legs=missing, diagnosis=diagnose(rec, scores), risk=rec["risk"])


def misses(rows):
    """Counts over verified doubles. A lost double can be in more than one of the last three."""
    lost = [r["diagnosis"] for r in rows if not r["v63_hit"]]
    kinds = {name: sum(d["miss"] == name for d in lost) for name in MISSES.values()}
    return {**{k: n for k, n in kinds.items() if n}, "lost": len(lost),
            "joint_rank_6_to_10": sum(5 < d["joint_rank"] <= 10 for d in lost),
            "with_a_result_called_unlikely": sum(any(d["unexpected"]) for d in lost),
            "with_a_lineup_missing": sum(d["lineups_confirmed"] < 2 for d in lost)}


def report(rows, skipped=()):
    from v62_shadow import interval
    n = len(rows)
    cells = {score: {"expected": round(sum(r["calibration"][score][0] for r in rows), 5),
                     "observed": sum(r["calibration"][score][1] for r in rows)}
             for score in (rows[0]["calibration"] if n else {})}
    groups = {}
    for r in rows:
        key = ("named" if r["named"] else "automatic") + "_" + str(sum(x["confirmed_lineup"] for x in r["risk"])) + "_confirmed"
        bucket = groups.setdefault(key, dict(verified=0, v63=0, v58=0))
        bucket["verified"] += 1
        bucket["v63"] += int(r["v63_hit"])
        bucket["v58"] += int(r["v58_hit"])
    paired = [r for r in rows if (r.get("trial") or {}).get("state") == "verified"]
    selector = dict(verified=len(paired), changed=sum(r["trial"]["changed"] for r in paired),
                    alternative_hits=sum(r["trial"]["hit"] for r in paired),
                    official_hits=sum(r["v63_hit"] for r in paired))
    return dict(misses=misses(rows), skipped_days=list(skipped)[-7:][::-1], calibration=cells, by_lineup=groups, settled=n, selector_research=selector,
                paired_hit_difference=interval(rows, lambda r: int(r["v63_hit"])-int(r["v58_hit"])),
                changed=sum(r["changed"] for r in rows),
                gained=sum(r["v63_hit"] and not r["v58_hit"] for r in rows),
                lost=sum(r["v58_hit"] and not r["v63_hit"] for r in rows),
                v63_hits=sum(r["v63_hit"] for r in rows), v58_hits=sum(r["v58_hit"] for r in rows),
                expected={k: sum(r[k+"_expected"] for r in rows) for k in ("v63", "v58")},
                mean_joint_log_loss={k: sum(r[k+"_log_loss"] for r in rows)/n if n else None
                                     for k in ("v63", "v58")},
                evidence="review" if n >= RULES["minimum_settled_doubles"]
                and len({r["day"] for r in rows}) >= RULES["minimum_paired_days"] else "insufficient",
                recent=[{k:v for k,v in r.items() if k!="calibration"} for r in rows[-7:][::-1]])


def preview(root, now, day, keep=None):
    """Run after all locking work. Price the existing two provisional fixtures with full grids.
    This read-only path neither calls a provider nor supplies a candidate to the decision writer.
    ``keep``: a list that receives the blended legs, for V65's preview of the same moment.
    """
    import v56_official as site
    import v61_owner_lock as midnight
    import v62_prices as pricing
    import v62_official as official
    import v47_worldwide as world
    import v52_coverage as coverage
    import v54_prices as fetch
    import v63_inputs as inputs
    from v59_owner_pair import AHEAD
    early = site.outlook(root, now, day, saved=False)
    if not early or not early["as_of"] or V.utc(early["as_of"]) > now:
        return {"day": day, "state": "waiting for a provisional pair"}
    state = {"day": day, "as_of": now.isoformat(), "preview_only": True, "state": "waiting for inputs",
             "fixtures": early["fixtures"], "readiness": []}
    legs = []
    known, plain = V.latest_forecasts(root, now, horizon=AHEAD), None
    for g in early["fixtures"]:
        fid = g["fixture_id"]
        def matches(f):
            return (f and V.utc(f["kickoff_utc"]) == V.utc(g["kickoff_utc"])
                    and all(f[k] == g[k] for k in ("home_team", "away_team")))
        f = known.get(fid)
        if not matches(f):
            if plain is None:
                plain = world.world_forecasts(root, now, set(), horizon=AHEAD)
                for date in coverage._dates(now):
                    for key, row in coverage._as_of(root, date, now).items():
                        plain.setdefault(key, row)
            f = plain.get(fid)
        if matches(f):
            g.update({k: f[k] for k in ("home_team_id", "away_team_id")})
        checked = pricing.for_fixture(root, g, now)
        offered = pricing.consensus(checked)
        refused = {}
        for row in checked["lists"]:
            if row["key"] not in checked["books"]:
                refused[row["state"]] = refused.get(row["state"], 0) + 1
        step = {"id": fid, "match": f"{g['home_team']} v {g['away_team']}", "books": len(checked["books"]),
                "stored": checked["stored"], "refused": refused, "prices": checked["state"], "lineup": None,
                "next_refresh": fetch.next_refresh(root, fid, now, checked["expires"], V.utc(g["kickoff_utc"]) - 60*base.MINUTE).isoformat()}
        state["readiness"].append(step)
        if checked["expires"]:
            step["usable_until"] = checked["expires"].isoformat()
        if matches(f):
            found = base.sources.evidence(root, f, now, league_id=f.get("league_id"))["lineups"]
            step["lineup"] = bool(found.get("found"))
        if not matches(f) or not offered:
            step["reason"] = checked["state"] if not offered else "waiting for current forecast"
            continue
        problem = official.fixture_problem(root, f, now)
        if problem:
            step["reason"] = problem
            continue
        support = {"support": inputs.gather(root, f, now)} if inputs.wanted(day) else {}
        row = V.candidate(root, f, now, market=offered, **support)
        if not row or not row.get("probs"):
            step["reason"] = "waiting for model inputs"
            continue
        if support:                       # the same rule as the lock this previews
            row.update(support)
            step["support"] = inputs.view(support["support"])
        game = midnight.forecast(root, row, now)
        leg, why = base.leg(root, game, now, 0., proof=True)
        if leg:
            why = official.check_leg(leg, game, now)
        if not why and leg:
            legs.append(blend(leg))
            if keep is not None:
                keep.append(legs[-1])
        else:
            step["reason"] = why
    if len(legs) == 2 and base.distinct(*(x["fixture"] for x in legs)):
        joint = slate.five_of(*(slate._leg_top(x["grid"]) for x in legs))
        if joint:
            state.update(state="preview only", prediction_engine="V63", coverage=joint[0],
                         expires=min(x["prices_expire"] for x in legs),
                         lines=[dict(score1=strings(a,b)[0], score2=strings(a,b)[1],
                                     joint_probability=p, first_probability=pa, second_probability=pb)
                                for p,a,b,pa,pb in joint[1]])
            state["risk"] = concentration(legs, [strings(a, b) for _, a, b, _, _ in joint[1]])
    return state
