"""Frozen slates and prospective shadow picks behind the official V52 double.

Runs right after ``v52_live`` in the live loop, as its own process, so nothing here can
delay or change the official lock. For every official double from ``FROM_DAY`` it writes once:

* ``data/v47_pro_five/v53/slates/<day>.json``: every match that could have been picked at the
  lock instant, with its grids, bookmaker list ages and evidence state, plus the pairs the
  registered challengers would have chosen. Any later question about pair selection can be
  answered from this file without rebuilding the past.
* ``data/v47_pro_five/v53/windows/<day>_<minutes>.json``: the same official pair re-priced 40
  and 20 minutes before its first kickoff, to measure what later prices and line-ups add.

Rules, arms and review date: ``research/v53_shadow_protocol.json``. Nothing here is official.
"""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
from itertools import combinations
import json
import math
import os
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v51_full_evidence as F
import v51_sources as S

VERSION = "v53-shadow-v3"
SUB = "v53"
FROM_DAY = "2026-12-20"
PROTOCOL = Path(__file__).with_name("research") / "v53_shadow_protocol.json"
PAIR_ARMS = ("K_big_games_first", "P_without_goal_lines", "M_every_league_reliability", "N_close_kickoffs")
WINDOWS = (40, 20)
WINDOW_GRACE = timedelta(minutes=10)
ODDS_BEFORE_WINDOW = timedelta(minutes=12)
CLOSE = timedelta(minutes=180)
REVIEW_DAY = "2027-03-13"
DAILY_REQUESTS = 40          # own small ledger, only for the official pair after its lock
CALLS_PER_CYCLE = 6
FEATURES = ("constant", "concentration", "disagreement")


def base(root):
    return Path(root) / V.OUT_NAME / SUB


def _sha(path):
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def _once(path, record):
    record = json.loads(json.dumps(record, allow_nan=False))
    record["record_sha256"] = V.digest(record)
    return V._once(Path(path), record)


def intact(record):
    return isinstance(record, dict) and V.digest({k: v for k, v in record.items() if k != "record_sha256"}) \
        == record.get("record_sha256")


# --------------------------------------------------------------- reliability model

def reliability_features(q, market):
    """Constant, how concentrated the grid is, and how far it moved from the market."""
    q, market = np.asarray(q, dtype=float), np.asarray(market, dtype=float)
    top = float(np.sort(q.ravel())[-5:].sum())
    kl = float((q * np.log(np.maximum(q, 1e-12) / np.maximum(market, 1e-12))).sum())
    return np.array([1.0, (top - 0.45) / 0.08, min(max(kl, 0.0) * 50, 2.0)])


def retemper(q, market, weights):
    """The grid sharpened or flattened by the fitted reliability of games like it."""
    power = 1 + float(reliability_features(q, market) @ np.array([weights[k] for k in FEATURES]))
    logq = np.log(np.maximum(np.asarray(q, dtype=float), 1e-12)) * min(max(power, 0.5), 1.5)
    out = np.exp(logq - logq.max())
    return out / out.sum()


def load_reliability(root, as_of):
    """Newest reliability fit made by ``as_of``; None before the first one."""
    best = None
    for path in sorted((base(root) / "reliability").glob("*.json")):
        rec = S._read(path)
        try:
            at = V.utc(rec["fitted_at_utc"])
            if at <= V.utc(as_of) and set(rec["weights"]) == set(FEATURES) and (best is None or at > best[0]):
                best = (at, rec)
        except (KeyError, TypeError, *V.BAD):
            continue
    return best[1] if best else None


# --------------------------------------------------------------- pairs

def _leg_top(q):
    """Five likeliest exact scores of one match, and the largest folded 10+ cell."""
    import v52_score_shape as shape
    q = shape.grid(q)
    cells = sorted(((float(q[h, a]), (h, a)) for h in range(shape.G - 1) for a in range(shape.G - 1)),
                   key=lambda x: (-x[0], x[1]))[:5]
    return cells, float(q[~shape.EXACT].max()), float(q.max())


