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
import v68_config as C
import v68_results as R
import v68_select as S

ROOT = Path(__file__).resolve().parent/"data"
PLACE = f"data/{C.DIR}"
PAUSE, NEAR = 240, 60                        # seconds between passes, and close to a timed step
CLOSE, EXTRA = 1200, 1500                    # no hand-over within 20 minutes of a timed step, for at most 25 minutes more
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


def refresh(tries=4):
    for attempt in range(1, tries + 1):
        if git("pull", "-q", "--rebase", "origin", "main").returncode == 0:
            return
        git("rebase", "--abort")
        time.sleep(4*attempt)
    raise RuntimeError("main could not be refreshed before the pass")


def pause(left):
    """Seconds until the next pass. ``left``: seconds until the next timed step, or None."""
    if left is None:
        return PAUSE
    if left <= 0:
        return 15
    return min(NEAR if left < 1800 else PAUSE, max(left + 2, 10))


def may_stop(left, over):
    """May this run hand over now? A new run needs a few minutes to start, so not just before a lock."""
    return left is None or left > CLOSE or left < -CLOSE or over > EXTRA


def watch(minutes):
    """Pass after pass. True when the time is over, or newer code is on main, and the next run should go on."""
    end, left = time.monotonic() + 60*minutes, None
    while True:
        refresh()
        if C.code_mark() != S.CODE and may_stop(left, time.monotonic() - end):
            print("a newer version is on main: the next run takes over", flush=True)
            return True
        states, after = run()
        if states is None:
            print("V68 is switched off", flush=True)
            return False
        print(json.dumps({"at": _now().isoformat(timespec="seconds"), "next": after and after.isoformat(), **{k: v["error"] or v["summary"] for k, v in states.items()}}, ensure_ascii=False), flush=True)
        if not publish():
            print("::warning::the records could not be published now, they stay for the next pass", flush=True)
        left = (after - _now()).total_seconds() if after else None
        wait = pause(left)
        if time.monotonic() + wait >= end and may_stop(left, time.monotonic() - end):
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
