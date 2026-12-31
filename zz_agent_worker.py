"""One short-lived process per job, with one active job per agent.

Only the parent owns the queue. A worker returns observations and requests,
never a replacement queue. No arbitrary command, module or URL in a task.
"""
from __future__ import annotations

import contextlib
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

from zz_agent_tools import HERE, DIR, Permanent, Unavailable, redact, time_limit, utc


def worker_env(agent, kind, env):
    allowed = {"PATH", "LANG", "LC_ALL", "TZ", "SYSTEMROOT", "VIRTUAL_ENV", "SSL_CERT_FILE",
               "REQUESTS_CA_BUNDLE", "GITHUB_REPOSITORY", "ZZ_WORLD_SHADOW", "V63_INPUT_POLICY", "V65_ENGINE", "V65_EARLY", "CLAUDE_FIRST"}
    if (agent, kind) in (("zz-data", "fetch_finals"), ("zz-data", "players")):
        allowed.add("API_FOOTBALL_KEY")
    if agent == "zz-update" and kind in ("workflows", "restart_job"):
        allowed.update(("GH_TOKEN", "GITHUB_TOKEN"))
    if (agent, kind) == ("zz-news", "search"):           # the only task that may spend on the AI accounts
        allowed.update(("GEMINI_API_KEY", "GEMINI_MODEL", "OPENAI_API_KEY", "OPENAI_MODEL"))
    return {**{k: v for k, v in env.items() if k in allowed}, "OPENBLAS_NUM_THREADS": "1",
            "OMP_NUM_THREADS": "1", "PYTHONIOENCODING": "utf-8"}


def invoke(packet, env, limit):
    task = packet["task"]
    try:
        child = subprocess.run([sys.executable, str(HERE / "zz_agent_worker.py")], cwd=HERE,
                               env=worker_env(task["agent"], task["kind"], env),
                               input=json.dumps(packet, allow_nan=False), capture_output=True, text=True,
                               timeout=limit + 5)
    except subprocess.TimeoutExpired:
        raise TimeoutError(f"worker stopped after {limit + 5}s") from None
    if child.returncode:
        raise RuntimeError(f"worker stopped with exit code {child.returncode}")
    try:
        return json.loads(child.stdout)
    except ValueError:
        raise RuntimeError("worker did not return a complete report") from None


def execute(packet):
    from zz_agents import Context
    from zz_agent_tasks import HANDLERS
    root, task, requests = Path(packet["root"]), packet["task"], []
    agent, kind = task["agent"], task["kind"]
    def ask(sender, target, work, subject, payload=None):
        requests.append([target, work, subject, payload])
        return True

    workspace = SimpleNamespace(root=root, base=root / DIR, now=utc(packet["now"]), env=dict(os.environ),
                                fixed=packet["fixed"], ask=ask, results=packet["results"], state=packet["state"])
    ctx = Context(workspace, agent, task)
    with time_limit(packet["limit"]):
        out = HANDLERS[agent, kind](ctx) or {}
    reply = {"out": out, "issues": ctx.found, "requests": requests}
    if (agent, kind) == ("zz-audit", "review"):
        reply["reviews"] = workspace.state["reviews"]
    if (agent, kind) == ("zz-update", "restart_job"):
        reply["dispatches"] = workspace.state["dispatches"]
    return reply


if __name__ == "__main__":
    try:
        with contextlib.redirect_stdout(sys.stderr):
            answer = execute(json.load(sys.stdin))
        result = json.dumps(answer, allow_nan=False)
    except Exception as exc:
        kind = "unavailable" if isinstance(exc, Unavailable) else "permanent" if isinstance(exc, Permanent) else "retry"
        result = json.dumps({"fault": kind, "message": redact(f"{type(exc).__name__}: {exc}", os.environ)})
    print(result)
