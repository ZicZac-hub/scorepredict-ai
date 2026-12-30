"""What V64 may know about a match at one instant. Reads the shared data archive, writes nothing.

The archive is collected by the existing jobs for V63 and the website. V64 sends no request to any
provider, so it can never use up a quota or change a collection schedule. Every value carries the time
it was received, and nothing received after the cutoff is looked at:

* finished matches: from the time the score was first received with that value;
* match statistics: from the time of the answer;
* bookmaker prices: ``v62_prices`` and ``v63_inputs.gather``, the shared price gate (updated at most 360
  and received at most 90 minutes before the cutoff, never after it). Only the raw prices are taken from
  them. Margins, middle values and goal rates are V64's own (``v64_model``);
* line-ups and injuries: the newest answer received by the cutoff.
"""
from datetime import timedelta
import json
import math
from pathlib import Path

import v47_pro_five as V
import v51_sources as S
import v62_prices as prices
import v63_inputs as gate
import v64_model as model

MIN_BOOKS = 3
PUBLIC_AFTER = 2.25/24                   # replays only: a result counts as known this long after kickoff, in days
LINES = tuple(f"{n}.5" for n in range(8))
PLAYED_TOO_MUCH = 20                     # goals in one match: a data error, not football


def day_number(value):
    """Days since 1970 as a decimal number."""
    return V.utc(value).timestamp()/86400


def _json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _number(value, top=50.):
    try:
        value = float(value)
        return value if math.isfinite(value) and 0 <= value <= top and not isinstance(value, bool) else None
    except (TypeError, ValueError):
        return None


def _statistics(root, cutoff):
    """{fixture id: (home xG, away xG, home shots on target, away shots on target)} received by ``cutoff``."""
    out = {}
    for folder in S._cache_dirs(root):
        for path in folder.glob("stats_*.json"):
            rec = _json(path)
            for answer in [rec, *(rec.get("versions") or ())] if isinstance(rec, dict) else ():
                try:
                    seen, sides = V.utc(answer["fetched_at_utc"]), answer.get("teams") or {}
                    if cutoff is not None and seen > cutoff or not sides.get("home") or not sides.get("away"):
                        continue
                    row = tuple(_number(sides[side].get(what)) for what in ("xg", "shots_on_target") for side in ("home", "away"))
                except V.BAD:
                    continue
                fid = path.stem[6:]
                if any(x is not None for x in row) and (fid not in out or seen > out[fid][0]):
                    out[fid] = (seen, row)
    return {fid: row for fid, (_, row) in out.items()}


def history(root, cutoff=None):
    """Every finished match of the stored team and league lists as ``v64_model.Strength`` reads it, in time order.

    With ``cutoff``: only scores received by then. Without one (training): every score, to be used only
    for matches that start after it was public. A match whose stored copies disagree at the newest
    receipt uses the newest copy."""
    cut = None if cutoff is None else V.utc(cutoff)
    found = {}
    for folder in S._cache_dirs(root):
        for path in sorted([*folder.glob("team_*.json"), *folder.glob("league_*.json")]):
            rec = _json(path)
            for g in (rec.get("games") or ()) if isinstance(rec, dict) else ():
                try:
                    seen = S.received_at(rec, g)[0]
                    start = V.utc(g[1])
                    if (type(g[4]) is not int or type(g[5]) is not int or not 0 <= g[4] + g[5] <= PLAYED_TOO_MUCH
                            or min(g[4], g[5]) < 0 or seen is None or start >= seen or cut is not None and seen > cut):
                        continue
                    old = found.get(str(g[0]))
                    if old is None or seen > old[0]:
                        found[str(g[0])] = (seen, (str(g[0]), start.timestamp()/86400, str(g[2]), str(g[3]), g[4], g[5], int(g[6] or 0)))
                except V.BAD + (IndexError,):
                    continue
    extra = _statistics(root, cut)
    return sorted(((*row, extra.get(fid)) for fid, (_, row) in found.items()), key=lambda r: (r[1], r[0]))


