"""What the private PostgreSQL copy says about itself, for the page's database health.

The database reads ``data/v68`` from GitHub by itself (``supabase/migrations/20261231160000_v68_records.sql``). GitHub is the
original and the queue: while the database is away nothing is lost, and its next run copies what is missing. So a fault here is
shown and stops nothing. ``V68_DATABASE_HEALTH`` is the address of ``supabase/functions/v68-health``: counts and times, no record.
"""
import requests

import v68_config as C

KEEP = ("last_copy", "records", "versions", "forecasts", "newest_forecast", "outcomes", "missing", "held_back", "problems", "without_rows", "last_check", "damaged", "checked_versions", "size", "nearly_full")
TRIES = 2


def judged(x):
    """(state, why) from the database's own counts."""
    if x.get("damaged"):
        return "damaged", f"{x['damaged']} stored files no longer match GitHub's fingerprint"
    if x.get("last_copy") is None:
        return "empty", "nothing has been copied yet"
    if x.get("delayed"):
        return "behind", "the last copy is older than 75 minutes. GitHub still holds every record"
    if x.get("missing") or x.get("without_rows"):
        return "behind", f"{x.get('missing') or 0} files and {x.get('without_rows') or 0} forecasts wait for the next copy"
    return "healthy", None


def check(root, now, env, get=None):
    """Ask once, twice at most, and write down what came. Returns the note, or None when no address is set."""
    url = str(env.get("V68_DATABASE_HEALTH") or "").strip()
    if not url.startswith("https://"):
        return None
    path, fault = C.folder(root)/"database.json", None
    old = C.read(path) or {}
    for _ in range(TRIES):
        try:
            r = (get or requests.get)(url, timeout=20, allow_redirects=False)
            r.raise_for_status()
            x = r.json()
            if not isinstance(x, dict) or "records" not in x:
                raise ValueError("not a health answer")
            state, why = judged(x)
            note = {"state": state, "why": why, "checked": C.utc(now).isoformat(), "answered": C.utc(now).isoformat(), **{k: x.get(k) for k in KEEP}}
            C.write(path, note)
            return note
        except Exception as exc:  # noqa: BLE001  the copy may be away in any way
            fault = type(exc).__name__
    note = {**old, "state": "unreachable", "why": f"no answer ({fault}). GitHub still holds every record, and the database catches up by itself", "checked": C.utc(now).isoformat()}
    C.write(path, note)
    return note


__all__ = ["check", "judged"]
