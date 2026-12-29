"""Second sources beside API-Football: what is really there, what the subscription allows, and what disagrees. Weight zero.

* **Sportmonks, expected goals.** The project's own adapter stored answers while the subscription allowed them. ``second_xg``
  ties each one to an API-Football match by a known team on the same side and the kickoff, keeps where it came from and when it
  was received, and sets aside what fits no match, fits two, or contradicts another answer.
* **A second price feed.** No provider that the project is entitled to offers one. ``second_prices`` and ``independent`` are
  the finished adapter: they are tested offline and are used by nothing until ``SECOND_PRICES`` names an entitled provider.
* ``access`` says of every endpoint: supported, unsupported by the subscription, empty, failed or without any answer on record,
  from the last real answers in the archive. It sends nothing. An empty answer is never read as "nobody is missing".
"""
from collections import Counter, defaultdict
import math
from pathlib import Path

import v67_config as C

VERSION = "v67-sources-1"
SECOND_PRICES = None                         # the name of an entitled provider. None: the adapter is off
NEAR = 300                                   # seconds between two kickoffs of one match
APART = .75                                  # expected goals of one side that differ by more are a contradiction, not a rounding
FIELDS = ("fixture_id", "home_team", "away_team", "kickoff_utc", "competition")
MARKET = "correct_score_90min"
LEAST_COMMON = 10


# ------------------------------------------------------------------ expected goals

def _number(x):
    return float(x) if type(x) in (int, float) and math.isfinite(x) and 0 <= x <= 15 else None


def second_xg(root, rows, cutoff):
    """({API-Football fixture: {home, away, received, source}}, {reason: count}). ``rows``: ``v67_football.results``."""
    cut, teams, sides = C.utc(cutoff), {}, {r[2]: (r[3], r[4]) for r in rows}
    files = []
    for path in sorted((Path(root) / "sportmonks_xg" / "forecasts").glob("*.json")):
        rec = C.read(path) or {}
        try:
            at = C.utc(rec["captured_at_utc"])
            if at > cut or rec["provider"] != "Sportmonks" or rec["xg_type_id"] != 5304:
                continue
            files.append((at, rec))
            mine = sides.get(int(rec["api_football_fixture_id"]))
        except C.BAD:
            continue
        for theirs, own in zip((rec.get("sportmonks_home_team_id"), rec.get("sportmonks_away_team_id")), mine or ()):
            teams.setdefault(str(theirs), set()).add(own)
    played, out, why, bad = defaultdict(list), {}, Counter(), set()
    for r in rows:
        for side in (0, 1):
            played[side, r[3 + side]].append(r)
    for at, rec in files:
        for x in rec.get("historical_xg") or ():
            try:
                kickoff, values = C.utc(x["kickoff_utc"]).timestamp(), (_number(x["home_xg"]), _number(x["away_xg"]))
                ids = [teams.get(str(x[k])) for k in ("home_team_id", "away_team_id")]
            except C.BAD:
                why["unreadable"] += 1
                continue
            if None in values or x.get("type_id") != 5304:
                why["no usable value"] += 1
                continue
            if any(t and len(t) > 1 for t in ids):
                why["a team number stands for two teams"] += 1
                continue
            known = [(side, next(iter(t))) for side, t in enumerate(ids) if t]
            some = {r[2]: r for side, team in known for r in played[side, team] if abs(r[1] - kickoff) <= NEAR and all(r[3 + s] == t for s, t in known)}
            if len(some) != 1:
                why["fits no match" if not some else "fits more than one match"] += 1
                continue
            fid = next(iter(some))
            new = {"home": values[0], "away": values[1], "received": at.isoformat(), "source": "Sportmonks 5304", "their_fixture": str(x.get("sportmonks_fixture_id"))}
            old = out.get(fid)
            if old and old["their_fixture"] != new["their_fixture"]:
                bad.add(fid)
            out[fid] = new
    for fid in bad:
        out.pop(fid, None)
        why["two of their matches claim one of ours"] += 1
    return out, dict(why)


def agreement(second, first):
    """How both sources describe the same matches. ``first``: ``v67_football.statistics``. Contradictions are set aside."""
    pairs = [(x[k], first[str(fid)][i], fid) for fid, x in second.items() if str(fid) in first for i, k in enumerate(("home", "away")) if first[str(fid)][i] is not None]
    if not pairs:
        return {"matches": 0, "contradictions": []}
    gaps = [abs(a - b) for a, b, _ in pairs]
    return {"matches": len({f for *_, f in pairs}), "sides": len(pairs), "mean_gap": round(sum(gaps)/len(gaps), 3), "largest_gap": round(max(gaps), 3), "contradictions": sorted({f for (*_, f), g in zip(pairs, gaps) if g > APART}), "weight_in_forecast": 0}


# ------------------------------------------------------------------ a second price feed, finished and switched off

def _name(x):
    return " ".join("".join(c if c.isalnum() else " " for c in str(x).casefold()).split())