def five_of(top_a, top_b):
    """The five likeliest joint exact scores, or None if a folded tail cell could outrank one.

    Also None when fewer than five have a chance above zero: a sparse grid is never padded with
    impossible lines."""
    (a, tail_a, max_a), (b, tail_b, max_b) = top_a, top_b
    joint = sorted(((pa * pb, sa, sb, pa, pb) for pa, sa in a for pb, sb in b),
                   key=lambda x: (-x[0], x[1], x[2]))[:5]
    if not whole_five(joint):
        return None
    bound = max(tail_a * max_b, tail_b * max_a)
    if bound > 0 and bound >= joint[-1][0]:
        return None
    return sum(x[0] for x in joint), joint


def whole_five(joint):
    """Five different joint scores ``(chance, score, score, ...)``, each with a finite chance above zero."""
    return (len(joint) == 5 and len({(x[1], x[2]) for x in joint}) == 5
            and all(math.isfinite(x[0]) and x[0] > 0 for x in joint))


def ranked_pairs(legs, grids, *, close=None):
    """Every distinct pair, best estimated five-line chance first (ties by fixture id).

    ``legs``: {fixture id: identity}; ``grids``: {fixture id: grid}."""
    tops = {fid: _leg_top(grids[fid]) for fid in legs}
    out = []
    for x, y in combinations(sorted(legs), 2):
        a, b = legs[x], legs[y]
        if not V._distinct({"forecast": a}, {"forecast": b}):
            continue
        ka, kb = V.utc(a["kickoff_utc"]), V.utc(b["kickoff_utc"])
        if close is not None and abs(ka - kb) > close:
            continue
        first, second = (x, y) if (ka, x) <= (kb, y) else (y, x)
        found = five_of(tops[first], tops[second])
        if found:
            out.append((found[0], first, second, found[1]))
    out.sort(key=lambda r: (-r[0], r[1], r[2]))
    return out


def _arm(ranked):
    if not ranked:
        return {"status": "no_pair"}
    chance, first, second, joint = ranked[0]
    return {"status": "frozen", "fixture_ids": [first, second], "estimated_coverage": float(chance),
            "candidate_pairs": len(ranked),
            "lines": [{"score1": f"{a[0]}-{a[1]}", "score2": f"{b[0]}-{b[1]}", "first_probability": pa,
                       "second_probability": pb, "joint_probability": p} for p, a, b, pa, pb in joint]}


def _round(q):
    return [[round(float(x), 8) for x in row] for row in np.asarray(q, dtype=float)]


IDENTITY = ("provider", "fixture_id", "home_team", "away_team", "home_team_id", "away_team_id", "kickoff_utc",
            "competition")


