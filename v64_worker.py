"""V64's named unofficial lock and independent same-cutoff comparisons with V63.

    python v64_worker.py                    one pass: forecasts that are due, the lock, results, the private report
    python v64_worker.py --watch 280        pass after pass while a named pair is open (the workflow does this)
    python v64_worker.py --status           what is saved, without writing

* The named pick comes only from ``v59_owner_pair.EXTRAS``, which the owner fills. V64 never chooses, adds or
  swaps a match. The private comparison follows V63 separately, even without a named unofficial pair.
* It writes only below ``data/v64``. V63's code, folders, locks, results and provider requests are not touched,
  and no V63 module imports this one.
* A forecast has a fixed cutoff: 120, 60 and 30 minutes before the pair's first kickoff, and the moment V63's
  rules locked the same unofficial pair. It uses what was received by then, and is written before kickoff, once.
* The lock is the 60-minute forecast. If that had too little evidence: the 30-minute one, then the latest
  earlier one. No lock is made in the last 20 minutes, and none is ever replaced.
* Beside every V64 forecast the record keeps V63's own rule on the same two matches at the same cutoff.
"""
import argparse
import csv
from datetime import datetime, timedelta, timezone
import io
import json
import math
import os
from pathlib import Path
import subprocess
import time

import v47_pro_five as V
import v51_settle as settle
import v59_owner_pair as owner
import v64_config as config
import v64_data as data
import v64_model as model

BAD = (*V.BAD, *model.BAD, OSError, StopIteration)
SIDES = ("home_team", "away_team")
KEPT = ("fixture_id", "home_team_id", "away_team_id", *SIDES, "kickoff_utc", "league_id", "provider")
SOURCE_FILES = ("v64_comparison.py", "v64_news.py", "v64_model.py", "v64_data.py", "v64_config.py", "v64_worker.py")


# ------------------------------------------------------------------ files

def read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def seal(body):
    return {**body, "record_sha256": V.digest(body)}


def intact(rec):
    return isinstance(rec, dict) and V.digest({k: v for k, v in rec.items() if k != "record_sha256"}) == rec.get("record_sha256")


def once(path, rec):
    """Create the file, complete, or leave the one that is there. True when it is new."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(json.dumps(rec, indent=1, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        os.link(tmp, path)                      # fails when the name exists: a lock is never overwritten
        return True
    except FileExistsError:
        return False
    finally:
        tmp.unlink(missing_ok=True)


def renew(path, text):
    """Replace a report. Never used for forecasts or locks."""
    path = Path(path)
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def weights(root):
    """The reviewed weights, or an error. Damaged, incomplete or foreign ones are never used."""
    rec = read(config.folder(root) / "weights.json")
    if not intact(rec) or rec.get("version") != config.VERSION:
        raise ValueError("V64's weights are missing or damaged")
    mixture = rec["mixture"]
    if set(mixture) != {"scores", "market", "strength"} or not all(math.isfinite(w) and w >= 0 for w in mixture.values()) or not sum(mixture.values()) > 0:
        raise ValueError("V64's weights are not usable")
    return rec


# ------------------------------------------------------------------ the owner's pair

def plain(found):
    return {"asked": found["asked"], "games": [dict(g) for g in found["games"]]}


def pair_folder(root, day, found):
    """Forecasts of one named pair. Another pair named for the same day gets its own folder."""
    return config.folder(root) / "forecasts" / str(day) / V.digest(plain(found))[:12]


def lock_path(root, day):
    return config.folder(root) / "locks" / f"{day}.json"


def v63_part(rec):
    """V63's own sealed answer. From 29 December 2026 V65 issues the pick and keeps V63's lock inside its record."""
    return rec["v63_reference"] if isinstance(rec, dict) and isinstance(rec.get("v63_reference"), dict) else rec


def _v63_record(root, day):
    from zz_agent_tools import DIR, UNOFFICIAL_DIR
    return v63_part(read(Path(root) / DIR / UNOFFICIAL_DIR / "decisions" / f"{day}.json"))


def cutoffs(root, day, first, found):
    """{window: cutoff}. V63's moment is known once its rules have locked the same pair."""
    out = {name: first - timedelta(minutes=minutes) for name, minutes in config.WINDOWS.items()}
    asked, theirs = V.utc(found["asked"]), _v63_record(root, day)
    try:
        if theirs["pair"] == plain(found) and V.utc(theirs["cutoff"]) < first:
            out[config.SAME_AS_V63] = V.utc(theirs["cutoff"])
    except (KeyError, *V.BAD):
        pass
    return {name: at for name, at in out.items() if at >= asked}


