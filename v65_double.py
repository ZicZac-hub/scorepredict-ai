"""V65 Exact Five Double: the official engine for Sydney days from 29 December 2026.

Owner, 28 December 2026: make V65 the official engine at once after a tested release. That is the owner's
decision about which engine runs. It is not a claim that V65 is more accurate than V63: see
``research/v65/REPORT.md``. Performance is under evaluation.

What V65 changes: the score grid of each match. V63 makes its lock exactly as before (eligibility, prices,
history, timing, the owner's pair, V58's ranking of pairs, one decision a day). Then each match's V63 grid is
combined with V64's grid of the same match at the same cutoff (``v65_adapters``), with the frozen weights of
``data/v65/weights.json``. From 30 December the fifth line can cover a different result (published_five).

What it keeps: V63's complete, sealed answer inside every record, and V64's grids beside it. So all three
engines can be compared on the same matches and the same cutoff, and V65 can be worked out again from its own
record. Without a V64 answer the match keeps V63's grid. That is the validated baseline, and the record says
``degraded`` and why. V63's own checks still decide whether there is a pick at all.

Only ``zz-pairs`` writes decisions, through the same writer and the same write-once files as before. The switch
is ``data/v65/switch.json``. The repository variable ``V65_ENGINE=off`` gives the next undecided day back to V63.
"""
from itertools import combinations
import json
import os
from pathlib import Path

import v56_double as base
import v63_double as v63
import v65_adapters as adapters
import v65_model as X
from v56_double import V, read, seal, slate

FILE, VERSION, NAMED, UNOFFICIAL, FIRST = "v65_registration.json", "v65-double-1", "v65-owner-1", "v65-unofficial-1", "2026-12-29"
WEIGHTS = "v65-weights-1"
RULES = {"version": VERSION, "named_version": NAMED, "from_day": FIRST,
         "grid": "V63's and V64's complete grids of the same match and cutoff, combined with frozen weights",
         "baseline": "V63's grid, shown as degraded, when V64 has no answer",
         "eligibility": "V63's own: prices, history, agreement, kickoff window, owner's pair, one decision a day",
         "selector": "V58's ranking among pairs that reach the coverage floor on V58, V63 and V65",
         "owner_directed_release": "2026-12-28", "superiority_proven": False}
COMBINED, DEGRADED = "combined", "degraded"
FIFTH_FROM = "2026-12-30"                  # Sydney match day. Earlier decisions reproduce the original five.
FIFTH_RULE = "v65.1-fifth-1"
FIFTH_RATIO, FIFTH_FLOOR = .95, .05


def coverage_approved(day, fixtures, version):
    """Owner-authorised Sydney day and named official pair, with home and away identity."""
    if str(day) != "2026-12-31" or version != NAMED:
        return False
    keys = ("fixture_id", "home_team_id", "away_team_id")
    return sorted(tuple(str(f.get(k)) for k in keys) for f in fixtures) == [
        ("1557541", "36", "42"), ("1611461", "904", "911")]


# ------------------------------------------------------------------ switch, weights, registration

def switch(root):
    """"official" or "off", from the committed file. Anything unclear is off, and V63 goes on."""
    try:
        saved = json.loads((Path(root) / "v65" / "switch.json").read_text(encoding="utf-8"))
        return "official" if saved["mode"] == "official" and saved["approved_by_owner"] else "off"
    except (OSError, ValueError, KeyError, TypeError):
        return "off"


def enabled(root, env=None):
    env = os.environ if env is None else env
    return str(env.get("V65_ENGINE", "")).strip().lower() not in ("off", "false", "0") and switch(root) == "official"


def weights(root, sha=None):
    """The reviewed weights, or those a record names. Damaged, foreign or incomplete ones are refused."""
    folder = Path(root) / "v65"
    rec = read(folder / "weights.json")
    if sha is not None and (rec or {}).get("record_sha256") != sha:
        rec = read(folder / "weights" / (str(sha)[:16] + ".json"))
    if not slate.intact(rec) or rec.get("version") != WEIGHTS or rec.get("mode") not in ("combined", "baseline") or (sha is not None and rec["record_sha256"] != sha):
        raise ValueError("V65's weights are missing or damaged")
    X.checked(rec["form"], rec["weights"])
    return rec


def registration(folder, start=None):
    """The moment V65 became the official engine, written once by the live worker."""
    path = Path(folder) / FILE
    if start is not None:
        V._once(path, seal({**RULES, "started": start.isoformat()}))
    if not path.exists():
        return None
    rec = read(path)
    if not (isinstance(rec, dict) and slate.intact(rec) and all(rec.get(k) == v for k, v in RULES.items()) and rec.get("started")):
        raise ValueError("Invalid V65 registration")
    return rec


