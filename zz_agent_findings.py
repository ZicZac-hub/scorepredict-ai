"""One plain record per job of every agent: what it read, when, what it found and what that changed.

``findings/<agent>.json`` holds the newest record of each of the agent's tasks and its own views on the open five-line
sets. ``findings/log/<day>.jsonl`` keeps a record whenever it says something new. Written by the scheduler only, after
the job, from the job's own answer. A field nobody can know is ``null`` with the reason, never a guess.
"""
from pathlib import Path
import json

from zz_agent_tools import VERSION, read, write

FOLDER = "findings"
KEEP_LOG_DAYS = 60
FIELDS = ("sources", "confidence", "observations", "recommendations", "influence", "next")


def _requests(metrics):
    """Provider requests of this job, where the task counts them."""
    for key in ("requests", "asked", "searches"):
        if type(metrics.get(key)) is int:
            return metrics[key]
    return 0


def build(task, reply, received, completed, seconds):
    out = reply.get("out") or {}
    metrics, own = out.get("metrics") or {}, out.get("finding") or {}
    failed = reply.get("fault")
    live = bool(metrics.get("live_change"))
    return {"job": task["id"], "agent": task["agent"], "task": task["kind"], "asked_by": task["from"], "version": VERSION,
            "received": task["created_at"], "started": received, "completed": completed, "seconds": seconds, "attempt": task["attempts"],
            "outcome": failed or "done", "summary": out.get("summary"), "error": reply.get("message") if failed else None,
            "issues": [i["text"] for i in reply.get("issues") or ()][:8], "requests_to_agents": [f"{r[0]}.{r[1]}" for r in reply.get("requests") or ()],
            "sources": own.get("sources") or ["saved project records"], "confidence": own.get("confidence") or "counts and checks of saved records; no estimate",
            "observations": own.get("observations") or ([out["summary"]] if out.get("summary") else []), "recommendations": own.get("recommendations") or [],
            "influence": own.get("influence") or ("changed a live record" if live else "none on a pick"), "next": own.get("next") or "at its next scheduled time",
            "provider_requests": _requests(metrics), "cost": None, "cost_note": "the providers' answers do not state a price" if _requests(metrics) else "no paid request"}


def record(base, task, reply, received, completed, seconds):
    """Save one job's record. A failure here never touches the job's own result."""
    base = Path(base) / FOLDER
    row = build(task, reply, received, completed, seconds)
    path = base / (task["agent"] + ".json")
    saved = read(path) or {"agent": task["agent"], "tasks": {}, "views": {}}
    old = saved["tasks"].get(task["kind"]) or {}
    saved["tasks"][task["kind"]] = row
    views = (reply.get("out") or {}).get("views")
    if isinstance(views, dict):
        saved["views"] = views
    write(path, saved)
    said = lambda r: [r.get(k) for k in ("outcome", "summary", "error", "issues", "recommendations", "influence")]      # noqa: E731
    if said(old) != said(row):
        log = base / "log" / (completed[:10] + ".jsonl")
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
        for extra in sorted(log.parent.glob("*.jsonl"))[:-KEEP_LOG_DAYS]:
            extra.unlink()
    return row