# ------------------------------------------------------------------ one forecast

EVIDENCE = (("exact-score prices", lambda p, s, n: bool(p["scores"])), ("goal prices", lambda p, s, n: bool(p["offered"])),
            ("team strengths", lambda p, s, n: s is not None), ("measured expected goals", lambda p, s, n: p["measured"] >= 5),
            ("injury list", lambda p, s, n: n["missing"] is not None), ("confirmed line-ups", lambda p, s, n: n["lineups_confirmed"]))
LABELS = ((5, "high"), (3, "medium"), (0, "low"))


class History:
    """The finished matches known at a cutoff, learned once for both matches of a pair."""

    def __init__(self, root, cutoff, settings):
        self.at, matches = data.day_number(cutoff), data.history(root, cutoff)
        self.model, self.measured = model.Strength(settings["strength"]), {}
        for m in matches:
            self.model.learn(m)
            if m[7] and m[7][0] is not None and m[7][1] is not None:
                for team in m[2:4]:
                    self.measured[team] = self.measured.get(team, 0) + 1
        self.matches, self.newest = len(matches), max((m[1] for m in matches), default=None)

    def of(self, fixture):
        home, away = str(fixture["home_team_id"]), str(fixture["away_team_id"])
        return (self.model.rates(home, away, int(fixture.get("league_id") or 0), data.day_number(fixture["kickoff_utc"])),
                min(self.measured.get(home, 0), self.measured.get(away, 0)))


def leg(root, fixture, cutoff, settings, past):
    """One match, or the reason why there is too little evidence for it."""
    found, news = data.prices_at(root, fixture, cutoff), data.team_news(root, fixture, cutoff)
    offered = data.offers(found["books"], settings["margin_method"])
    offered = offered if all(k in offered for k in ("home", "draw", "away")) and any(k.startswith("over_") for k in offered) else {}
    name = f"{fixture['home_team']} v {fixture['away_team']}"
    if not found["scores"] and not offered:
        return None, f"{name}: fewer than three bookmakers with recent prices"
    seen, measured = past.of(fixture)
    parts, rates = model.sources(found["scores"], offered, seen, settings)
    q = model.combine(parts, settings["mixture"])
    known = {"scores": found["scores"], "offered": offered, "measured": measured}
    have = [label for label, test in EVIDENCE if test(known, parts["strength"], news)]
    return {"fixture": {k: fixture.get(k) for k in KEPT}, "grid": [[round(float(p), 12) for p in row] for row in q],
            "sources": {k: None if x is None else [[round(float(p), 9) for p in row] for row in x] for k, x in parts.items()},
            "goal_rates": {k: x and [round(float(r), 4) for r in x] for k, x in rates.items()}, "team_matches": list(seen[4:]),
            "outlook": model.outlook(q), "news": news,
            "prices": {"state": found["state"], "exact_books": found["exact_books"], "goal_books": found["goal_books"],
                       "newest_update": _iso(found["newest_update"]), "newest_receipt": _iso(found["newest_receipt"]),
                       "exact_sha256": found["exact_sha256"], "goal_sha256": found["goal_sha256"]},
            "evidence": {"have": have, "missing": [label for label, _ in EVIDENCE if label not in have],
                         "label": next(word for n, word in LABELS if len(have) >= n)}}, None


def _iso(value):
    return None if value is None else V.utc(value).isoformat()


