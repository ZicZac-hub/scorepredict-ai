"""Stay awake through the official pick's decision window.

V58 decides 20 to 25 minutes before the first kickoff: five minutes. The agents are started by
the live loop, whose cycle is also about five minutes, and one run takes ninety seconds, so in
practice they ran every ten to fifteen minutes and could miss the window completely. A run that
starts shortly before a window now stays, refreshes the saved data and asks zz-pairs again every
``EVERY`` seconds until the pick is locked or the deadline has passed.

From 23 Dec 2026 (owner: "make all run 24/7", no waiting between runs) a run no longer ends after its
pass: ``keep_working`` starts the next one straight away for almost five hours, and the workflow then
starts its successor. The pick is checked in every pass, everything else as soon as it is due, and the
score research again as soon as a new final arrives. It ends early when main has newer code. More passes
cannot make a bookmaker update a price, and they make no extra provider requests: those keep their limits.

It changes no rule. zz-pairs is still the only writer of a decision, through the same queue and
the same checks. The live loop cannot start a second publisher meanwhile: both use the workflow's
one concurrency group.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

from zz_agent_tools import BIG_FIVE_DIR, DIR, HERE, TRACKS, big_five_pending, read, utc

AHEAD = timedelta(minutes=20)           # a run this long before a window opens stays for it
EVERY = 45                              # seconds between two checks inside the window
GAP = timedelta(minutes=20)             # the two kickoffs of a pair
STAY = timedelta(minutes=20)            # after midnight, for the lock of a pair the owner named
LAST = timedelta(minutes=10)            # and again this long before a named pair's deadline
LOCKED = ("LOCALLY_SAVED", "OFFICIALLY_LOCKED")       # v62_official: a valid, frozen decision
PASS = 30                               # seconds from the start of one pass to the next, if it took less
PUBLISH_EVERY = timedelta(minutes=4)    # the live loop counts agents as asleep after 12 minutes
PICK = (("zz-data", "five_inputs"), ("zz-pairs", "five_select"))
LEARN = (("zz-audit", "settlement"), ("zz-audit", "five_results"), ("zz-audit", "accuracy"), ("zz-audit", "misses"),
         ("zz-scores", "compare_models"), ("zz-scores", "fit"), ("zz-scores", "five_fit"), ("zz-pairs", "study"))
FINALS = tuple("data/v47_pro_five/" + name for name in ("results", "void", "result_receipts", "result_waits"))
NIGHTLY = "research"                       # in the agents' folder, but written only by v59-research.yml
FRESH = ("data/v47_pro_five", "data/v68/helper", "data/claude_first.json", "data/v64", "data/llm_research/status.json", "data/v10_prospective", "data/prematch", "data/" + DIR + "/" + NIGHTLY)   # what other jobs write


def limits(day):
    """Minutes before the first kickoff at which the day's own rule opens and closes."""
    import website_routing as routing
    return (25 if routing.v58(day) else 45), 20


def midnight_window(root, now):
    """(open, close, first kickoff, day) of the next midnight lock of a named pair, or None. After its
    first ``STAY`` the normal runs keep trying, and the last ``LAST`` before its deadline is watched again.
    Both come from the fixture list alone: the preview often holds only the earlier of the two matches.

    A pair of the owner's own is watched in the same way. Its window has a fifth part, its track. The sooner window
    comes first, and at the same time the official one: a check inside any window looks at every pair that is due."""
    import v59_owner_pair as owner
    now, found = utc(now), []
    for day in owner.days_ahead(now):
        for place, (track, own) in enumerate(owner.locking(day)):
            if decided(root, day, track):
                continue
            first = owner.first_kickoff(root, day, *owner._other(own))
            opens = owner.lock_opens(day, first, own)
            end, part = first - owner.LAST_LOCK if first else None, (track,) if own else ()
            closes = min(opens + STAY, end) if end else opens + STAY
            if closes > now:
                found.append((opens, day, place, (opens, closes, first or opens, day, *part)))
            elif end and end > now:
                found.append((max(opens, end - LAST), day, place, (max(opens, end - LAST), end, first, day, *part)))
    return min(found, key=lambda w: w[:3])[3] if found else None


