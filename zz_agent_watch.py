"""Stay awake through the official pick's decision window.

V58 decides 20 to 25 minutes before the first kickoff: five minutes. The agents are started by
the live loop, whose cycle is also about five minutes, and one run takes ninety seconds, so in
practice they ran every ten to fifteen minutes and could miss the window completely. A run that
starts shortly before a window now stays, refreshes the saved data and asks zz-pairs again every
``EVERY`` seconds until the pick is locked or the deadline has passed.

It changes no rule. zz-pairs is still the only writer of a decision, through the same queue and
the same checks. The live loop cannot start a second publisher meanwhile: both use the workflow's
one concurrency group.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

from zz_agent_tools import BIG_FIVE_DIR, DIR, HERE, big_five_pending, read, utc

AHEAD = timedelta(minutes=20)           # a run this long before a window opens stays for it
EVERY = 45                              # seconds between two checks inside the window
GAP = timedelta(minutes=20)             # the two kickoffs of a pair
STAY = timedelta(minutes=20)            # after midnight, for the lock of a pair the owner named
FRESH = ("data/v47_pro_five", "data/v10_prospective", "data/prematch")   # what the live loop writes


def limits(day):
    """Minutes before the first kickoff at which the day's own rule opens and closes."""
    import website_routing as routing
    return (25 if routing.v58(day) else 45), 20


def midnight_window(root, now):
    """(open, close, first kickoff, day) of the next midnight lock of a named pair, or None. After its
    first ``STAY`` the normal runs keep trying, and the last minutes before kickoff are watched again."""
    import v59_owner_pair as owner
    now = utc(now)
    for day in owner.days_ahead(now):
        if not owner.early(day) or decided(root, day):
            continue
        first = owner.first_kickoff(root, day)
        opens = owner.lock_opens(day, first)
        closes = min(opens + STAY, first - owner.LAST_LOCK) if first else opens + STAY
        if closes > now:
            return opens, closes, first or opens, day
    return None


def next_window(root, now):
    """The sooner of the next midnight lock and the next window before a kickoff."""
    found = [w for w in (midnight_window(root, now), kickoff_window(root, now)) if w]
    return min(found, key=lambda w: w[0]) if found else None


def kickoff_window(root, now):
    """(open, close, first kickoff, Sydney day) of the next undecided window with two possible
    matches, or None. Reads the frozen matches and the live preview only."""
    import v59_owner_pair as owner
    now, base = utc(now), Path(root) / "v47_pro_five"
    games = {}
    for g in (read(base / "v52" / "games_preview.json") or {}).get("games") or []:
        games[str(g.get("fixture_id"))] = g
    for m in (0, 90):
        for path in (base / "v52_game_sets" / owner.sydney_day(now + timedelta(minutes=m))).glob("*.json"):
            games[path.stem] = (read(path) or {}).get("fixture") or {}
    rows = []
    for g in games.values():
        try:
            if big_five_pending(root, g):
                rows.append((utc(g["kickoff_utc"]), {g["home_team"], g["away_team"]}))
        except (KeyError, TypeError, ValueError):
            continue
    rows.sort(key=lambda r: r[0])
    for i, (ko, teams) in enumerate(rows):
        day = owner.sydney_day(ko)
        opens, closes = (ko - timedelta(minutes=m) for m in limits(day))
        if closes > now and any((k - ko <= GAP or owner.early(day)) and owner.sydney_day(k) == day and len(teams | other) == 4
                                for k, other in rows[i + 1:]):
            return opens, closes, ko, day
    return None


def decided(root, day):
    return (Path(root) / DIR / BIG_FIVE_DIR / "decisions" / (day + ".json")).exists()


def ask(root):
    """One check by zz-pairs through the normal queue. True when it ran."""
    from zz_agents import Orchestrator
    orch = Orchestrator(root, executor="window")
    orch.recover_abandoned()
    orch.add("zz-pairs", "five_select", key="window:five_select")
    ran = orch.run_workers("zz-pairs", time.monotonic() + 60)
    orch.save()
    return any(kind == "five_select" and status == "done" for _, kind, status in ran)