def lines_of(a, b):
    """The five lines of two grids as text with their chances, or None."""
    five = model.five_lines(a, b)
    return five and {"lines": [[model.text(x), model.text(y)] for _, x, y in five], "chances": [round(p, 9) for p, _, _ in five],
                     "first": [round(float(model.grid(a)[x]), 6) for _, x, _ in five], "second": [round(float(model.grid(b)[y]), 6) for _, _, y in five],
                     "any_line": round(sum(p for p, _, _ in five), 9), "no_line": round(1 - sum(p for p, _, _ in five), 9)}


def v63_beside(root, day, window, cutoff, found):
    """V63's rule for the same pair at the same cutoff: its saved unofficial lock, or worked out by its own code.

    Read only. A failure here is written down and changes nothing in V64's forecast."""
    try:
        if window == config.SAME_AS_V63:
            import unofficial_pair
            rec = _v63_record(root, day)
            if not unofficial_pair.valid(rec, day):
                return {"from": "saved lock", "lines": None, "why": "invalid reference"}
            return {"from": "saved lock", "sha256": rec["record_sha256"], "lines": rec["lines"], "any_line": rec["coverage"],
                    "grids": [x["grid"] for x in rec["legs"]]}
        import v61_owner_lock as midnight
        import v63_double as hybrid
        _, legs, blocked = midnight.scan(root, cutoff, day, found)
        if len(legs) != 2:
            return {"from": "same rule", "lines": None, "why": "; ".join(f"{k}: {v}" for k, v in blocked.items()) or "no forecast"}
        grids = [hybrid.blend(x)["grid"] for x in legs]
        got = lines_of(*grids)
        return {"from": "same rule", "lines": got and got["lines"], "any_line": got and got["any_line"], "grids": grids}
    except Exception as exc:  # noqa: BLE001  the comparison can never cost V64 its forecast
        return {"from": "same rule", "lines": None, "why": type(exc).__name__}


def code_mark():
    here = Path(__file__).parent
    return V.digest({name: (here / name).read_text(encoding="utf-8") for name in SOURCE_FILES})[:16]


def forecast(root, day, found, window, cutoff, clock, settings, listed=None, *, reference=None):
    """A sealed record of one window: five lines, or why there are none. ``listed``: the fixtures, for a replay."""
    body = {"version": config.VERSION, "official": False, "research_only": True, "day": str(day), "pair": plain(found), "window": window,
            "cutoff": cutoff.isoformat(), "weights_sha256": settings["record_sha256"], "code": code_mark(), "legs": [], "status": "no_pick"}
    fixtures, why = [], []
    for _, fixture, problem in listed or owner.resolve(root, cutoff, day, found):
        if fixture is None:
            why.append(problem[1])
        elif listed is None and fixture.get("provider") is None:
            # owner.resolve reads V47's API-Football day lists. Their compact
            # fixture rows omit this label. Keep it explicit on the new copy.
            fixtures.append({**fixture, "provider": "API-Football"})
        else:
            fixtures.append(fixture)
    if not why and len({str(f[k]) for f in fixtures for k in ("home_team_id", "away_team_id")}) != 4:
        why.append("the two matches share a team")
    if not why:
        past = History(root, cutoff, settings)
        body["history"] = {"matches": past.matches}
        for f in fixtures:
            got, problem = leg(root, f, cutoff, settings, past)
            why.append(problem) if problem else body["legs"].append(got)
    if not why:
        got = lines_of(*(x["grid"] for x in body["legs"]))
        if got:
            names = [(x["fixture"]["home_team"], x["fixture"]["away_team"]) for x in body["legs"]]
            scores = [tuple(tuple(map(int, s.split("-"))) for s in line) for line in got["lines"]]
            body.update(got, status="forecast", warnings=model.dependence(*(x["grid"] for x in body["legs"]), scores, names))
        else:
            why.append("ten or more goals could outrank a line")
    body["why"] = "; ".join(why) or None
    body["v63"] = reference if reference is not None else v63_beside(root, day, window, cutoff, found)
    return seal({**body, "made": clock().isoformat()})


def _now():
    return datetime.now(timezone.utc)


