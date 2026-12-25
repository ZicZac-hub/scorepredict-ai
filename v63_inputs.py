"""One time and identity rule for every price behind an official V63 five.

What was wrong (audited 26 Dec 2026). The lock accepted a correct-score list only when the bookmaker
updated it at most 360 minutes ago and it was received at most 90 minutes ago. The grid it blends with
also reads three other markets, each through its own reader with a 48-hour window:

* ``v47_pro_five.other_market_consensus``: win/draw/win, over/under 2.5 and 3.5, both teams to score;
* ``v54_goals.at_lock``: every over/under line with the same two markets (the goal-line grid);
* ``v52_xg_totals.totals``: over/under 1.5 and 4.5 (the half-strength goal adjustment).

So prices the lock refuses for the exact score could still move that score through the model half. In
the six V63 matches settled by 26 Dec 2026 every such price was inside the limits. This is a repair of
a gap, not the explanation of a past loss.

The rule. A price list is used only when

* its capture is intact, for this fixture id at this provider and for this kickoff (five minutes'
  tolerance, as for the exact scores). The provider's odds answer names no teams, so the fixture list
  decides which teams and which order belong to the id (``v59_owner_pair.resolve``, ``v62_official``);
* ``provider update <= receipt <= cutoff < kickoff``;
* the provider updated it at most ``PROVIDER_LIMIT`` ago and it was received at most ``RECEIPT_LIMIT``
  ago, the limits of ``v62_prices``, judged on real timestamps and both inclusive;
* it is the bookmaker's newest list for that market. A newer suspended, faulty or withdrawn one ends the
  older one: it never comes back. Two spellings of one bookmaker are one bookmaker.

Each reader keeps its own stricter needs on top (three bookmakers, three different lists, four for the
goal adjustment). When a market is left with too little, the model is the one already defined without
that feature, and the record says so (``FALLBACKS``). Nothing is invented and no limit is relaxed.

Quotes received after the cutoff are invisible: they change nothing in the answer. Everything else that
is left out is counted by reason. A later download does not change the provider's own update time.

Scope: official Sydney days from ``FROM_DAY``, once ``registration`` exists. Earlier records, V58's match
forecasts on the website and every research replay keep the rules they were made under. The switch is the
repository variable ``V63_INPUT_POLICY=off``: later locks then use the earlier rule and say so.
"""
from datetime import timedelta
import json
import math
import os
from pathlib import Path

import v53_market as market
import v62_prices as prices

VERSION = "v63-inputs-1"
OFF = "off"
SWITCH = "V63_INPUT_POLICY"
FILE = "v63_inputs_registration.json"
FROM_DAY = "2026-12-28"
PROVIDER_LIMIT, RECEIPT_LIMIT = prices.PROVIDER_LIMIT, prices.RECEIPT_LIMIT
KICKOFF_TOLERANCE = timedelta(minutes=5)
FULL_CAPTURE_BOOKS = market.FULL_CAPTURE_BOOKS
KINDS = ("1x2", "over_under", "btts")
RULES = {"version": VERSION, "from_day": FROM_DAY, "max_provider_minutes": 360, "max_receipt_minutes": 90,
         "markets": ["correct_score", *KINDS], "list": "newest of each bookmaker and market, older ones never return",
         "fallback": "the model already defined without the missing feature"}
FALLBACKS = {
    "other_markets": "the exact-score prices are not blended with the other markets",
    "goal_lines": "the layer uses its own weights fitted without the goal-line grid",
    "totals": "no totals adjustment; measured expected goals alone, or no goal adjustment at all"}


def _v():
    import v47_pro_five
    return v47_pro_five


# ------------------------------------------------------------------ switch and registration

def enabled(env=None):
    return str((os.environ if env is None else env).get(SWITCH, "")).strip().lower() not in ("off", "false", "0")


def wanted(day, env=None):
    """Should a new lock or match forecast of this Sydney day follow the rule?"""
    return str(day) >= FROM_DAY and enabled(env)