def start(root, folder, now, env=None):
    """Called by the live worker before it decides anything. Registers V65 once, and only with a usable release."""
    if not enabled(root, env):
        return None
    try:
        weights(root)
        return registration(folder, start=now)
    except base.BAD + (OSError,):
        return None


def active(root, folder, day, at, env=None):
    """The registration when V65 decides ``day`` at ``at``, else None: V63 then decides as it did before.

    The weights are read here, so a damaged file hands the undecided day to V63 and never half-way."""
    if str(day) < FIRST or not enabled(root, env):
        return None
    try:
        weights(root)
        reg = registration(folder)
    except base.BAD + (OSError,):
        return None
    return reg if reg and V.utc(reg["started"]) <= at else None


# ------------------------------------------------------------------ one match, one pair

def combined(leg, answer, why, w):
    """(the leg with V65's grid, what the record keeps about this match)."""
    use = answer is not None and w["mode"] == "combined"
    q = X.combine(leg["grid"], answer["grid"], w["form"], w["weights"]) if use else X.grid(leg["grid"])
    grid = q.round(12).tolist()
    note = {"state": COMBINED if use else DEGRADED, "why": None if use else why or "no combination has passed its test",
            "moved_from_v63": round(X.moved(leg["grid"], grid), 6), "shared_evidence": adapters.overlap(leg, answer), "v64": answer}
    return {**leg, "grid": grid}, note


def five(legs):
    joint = slate.five_of(*(slate._leg_top(x["grid"]) for x in legs))
    return joint and (joint[0], [base.strings(u, v) for _, u, v, _, _ in joint[1]])


def _result(cell):
    h, a = cell
    return (h > a) - (h < a)


def published_five(legs, day):
    """Apply only the V65.1 fifth-line rule after choosing the fixtures. No shadow state is read.

    For each leg that needs one result on every line, the best alternative is the highest
    probability score outside that result times the other leg's best exact score. This
    searches beyond the original shortlist and preserves score order on ties.
    """
    original = five(legs)
    if not original:
        return None
    mass, lines = original
    if str(day) < FIFTH_FROM:
        return mass, lines, {}
    note = {"rule": FIFTH_RULE, "original": lines[4], "original_coverage": mass, "changed": False}
    grids = [X.grid(x["grid"]) for x in legs]
    top = [X.cell(s) for s in lines[0]]
    options = []
    for i, q in enumerate(grids):
        outcomes = {_result(X.cell(line[i])) for line in lines}
        if len(outcomes) != 1:
            continue
        cells = ((h, a) for h in range(X.G - 1) for a in range(X.G - 1) if _result((h, a)) not in outcomes)
        pair = top.copy()
        pair[i] = max(cells, key=lambda cell: q[cell])
        a, b = pair
        options.append((-float(grids[0][a]*grids[1][b]), a, b))
    if options:
        neg, a, b = min(options)
        qa, qb = grids
        old = float(qa[X.cell(lines[4][0])]*qb[X.cell(lines[4][1])])
        tail = max(qa[~X.EXACT].max()*qb.max(), qb[~X.EXACT].max()*qa.max())
        revised = sum(float(qa[X.cell(x)]*qb[X.cell(y)]) for x, y in lines[:4]) - neg
        if -neg >= FIFTH_RATIO*old and -neg > tail and revised >= FIFTH_FLOOR:
            lines = lines[:4] + [[X.text(a), X.text(b)]]
            mass = revised
            note.update(changed=True, selected_rank=X.joint_rank(qa, qb, a, b)[0])
    return mass, lines, {"fifth_line": note}


def _selected_five(made, day, version, parts):
    """The preview and the lock use the same unrounded inputs. No trial file is read."""
    import v65_coverage as coverage
    legs = [leg for leg, _ in made]
    picked = published_five(legs, day)
    if not picked or not coverage_approved(day, [leg["fixture"] for leg in legs], version):
        return picked
    _, lines, policy = picked
    note = policy["fifth_line"]
    note["coverage_rule"] = coverage.VERSION
    if note["changed"] or any(info["state"] != COMBINED for _, info in made):
        return picked
    grids = [leg["grid"] for leg in legs]
    choice = coverage.compare(grids, lines, parts)
    if choice is None:
        return picked
    issued = lines[:4] + [choice["line"]]
    a, b = map(X.grid, grids)
    mass = sum(float(a[X.cell(x)] * b[X.cell(y)]) for x, y in issued)
    rank, _ = X.joint_rank(a, b, *map(X.cell, issued[4]))
    note.update(changed=True, selected_rank=rank, coverage_swap=choice)
    return mass, issued, policy


