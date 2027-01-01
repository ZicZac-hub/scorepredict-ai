"""V65.1's shadow worker: one selection a day, three frozen forecasts per pair, their results and the private record.

    python v65_1_worker.py                  one pass: what is due, results, reports
    python v65_1_worker.py --watch 280      pass after pass until the next run takes over (the workflow does this)
    python v65_1_worker.py --status         what is saved, without writing

* It writes only below ``data/v65_1`` and sends no request. The live loop fetches the few prices and line-ups that its pair
  needs (``v65_1_collect``), never from the reserve. No official decision reads anything of V65.1.
* **Selection**: once a day, from the information V65 had when it named its own pair, but from every priced match
  (``v65_1_select``). So the two ways to choose differ in nothing else.
* **Stages**: midnight, 60 and 25 minutes before the earlier kickoff. Each is worked out from what had been received by its
  own cutoff and written once, before the earlier kickoff. A stage that missed its time stays missing. Nothing received
  after the earlier kickoff is ever used, also not for a second match that starts hours later.
* **Tracks**: ``own`` is the pair V65.1 chose. ``official`` is V65's official pair with V65.1's grids.
* **Midnight choice** (``v65_1_midnight``): which pair V65 would take at midnight. Made after the stages of that moment.
* Only the main arm at stage 1 on the own track is V65.1's forecast. The others are experiments with their own record.
"""
import argparse
from datetime import date, datetime, timedelta, timezone
import json
import math
import os
from pathlib import Path
import subprocess
import time

import numpy as np

import v47_pro_five as V
import v59_owner_pair as owner
import v65_1_config as config
import v65_1_choices as choices
import v65_1_intel as intel
import v65_1_midnight as at_midnight
import v65_1_model as D
import v65_1_select as select
import v65_1_trials as trials
import v65_early as early
import v65_model as X
from v64_worker import intact, once, read, renew, seal

BAD = (*V.BAD, IndexError, StopIteration)
CODE = ("v65_1_trials.py", "v65_1_choices.py", "v65_1_config.py", "v65_1_intel.py", "v65_1_model.py", "v65_1_midnight.py", "v65_1_select.py", "v65_1_worker.py")
TRACKS = ("own", "official", "unofficial")
DONE, WAITING, MISSED = "done", "waiting", "missed"


def _now():
    return datetime.now(timezone.utc)


def code_mark():
    here = Path(__file__).parent
    return V.digest({name: (here / name).read_text(encoding="utf-8") for name in CODE})[:16]


# ------------------------------------------------------------------ places and times

def selection_path(root, day):
    return config.folder(root) / "selection" / f"{day}.json"


def grids_path(root, day):
    return config.folder(root) / "grids" / f"{day}.json"


def forecast_path(root, day, track, stage):
    return config.folder(root) / "forecasts" / str(day) / f"{track}_{stage}.json"


def first_kickoff(fixtures):
    return min(V.utc(f["kickoff_utc"]) for f in fixtures)


def cutoffs(day, fixtures):
    """{stage: cutoff}. Midnight is a stage only when the earlier match leaves time to follow the pair."""
    first, start = first_kickoff(fixtures), owner.midnight(day)
    out = {stage: first - before for stage, before in config.BEFORE.items()}
    if first - start >= config.FIRST_AFTER_MIDNIGHT:
        out["1"] = start
    return dict(sorted(out.items()))


def days(now):
    """The Sydney days that can have something due: today's matches, and the two days that get their pair."""
    today = date.fromisoformat(owner.sydney_day(now))
    return [(today + timedelta(days=i)).isoformat() for i in (0, 1, 2)]


# ------------------------------------------------------------------ the football blocks

def weights(root):
    """The reviewed coefficients of the ``intel`` arm, or None. Damaged or foreign ones are never used."""
    rec = read(config.folder(root) / "intel_weights.json")
    try:
        if not (intact(rec) and rec["intel"] == intel.VERSION and tuple(rec["names"]) == intel.NAMES and len(rec["own"]) == len(rec["other"]) == intel.WIDTH):
            return None
        return rec if all(math.isfinite(float(x)) for x in (*rec["own"], *rec["other"], rec["strength"])) else None
    except (*BAD, TypeError):
        return None