def valid(rec, day, found):
    """The record's own numbers worked out again, its pair, and its times. For forecasts and for locks."""
    try:
        if not (intact(rec) and rec["version"] == config.VERSION and rec["official"] is False and rec["day"] == str(day) and rec["pair"] == plain(found)
                and rec["status"] == "forecast" and len(rec["legs"]) == 2):
            return False
        kicks = [V.utc(x["fixture"]["kickoff_utc"]) for x in rec["legs"]]
        if not (all(owner.matches(x["fixture"], str(day), found) for x in rec["legs"]) and V.utc(rec["cutoff"]) <= V.utc(rec["made"]) < min(kicks)
                and len({str(x["fixture"][k]) for x in rec["legs"] for k in ("home_team_id", "away_team_id")}) == 4):
            return False
        for x in rec["legs"]:
            for at in (x["prices"]["newest_update"], x["prices"]["newest_receipt"], x["news"]["lineups_received"], x["news"]["injuries_received"]):
                if at is not None and V.utc(at) > V.utc(rec["cutoff"]):
                    return False
        got = lines_of(*(x["grid"] for x in rec["legs"]))
        return bool(got) and len({tuple(x) for x in got["lines"]}) == 5 and got["lines"] == rec["lines"] and abs(got["any_line"] - rec["any_line"]) < 1e-8
    except BAD:
        return False


# ------------------------------------------------------------------ one pass

def lock(root, day, found, first, now, clock=_now):
    """Make the day's one lock from a saved forecast, or say why not yet."""
    path, folder = lock_path(root, day), pair_folder(root, day, found)
    if path.exists():
        return "locked" if valid_lock(root, day) else "invalid"
    if now > first - config.LAST_LOCK:
        return "closed"
    saved = {name: read(folder / f"{name}.json") for name in (*config.WINDOWS, config.SAME_AS_V63)}
    good = {name: rec for name, rec in saved.items() if valid(rec, day, found)}
    choice = config.LOCK_WINDOW if config.LOCK_WINDOW in good else None
    if choice is None:
        # Not due yet, or it had too little evidence: wait for the last window, then take the latest good forecast.
        if now < first - timedelta(minutes=config.WINDOWS["30"]) + config.PUBLISH_WAIT:
            return "waiting"
        choice = max(good, key=lambda name: good[name]["cutoff"], default=None)
    if choice is None:
        return "no_pick"
    rec = {k: v for k, v in saved[choice].items() if k != "record_sha256"}
    once(path, seal({**rec, "forecast_sha256": saved[choice]["record_sha256"], "locked": clock().isoformat()}))
    return "locked" if valid_lock(root, day) else "invalid"


def valid_lock(root, day):
    rec, found = read(lock_path(root, day)), owner.extra(day)
    try:
        first = min(V.utc(x["fixture"]["kickoff_utc"]) for x in rec["legs"])
        return found is not None and valid(rec, day, found) and V.utc(rec["made"]) <= V.utc(rec["locked"]) <= first - config.LAST_LOCK
    except BAD:
        return False


def step(root, now, settings, clock=_now):
    """Everything due at ``now``. One plain row for each day with a pair the owner named as unofficial."""
    rows = []
    for day in owner.days_ahead(now):
        found = owner.extra(day)
        if not found or V.utc(found["asked"]) > now:
            continue
        row = {"day": day, "teams": [f"{g['home_team']} v {g['away_team']}" for g in found["games"]], "windows": {}}
        rows.append(row)
        first = owner.first_kickoff(root, day, found)
        if first is None:
            row["state"] = "waiting for the fixture list"
            continue
        row.update(first=first.isoformat(), locks_at=(first - timedelta(minutes=config.WINDOWS[config.LOCK_WINDOW])).isoformat(),
                   last_lock=(first - config.LAST_LOCK).isoformat())
        for name, cutoff in cutoffs(root, day, first, found).items():
            path = pair_folder(root, day, found) / f"{name}.json"
            if not path.exists() and cutoff + config.PUBLISH_WAIT <= now < first:
                rec = forecast(root, day, found, name, cutoff, clock, settings)
                if V.utc(rec["made"]) < first:            # finished after kickoff: worthless, not saved
                    once(path, rec)
            saved = read(path)
            row["windows"][name] = ("due" if saved is None and now < first else "missed" if saved is None else
                                    "ready" if valid(saved, day, found) else saved.get("why") or "failed its checks")
        row["state"] = lock(root, day, found, first, now, clock)
    return rows


