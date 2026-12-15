"""V51 shadow arms: four pre-registered side tests of the V51 Big exact five double.

Registered in ``research/v51_shadow_arms_protocol.json``. None of them is ever
official, shown as the website's pick, or promoted automatically.

Arm A  all-league pair       V51's own worldwide pick (``v51_world_sets``), already
                             frozen daily by ``v51_full_evidence``; compared here.
Arm B  evidence capture      fills the evidence V51 lacks, from the paid plan:
                             * confirmed line-ups of every big game AFTER V51 has
                               locked it (so no locked pick ever changes), retried
                               until found or kickoff;
                             * injuries and API-Football predictions for big games
                               that V51 has not covered yet (they feed V51's existing
                               measured-weight process; no weight is set here);
                             * a fresh odds snapshot of the pair's legs just before
                               the 40-minute lock (Arm C).
                             Own request ledger (``requests_shadow``), a small
                             per-cycle and daily cap, paused whenever V51 is paused.
                             The research back-fill also gives xG match statistics a
                             first share of its requests (``v51_research``), and
                             ``xg_research`` tests an xG component on settled games.
Arm C  40-minute lock        the SAME V51 Big pair re-priced 40 minutes before its
                             first kickoff: odds, evidence (line-ups included) and
                             weights as of that instant, write-once in
                             ``v51_late_sets/<day>.json``. A run after the grace is a
                             skip, never a late record.
Arm D  calibrated line order the same pair's lines ranked on the V47-calibrated grid,
                             already stored by V51 v4 in each pick
                             (``shadow_challengers.calibrated_ranking``).

``report`` shows evidence coverage at once; the arm comparisons stay sealed
until the protocol's review day.

Run: ``python v51_shadow_arms.py --cycle`` (capture + late lock, live loop) or
``python v51_shadow_arms.py --report`` (read-only).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

import v47_pro_five as V

VERSION = "v51-shadow-arms-v1"
LATE_DIR = "v51_late_sets"
OUTCOME_DIR = "v51_shadow_outcomes"
PROTOCOL = Path(__file__).with_name("research") / "v51_shadow_arms_protocol.json"
LATE_MINUTES = 40
GRACE = timedelta(minutes=10)
CALLS_PER_CYCLE = 12
DAILY_REQUESTS = 150                 # V51_SHADOW_REQUESTS overrides (0-600)
LINEUP_HORIZON = timedelta(minutes=90)
INJURY_HORIZON = timedelta(hours=6)
INJURY_EVERY = timedelta(hours=3)
PREDICTION_HORIZON = timedelta(hours=24)
ODDS_WINDOW = timedelta(minutes=15)  # refresh the pair's odds in the 15 minutes before the late lock
MIN_XG_GAMES = 150
XG_PRIOR_GAMES = 5.0
XG_WEIGHTS = (0.0, 0.05, 0.1, 0.15, 0.2, 0.3)


# ------------------------------------------------------------------ small helpers

def _read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def file_sha256(path):
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def protocol():
    return _read(PROTOCOL) or {}


def _registered():
    return V.utc(protocol().get("registered_at_utc") or "2999-01-01T00:00:00+00:00")


def _base(root):
    return Path(root) / V.OUT_NAME


def _frozen(root, folder):
    out = {}
    for path in sorted((_base(root) / folder).glob("*.json")):
        rec = _read(path)
        if isinstance(rec, dict) and rec.get("fixtures"):
            out[path.stem] = rec
    return out


def _cutoff(rec):
    return V.utc(rec.get("decision_cutoff_utc") or rec.get("cutoff_utc") or rec["predicted_at_utc"])


def _first(rec):
    return min(V.utc(l["kickoff_utc"]) for l in rec["fixtures"])


def _identity(leg):
    return {k: leg.get(k) for k in ("provider", "fixture_id", "home_team", "away_team", "home_team_id",
                                     "away_team_id", "kickoff_utc", "league_id", "competition")}


def _write_once(path, record):
    if Path(path).exists():
        return False
    record = dict(record)
    record["record_sha256"] = V.digest(record)
    V._once(path, record)
    return True


def _skip(root, arm, day, reason, now, extra=None):
    return _write_once(_base(root) / OUTCOME_DIR / arm / f"{day}.json",
                       {"version": VERSION, "arm": arm, "sydney_date": day, "status": "skip", "reason": reason,
                        "written_at_utc": V.utc(now).isoformat(), "protocol_sha256": file_sha256(PROTOCOL),
                        **(extra or {})})


# ------------------------------------------------------------------ Arm B: evidence capture

def daily_cap(environ=None):
    env = os.environ if environ is None else environ
    try:
        return max(0, min(600, int(env.get("V51_SHADOW_REQUESTS") or DAILY_REQUESTS)))
    except (TypeError, ValueError):
        return DAILY_REQUESTS


def api_client(root, now, environ=None):
    """A small, separately counted API-Football client; None when V51 itself is paused."""
    import v51_sources as S
    env = os.environ if environ is None else environ
    key = env.get("API_FOOTBALL_KEY")
    if not key:
        return None, None
    live = S.Ledger(root, now, "live", S.limits("live", env))
    if live.blocked(S.ApiFootball.PROVIDER):
        return None, None
    ledger = S.Ledger(root, now, "shadow", {S.ApiFootball.PROVIDER: daily_cap(env)})
    return ledger, S.ApiFootball(key, ledger, max_calls=CALLS_PER_CYCLE, min_interval=0.25)


def _found(root, fid, part, now):
    import v51_sources as S
    rec = S.latest_part(root, fid, part, now)
    if not rec:
        return False, None
    found = bool(rec.get("teams")) if part == "lineups" else True
    return found, V.utc(now) - V.utc(rec["seen_at_utc"])


def _locked_fixtures(root, day):
    """Fixtures V51 has already locked for ``day``: pair legs (big, world) and every-game locks."""
    out = {}
    for folder in ("v51_sets", "v51_world_sets"):
        rec = _read(_base(root) / folder / f"{day}.json")
        for leg in (rec or {}).get("fixtures") or []:
            out[str(leg["fixture_id"])] = {**_identity(leg), "pair": folder}
    for path in sorted((_base(root) / "v51_game_sets" / day).glob("*.json")):
        rec = _read(path) or {}
        f = rec.get("fixture") or {}
        if f.get("big") and f.get("fixture_id"):
            out.setdefault(str(f["fixture_id"]), {**_identity(f), "pair": None})
    return out


def lineup_targets(root, now):
    """Locked fixtures kicking off within 90 minutes whose confirmed line-ups are not stored yet."""
    import v51_sources as S
    now = V.utc(now)
    days = {V.sydney_day(now), V.sydney_day(now + timedelta(hours=12))}
    out = []
    for day in sorted(days):
        for fid, f in _locked_fixtures(root, day).items():
            ko = V.utc(f["kickoff_utc"])
            if not (now < ko <= now + LINEUP_HORIZON):
                continue
            found, age = _found(root, fid, "lineups", now)
            if found or (age is not None and age < S.LINEUP_RETRY):
                continue
            out.append(f)
    return sorted(out, key=lambda f: (f["pair"] is None, f["kickoff_utc"], f["fixture_id"]))


def capture(root, now=None, environ=None, *, api=None, ledger=None, rows=None):
    """Arm B: fetch what V51 lacks, never for a fixture before V51 has locked it (line-ups),
    and only injuries / predictions that V51 itself would have fetched (pre-match parts)."""
    import v50_big_games as v50
    import v51_sources as S
    root = Path(root)
    now = V.utc(now or datetime.now(timezone.utc))
    if api is None:
        ledger, api = api_client(root, now, environ)
    report = {"lineups": 0, "lineups_found": 0, "injuries": 0, "predictions": 0, "odds": 0, "requests": 0}
    if api is None:
        report["stopped"] = "no_key_or_v51_paused"
        return report
    try:
        for f in lineup_targets(root, now):
            if not api.ready:
                break
            data = api.get("/fixtures/lineups", {"fixture": int(f["fixture_id"])}, max_age=300)
            if data is None:
                continue
            teams = S.parse_lineups(data, f["home_team_id"], f["away_team_id"])
            S.save_part(root, "live", f["fixture_id"], "lineups",
                        {"teams": teams, "source": "api_football", "captured_by": VERSION,
                         "captured_after_v51_lock": True}, S.receipt_time(api, now))
            report["lineups"] += 1
            report["lineups_found"] += bool(teams)
        # Fresh odds for the V51 Big pair just before its 40-minute lock (Arm C).
        rec = _read(_base(root) / "v51_sets" / f"{V.sydney_day(now)}.json")
        for day_rec in [r for r in (rec,) if r]:
            late = _first(day_rec) - timedelta(minutes=LATE_MINUTES)
            if late - ODDS_WINDOW <= now < late and api.ready:
                for leg in day_rec["fixtures"]:
                    report["odds"] += bool(S.refresh_odds(root, api, _identity(leg), now))
        # Injuries and predictions for big games V51 has not covered yet.
        if rows is None:
            rows = [r for r in V.candidate_rows(root, now) if v50.is_big(r)]
        for row in sorted(rows, key=lambda r: r["forecast"]["kickoff_utc"]):
            f = row["forecast"]
            fid, lead = str(f["fixture_id"]), V.utc(f["kickoff_utc"]) - now
            if lead <= timedelta(0) or not api.ready:
                continue
            if lead <= INJURY_HORIZON:
                found, age = _found(root, fid, "injuries", now)
                if not found or age >= INJURY_EVERY:
                    data = api.get("/injuries", {"fixture": int(fid)}, max_age=900)
                    if data is not None:
                        S.save_part(root, "live", fid, "injuries",
                                    {"teams": S.parse_injuries(data, f["home_team_id"], f["away_team_id"]),
                                     "rows": len(data), "captured_by": VERSION}, S.receipt_time(api, now))
                        report["injuries"] += 1
            if lead <= PREDICTION_HORIZON and api.ready and not _found(root, fid, "prediction", now)[0]:
                data = api.get("/predictions", {"fixture": int(fid)}, max_age=3600)
                if data is not None:
                    S.save_part(root, "live", fid, "prediction",
                                {"prediction": S.parse_prediction(data), "captured_by": VERSION}, S.receipt_time(api, now))
                    report["predictions"] += 1
    finally:
        report["requests"] = api.calls
        if ledger is not None:
            ledger.save()
    return report


# ------------------------------------------------------------------ Arm C: the 40-minute lock

def late_record(root, rec, cutoff, now):
    """The same V51 Big pair re-priced at ``cutoff`` (odds, evidence and weights as of then)."""
    import v51_full_evidence as F
    rows = {str(r["forecast"]["fixture_id"]): r for r in V.candidate_rows(root, cutoff)}
    ids = [str(l["fixture_id"]) for l in rec["fixtures"]]
    missing = [i for i in ids if i not in rows]
    if missing:
        return None, "leg_not_priced_at_cutoff"
    weights = F.load_weights(root, cutoff)
    models = [F.leg_model(root, rows[i], cutoff, weights) for i in ids]
    lines, _ = V.optimal_five(models[0]["probs"], models[1]["probs"], k=10)
    legs = []
    for leg, model in zip(rec["fixtures"], models):
        ev = model.get("evidence") or {}
        try:
            inputs = F.leg_inputs(root, model, cutoff)
        except Exception as exc:  # noqa: BLE001  references are descriptive
            inputs = {"error": type(exc).__name__}
        legs.append({**_identity(leg), "lineups": (ev.get("lineups") or {}).get("found"),
                     "lineups_source": (ev.get("lineups") or {}).get("source"),
                     "injuries": (ev.get("injuries") or {}).get("found"),
                     "prediction": bool(ev.get("prediction")), "used": model.get("used"),
                     "inputs": inputs,
                     "v51_grid": [[round(float(x), 6) for x in row] for row in model["matrix"]],
                     "market_grid": [[round(float(x), 6) for x in row] for row in model["market"]]})
    pick = lambda ls: [[x["score1"], x["score2"]] for x in ls]
    stored = pick(rec["five"]["lines"])
    out = {"version": VERSION, "arm": "late_lock_40", "sydney_date": rec["sydney_date"], "status": "frozen",
           "official": False, "lock_minutes_before_first_kickoff": LATE_MINUTES,
           "decision_cutoff_utc": V.utc(cutoff).isoformat(), "frozen_at_utc": V.utc(now).isoformat(),
           "shadow_of": {"folder": "v51_sets", "record_sha256": rec.get("record_sha256"),
                         "version": rec.get("version"), "decision_cutoff_utc": _cutoff(rec).isoformat()},
           "fixtures": legs,
           "five": {"lines": lines[:5], "estimated_coverage": sum(x["joint_probability"] for x in lines[:5])},
           "ten": {"lines": lines[:10], "estimated_coverage": sum(x["joint_probability"] for x in lines[:10])},
           "weights": {k: weights.get(k) for k in ("file_sha256", "fitted_through_day", "fitted_at_utc", "measured")},
           "changes_vs_60_minute_pick": {"added": [x for x in pick(lines[:5]) if x not in stored],
                                        "dropped": [x for x in stored if x not in pick(lines[:5])]},
           "lineups_found_legs": sum(bool(l["lineups"]) for l in legs),
           "protocol_sha256": file_sha256(PROTOCOL), "code_sha256": file_sha256(__file__)}
    return out, None


def freeze_late(root, now=None):
    """Write the 40-minute record (or a skip) for each registered V51 Big pick due now."""
    root = Path(root)
    now = V.utc(now or datetime.now(timezone.utc))
    done = []
    registered = _registered()
    for day, rec in _frozen(root, "v51_sets").items():
        path = _base(root) / LATE_DIR / f"{day}.json"
        if path.exists() or (_base(root) / OUTCOME_DIR / "late_lock_40" / f"{day}.json").exists():
            continue
        if _cutoff(rec) < registered:
            continue                              # registered forward only: no earlier day is created
        late = _first(rec) - timedelta(minutes=LATE_MINUTES)
        if now < late:
            continue
        if now > late + GRACE:
            done.append((day, "skip", _skip(root, "late_lock_40", day, "missed_lock", now,
                                             {"late_lock_utc": late.isoformat()})))
            continue
        record, why = late_record(root, rec, late, now)
        if record is None:
            done.append((day, "skip", _skip(root, "late_lock_40", day, why, now)))
            continue
        done.append((day, "frozen", _write_once(path, record)))
    return done


def cycle(root=V.ROOT, now=None, environ=None):
    root = Path(root)
    now = V.utc(now or datetime.now(timezone.utc))
    out = {"checked_at_utc": now.isoformat(), "version": VERSION}
    try:
        out["capture"] = capture(root, now, environ)
    except Exception as exc:  # noqa: BLE001  capture never blocks the late lock
        out["capture"] = {"error": type(exc).__name__}
    out["late_lock_40"] = [list(x) for x in freeze_late(root, now)]
    return out


# ------------------------------------------------------------------ xG research (settled games)

def _xg_rows(root, team, before, n=10):
    """(xG for, xG against) of the team's last ``n`` finished games before ``before`` with stored statistics."""
    import v51_sources as S
    games = {}
    for season in S.seasons_for(before):
        for g in (S.cached(root, f"team_{team}_{season}") or {}).get("games") or ():
            if V.utc(g[1]) < V.utc(before):
                games[g[0]] = g
    out = []
    for g in sorted(games.values(), key=lambda g: g[1], reverse=True):
        stats = (S.cached(root, f"stats_{g[0]}") or {}).get("teams") or {}
        side, other = ("home", "away") if str(g[2]) == str(team) else ("away", "home")
        xf, xa = (stats.get(side) or {}).get("xg"), (stats.get(other) or {}).get("xg")
        if isinstance(xf, (int, float)) and isinstance(xa, (int, float)):
            out.append((float(xf), float(xa)))
        if len(out) >= n:
            break
    return out