class Football:
    """The blocks as of one cutoff. Learned once for all matches of a stage. A failure costs the ``intel`` arm only."""

    def __init__(self, root, cutoff):
        self.root, self.cutoff, self.w, self.past, self.why = root, cutoff, weights(root), None, None
        if not config.part(root, "intel"):
            self.why = "switched off"
        elif self.w is None:
            self.why = "no usable coefficients"

    def of(self, fixture, full=False):
        """{moves, about, values} of one match, or {moves: None, why}."""
        if self.why:
            return {"moves": None, "why": self.why}
        try:
            if self.past is None:
                self.past = intel.learned(self.root, self.cutoff, self.w["team_strength"])
            x, known, about = intel.at(self.root, self.past, fixture, self.cutoff)
            own, other, s = np.array(self.w["own"]), np.array(self.w["other"]), float(self.w["strength"])
            home, away = (float(s*(x[:, i]@own + x[:, 1 - i]@other)) for i in (0, 1))
            return {"moves": [round(home, 9), round(away, 9)], "why": None, "about": about, **({"values": intel.describe(x, known)} if full else {})}
        except Exception as exc:  # noqa: BLE001  an experiment may fail in any way and must not cost the forecast
            return {"moves": None, "why": f"could not be worked out: {type(exc).__name__}"}


# ------------------------------------------------------------------ the day's selection

def selection_moment(root, day):
    """The moment whose information counts: when V65 named its own pair, or the end of its naming time when it named none."""
    named, last = early.saved(root, day), early.opens(day) + early.WAIT
    return min(V.utc(named["asked"]), last) if named else last


def make_selection(root, day, clock=_now, seconds=config.SECONDS):
    """(selection, every match's grids) from what was known at ``selection_moment``. Nothing is written here."""
    cutoff, start = selection_moment(root, day), owner.midnight(day)
    pool = select.listed(root, cutoff, day)
    moments = select.moments(root, cutoff, pool)
    rows, report = select.evaluate(root, cutoff, day, seconds=seconds, pool=pool, moments=moments, after=start + config.FIRST_AFTER_MIDNIGHT)
    body, named = select.choose(rows, report), early.saved(root, day)
    football = Football(root, min((V.utc(r["cutoff"]) for r in rows), default=cutoff))
    kept = [{**r, "intel": {k: v for k, v in football.of(r["fixture"]).items() if k != "about"}} for r in rows]
    if named:
        ids = {str(g["fixture_id"]) for g in named["games"]}
        body["v65"] = {"fixtures": sorted(ids), "coverage": named["coverage"], "worked_out": named["compared"]["worked_out"], "priced": named["compared"]["priced"], "nomination_sha256": named["record_sha256"],
                       "same_pair": {rule: bool(r) and {f["fixture_id"] for f in r["fixtures"]} == ids for rule, r in body["rules"].items()}}
    grids = seal({"version": config.VERSION, "day": str(day), "cutoff": cutoff.isoformat(), "matches": kept, "made": clock().isoformat()})
    return seal({**body, "version": config.VERSION, "select": select.VERSION, "official": False, "research_only": True, "grids_sha256": grids["record_sha256"], "code": code_mark(),
                 "made": clock().isoformat()}), grids


def selection_due(root, day, now):
    """``waiting`` until V65 named its pair or its time is over, ``missed`` from just before midnight, else ``due``."""
    if now >= owner.midnight(day) - config.CHOSEN_BY:
        return MISSED
    return "due" if now >= selection_moment(root, day) + config.STORE_WAIT else WAITING


def selection_step(root, day, now, clock):
    """Make the day's one selection when it is due. Returns its state in a word."""
    path = selection_path(root, day)
    if path.exists():
        return DONE
    state = selection_due(root, day, now)
    if state != "due":
        return state
    made, grids = make_selection(root, day, clock)
    if not made["complete"]:
        return "not finished in time, tried again"
    if clock() >= owner.midnight(day):
        return MISSED
    grids_path(root, day).unlink(missing_ok=True)       # left by a pass that broke off before its selection was saved
    once(grids_path(root, day), grids)
    once(path, made)
    return DONE


# ------------------------------------------------------------------ the pairs