def registration(folder, start=None):
    from zz_agent_tools import read
    v, path = _v(), Path(folder) / FILE
    if start is not None:
        body = {**RULES, "started": start.isoformat()}
        v._once(path, {**body, "record_sha256": v.digest(body)})
    if not path.exists():
        return None
    saved = read(path)
    if (not isinstance(saved, dict) or any(saved.get(k) != x for k, x in RULES.items()) or not saved.get("started")
            or v.digest({k: x for k, x in saved.items() if k != "record_sha256"}) != saved.get("record_sha256")):
        raise ValueError("The input rule's registration failed validation")
    return saved


def stamp(folder, day, now, env=None):
    """What a new lock says about the rule: its version, ``off`` by the switch, or nothing before it exists."""
    if str(day) < FROM_DAY:
        return None
    if enabled(env):
        registration(folder, start=now)
        return VERSION
    return OFF if registration(folder) else None


def in_force(folder, rec):
    """True when a record was made under the rule, False when it was not. A record that is silent although
    the rule was registered, or that names another rule, is refused."""
    named, reg = rec.get("input_policy"), registration(folder)
    started = reg and _v().utc(reg["started"]) <= _v().utc(rec["cutoff"]) and str(rec["day"]) >= FROM_DAY
    if named == VERSION and started:
        return True
    if named == (OFF if started else None):
        return False
    raise ValueError("the record's input rule does not fit its time")


# ------------------------------------------------------------------ judging the stored captures

def _files(root, fixture_id):
    v = _v()
    for path in sorted((Path(root) / v.OUT_NAME / "odds" / str(fixture_id)).glob("*.json")):
        try:
            yield json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            yield None


def _capture(rec, fid, cutoff, kickoff):
    """(receipt, hash, markets) of one stored answer, a reason to refuse it, or None when it is not visible."""
    v = _v()
    if not isinstance(rec, dict):
        return "unreadable"
    try:
        seen = v.utc(rec["observed_at_utc"])
        if seen > cutoff:
            return None
        if cutoff - seen > v.MAX_QUOTE_AGE:
            return None                                # the archive's horizon, not a decision about this price
        body = {k: x for k, x in rec.items() if k != "record_sha256"}
        if v.digest(body) != rec["record_sha256"]:
            return "changed_after_saving"
        rows = rec["correct_score_market_quotes"]       # the same answer's exact scores carry its identity
        if not rows:
            return "no_exact_scores"                   # nothing to check its identity against
        if str(rec["fixture_id"]) != fid or any(str(r["fixture_id"]) != fid for r in rows):
            return "other_fixture"
        if any(r["provider"] != "API-Football" for r in rows):
            return "other_provider"
        if any(v.utc(r["observed_at_utc"]) != seen for r in rows):
            return "unclear_receipt"
        if any(abs(v.utc(r["kickoff_utc"]) - kickoff) > KICKOFF_TOLERANCE for r in rows):
            return "other_kickoff"
        return seen, rec["record_sha256"], rec.get("other_markets") or {}
    except v.BAD:
        return "malformed"


def _number(value):
    try:
        return not isinstance(value, bool) and math.isfinite(float(value)) and float(value) > 1
    except (TypeError, ValueError):
        return False


def _fault(entry, seen, cutoff):
    """(why this list may not be used or None, provider update or None)."""
    if not isinstance(entry, dict):
        return "malformed", None
    if entry.get("suspended"):
        return "suspended", None
    try:
        updated = _v().utc(entry["update_utc"])
    except _v().BAD:
        return "no_provider_time", None
    offered = entry.get("prices")
    if not isinstance(offered, dict) or not offered or not all(_number(x) for x in offered.values()):
        return "invalid_price", updated
    if updated > seen:
        return "updated_after_receipt", updated
    if cutoff - updated > PROVIDER_LIMIT:
        return "provider_update_too_old", updated
    if cutoff - seen > RECEIPT_LIMIT:
        return "receipt_too_old", updated
    return None, updated


