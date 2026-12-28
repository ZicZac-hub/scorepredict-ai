"""zz-update's check of the V65 release: files, activation, fresh work by every agent and the state of the outside services.

It reads and reports. A rollback is a person's decision: set ``data/v65/switch.json`` to off, or the repository
variable ``V65_ENGINE`` to off. The next undecided day then goes to V63. Saved decisions stay either way.
"""
from datetime import timedelta
from pathlib import Path

from zz_agent_tools import AGENTS, BIG_FIVE_DIR, DIR, HERE, SCHEDULE, read, utc

SERVICES = ("openai", "gemini", "claude", "grok", "deepseek", "mistral", "groqcloud", "cohere", "perplexity", "qwen")
NEW = ("zz-tactics", "zz-market", "zz-critic")


def services(root):
    """What each outside service last did in the forecast panel. The news search and the website adviser are listed apart."""
    panel, news, adviser = (read(Path(root) / p) or {} for p in ("llm_research/status.json", f"{DIR}/results.json", f"{DIR}/claude_website.json"))
    out = {}
    for name in SERVICES:
        s = (panel.get("services") or {}).get(name) or {}
        missing = (panel.get("missing_provider_configuration") or {}).get(name)
        error = (s.get("error") or {}).get("reason")
        out[name] = {"state": "not configured" if missing else "failing" if error else "working" if s.get("last_success") else "not asked yet",
                     "last_answer": s.get("last_success"), "reason": error, "missing": missing, "retry_at": s.get("retry_at")}
    search = ((news.get("zz-news.search") or {}).get("metrics") or {}).get("services") or {}
    return {"forecasts": out, "news_search": search, "website_adviser": {k: adviser.get(k) for k in ("status", "state", "checked_at", "at", "reason") if adviser.get(k) is not None}}


def check(ctx):
    import v65_double as v65
    root, now, folder = ctx.root, ctx.now, Path(ctx.root) / DIR / BIG_FIVE_DIR
    on, problems = v65.enabled(root, ctx.env), []
    try:
        w = v65.weights(root)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        w = None
        problems.append(f"weights: {exc}")
    try:
        reg = v65.registration(folder)
    except (ValueError, OSError) as exc:
        reg = None
        problems.append(f"registration: {exc}")
    for text in problems if on else ():
        ctx.issue("v65_release", text.split(":")[0], f"The V65 release has a problem with its {text}", "zz-update", "fail")
    slowest = {a: max(every for b, _, every, _, _ in SCHEDULE if b == a) for a in AGENTS}
    late = []
    for agent in NEW if reg else ():
        kind = next(k for a, k, *_ in SCHEDULE if a == agent)
        last = ctx.result(agent, kind).get("at") or reg["started"]
        if now - utc(last) > timedelta(minutes=slowest[agent] + 30):
            late.append(agent)
            ctx.issue("agent_late", agent, f"{AGENTS[agent]} has not finished its work for {round((now - utc(last)).total_seconds()/60)} minutes", agent)
            ctx.ask(agent, kind, "Overdue work after the release")
    decided = sorted(p.stem for p in (folder / "decisions").glob("*.json") if (read(p) or {}).get("prediction_engine") == "V65")
    preview = read(folder / v65.PREVIEW) or {}
    outside = services(root)
    working = [k for k, v in outside["forecasts"].items() if v["state"] == "working"]
    state = "off" if not on else "problem" if problems else "active" if reg else "registers on the next pick check"
    return {"summary": f"Combined engine {state}" + (f", {len(late)} agents late" if late else "") + f"; {len(working)} of {len(SERVICES)} outside forecast services answer",
            "metrics": {"state": state, "started": reg and reg["started"], "from_day": v65.FIRST, "form": w and w["form"], "weights": w and w["weights"], "mode": w and w["mode"],
                        "weights_sha256": w and w["record_sha256"], "decided_days": decided, "preview": {k: preview.get(k) for k in ("day", "as_of", "expires", "state")},
                        "late": late, "problems": problems, "services": outside, "revision": _revision(), "research_only": True, "live_change": False},
            "finding": {"sources": ["release files", "the agents' own records", "the forecast panel's status"], "confidence": "exact", "observations": [state, *problems],
                        "recommendations": ["Set V65_ENGINE to off if a problem stays open"] if problems else [], "influence": "none", "next": "in 15 minutes"}}


def _revision():
    import subprocess
    try:
        got = subprocess.run(["git", "log", "-1", "--format=%H", "--", "v65_double.py"], cwd=HERE, capture_output=True, text=True, timeout=10)
        return got.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None