def official_pair(root, day):
    """V65's official matches of a day: from its decision, else from its open nomination. None: there is none yet."""
    from zz_agent_tools import BIG_FIVE_DIR, DIR
    rec = read(Path(root) / DIR / BIG_FIVE_DIR / "decisions" / f"{day}.json")
    try:
        if rec is not None:
            return [{**x["fixture"]} for x in rec["legs"]] if rec.get("legs") else None
        found = early.saved(root, day) if early.nomination(day, root) else None
        return [dict(g) for g in found["games"]] if found else None
    except (*BAD, TypeError):
        return None


def unofficial_pair(root, day):
    """Follow a validated, separately issued pair. Never manufacture a nomination."""
    import unofficial_pair as extra
    rec = read(extra.path_of(root, day))
    if rec and extra.valid(rec, day, root):
        return [dict(x["fixture"]) for x in rec["legs"]]
    return None


def pair_of(root, day, track):
    if track == "own":
        rec = read(selection_path(root, day))
        return rec["pair"] if intact(rec) and rec.get("pair") else None
    return unofficial_pair(root, day) if track == "unofficial" else official_pair(root, day)


# ------------------------------------------------------------------ one forecast

def _same(a, b):
    return all(str(a[k]) == str(b[k]) for k in ("fixture_id", "home_team_id", "away_team_id")) and V.utc(a["kickoff_utc"]) == V.utc(b["kickoff_utc"])


def forecast(root, day, track, stage, fixtures, cutoff, clock, before=None):
    """The sealed record of one stage: the lines of every arm, or why there are none."""
    none = lambda why: not_made(day, track, stage, fixtures, cutoff, why, clock)                           # noqa: E731
    pool = select.known(root, cutoff, [f["fixture_id"] for f in fixtures])
    problems = [f"{f['home_team']} v {f['away_team']}: not in the newest fixture list, started, or moved" for f in fixtures if str(f["fixture_id"]) not in pool or not _same(pool[str(f["fixture_id"])], f)]
    rows = []
    if not problems:
        rows, report = select.evaluate(root, cutoff, day, pool=pool)
        problems = [f"{r['match']}: {r['why']}" for r in report["refused"]]
    if not problems and len(rows) != 2:
        return none("incomplete pair at cutoff")
    if not problems and not select.distinct(rows[0]["fixture"], rows[1]["fixture"]):
        problems = ["the two matches share a team"]
    if problems:
        return none("; ".join(problems))
    football = Football(root, cutoff)
    rows = [{**{k: v for k, v in r.items() if k != "intel"}, "intel": football.of(r["fixture"], full=True)} for r in select.ordered(*rows)]
    models = [D.arms(r["v63"], r["v64"], r["intel"]["moves"]) for r in rows]
    if getattr(football, "past", None) is not None:
        for row, model in zip(rows, models):
            try:
                row["team_grid"] = trials.football_grid(football.past.model, row["fixture"])
                trials.trials(row, model)
            except (ValueError, KeyError, TypeError, ArithmeticError, AttributeError):
                row["team_grid"] = None
    arms = D.pair(*models)
    if not arms[config.MAIN]["lines"]:
        return none(arms[config.MAIN]["why"])
    order = [k for k in ("control", "blend_40_60", "v63", "v64") if k in arms]
    grids = [[model[k] for k in order] + [X.grid(r["market"])] for model, r in zip(models, rows)]
    body = {k: v for k, v in none(None).items() if k not in ("record_sha256", "made")}
    return seal({**body, "status": "forecast", "matches": rows, "fixtures": [r["fixture"] for r in rows], "arms": arms, "degraded": any(r["v64"] is None for r in rows),
                 "choices": choices.compare(*models, config.LEAST), "sensitivity": D.sensitivity(*grids), "since_last_stage": changes(before, rows, arms), "made": clock().isoformat()})