def gather(root, fixture, cutoff, *, only=None):
    """Every stored support price of one match judged at ``cutoff``. Reads files, writes nothing.

    ``only``: the capture hashes a record names, to repeat its answer whatever was stored later."""
    v = _v()
    cutoff, kickoff, fid = v.utc(cutoff), v.utc(fixture["kickoff_utc"]), str(fixture["fixture_id"])
    out = {"version": VERSION, "fixture_id": fid, "cutoff": cutoff, "kickoff": kickoff, "captures": [],
           "accepted": [], "refused": [], "rejected": {}, "considered": []}
    if fixture.get("provider", "API-Football") != "API-Football" or not cutoff < kickoff:
        return out

    def refuse(why, book=None, kind=None, updated=None, seen=None):
        out["rejected"][why] = out["rejected"].get(why, 0) + 1
        out["refused"].append({"book": book, "market": kind, "reason": why, "provider_update": updated, "receipt": seen})

    visible = {}
    for rec in _files(root, fid):
        got = _capture(rec, fid, cutoff, kickoff)
        if isinstance(got, str):
            refuse("capture_" + got)
        elif got and (only is None or got[1] in only):
            visible.setdefault(got[1], got)             # the same answer saved twice is one answer
    order = sorted(visible.values(), key=lambda c: (c[0], c[1]), reverse=True)
    out["considered"] = [c[1] for c in order if cutoff - c[0] <= RECEIPT_LIMIT]
    # Newest list of each bookmaker and market. Two different ones at one instant speak for neither.
    newest, names = {}, {}
    for seen, sha, books in order:
        for name, kinds in sorted(books.items()) if isinstance(books, dict) else ():
            key = market.book_key(name)
            if key is None or not isinstance(kinds, dict):
                refuse("unnamed_bookmaker", kind=None, seen=seen)
                continue
            for kind, entry in kinds.items():
                if kind not in KINDS:
                    continue
                at = newest.setdefault((key, kind), {"seen": seen, "rows": []})
                if at["seen"] == seen:
                    at["rows"].append((entry, sha, " ".join(str(name).split())))
        for name in books if isinstance(books, dict) else ():
            names.setdefault(market.book_key(name), " ".join(str(name).split()))
    full = next((c for c in order if len({market.book_key(b) for b in c[2]} - {None}) >= FULL_CAPTURE_BOOKS), None)
    chosen = {}
    for (key, kind), at in sorted(newest.items()):
        rows, seen = at["rows"], at["seen"]
        same = {json.dumps(r[0], sort_keys=True, default=str) for r in rows}
        for _ in rows[1:] if len(same) == 1 else ():
            refuse("duplicate_name_or_answer", names[key], kind, seen=seen)
        if len(same) > 1:
            refuse("contradictory", names[key], kind, seen=seen)
            continue
        if full and seen < full[0]:
            refuse("withdrawn", names[key], kind, seen=seen)
            continue
        entry, sha, _ = rows[0]
        why, updated = _fault(entry, seen, cutoff)
        if why:
            refuse(why, names[key], kind, updated, seen)
            continue
        chosen.setdefault((seen, sha), {}).setdefault(names[key], {})[kind] = {
            "update_utc": updated.isoformat(), "prices": dict(entry["prices"])}
        out["accepted"].append({"book": names[key], "market": kind, "provider_update": updated, "receipt": seen,
                                "expires": min(updated + PROVIDER_LIMIT, seen + RECEIPT_LIMIT), "capture": sha})
    out["captures"] = [(seen, sha, books) for (seen, sha), books in sorted(chosen.items(), key=lambda c: c[0], reverse=True)]
    return out


def quotes(found):
    """The accepted lists in the form ``v47_pro_five.other_market_consensus`` reads."""
    v = _v()
    return [q for seen, _, books in found["captures"] for q in v.other_market_quotes(books, seen.isoformat())]


def digest(found):
    """Fingerprint of exactly the accepted support prices."""
    rows = sorted([book, kind, label, float(price), entry["update_utc"], seen.isoformat(), sha]
                  for seen, sha, books in found["captures"] for book, kinds in books.items()
                  for kind, entry in kinds.items() for label, price in entry["prices"].items())
    return _v().digest({"version": VERSION, "quotes": rows})


def weights(evidence_weights):
    """Sources outside this rule carry no weight on the repaired route. Both are zero in every fit so far:
    Sportmonks' expected goals, and GOAL API's own forecast (GOAL is a line-up fallback only)."""
    return {**evidence_weights, "params": {**evidence_weights["params"], "w_xg": 0.0, "w_goal_api": 0.0}}


# ------------------------------------------------------------------ what a match forecast keeps

def _iso(value):
    return None if value is None else value.isoformat()


