"""V65, V66 and V67 for every match of a day, each by its own code, at one common cutoff.

    A  V65  its own chain: V58's match model, the accepted exact-score prices (together V63), V64, and the reviewed 65/35 mixture
    B  V66  football results alone. This module gives it no price and it opens none
    C  V67  its football calculation, its bookmaker calculation and the owner's 10/90 mixture

* **Every match.** The day's raw fixture list is the start. V65's own shortlist of 14 is not used, and V65 is also asked about
  matches that its own fixture list does not hold. So a number here can differ from V65's official record. The record says both.
* **One moment.** All three are asked about the same cutoff. A price that is too old at it is refused, however good it was.
* **Sealed first.** ``seal_all`` writes each engine's answers into its own file before anything is combined. No function here
  takes another engine's answer, and none opens ``data/v68``.
* An engine that breaks off or has no answer is written down with the reason. It never counts as agreement.
"""
from collections import Counter
from functools import cached_property

import numpy as np

import v66_data as raw
import v66_model as R
import v67_config as C67
import v67_football as F
import v67_math as X
import v67_players as P
import v67_select as S
import v68_config as C

ROUND = 8
SECONDS = 900.                               # how long V64 may work inside V65, for all matches of one cutoff together


def plain(q):
    return [[round(float(x), ROUND) for x in row] for row in np.asarray(q)]


class Moment:
    """What all three may read at one cutoff. ``root``: a ``v68_view`` or a plain data folder. ``until``: when it will be written."""

    def __init__(self, root, cutoff, until=None):
        self.root, self.cutoff = root, C.utc(cutoff)
        self.until = max(self.cutoff, C.utc(until or self.cutoff)) + C.PRICE_LEAD
        self.s67 = C67.settings(root)

    @cached_property
    def squads(self):
        return P.Squads(self.root, self.cutoff)

    @cached_property
    def football(self):
        return F.Football(self.root, self.cutoff, self.s67["football"], self.squads)

    @cached_property
    def results(self):
        return raw.known(raw.history(self.root, self.cutoff)[0], self.cutoff.timestamp())

    @cached_property
    def fit(self):
        return R.Fit(self.results, self.cutoff.timestamp())

    def matches(self, day):
        """(the day's matches that could be a line, {reason: count} of the rest, the age of the newest list)."""
        found, about = S.day_list(self.root, self.cutoff, day)
        keep, refused = [], Counter()
        for f in found:
            why = ("not scheduled: " + str(f["status"]) if f["status"] != "NS" else "started" if f["ko"] <= self.cutoff.timestamp()
                   else "the fixture list is too old" if self.cutoff.timestamp() - f["seen"] > C.FEED_AGE.total_seconds() else None if S.senior(f) else "cup, friendly, youth, reserve or women's match")
            if why:
                refused[why] += 1
            else:
                keep.append(f)
        return keep, dict(sorted(refused.items())), about["newest"]


# ------------------------------------------------------------------ A: V65

def _row65(f, listed, cutoff):
    """The match as V65's collector lists it. One it does not list gets the same plain row, from the raw fixture list."""
    got = listed.get(str(f["id"]))
    return got or {**S.wide(f), "provider": "API-Football", "model_key": "market_only", "forecast_id": None, "input_digest": None, "captured_at_utc": cutoff.isoformat(),
                   "competition": " · ".join(x for x in (f.get("country"), f["league"]) if x), "season": f.get("season")}