def graded(root, rec, finals, now):
    """One forecast or lock against the verified 90-minute scores. The scores never go back into a forecast."""
    states = [settle.leg_state(root, x["fixture"], rec["made"], finals, now) for x in rec["legs"]]
    out = {"state": settle.pair_state(states), "scores": [s["score"] for s in states]}
    if out["state"] != "verified":
        return out
    real = [tuple(min(int(n), model.G - 1) for n in s.split("-")) for s in out["scores"]]
    out["hit"] = out["scores"] in rec["lines"]
    out["rank"], chance = model.joint_rank(*(x["grid"] for x in rec["legs"]), *real)
    out["log_loss"] = round(-math.log(max(chance, 1e-12)), 5)
    theirs = rec.get("v63") or {}
    if theirs.get("lines") and theirs.get("grids"):
        rank, chance = model.joint_rank(*theirs["grids"], *real)
        out["v63"] = {"hit": out["scores"] in theirs["lines"], "rank": rank, "log_loss": round(-math.log(max(chance, 1e-12)), 5), "any_line": theirs["any_line"]}
    return out


def results(root, now, finals=None):
    """Every saved lock and forecast with its result, newest day last. Works only on stored files."""
    finals = V._results(Path(root)) if finals is None else finals
    out = []
    for day in sorted(owner.EXTRAS):
        found = owner.extra(day)
        saved, ok = read(lock_path(root, day)), lock_path(root, day).exists() and valid_lock(root, day)
        forecasts = {}
        for name in (config.SAME_AS_V63, *config.WINDOWS):
            rec = read(pair_folder(root, day, found) / f"{name}.json")
            if rec is not None:
                forecasts[name] = graded(root, rec, finals, now) if valid(rec, day, found) else {"state": "no_pick", "why": rec.get("why") or "failed its checks"}
        if saved is not None or forecasts:
            out.append({"day": day, "lock": graded(root, saved, finals, now) if ok else {"state": "invalid" if saved is not None else "no_pick"},
                        "record": saved if ok else None, "forecasts": forecasts})
    return out


FIELDS = ("day", "result", "match_1", "score_1", "match_2", "score_2", "line_1", "line_2", "line_3", "line_4", "line_5", "chance_any_line", "rank",
          "forecast", "locked_at", "v63_same_moment", "decision_sha256")


