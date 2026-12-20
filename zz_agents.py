"""Six agents over the existing engine: one persistent task queue, real execution records only.

The agents are ordinary programs that run fixed checks on saved records. They are not language
models, they never make or change a prediction, and none of them can put a model live.

    zz-data    freshness, coverage, allowance; fetches finals that are overdue
    zz-scores  scores every frozen grid on the same games: bookmakers, earlier model, live model
    zz-pairs   the one official exact-five pick: exactly five lines, two matches, locked in time
    zz-audit   re-derives every result from raw files, guards frozen records, reviews proposals
    zz-design  builds the website's data and checks it
    zz-update  scheduled jobs, saved-file integrity, deployed code; restarts a stalled collector

``data/zz_agents`` holds everything: ``state.json`` (agents, issues, messages, reviews),
``queue.json`` (open and recent tasks), ``results.json`` (newest result of each task),
``frozen.json`` (first-seen fingerprint of every frozen pick) and ``runs/<UTC day>.jsonl``.

The live loop runs ``--tick`` every cycle. ``.github/workflows/zz-agents.yml`` runs the same tick
only when the loop has gone quiet. A status is always derived from those records, never asserted.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
import sys
import tempfile
import time

from zz_agent_tasks import HANDLERS
from zz_agent_tools import (AGENTS, BACKOFF_MINUTES, DIR, HERE, KEEP_CLOSED, KEEP_LOG_DAYS, KEEP_MESSAGES,
                            MAX_ATTEMPTS, PUBLISH_LAG, REPEAT_AFTER, SCHEDULE, TIMEOUTS, VERSION, Permanent,
                            Unavailable, read, redact, time_limit, utc, write)


# ------------------------------------------------------------------------------------ orchestrator

class Context:
    """What one task may do: read the saved data, ask another agent, report issues."""

    def __init__(self, orch, agent, task):
        self.o, self.agent, self.task = orch, agent, task
        self.root, self.now, self.env, self.payload = orch.root, orch.now, orch.env, task.get("payload") or {}
        self.base = self.root / "v47_pro_five"
        self.found = []

    def ask(self, agent, kind, subject, payload=None):
        return self.o.ask(self.agent, agent, kind, subject, payload)

    def issue(self, code, subject, text, owner, level="warn"):
        """Something is wrong now. It stays open until the same check no longer finds it."""
        self.found.append({"code": code, "subject": str(subject), "text": text, "owner": owner, "level": level})

    def result(self, agent, kind):
        return self.o.results.get(f"{agent}.{kind}") or {}


class Orchestrator:
    def __init__(self, root=None, now=None, env=None, handlers=None, schedule=SCHEDULE, executor="manual"):
        self.root = Path(root or HERE / "data")
        self.base = self.root / DIR
        self.fixed = now is not None
        self.now = utc(now or datetime.now(timezone.utc))
        self.env = dict(os.environ if env is None else env)
        self.handlers = HANDLERS if handlers is None else handlers
        self.schedule, self.executor = schedule, executor
        self.load()

    def load(self):
        self.state = read(self.base / "state.json") or {"version": VERSION, "agents": {}, "slots": {}, "issues": {},
                                                        "messages": [], "reviews": [], "dispatches": []}
        self.queue = read(self.base / "queue.json") or {"open": [], "closed": [], "next": 1}
        self.results = read(self.base / "results.json") or {}
        for name in AGENTS:
            self.state["agents"].setdefault(name, {"completed": 0, "failed": 0, "unavailable": 0})

    def save(self):
        self.state["version"] = VERSION
        write(self.base / "state.json", self.state)
        write(self.base / "queue.json", self.queue)
        write(self.base / "results.json", self.results)

    def clock(self):
        if not self.fixed:
            self.now = datetime.now(timezone.utc)
        return self.now

    def log(self, **row):
        path = self.base / "runs" / f"{self.now.date().isoformat()}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")

    # ---- queue

    def add(self, agent, kind, *, key, sender="schedule", payload=None, subject=None):
        if agent not in AGENTS or (agent, kind) not in self.handlers:
            raise Permanent(f"unknown task {agent}.{kind}")
        for task in self.queue["open"]:
            if task["key"] == key:
                return task                      # already waiting: never run twice
        task = {"id": self.queue["next"], "agent": agent, "kind": kind, "key": key, "from": sender,
                "subject": subject, "payload": payload or {}, "status": "queued", "attempts": 0,
                "created_at": self.now.isoformat(), "not_before": self.now.isoformat()}
        self.queue["next"] += 1
        self.queue["open"].append(task)
        return task

    def ask(self, sender, agent, kind, subject, payload=None):
        key = f"{sender}>{agent}.{kind}:{subject}"
        for old in reversed(self.queue["closed"]):
            if old["key"] == key and self.now - utc(old["finished_at"]) < REPEAT_AFTER:
                return None                      # answered recently
        return self.add(agent, kind, key=key, sender=sender, subject=str(subject), payload=payload)

    def schedule_due(self):
        minute = int(self.now.timestamp() // 60)
        for agent, kind, every, offset, _ in self.schedule:
            name, slot = f"{agent}.{kind}", (minute - offset) // every
            if self.state["slots"].get(name) == slot:
                continue                         # this period's run already exists
            self.state["slots"][name] = slot
            self.add(agent, kind, key=f"schedule:{name}")

    def recover_abandoned(self):
        """A task whose job died while running goes back in the queue, with the attempt counted."""
        for task in list(self.queue["open"]):
            if task["status"] == "running" and utc(task["lease_until"]) <= self.now:
                self.close_attempt(task, "failed", error="the job running it stopped", recoverable=True)

    def close_attempt(self, task, outcome, *, error=None, recoverable=False, summary=None, seconds=None):
        agent, now = self.state["agents"][task["agent"]], self.now.isoformat()
        agent["last_heartbeat"] = now
        task.pop("lease_until", None)
        if outcome == "failed":
            task["error"] = error
            agent["last_failure"], agent["last_error"] = now, error
            agent["last_failed_task"] = task["kind"]
            if recoverable and task["attempts"] < MAX_ATTEMPTS:
                wait = BACKOFF_MINUTES[min(task["attempts"], len(BACKOFF_MINUTES)) - 1]
                task.update(status="queued", not_before=(self.now + timedelta(minutes=wait)).isoformat())
                self.log(at=now, agent=task["agent"], task=task["kind"], id=task["id"], outcome="retry",
                         attempt=task["attempts"], error=error, executor=self.executor)
                return
            agent["failed"] += 1
        elif outcome == "done":
            agent["completed"] += 1
            agent["last_success"], agent["last_result"] = now, summary
            if agent.get("last_failed_task") == task["kind"]:
                agent["last_failed_task"] = None
            task.pop("error", None)
        else:
            agent["unavailable"] += 1
            agent["last_unavailable"], agent["last_unavailable_why"] = now, error
            task["error"] = error
        task.update(status=outcome, finished_at=now, summary=summary)
        self.queue["open"].remove(task)
        self.queue["closed"] = (self.queue["closed"] + [task])[-KEEP_CLOSED:]
        if task["from"] != "schedule":
            self.state["messages"] = (self.state["messages"] + [{
                "at": now, "from": task["from"], "to": task["agent"], "about": task.get("subject"),
                "task": task["kind"], "outcome": outcome, "answer": summary or error}])[-KEEP_MESSAGES:]
        self.log(at=now, agent=task["agent"], task=task["kind"], id=task["id"], outcome=outcome,
                 attempt=task["attempts"], seconds=seconds, error=error, summary=summary,
                 asked_by=task["from"], executor=self.executor)

    def run_one(self, task):
        agent, limit = task["agent"], TIMEOUTS.get((task["agent"], task["kind"]), 60)
        started, t0 = self.clock(), time.monotonic()
        task.update(status="running", attempts=task["attempts"] + 1, started_at=started.isoformat(),
                    lease_until=(started + timedelta(seconds=limit + 60)).isoformat())
        self.state["agents"][agent].update(last_heartbeat=started.isoformat(), current_task=task["kind"])
        self.save()                              # the claim is on disk before the work starts
        ctx = Context(self, agent, task)
        try:
            with time_limit(limit):
                out = self.handlers[(agent, task["kind"])](ctx) or {}
            spent = round(time.monotonic() - t0, 2)
            self.clock()
            name = f"{agent}.{task['kind']}"
            self.results[name] = {"at": self.now.isoformat(), "summary": out.get("summary"),
                                  "metrics": out.get("metrics") or {}, "seconds": spent}
            self.track_issues(name, ctx.found)
            self.close_attempt(task, "done", summary=out.get("summary"), seconds=spent)
        except Unavailable as exc:
            self.clock()
            self.close_attempt(task, "unavailable", error=redact(exc, self.env))
        except Exception as exc:  # noqa: BLE001  one agent's failure never stops the others
            self.clock()
            self.close_attempt(task, "failed", error=redact(f"{type(exc).__name__}: {exc}", self.env),
                               recoverable=not isinstance(exc, Permanent), seconds=round(time.monotonic() - t0, 2))
        finally:
            self.state["agents"][agent]["current_task"] = None
            self.save()

    def track_issues(self, source, found):
        issues, seen, now = self.state["issues"], set(), self.now.isoformat()
        for item in found:
            key = f"{source}|{item['code']}|{item['subject']}"
            seen.add(key)
            old = issues.get(key)
            if not old or old["status"] == "resolved":
                old = issues[key] = {"first_seen": now, "source": source}
            old.update(item, status="open", last_seen=now)
        for key, item in list(issues.items()):
            if item["source"] == source and item["status"] == "open" and key not in seen:
                item.update(status="resolved", resolved_at=now)
            elif item["status"] == "resolved" and self.now - utc(item["resolved_at"]) > timedelta(days=7):
                del issues[key]

    def tick(self, *, budget=120, only=None):
        """One pass: plan what is due, then work through the queue inside the time budget."""
        lock = Path(tempfile.gettempdir()) / f"zz_agents_{hashlib.sha256(str(self.base.resolve()).encode()).hexdigest()[:16]}.lock"
        with lock.open("w") as handle:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                return {"ran": 0, "skipped": "another tick is running"}
            self.load()
            self.clock()
            self.recover_abandoned()
            self.schedule_due()
            t0, ran = time.monotonic(), []
            while time.monotonic() - t0 < budget and len(ran) < 30:
                ready = [t for t in self.queue["open"] if t["status"] == "queued" and utc(t["not_before"]) <= self.now
                         and (only is None or t["agent"] == only)]
                if not ready:
                    break
                task = min(ready, key=lambda t: (t["from"] == "schedule", t["id"]))
                self.run_one(task)
                ran.append((task["agent"], task["kind"], task["status"]))
            self.clock()
            self.state["orchestrator"] = {"last_tick": self.now.isoformat(), "executor": self.executor,
                                          "seconds": round(time.monotonic() - t0, 1), "ran": len(ran),
                                          "left": len(self.queue["open"])}
            for old in sorted((self.base / "runs").glob("*.jsonl"))[:-KEEP_LOG_DAYS]:
                old.unlink()
            self.save()
            return {"ran": len(ran), "tasks": ran, "left": len(self.queue["open"])}


# ------------------------------------------------------------------------------------ control centre

def next_run(agent, state, now):
    times = []
    for name, kind, every, offset, _ in SCHEDULE:
        if name == agent:
            slot = (int(now.timestamp() // 60) - offset) // every
            due = slot if state.get("slots", {}).get(f"{name}.{kind}") != slot else slot + 1
            times.append(datetime.fromtimestamp((due * every + offset) * 60, timezone.utc))
    return max(min(times), now) if times else None


def status_of(agent, state, queue, now):
    """running / completed / idle / failed / offline, from execution records alone."""
    row = state.get("agents", {}).get(agent) or {}
    if not row.get("last_success") and not row.get("last_failure"):
        return "offline"                         # no evidence that it ever ran
    for task in queue.get("open", []):
        if task["agent"] == agent and task["status"] == "running" and utc(task["lease_until"]) > now:
            return "running"
    every = min(e for a, _, e, _, _ in SCHEDULE if a == agent)
    if now - utc(row["last_heartbeat"]) > timedelta(minutes=2 * every) + PUBLISH_LAG:
        return "offline"
    if row.get("last_failed_task") and (not row.get("last_success") or utc(row["last_failure"]) >= utc(row["last_success"])
                                        or any(t["agent"] == agent and t.get("error") for t in queue.get("open", []))):
        return "failed"
    return "completed" if now - utc(row["last_success"]) <= timedelta(minutes=15) else "idle"


def plain(value):
    """Engine names such as V52 stay in GitHub: the website shows none outside its records pages."""
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [plain(v) for v in value]
    return re.sub(r"\b[vV]\d{1,2}(?:[._]\d+)*\w*", "engine", value) if isinstance(value, str) else value


def control_centre(root, now=None):
    """Everything the website's agents page shows. Read-only."""
    base, now = Path(root) / DIR, utc(now or datetime.now(timezone.utc))
    state, queue = read(base / "state.json"), read(base / "queue.json") or {"open": [], "closed": []}
    results = read(base / "results.json") or {}
    if not state:
        return {"available": False, "agents": [{"id": a, "name": n, "status": "offline"} for a, n in AGENTS.items()]}
    agents = []
    for agent, name in AGENTS.items():
        row, due = state["agents"].get(agent) or {}, next_run(agent, state, now)
        agents.append({"id": agent, "name": name, "status": status_of(agent, state, queue, now),
                       "heartbeat": row.get("last_heartbeat"), "last_success": row.get("last_success"),
                       "next_run": due.replace(microsecond=0).isoformat() if due else None,
                       "task": row.get("current_task"), "last_result": row.get("last_result"),
                       "completed": row.get("completed", 0), "failed": row.get("failed", 0),
                       "not_run": row.get("unavailable", 0),
                       "problem": row.get("last_error") if row.get("last_failed_task") else None,
                       "problem_at": row.get("last_failure") if row.get("last_failed_task") else None,
                       "waiting": sum(t["agent"] == agent for t in queue["open"])})
    metric = lambda name: (results.get(name) or {}).get("metrics") or {}  # noqa: E731
    issues = sorted((i for i in state["issues"].values() if i["status"] == "open"),
                    key=lambda i: (i["level"] != "fail", i["first_seen"]))
    return plain({"available": True, "agents": agents, "last_tick": (state.get("orchestrator") or {}).get("last_tick"),
            "issues": [{k: i[k] for k in ("text", "owner", "level", "first_seen")} for i in issues[:12]],
            "messages": state["messages"][-8:][::-1], "api": metric("zz-data.freshness").get("allowance"),
            "accuracy": metric("zz-audit.accuracy").get("rates"),
            "research": metric("zz-scores.compare_models").get("website"),
            "deployment": metric("zz-update.deployment") or None, "code": metric("zz-update.integrity").get("code"),
            "reviews": state["reviews"][-5:][::-1],
            "improvements": [r for r in state["reviews"] if r["decision"] == "supported"][-5:]})


