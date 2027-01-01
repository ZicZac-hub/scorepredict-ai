"""What V69 may read: stored results, stored fixture lists, and stored exact-score odds. Reads only, and sends no request.

It never opens a forecast, a pick or a line of V65, V66, V67 or V68. From their folders it takes the provider's raw answers alone.
"""
from datetime import timedelta
import json
from pathlib import Path

import v69_model as N

BULK = 48*3600                               # a receipt later than this after kickoff is a bulk download, not news of the result
ODDS_AGE = timedelta(hours=12)               # odds older than this at the lock do not count


def history(root, cutoff):
    """Every verified 90-minute result received by ``cutoff`` (an aware datetime), in ``v69_model``'s form."""
    import v67_football as F
    return [(r[0] if r[0] - r[1] <= BULK else r[1] + 3*3600, *r[1:8]) for r in F.results(root, cutoff)[0]]


def matches(root, day, now):
    """(the day's matches that pass every check but history, counts for the record). ``day``: a Sydney date."""
    import v67_select as S
    found = list(S.slate(root, now)[0].values())
    listed = [(f["id"], f["ko"], f["h"], f["a"], f["status"]) for f in found]
    today = [f for f in found if f["day"] == str(day)]
    waiting = [f for f in today if f["status"] in ("NS", "TBD") and f["ko"] > now.timestamp()]
    senior = [f for f in waiting if N.senior(f.get("country"), f["league"], f["l"])]
    dated = [f for f in senior if not N.doubtful((f["id"], f["ko"], f["h"], f["a"]), listed)]
    return dated, {"listed": len(today), "not_started": len(waiting), "senior_leagues": len(senior), "dates_fine": len(dated)}


def quotes(root, fid):
    """Every stored exact-score quote of one match: the shared archive, and the provider's answers that V67 and V68 asked for."""
    import v47_pro_five as V
    out = list(V.load_quotes(root, fid))
    for engine in ("v67", "v68"):
        for path in sorted((Path(root)/engine/"bookmakers"/"odds"/str(fid)).glob("*.json")):
            try:
                N._walk_quotes(json.loads(path.read_text(encoding="utf-8")), out)
            except (OSError, ValueError):
                continue
    return out


def look(root, day, now, books, frozen=None):
    """One look at a day with what is stored at ``now``: (card, best pair of every league, matches, counts, their score tables).

    The card and the best pair are ``v69_model.choose``'s, or None. Nothing is written."""
    lock = min(N.midnight(day), now.timestamp())
    dated, counts = matches(root, day, now)
    rows = [r for r in history(root, now) if r[1] < now.timestamp()]
    x = N.walk(rows, [(f["ko"], f["id"], f["h"], f["a"], f["l"]) for f in dated], lock)
    use = [f for f in dated if N.enough_history(x[f["id"]])]
    counts["enough_history"] = len(use)
    if len(use) < N.LEAST_MATCHES:
        return None, None, use, counts, None
    tables = N.score_tables([x[f["id"]] for f in use], frozen or N.settings())
    lists = [N.newest_lists(quotes(root, f["id"]), now, ODDS_AGE) for f in use]
    counts["with_odds"] = sum(map(bool, lists))
    card, best = N.choose(tables[0], [f["h"] for f in use], [f["a"] for f in use], [f["ko"] for f in use], lists, books, now.timestamp())
    return card, best, use, counts, tables
