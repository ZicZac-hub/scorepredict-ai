"""The numbers on the administrator's storage page. Counted from the archive, never estimated."""
from __future__ import annotations

import json
import os
import subprocess
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .versions import REPOSITORY, git, load

#: GitHub's advice is under 1 GB; it strongly recommends staying under 5 GB and refuses files over 100 MB.
WATCH, WARN, LIMIT = 1.0, 3.0, 5.0
WANTED = (("standings", "Official league tables", "No collector asks for them. Season records worked out from the stored matches are kept instead."),
          ("managers", "Manager changes", "The line-up source has formations and players. The coach is not saved."),
          ("bench", "Substitutes on the bench", "Only the starting eleven is saved. Substitutions made during a match are in the events."))


def repository_size():
    """GitHub's own figure in bytes, or None."""
    try:
        done = subprocess.run(["gh", "api", f"repos/{REPOSITORY}"], capture_output=True, text=True, timeout=30)
        x = json.loads(done.stdout) if done.returncode == 0 else {}
        return x.get("size", 0) * 1024 or None, x.get("visibility")
    except (OSError, ValueError, subprocess.SubprocessError):
        return None, None


def tree_size(repo, ref):
    total = files = largest = 0
    for row in git("ls-tree", "-r", "-l", ref, cwd=repo).splitlines():
        size = row.split("\t")[0].split()[-1]
        if size.isdigit():
            total, files, largest = total + int(size), files + 1, max(largest, int(size))
    return {"bytes": total, "files": files, "largest_file": largest}


def growth(repo, now):
    """Bytes of new saved data per day over the last 30 days, uncompressed, from the commits on main."""
    first = (now - timedelta(days=30)).isoformat()
    log = git("log", "--no-renames", "--diff-filter=A", "--raw", "--no-abbrev", f"--since={first}", "--format=%x01%cI", "--", "data", cwd=repo)
    blobs, days = {}, Counter()
    for block in log.split("\x01")[1:]:
        head, *rows = [x for x in block.split("\n") if x]
        day = datetime.fromisoformat(head).astimezone(timezone.utc).date().isoformat()
        for r in rows:
            if r.startswith(":"):
                blobs.setdefault(r.split()[3], day)
    if blobs:
        done = subprocess.run(["git", "cat-file", "--batch-check=%(objectname) %(objectsize)"], cwd=repo, input="\n".join(blobs), text=True,
                              capture_output=True, env=dict(os.environ, GIT_NO_LAZY_FETCH="1"))
        for line in done.stdout.splitlines():
            name, _, size = line.partition(" ")
            if size.isdigit():
                days[blobs[name]] += int(size)
    return dict(sorted(days.items()))


def official_engine(repo):
    """The engine that decides undecided days now, from the release's own files. Past picks keep their own label."""
    data = Path(repo) / "data"
    try:
        switch = json.loads((data / "v65/switch.json").read_text(encoding="utf-8"))
        if switch["mode"] == "official" and (data / "zz_agents/exact_five_big/v65_registration.json").exists():
            return "V65"
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return "V63"


def count_doubles(store):
    out = {}
    for folder in sorted((store.root / "prediction-history/doubles").glob("*")):
        rows = store.latest(f"prediction-history/doubles/{folder.name}").values()
        graded = [r for r in rows if isinstance(r["five_hit"], bool) and r["role"] != "rejected candidate" and r["category"] != "revision"]
        out[folder.name] = {"frozen": len(rows), "official": sum(r["official"] for r in rows), "rejected": sum(r["role"] == "rejected candidate" for r in rows),
                            "graded": len(graded), "five_hits": sum(r["five_hit"] for r in graded)}
    return out


