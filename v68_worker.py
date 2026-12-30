"""V68's own worker: a testing engine beside the official one. See ``V68_TESTING.md``.

    python v68_worker.py                 one pass: every worker that is due
    python v68_worker.py --watch 290     pass after pass, for the workflow
    python v68_worker.py --check         verify every saved record; an error code when one fails
    python v68_worker.py --status        what is saved, without writing
    python v68_worker.py --agent NAME    run one worker now

It writes only below ``data/v68`` and publishes only that folder. No official engine reads anything of it.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import time

import v68_agents as agents
import v68_collect as collector
import v68_config as C
import v68_results as R
import v68_select as S

ROOT = Path(__file__).resolve().parent/"data"
PLACE = f"data/{C.DIR}"
PAUSE = 300                                  # seconds between passes. A step that comes sooner wakes the loop by itself
HEARTBEAT = 900                              # a pass that changed nothing but its clock is published no more often than this
CLOSE, EXTRA = 1200, 1500                    # no hand-over within 20 minutes of a lock, for at most 25 minutes more
SAYS = ("status", "summary", "error", "findings", "missing", "problems", "recommendations")       # what a report says besides its times
ONCE = ("decisions", "skips", "stages", "comparisons", "ai")


def _now():
    return datetime.now(timezone.utc)


def run(root=ROOT, clock=_now, env=None, request=None, only=None, post=None):
    """One pass. ({worker: its state}, the moment of the next timed step), or (None, None) when V68 is switched off."""
    env = os.environ if env is None else env
    if C.mode(root, env) == "off":
        return None, None
    w, states, after = agents.Work(root, clock, env, request, post), {}, []
    for agent in agents.AGENTS if only is None else only:
        if only is None and not agents.due(root, agent, C.utc(clock())):
            continue
        rec, at = agents.run_agent(w, agent)
        states[agent] = {"status": rec["status"], "summary": rec["summary"], "error": rec["error"]}
        if at:
            after.append(at)
    return states, min(after, default=None)


# ------------------------------------------------------------------ GitHub

def git(*args):
    return subprocess.run(("git", *args), text=True, capture_output=True, timeout=900, check=False)


def publish(tries=6):
    """Send ``data/v68`` alone on top of whatever main is now. True only after main holds it.

    A sealed file that main already has stays as main has it. Everything else of this pass goes on top, so an overlapping
    pass can never put a second forecast in place of the first."""
    if git("add", "--", PLACE).returncode:
        return False
    if git("diff", "--cached", "--quiet", "--", PLACE).returncode and git("commit", "-q", "-m", "data: V68 testing engine [skip ci]", "--", PLACE).returncode:
        return False
    for attempt in range(1, tries + 1):
        if git("fetch", "-q", "origin", "main").returncode == 0:
            if git("log", "--format=%H", "origin/main..HEAD").stdout.strip() == "":
                return True                      # nothing of ours is missing on main
            if git("rebase", "-q", "origin/main").returncode:
                git("rebase", "--abort")
                if not _on_top():
                    return False
            if git("push", "-q", "origin", "HEAD:main").returncode == 0:
                return True
        time.sleep(3*attempt)
    return False


def theirs(path):
    """Does main's version of this record win? ``path`` is the working tree's, which holds main's files here.

    Every forecast that main has stays, and with it the engines' answers and the day's table it was made from."""
    parts = Path(path).parts
    kind, day = parts[2], Path(parts[3]).stem if len(parts) > 3 else ""
    if kind in ONCE:
        return Path(path).exists()
    if kind == "slates":
        return Path(PLACE, "decisions", f"{day}.json").exists()
    if kind == "engines":
        track = Path(path).stem.rsplit("-", 1)[0]
        return Path(PLACE, "decisions", f"{day}.json").exists() if track == C.MAIN else Path(PLACE, "stages", day, f"{track}.json").exists()
    return False


def _on_top():
    """After a clash: main's files win for every sealed record, ours for the rest."""
    ours = git("rev-parse", "HEAD").stdout.strip()
    changed = sorted({x for x in git("log", "--format=", "--name-only", "--diff-filter=AM", "origin/main..HEAD", "--", PLACE).stdout.splitlines() if x})
    if git("reset", "-q", "--hard", "origin/main").returncode:
        return False
    for path in [x for x in changed if not theirs(x)]:       # decided before the first of ours arrives
        git("checkout", "-q", ours, "--", path)
    git("add", "--", PLACE)
    if git("diff", "--cached", "--quiet").returncode == 0:
        return True
    return git("commit", "-q", "-m", "data: V68 testing engine [skip ci]").returncode == 0