# ------------------------------------------------------------------ bookmaker prices

def _middle(values):
    values = sorted(values)
    n = len(values)
    return values[n//2] if n % 2 else (values[n//2 - 1] + values[n//2])/2


def offers(books, method="power"):
    """Fair probabilities of the goal markets: the middle value of at least three bookmakers each.

    ``books``: [{"1x2": {...}, "over_under": {...}, "btts": {...}}], each the raw decimal prices of one bookmaker."""
    seen = {}
    for kinds in books:
        low = {kind: {str(k).casefold().strip(): x for k, x in (table or {}).items()} for kind, table in kinds.items()}
        groups = [({"home": "home", "draw": "draw", "away": "away"}, low.get("1x2") or {}),
                  ({"btts": "yes", "_": "no"}, low.get("btts") or {})]
        groups += [({f"over_{n}": f"over {n}", "_": f"under {n}"}, low.get("over_under") or {}) for n in LINES]
        for names, table in groups:
            try:
                got = model.fair({k: table[label] for k, label in names.items()}, method)
            except model.BAD:
                continue
            for k, p in (got or {}).items():
                if k != "_":
                    seen.setdefault(k, []).append(p)
    return {k: _middle(v) for k, v in seen.items() if len(v) >= MIN_BOOKS}


def prices_at(root, fixture, cutoff):
    """The accepted prices of one match at ``cutoff``: exact-score lists, goal markets and what they prove."""
    cutoff = V.utc(cutoff)
    exact = prices.for_fixture(root, fixture, cutoff)
    other = gate.gather(root, fixture, cutoff)
    books = {}
    for _, _, capture in other["captures"]:
        for name, kinds in capture.items():
            for kind, entry in kinds.items():
                books.setdefault(name, {})[kind] = entry["prices"]
    return {"scores": [b["prices"] for b in exact["books"].values()] if exact["ok"] else [],
            "books": list(books.values()),
            "state": exact["state"], "exact_books": sorted(b["bookmaker"] for b in exact["books"].values()),
            "goal_books": sorted(books), "expires": exact["expires"],
            "newest_update": max([b["provider_update"] for b in exact["books"].values()]
                                 + [a["provider_update"] for a in other["accepted"]], default=None),
            "newest_receipt": max([b["receipt"] for b in exact["books"].values()]
                                  + [a["receipt"] for a in other["accepted"]], default=None),
            "exact_sha256": prices.digest(exact), "goal_sha256": gate.digest(other)}


# ------------------------------------------------------------------ line-ups and injuries (shown, never scored)

def team_news(root, fixture, cutoff):
    """Confirmed line-ups and listed absences known at ``cutoff``, each with its receipt time.

    ``missing`` stays None unless the answer says something: a player is listed, or the provider covers injuries in this
    league and listed nobody. Until 31 December 2026 an empty answer counted as a list also where the provider has none."""
    fid = str(fixture["fixture_id"])
    lineups, injuries = (S.latest_part(root, fid, part, cutoff) for part in ("lineups", "injuries"))
    teams = (lineups or {}).get("teams") or {}
    full = all(len((teams.get(side) or {}).get("ids") or ()) == 11 for side in ("home", "away"))
    out = {"lineups_confirmed": full, "lineups_received": (lineups or {}).get("seen_at_utc") if full else None,
           "formations": {side: (teams.get(side) or {}).get("formation") for side in ("home", "away")} if full else None,
           "injuries_received": (injuries or {}).get("seen_at_utc"), "missing": None,
           "injury_status": S.injury_status(injuries, S.league_coverage(root, fixture.get("league_id"), cutoff) if injuries else None)}
    if out["injury_status"] in ("reported", "none_reported"):
        out["missing"] = {side: sum(str(r.get("type") or "").lower().startswith("missing") for r in ((injuries.get("teams") or {}).get(side) or ()))
                          for side in ("home", "away")}
    return out


def before_kickoff(fixture, minutes):
    return V.utc(fixture["kickoff_utc"]) - timedelta(minutes=minutes)