def next_window(root, now):
    """The sooner of the next midnight lock and the next window before a kickoff."""
    found = [w for w in (midnight_window(root, now), kickoff_window(root, now)) if w]
    return min(found, key=lambda w: w[0]) if found else None


def kickoff_window(root, now):
    """(open, close, first kickoff, Sydney day) of the next undecided window with two possible
    matches, or None. Reads the frozen matches and the live preview only."""
    import v59_owner_pair as owner
    now, base = utc(now), Path(root) / "v47_pro_five"
    games = {}
    for g in (read(base / "v52" / "games_preview.json") or {}).get("games") or []:
        games[str(g.get("fixture_id"))] = g
    for m in (0, 90):
        for path in (base / "v52_game_sets" / owner.sydney_day(now + timedelta(minutes=m))).glob("*.json"):
            games[path.stem] = (read(path) or {}).get("fixture") or {}
    rows = []
    for g in games.values():
        try:
            if big_five_pending(root, g) and not owner.early(owner.sydney_day(g["kickoff_utc"])):
                rows.append((utc(g["kickoff_utc"]), {g["home_team"], g["away_team"]}))
        except (KeyError, TypeError, ValueError):
            continue
    rows.sort(key=lambda r: r[0])
    for i, (ko, teams) in enumerate(rows):
        day = owner.sydney_day(ko)
        opens, closes = (ko - timedelta(minutes=m) for m in limits(day))
        if closes > now and any(k - ko <= GAP and owner.sydney_day(k) == day and len(teams | other) == 4
                                for k, other in rows[i + 1:]):
            return opens, closes, ko, day
    return None


def decided(root, day, track="official"):
    """True once any decision file exists: nothing may be decided again. It does not mean locked."""
    return (Path(root) / DIR / TRACKS[track] / "decisions" / (day + ".json")).exists()


def made(root):
    """Every decision of every pair that this checkout holds."""
    return {(track, p.name) for track, sub in TRACKS.items() for p in (Path(root) / DIR / sub / "decisions").glob("*.json")}


def own_state(root, day, track):
    """What the decision file of one of the owner's own pairs really is, in the words of ``lock_state``."""
    import unofficial_pair
    return "LOCALLY_SAVED" if unofficial_pair.valid(read(unofficial_pair.path_of(root, day, track)), day, root, track) else "INVALID"


def lock_state(root, day, now):
    """What the day's decision file really is (``v62_official.state``): a file is not yet a lock."""
    import v62_official
    found = v62_official.state(root, day, now)
    return found and found["state"]


class Conflict(RuntimeError):
    """GitHub already holds a different write-once record. Ours was not sent."""


def ask(root):
    """One check by zz-pairs through the normal queue. True when it ran."""
    from zz_agents import Orchestrator
    orch = Orchestrator(root, executor="window")
    orch.recover_abandoned()
    orch.add("zz-pairs", "five_select", key="window:five_select")
    ran = orch.run_workers("zz-pairs", time.monotonic() + 60)
    orch.save()
    return any(kind == "five_select" and status == "done" for _, kind, status in ran)


def confirm(root):
    """The audit agent checks a new lock straight away."""
    from zz_agents import Orchestrator
    orch = Orchestrator(root, executor="window")
    orch.add("zz-audit", "five_results", key="window:five_results")
    orch.run_workers("zz-audit", time.monotonic() + 60)
    orch.save()


# ------------------------------------------------------------------ the checkout

def git(*args, check=True):
    return subprocess.run(["git", *args], cwd=HERE, check=check, capture_output=True, text=True, timeout=120)


