"""Pre-registered shadow comparisons of V58, and one report per kind of pick. Research only.

    python v62_shadow.py [--root data] [--at <UTC time>]

Rules: ``research/v62_shadow_protocol.json``, fixed on 23 Dec 2026 before a midnight lock existed.
Reads stored files, writes nothing, changes no forecast, weight or pick.

* **Same matches, same cutoff**: the V58 grid (frozen as such, or rebuilt from the inputs frozen with an
  earlier V52 record), the bookmaker grid frozen beside it, and V58 re-sharpened by one power learned on
  earlier Sydney days whose finals and corrections had been received before the day's first cutoff.
* **Midnight against later**: the grid saved in a midnight lock against the same match's grid frozen an
  hour before kickoff. Both exist before the result; nothing is recomputed.
* **Kinds of pick** are never added together: each has its own engine, dates, sample and cutoff.

A match counts once. Uncertainty is a bootstrap over whole Sydney days, because matches of one day share
their prices and weather. Too little data gives "insufficient", never a verdict.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v51_settle as settle
import v52_score_shape as shape
import v53_slate as slate
import v56_double as base
from zz_agent_tools import read, wilson

PROTOCOL = Path(__file__).with_name("research") / "v62_shadow_protocol.json"
POWERS = tuple(round(x, 2) for x in np.arange(.80, 1.2001, .05))
MIN_TRAIN, MIN_TRAIN_DAYS = 200, 5
MIN_DAYS, MIN_GAMES = 28, 1000
DRAWS, SEED = 4000, 20261223


def power(q, p):
    q = np.where(q > 0, q, 0.) ** p
    return q/q.sum()


def games(root, now, finals):
    """Prospective frozen matches with a usable final, once each, oldest first."""
    out, seen = [], set()
    for path in sorted((Path(root) / V.OUT_NAME / "v52_game_sets").glob("*/*.json")):
        rec = read(path)
        try:
            f = rec["fixture"]
            fid, cutoff = str(f["fixture_id"]), V.utc(rec["cutoff_utc"])
            if (fid in seen or rec["status"] != "frozen" or rec["prospective"] is not True or not slate.intact(rec)
                    or not cutoff <= V.utc(rec["predicted_at_utc"]) < V.utc(f["kickoff_utc"])):
                continue
            got = settle.leg_state(root, f, rec["predicted_at_utc"], finals, now)
            if got["state"] != "verified":
                continue
            row = finals[("API-Football", fid)]
            h, a = map(int, got["score"].split("-"))
            seen.add(fid)
            out.append({"id": fid, "day": rec["sydney_date"], "cutoff": cutoff, "kickoff": V.utc(f["kickoff_utc"]), "fixture": f,
                        "known": max(V.utc(row["verified_at_utc"]), V.utc(row.get("corrected_at_utc") or row["verified_at_utc"])),
                        "engine": rec.get("prediction_engine") or "V52 inputs, V58 rule", "score": (min(h, 10), min(a, 10)),
                        "v58": base.base_grid(rec)[0], "market": shape.grid(rec["market_grid"])})
        except base.BAD:
            continue
    return sorted(out, key=lambda r: (r["cutoff"], r["id"]))


def recalibrate(rows):
    """Adds ``recalibrated`` to the rows of every day with enough earlier evidence. Expanding window."""
    losses = {id(r): [-np.log(max(power(r["v58"], p)[r["score"]], 1e-12)) for p in POWERS] for r in rows}
    chosen, days = {}, defaultdict(list)
    for r in rows:
        days[r["day"]].append(r)
    for day, held in sorted(days.items()):
        first = min(r["cutoff"] for r in held)
        past = [r for r in rows if r["day"] < day and r["known"] < first]
        if len(past) < MIN_TRAIN or len({r["day"] for r in past}) < MIN_TRAIN_DAYS:
            continue
        best = int(np.argmin(np.mean([losses[id(r)] for r in past], axis=0)))
        chosen[day] = POWERS[best]
        for r in held:
            r["recalibrated"] = power(r["v58"], POWERS[best])
    return chosen


def interval(rows, value):
    """Mean of ``value`` and its 95% range from resampling whole Sydney days."""
    days = defaultdict(list)
    for r in rows:
        days[r["day"]].append(value(r))
    if len(days) < 2:
        return None
    sums, sizes = (np.array([f(x) for x in days.values()], dtype=float) for f in (sum, len))
    pick = np.random.default_rng(SEED).integers(0, len(days), (DRAWS, len(days)))
    means = sums[pick].sum(1)/sizes[pick].sum(1)
    return {"mean": round(float(sums.sum()/sizes.sum()), 5), "low": round(float(np.quantile(means, .025)), 5),
            "high": round(float(np.quantile(means, .975)), 5), "days": len(days), "games": int(sizes.sum())}


def single(rows, name):
    """Full-grid log loss, exact and top-five hits, and forecast against observed by result."""
    n, loss, exact, five, mass, sides, real, ranks = 0, 0., 0, 0, 0., np.zeros(3), np.zeros(3), []
    for r in rows:
        q, s = r[name], r["score"]
        # Grade exactly the published number of exact cells, even at ties.
        top = slate._leg_top(q)[0]
        rank = int((q > q[s] + 1e-15).sum()) + 1
        n += 1
        loss -= np.log(max(q[s], 1e-12))
        exact += int(s == top[0][1])
        five += int(any(s == cell for _, cell in top))
        mass += sum(p for p, _ in top)
        for i, m in enumerate(shape.OUTCOMES):
            sides[i] += q[m].sum()
            real[i] += bool(m[s])
        ranks.append(rank)
    return {"games": n, "log_loss": round(loss/n, 5), "exact": exact, "exact_range": wilson(exact, n),
            "top_five": five, "top_five_expected": round(mass, 1), "median_rank": float(np.median(ranks)),
            "home_draw_away_expected": [round(x, 1) for x in sides], "home_draw_away_real": [int(x) for x in real]}


def doubles(rows, name):
    """Five lines on disjoint pairs kicking off together, the pairs chosen by fixture id alone."""
    groups = defaultdict(list)
    for r in rows:
        groups[r["day"], r["kickoff"]].append(r)
    out = []
    for _, group in sorted(groups.items()):
        ordered = sorted(group, key=lambda r: r["id"])
        for a, b in zip(ordered[::2], ordered[1::2]):
            if base.distinct(a["fixture"], b["fixture"]):
                got = slate.five_of(slate._leg_top(a[name]), slate._leg_top(b[name]))
                if got:
                    out.append({"day": a["day"], "p": got[0], "hit": any((a["score"], b["score"]) == (u, v) for _, u, v, _, _ in got[1])})
    n, hits = len(out), sum(r["hit"] for r in out)
    return {"sets": n, "hits": hits, "range": wilson(hits, n), "expected": round(sum(r["p"] for r in out), 1),
            "brier": round(float(np.mean([(r["p"]-r["hit"])**2 for r in out])), 5) if n else None,
            "hits_per_calendar_day": round(hits/len({r["day"] for r in out}), 2) if n else None}


def _minimum(days, games):
    if days >= MIN_DAYS and games >= MIN_GAMES:
        return "ready for review"
    return f"insufficient: {days} of {MIN_DAYS} unseen days and {games} of {MIN_GAMES} matches"


def compare(rows, *, registered_through=None):
    """Keep archive results for exploration. In report(), only new data can count towards review."""
    chosen = recalibrate(rows)
    held = [r for r in rows if "recalibrated" in r]
    out = {"engine": "V58 rule on frozen inputs", "from": rows[0]["day"] if rows else None, "to": rows[-1]["day"] if rows else None,
           "cutoff": "each match's own lock, an hour before kickoff", "games": len(rows), "powers_by_day": chosen,
           "all": {k: {"single": single(rows, k), "doubles": doubles(rows, k)} for k in ("v58", "market")} if rows else None}
    if held:
        out["held_out"] = {k: {"single": single(held, k), "doubles": doubles(held, k)} for k in ("v58", "market", "recalibrated")}
        def gain(better, worse):
            return lambda r: float(np.log(max(r[better][r["score"]], 1e-12)) - np.log(max(r[worse][r["score"]], 1e-12)))
        out["paired_gain_per_match"] = {"recalibrated over v58": interval(held, gain("recalibrated", "v58")),
                                        "v58 over market": interval(held, gain("v58", "market"))}
    forward = [r for r in held if registered_through is None or
               (r["day"] > registered_through and V.sydney_day(r["cutoff"]) > registered_through)]
    days = len({r["day"] for r in forward})
    out["forward"] = {"after_sydney_date": registered_through, "days": days, "matches": len(forward),
                      "excluded_archive_matches": len(held) - len(forward)}
    if forward:
        out["forward"]["metrics"] = {k: {"single": single(forward, k), "doubles": doubles(forward, k)}
                                     for k in ("v58", "market", "recalibrated")}
        out["forward"]["paired_gain_per_match"] = {
            "recalibrated over v58": interval(forward, gain("recalibrated", "v58")),
            "v58 over market": interval(forward, gain("v58", "market"))}
    out["verdict"] = _minimum(days, len(forward))
    return out


def _later_grid(leg, late, day, early_cutoff):
    """Require the same regulation fixture, with a genuine hour-before forecast."""
    if not slate.intact(late) or late.get("prospective") is not True or late.get("status") != "frozen":
        return None
    f, other = leg["fixture"], late.get("fixture") or {}
    if any(str(f[k]) != str(other.get(k)) for k in ("fixture_id", "provider", "home_team_id", "away_team_id")):
        return None
    ko, cutoff = V.utc(f["kickoff_utc"]), V.utc(late["cutoff_utc"])
    if not (V.utc(other["kickoff_utc"]) == ko and late["sydney_date"] == day == V.sydney_day(ko)
            and early_cutoff < cutoff == ko - timedelta(minutes=60)
            and cutoff <= V.utc(late["predicted_at_utc"]) < ko):
        return None
    return base.base_grid(late)[0]


def timing(root, now, finals):
    """Every match of a midnight lock: its grid in the lock against its grid frozen an hour before kickoff."""
    import v57_big_five as five
    import v61_owner_lock as midnight
    rows, seen, missing = [], set(), 0
    for path in sorted((five.folder(root) / "decisions").glob("*.json")):
        rec = read(path)
        if not midnight.is_lock(rec) or not midnight.validate(rec, path.stem, five.folder(root), now):
            continue
        # Timing must keep the same V58 model on both sides, even for V63 decisions.
        for leg in (lambda own: own.get("v58_reference", own))(rec.get("v63_reference", rec))["legs"]:
            fid = str(leg["fixture"]["fixture_id"])
            late = read(Path(root) / V.OUT_NAME / "v52_game_sets" / path.stem / f"{fid}.json")
            got = settle.leg_state(root, leg["fixture"], rec["issued"], finals, now)
            if fid in seen:
                continue
            seen.add(fid)
            try:
                q = _later_grid(leg, late, path.stem, V.utc(rec["cutoff"]))
            except base.BAD:
                q = None
            if q is None or got["state"] != "verified":
                missing += 1
                continue
            rows.append({"day": path.stem, "early": shape.grid(leg["grid"]), "late": q,
                         "score": tuple(min(int(x), 10) for x in got["score"].split("-"))})
    out = {"matches": len(rows), "excluded_or_pending": missing, "days": len({r["day"] for r in rows})}
    if rows:
        out.update({k: single(rows, k) for k in ("early", "late")}, late_over_early=interval(
            rows, lambda r: float(np.log(max(1e-12, r["late"][r["score"]])) - np.log(max(1e-12, r["early"][r["score"]])))))
    out["verdict"] = _minimum(out["days"], out["matches"])
    return out


def kinds(root, now, finals):
    """Each kind of pick by itself: engine, dates, sample, cutoff, results and skipped days."""
    import v57_big_five as five
    import v59_owner_pair as owner
    import v62_late_locks as late
    import website_routing as routing
    out, registration = {}, read(five.folder(root) / "registration.json")
    def add(kind, engine, cutoff, day, state, hit=None, coverage=None, why=None):
        row = out.setdefault(kind, {"engine": engine, "cutoff": cutoff, "from": day, "to": day, "settled": 0, "wins": 0, "expected": 0.,
                                    "pending": 0, "void": 0, "invalid": 0, "skipped": {}})
        row["from"], row["to"] = min(row["from"], day), max(row["to"], day)
        if state == "verified":
            row["settled"], row["wins"], row["expected"] = row["settled"]+1, row["wins"]+hit, round(row["expected"]+coverage, 4)
        elif state == "skipped":
            row["skipped"][why] = row["skipped"].get(why, 0) + 1
        else:
            row[state] += 1
    for path in sorted((five.folder(root) / "decisions").glob("*.json")):
        day, rec = path.stem, read(path)
        engine = routing.five_engine(day, rec)
        kind = f"official {engine}, " + {"owner": "owner-named pair", "V65": "pair V65 named a day ahead"}.get(owner.by(day), "chosen by the app")
        cutoff = "midnight Sydney" if owner.early(day) else "20 to 25 minutes before the first kickoff" if engine in ("V58", "V63", "V65") else "20 to 45 minutes before the first kickoff"
        try:
            if not five.validate(root, rec, day, registration, now):
                raise ValueError
            if rec["status"] == "skipped":
                add(kind, engine, cutoff, day, "skipped", why=rec["reason"])
                continue
            states = [settle.leg_state(root, x["fixture"], rec["issued"], finals, now) for x in rec["legs"]]
            state = settle.pair_state(states)
            add(kind, engine, cutoff, day, state, [s["score"] for s in states] in rec["lines"], rec["coverage"])
        except base.BAD:
            add(kind, engine, cutoff, day, "invalid")
    for folder, kind, engine in (("v52_sets", "V52 daily double (official 14-21 Dec 2026, challenger since)", "V52"),
                                 ("v52_world_sets", "V52 worldwide double (research)", "V52")):
        for row in settle.grade_pair_dir(root, folder, now, finals)[0]:
            add(kind, engine, "60 minutes before the first kickoff", row["day"], row["status"], row["five"]["hit"], row["five"]["estimated_coverage"])
    for name in base.SHADOWS:
        folder = base.shadow_folder(root, name)
        saved = read(folder / "registration.json")
        for path in sorted((folder / "decisions").glob("*.json")):
            rec = read(path)
            kind, args = f"{name.replace('_', ' ')} (research)", ("V58", "20 to 25 minutes before the first kickoff", path.stem)
            if not base.validate(root, rec, path.stem, saved, now, shadow=name):
                add(kind, *args, "invalid")
            elif rec["status"] == "skipped":
                add(kind, *args, "skipped", why=rec["reason"])
            else:
                states = [settle.leg_state(root, x["fixture"], rec["issued"], finals, now) for x in rec["legs"]]
                add(kind, *args, settle.pair_state(states), [s["score"] for s in states] in rec["lines"], rec["coverage"])
    unofficial = late.report(root, now, finals)
    for row in unofficial["rows"]:
        add("unofficial late sets (never counted)", "V58", "after the official deadline", row["day"], row["status"], row.get("hit"),
            row.get("estimated_coverage"))
    for row in out.values():
        row["range"] = wilson(row["wins"], row["settled"])
    return out


def report(root, now=None):
    root, now = Path(root), V.utc(now or datetime.now(timezone.utc))
    finals = V._results(root)
    protocol = read(PROTOCOL)
    if not protocol or not protocol.get("registered"):
        raise ValueError("Missing study registration date")
    from datetime import date
    last_seen = date.fromisoformat(protocol["registered"]).isoformat()
    result = compare(games(root, now, finals), registered_through=last_seen)
    result["scope"] = "Historical and held_out metrics are descriptive. Only forward metrics count toward review."
    return {"research_only": True, "live_change": False, "as_of": now.isoformat(), "protocol": protocol["version"],
            "kinds_of_pick": kinds(root, now, finals), "same_matches": result, "midnight_or_later": timing(root, now, finals)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--root", default=str(Path(__file__).resolve().parent / "data"))
    p.add_argument("--at")
    args = p.parse_args(argv)
    print(json.dumps(report(args.root, args.at), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
