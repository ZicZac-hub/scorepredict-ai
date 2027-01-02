"""What V70 may read: V69's stored results, fixture lists and exact-score odds (``v69_data``), and Bet365's stored match-result and
over/under 2.5 prices. Reads only, and sends no request.

It never opens a forecast, a pick or a line of another engine. From their folders it takes the provider's raw answers alone. V69's rule
for results that arrived more than 48 hours late stays (``v69_data.history``): without it there is no history to replay.
"""
from datetime import timedelta
import json
from pathlib import Path

import numpy as np

import v69_data as old
import v69_model as N
import v70_model as M
from v66_data import digest, utc

PRICE_BOOK = "Bet365"                        # whose prices are turned into scores. It is the one the model was fitted and tested on
ODDS_AGE = old.ODDS_AGE
PLACES = ("v47_pro_five/odds", "v67/bookmakers/odds", "v68/bookmakers/odds")
history, quotes = old.history, old.quotes


def _main(rec, fid, at):
    """(received, updated, the two markets or None) of one stored answer, or None when it says nothing about this match at ``at``."""
    try:
        received, offered = utc(rec["observed_at_utc"]), (rec.get("other_markets") or {}).get(PRICE_BOOK)
        if not offered or received > at or str(rec["fixture_id"]) != str(fid) or digest({k: v for k, v in rec.items() if k != "record_sha256"}) != rec["record_sha256"]:
            return None
    except (*M.BAD, OverflowError):
        return None
    try:
        both = [offered[k] for k in ("1x2", "over_under")]
        updated = [utc(x["update_utc"]) for x in both]
        prices = {"1x2": {k: float(both[0]["prices"][k]) for k in M.RESULT}, "over_under": {k: float(both[1]["prices"][k]) for k in M.GOALS}}
        good = not any(x.get("suspended") for x in both) and max(updated) <= received and M.chances(prices) is not None
        return received, min(updated), prices if good else None
    except (*M.BAD, OverflowError):
        return received, None, None


def main_prices(root, fid, kickoff, at):
    """Bet365's match-result and over/under 2.5 prices of one match as they stood at ``at``, or None.

    Its newest stored answer decides. When that one is suspended, incomplete or older than 12 hours there are no prices: nothing is
    filled in from an older one or from another bookmaker."""
    newest = None
    for place in PLACES:
        for path in (Path(root)/place/str(fid)).glob("*.json"):
            try:
                rec = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            got = _main(rec, fid, at) if isinstance(rec, dict) else None
            if got and (newest is None or got[0] > newest[0]):
                newest = got
    if newest is None or newest[2] is None or not at - newest[0] <= ODDS_AGE or not at < kickoff:
        return None
    return {"bookmaker": PRICE_BOOK, "prices": newest[2], "received": newest[0].isoformat(), "updated": newest[1].isoformat()}


def day(root, day, at, frozen=None, football=True):
    """Every senior match of a Sydney day that V70 can forecast with what was stored at ``at``: {"matches", "tables", "counts"}.

    A match: {"f": its row in the fixture list, "source": "prices" or "football", "main": its prices or None, "rates", "x": V69's numbers
    for it, or None without enough history}. ``football``: False when the stored results are too old for V69's forecast. Nothing is written."""
    dated, counts = old.matches(root, day, at)
    fixed = [f for f in dated if f["status"] == "NS"]                     # first of all: one match without a fixed kickoff could block the whole day
    counts.update(without_a_fixed_kickoff=len(dated) - len(fixed), from_prices=0, from_football=0)
    lock = min(N.midnight(day), at.timestamp())
    walked = N.walk([r for r in history(root, at) if r[1] < at.timestamp()], [(f["ko"], f["id"], f["h"], f["a"], f["l"]) for f in fixed], lock)
    found, tables, shape, atlas = [], [], frozen or M.shape(), N.settings()
    for f in fixed:
        main, x = main_prices(root, f["id"], utc_of(f["ko"]), at), [float(v) for v in walked[f["id"]]]
        x = x if football and N.enough_history(x) else None
        if main is None and x is None:
            continue
        rates = None
        if main:
            q, (rates,) = M.tables([main["prices"]], shape)
        else:
            q, _ = N.score_tables([x], atlas)
        source = "prices" if main else "football"
        counts["from_" + source] += 1
        found.append({"f": f, "source": source, "main": main, "rates": rates, "x": x})
        tables.append(q[0])
    return {"matches": found, "tables": np.array(tables).reshape(-1, N.CELLS, N.CELLS), "counts": counts}


def utc_of(seconds):
    return utc("1970-01-01T00:00:00+00:00") + timedelta(seconds=seconds)
