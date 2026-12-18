"""Recover every fixture list this repository ever committed (read-only on the originals).

``data/v47_pro_five/fixtures/<date>.json`` was overwritten on each refresh, so worldwide
locks before 18 Dec 2026 could not be replayed. Git still holds each version with its own
``fetched_at_utc``. This writes them, unchanged, to ``data/v47_pro_five/fixture_lists`` and
records the commit each came from. A list is only accepted when its stated receipt is not
later than the commit that published it.

    python scripts/recover_fixture_lists.py <revision>     (needs the commits fetched locally)
"""
from datetime import timedelta
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import v47_pro_five as V  # noqa: E402
import v47_worldwide as W  # noqa: E402

FOLDER = f"data/{V.OUT_NAME}/fixtures"


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def main(revision):
    kept = skipped = 0
    for line in git("log", "--reverse", "--first-parent", "-m", "--format=%H %cI", revision, "--", FOLDER).splitlines():
        commit, when = line.split()
        for name in git("diff-tree", "--root", "-m", "--first-parent", "--no-commit-id", "--name-only", "-r", commit, "--", FOLDER).splitlines():
            try:
                rec = json.loads(git("show", f"{commit}:{name}"))
                fetched, published = V.utc(rec["fetched_at_utc"]), V.utc(when)
                if not (fetched <= published + timedelta(seconds=5) and rec["date"] == Path(name).stem):
                    raise ValueError("receipt_after_commit")
            except (ValueError, KeyError, subprocess.CalledProcessError):
                skipped += 1
                continue
            rec["recovered"] = {"commit": commit, "committed_at_utc": published.isoformat()}
            W.keep_fixture_list(V.ROOT, rec)
            kept += 1
    print(json.dumps({"versions": kept, "skipped": skipped}))


if __name__ == "__main__":
    main(sys.argv[1])