def build(repo, folder, summary, store, now=None):
    now, folder = now or datetime.now(timezone.utc), Path(folder)
    versions = load(repo)["versions"]
    tags = set(git("tag", "--list", "version/*", cwd=repo).splitlines())
    matches = store.latest("finished-matches/matches")
    doubles = count_doubles(store)
    singles = {d.name: len(store.latest(f"prediction-history/matches/{d.name}")) for d in sorted((folder / "prediction-history/matches").glob("*"))}
    size, visibility = repository_size()
    main, days = tree_size(repo, "HEAD"), growth(repo, now)
    archive = {"files": 0, "bytes": 0}
    for p in folder.rglob("*"):
        if p.is_file() and ".git" not in p.relative_to(folder).parts:
            archive["files"] += 1
            archive["bytes"] += p.stat().st_size
    from .integrity import verify
    problems = verify(folder)
    gb = (size or 0) / 1e9
    level = "unknown" if not size else "ok" if gb < WATCH else "watch" if gb < WARN else "warning" if gb < LIMIT else "over GitHub's recommended size"
    agents = {}
    for d in sorted((folder / "ai-agent-research").glob("*")):
        if d.is_dir() and d.name != "agents":            # that folder says who they are
            agents[d.name] = {"findings": len(store.latest(f"ai-agent-research/{d.name}/findings") or store.latest(f"ai-agent-research/{d.name}/forecasts")),
                              "tasks_done": sum(r["done"] for r in store.latest(f"ai-agent-research/{d.name}/daily-runs").values()),
                              "tasks_failed": sum(r["failed"] for r in store.latest(f"ai-agent-research/{d.name}/daily-runs").values())}
    month = [v for d, v in days.items() if d >= (now - timedelta(days=30)).date().isoformat()]
    v64 = store.latest("prediction-history/shadow/V64")
    return {
        "schema": 1, "updated_at": now.isoformat(timespec="seconds"), "source_commit": summary["source_commit"],
        "versions": {"archived": len(versions), "latest": versions[-1]["version"] if versions else None, "missing": load(repo).get("missing", []), "without_tag": [v["version"] for v in versions if v.get("tag") not in tags],
                     "revisions": sum(v.get("revisions", 0) for v in versions)},
        "matches": {"finished": len(matches), "checked_results": sum(m["verified"] for m in matches.values()),
                    "with_half_time": sum(m["half"] is not None for m in matches.values()),
                    "first": min((m["kickoff"] for m in matches.values()), default=None), "last": max((m["kickoff"] for m in matches.values()), default=None),
                    "fixtures": len(store.latest("football-data/fixtures")), "teams": len(store.latest("team-history/teams")),
                    "disagreements": len(store.latest("finished-matches/disagreements")),
                    "impossible": len(store.latest("finished-matches/impossible"))},
        "detail": {k: len(store.latest(f"football-data/{k}")) for k in ("match-stats", "player-games", "lineups", "injuries", "events", "provider-forecasts", "odds-index")},
        "predictions": {"official_engine": official_engine(repo), "unofficial_engine": official_engine(repo), "benchmarks": ["V63", "V64"], "official_doubles": sum(d["official"] for d in doubles.values()),
                        "unofficial_doubles": len(store.latest("prediction-history/unofficial-pair")), "v64_records": len(v64),
                        "by_engine": doubles, "single_matches": singles, "single_matches_total": sum(singles.values()),
                        "recalculations": sum(len(store.latest(f"prediction-history/recalculations/{d.name}")) for d in (folder / "prediction-history/recalculations").glob("*"))},
        "agents": agents,
        "storage": {"github_bytes": size, "visibility": visibility, "level": level, "watch_gb": WATCH, "warning_gb": WARN, "limit_gb": LIMIT,
                    "main_uncompressed": main, "archive": archive, "new_data_by_day": dict(list(days.items())[-30:]),
                    "average_per_day": round(sum(month) / len(month)) if month else None, "last_30_days": sum(month)},
        "integrity": {"archive_files_checked": archive["files"], "problems": problems[:20], "problem_count": len(problems), **summary["integrity"]},
        "missing_data": [{"what": w, "why": why} for _, w, why in WANTED], "not_available": summary["not_stored"],
        "could_not_read": summary["could_not_read_total"],
        "windows_backup": {"reported": False, "note": "The PC never sends anything to GitHub, so its last backup can only be seen on the PC (Backup-Logs)."},
    }