def promote(ref, reg, w, answers, *, version=VERSION):
    """V63's sealed lock turned into V65's, or None when a "10 or more" cell could outrank a line.

    ``answers``: for each of the two matches (V64's adapter answer or None, why not)."""
    made = [combined(leg, a, why, w) for leg, (a, why) in zip(ref["legs"], answers)]
    legs = [m[0] for m in made]
    got = _selected_five(made, ref["day"], version, _parts(ref["legs"], answers))
    if not got:
        return None
    mass, lines, policy = got
    body = {k: v for k, v in ref.items() if k not in ("record_sha256", "v58_reference", "v63_registration", "market_share")}
    states = {m[1]["state"] for m in made}
    if "chances" in ref:                       # an unofficial pick keeps each line's own chance
        qa, qb = (X.grid(x["grid"]) for x in legs)
        body["chances"] = [round(float(qa[X.cell(a)]*qb[X.cell(b)]), 6) for a, b in lines]
    return seal({**body, "version": version, "prediction_engine": "V65", "v65_registration": reg["record_sha256"],
                 "v63_reference": ref, "legs": legs, "lines": lines, "coverage": mass,
                 "ranking_score": mass*legs[0]["reliability"]*legs[1]["reliability"], "risk": [v63.risk(x, lines, i) for i, x in enumerate(legs)],
                 "v65": {**policy, "state": COMBINED if states == {COMBINED} else DEGRADED, "form": w["form"], "weights": dict(w["weights"]), "weights_sha256": w["record_sha256"],
                         "adapters": adapters.VERSION, "matches": [m[1] for m in made], "assumption": "the two matches are independent"}})


def is_v65(rec):
    return isinstance(rec, dict) and (rec.get("prediction_engine") == "V65" or "v63_reference" in rec or rec.get("version") in (VERSION, NAMED, UNOFFICIAL))


def unwrap(rec, folder, day, *, version=None, least=0.):
    """V63's lock inside a V65 record, after every V65 field was worked out again from the record's own parts.

    A record without any V65 mark is returned as it is: a V63 lock made before the switch, during a rollback or
    by a run that was still working stays the day's decision."""
    if not is_v65(rec):
        return rec
    import v59_owner_pair as owner
    reg = registration(folder)                 # ``folder``: the official decisions' own folder, two below the data
    ref, own = rec["v63_reference"], rec["v65"]
    w = weights(Path(folder).parent.parent, own["weights_sha256"])
    version = version or (NAMED if owner.early(day) else VERSION)
    if not (reg and str(day) >= FIRST and V.utc(reg["started"]) <= V.utc(rec["cutoff"]) and slate.intact(rec) and slate.intact(ref)
            and (ref.get("prediction_engine") == "V63" or version == UNOFFICIAL) and "v63_reference" not in ref and rec["version"] == version
            and rec["coverage"] >= least):
        raise ValueError("Not a V65 decision of this day")
    answers = [(m["v64"], m["why"]) for m in own["matches"]]
    for leg, (a, _) in zip(ref["legs"], answers):
        if a is None:
            continue
        times = (a["prices"]["newest_update"], a["prices"]["newest_receipt"])
        if not (adapters.same_match(a["fixture"], leg["fixture"]) and V.utc(a["cutoff"]) == V.utc(rec["cutoff"])
                and all(t is None or V.utc(t) <= V.utc(rec["cutoff"]) for t in times)):
            raise ValueError("V64's part belongs to another match or moment")
    again = promote(ref, reg, w, answers, version=version)
    if again is None or not v63._same(rec, again):
        raise ValueError("V65 cannot reproduce this lock")
    return ref


def v63_of(rec):
    """V63's own answer inside any official record, for the readers that follow V63. Other records unchanged."""
    return rec["v63_reference"] if is_v65(rec) else rec


# ------------------------------------------------------------------ which pair

def _with_league(leg, leagues):
    f = leg["fixture"]
    return {**f, "league_id": f.get("league_id") or leagues.get(str(f["fixture_id"]))}