def refresh():
    """The live loop's newest prices, line-ups and frozen matches. The agents' own files stay."""
    git("fetch", "-q", "--depth=1", "origin", "main")
    for folder in FRESH:
        git("checkout", "-q", "FETCH_HEAD", "--", folder, check=False)


def write_once(folder):
    """The agents' records that are made once: every decision and every registration."""
    folder = Path(folder)
    patterns = ("*/decisions/*.json", "v66/market_locks/*.json", "v65/coverage_trial/*.json", "v65/beside/*.json", "*/*registration*.json")
    return sorted({p.relative_to(folder) for pattern in patterns for p in folder.glob(pattern)})


def publish(root):
    """Only the agents' folder, on top of whatever main is now. A write-once record that main already
    holds with other contents is never replaced: main's stays, everything else is sent, and
    ``Conflict`` is raised. True only after main was read back and holds every record of ours."""
    source = Path(root) / DIR
    with tempfile.TemporaryDirectory() as keep:
        # The nightly tests have their own job. Sending our copy of their report would put an old one back.
        shutil.copytree(source, Path(keep) / DIR, ignore=lambda at, names: {NIGHTLY} & set(names) if Path(at) == source else ())
        ours = {name: (Path(keep) / DIR / name).read_bytes() for name in write_once(Path(keep) / DIR)}
        for attempt in range(1, 6):
            git("fetch", "-q", "--depth=1", "origin", "main")
            git("reset", "-q", "--hard", "FETCH_HEAD")
            theirs = {name: (source / name).read_bytes() for name in ours if (source / name).exists()}
            shutil.copytree(Path(keep) / DIR, source, dirs_exist_ok=True)
            clash = [name for name, data in theirs.items() if data != ours[name]]
            for name in clash:
                (source / name).write_bytes(theirs[name])
            # New finals this run fetched. After the reset only files that main does not have are left here.
            git("add", "--", "data/" + DIR, *(name for name in FINALS if (HERE / name).is_dir()))
            sent = git("diff", "--cached", "--quiet", check=False).returncode == 0
            if not sent:
                git("commit", "-q", "-m", "data: agents, decision window [skip ci]")
                sent = git("push", "-q", "origin", "HEAD:main", check=False).returncode == 0
            if sent:
                if clash:
                    raise Conflict(", ".join(map(str, clash)))
                return not missing_on_main({str(n): hashlib.sha256(d).hexdigest() for n, d in ours.items()})
            time.sleep(attempt)
    return False


def missing_on_main(marks):
    """The records (name: sha256) that main does not hold exactly as made here, read back from GitHub."""
    git("fetch", "-q", "--depth=1", "origin", "main")
    out = []
    for name, mark in marks.items():
        shown = subprocess.run(["git", "show", f"FETCH_HEAD:data/{DIR}/{name}"], cwd=HERE, capture_output=True, timeout=120)
        if shown.returncode or hashlib.sha256(shown.stdout).hexdigest() != mark:
            out.append(name)
    return out


def new_records(root):
    """{name: sha256} of the write-once records this run made or changed since its checkout."""
    folder, out = Path(root) / DIR, {}
    for name in write_once(folder):
        data = (folder / name).read_bytes()
        kept = subprocess.run(["git", "show", f"HEAD:data/{DIR}/{name}"], cwd=HERE, capture_output=True, timeout=120)
        if kept.returncode or kept.stdout != data:
            out[str(name)] = hashlib.sha256(data).hexdigest()
    return out


