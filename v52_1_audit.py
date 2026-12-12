"""V52.1 audits: settlement and website display of every official prediction, and the
V1-V52 registry checked against the frozen records.

Read-only. Writes ``data/v47_pro_five/v52_1/settlement_audit.json``,
``research/v52/SETTLEMENT.md``, ``research/v52/registry_validation.json`` and
``research/v52/registry_validation.md``.

Settlement: for every locked official record (the daily double of each era - V48 daily
pair, V51 big, V52 big - the one-game picks and every-game locks of V51 and V52) each leg's
state under ``v51_settle``, the time from full time (kickoff + 115 minutes) to the verified
result, and every leg still unsettled more than four hours after kickoff. Display: the
website payload (``matchday_site.build``) is built at the same instant and every double,
pick and locked game it shows is compared with the grader.

Registry: the registry's numbers are recomputed from ``exact_five_history`` and every
series' hit count is set against the hits its own line probabilities expected.
"""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path

REPO = Path(__file__).resolve().parent
FULL_TIME = timedelta(minutes=115)
OVERDUE = timedelta(hours=4)
DOUBLE_DIRS = (("pair_sets", "v48_daily"), ("v51_sets", "v51_big"), ("v52_sets", "v52_big"),
               ("v51_world_sets", "v51_world"), ("v52_world_sets", "v52_world"))
SINGLE_DIRS = (("v51_single_sets", "v51_single"), ("v52_single_sets", "v52_single"))
GAME_DIRS = (("v51_game_sets", "v51_every_game"), ("v52_game_sets", "v52_every_game"))


def _read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _legs(rec):
    return rec.get("fixtures") or ([rec["fixture"]] if isinstance(rec.get("fixture"), dict) else [])