def build_slate(root, record, now):
    """Every eligible match at the official cutoff, from inputs received by then, and each arm's pair."""
    import v52_live as live
    import v50_big_games as v50
    root, at, day = Path(root), V.utc(record["decision_cutoff_utc"]), record["sydney_date"]
    lead = timedelta(minutes=record.get("lock_minutes_before_kickoff") or F.DEFAULT_LOCK_MINUTES)
    slates = live.Slates(root, None, int(lead.total_seconds() // 60))
    fixtures, grids, market, plain = {}, {}, {}, {}
    for row in slates.all_rows_at(at):
        f = row["forecast"]
        kickoff = V.utc(f["kickoff_utc"])
        if V.sydney_day(kickoff) != day or kickoff - lead < at or not F.score_neutral_leg(row):
            continue
        fid = str(f["fixture_id"])
        try:
            model = slates.model(row, at)
            _leg_top(model["matrix"])
        except (*V.BAD, IndexError):
            continue
        fixtures[fid] = {**{k: f.get(k) for k in IDENTITY}, "fixture_id": fid, "kickoff_utc": kickoff.isoformat(),
                         "league_id": v50.league_id(f), "major": v50.league_id(f) in v50.BIG,
                         "core_evidence": bool(model.get("core_evidence")),
                         "bookmakers": list(row["market"]["bookmakers"]),
                         "market_quality": row["market"].get("quality"),
                         "lineups_found": bool(((model.get("evidence") or {}).get("lineups") or {}).get("found")),
                         "evidence_label": (model.get("quality") or {}).get("label"),
                         "v52_grid": _round(model["matrix"]), "market_grid": _round(model["market"])}
        grids[fid], market[fid] = np.asarray(model["matrix"]), np.asarray(model["market"])
        plain[fid] = np.asarray(model["matrix_without_goal_lines"])
        fixtures[fid]["goal_lines_used"] = bool((model["v52_layer"].get("goal_lines") or {}).get("used"))
    pool = {fid: f for fid, f in fixtures.items() if f["core_evidence"]}
    every = ranked_pairs(pool, grids)
    # The rule before 20 Dec 2026: two big games whenever any such pair qualifies.
    big = ranked_pairs({fid: f for fid, f in pool.items() if f["major"]}, grids)
    arms = {"K_big_games_first": {**_arm(big or every), "big_pair_available": bool(big)},
            # V52 as it was before the goal-line term (V54): its own pair and its own five lines.
            "P_without_goal_lines": _arm(ranked_pairs(pool, {fid: plain[fid] for fid in pool})),
            "N_close_kickoffs": _arm(ranked_pairs(pool, grids, close=CLOSE))}
    fit = load_reliability(root, at)
    if fit:
        tuned = {fid: retemper(grids[fid], market[fid], fit["weights"]) for fid in pool}
        arms["M_every_league_reliability"] = {**_arm(ranked_pairs(pool, tuned)), "reliability_sha256": fit["record_sha256"]}
    else:
        arms["M_every_league_reliability"] = {"status": "no_reliability_fit"}
    official = sorted(str(f["fixture_id"]) for f in record["fixtures"])
    rank = next((i for i, r in enumerate(every, 1) if sorted(r[1:3]) == official), None)
    return {"version": VERSION, "status": "frozen", "official": False, "prospective": True, "sydney_date": day,
            "cutoff_utc": at.isoformat(), "written_at_utc": V.utc(now).isoformat(),
            "official_record_sha256": record["record_sha256"], "official_fixture_ids": official,
            "official_estimated_coverage": record["five"]["estimated_coverage"],
            "official_rank_in_every_league_pool": rank, "eligible_matches": len(pool),
            "matches_without_core_evidence": len(fixtures) - len(pool), "eligible_pairs": len(every),
            "fixtures": fixtures, "arms": arms, "protocol_sha256": _sha(PROTOCOL)}


def _official(root):
    out = {}
    for path in sorted((Path(root) / V.OUT_NAME / "v52_sets").glob("*.json")):
        if path.stem >= FROM_DAY:
            rec = S._read(path)
            if intact(rec):
                out[path.stem] = rec
    return out


def _first_kickoff(record):
    return min(V.utc(f["kickoff_utc"]) for f in record["fixtures"])


def freeze_slates(root, now=None):
    """Write the slate of each official pick that has none yet; a late run records a skip."""
    done, (start, observed) = [], V.capture_clock(now)
    for day, rec in _official(root).items():
        path = base(root) / "slates" / f"{day}.json"
        if path.exists():
            continue
        if start < _first_kickoff(rec):
            body = build_slate(root, rec, start)
            written = observed()
            body["written_at_utc"] = written.isoformat()
            if written < _first_kickoff(rec):
                done.append((day, "frozen" if _once(path, body) else "exists"))
                continue
        done.append((day, "skipped" if _once(path, {
            "version": VERSION, "status": "skipped", "sydney_date": day, "reason": "not_written_before_first_kickoff",
            "written_at_utc": observed().isoformat(), "official_record_sha256": rec["record_sha256"]}) else "exists"))
    return done


# --------------------------------------------------------------- later decision windows

GOAL_LATE_CALLS = 6          # fallback requests per cycle for the pair after its lock


def _late_clients(root, now, env):
    """(API-Football client and ledger, fallback client and ledger, reason it stopped)."""
    live = S.Ledger(root, now, "live", S.limits("live", env))
    ledger = api = goal = None
    stopped = None
    if not env.get("API_FOOTBALL_KEY"):
        stopped = "no_key"
    elif live.blocked(S.ApiFootball.PROVIDER):
        stopped = "provider_paused"
    else:
        ledger = S.Ledger(root, now, "v53", {S.ApiFootball.PROVIDER: DAILY_REQUESTS})
        ledger.autosave = True
        api = S.ApiFootball(env["API_FOOTBALL_KEY"], ledger, max_calls=CALLS_PER_CYCLE, min_interval=0.25)
    if str(env.get("GOAL_API_ENABLED", "")).lower() == "true" and env.get("GOAL_API_KEY") and S.goal_mode(env) != "off":
        # One allowance a day for this provider, so its requests are counted in the live ledger.
        # The live step of the loop has ended and saved it before this step starts.
        live.limit = {**live.limit, **((S._read(live.path) or {}).get("limits") or {}),
                      S.GoalApi.PROVIDER: live.limit.get(S.GoalApi.PROVIDER, 0)}
        live.autosave = True
        goal = S.GoalApi(env["GOAL_API_KEY"], live, max_calls=GOAL_LATE_CALLS)
        goal.priority = True
    return api, ledger, goal, live, stopped


def capture_for_windows(root, now, environ=None, *, api=None, ledger=None, goal=None, log=None):
    """Line-ups and prices of the official pair after its lock, from a small separate allowance.

    API-Football's answers are what the registered 40- and 20-minute windows read. Where it has
    no line-up, the fallback provider is asked too; its answers are kept apart
    (``v51_sources.LATE_GOAL_PART``) and read only by the V55 timing report, so the registered
    windows keep the inputs they were registered with."""
    env = os.environ if environ is None else environ
    now = V.utc(now)
    report = {"lineup_checks": 0, "lineups_found": 0, "odds": 0, "requests": 0, "fallback_checks": 0,
              "fallback_found": 0, "outcomes": {}}
    due = []
    for rec in _official(root).values():
        lock, first = V.utc(rec["decision_cutoff_utc"]), _first_kickoff(rec)
        if lock < now < first:
            due.append((rec, first))
    if not due:
        return report
    live = None
    if api is None:
        api, ledger, goal, live, stopped = _late_clients(root, now, env)
        if stopped:
            report["stopped"] = stopped
            if goal is None:
                return report
        import v55_collection
        log = v55_collection.Log(root, now, "v53")
    import v50_big_games as v50
    try:
        for rec, first in due:
            ahead = [first - timedelta(minutes=m) for m in WINDOWS if now < first - timedelta(minutes=m)]
            # Both line-ups first: the second match must not wait for the first one's prices.
            for leg in rec["fixtures"]:
                f = {k: leg.get(k) for k in IDENTITY}
                got = S.capture_lineups(root, f, now, api=api, goal=goal, log=log, captured_by=VERSION,
                                        goal_part=S.LATE_GOAL_PART, cutoff=min(ahead, default=first),
                                        league_id=v50.league_id(leg))
                if report.get("stopped") and got["api_football"] == "no_client":
                    got["api_football"] = report["stopped"]
                    S.log_request(log, f, "api_football", {"endpoint": "/fixtures/lineups", "requested_at_utc": now.isoformat()},
                                  report["stopped"], kickoff=V.utc(f["kickoff_utc"]), cutoff=min(ahead, default=first),
                                  league_id=v50.league_id(leg))
                report["outcomes"][f["fixture_id"]] = [got["api_football"], got["goal_api"]]
                report["lineup_checks"] += got["checks"]
                report["lineups_found"] += got["checks"] and got["api_football"] in ("complete", "late_arrival")
                asked = got["goal_asked"]
                report["fallback_checks"] += asked
                report["fallback_found"] += asked and got["goal_api"] in ("complete", "late_arrival")
            if api is not None and any(at - ODDS_BEFORE_WINDOW <= now for at in ahead):
                for leg in rec["fixtures"]:
                    if api.ready:
                        report["odds"] += bool(S.refresh_odds(root, api, {k: leg.get(k) for k in IDENTITY}, now))
    finally:
        report["requests"] = getattr(api, "calls", 0)
        report["fallback_requests"] = getattr(goal, "calls", 0)
        if ledger is not None:
            ledger.save()
        if live is not None and goal is not None and goal.calls:
            live.save()
        if live is not None and log is not None:
            log.save()
    return report


def window_record(root, rec, minutes, at, now):
    """The official pair with prices, evidence and weights received by ``at``."""
    import v52_live as live
    rows = {str(r["forecast"]["fixture_id"]): r for r in V.candidate_rows(root, at)}
    ids = [str(f["fixture_id"]) for f in rec["fixtures"]]
    missing = set(ids) - set(rows)
    if missing:                  # a league that only the second fixture list covers
        import v52_coverage as coverage
        rows.update({str(r["forecast"]["fixture_id"]): r for r in coverage.rows(root, at, set(), only=missing)})
    if any(i not in rows for i in ids):
        return None
    weights = F.load_weights(root, at)
    models = [live.leg_model(root, rows[i], at, weights) for i in ids]
    found = five_of(*[_leg_top(m["matrix"]) for m in models])
    legs = [{**{k: f.get(k) for k in IDENTITY}, "v52_grid": _round(m["matrix"]),
             "market_quality": rows[i]["market"].get("quality"),
             "lineups_found": bool(((m.get("evidence") or {}).get("lineups") or {}).get("found")),
             "lineups_source": ((m.get("evidence") or {}).get("lineups") or {}).get("source")}
            for i, f, m in zip(ids, rec["fixtures"], models)]
    return {"version": VERSION, "status": "frozen", "official": False, "sydney_date": rec["sydney_date"],
            "minutes_before_first_kickoff": minutes, "cutoff_utc": V.utc(at).isoformat(),
            "written_at_utc": V.utc(now).isoformat(), "official_record_sha256": rec["record_sha256"],
            "fixtures": legs, "estimated_coverage": float(found[0]) if found else None,
            "five": [[f"{a[0]}-{a[1]}", f"{b[0]}-{b[1]}"] for _, a, b, _, _ in found[1]] if found else None,
            "protocol_sha256": _sha(PROTOCOL)}


def freeze_windows(root, now=None):
    now = V.utc(now or datetime.now(timezone.utc))
    done = []
    for day, rec in _official(root).items():
        for minutes in WINDOWS:
            path = base(root) / "windows" / f"{day}_{minutes}.json"
            at = _first_kickoff(rec) - timedelta(minutes=minutes)
            if path.exists() or now < at:
                continue
            body = window_record(root, rec, minutes, at, now) if now <= at + WINDOW_GRACE else None
            if body is None:
                body = {"version": VERSION, "status": "skipped", "sydney_date": day,
                        "minutes_before_first_kickoff": minutes, "cutoff_utc": at.isoformat(),
                        "written_at_utc": now.isoformat(), "official_record_sha256": rec["record_sha256"],
                        "reason": "missed_window" if now > at + WINDOW_GRACE else "leg_not_priced"}
            done.append((day, minutes, body["status"] if _once(path, body) else "exists"))
    return done


# --------------------------------------------------------------- grading

def _bootstrap(values, reps=4000, seed=53):
    arr = np.asarray(values, dtype=float)
    if not len(arr):
        return None
    rng = np.random.default_rng(seed)
    means = np.sort(arr[rng.integers(0, len(arr), (reps, len(arr)))].mean(axis=1))
    return [round(float(means[int(0.025 * reps)]), 5), round(float(means[int(0.975 * reps) - 1]), 5)]


def grade(root, finals, cutoff, official_rows):
    """Prospective record of every pair arm, one row per Sydney day, against the official pick."""
    import v51_settle as settle
    official = {r["day"]: r for r in official_rows}
    out = {arm: {"days": 0, "settled": 0, "hits": 0, "expected": 0.0, "pending": 0, "void": 0, "unavailable": 0,
                 "same_pair_days": 0, "paired_days": 0, "official_hits_same_days": 0, "_diff": []} for arm in PAIR_ARMS}
    days, invalid, skipped = [], 0, 0
    for path in sorted((base(root) / "slates").glob("*.json")):
        rec = S._read(path)
        row = official.get(path.stem)
        if not intact(rec) or not row or rec.get("official_record_sha256") != row["record_sha256"]:
            invalid += 1
            continue
        if rec["status"] != "frozen":
            skipped += 1
            continue
        item = {"day": path.stem, "eligible_pairs": rec["eligible_pairs"],
                "official_rank": rec["official_rank_in_every_league_pool"], "arms": {}}
        written = V.utc(rec["written_at_utc"])
        for arm in PAIR_ARMS:
            o, pick = out[arm], rec["arms"].get(arm) or {}
            if pick.get("status") != "frozen":
                o["unavailable"] += 1
                continue
            legs = [rec["fixtures"][i] for i in pick["fixture_ids"]]
            states = [settle.leg_state(root, leg, written, finals, cutoff) for leg in legs]
            state = settle.pair_state(states)
            o["days"] += 1
            o["same_pair_days"] += sorted(pick["fixture_ids"]) == rec["official_fixture_ids"]
            hit = None
            if state == "verified":
                scores = (states[0]["score"], states[1]["score"])
                hit = scores in {(x["score1"], x["score2"]) for x in pick["lines"]}
                o["settled"] += 1
                o["hits"] += hit
                o["expected"] += pick["estimated_coverage"]
                if row["status"] == "verified":
                    o["paired_days"] += 1
                    o["official_hits_same_days"] += bool(row["five"]["hit"])
                    o["_diff"].append(float(hit) - float(bool(row["five"]["hit"])))
            else:
                o[state] += 1
            item["arms"][arm] = {"matches": [f"{x['home_team']} v {x['away_team']}" for x in legs], "status": state,
                                 "hit": hit, "estimated_coverage": round(pick["estimated_coverage"], 6)}
        days.append(item)
    for o in out.values():
        diff = o.pop("_diff")
        o["expected"] = round(o["expected"], 3)
        o["difference_per_day"] = round(float(np.mean(diff)), 5) if diff else None
        o["difference_95"] = _bootstrap(diff)
    windows = {m: {"frozen": 0, "skipped": 0, "legs": 0, "legs_with_lineups": 0} for m in WINDOWS}
    for path in sorted((base(root) / "windows").glob("*.json")):
        rec = S._read(path)
        if not intact(rec) or rec.get("minutes_before_first_kickoff") not in windows:
            invalid += 1
            continue
        w = windows[rec["minutes_before_first_kickoff"]]
        w[rec["status"]] += 1
        for leg in rec.get("fixtures") or []:
            w["legs"] += 1
            w["legs_with_lineups"] += bool(leg["lineups_found"])
    return {"research_only": True, "promotion_allowed": False, "from_day": FROM_DAY, "review_day": REVIEW_DAY,
            "protocol_sha256": _sha(PROTOCOL), "pair_arms": out, "recent_days": days[-7:], "skipped_slates": skipped,
            "invalid_records": invalid, "windows": {str(m): w for m, w in windows.items()},
            "window_accuracy": "sealed until " + REVIEW_DAY}


def _pair_timing(root, now=None):
    """V55's own prospective record of both line-ups at 60, 40 and 20 minutes (separate protocol)."""
    import v55_pairs
    return v55_pairs.freeze(root, now)


def cycle(root=V.ROOT, now=None, environ=None):
    out = {"version": VERSION}
    for name, fn in (("slates", lambda: freeze_slates(root, now)),
                     ("capture", lambda: capture_for_windows(root, now or datetime.now(timezone.utc), environ)),
                     ("windows", lambda: freeze_windows(root, now)),
                     ("pair_timing", lambda: _pair_timing(root, now))):
        try:
            out[name] = fn()
        except Exception as exc:  # noqa: BLE001  one shadow step never stops the next
            out[name] = {"error": type(exc).__name__, "detail": str(exc)[:200]}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cycle", action="store_true")
    args = ap.parse_args()
    if not args.cycle or str(os.environ.get("V53_SHADOWS_ENABLED", "")).lower() == "false":
        print(json.dumps({"status": "disabled" if args.cycle else "nothing_to_do"}))
        return
    out = cycle()
    print(json.dumps(out, default=str))
    if any(isinstance(v, dict) and v.get("error") for v in out.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