def watch(root, *, clock=None, sleep=time.sleep, refresh=refresh, ask=ask, confirm=confirm, publish=publish,
          state=lock_state):
    clock = clock or (lambda: datetime.now(timezone.utc))
    found = next_window(root, clock())
    if not found or found[0] - clock() > AHEAD:
        return {"watched": False, "next": found and found[0].isoformat()}
    opens, closes, ko, day = found[:4]
    track, known = found[4] if len(found) > 4 else "official", made(root)
    report = {"watched": True, "day": day, "first_kickoff": ko.isoformat(), "checks": 0, "failed": 0, "locked": False,
              **({"track": track} if track != "official" else {})}
    while clock() < closes:
        wait = (opens - clock()).total_seconds()
        if wait > 0:
            sleep(min(wait, 60))
            continue
        try:
            refresh()
        except (OSError, subprocess.SubprocessError):
            report["failed"] += 1                    # the data already here is still usable
        try:
            report["checks"] += bool(ask(root))
        except Exception as exc:  # noqa: BLE001  one failed check must not end the watch
            report["failed"] += 1
            print(f"::warning::A window check failed: {type(exc).__name__}")
        if decided(root, day, track):        # whatever it is, nothing can be decided again
            report["state"] = state(root, day, clock()) if track == "official" else own_state(root, day, track)
            report["locked"] = report["state"] in LOCKED
            break
        if made(root) - known:               # another pair locked in this window: sent now, not when the window ends
            known = made(root)
            try:
                publish(root)
            except (Conflict, OSError, subprocess.SubprocessError) as exc:
                report["failed"] += 1
                print(f"::warning::A lock beside the watched pair was not sent yet: {type(exc).__name__}")
        sleep(max(0, min(EVERY, (closes - clock()).total_seconds())))
    # The lock is sent first. The audit's own check follows and can never hold it back.
    try:
        report["published"] = publish(root) if report["checks"] or report["locked"] or report.get("state") else False
    except Conflict as exc:
        report.update(published=False, locked=False, state="CONFLICT", conflict=str(exc))
        print(f"::error::GitHub already holds a different record, which was kept: {exc}")
    if report["locked"]:
        try:
            confirm(root)
            report["confirmed"] = publish(root)
        except Exception as exc:  # noqa: BLE001
            report["failed"] += 1
            print(f"::warning::The audit's check of the lock failed: {type(exc).__name__}")
    return report


# ------------------------------------------------------------------ pass after pass

def code_of(ref):
    """Everything on main except the data: when it changes, a newer release is waiting to run."""
    return [line for line in git("ls-tree", ref).stdout.splitlines() if not line.endswith("\tdata")]


def work(root, also):
    """One pass of all ten agents: the pick's own checks and whatever else is due."""
    from zz_agents import Orchestrator
    return Orchestrator(root, executor="continuous").tick(budget=240, independent=True, also=also)


def initial_comparison(root, report=None):
    """Catch up after a late publication, including one during a continuous run.

    Only recheck the workers that missed the report. An unchanged failure
    waits for another report or the ordinary task schedule.
    """
    from zz_agent_tools import FIVE_TASKS
    if report is None:
        report = read(Path(root) / "v64/comparison.json")
    if not isinstance(report, dict):
        return ()
    saved = read(Path(root) / DIR / "results.json") or {}
    jobs = {**FIVE_TASKS, "zz-news": ("search", 5)}
    due = []
    for agent, (kind, _) in jobs.items():
        old = saved.get(f"{agent}.{kind}", {}).get("metrics", {}).get("engine_check") or {}
        if old.get("state") == "waiting" or (old.get("state") == "unavailable"
                and report.get("checked_at") and report["checked_at"] != old.get("as_of")):
            due.append((agent, kind))
    return tuple(due)


def finals(root):
    return sum(1 for _ in (Path(root) / "v47_pro_five" / "results").glob("*.json"))