def changes(before, rows, arms):
    """What is new since the stage before: prices, line-ups, moved chance and kept lines. None for the first one."""
    if not before or before.get("status") != "forecast":
        return None
    out = {"stage": before["stage"], "matches": []}
    for old, new in zip(before["matches"], rows):
        a, b = (D.arms(r["v63"], r["v64"])["control"] for r in (old, new))
        out["matches"].append({"moved": round(X.moved(a, b), 6), "new_prices": old["prices_sha256"] != new["prices_sha256"], "line_up_now_known": bool(new["lineup"] and not old["lineup"]),
                               "expected_goals": [[round(float((q*k).sum()), 3) for k in (X.H, X.A)] for q in (a, b)]})
    was, now = ({tuple(x) for x in r[config.MAIN]["lines"]} for r in (before["arms"], arms))
    return {**out, "lines_kept": len(was & now)}


def valid(rec, day=None):
    """The record's own numbers worked out again from its grids, and its times. Used before anything is shown or graded."""
    try:
        if not (intact(rec) and rec["version"] == config.VERSION and rec["official"] is False and rec["status"] == "forecast" and rec["track"] in TRACKS and rec["stage"] in config.STAGES
                and (day is None or rec["day"] == str(day)) and len(rec["matches"]) == 2):
            return False
        cutoff, first = V.utc(rec["cutoff"]), first_kickoff(rec["fixtures"])
        times = cutoffs(rec["day"], rec["fixtures"])
        if rec["stage"] not in times or times[rec["stage"]] != cutoff or not cutoff <= V.utc(rec["made"]) < first or not select.distinct(*rec["fixtures"]):
            return False
        for r, f in zip(rec["matches"], rec["fixtures"]):
            if not _same(r["fixture"], f) or V.utc(r["cutoff"]) != cutoff or max(V.utc(r["newest_update"]), V.utc(r["newest_receipt"])) > cutoff or r["bookmakers"] < config.MIN_BOOKS:
                return False
            about = r["intel"].get("about") or {}
            if any(about.get(k) and V.utc(about[k]) > cutoff for k in ("lineups_received", "absences_received")):
                return False
        models = [D.arms(r["v63"], r["v64"], r["intel"]["moves"]) for r in rec["matches"]]
        for row, model in zip(rec["matches"], models):
            trials.trials(row, model)
        again = D.pair(*models)
        return bool(again["control"].get("lines") and again == rec["arms"] and
                    choices.compare(*models, config.LEAST) == rec["choices"])
    except (*BAD, TypeError):
        return False


def not_made(day, track, stage, fixtures, cutoff, why, clock):
    """The sealed note that a stage has no forecast, and why. It is not a miss and counts nowhere."""
    return seal({"version": config.VERSION, "official": False, "research_only": True, "day": str(day), "track": track, "stage": stage, "stage_means": config.STAGES[stage], "cutoff": cutoff.isoformat(),
                 "fixtures": [{k: f.get(k) for k in select.KEEP} for f in fixtures], "main": config.MAIN, "status": "no_forecast", "why": why, "code": code_mark(), "made": clock().isoformat()})


OPEN = "waiting for stored data: "


def stage_step(root, day, track, now, clock, earlier=None):
    """Freeze every stage of one pair that is due. {stage: state}. ``earlier``: the states of the pass before."""
    fixtures = pair_of(root, day, track)
    if not fixtures:
        return {}
    first, out, before = first_kickoff(fixtures), {}, None
    for stage, cutoff in cutoffs(day, fixtures).items():
        path = forecast_path(root, day, track, stage)
        if not path.exists():
            if now < cutoff + config.STORE_WAIT:
                out[stage] = WAITING
                continue
            if now >= first or stage == "1" and now > cutoff + config.LATEST:
                was = (earlier or {}).get(stage)
                if was == WAITING or str(was).startswith(OPEN):           # this worker followed it: say for good why there is nothing
                    once(path, not_made(day, track, stage, fixtures, cutoff, str(was)[len(OPEN):] if was != WAITING else "no pass ran between the cutoff and the kickoff", clock))
                out[stage] = MISSED
                continue
            rec = forecast(root, day, track, stage, fixtures, cutoff, clock, before)
            if V.utc(rec["made"]) >= first:              # finished after the kickoff: worthless, not saved
                out[stage] = MISSED
                continue
            if rec["status"] != "forecast" and clock() + config.AGAIN < (first if stage != "1" else cutoff + config.LATEST):
                # An answer received before the cutoff can reach the archive minutes later. Looked at again until the time is over.
                out[stage] = OPEN + str(rec["why"])
                continue
            once(path, rec)
        rec = read(path)
        out[stage] = "frozen" if valid(rec, day) else (rec or {}).get("why") or "failed its checks"
        before = rec if valid(rec, day) else before
    return out