def league_ids(root, day, legs, games=None):
    """League ids for V64's team strengths: the leg's sealed fixture does not hold them."""
    out = {str(g["fixture"]["fixture_id"]): g["fixture"].get("league_id") for g in games or ()}
    for leg in legs:
        fid = str(leg["fixture"]["fixture_id"])
        if out.get(fid) is None:
            rec = read(Path(root) / V.OUT_NAME / "v52_game_sets" / str(day) / (fid + ".json")) or {}
            out[fid] = (rec.get("fixture") or {}).get("league_id")
    return out


def answers_for(second, legs, leagues):
    return [second.grid(_with_league(leg, leagues)) for leg in legs]


def rank(root, day, legs, now, least, second, w):
    """(V58's best pair that reaches the floor on V58, V63 and V65, its V64 answers, why there is none).

    The order is V58's, as in V63. Usually its first pair passes and nothing else is looked at."""
    best, reason = v63.rank(legs, now, least)
    if not best:
        return None, None, reason

    def passes(ref):
        blended = [v63.blend(x) for x in ref["legs"]]
        got = answers_for(second, blended, league_ids(root, day, blended))
        made = five([combined(leg, a, why, w)[0] for leg, (a, why) in zip(blended, got)])
        return got if made and made[0] >= least else None
    got = passes(best)
    if got:
        return best, got, reason
    rows = sorted(legs, key=lambda x: (x[0], str(x[1]["fixture"]["fixture_id"])))
    found = []
    for i, j in combinations(range(len(rows)), 2):
        ref, _ = base.rank((rows[i], rows[j]), now, shadow=True, least=least)
        joint = slate.five_of(*(slate._leg_top(v63.blend(x)["grid"]) for x in ref["legs"])) if ref else None
        if joint and joint[0] >= least:
            found.append(ref)
    for ref in sorted(found, key=lambda r: -r["ranking_score"]):
        got = passes(ref)
        if got:
            return ref, got, reason
    return None, None, "No pair reached the coverage floor on the combined grid"


def alternative(root, day, legs, now, least, second, w, most=12):
    """Research: the pair V65's own coverage would choose in the same window. Never official.

    Only the ``most`` best pairs by V63 are given to V64, which keeps the time bounded."""
    rows = sorted(legs, key=lambda x: (x[0], str(x[1]["fixture"]["fixture_id"])))
    found = []
    for i, j in combinations(range(len(rows)), 2):
        ref, _ = base.rank((rows[i], rows[j]), now, shadow=True, least=least)
        if ref:
            blended = [v63.blend(x) for x in ref["legs"]]
            got = five(blended)
            if got and got[0] >= least:
                found.append((got[0]*blended[0]["reliability"]*blended[1]["reliability"], ref, blended))
    best, high = None, -1.
    for _, ref, blended in sorted(found, key=lambda x: -x[0])[:most]:
        got = answers_for(second, blended, league_ids(root, day, blended))
        made = [combined(leg, a, why, w) for leg, (a, why) in zip(blended, got)]
        lines = five([m[0] for m in made])
        if not lines or lines[0] < least:
            continue
        value = lines[0]*blended[0]["reliability"]*blended[1]["reliability"]
        if value > high:
            best, high = {"fixtures": [x["fixture"] for x in blended], "grids": [m[0]["grid"] for m in made], "states": [m[1]["state"] for m in made],
                          "lines": lines[1], "coverage": lines[0], "ranking_score": value}, value
    return best and {**best, "pairs_compared": min(len(found), most), "pairs_eligible": len(found)}


# ------------------------------------------------------------------ preview

PREVIEW = "v65_preview.json"
PREVIEW_AGE = 240                         # seconds a preview stays good enough while V63's own has not changed