def xg_grid(root, home, away, kickoff, base=(1.45, 1.15), min_games=5):
    """Shrunk xG attack / defence rates -> Dixon-Coles grid, or None with too little xG history."""
    import v51_model as M
    h, a = _xg_rows(root, home, kickoff), _xg_rows(root, away, kickoff)
    if len(h) < min_games or len(a) < min_games:
        return None
    mean = (base[0] + base[1]) / 2

    def rate(rows, i):
        """xG per game relative to the average, shrunk towards 1 by XG_PRIOR_GAMES games."""
        n = len(rows)
        ratio = sum(r[i] for r in rows) / n / mean
        return (n * ratio + XG_PRIOR_GAMES) / (n + XG_PRIOR_GAMES)
    lh = base[0] * rate(h, 0) * rate(a, 1)
    la = base[1] * rate(a, 0) * rate(h, 1)
    return M.dc_matrix(lh, la)


def xg_research(root, rows=None, *, reps=2000, seed=51):
    """Does an xG component help the V51 market base on settled big games? Earlier 60% of days
    choose the weight, the later 40% test it (research on reconstructed inputs, not a pick)."""
    import numpy as np
    import v49_dc_challenger as C
    import v51_model as M
    if rows is None:
        import v51_research as R
        rows = R.settled(Path(root))
    games = []
    for r in rows:
        if not r.get("big"):
            continue
        grid = xg_grid(root, str(r["teams"][0]), str(r["teams"][1]), r["kickoff_utc"])
        if grid is None:
            continue
        market = M.to_matrix(C.smooth(r["probs"]))
        games.append((r["day"], market, grid, tuple(r["actual"])))
    if len(games) < MIN_XG_GAMES:
        return {"status": "too_few_games", "games": len(games), "needed": MIN_XG_GAMES}
    days = sorted({g[0] for g in games})
    split = days[int(len(days) * 0.6)]

    def loss(w, items):
        out = []
        for _, m, x, (hg, ag) in items:
            q = np.exp((1 - w) * np.log(np.maximum(m, 1e-15)) + w * np.log(np.maximum(x, 1e-15)))
            q /= q.sum()
            out.append(-math.log(max(float(q[min(hg, 10), min(ag, 10)]), 1e-12)))
        return out
    train = [g for g in games if g[0] < split]
    test = [g for g in games if g[0] >= split]
    best = min(XG_WEIGHTS, key=lambda w: sum(loss(w, train)))
    base, tried = loss(0.0, test), loss(best, test)
    by_day = {}
    for g, a, b in zip(test, base, tried):
        by_day.setdefault(g[0], []).append(a - b)
    gains = [sum(v) / len(v) for v in by_day.values()]
    rng = random.Random(seed)
    boot = sorted(sum(rng.choice(gains) for _ in gains) / len(gains) for _ in range(reps))
    return {"status": "tested", "games": len(games), "test_games": len(test), "weight_chosen_on_earlier_days": best,
            "mean_gain_per_game": round(sum(base) / len(base) - sum(tried) / len(tried), 5),
            "day_block_95": [round(boot[int(0.025 * reps)], 5), round(boot[int(0.975 * reps) - 1], 5)],
            "note": "positive = better than the market base; research on reconstructed inputs, not a pick"}