# ------------------------------------------------------------------ a pass

def next_due(root, now):
    """The next moment at which something can be done, or None."""
    out = []
    for day in days(now):
        if config.part(root, "selection") and not selection_path(root, day).exists() and selection_due(root, day, now) != MISSED:
            out.append(max(selection_moment(root, day) + config.STORE_WAIT, now))
        if config.part(root, "midnight"):
            out += [x for x in [at_midnight.due_at(root, day, now)] if x]
        for track in TRACKS:
            if not config.part(root, "selection" if track == "own" else track + "_track"):
                continue
            fixtures = pair_of(root, day, track)
            if fixtures and now < first_kickoff(fixtures):
                out += [max(at + config.STORE_WAIT, now + config.AGAIN if at + config.STORE_WAIT <= now else now) for stage, at in cutoffs(day, fixtures).items() if not forecast_path(root, day, track, stage).exists()
                        and not (stage == "1" and now > at + config.LATEST)]
    return min(out, default=None)


def run(root=V.ROOT, now=None, env=None):
    """One pass. Returns the saved status, or None when V65.1 is switched off."""
    root, mode = Path(root), config.mode(root, env)
    if mode == "off":
        return None
    clock = _now if now is None else lambda: V.utc(now)
    at, folder = clock(), config.folder(root)
    earlier = (read(folder / "status.json") or {}).get("days") or {}
    status = {"version": config.VERSION, "mode": mode, "official_engine": "V65", "checked_at": at.isoformat(), "days": {}, "problems": []}

    def guarded(name, job):
        try:
            return job()
        except Exception as exc:  # noqa: BLE001  written down; the next pass starts again from the saved files
            status["problems"].append(f"{name}: {type(exc).__name__}: {exc}"[:300])
            return "failed"
    for day in days(at):
        row = status["days"][day] = {}
        # A full slate may take seven minutes. Freeze existing pairs first.
        if config.part(root, "selection"):
            row["own"] = guarded(f"{day} own", lambda day=day: stage_step(root, day, "own", clock(), clock, (earlier.get(day) or {}).get("own")))
        if config.part(root, "official_track"):
            row["official"] = guarded(f"{day} official", lambda day=day: stage_step(root, day, "official", clock(), clock, (earlier.get(day) or {}).get("official")))
        if config.part(root, "unofficial_track"):
            row["unofficial"] = guarded(f"{day} unofficial", lambda day=day: stage_step(root, day, "unofficial", clock(), clock, (earlier.get(day) or {}).get("unofficial")))
    for day, row in status["days"].items():
        if config.part(root, "midnight") and day >= at_midnight.FIRST:
            row["midnight"] = guarded(f"{day} midnight", lambda day=day: at_midnight.step(root, day, clock, official_pair(root, day)))
        if config.part(root, "selection"):
            row["selection"] = guarded(f"{day} selection", lambda day=day: selection_step(root, day, clock(), clock))
            if not row.get("own") and row["selection"] == DONE:
                row["own"] = guarded(f"{day} own", lambda day=day: stage_step(root, day, "own", clock(), clock))
    due = next_due(root, clock())
    status["next_due"] = due and due.isoformat()

    def report():
        import v65_1_record as record
        import v65_1_report
        board = record.board(root, clock())
        renew(folder / "scoreboard.json", json.dumps(board, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
        renew(folder / "SHADOW_REPORT.md", v65_1_report.shadow(board, mode))
    guarded("record", report)
    renew(folder / "status.json", json.dumps(status, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    return status


# ------------------------------------------------------------------ in GitHub Actions

def _git(*args):
    return subprocess.run(("git", *args), text=True, capture_output=True, timeout=600)


def publish():
    """Send ``data/v65_1`` alone on top of whatever main is now. A frozen file that main already holds stays as it is."""
    place = f"data/{config.DIR}"
    if _git("add", "--", place).returncode:
        return False
    change = _git("diff", "--cached", "--quiet", "--", place).returncode
    if change == 0:
        return True
    if change != 1 or _git("commit", "-q", "-m", "data: V65.1 shadow [skip ci]", "--", place).returncode:
        return False
    for attempt in range(1, 6):
        if _git("fetch", "-q", "origin", "main:refs/remotes/origin/main").returncode:
            time.sleep(3*attempt)
            continue
        if _git("rebase", "-q", "origin/main").returncode:
            _git("rebase", "--abort")
            _git("reset", "-q", "--hard", "origin/main")            # another run saved these files first: its records count
            return False
        if not _git("push", "-q", "origin", "HEAD:main").returncode:
            return True
        time.sleep(3*attempt)
    return False


NEAR = timedelta(minutes=75)                                     # nearer than this a pass looks every few minutes
FAR = 1800                                                       # seconds between two passes while the next stage is further away


def watch(minutes, pause=60):
    """Pass after pass, also while the next stage is still hours away. True when something is still to come at the end.

    Until 31 December 2026 a run ended when nothing was due within ``NEAR`` and left the stage to the timer. GitHub started
    that timer 7 times in 60 hours, so midnight, 60 and 25 minutes before kickoff were missed day after day."""
    end = time.monotonic() + 60*minutes
    while True:
        for delay in (5, 15, 30):
            if not _git("pull", "-q", "--rebase", "origin", "main").returncode:
                break
            _git("rebase", "--abort")
            time.sleep(delay)
        else:
            raise RuntimeError("Cannot refresh main before the shadow pass")
        status = run()
        print(json.dumps(status, sort_keys=True), flush=True)
        if status is None:
            return False
        if not publish():
            raise RuntimeError("The shadow forecasts could not be published")
        due = status["next_due"] and V.utc(status["next_due"])
        if status["problems"]:
            retry = _now() + config.AGAIN
            due = min(retry, due) if due else retry
        if due is None:
            return False
        left = (due - _now()).total_seconds()
        wait = max(pause, min(left, 300) if left <= NEAR.total_seconds() else min(left - NEAR.total_seconds() + pause, FAR))
        if time.monotonic() + wait >= end:
            return True
        time.sleep(wait)


def check(root):
    """What is wrong with the saved state, in plain words. Empty when all is well. Reads only."""
    root, out = Path(root), []
    status = read(config.folder(root) / "status.json") or {}
    out += list(status.get("problems") or ())
    for path in sorted((config.folder(root) / "forecasts").glob("????-??-??/*_?.json")):
        rec = read(path)
        if not (intact(rec) and rec.get("day") == path.parent.name and path.stem == f"{rec.get('track')}_{rec.get('stage')}" and (rec.get("status") == "no_forecast" or valid(rec, path.parent.name))):
            out.append(f"{path.parent.name}/{path.name} fails its own check")
    for name in ("selection", "grids"):
        for path in sorted((config.folder(root) / name).glob("????-??-??.json")):
            rec = read(path)
            if not intact(rec) or rec.get("day") != path.stem:
                out.append(f"{name}/{path.name} was changed after it was saved")
            elif name == "selection" and rec["grids_sha256"] != (read(grids_path(root, path.stem)) or {}).get("record_sha256"):
                out.append(f"selection/{path.name} does not belong to the saved grids")
    return out + at_midnight.faults(root)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--root", default=str(V.ROOT))
    p.add_argument("--at", help="act as if it were this UTC time (tests)")
    p.add_argument("--watch", type=int, metavar="MINUTES")
    p.add_argument("--status", action="store_true")
    p.add_argument("--check", action="store_true", help="verify every saved record; an error code when one fails")
    args = p.parse_args(argv)
    if args.check:
        wrong = check(args.root)
        print("\n".join(f"::error::{x}" for x in wrong) or "Every saved V65.1 record passed its check")
        raise SystemExit(bool(wrong))
    if args.status:
        import v65_1_record as record
        print(json.dumps({"mode": config.mode(args.root), "board": record.board(Path(args.root), _now())}, indent=1, default=str))
    elif args.watch is not None:
        again = watch(args.watch)
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
                f.write(f"again={'true' if again else 'false'}\n")
    else:
        print(json.dumps(run(args.root, args.at), indent=1, default=str))


if __name__ == "__main__":
    main()