def preview(root, folder, now, day, view, legs):
    """V65's provisional lines for the pair V63 previews at the same moment. Never a pick and never graded.

    ``view``: V63's preview. ``legs``: its two blended legs with their fixtures, or fewer when one is waiting."""
    state = {k: view.get(k) for k in ("day", "fixtures", "readiness") if k in view}
    state.update(as_of=now.isoformat(), preview_only=True, eligible_for_grading=False, state=view.get("state"), prediction_engine=None)
    if view.get("prediction_engine") != "V63" or len(legs) != 2:
        return state
    w, second = weights(root), adapters.Second(root, now)
    leagues = {str(f["fixture_id"]): f.get("league_id") for f in view["fixtures"]}
    got = answers_for(second, legs, leagues)
    made = [combined(leg, a, why, w) for leg, (a, why) in zip(legs, got)]
    lines = _selected_five(made, day, NAMED, _parts(legs, got))
    if not lines:
        return {**state, "state": "a folded score could outrank a line"}
    qa, qb = (X.grid(m[0]["grid"]) for m in made)
    rows = []
    for a, b in lines[1]:
        pa, pb = float(qa[X.cell(a)]), float(qb[X.cell(b)])
        rows.append({"score1": a, "score2": b, "first_probability": pa, "second_probability": pb, "joint_probability": pa*pb})
    import zz_agent_critic as critic
    return {**state, "state": "preview only", "prediction_engine": "V65", "coverage": lines[0], "lines": rows, "expires": view["expires"],
            "combination": {**lines[2], "state": COMBINED if all(m[1]["state"] == COMBINED for m in made) else DEGRADED, "weights": dict(w["weights"]), "form": w["form"],
                            "matches": [{k: m[1][k] for k in ("state", "why", "moved_from_v63", "shared_evidence")} for m in made]},
            "grids": [m[0]["grid"] for m in made], "parts": _preview_parts(legs, got), "v63_lines": [[x["score1"], x["score2"]] for x in view["lines"]], "v63_coverage": view["coverage"],
            "v64_lines": _lines_of(got), "risk": v63.concentration([m[0] for m in made], lines[1]),
            "critic": critic.review([m[0]["fixture"] for m in made], [m[0]["grid"] for m in made], lines[1], parts=_parts(legs, got))}


def _lines_of(answers):
    if any(a is None for a, _ in answers):
        return None
    got = X.lines(*(a["grid"] for a, _ in answers))
    return got and [[X.text(x), X.text(y)] for _, x, y in got]


def _parts(legs, answers):
    return [{"V63": leg["grid"], **({"V64": a["grid"]} if a else {}), **({"exact-score prices": leg["market_grid"]} if leg.get("market_grid") else {})}
            for leg, (a, _) in zip(legs, answers)]


def parts_of(rec):
    """The grids behind each match of a V65 record, by source, for the critic, the audit and the page."""
    return _parts(rec["v63_reference"]["legs"], [(m["v64"], m["why"]) for m in rec["v65"]["matches"]])


def _preview_parts(legs, answers):
    return [{k: [[round(float(x), 8) for x in row] for row in q] for k, q in p.items()} for p in _parts(legs, answers)]


def preview_open(view, now):
    import v65_coverage
    return (len(view["fixtures"]) == 2
            and (not coverage_approved(view["day"], view["fixtures"], NAMED)
                 or view["combination"]["fifth_line"].get("coverage_rule") == v65_coverage.VERSION)
            and V.utc(view["as_of"]) <= now < V.utc(view["expires"])
            and all(now < V.utc(f["kickoff_utc"]) for f in view["fixtures"]))


def fresh_enough(saved, view, now, legs=None):
    """May the last V65 preview stay? Yes while it is young, unexpired and V63 still shows the same thing."""
    import zz_agent_critic as critic
    try:
        # A new price receipt, lineup or kickoff can matter even when V63's top
        # five happen to be unchanged. Do not carry its old warning forward.
        fields = ("fixture_id", "kickoff_utc", "home_team_id", "away_team_id", "home_team", "away_team")
        def identity(row):
            return tuple(row.get(k) for k in fields)
        def evidence(row):
            return {k: row.get(k) for k in ("id", "books", "prices", "lineup", "usable_until", "refused")}
        def same_inputs():
            return legs is None or (len(legs) == 2 and _preview_parts(legs, [(None, None)] * 2)
                                    == [{k: v for k, v in p.items() if k != "V64"} for p in saved["parts"]])
        return (slate.intact(saved) and saved["prediction_engine"] == "V65" and saved["day"] == view["day"] and view.get("prediction_engine") == "V63"
                and (str(view["day"]) < FIFTH_FROM or saved["combination"]["fifth_line"]["rule"] == FIFTH_RULE)
                and saved["critic"]["version"] == critic.VERSION
                and preview_open(saved, now) and (now - V.utc(saved["as_of"])).total_seconds() < PREVIEW_AGE
                and V.utc(saved["expires"]) == V.utc(view["expires"]) and same_inputs()
                and list(map(evidence, saved["readiness"])) == list(map(evidence, view["readiness"]))
                and list(map(identity, saved["fixtures"])) == list(map(identity, view["fixtures"]))
                and saved["v63_lines"] == [[x["score1"], x["score2"]] for x in view["lines"]] and abs(saved["v63_coverage"] - view["coverage"]) < 1e-6)
    except (KeyError, TypeError, ValueError, AttributeError):
        return False
