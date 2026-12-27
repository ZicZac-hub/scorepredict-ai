"""Start the "History archive" workflow when GitHub's own timer has not.

    python -m archive_tools.keep_fresh --every 15      look every 15 minutes until stopped

GitHub starts scheduled runs late, often by hours. The agents work around the clock, so their workflow keeps this
process beside them. It is a process of its own: it reads the list of archive runs and may start one, nothing else.
It never touches the checkout, and whatever goes wrong here is a line in the log, never a failed agents run.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
import os
import subprocess
import time

WORKFLOW = "history-archive.yml"
STALE = timedelta(hours=3)              # the archive's own rhythm
RETRY = timedelta(hours=1)              # after a run that failed or was skipped, never in a tight circle


def due(runs, now):
    """Why the archive should start now, or None. ``runs`` is GitHub's list, in any order."""
    if any(r["status"] != "completed" for r in runs):
        return None                                                  # one is waiting or working
    def at(r):
        return datetime.fromisoformat(r["updated_at"].replace("Z", "+00:00"))
    if runs and now - max(map(at, runs)) < RETRY:
        return None
    good = [at(r) for r in runs if r["conclusion"] == "success"]
    if not good:
        return "no successful archive run found"
    age = now - max(good)
    return f"the last archive is {age.total_seconds() / 3600:.1f} hours old" if age >= STALE else None


def gh(*args):
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True, timeout=60).stdout


def look(repository, now=None, gh=gh):
    """One check. True when it started a run."""
    found = json.loads(gh("api", f"repos/{repository}/actions/workflows/{WORKFLOW}/runs?branch=main&per_page=30"))
    why = due(found["workflow_runs"], now or datetime.now(timezone.utc))
    if why:
        gh("workflow", "run", WORKFLOW, "--repo", repository, "--ref", "main")
        print(f"::notice::History archive started: {why}", flush=True)
    return bool(why)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Start the archive when it is more than three hours old.")
    parser.add_argument("--every", type=int, metavar="MINUTES", default=0, help="keep looking; without it, look once")
    args = parser.parse_args(argv)
    if os.environ.get("HISTORY_ARCHIVE_ENABLED") == "false":
        print("The archive is switched off.")
        return 0
    while True:
        try:
            look(os.environ["GITHUB_REPOSITORY"])
        except Exception as problem:  # noqa: BLE001  the next look tries again
            print(f"::warning::Could not check the history archive: {type(problem).__name__}", flush=True)
        if args.every <= 0:
            return 0
        time.sleep(args.every * 60)


if __name__ == "__main__":
    raise SystemExit(main())