def same_match(theirs, ours, aliases=None):
    """Why their match is not ours, or None. Both names in the same order, the competition and the kickoff must agree. A swapped
    order is a contradiction and never turned round silently."""
    aliases = {_name(k): _name(v) for k, v in (aliases or {}).items()}
    say = lambda f, k: aliases.get(_name(f[k]), _name(f[k]))                                               # noqa: E731
    if any(not theirs.get(k) or not ours.get(k) for k in ("home_team", "away_team", "kickoff_utc")):
        return "a name or the kickoff is missing"
    if (say(theirs, "home_team"), say(theirs, "away_team")) == (say(ours, "away_team"), say(ours, "home_team")):
        return "home and away are the other way round"
    if (say(theirs, "home_team"), say(theirs, "away_team")) != (say(ours, "home_team"), say(ours, "away_team")):
        return "other teams"
    if theirs.get("competition") and ours.get("competition") and _name(theirs["competition"]) != _name(ours["competition"]):
        return "another competition"
    if abs((C.utc(theirs["kickoff_utc"]) - C.utc(ours["kickoff_utc"])).total_seconds()) > NEAR:
        return "another kickoff"
    return None


def second_prices(answer, ours, received, aliases=None):
    """(quotes in the archive's own form, why there are none). ``answer``: {provider, match, bookmakers: [{name, market, period,
    updated_utc, suspended, prices: {"1-0": 7.5}}]}. Only exact scores of the 90 minutes, each with its own update and receipt."""
    why = same_match(answer.get("match") or {}, ours, aliases)
    if why:
        return [], "set aside: " + why
    out, received = [], C.utc(received)
    for book in answer.get("bookmakers") or ():
        try:
            if book["market"] != "correct_score" or book["period"] != "90min" or book.get("suspended"):
                continue
            updated = C.utc(book["updated_utc"])
            if updated > received:
                continue
            for score, price in book["prices"].items():
                h, a = map(int, score.split("-"))
                if type(price) in (int, float) and math.isfinite(price) and price > 1:
                    out.append({"provider": answer["provider"], "bookmaker": str(book["name"]).strip(), "market": MARKET, "score": [h, a], "decimal_odds": float(price), "fixture_id": str(ours["fixture_id"]), "kickoff_utc": C.utc(ours["kickoff_utc"]).isoformat(),
                                "updated_at_utc": updated.isoformat(), "observed_at_utc": received.isoformat(), "timestamp_basis": "bookmaker_quote_updated_at"})
        except C.BAD:
            continue
    return out, None if out else "no exact-score prices of the 90 minutes"


def independent(first, second, alike=.004):
    """({bookmaker: prices} that add an opinion, {bookmaker: why not}). ``first``, ``second``: {bookmaker: {score: price}}. The
    same bookmaker through another provider is one opinion, and so is a list that only repeats another one's prices."""
    kept, refused, names = {}, {}, {_name(k): k for k in first}
    for name, x in sorted(second.items()):
        if _name(name) in names:
            refused[name] = "the same bookmaker as " + names[_name(name)]
            continue
        for other, y in {**first, **kept}.items():
            both = x.keys() & y.keys()
            if len(both) >= LEAST_COMMON and sum(abs(math.log(x[s]/y[s])) for s in both)/len(both) < alike:
                refused[name] = "the same prices as " + other
                break
        else:
            kept[name] = x
    return kept, refused


# ------------------------------------------------------------------ what the subscriptions allow

STATES = {"authentication_or_permission": "unsupported by the subscription, or the key lacks the permission", "rate_limit": "rate limited", "server_error": "failed", "network": "failed", "success": "supported"}


def access(root, now):
    """{source: {endpoint: {state, checked, need}}} from the archive's last real answers. Never a guess and never a request."""
    seen = C.read(Path(root) / "sportmonks_xg" / "last_provider_observation.json") or {}
    last = max((C.utc(r["captured_at_utc"]).isoformat() for p in (Path(root) / "sportmonks_xg" / "forecasts").glob("*.json") for r in [C.read(p) or {}] if r.get("captured_at_utc")), default=None)
    kind = str(seen.get("http_status_category") or "")
    state = STATES.get(kind, "no answer on record" if not seen else "supported, the answer was empty" if not seen.get("captured") else "supported")
    never = {"state": "no answer on record", "checked": None, "need": "a permitted included call to see whether the subscription holds it"}
    return {"Sportmonks": {"expected goals (type 5304)": {"state": state, "checked": seen.get("at_utc"), "last_stored_answer": last, "need": None if state.startswith("supported") else "the xG add-on in the Sportmonks subscription, and a key that may use it"},
                           **{k: dict(never) for k in ("expected goals against", "team statistics", "players", "injuries and suspensions", "line-ups")}},
            "second price feed": {"exact-score prices": {"state": "off" if SECOND_PRICES is None else "on: " + SECOND_PRICES, "checked": None, "need": "an entitled provider with exact-score prices of bookmakers that API-Football does not carry"}}}


def report(root, now, rows, first):
    """What ``zz-data`` says about the second sources. Research only."""
    second, why = second_xg(root, rows, now)
    return {"version": VERSION, "weight_in_forecast": 0, "access": access(root, now), "expected_goals": {"tied_to_our_matches": len(second), "set_aside": why, **agreement(second, first)}, "prices": {"used": SECOND_PRICES is not None}}


__all__ = ["SECOND_PRICES", "access", "agreement", "independent", "report", "same_match", "second_prices", "second_xg"]