# ------------------------------------------------------------------ report

def _finals(results, legs):
    out = []
    for leg in legs:
        row = results.get((leg.get("provider") or "API-Football", str(leg["fixture_id"])))
        ok = isinstance(row, dict) and str(row.get("home_team_id")) == str(leg.get("home_team_id")) and \
            str(row.get("away_team_id")) == str(leg.get("away_team_id")) and row.get("score_basis") == "regulation"
        out.append(f"{row['home_goals']}-{row['away_goals']}" if ok else None)
    return out


def _five(lines):
    return [[x["score1"], x["score2"]] for x in lines[:5]]


def _cell(grid, score):
    i, j = (int(x) for x in score.split("-"))
    return grid[i][j] if i < len(grid) and j < len(grid[i]) else 0.0


def _bootstrap(values, reps=2000, seed=51):
    if not values:
        return None
    rng = random.Random(seed)
    means = sorted(sum(rng.choice(values) for _ in values) / len(values) for _ in range(reps))
    return [round(means[int(0.025 * reps)], 4), round(means[int(0.975 * reps) - 1], 4)]


def coverage(root):
    """Evidence on record at V51's 60-minute locks and at the 40-minute shadow (not sealed)."""
    big = [r for r in _frozen(root, "v51_sets").values() if _cutoff(r) >= _registered()]
    late = list(_frozen(root, LATE_DIR).values())

    def share(recs, key):
        legs = [l for r in recs for l in r["fixtures"]]
        if not legs:
            return None
        got = sum(bool(key(l)) for l in legs)
        return {"legs": len(legs), "with": got}
    games = [_read(p) for p in sorted((_base(root) / "v51_game_sets").glob("*/*.json"))]
    games = [g for g in games if isinstance(g, dict) and (g.get("fixture") or {}).get("big")]
    import v51_sources as S
    after = sum(bool((S.latest_part(root, str(g["fixture"]["fixture_id"]), "lineups",
                                    g["fixture"]["kickoff_utc"]) or {}).get("teams")) for g in games)
    return {"v51_60_minute_lineups": share(big, lambda l: ((l.get("v51_evidence") or {}).get("lineups") or {})
                                           .get("found")),
            "late_40_minute_lineups": share(late, lambda l: l.get("lineups")),
            "big_game_locks": len(games), "big_games_with_lineups_on_record_by_kickoff": after}


