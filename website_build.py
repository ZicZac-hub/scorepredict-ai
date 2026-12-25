"""Build the website's data in its own process, with the code that sits beside this file.

The website runs for days in one process, and Python never re-reads a module it has loaded. On
26 Dec 2026 the owner's new pair had been merged and locked, but the running site still held the
old ``v59_owner_pair`` and called the sound lock invalid. The site's copy of the repository now
holds the code as well as the data, and this file is started from that copy, so a lock is always
read by the code it was made with. It reads saved files only and needs no key.

    python website_build.py payload OUT.json      # every screen, without the Exact Five history
    python website_build.py history OUT.json      # the slow history view alone
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys


def main(what, out):
    data = Path(__file__).resolve().parent / "data"
    if what == "history":
        import exact_five_history
        result = exact_five_history.build(data, datetime.now(timezone.utc))
    elif what == "payload":
        import matchday_site
        result = matchday_site.build(root=data, history=False)
    else:
        raise SystemExit("payload or history")
    part = Path(out).with_suffix(".part")
    part.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    os.replace(part, out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