# ------------------------------------------------------------------------------------ command line

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--tick", action="store_true", help="run everything that is due")
    p.add_argument("--agent", choices=tuple(AGENTS), help="run this agent's tasks now")
    p.add_argument("--if-stale", type=int, metavar="MIN", help="do nothing when the last tick is newer than this")
    p.add_argument("--budget", type=int, default=120)
    p.add_argument("--executor", default="manual")
    p.add_argument("--root", default=str(HERE / "data"))
    p.add_argument("--status", action="store_true")
    args = p.parse_args(argv)
    if args.status:
        print(json.dumps(control_centre(args.root), indent=1, ensure_ascii=False))
        return 0
    orch = Orchestrator(args.root, executor=args.executor)
    if args.if_stale is not None:
        last = (orch.state.get("orchestrator") or {}).get("last_tick")
        if last and orch.now - utc(last) < timedelta(minutes=args.if_stale):
            print(json.dumps({"ran": 0, "skipped": "the live loop is running the agents", "last_tick": last}))
            return 0
    if args.agent:
        for agent, kind, *_ in SCHEDULE:
            if agent == args.agent:
                orch.add(agent, kind, key=f"schedule:{agent}.{kind}")
        orch.save()
    print(json.dumps(orch.tick(budget=args.budget, only=args.agent)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
