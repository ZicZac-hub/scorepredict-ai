"""V67's own worker: a testing engine beside the official one. See ``V67_TESTING.md``.

    python v67_worker.py                 one pass: every worker that is due
    python v67_worker.py --watch 290     pass after pass, for the workflow
    python v67_worker.py --check         verify every saved record; an error code when one fails
    python v67_worker.py --status        what is saved, without writing

It writes only below ``data/v67`` and publishes only that folder. No official engine reads anything of it. It needs no older
worker: the raw archive is shared, and ``v67_collect`` asks for what is missing when the shared collector stands still.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import time

import v67_agents as agents
import v67_config as C
import v67_select as S
import v67_tracks as T

ROOT = Path(__file__).resolve().parent / "data"
PLACE = f"data/{C.DIR}"
PAUSE, NEAR = 240, 60                        # seconds between passes, and close to a lock or a research moment


def _now():
    return datetime.now(timezone.utc)


def run(root=ROOT, clock=_now, env=None, request=None, only=None):
    """One pass. (its status, the moment of the next timed step), or (None, None) when V67 is switched off."""
    env = os.environ if env is None else env
    if C.mode(root, env) == "off":
        return None, None
    w, states, after = agents.Work(root, clock, env, request), {}, []
    for agent in agents.AGENTS if only is None else only:
        if only is None and not agents.due(root, agent, C.utc(clock())):
            continue
        rec, at = agents.run_agent(w, agent)
        states[agent] = {"status": rec["status"], "summary": rec["summary"], "error": rec["error"]}
        if at:
            after.append(at)
    return states, min(after, default=None)


# ------------------------------------------------------------------ GitHub

def git(*args, check=False):
    return subprocess.run(("git", *args), text=True, capture_output=True, timeout=900, check=check)


SEALED = ("decisions", "nominations", "selections", "combined", "skips", "comparisons", "tracks")


def publish(tries=6):
    """Send ``data/v67`` alone on top of whatever main is now. True only after main holds it.

    A sealed file that main already has stays as main has it. Everything else of this pass goes on top, so an overlapping
    pass can never put a second decision in place of the first."""
    if git("add", "--", PLACE).returncode:
        return False
    if git("diff", "--cached", "--quiet", "--", PLACE).returncode == 0:
        return True
    if git("commit", "-q", "-m", "data: V67 testing engine [skip ci]", "--", PLACE).returncode:
        return False
    for attempt in range(1, tries + 1):
        if git("fetch", "-q", "origin", "main").returncode == 0:
            if git("rebase", "-q", "origin/main").returncode:
                git("rebase", "--abort")
                if not _on_top():
                    return False
            if git("push", "-q", "origin", "HEAD:main").returncode == 0:
                return True
        time.sleep(3*attempt)
    return False


def _on_top():
    """After a clash: main's files win for every sealed record, ours for the rest."""
    ours = git("rev-parse", "HEAD").stdout.strip()
    changed = sorted({x for x in git("log", "--format=", "--name-only", "--diff-filter=AM", "origin/main..HEAD", "--", PLACE).stdout.splitlines() if x})
    if git("reset", "-q", "--hard", "origin/main").returncode:
        return False
    for path in changed:
        if path.split("/")[2] in SEALED and Path(path).exists():
            continue
        git("checkout", "-q", ours, "--", path)
    git("add", "--", PLACE)
    if git("diff", "--cached", "--quiet").returncode == 0:
        return True
    return git("commit", "-q", "-m", "data: V67 testing engine [skip ci]").returncode == 0


def refresh():
    if git("pull", "-q", "--rebase", "origin", "main").returncode:
        git("rebase", "--abort")
        raise RuntimeError("main could not be refreshed before the pass")


CLOSE, EXTRA = 1200, 1500                    # no hand-over within 20 minutes of a timed step, for at most 25 minutes more


def pause(left):
    """Seconds until the next pass. ``left``: seconds until the next timed step, or None."""
    if left is None:
        return PAUSE
    if left <= 0:
        return 20
    return min(NEAR if left < 1800 else PAUSE, max(left + 2, 15))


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
            print("V67 is switched off", flush=True)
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
    base = C.folder(root)
    try:
        s = C.settings(root)
    except ValueError as exc:
        return [str(exc)]
    for path in sorted((base / "decisions").glob("*.json")):
        rec = C.read(path)
        if not (C.intact(rec) and rec.get("day") == path.stem and S.valid(rec, s)):
            out.append(f"decisions/{path.name} fails its own check")
    for kind in ("nominations", "selections", "combined", "skips"):
        for path in sorted((base / kind).glob("*.json")):
            rec = C.read(path)
            if not C.intact(rec) or rec.get("day") != path.stem:
                out.append(f"{kind}/{path.name} was changed after it was saved")
    for path in sorted((base / "nominations").glob("????-??-??.json")):
        rec, grids = C.read(path), C.read(base / "selections" / path.name) or {}
        if rec.get("grids_sha256") != grids.get("sha256"):
            out.append(f"nominations/{path.name} does not belong to the saved grids")
        if any(k in rec for k in ("lines", "chances")):
            out.append(f"nominations/{path.name} shows scores")
    out += T.wrong(root)
    both = {p.stem for p in (base / "decisions").glob("*.json")} & {p.stem for p in (base / "skips").glob("*.json")}
    return out + [f"{d} has a decision and a note that it has none" for d in sorted(both)]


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
        print("\n".join(f"::error::{x}" for x in wrong) or "Every saved V67 record passed its check")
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