def record_table(rows):
    """V64's own permanent hit/miss list. V63's lists are elsewhere and never read or written here."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(FIELDS)
    word = lambda x: "" if x is None else "HIT" if x else "MISS"                                          # noqa: E731
    for r in rows:
        rec, got = r["record"], r["lock"]
        if rec is None:
            writer.writerow([r["day"], "INVALID" if got["state"] == "invalid" else "NO PICK", *[""]*(len(FIELDS) - 2)])
            continue
        names, scores = [f"{x['fixture']['home_team']} v {x['fixture']['away_team']}" for x in rec["legs"]], [s or "" for s in got["scores"]]
        writer.writerow([r["day"], word(got.get("hit")) or got["state"].upper(), names[0], scores[0], names[1], scores[1],
                         *[" & ".join(x) for x in rec["lines"]], f"{rec['any_line']:.6f}", got.get("rank", ""), rec["window"], rec["locked"],
                         word((got.get("v63") or {}).get("hit")), rec["record_sha256"]])
    return out.getvalue()


def run(root=V.ROOT, now=None, env=None):
    """One pass. Returns the status that is also saved, or None when V64 is switched off."""
    root, mode = Path(root), config.worker_mode(root, env)
    if mode == "off":
        return None
    clock = _now if now is None else lambda: V.utc(now)
    now = clock()
    folder = config.folder(root)
    status = {"version": config.VERSION, "mode": mode, "official_engine": "V63", "checked_at": now.isoformat(),
              "scope": "named unofficial pick and private paired evaluation", "problem": None}
    try:
        settings = weights(root)
        status["pairs"] = step(root, now, settings, clock)
    except Exception as exc:  # noqa: BLE001  written down; the next pass starts again from the saved files
        status.update(pairs=[], problem=f"{type(exc).__name__}: {exc}"[:300])
    finals = V._results(root)
    found = results(root, now, finals)
    if found:
        import v64_report
        renew(folder / "record.csv", record_table(found))
        renew(folder / "SHADOW_REPORT.md", v64_report.shadow(found, mode))
    if not status["problem"]:
        try:
            import v64_comparison
            status["comparison"] = v64_comparison.update(root, now, clock, settings, finals)
        except Exception as exc:  # isolate research from the named lock, report a failed pass
            status["problem"] = "comparison: " + type(exc).__name__
    renew(folder / "status.json", json.dumps(status, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    return status


# ------------------------------------------------------------------ staying awake while a pair is open

def open_pairs(root, now):
    """Is a named unofficial pair still to be forecast, or still without its verified result?"""
    for day in owner.days_ahead(now):
        found = owner.extra(day)
        first = found and owner.first_kickoff(root, day, found)
        if found and (first is None or now < first):
            return True
    import v64_comparison
    return v64_comparison.near_decision(root, now) or any(r["lock"]["state"] == "pending" for r in results(root, now)[-3:])


def _git(*args):
    return subprocess.run(("git", *args), text=True, capture_output=True, timeout=600)


def publish():
    """Send ``data/v64`` alone on top of whatever main is now. A lock that main already holds stays as it is."""
    if _git("add", "--", "data/v64").returncode:
        return False
    change = _git("diff", "--cached", "--quiet", "--", "data/v64").returncode
    if change == 0:
        return True
    if change != 1 or _git("commit", "-q", "-m", "data: V64 shadow [skip ci]", "--", "data/v64").returncode:
        return False
    for attempt in range(1, 6):
        _git("fetch", "-q", "origin", "main")
        if _git("rebase", "-q", "origin/main").returncode:
            _git("rebase", "--abort")
            _git("reset", "-q", "--hard", "origin/main")     # another run saved these files first: its records count
            return False
        if not _git("push", "-q", "origin", "HEAD:main").returncode:
            return True
        time.sleep(3*attempt)
    return False


def watch(minutes, pause=240):
    """Pass after pass until no pair is open or the time is up. True when a pair is still open at the end."""
    end = time.monotonic() + 60*minutes
    while True:
        if _git("pull", "-q", "--rebase", "origin", "main").returncode:
            _git("rebase", "--abort")
            raise RuntimeError("Cannot refresh main before the shadow check")
        status = run()
        print(json.dumps(status, sort_keys=True), flush=True)
        if not publish():
            raise RuntimeError("Shadow report could not be published")
        if status and status.get("problem"):
            raise RuntimeError("Shadow check failed. See the published status.")
        if status is None or not open_pairs(V.ROOT, _now()):
            return False
        if time.monotonic() + pause >= end:
            return True
        time.sleep(pause)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--root", default=str(V.ROOT))
    p.add_argument("--at", help="act as if it were this UTC time (tests)")
    p.add_argument("--watch", type=int, metavar="MINUTES")
    p.add_argument("--status", action="store_true")
    args = p.parse_args(argv)
    if args.status:
        rows = [{k: v for k, v in r.items() if k != "record"} for r in results(args.root, _now())]
        print(json.dumps({"mode": config.worker_mode(args.root), "results": rows}, indent=1, default=str))
    elif args.watch is not None:
        again = watch(args.watch)
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
                f.write(f"again={'true' if again else 'false'}\n")
    else:
        print(json.dumps(run(args.root, args.at), indent=1, default=str))


if __name__ == "__main__":
    main()