def confirm(root):
    """The audit agent checks a new lock straight away."""
    from zz_agents import Orchestrator
    orch = Orchestrator(root, executor="window")
    orch.add("zz-audit", "five_results", key="window:five_results")
    orch.run_workers("zz-audit", time.monotonic() + 60)
    orch.save()


# ------------------------------------------------------------------ the checkout

def git(*args, check=True):
    return subprocess.run(["git", *args], cwd=HERE, check=check, capture_output=True, text=True, timeout=120)


def refresh():
    """The live loop's newest prices, line-ups and frozen matches. The agents' own files stay."""
    git("fetch", "-q", "--depth=1", "origin", "main")
    for folder in FRESH:
        git("checkout", "-q", "FETCH_HEAD", "--", folder, check=False)


def publish(root):
    """Only the agents' folder, on top of whatever main is now."""
    source = Path(root) / DIR
    with tempfile.TemporaryDirectory() as keep:
        shutil.copytree(source, Path(keep) / DIR)
        for attempt in range(1, 6):
            git("fetch", "-q", "--depth=1", "origin", "main")
            git("reset", "-q", "--hard", "FETCH_HEAD")
            shutil.copytree(Path(keep) / DIR, source, dirs_exist_ok=True)
            git("add", "--", "data/" + DIR)
            if git("diff", "--cached", "--quiet", check=False).returncode == 0:
                return True
            git("commit", "-q", "-m", "data: agents, decision window [skip ci]")
            if git("push", "-q", "origin", "HEAD:main", check=False).returncode == 0:
                return True
            time.sleep(attempt)
    return False


def watch(root, *, clock=None, sleep=time.sleep, refresh=refresh, ask=ask, confirm=confirm, publish=publish):
    clock = clock or (lambda: datetime.now(timezone.utc))
    found = next_window(root, clock())
    if not found or found[0] - clock() > AHEAD:
        return {"watched": False, "next": found and found[0].isoformat()}
    opens, closes, ko, day = found
    report = {"watched": True, "day": day, "first_kickoff": ko.isoformat(), "checks": 0, "failed": 0, "locked": False}
    while clock() < closes:
        wait = (opens - clock()).total_seconds()
        if wait > 0:
            sleep(min(wait, 60))
            continue
        try:
            refresh()
        except (OSError, subprocess.SubprocessError):
            report["failed"] += 1                    # the data already here is still usable
        try:
            report["checks"] += bool(ask(root))
        except Exception as exc:  # noqa: BLE001  one failed check must not end the watch
            report["failed"] += 1
            print(f"::warning::A window check failed: {type(exc).__name__}")
        if decided(root, day):
            report["locked"] = True
            break
        sleep(max(0, min(EVERY, (closes - clock()).total_seconds())))
    # The lock is sent first. The audit's own check follows and can never hold it back.
    report["published"] = publish(root) if report["checks"] or report["locked"] else False
    if report["locked"]:
        try:
            confirm(root)
            report["confirmed"] = publish(root)
        except Exception as exc:  # noqa: BLE001
            report["failed"] += 1
            print(f"::warning::The audit's check of the lock failed: {type(exc).__name__}")
    return report


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--root", default=str(HERE / "data"))
    p.add_argument("--show", action="store_true", help="only print the next window")
    args = p.parse_args(argv)
    if args.show:
        found = next_window(args.root, datetime.now(timezone.utc))
        print(json.dumps(found and [x.isoformat() if hasattr(x, "isoformat") else x for x in found]))
        return 0
    if os.getenv("GITHUB_ACTIONS") != "true" or os.getenv("GITHUB_REF") != "refs/heads/main":
        print("The watch publishes to main, so it only runs in the agents' own job.")
        return 0
    report = watch(args.root)
    print(json.dumps(report))
    return 1 if report["watched"] and (report["checks"] or report["locked"]) and not report["published"] else 0


if __name__ == "__main__":
    sys.exit(main())