def proof(found, model):
    """What was accepted, refused and used for one grid, in plain JSON types."""
    v = _v()
    layer = model["v52_layer"]
    totals = ((model.get("v58") or {}).get("xg_totals") or {}).get("inputs") or {}
    others = v.other_market_consensus(quotes(found), cutoff=found["cutoff"], kickoff=found["kickoff"])
    lines = (layer.get("goal_lines") or {})
    stages = {"other_markets": bool(model["row"].get("other_markets")), "goal_lines": bool(lines.get("used")),
              "totals": bool(totals.get("totals"))}
    expiries = [a["expires"] for a in found["accepted"]]
    return {"version": VERSION, "cutoff": _iso(found["cutoff"]),
            "accepted": [{**a, **{k: _iso(a[k]) for k in ("provider_update", "receipt", "expires")}} for a in found["accepted"]],
            "refused": [{**r, **{k: _iso(r[k]) for k in ("provider_update", "receipt")}} for r in found["refused"]],
            "rejected": dict(sorted(found["rejected"].items())), "considered": found["considered"],
            "first_expiry": _iso(min(expiries, default=None)), "prices_sha256": digest(found),
            "consensus": others, "used": stages,
            "effective_weights": {
                "other_markets": v.MULTI_MARKET_WEIGHT if stages["other_markets"] else 0.0,
                "layer": dict(layer.get("params") or {}),
                "goal_adjustment": .5 if (model.get("v58") or {}).get("adjusted") else 0.0,
                "goal_adjustment_from": [k for k in ("relative_xg", "totals") if totals.get(k)]},
            "fallbacks": {k: FALLBACKS[k] for k, on in stages.items() if not on}}


def forecast(root, forecast_row, cutoff, exact):
    """One match model at ``cutoff`` from accepted prices only. ``exact``: an accepted ``v62_prices`` answer."""
    import v51_full_evidence as F
    import v52_live as live
    v = _v()
    found = gather(root, forecast_row, cutoff)
    row = v.candidate(root, forecast_row, cutoff, market=prices.consensus(exact), support=found)
    if row is None or not row.get("probs"):
        return None
    model = live.leg_model(root, row, cutoff, weights(F.load_weights(root, as_of=cutoff)), support=found)
    return {**model, "support": proof(found, model)}


REPLACED = ("v52_grid", "v52_layer", "v58", "market_grid")


def beside(root, model, cutoff):
    """For a match forecast frozen an hour before kickoff: the same forecast from accepted prices only.
    Kept beside V58's own numbers, which stay the website's; only the official five reads this."""
    v = _v()
    f = model["row"]["forecast"]
    exact = prices.for_fixture(root, f, cutoff)
    if not exact["ok"]:
        return {"version": VERSION, "ready": False, "reason": exact["state"]}
    clean = forecast(root, f, cutoff, exact)
    if clean is None or "v58" not in clean:
        return {"version": VERSION, "ready": False, "reason": "no_model"}
    def rounded(m):
        return [[round(float(x), 6) for x in r] for r in m]
    return {"version": VERSION, "ready": True, "v52_grid": rounded(clean["matrix"]), "market_grid": rounded(clean["market"]),
            "v52_layer": {k: x for k, x in clean["v52_layer"].items() if k != "grid"}, "v58": clean["v58"],
            "support": clean["support"], "core_evidence": clean["core_evidence"],
            "sources_with_weight": clean["used"],
            "largest_change": round(max(abs(float(a) - float(b)) for x, y in zip(clean["matrix"], model["matrix"])
                                        for a, b in zip(x, y)), 8), "exact_prices_sha256": prices.digest(exact),
            "forecast_id": v.digest({"fixture": str(f["fixture_id"]), "cutoff": v.utc(cutoff).isoformat()})}


def repaired(game):
    """The frozen match record as the official five must read it, or why it cannot be read."""
    own = game.get("v63_inputs") or {}
    if own.get("version") != VERSION:
        return None, "the saved match forecast has no check of its other prices"
    if not own.get("ready"):
        return None, "the saved match forecast was made without three recent price lists"
    return {**game, **{k: own[k] for k in REPLACED}, "support": own["support"],
            "evidence": {**game["evidence"], "core_evidence": own["core_evidence"],
                         "sources_with_weight": own["sources_with_weight"]}}, None