def worth_publishing(since):
    """Did this pass change more than the times in its reports? Otherwise it waits for the next heartbeat: main has other readers."""
    rows = git("status", "--porcelain", "--untracked-files=all", "--", PLACE).stdout.splitlines()
    if rows and since > HEARTBEAT:
        return True
    for row in rows:
        path = row[3:]
        if not path.startswith(f"{PLACE}/agents/") and path != f"{PLACE}/database.json" or row[:2].strip() != "M":
            return True
        try:
            old, new = json.loads(git("show", f"HEAD:{path}").stdout), json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return True
        if any(old.get(k) != new.get(k) for k in (*SAYS, "state", "why", "records", "forecasts")):
            return True
    return False


def refresh(tries=4):
    for attempt in range(1, tries + 1):
        if git("pull", "-q", "--rebase", "--autostash", "origin", "main").returncode == 0:
            return
        git("rebase", "--abort")
        time.sleep(4*attempt)
    raise RuntimeError("main could not be refreshed before the pass")


def pause(left):
    """Seconds until the next pass. ``left``: seconds until the next step of any kind, or None."""
    return PAUSE if left is None else 15 if left <= 0 else min(PAUSE, max(left + 2, 10))


def next_lock(root, now):
    """The next lock, later moment or price look before a lock. A new look at an open day is none: it can wait for the next run."""
    timed = ((C.read(agents.report_path(root, "pair-selection")) or {}).get("evidence") or {}).get("timed")
    try:
        found = [timed and C.utc(timed), collector.next_sweep(root, now)]
    except (OSError, ValueError, KeyError, TypeError):
        found = [timed and C.utc(timed)]
    return min(filter(None, found), default=None)


def may_stop(left, over):
    """May this run hand over now? A new run needs a few minutes to start, so not just before a lock. ``left``: seconds until it."""
    return left is None or left > CLOSE or left < -CLOSE or over > EXTRA


def watch(minutes):
    """Pass after pass. True when the time is over, or newer code is on main, and the next run should go on."""
    end, sent, lock = time.monotonic() + 60*minutes, float("-inf"), None
    while True:
        refresh()
        if C.code_mark() != S.CODE and may_stop(lock, time.monotonic() - end):
            print("a newer version is on main: the next run takes over", flush=True)
            return True
        states, after = run()
        if states is None:
            print("V68 is switched off", flush=True)
            return False
        print(json.dumps({"at": _now().isoformat(timespec="seconds"), "next": after and after.isoformat(), **{k: v["error"] or v["summary"] for k, v in states.items()}}, ensure_ascii=False), flush=True)
        if worth_publishing(time.monotonic() - sent):
            if publish():
                sent = time.monotonic()
            else:
                print("::warning::the records could not be published now, they stay for the next pass", flush=True)
        now, at = _now(), next_lock(ROOT, _now())
        lock = (at - now).total_seconds() if at else None
        wait = pause((after - now).total_seconds() if after else None)
        if time.monotonic() + wait >= end and may_stop(lock, time.monotonic() - end):
            publish()
            return True
        time.sleep(wait)


# ------------------------------------------------------------------ checks

def check(root=ROOT):
    """Everything that is wrong with the saved records, in plain words. Reads only."""
    root, out = Path(root), []
    try:
        s = C.settings(root)
    except ValueError as exc:
        return [str(exc)]
    w = agents.Work(root, _now, {})
    out += agents.JOBS["data-integrity"](w)["problems"] + agents.JOBS["independent-auditor"](w)["problems"]
    for day, track, rec in R.forecasts(root):
        if track == C.MAIN and not S.valid(rec, s):
            out.append(f"decisions/{day} does not follow from the settings it names")
    return sorted(set(out))


def status(root=ROOT):
    now = _now()
    return {"mode": C.mode(root), "check": check(root), "workers": {a: {"state": agents.liveness(r, now), **{k: (r or {}).get(k) for k in ("finished", "summary", "error")}} for a in agents.AGENTS for r in [C.read(agents.report_path(root, a))]}}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--root", type=Path, default=ROOT)
    p.add_argument("--watch", type=int, metavar="MINUTES")
    p.add_argument("--agent", choices=agents.AGENTS, help="run one worker now")
    p.add_argument("--status", action="store_true")
    p.add_argument("--check", action="store_true")
    args = p.parse_args(argv)
    if args.check:
        wrong = check(args.root)
        print("\n".join(f"::error::{x}" for x in wrong) or "Every saved V68 record passed its check")
        raise SystemExit(bool(wrong))
    if args.status:
        print(json.dumps(status(args.root), indent=1, ensure_ascii=False))
    elif args.watch is not None:
        again = watch(args.watch)
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
                f.write(f"again={'true' if again else 'false'}\n")
    else:
        states, after = run(args.root, only=[args.agent] if args.agent else None)
        print(json.dumps({"off": True} if states is None else {"next": after and after.isoformat(), "workers": states}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
