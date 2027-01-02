"""Ten independent workers and a single durable publisher for the Agents page.

Each role has its own work, timeout, retry state, observations and permitted tools.
Only the scheduler commits queue transitions. Research stays in data/zz_agents.
"""
from __future__ import annotations

import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from copy import deepcopy
import fcntl
import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

from zz_agent_tasks import HANDLERS
from zz_agent_findings import record as record_finding
from zz_agent_learning import observe
from zz_agent_tools import (AGENTS, BACKOFF_MINUTES, BIG_FIVE_WAKE_GAP, DIR, HERE, KEEP_CLOSED, KEEP_LOG_DAYS, KEEP_MESSAGES,
                            FIVE_TASKS, MAX_ATTEMPTS, PUBLISH_LAG, REPEAT_AFTER, SCHEDULE, TIMEOUTS, VERSION, Permanent,
                            Unavailable, big_five_window_open, read, redact, time_limit, utc, write)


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
        if kind in ("fetch_finals", "restart_job"):
            key = f"recovery:{agent}.{kind}:{subject}"
        for old in reversed(self.queue["closed"]):
            if old["key"] == key and self.now - utc(old["finished_at"]) < REPEAT_AFTER:
                return None                      # answered recently
        return self.add(agent, kind, key=key, sender=sender, subject=str(subject), payload=payload)

    def schedule_due(self, only=None, force=False):
        minute = int(self.now.timestamp() // 60)
        for agent, kind, every, offset, _ in self.schedule:
            if only and agent != only:
                continue
            name, slot = f"{agent}.{kind}", (minute - offset) // every
            if not force and self.state["slots"].get(name) == slot:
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
        agent["current_task"] = None
        problems = agent.setdefault("problems", {})
        if outcome == "done":
            problems.pop(task["kind"], None)
        else:
            problems[task["kind"]] = {"at": now, "reason": error, "outcome": outcome}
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
        # Kept apart: the many scheduled checks must not push out the answers ``ask`` looks up.
        closed = self.queue["closed"] + [task]
        self.queue["closed"] = sorted([t for t in closed if t["from"] == "schedule"][-KEEP_CLOSED:]
                                      + [t for t in closed if t["from"] != "schedule"][-KEEP_CLOSED:], key=lambda t: t["finished_at"])
        if task["from"] != "schedule":
            self.state["messages"] = (self.state["messages"] + [{
                "at": now, "from": task["from"], "to": task["agent"], "about": task.get("subject"),
                "task": task["kind"], "outcome": outcome, "answer": summary or error}])[-KEEP_MESSAGES:]
        self.log(at=now, agent=task["agent"], task=task["kind"], id=task["id"], outcome=outcome,
                 attempt=task["attempts"], seconds=seconds, error=error, summary=summary,
                 asked_by=task["from"], executor=self.executor)

    def claim(self, task):
        name = task["agent"]
        limit = TIMEOUTS.get((name, task["kind"]), 60)
        started = self.clock()
        task.update(status="running", attempts=task["attempts"] + 1, started_at=started.isoformat(),
                    lease_until=(started + timedelta(seconds=limit + 60)).isoformat())
        self.state["agents"][name].update(last_heartbeat=started.isoformat(), current_task=task["kind"])
        self.save()
        return time.monotonic(), limit

    def finish(self, task, started, reply):
        self.clock()
        agent, kind = task["agent"], task["kind"]
        name, spent = f"{agent}.{kind}", round(time.monotonic() - started, 2)
        if reply.get("fault"):
            self.close_attempt(task, "unavailable" if reply["fault"] == "unavailable" else "failed",
                               error=redact(reply["message"], self.env), recoverable=reply["fault"] == "retry",
                               seconds=spent)
        else:
            for target, work, subject, payload in reply.get("requests", []):
                self.ask(agent, target, work, subject, payload)
            for key in ("reviews", "dispatches"):
                if key in reply:
                    self.state[key] = reply[key]
            out = reply["out"]
            self.results[name] = {"at": self.now.isoformat(), "summary": out.get("summary"),
                                  "metrics": out.get("metrics") or {}, "seconds": spent}
            observe(name, out.get("metrics") or {}, self.state, self.now.isoformat(), self.ask)
            self.track_issues(name, reply["issues"])
            self.close_attempt(task, "done", summary=out.get("summary"), seconds=spent)
        try:
            record_finding(self.base, task, {**reply, "message": redact(reply.get("message") or "", self.env)}, task["started_at"], self.now.isoformat(), spent)
        except (OSError, KeyError, TypeError, ValueError) as exc:
            self.log(at=self.now.isoformat(), agent=agent, task=kind, id=task["id"], outcome="unrecorded", error=type(exc).__name__, executor=self.executor)
        self.save()

    def run_one(self, task):
        """In-process adapter for injected handlers in unit tests."""
        started, limit = self.claim(task)
        ctx = Context(self, task["agent"], task)
        try:
            with time_limit(limit):
                out = self.handlers[(task["agent"], task["kind"])](ctx) or {}
            reply = {"out": out, "issues": ctx.found}
        except Exception as exc:
            fault = "unavailable" if isinstance(exc, Unavailable) else "permanent" if isinstance(exc, Permanent) else "retry"
            reply = {"fault": fault, "message": f"{type(exc).__name__}: {exc}"}
        self.finish(task, started, reply)

    def run_workers(self, only, deadline):
        """A blocked agent never holds a worker needed by another agent."""
        from zz_agent_worker import invoke
        futures, ran = {}, []
        with ThreadPoolExecutor(max_workers=len(AGENTS)) as pool:
            while True:
                self.clock()
                busy = {t["agent"] for t in self.queue["open"] if t["status"] == "running"}
                for task in self.ready(only):
                    if time.monotonic() >= deadline or len(ran) + len(futures) >= 45:
                        break
                    agent = task["agent"]
                    if agent in busy:
                        continue
                    busy.add(agent)
                    started, limit = self.claim(task)
                    packet = deepcopy({"task": task, "now": self.now.isoformat(), "fixed": self.fixed,
                                       "root": str(self.root.resolve()), "limit": limit, "results": self.results,
                                       "state": {k: self.state[k] for k in ("reviews", "dispatches")}})
                    future = pool.submit(invoke, packet, self.env, limit)
                    futures[future] = task, started
                if not futures:
                    break
                for future in wait(futures, return_when=FIRST_COMPLETED).done:
                    task, started = futures.pop(future)
                    try:
                        reply = future.result()
                    except Exception as exc:
                        reply = {"fault": "retry", "message": f"{type(exc).__name__}: {exc}"}
                    self.finish(task, started, reply)
                    ran.append((task["agent"], task["kind"], task["status"]))
        return ran

    def ready(self, only):
        return sorted((t for t in self.queue["open"] if t["status"] == "queued"
                       and utc(t["not_before"]) <= self.now and (only is None or t["agent"] == only)),
                      key=lambda t: (t["from"] == "schedule", t["id"]))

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

    def tick(self, *, budget=120, only=None, force=False, independent=False, also=()):
        """One pass: plan what is due and ``also`` these tasks, then work through the queue inside the budget."""
        lock = Path(tempfile.gettempdir()) / f"zz_agents_{hashlib.sha256(str(self.base.resolve()).encode()).hexdigest()[:16]}.lock"
        with lock.open("w") as handle:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                return {"ran": 0, "skipped": "another tick is running"}
            self.load()
            self.clock()
            self.recover_abandoned()
            self.schedule_due(only, force)
            for agent, kind in also:
                self.add(agent, kind, key=f"schedule:{agent}.{kind}")
            t0, ran = time.monotonic(), []
            if independent:
                ran = self.run_workers(only, t0 + budget)
            else:
                while time.monotonic() - t0 < budget and len(ran) < 45:
                    ready = self.ready(only)
                    if not ready:
                        break
                    task = ready[0]
                    self.run_one(task)
                    ran.append((task["agent"], task["kind"], task["status"]))
            self.clock()
            self.state["orchestrator"] = {"last_tick": self.now.isoformat(), "executor": self.executor,
                                          "independent": independent, "seconds": round(time.monotonic() - t0, 1),
                                          "agents": sorted({a for a, _, _ in ran}), "ran": len(ran),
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


GONE = timedelta(hours=2)          # this long after a worker went stale it counts as disconnected


def status_of(agent, state, queue, now):
    """running / completed / idle / failed / stale / offline, from execution records alone."""
    row = state.get("agents", {}).get(agent) or {}
    for task in queue.get("open", []):
        if task["agent"] == agent and task["status"] == "running" and utc(task["lease_until"]) > now:
            return "running"
    if not row.get("last_heartbeat"):
        return "offline"
    # Research deadlines are monitored individually. A fast secondary study
    # must not shorten the agent's pre-existing service heartbeat window.
    every = min(e for a, k, e, _, _ in SCHEDULE if a == agent and k != FIVE_TASKS.get(a, ("",))[0])
    late = now - utc(row["last_heartbeat"]) - timedelta(minutes=2 * every) - PUBLISH_LAG
    if late > timedelta(0):
        return "offline" if late > GONE else "stale"
    if row.get("problems"):
        return "failed" if any(r["outcome"] == "failed" for r in row["problems"].values()) else "unavailable"
    if row.get("last_failed_task") and (not row.get("last_success") or utc(row["last_failure"]) >= utc(row["last_success"])
                                        or any(t["agent"] == agent and t.get("error") for t in queue.get("open", []))):
        return "failed"
    if not row.get("last_success"):
        return "offline"
    return "completed" if now - utc(row["last_success"]) <= timedelta(minutes=15) else "idle"


def in_words(reason):
    """A code fault such as "KeyError: 'x'" means nothing to a visitor. The status still says the check
    failed, and the exact error stays in the agents' records on GitHub."""
    found = re.match(r"([A-Za-z_]+)(Error|Exception|Timeout)\b:?\s*(.*)", str(reason or ""))
    if not found:
        return reason
    if found.group(1) in ("Runtime", "Value") and " " in found.group(3):
        return found.group(3)                       # written by us, already a sentence
    return "One check stopped on a fault in the code. It will run again."


def _shadow_summary(detail):
    """Old shadow reports stored only the first 190 characters of a dictionary."""
    if "'errors': " in detail and not re.search(r"'errors': (?:None|\{\})(?=[,}])", detail):
        return "Collection needs review"
    counts = re.match(r"\{'raw_dates': (\d+), 'fixtures': (\d+),", detail)
    if counts:
        return f"{counts[2]} fixtures across {counts[1]} dates"
    if detail.startswith("{'locked': True,"):
        return "Daily lock saved"
    if detail.startswith("{'locked': False,"):
        return "Daily lock pending"
    if detail.startswith("{'state': 'scanned',"):
        return "Scan recorded"
    return "See Agent Status for details"


def plain(value):
    """Engine names such as V52 stay in GitHub: the website shows none outside its records pages."""
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [plain(v) for v in value]
    if not isinstance(value, str):
        return value
    if value.startswith("V66 shadow · {"):
        return "Shadow research · " + _shadow_summary(value.removeprefix("V66 shadow · "))
    value = re.sub(r"\b[vV]\d{1,2}(?:[._]\d+)*\w*", "engine", value)
    # Stored settlement and daily pick summaries also appear in agent replies.
    value = value.replace("includes challenger days", "includes days tested for comparison")
    return value.replace("engine challenger", "Comparison model")


def unversioned(value):
    """The same report with ``blend`` and ``match`` in its field names instead of engine versions. ``plain``
    cleans texts only, so the first V63 report put version names in the page's data (23 Dec 2026)."""
    if isinstance(value, dict):
        return {k.replace("v63", "blend").replace("v64", "shadow").replace("v58", "match"): unversioned(v) for k, v in value.items()}
    return [unversioned(v) for v in value] if isinstance(value, list) else value


def match_research(root, now):
    from zz_agent_matches import shown
    return shown(root, now)


def misses_view(m):
    from zz_agent_diagnosis import WORDS
    return None if not m.get("rows") else {**m, "rows": [{**r, "words": WORDS.get(r["reason"])} for r in m.get("rows", [])]}


def tests_view(m):
    """The forward tests without their list of replayed doubles (the audit keeps those)."""
    return None if not m.get("games") else {**m, "policies": [{k: v for k, v in p.items() if k != "picks"} for p in m.get("policies", [])]}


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
        problem = max((row.get("problems") or {}).values(), key=lambda r: r["at"], default={})
        learning = {k: v for k, v in row.get("learning", {}).items() if k != "samples"}
        learning["samples"] = len(row.get("learning", {}).get("samples", []))
        study_task = results.get(agent + "." + FIVE_TASKS.get(agent, ("search",))[0]) or {}
        check = (study_task.get("metrics") or {}).get("engine_check") or {}
        agents.append({"comparison": check.get("summary"), "comparison_at": check.get("as_of"),
                       "study_check": study_task.get("summary") if agent in FIVE_TASKS else None, "study_at": study_task.get("at"),
                       "learning": learning, "id": agent, "name": name, "status": status_of(agent, state, queue, now),
                       "heartbeat": row.get("last_heartbeat"), "last_success": row.get("last_success"),
                       "next_run": due.replace(microsecond=0).isoformat() if due else None,
                       "task": row.get("current_task"), "last_result": row.get("last_result"),
                       "completed": row.get("completed", 0), "failed": row.get("failed", 0),
                       "not_run": row.get("unavailable", 0),
                       "problem": in_words(problem.get("reason") or (row.get("last_error") if row.get("last_failed_task") else None)),
                       "problem_at": problem.get("at") or (row.get("last_failure") if row.get("last_failed_task") else None),
                       "waiting": sum(t["agent"] == agent for t in queue["open"])})
    metric = lambda name: (results.get(name) or {}).get("metrics") or {}  # noqa: E731
    issues = sorted((i for i in state["issues"].values() if i["status"] == "open"),
                    key=lambda i: (i["level"] != "fail", i["first_seen"]))
    fit, pairs = metric("zz-scores.fit"), metric("zz-pairs.study")
    study = metric("zz-pairs.five_select")
    training = metric("zz-scores.five_fit")
    return plain({"available": True, "agents": agents,
            "comparison": (metric("zz-audit.five_results").get("engine_check") or {}).get("scoreboard"),
            # The blend's own record against the match model goes on, whichever engine issues the pick.
            "five_study": {"engine": "Blended model" if study.get("official_engine") in ("V63", "V65") else None,
                           "reference_engine": "Match model" if study.get("reference_engine") in ("V58", "V63") else None,
                           "current": "Combined engine" if study.get("official_engine") == "V65" else None,
                           "from_day": study.get("v65_from_day") or study.get("v63_from_day"),
                           "preview": study.get("v63_preview"), "slates": study.get("slates", []), "started": study.get("started"),
                           "checked": (results.get("zz-pairs.five_select") or {}).get("at"),
                           "results": unversioned(metric("zz-audit.five_results")),
                           "training": {k: training.get(k) for k in ("pairs", "days", "validation_pairs",
                                                                     "wins", "baseline")}} if study else None,
            "independent": bool((state.get("orchestrator") or {}).get("independent")),
            "fit": {k: fit.get(k) for k in ("games", "validation_games", "validation_days", "gain", "status")} if fit else None,
            "unofficial": metric("zz-audit.misses").get("unofficial"),
            "misses": misses_view({k: v for k, v in metric("zz-audit.misses").items() if k != "unofficial"}), "tests": tests_view(metric("zz-scores.ideas")),
            "named_pair": metric("zz-data.five_inputs").get("named_pair"), "matches": match_research(root, now),
            "pair_study": {"official": pairs.get("official"), "recent": pairs.get("recent", [])} if pairs else None,
            "trials": metric("zz-audit.trials") or None,
            "trial_status": metric("zz-pairs.daily_pick").get("trial"), "last_tick": (state.get("orchestrator") or {}).get("last_tick"),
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
    p.add_argument("--start-all", action="store_true", help="run all ten on release, including already filled slots")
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
    if args.executor == "live-loop":
        # The old shell may remain resident for five hours after a release.
        # It may only wake the new publisher, never race it or change the queue.
        last = (orch.state.get("orchestrator") or {}).get("last_tick")
        # While a V57 big-league pick may be due (kickoff 20-50 minutes away), wake every
        # few minutes so a run falls inside the 20-45 minute decision window.
        gap = BIG_FIVE_WAKE_GAP if big_five_window_open(args.root, orch.now) else 12
        if last and orch.now - utc(last) < timedelta(minutes=gap):
            return 0
        if os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("GITHUB_REF") == "refs/heads/main":
            return subprocess.run(["gh", "workflow", "run", "zz-agents.yml", "--ref", "main"], timeout=15).returncode
        return 0
    report = orch.tick(budget=args.budget, only=args.agent, force=bool(args.start_all or args.agent),
                       independent=True)
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