# ------------------------------------------------------------------ checking a record

def problem(game, cutoff):
    """Why the stored proof breaks the rule, or None. Reads the record alone."""
    try:
        return _problem(game, cutoff)
    except _v().BAD:
        return "unreadable proof of the other prices"


def _problem(game, cutoff):
    v = _v()
    p = game.get("support")
    if not isinstance(p, dict) or p.get("version") != VERSION or v.utc(p["cutoff"]) != v.utc(cutoff):
        return "no proof of the other prices"
    at = v.utc(cutoff)
    seen = set()
    for a in p["accepted"]:
        updated, receipt, key = v.utc(a["provider_update"]), v.utc(a["receipt"]), (market.book_key(a["book"]), a["market"])
        if (key in seen or key[0] is None or a["market"] not in KINDS or a["capture"] not in p["considered"]
                or not at - PROVIDER_LIMIT <= updated <= receipt <= at or receipt < at - RECEIPT_LIMIT):
            return "another market's price outside the limits"
        seen.add(key)
    books = {kind: sum(m == kind for _, m in seen) for kind in KINDS}
    lines = (game["v52_layer"].get("goal_lines") or {})
    totals = ((game["v58"].get("xg_totals") or {}).get("inputs") or {}).get("totals")
    used = {"other_markets": bool(p["consensus"]) and p["used"]["other_markets"], "goal_lines": bool(lines.get("used")),
            "totals": bool(totals)}
    if used != p["used"] or set(p["fallbacks"]) != {k for k, on in used.items() if not on}:
        return "the record disagrees about which prices were used"
    if ((used["other_markets"] or used["goal_lines"]) and min(books["1x2"], books["over_under"]) < prices.MIN_BOOKS
            or used["totals"] and not 4 <= totals["books"] <= books["over_under"]):
        return "a market was used with too few accepted bookmakers"
    if used["totals"] and not set(totals["capture_sha256"]) <= {a["capture"] for a in p["accepted"]}:
        return "the goal adjustment used another price list"
    if used["goal_lines"] and lines["observed_at_utc"] not in {a["receipt"] for a in p["accepted"]}:
        return "the goal lines used another price list"
    return None


def archive_problem(root, game, cutoff):
    """Why the recorded prices do not follow from the price archive, or None. For the writer and the audit."""
    try:
        return _archive_problem(root, game, cutoff)
    except _v().BAD:
        return "the price archive could not be compared"


def _archive_problem(root, game, cutoff):
    import v52_xg_totals as XT
    import v54_goals
    v, p, f = _v(), game["support"], game["fixture"]
    found = gather(root, f, cutoff, only=set(p["considered"]))
    if digest(found) != p["prices_sha256"]:
        return "the other markets' prices differ from the price archive"
    if not _close(v.other_market_consensus(quotes(found), cutoff=cutoff, kickoff=f["kickoff_utc"]), p["consensus"]):
        return "the other markets' consensus does not follow from its prices"
    if p["used"]["goal_lines"]:
        again = v54_goals.at_lock(root, f["fixture_id"], cutoff=cutoff, kickoff=f["kickoff_utc"], support=found)
        saved = game["v52_layer"]["goal_lines"]
        if not again or any(abs(again[k] - saved[k]) > 2e-4 for k in ("home_goals", "away_goals", "dependence")):
            return "the goal lines do not follow from their prices"
    if p["used"]["totals"]:
        again, saved = XT.totals(root, f, cutoff, support=found), game["v58"]["xg_totals"]["inputs"]["totals"]
        if not again or any(abs(again[k] - saved[k]) > 1e-12 for k in ("under_1_5", "under_4_5")):
            return "the goal adjustment does not follow from its prices"
    return None


def _close(a, b):
    """Equal up to rounding: Python versions add decimals differently in the last digit."""
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_close(a[k], b[k]) for k in a)
    return a is b or None not in (a, b) and math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)


def view(found):
    """One line for agents and the page: how many support lists were accepted, and why others were not."""
    return {"accepted": len(found["accepted"]), "rejected": dict(sorted(found["rejected"].items())),
            "books": {kind: len({a["book"] for a in found["accepted"] if a["market"] == kind}) for kind in KINDS}}