def keep_working(root, until, *, clock=None, sleep=time.sleep, refresh=refresh, code=code_of, work=work, publish=publish,
                 watch=watch):
    """Passes without a pause until ``until`` or until main has newer code. A decision window is still
    handled by ``watch``, which sends a lock the moment it is made."""
    clock = clock or (lambda: datetime.now(timezone.utc))
    report = {"passes": 0, "failed": 0, "published": 0, "windows": 0, "ended": "time"}
    mine, sent, known = code("HEAD"), clock(), finals(root)
    last_comparison = None

    def send():
        try:
            ok = publish(root)
        except Conflict as exc:
            print(f"::error::GitHub already holds a different record, which was kept: {exc}")
            ok = False
        except (OSError, subprocess.SubprocessError) as exc:
            print(f"::warning::Could not publish this pass: {type(exc).__name__}")
            ok = False
        report["published" if ok else "failed"] += 1

    while clock() < until:
        began = clock()
        found = next_window(root, began)
        if found and (found[0] - began).total_seconds() <= PASS:
            seen = watch(root)
            report["windows"] += 1
            sent = clock()
            if seen.get("state") == "INVALID":
                print(f"::error::The decision file of {seen['day']} failed its checks. It is kept and is not a pick")
        else:
            try:
                refresh()
                if code("FETCH_HEAD") != mine:
                    report["ended"] = "newer code"
                    break
            except (OSError, subprocess.SubprocessError):
                report["failed"] += 1                # the data already here is still usable
            now_known = finals(root)
            comparison = read(Path(root) / "v64/comparison.json")
            generation = comparison.get("checked_at") if isinstance(comparison, dict) else None
            try:
                initial = initial_comparison(root, comparison) if generation and generation != last_comparison else ()
                work(root, PICK + (LEARN if now_known > known else ()) + initial)
                last_comparison = generation
                if initial:
                    sent = clock() - PUBLISH_EVERY
                report["passes"], known = report["passes"] + 1, now_known
            except Exception as exc:  # noqa: BLE001  one failed pass must not end the run
                report["failed"] += 1
                print(f"::warning::A pass failed: {type(exc).__name__}")
            if clock() - sent >= PUBLISH_EVERY:
                send()
                sent = clock()
        sleep(max(0, PASS - (clock() - began).total_seconds()))
    send()
    return report


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--root", default=str(HERE / "data"))
    p.add_argument("--show", action="store_true", help="only print the next window")
    p.add_argument("--remember", metavar="FILE", help="before publishing: note this run's new write-once records")
    p.add_argument("--verify", metavar="FILE", help="after publishing: check that GitHub holds them unchanged")
    p.add_argument("--continuous", type=int, metavar="MINUTES", default=0, help="work pass after pass for this long")
    args = p.parse_args(argv)
    if args.remember:
        Path(args.remember).write_text(json.dumps(new_records(args.root)), encoding="utf-8")
        return 0
    if args.verify:
        lost = missing_on_main(read(args.verify, {}))
        for name in lost:
            print(f"::error::{name} was made in this run but GitHub does not hold it unchanged. It is not a published pick")
        return 1 if lost else 0
    if args.show:
        found = next_window(args.root, datetime.now(timezone.utc))
        print(json.dumps(found and [x.isoformat() if hasattr(x, "isoformat") else x for x in found]))
        return 0
    if os.getenv("GITHUB_ACTIONS") != "true" or os.getenv("GITHUB_REF") != "refs/heads/main":
        print("The watch publishes to main, so it only runs in the agents' own job.")
        return 0
    if args.continuous > 0:
        # Run only after initial publication. A failed restore must never stop official work.
        try:
            from v66_store import test_backup
            test_backup(args.root)
        except Exception as exc:
            print("::warning::V66 recovery check unavailable",type(exc).__name__)
        report = keep_working(args.root, datetime.now(timezone.utc) + timedelta(minutes=args.continuous))
        print(json.dumps(report))
        return 1 if not report["published"] and not report["windows"] else 0
    report = watch(args.root)
    print(json.dumps(report))
    if report.get("state") == "INVALID":
        print(f"::error::The decision file of {report['day']} failed its checks. It is kept and is not a pick")
        return 1
    return 1 if report["watched"] and (report["checks"] or report["locked"]) and not report["published"] else 0


if __name__ == "__main__":
    sys.exit(main())
