"""SHA-256 records for every saved data file, and an alarm when a locked record changes.

* ``files``: one line per version of every data file on main (path, size, SHA-256).
* ``alerts``: a locked prediction, lock or price receipt that was edited or deleted after it was saved.
* ``checksums.json``: the SHA-256 of every file in the archive itself. The Windows backup checks its copies with it.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
from pathlib import Path

from .versions import git

#: Written once by design. The projects's own code never edits these after saving them.
LOCKED = re.compile(r"^data/(?:"
                    r"v47_pro_five/(?:sets|pair_sets|custom_sets|result_sets|exact70_sets|v49_sets|v49_seven_sets|v5\d_\w*sets|v5\d_late_sets)/"
                    r"|v47_pro_five/odds/|v24_market_catalog/fixtures/"
                    r"|zz_agents/(?:\w+/)?decisions/|zz_agents/\w+/(?:trials|decisions)/"
                    r"|v64/(?:locks|matched|forecasts)/|v65_1/(?:selection|grids|forecasts|midnight)/"
                    r"|v67/(?:decisions|nominations|selections|combined|skips|tracks|bookmakers|lineups|injuries)/|v67/comparisons/[^/]+/(?:lock|critic|tactics|recheck|T-\d+(?:-\w+)?)\.json"
                    r"|v68/(?:decisions|skips|stages|comparisons|ai|bookmakers|lineups|injuries)/|v68/dossiers/[^/]+/decision\.json"
                    r"|v69/(?:decisions|skips)/"
                    r"|v70/(?:decisions|skips|forecasts|comparisons)/"
                    r"|zz_agents/v65/(?:pairs|skips|nominations|weekly)/|zz_agents/v65/critic/[^/]+_lock\.json|v65/weights/"
                    r"|prospective_ledger/(?:forecasts|settlements)/"
                    r"|v10_prospective/(?:forecasts|doubles|robust_doubles)/"
                    r"|prematch/(?:snapshots|double_pairs|smart_double_pairs|rescores/records|double_rescores/revisions)/"
                    r"|v\d\d_\w+/(?:decisions|forecasts|frozen|sets)/|daily_picks/|llm_research/(?:forecasts|v65)/)")
FILES, ALERTS = "historical-archive/integrity/files", "historical-archive/integrity/alerts"


def sha_of(path):
    h, size = hashlib.sha256(), 0
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
            size += len(block)
    return h.hexdigest(), size


def rewritten(repo, since):
    """[(commit, time, kind, path)] of locked files edited or deleted on main, from git's own history."""
    span = f"{since}..HEAD" if since else "HEAD"
    log = git("log", "--reverse", "--no-renames", "--diff-filter=MD", "--name-status", "--format=%x01%H %cI", span, "--", "data", cwd=repo)
    out = []
    for block in log.split("\x01")[1:]:
        head, *rows = [x for x in block.split("\n") if x.strip()]
        commit, at = head.split()
        out += [(commit, at, kind, path) for kind, path in (r.split("\t", 1) for r in rows) if LOCKED.match(path)]
    return out


def record(store, repo, since, files, now):
    locked = 0
    for name in files:
        path = Path(repo) / name
        if not path.is_file():
            continue
        sha, size = sha_of(path)
        is_locked = bool(LOCKED.match(name))
        locked += is_locked
        store.add(FILES, name, now.isoformat(), {"sha256": sha, "bytes": size, **({"locked": True} if is_locked else {})})
    for commit, at, kind, path in rewritten(repo, since):
        store.add(ALERTS, f"{path}@{commit[:12]}", at, {
            "path": path, "what": "edited" if kind == "M" else "deleted", "at": at, "commit": commit,
            "before": git("rev-parse", f"{commit}^:{path}", cwd=repo, check=False), "after": git("rev-parse", f"{commit}:{path}", cwd=repo, check=False) if kind == "M" else None})
    known = store.latest(FILES)
    return {"files_hashed_this_run": len(files), "files_on_record": len(known), "locked_files": sum(bool(r.get("locked")) for r in known.values()),
            "bytes_on_record": sum(r["bytes"] for r in known.values()), "locked_records_changed": len(store.latest(ALERTS))}


def _members(folder):
    folder = Path(folder)
    for path in sorted(folder.rglob("*")):
        rel = path.relative_to(folder)
        if path.is_file() and rel.parts[0] != ".git" and rel.as_posix() != "checksums.json":
            yield rel.as_posix(), path


def seal(folder):
    rows = {}
    for name, path in _members(folder):
        sha, size = sha_of(path)
        rows[name] = {"sha256": sha, "bytes": size}
    part = Path(folder) / "checksums.json.part"
    part.write_text(json.dumps({"files": rows}, indent=0, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    os.replace(part, Path(folder) / "checksums.json")
    return rows


def verify(folder):
    """Every problem found: missing, changed or unlisted files, and lines that cannot be read."""
    folder, problems = Path(folder), []
    try:
        rows = json.loads((folder / "checksums.json").read_text(encoding="utf-8"))["files"]
    except (OSError, ValueError, KeyError):
        return ["checksums.json is missing or unreadable"]
    here = dict(_members(folder))
    problems += [f"missing: {n}" for n in rows if n not in here] + [f"not listed: {n}" for n in here if n not in rows]
    for name, row in rows.items():
        path = here.get(name)
        if path is None:
            continue
        if sha_of(path)[0] != row["sha256"]:
            problems.append(f"changed: {name}")
        elif name.endswith((".jsonl", ".jsonl.gz")):
            try:
                with (gzip.open(path, "rt", encoding="utf-8") if name.endswith(".gz") else open(path, encoding="utf-8")) as f:
                    for line in f:
                        json.loads(line)
            except (OSError, ValueError, EOFError) as why:
                problems.append(f"unreadable: {name} ({why})")
    return problems
