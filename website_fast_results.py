"""Bounded result-only collection for the public website; never changes forecasts."""
from datetime import datetime, timezone
import os
from pathlib import Path

import v47_pro_five as V
import v47_worldwide as W

MAX_GROUPS = 3
GROUP_SIZE = 20


def collect(root=V.ROOT, *, now=None, key=None, request=None):
    root = Path(root)
    fixed_now = now is not None
    now = V.utc(now or datetime.now(timezone.utc))
    key = key or os.environ.get("API_FOOTBALL_KEY")
    if not key:
        raise RuntimeError("API_FOOTBALL_KEY is not configured")
    if request is None:
        from api_football import _request as request
    due, _ = W.due_results(root, now, V._results(root))
    # Prefer recent and headline games, but reserve the last batch for the
    # oldest due games so a persistent queue cannot starve historical repairs.
    if len(due) > MAX_GROUPS * GROUP_SIZE:
        due = due[:2 * GROUP_SIZE] + due[-GROUP_SIZE:]
    from api_football import ProviderQuotaError
    stored = voided = 0
    paused = None
    for start in range(0, len(due), GROUP_SIZE):
        group = dict(due[start:start + GROUP_SIZE])
        try:
            envelope = request(key, "/fixtures", {"ids": "-".join(group)},
                               with_metadata=True, max_cache_age_seconds=0)
        except ProviderQuotaError as exc:
            # The allowance is used up: expected, and every unanswered game stays due. Stopping
            # with an error here also threw away the finals of the groups already answered.
            paused = getattr(exc, "quota_kind", "unknown")
            break
        for item in envelope["data"] or []:
            try:
                fixture = item.get("fixture") or {}
                fid = str(fixture.get("id"))
                leg = group.get(fid)
                if not leg:
                    continue
                teams = item.get("teams") or {}
                if not all(leg.get(side + "_team_id") is not None and
                           str(leg[side + "_team_id"]) == str((teams.get(side) or {}).get("id"))
                           for side in ("home", "away")):
                    continue
                observed = now if fixed_now else datetime.now(timezone.utc)
                if (fixture.get("status") or {}).get("short") in W.VOID:
                    voided += bool(W.accept_void(root, item, leg, observed))
                elif W.accept_result(root, item, leg, observed):
                    stored += 1
                else:
                    W.note_wait(root, item, observed)
            except (KeyError, AttributeError, ValueError, TypeError, OverflowError):
                # A malformed item stays due. Process the remaining fixtures.
                continue
    out = {"checked": len(due), "stored": stored, "voided": voided}
    return {**out, "paused": paused} if paused else out


if __name__ == "__main__":
    outcome = collect()
    print(outcome)
    if outcome.get("paused"):
        print(f"::warning::API-Football refused more requests ({outcome['paused']}); the games stay due")