def v65(m, day, matches):
    import v47_pro_five as V
    import v56_double as base
    import v61_owner_lock as midnight
    import v62_official as official
    import v62_prices as prices
    import v63_double as v63
    import v63_inputs as inputs
    import v65_adapters as adapters
    import v65_double as v65
    import v65_early as early
    weights, second, listed = v65.weights(m.root), adapters.Second(m.root, m.cutoff, seconds=SECONDS), early.fixtures(m.root, m.cutoff, day)

    def one(f):
        row = _row65(f, listed, m.cutoff)
        ev = prices.for_fixture(m.root, row, m.cutoff)
        market = prices.consensus(ev) if ev["ok"] else None
        if not market:
            return None, "prices: " + ev["state"].lower().replace("_", " ")
        if C.utc(ev["expires"]) < m.until:
            return None, "prices: expire before the forecast is written"
        support = {"support": inputs.gather(m.root, row, m.cutoff)}
        got = V.candidate(m.root, row, m.cutoff, market=market, **support)
        if not got or not got.get("probs"):
            return None, "no forecast could be made"
        got.update(support)
        game = midnight.forecast(m.root, got, m.cutoff)
        leg, why = base.leg(m.root, game, m.cutoff, 0., proof=True)
        why = why or official.check_leg(leg, game, m.cutoff) or inputs.problem(game, m.cutoff)
        if why:
            return None, str(why)
        leg = v63.blend(leg)
        answer, no = second.grid({**leg["fixture"], "league_id": f["l"]}, cutoff=m.cutoff)
        whole, note = v65.combined(leg, answer, no, weights)
        return {"grid": plain(whole["grid"]), "state": note["state"], "why_degraded": note["why"], "reliability": round(float(leg["reliability"]), 6), "parts": {"V63": plain(leg["grid"]), "V64": None if answer is None else plain(answer["grid"]), "exact-score prices": plain(leg["market_grid"])},
                "bookmakers": sorted(str(b["bookmaker"]) for b in leg["books"]), "in_its_own_list": str(f["id"]) in listed, "injury_list": bool(leg["injury_feed"]), "lineup": bool(leg["lineup"]), "expires": C.utc(ev["expires"]).isoformat()}, None
    return _each(matches, one), {"weights": weights["record_sha256"], "form": weights["form"], "shares": dict(weights["weights"])}


# ------------------------------------------------------------------ B: V66

ARMS = {"A": "independent Poisson", "B": "Poisson with the Dixon-Coles correction", "BP": "bivariate Poisson", "C": "negative binomial from each team's uncertainty", "D": "negative binomial from the overall spread", "F": "exact half-time state mixture"}


def v66(m, day, matches):
    def one(f):
        if not all(f[t] in m.fit.hist for t in ("h", "a")):
            return None, "missing team history"
        got = R.describe(m.fit.matrix(f))
        return {"grid": plain(got["grid"]), "rates": [round(r["mu"], 6) for r in m.fit.rates(f)], "matches_known": [len(m.fit.hist[f[t]]) for t in ("h", "a")], "bookmakers": []}, None
    return _each(matches, one), {"results": len(m.results)}


def families(m, f):
    """{name of the score model: grid} of one match from the same two goal rates: the mathematical alternatives, for research."""
    out = {}
    for arm, name in ARMS.items():
        try:
            out[name] = plain(R.fold(m.fit.matrix(f, arm)))
        except C.BAD:
            continue
    return out


# ------------------------------------------------------------------ C: V67

def v67(m, day, matches):
    def one(f):
        row, why = S.both(m.root, f, m.football, m.s67, at=m.cutoff, until=m.until)
        if why:
            return None, why
        market, news = row["market"], S.known_team_news(m.root, row, m.cutoff)
        return {"grid": plain(row["_grid"]), "reliability": round(S.reliability(market["age_minutes"], row["gap"], *news), 6), "gap": row["gap"], "parts": {"football": plain(row["_football"]["grid"]), "bookmakers": plain(market["grid"])},
                "rates": {"football": [round(x, 6) for x in row["_football"]["rates"]], "bookmakers": [round(x, 6) for x in market["rates"]]}, "range_80": [[round(x, 4) for x in r] for r in row["_football"]["range_80"]], "matches_known": row["_football"]["matches_known"],
                "quoted": market["quoted"], "bookmakers": market["bookmakers"], "price_age_minutes": market["age_minutes"], "ages": market["ages"], "expires": market["first_expiry"], "newest_receipt": market["newest_receipt"], "newest_update": market["newest_update"],
                "absences_known": news[0], "lineup": news[1]}, None
    return _each(matches, one), {"settings": {k: v["sha256"] for k, v in m.s67.items()}, "weight": m.s67["weights"]["bookmaker"], "training": {"results": m.football.n, "sha256": m.football.training}}


