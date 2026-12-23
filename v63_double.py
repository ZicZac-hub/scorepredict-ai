"""Exact Five Double. One official set, with the unblended same-pair forecast for audit.

V58 supplies the match model including any confirmed player adjustment. The other half
comes from the V62 accepted price consensus at this exact cutoff. No fit on results.
"""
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


def rank(legs, now, least):
    """Hold fixture selection constant. A score-model comparison must not change the pair."""
    best, reason = base.rank(legs, now, shadow=True, least=least)
    if best:
        joint = slate.five_of(*(slate._leg_top(blend(x)["grid"]) for x in best["legs"]))
        if not joint or joint[0] < least:
            return None, "The leading pair did not pass the V63 exact-score and coverage checks"
    return best, reason


def shadow_rank(legs, now, least):
    """Which pair would hybrid ranking choose in this same window? Diagnostic only."""
    rows = sorted(legs, key=lambda x: (x[0], str(x[1]["fixture"]["fixture_id"])))
    candidate, reason = base.rank(rows, now, shadow=True, least=least)
    if not candidate:
        return None, reason
    tops = [slate._leg_top(blend(leg)["grid"]) for _, leg, _ in rows]
    best, score = None, -1.
    for i, j in combinations(range(len(rows)), 2):
        ref, _ = base.rank((rows[i], rows[j]), now, shadow=True, least=least)
        if not ref:
            continue
        joint = slate.five_of(tops[i], tops[j])
        if joint and joint[0] >= least:
            value = joint[0]*rows[i][1]["reliability"]*rows[j][1]["reliability"]
            if value > score:
                best, score = ref, value
    return best, "No pair passed V63 exact-score and coverage checks"


def trial_file(folder, day):
    return folder.parent / "v63_selector" / "decisions" / (day + ".json")


def save_trial(folder, lock, alternative):
    """Store the challenger outside all official readers. Bind it to one immutable lock."""
    V._once(trial_file(folder, lock["day"]), seal(dict(
        version="v63-selector-study-1", research_only=True, day=lock["day"],
        cutoff=lock["cutoff"], issued=lock["issued"], official_sha=lock["record_sha256"],
        alternative=alternative)))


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
            or rec != promote(ref, reg, named=named)):
        raise ValueError("V63 cannot reproduce this lock")
    return ref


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
                missing_legs=missing, risk=rec["risk"])


def report(rows):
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
    return dict(calibration=cells, by_lineup=groups, settled=n, selector_research=selector,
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


def preview(root, now, day):
    """Run after all locking work. Price the existing two provisional fixtures with full grids.
    This read-only path neither calls a provider nor supplies a candidate to the decision writer.
    """
    import v56_official as site
    import v61_owner_lock as midnight
    import v62_prices as pricing
    import v62_official as official
    import v47_worldwide as world
    import v52_coverage as coverage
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
        step = {"id": fid, "books": len(checked["books"]), "prices": checked["state"]}
        state["readiness"].append(step)
        if checked["expires"]:
            step["usable_until"] = checked["expires"].isoformat()
        if not matches(f) or not offered:
            step["reason"] = checked["state"] if not offered else "waiting for current forecast"
            continue
        problem = official.fixture_problem(root, f, now)
        if problem:
            step["reason"] = problem
            continue
        row = V.candidate(root, f, now, market=offered)
        if not row or not row.get("probs"):
            step["reason"] = "waiting for model inputs"
            continue
        game = midnight.forecast(root, row, now)
        leg, why = base.leg(root, game, now, 0., proof=True)
        if leg:
            why = official.check_leg(leg, game, now)
        if not why and leg:
            legs.append(blend(leg))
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
    return state