def settlement(root, now, finals=None):
    import v47_pro_five as V
    import v51_settle
    root = Path(root)
    now = V.utc(now)
    finals = V._results(root) if finals is None else finals
    base = root / V.OUT_NAME
    out, overdue, latencies = {}, [], defaultdict(list)
    sources = [(d, s, sorted((base / d).glob("*.json"))) for d, s in DOUBLE_DIRS + SINGLE_DIRS]
    sources += [(d, s, sorted((base / d).glob("*/*.json"))) for d, s in GAME_DIRS]
    for folder, series, paths in sources:
        tally = defaultdict(int)
        for path in paths:
            rec = _read(path)
            if not isinstance(rec, dict) or not rec.get("predicted_at_utc"):
                continue
            for leg in _legs(rec):
                if not leg.get("fixture_id") or not leg.get("kickoff_utc"):
                    continue
                st = v51_settle.leg_state(root, leg, rec["predicted_at_utc"], finals, now)
                tally[st["state"]] += 1
                ko = V.utc(leg["kickoff_utc"])
                row = finals.get(("API-Football", str(leg["fixture_id"])))
                if st["state"] == "verified" and isinstance(row, dict) and row.get("verified_at_utc"):
                    lat = (V.utc(row["verified_at_utc"]) - (ko + FULL_TIME)).total_seconds() / 60.0
                    latencies[series].append(lat)
                if st["state"] == "pending" and now - ko > OVERDUE and ko < now:
                    wait = _read(base / "result_waits" / f"{leg['fixture_id']}.json") or {}
                    overdue.append({"provider_status_at_last_check": wait.get("provider_status"),
                                    "last_check_utc": wait.get("checked_at_utc"),
                                    "series": series, "record": f"{folder}/{path.name}", "fixture_id": str(leg["fixture_id"]),
                                    "match": f"{leg.get('home_team')} v {leg.get('away_team')}",
                                    "kickoff_utc": ko.isoformat(), "reason": st.get("reason"),
                                    "hours_since_kickoff": round((now - ko).total_seconds() / 3600.0, 1)})
        out[series] = dict(tally)
    lat = {}
    for s, v in latencies.items():
        v = sorted(v)
        lat[s] = {"verified_legs": len(v), "median_minutes_after_full_time": round(v[len(v) // 2], 1),
                  "p90_minutes": round(v[int(0.9 * (len(v) - 1))], 1), "within_60_minutes": sum(x <= 60 for x in v),
                  "over_4_hours": sum(x > 240 for x in v)}
    return {"legs_by_state": out, "latency": lat, "overdue_pending": sorted(overdue, key=lambda x: x["kickoff_utc"])}


def sources(root):
    """Which provider supplied the evidence of every locked V52 prediction (API-Football is the
    main source; GOAL API may fill missing line-ups only)."""
    import v47_pro_five as V
    base = Path(root) / V.OUT_NAME
    counts, shares, legs = defaultdict(lambda: defaultdict(int)), [], 0
    paths = sorted((base / "v52_game_sets").glob("*/*.json")) + sorted((base / "v52_sets").glob("*.json")) + \
        sorted((base / "v52_single_sets").glob("*.json"))
    for path in paths:
        rec = _read(path) or {}
        blocks = [l.get("data_sources") for l in rec.get("fixtures") or []] or [rec.get("data_sources")]
        for b in blocks:
            if not isinstance(b, dict):
                continue
            legs += 1
            for k, v in b.items():
                if k not in ("main_source", "api_football_share"):
                    counts[k][v or "none"] += 1
            if b.get("api_football_share") is not None:
                shares.append(b["api_football_share"])
    return {"legs": legs, "by_item": {k: dict(v) for k, v in counts.items()},
            "mean_api_football_share": round(sum(shares) / len(shares), 4) if shares else None}


def display(root, now):
    """The website payload against the grader for every V51/V52 double, pick and locked game."""
    import matchday_site
    import v47_pro_five as V
    import v51_full_evidence as F
    import v51_settle
    import v52_live
    import website_routing
    root = Path(root)
    now = V.utc(now)
    data = matchday_site.build(root, now)
    finals = V._results(root)
    problems = []
    graded = {}
    for folder, series in (("v51_sets", website_routing.V51_BIG), ("v52_sets", website_routing.V52_BIG)):
        for row in v51_settle.grade_pair_dir(root, folder, now, finals)[0]:
            if website_routing.shows(series, row["day"]):
                graded[row["day"]] = row
    shown = {d["day"]: d for d in data["doubles"]}
    for day, row in graded.items():
        d = shown.get(day)
        if d is None:
            problems.append({"kind": "double_missing_on_site", "day": day})
            continue
        want = row["five"]["hit"] if row["status"] == "verified" else None
        if d.get("won5") != want:
            problems.append({"kind": "double_result_differs", "day": day, "site": d.get("won5"), "grader": want})
        site_status = "pending" if d.get("status") == "locked" else d.get("status")
        if site_status != row["status"]:
            problems.append({"kind": "double_status_differs", "day": day, "site": d.get("status"), "grader": row["status"]})
        if row["status"] == "pending" and (row.get("early_elimination") or {}).get("five") and not d.get("eliminated5"):
            problems.append({"kind": "early_loss_not_shown", "day": day})
    games = {g["id"]: g for g in data["highlight_games"]}
    checked = 0
    for module, from_day in ((F, website_routing.switch_day()), (v52_live.E, "0000")):
        for item in module.grade_games(root, now, finals, from_day=from_day):
            fid = str(item["record"]["fixture"]["fixture_id"])
            g = games.get(fid)
            if g is None:
                continue
            checked += 1
            if item["final"] and g.get("final") != item["final"]:
                problems.append({"kind": "game_final_differs", "fixture_id": fid, "site": g.get("final"),
                                 "grader": item["final"]})
    return {"doubles_checked": len(graded), "games_checked": checked, "problems": problems,
            "performance_shown": data.get("performance"), "outcome_summary": data.get("outcome_summary")}


def registry_validation(root):
    import exact_five_history as E
    import v52_audit as A
    rows, _, _ = E.collect(root, None)
    reg = _read(REPO / "research" / "v52" / "version_registry.json") or []
    table = A.series_table(rows)
    out = {"unmapped_series": {}, "consistency": [], "calibration": [], "duplicate_line_sets": 0}
    for s in table:
        if s["version"] is None and s["category"] in ("daily", "frozen_research"):
            out["unmapped_series"][s["series"]] = s["verified"]
    by_v = defaultdict(lambda: [0, 0])
    for s in table:
        if s["version"] and s["category"] in ("daily", "frozen_research"):
            by_v[s["version"]][0] += s["verified"]
            by_v[s["version"]][1] += s["five_hits"]
    for v in reg:
        o = v["original_prospective_five_doubles"]
        got = by_v.get(v["version"], [0, 0])
        if (o["verified"], o["hits"]) != tuple(got):
            out["consistency"].append({"version": v["version"], "registry": [o["verified"], o["hits"]], "recount": got})
    per = defaultdict(list)
    for r in rows:
        if r["category"] in ("daily", "frozen_research") and r["settlement"]["status"] == "verified":
            try:
                p = float(r.get("coverage5") or 0.0)
            except (TypeError, ValueError):
                p = 0.0
            per[r["series"]].append((p, bool(r["settlement"].get("five_hit"))))
    for series, v in sorted(per.items()):
        probs = [p for p, _ in v if p > 0]
        if len(v) < 10:
            continue
        if len(probs) < len(v):
            out["calibration"].append({"series": series, "verified": len(v), "hits": sum(h for _, h in v),
                                       "reading": "no line probabilities stored: calibration cannot be checked"})
            continue
        e = sum(probs)
        sd = math.sqrt(sum(p * (1 - p) for p in probs)) or 1.0
        hits = sum(h for _, h in v)
        z = (hits - e) / sd
        out["calibration"].append({"series": series, "verified": len(v), "hits": hits, "expected": round(e, 2),
                                   "z": round(z, 2),
                                   "reading": ("more hits than its probabilities claimed" if z > 2 else
                                               "fewer hits than its probabilities claimed (overconfident)" if z < -2 else
                                               "consistent with its own probabilities")})
    seen = defaultdict(set)
    for r in rows:
        if r["category"] in ("daily", "frozen_research"):
            seen[(r.get("day"), r.get("pair_key"), r.get("set_key"))].add(r["series"])
    out["duplicate_line_sets"] = sum(len(v) - 1 for v in seen.values() if len(v) > 1)
    out["reading"] = ("Registry totals match a fresh recount." if not out["consistency"] else
                      f"{len(out['consistency'])} versions differ from a fresh recount (new settlements since the "
                      "registry was written are the usual cause).")
    return out


def _md(st, disp, regv, now):
    lines = ["# Settlement and display audit of official predictions", "",
             f"Checked {now.isoformat()}. A leg is overdue when it is still pending four hours after kickoff.", "",
             "## Legs by state", "", "| Series | Verified | Pending | Void |", "| --- | --- | --- | --- |"]
    for s, t in st["legs_by_state"].items():
        lines.append(f"| {s} | {t.get('verified', 0)} | {t.get('pending', 0)} | {t.get('void', 0)} |")
    lines += ["", "## Time from full time to the verified result", "",
              "| Series | Verified legs | Median minutes | 90th percentile | Within 60 min | Over 4 h |",
              "| --- | --- | --- | --- | --- | --- |"]
    for s, t in st["latency"].items():
        lines.append(f"| {s} | {t['verified_legs']} | {t['median_minutes_after_full_time']} | {t['p90_minutes']} | "
                     f"{t['within_60_minutes']} | {t['over_4_hours']} |")
    lines += ["", f"## Overdue legs ({len(st['overdue_pending'])})", ""]
    for o in st["overdue_pending"][:40]:
        lines.append(f"* {o['series']} {o['match']} ({o['kickoff_utc']}, {o['hours_since_kickoff']} h): {o['reason']}; "
                     f"provider status at last check: {o.get('provider_status_at_last_check') or 'not recorded yet'}")
    lines += ["", "## Website against the grader", "",
              f"Doubles checked: {disp.get('doubles_checked')}; locked games checked: {disp.get('games_checked')}; "
              f"problems: {len(disp.get('problems') or [])}.", ""]
    for p in (disp.get("problems") or [])[:30]:
        lines.append(f"* {json.dumps(p)}")
    lines += ["", "## Registry validation", "", regv.get("reading", ""), "",
              f"Series without a version number: {json.dumps(regv.get('unmapped_series'))}.",
              f"Identical line sets frozen by more than one series on the same pair and day: {regv.get('duplicate_line_sets')} "
              "(these rows are not independent trials).", "", "| Series | Verified | Hits | Expected | z | Reading |",
              "| --- | --- | --- | --- | --- | --- |"]
    for c in regv.get("calibration") or []:
        lines.append(f"| {c['series']} | {c['verified']} | {c['hits']} | {c.get('expected', '-')} | {c.get('z', '-')} | "
                     f"{c['reading']} |")
    return "\n".join(lines) + "\n"


def _sources_md(src):
    lines = ["", "## Data sources of locked V52 predictions (main source: API-Football)", "",
             f"Legs: {src['legs']}; mean share of evidence items from API-Football: {src['mean_api_football_share']}.", ""]
    for item, c in sorted(src["by_item"].items()):
        lines.append(f"* {item}: " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))
    return "\n".join(lines) + "\n"


def run(root=None, now=None, write=True):
    import v47_pro_five as V
    root = Path(root or V.ROOT)
    now = V.utc(now or datetime.now(timezone.utc))
    st = settlement(root, now)
    try:
        disp = display(root, now)
    except Exception as exc:  # noqa: BLE001  an audit failure is itself reported
        disp = {"error": type(exc).__name__, "detail": str(exc)[:300], "problems": [{"kind": "display_audit_failed"}]}
    regv = registry_validation(root)
    rep = {"checked_at_utc": now.isoformat(), "settlement": st, "display": disp, "data_sources": sources(root)}
    if write:
        out = root / V.OUT_NAME / "v52_1"
        out.mkdir(parents=True, exist_ok=True)
        (out / "settlement_audit.json").write_text(json.dumps(rep, indent=1, default=str) + "\n")
        (REPO / "research" / "v52" / "registry_validation.json").write_text(json.dumps(regv, indent=1) + "\n")
        (REPO / "research" / "v52" / "SETTLEMENT.md").write_text(_md(st, disp, regv, now) + _sources_md(rep["data_sources"]))
    return rep, regv


if __name__ == "__main__":
    rep, regv = run()
    print(json.dumps({"overdue": len(rep["settlement"]["overdue_pending"]),
                      "display_problems": len(rep["display"].get("problems") or []),
                      "latency": rep["settlement"]["latency"], "registry": regv["reading"]}, indent=1))