def _each(matches, one):
    """({id: answer}, {id: reason}). One unreadable match never costs the others."""
    answers, refused = {}, {}
    for f in matches:
        try:
            got, why = one(f)
            if got is not None:
                X.grid(got["grid"])
        except Exception as exc:  # noqa: BLE001  written down with its name
            got, why = None, f"could not be worked out: {type(exc).__name__}: {exc}"[:120]
        if got is None:
            refused[str(f["id"])] = why
        else:
            answers[str(f["id"])] = got
    return answers, refused


RUN = {"V65": v65, "V66": v66, "V67": v67}


def ask(name, m, day, matches, clock):
    """One engine's sealed answers. A fault of the whole engine is an answer without matches and with its reason."""
    body = {"engine": name, "day": str(day), "cutoff": m.cutoff.isoformat(), "asked": [str(f["id"]) for f in matches], "saw_other_engines": False}
    try:
        (answers, refused), about = RUN[name](m, day, matches)
        body.update(state="answered" if answers else "no answer", answers=answers, refused=refused, about=about)
    except Exception as exc:  # noqa: BLE001  one engine must not cost the others
        body.update(state="failed", error=f"{type(exc).__name__}: {exc}"[:300], answers={}, refused={str(f["id"]): "the engine broke off" for f in matches}, about={})
    return C.seal({**body, "made": C.utc(clock()).isoformat(), "version": C.VERSION})


def valid(rec, name, day, cutoff):
    """May V68 combine this answer? Its seal, its name, its moment, and nothing made before its own cutoff."""
    try:
        return C.intact(rec) and rec["engine"] == name and rec["day"] == str(day) and C.utc(rec["cutoff"]) == C.utc(cutoff) <= C.utc(rec["made"]) and rec["saw_other_engines"] is False
    except C.BAD:
        return False


def assisted(m, matches, day):
    """V66 + Bookmakers on the same matches: a benchmark, never a vote."""
    import v62_prices as prices
    import v66_books as B
    share, _ = B.share_for(m.root, day)
    out = {}
    for f in matches:
        try:
            if not all(f[t] in m.fit.hist for t in ("h", "a")):
                continue
            ev = prices.for_fixture(m.root, {"fixture_id": f["id"], "kickoff_utc": C.stamp(f["ko"])}, m.cutoff)
            got = B.with_prices({**f, **R.describe(m.fit.matrix(f)), "rates": m.fit.rates(f)}, ev, share)
            if got:
                out[str(f["id"])] = plain(got["grid"])
        except C.BAD:
            continue
    return out


# ------------------------------------------------------------------ each engine's own choice

def own_choice(name, rec, matches):
    """The pair this engine alone would choose from its own answers by its own ranking rule, or None.

    V65 and V67 multiply the chance of five lines with their reliability discounts, V66 takes the chance alone."""
    ids = [str(f["id"]) for f in matches if str(f["id"]) in rec["answers"]]
    teams = {str(f["id"]): (f["h"], f["a"]) for f in matches}
    if len(ids) < 2:
        return None
    worth = None if name == "V66" else [rec["answers"][i]["reliability"] for i in ids]
    pairs, compared = X.best_pairs([rec["answers"][i]["grid"] for i in ids], [teams[i] for i in ids], worth, C.LEAST)
    if not pairs:
        return None
    _, coverage, i, j = pairs[0]
    return {"pair": sorted((ids[i], ids[j]), key=int), "coverage": round(coverage, 6), "compared": compared, "eligible": len(pairs)}


__all__ = ["ARMS", "Moment", "RUN", "ask", "assisted", "families", "own_choice", "plain", "v65", "v66", "v67", "valid"]