def report(root=V.ROOT, now=None, *, unseal=False, xg=False):
    import exact_five_history as H
    from five_double_accuracy import SYDNEY
    root = Path(root)
    now = V.utc(now or datetime.now(timezone.utc))
    proto = protocol()
    out = {"protocol": proto.get("name"), "registered_at_utc": proto.get("registered_at_utc"),
           "review_day": proto.get("review_day"), "coverage": coverage(root),
           "frozen": {"late_lock_40": len(_frozen(root, LATE_DIR))},
           "skips": {p.parent.name + "/" + p.stem: (_read(p) or {}).get("reason")
                     for p in sorted((_base(root) / OUTCOME_DIR).glob("*/*.json"))}}
    if xg:
        out["xg_research"] = xg_research(root)
    if not unseal and now.astimezone(SYDNEY).date().isoformat() < str(proto.get("review_day") or "9999"):
        out["comparisons"] = "sealed until the review day; future results stay untouched"
        return out
    results = H.Results(root)
    registered = _registered()
    big = {d: r for d, r in _frozen(root, "v51_sets").items() if _cutoff(r) >= registered}
    world = {d: r for d, r in _frozen(root, "v51_world_sets").items() if _cutoff(r) >= registered}
    late = _frozen(root, LATE_DIR)
    comp = {}
    # A: all-league pair against the big-game pair, one decision per day.
    rows = []
    for day in sorted(set(big) & set(world)):
        fb, fw = _finals(results, big[day]["fixtures"]), _finals(results, world[day]["fixtures"])
        if None in fb or None in fw:
            continue
        rows.append((fb in _five(big[day]["five"]["lines"]), fw in _five(world[day]["five"]["lines"]),
                     big[day]["five"]["estimated_coverage"], world[day]["five"]["estimated_coverage"]))
    comp["A_all_league_pair"] = {"days": len(rows), "big_hits": sum(r[0] for r in rows),
                                 "world_hits": sum(r[1] for r in rows),
                                 "big_expected": round(sum(r[2] for r in rows), 3),
                                 "world_expected": round(sum(r[3] for r in rows), 3),
                                 "hit_difference_95": _bootstrap([float(r[1]) - float(r[0]) for r in rows])}
    # C: 40-minute lock against the 60-minute pick, same pair.
    rows = []
    for day, rec in sorted(late.items()):
        base = big.get(day)
        finals = _finals(results, rec["fixtures"])
        if base is None or None in finals:
            continue
        joint = lambda legs, key: _cell(legs[0][key], finals[0]) * _cell(legs[1][key], finals[1])
        rows.append((finals in _five(base["five"]["lines"]), finals in _five(rec["five"]["lines"]),
                     -math.log(max(joint(base["fixtures"], "v51_grid"), 1e-12)),
                     -math.log(max(joint(rec["fixtures"], "v51_grid"), 1e-12))))
    comp["C_late_lock_40"] = {"days": len(rows), "hits_60": sum(r[0] for r in rows),
                              "hits_40": sum(r[1] for r in rows),
                              "log_loss_difference": round(sum(r[3] - r[2] for r in rows) / len(rows), 4)
                              if rows else None,
                              "log_loss_difference_95": _bootstrap([r[3] - r[2] for r in rows])}
    # D: calibrated line order on the same pair.
    rows = []
    for day, rec in sorted(big.items()):
        ch = ((rec.get("shadow_challengers") or {}).get("calibrated_ranking") or {})
        finals = _finals(results, rec["fixtures"])
        if not ch or None in finals:
            continue
        rows.append((finals in _five(rec["five"]["lines"]), finals in ch["five"],
                     finals in [[x["score1"], x["score2"]] for x in rec["ten"]["lines"]], finals in ch["ten"]))
    comp["D_calibrated_order"] = {"days": len(rows), "v51_five": sum(r[0] for r in rows),
                                  "calibrated_five": sum(r[1] for r in rows),
                                  "v51_ten": sum(r[2] for r in rows), "calibrated_ten": sum(r[3] for r in rows)}
    out["comparisons"] = comp
    rule = proto.get("promotion_rule") or {}
    out["decision"] = ("each arm is only ever eligible for the owner's review after "
                       f"{rule.get('min_settled_days', 40)} settled days; nothing changes automatically")
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description="V51 shadow arms (never official).")
    parser.add_argument("--root", default=str(V.ROOT))
    parser.add_argument("--cycle", action="store_true", help="capture evidence and write any due 40-minute lock")
    parser.add_argument("--report", action="store_true", help="read-only report (comparisons sealed)")
    parser.add_argument("--xg", action="store_true", help="include the xG research test (slow)")
    args = parser.parse_args(argv)
    if args.cycle:
        print(json.dumps(cycle(args.root), default=str))
    if args.report or not args.cycle:
        print(json.dumps(report(args.root, xg=args.xg), indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
