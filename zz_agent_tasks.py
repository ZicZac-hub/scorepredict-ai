"""What each of the ten agents really does (see ``zz_agents``).

Every task reads saved records and returns numbers it worked out itself. Only two tasks act:
``zz-data.fetch_finals`` asks the provider for finals that are overdue, through the same bounded
collector the website uses, and ``zz-update.restart_job`` starts an existing GitHub job again.
Research trials stay under data/zz_agents. Official picks, results and model routing are immutable.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys

import website_routing as routing
import zz_agent_diagnosis as diagnosis
import zz_agent_matches as matches
import zz_agent_news as news
import zz_agent_players as players
import zz_agent_research as research
from zz_agent_tools import AGENTS, FIVE_TASKS, HERE, REPO, SITE, SECRETS, Permanent, Unavailable, at_most, read, utc, wilson

OFFICIAL = "v52_sets"
FROZEN_DIRS = ("v52_sets", "v52_single_sets", "v52_world_sets", "v51_sets", "v51_single_sets", "pair_sets")
GAME_DIRS = ("v52_game_sets", "v51_game_sets")
V51_DAY, V52_DAY = "2026-12-12", "2026-12-14"     # website_routing: first Sydney day of each series
FINISHED, VOID = ("FT", "AET", "PEN"), ("PST", "CANC", "ABD", "AWD", "WO")
MOVED = timedelta(minutes=30)                     # v51_settle.KICKOFF_CORRECTION
# file: (longest expected quiet time in hours, what may be started again from here)
SHADOW_JOB = "v64-unofficial.yml"
JOBS = {SHADOW_JOB: (0.75, True), "v47-pro-five.yml": (6, False), "prematch-evidence.yml": (3, True), "backfill-verified-results.yml": (12, True),
        "verify-prospective-results.yml": (14, True), "fast-website-results.yml": (12, True),
        "diagnose-collection-health.yml": (14, True), "index-prediction-evidence.yml": (14, True),
        "v51-research.yml": (12, False), "website-check.yml": (30, False), "prediction-tests.yml": (None, False)}
JOB_NAMES = {"v64-unofficial.yml": "Private shadow check", "v47-pro-five.yml": "Live loop", "prematch-evidence.yml": "Pre-match collection",
             "backfill-verified-results.yml": "Final scores back-fill", "verify-prospective-results.yml": "Result verification",
             "fast-website-results.yml": "Fast results", "diagnose-collection-health.yml": "Coverage report",
             "index-prediction-evidence.yml": "Evidence index", "v51-research.yml": "Nightly research",
             "website-check.yml": "Website check", "prediction-tests.yml": "Regression tests"}
SERIES = {"v52_sets": "Official pick", "v52_single_sets": "One-game pick", "v52_world_sets": "Worldwide pick",
          "v51_sets": "Earlier model's pick", "v51_single_sets": "Earlier model's one-game pick", "pair_sets": "First daily series"}
SITE_FILES = ("app.py", "site_reload.py", "matchday_site.py", "website_build.py", "website_data_sync.py", "live_board.py",
              "matchday_web/index.html", "matchday_web/app.js", "matchday_web/app.css",
              "matchday_web/motion.js", "matchday_web/ball.js", "matchday_web/vendor/three-ball.min.js",
              "zz_agents.py", "zz_agent_tools.py", "zz_agent_tasks.py", "zz_agent_learning.py", "zz_agent_research.py",
              "zz_agent_diagnosis.py", "zz_agent_watch.py", "zz_agent_matches.py", "v60_ahead.py", "v59_owner_pair.py",
              "v61_owner_lock.py", "v63_double.py", "v54_prices.py", "v62_prices.py", "v62_official.py", "v62_late_locks.py", "v53_market.py", "v51_settle.py",
              "v56_double.py", "v57_big_five.py", "v56_official.py", "v65_model.py", "v65_adapters.py", "v65_double.py", "v65_site.py", "v65_early.py", "v65_week.py", "zz_agent_critic.py")


def sydney_day(value):
    from zoneinfo import ZoneInfo
    return utc(value).astimezone(ZoneInfo("Australia/Sydney")).date().isoformat()


def digest(body):
    """The engine's record fingerprint, worked out here so the engine does not check itself."""
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def minutes(a, b):
    return round((utc(a) - utc(b)).total_seconds() / 60, 1)


def plural(n, word):
    return f"{n} {word}{'' if n == 1 else 'es' if word.endswith('ch') else 's'}"


# ------------------------------------------------------------------------------------ raw results

def _raw_final(row, now):
    """A stored final this audit may count at ``now``: (home, away, kickoff, status, home id, away id,
    receipt), None when it was not received yet, or the word for what is wrong with it."""
    try:
        goals = [row["home_goals"], row["away_goals"]]
        kickoff, seen = utc(row["kickoff_utc"]), utc(row["verified_at_utc"])
        ids = [str(row[k]) for k in ("home_team_id", "away_team_id")]
        if row.get("provider") != "API-Football" or row["home_team_id"] is None or row["away_team_id"] is None:
            return "identity"
        if row.get("score_basis") != "regulation" or row.get("status") not in (*FINISHED, "FINISHED"):
            return "basis"
        if not all(type(g) is int and g >= 0 for g in goals) or seen <= kickoff:
            return "values"
    except (KeyError, TypeError, ValueError):
        return "values"
    return None if seen > now else (*goals, row["kickoff_utc"], row.get("status"), *ids, seen)


def _raw_corrections(root, now, only="*"):
    """{fixture: [(confirmed, "2-1" or "void")]} oldest first, as confirmed by ``now``. An entry that
    cannot be read is skipped by itself: it hides neither the score before it nor the one after it."""
    out = {}
    for path in (root / "v47_pro_five" / "result_corrections").glob(f"{only}.json"):
        row = read(path) or {}
        steps = []
        for item in row.get("history") or []:
            try:
                at, to = utc(item["confirmed_at_utc"]), str(item["to"])
                if at <= now and (to == "void" or all(p.isdecimal() for p in to.split("-")) and len(to.split("-")) == 2):
                    steps.append((at, to))
            except (KeyError, TypeError, ValueError):
                continue
        if steps and str(row.get("fixture_id")) == path.stem:
            out[path.stem] = sorted(steps, key=lambda s: s[0])
    return out


def raw_finals(root, now):
    """{fixture: (home, away, kickoff, status, home id, away id)} read straight from result files,
    90-minute scores only, as known at ``now``.

    Deliberately not the engine's own reader: this is the second opinion. Two stored finals that
    disagree are kept out until a confirmed correction settles them."""
    root, now, out, problems = Path(root), utc(now), {}, []
    rows = [(str(r.get("fixture_id")), r, False) for r in (
        *(read(root / "prematch" / "verified_results.json") or {}).values(),
        *(read(root / "v10_prospective" / "verified_results.json") or {}).values(),
        *(read(p) or {} for p in (root / "prospective_ledger" / "settlements").glob("*.json"))) if isinstance(r, dict)]
    for path in (root / "v47_pro_five" / "results").glob("*.json"):
        row = read(path)
        if not isinstance(row, dict) or str(row.get("fixture_id")) != path.stem:
            problems.append(("result_file", path.stem, "a result file is unreadable or names another match"))
            continue
        rows.append((path.stem, row, True))
    for fid, row, own in rows:
        got = _raw_final(row, now)
        if isinstance(got, str) and own:
            problems.append(("result_basis", fid, {"basis": "a stored final is not a 90-minute score",
                                                   "identity": "a stored final does not name its provider and teams"}.get(
                                                       got, "a stored final has impossible goals or times")))
        if isinstance(got, tuple):
            out.setdefault(fid, []).append(got)
    fixes, finals = _raw_corrections(root, now), {}
    for fid, found in out.items():
        found.sort(key=lambda r: r[6])
        first, steps = found[0], fixes.get(fid)
        last = steps[-1] if steps else None
        disputed = len({(r[0], r[1], r[4], r[5]) for r in found}) > 1
        if disputed and not (last and last[0] >= max(r[6] for r in found)):
            problems.append(("result_conflict", fid, "two stored finals of one match disagree"))
            continue
        if last and last[1] == "void":
            continue                              # the old score no longer counts
        if last:
            first = (*map(int, last[1].split("-")), *first[2:])
        finals[fid] = first[:6]
    return finals, problems


def _raw_void(root, leg, now):
    """When this match was called off at this kickoff, as recorded by ``now``, or None."""
    fid = str(leg["fixture_id"])
    void = read(Path(root) / "v47_pro_five" / "void" / f"{fid}.json") or {}
    try:
        at = utc(void["recorded_at_utc"])
        if (void.get("provider") == "API-Football" and str(void["fixture_id"]) == fid and void.get("status") in VOID
                and at <= now and abs(utc(void["original_kickoff_utc"]) - utc(leg["kickoff_utc"])) <= MOVED):
            return at
    except (KeyError, TypeError, ValueError):
        pass
    return None


def leg_final(root, leg, finals, now=None, *, issued=None):
    """("verified", "2-1"), ("void", None), ("pending", None) or ("mismatch", None) for one frozen match."""
    fid = str(leg["fixture_id"])
    now = utc(now or datetime.now(timezone.utc))
    called_off = _raw_void(root, leg, now)
    steps = _raw_corrections(Path(root), now, fid).get(fid)
    if steps and steps[-1][1] == "void" or called_off and not (steps and steps[-1][0] > called_off):
        return "void", None                      # called off at this kickoff, not at an earlier date
    if fid in finals:
        h, a, ko, _, home, away = finals[fid]
        if abs(utc(ko) - utc(leg["kickoff_utc"])) > MOVED:
            return "void", None                  # played at another time than the one predicted
        if (leg.get("home_team_id") and str(leg["home_team_id"]) != home) or \
                (leg.get("away_team_id") and str(leg["away_team_id"]) != away):
            return "mismatch", None
        if issued is not None and utc(issued) >= utc(ko):
            return "void", None
        return "verified", f"{h}-{a}"
    return "pending", None


def frozen(base, folder):
    for path in sorted((base / folder).glob("*.json" if folder not in GAME_DIRS else "*/*.json")):
        yield path, read(path)


# ------------------------------------------------------------------------------------ zz-data

def research_coverage(ctx):
    panel = read(ctx.root / "llm_research" / "status.json") or {}
    errors = dict(panel.get("last_attempt_errors") or {})
    # Early reports conflated "failed on one leg" with "no forecast". For those
    # only, check the exact frozen fixture receipts from this run. No network.
    accepted = {k: v.get("accepted", 0) for k, v in (panel.get("provider_coverage") or {}).items()}
    if not accepted and errors and panel.get("captured"):
        for fid in set(map(str, panel.get("selected_fixture_ids") or [])):
            if not fid.isdecimal():
                continue
            for path in (ctx.root / "llm_research/forecasts").glob(f"API-Football_{fid}_*.json"):
                rec = read(path)
                try:
                    if not (rec["research_only"] is True and rec["provider"] == "API-Football" and str(rec["fixture_id"]) == fid
                            and utc(panel["checked_at_utc"]) <= utc(rec["research_as_of_utc"]) <= utc(rec["captured_at_utc"]) <= ctx.now
                            and utc(rec["captured_at_utc"]) < utc(rec["kickoff_utc"])
                            and (not panel.get("matched_original_forecast_ids")
                                 or rec["source_forecast_id"] in panel["matched_original_forecast_ids"])):
                        continue
                    for name in panel.get("configured_providers", []):
                        if name in rec["votes"]:
                            accepted[name] = accepted.get(name, 0) + 1
                    break
                except (KeyError, TypeError, ValueError):
                    continue
    for name, count in accepted.items():
        if count:
            errors.pop(name, None)
    # Keep an actionable category without exposing request data, provider text or credentials.
    reasons = {"billing_required": "billing required", "billing_or_credit_required": "billing or credit required",
               "invalid_or_expired_key": "key rejected", "invalid_request_or_model": "request or model rejected",
               "provider_timeout": "response timed out", "quota_or_rate_limit": "quota or rate limit",
               "configured_model_unavailable": "model unavailable", "insufficient_permissions_or_plan": "access denied"}
    partial = []
    for name in ("openai", "claude", "gemini", "grok", "deepseek", "mistral", "cohere", "groqcloud"):
        if name in errors:
            detail = errors[name] if isinstance(errors[name], dict) else {}
            reason = reasons.get(detail.get("reason"), "no usable forecast")
            ctx.issue("research_ai", name, f"{name.title()} research · {reason}", "zz-data")
        elif accepted.get(name) and name in (panel.get("provider_error_details") or {}):
            partial.append(name)
            ctx.issue("research_partial", name, f"{name.title()} supplied only part of the research pair", "zz-data")
    return {"at": panel.get("last_attempt_at_utc"), "failed": len(errors), "partial": partial, "accepted": accepted}


def data_freshness(ctx):
    base, now = ctx.base, ctx.now
    v51 = (read(base / "v51" / "status.json") or {}).get("scan") or {}
    v52 = read(base / "v52" / "status.json") or {}
    v47 = (read(base / "status.json") or {}).get("capture") or {}
    if not v51 or not v52 or not v47:
        raise RuntimeError("a status file of the live loop is missing or unreadable")
    ages = {"results": minutes(now, v47["checked_at_utc"]), "evidence": minutes(now, v51["checked_at_utc"]),
            "predictions": minutes(now, (v52.get("cycle") or {})["checked_at_utc"])}
    cover = read(ctx.root / "prospective_ledger" / "capture_coverage.json") or {}
    if cover.get("collector_started_at_utc"):
        ages["collector"] = minutes(now, cover["collector_started_at_utc"])
    for name, age in ages.items():
        limit = 240 if name == "collector" else 60
        if age > limit:
            ctx.issue("stale", name, f"{name.capitalize()} were last refreshed {age / 60:.1f} hours ago", "zz-update")
            if name == "collector":
                ctx.ask("zz-update", "restart_job", JOB_NAMES["prematch-evidence.yml"], {"job": "prematch-evidence.yml"})
    for name, why in ((v52.get("cycle") or {}).get("errors") or {}).items():
        ctx.issue("step_failed", name, f"The live step '{name}' failed in the last cycle", "zz-update", "fail")

    account = v51.get("api_football_account") or {}
    import v55_collection as C
    day = now.date().isoformat()
    tracked = sum(C.ledger_totals(ctx.root, day).values())
    used, limit = account.get("used_today"), account.get("limit_day")
    allowance = {"used": used, "limit": limit, "tracked": tracked, "mode": v51.get("account_mode"), "day": day,
                 "as_of": v51["checked_at_utc"]}
    if type(used) is int and limit and used >= 0.85 * limit:
        ctx.issue("allowance", day, f"API-Football has {limit - used} of {limit} requests left today", "zz-data")
    for provider, row in ((v51.get("collection_health") or {}).get("providers") or {}).items():
        for path, end in (row.get("endpoints") or {}).items():
            if end.get("state") not in ("working", None):
                ctx.issue("provider", f"{provider}{path}", f"{provider} {path} is {end['state']}", "zz-data")

    finals, _ = raw_finals(ctx.root, now)
    late, days = {}, {}
    for folder in (*GAME_DIRS, OFFICIAL):
        for path, rec in frozen(base, folder):
            for leg in (rec or {}).get("fixtures") or ([rec["fixture"]] if (rec or {}).get("fixture") else []):
                ko = utc(leg["kickoff_utc"])
                days.setdefault((folder, str(leg["fixture_id"]), leg["kickoff_utc"]), []).append(path.parent.name)
                if ko + timedelta(hours=4) < now and leg_final(ctx.root, leg, finals, now)[0] == "pending":
                    late[str(leg["fixture_id"])] = (ko, f"{leg.get('home_team')} v {leg.get('away_team')}")
    twice = [k for k, v in days.items() if k[0] in GAME_DIRS and len(v) > 1]
    for _, fid, _ in twice[:5]:
        ctx.issue("duplicate", fid, f"Match {fid} was frozen twice for one kickoff", "zz-audit", "fail")
    if late:
        # Reserve room for a full batch before asking the bounded collector.
        if type(used) is int and limit and used + 3 <= limit and ages["evidence"] <= 60:
            ctx.ask("zz-data", "fetch_finals", "overdue finals", {"matches": len(late)})
        oldest = min(late.values())
        ctx.issue("finals_overdue", "all", f"{plural(len(late), 'predicted match')} over 4 hours past kickoff without a "
                  f"verified final; oldest {oldest[1]}", "zz-data")

    plan = ((v52.get("scan") or {}).get("days") or {})
    nxt = {d: r for d, r in plan.items() if r.get("status") == "preview"}
    prices = v51.get("price_checks") or {}
    soon, fresh = prices.get("locking_soon") or 0, prices.get("priced_within_the_hour") or 0
    if soon and fresh < soon:
        ctx.issue("prices", "locking soon", f"{soon - fresh} of {soon} matches have no price download in the last hour", "zz-data")
    updated = prices.get("provider_fresh")
    if soon and updated is not None and updated < soon:
        ctx.issue("price_age", "provider timestamps",
                  f"{soon - updated} of {soon} matches lack a provider update in the last hour "
                  f"({prices.get('provider_unknown', 0)} without a usable price list)", "zz-data")
    panel = research_coverage(ctx)
    quiet = max(ages[k] for k in ("results", "evidence", "predictions"))
    return {"summary": f"Live data {quiet:.0f} min old, {plural(len(late), 'final')} overdue, "
                       f"{used} of {limit} requests used",
            "metrics": {"ages_minutes": ages, "allowance": allowance, "finals_overdue": len(late),
                        "matches_next_day": {d: r.get("games") for d, r in nxt.items()},
                        "locking_soon": soon, "freshly_priced": fresh, "provider_fresh": updated, "duplicates": len(twice),
                        "panel": panel}}


def data_fetch_finals(ctx):
    """Ask for overdue finals: at most three requests, through the website's own bounded collector."""
    key = ctx.env.get("API_FOOTBALL_KEY")
    if not key:
        raise Unavailable("no API-Football key on this machine")
    import website_fast_results as W
    out = W.collect(ctx.root, now=ctx.now if ctx.o.fixed else None, key=key)
    if out.get("paused"):
        raise Unavailable(f"API-Football refused more requests ({out['paused']}); the matches stay due")
    return {"summary": f"Checked {plural(out['checked'], 'due match')}: {out['stored']} finals stored, "
                       f"{out['voided']} void", "metrics": out}


# ------------------------------------------------------------------------------------ zz-scores

MODELS = (("prices", "market_grid"), ("earlier", "v51_grid"), ("live", "v52_grid"))
MODEL_NAMES = {"prices": "Bookmaker prices", "earlier": "Earlier model", "live": "Live model"}


def frozen_games(ctx):
    """Every settled game that froze all three grids at one cutoff: [(day, league, (h, a), {model: grid})]."""
    finals, _ = raw_finals(ctx.root, ctx.now)
    rows, seen = [], set()
    for path, rec in frozen(ctx.base, "v52_game_sets"):
        if not rec or not all(rec.get(g) for _, g in MODELS):
            continue
        body = {k: v for k, v in rec.items() if k != "record_sha256"}
        leg = rec["fixture"]
        if digest(body) != rec.get("record_sha256") or not utc(rec["predicted_at_utc"]) < utc(leg["kickoff_utc"]):
            continue
        state, score = leg_final(ctx.root, leg, finals, ctx.now, issued=rec["predicted_at_utc"])
        if state != "verified" or leg["fixture_id"] in seen:
            continue
        seen.add(leg["fixture_id"])
        h, a = (min(int(x), 10) for x in score.split("-"))
        rows.append((rec["sydney_date"], leg.get("competition"), (h, a), {m: rec[g] for m, g in MODELS}))
    return rows


def measure(rows, model):
    """Proper scores and hit counts of one model on these games."""
    n = len(rows)
    loss = brier = top = five = top_p = five_p = wdl = 0.0
    kinds = {"0-0": [0, 0.0], "draws": [0, 0.0], "0 or 1 goal": [0, 0.0], "5 or more goals": [0, 0.0]}
    for _, _, (h, a), grids in rows:
        g = grids[model]
        cells = sorted(((p, i, j) for i, r in enumerate(g) for j, p in enumerate(r)), reverse=True)
        p = max(g[h][a], 1e-9)
        loss -= math.log(p)
        brier += 1 - 2 * g[h][a] + sum(q * q for q, _, _ in cells)
        top += cells[0][1:] == (h, a)
        five += (h, a) in [c[1:] for c in cells[:5]]
        top_p += cells[0][0]
        five_p += sum(c[0] for c in cells[:5])
        sides = [sum(q for q, i, j in cells if (i > j) - (i < j) == s) for s in (1, 0, -1)]
        wdl += (1, 0, -1)[sides.index(max(sides))] == (h > a) - (h < a)
        for name, test in (("0-0", lambda i, j: i + j == 0), ("draws", lambda i, j: i == j),
                           ("0 or 1 goal", lambda i, j: i + j <= 1), ("5 or more goals", lambda i, j: i + j >= 5)):
            kinds[name][0] += test(h, a)
            kinds[name][1] += sum(q for q, i, j in cells if test(i, j))
    return {"games": n, "log_loss": round(loss / n, 4), "brier": round(brier / n, 4),
            "top_score_hits": int(top), "top_score_expected": round(top_p, 1),
            "top_five_hits": int(five), "top_five_expected": round(five_p, 1), "win_draw_lose_hits": int(wdl),
            "kinds": {k: {"happened": c, "expected": round(e, 1)} for k, (c, e) in kinds.items()}}


def day_gain(rows, better, worse, draws=2000, seed=20261220):
    """Log-loss gain of ``better`` over ``worse`` with a 95% range from resampling whole days."""
    days = {}
    for day, _, (h, a), g in rows:
        days.setdefault(day, []).append(math.log(max(g[better][h][a], 1e-9)) - math.log(max(g[worse][h][a], 1e-9)))
    groups, rng, means = list(days.values()), random.Random(seed), []
    for _ in range(draws):
        pick = [groups[rng.randrange(len(groups))] for _ in groups]
        means.append(sum(map(sum, pick)) / sum(map(len, pick)))
    means.sort()
    return {"better": better, "worse": worse, "games": len(rows), "days": len(days),
            "gain": round(sum(map(sum, groups)) / len(rows), 5),
            "low": round(means[int(0.025 * draws)], 5), "high": round(means[int(0.975 * draws) - 1], 5)}


def scores_compare(ctx):
    rows = frozen_games(ctx)
    if len(rows) < 30:
        return {"summary": f"Only {len(rows)} settled games so far; 30 needed", "metrics": {"games": len(rows)}}
    models = {m: measure(rows, m) for m, _ in MODELS}
    gains = [day_gain(rows, "live", "prices"), day_gain(rows, "live", "earlier")]
    leagues = {}
    for row in rows:
        leagues.setdefault(row[1], []).append(row)
    by_league = [{"league": k, **{x: measure(v, "live")[x] for x in ("games", "log_loss", "top_score_hits", "win_draw_lose_hits")}}
                 for k, v in leagues.items() if len(v) >= 15]
    for g in gains:
        if g["high"] < 0:                        # the live model is clearly behind something simpler
            ctx.issue("behind", g["worse"], f"The live model is behind {MODEL_NAMES[g['worse']].lower()} on the same games",
                      "zz-scores")
            ctx.ask("zz-audit", "review", f"{g['worse']} instead of live", {"better": g["worse"], "worse": "live"})
        elif g["low"] > 0:
            ctx.ask("zz-audit", "review", f"live over {g['worse']}", {"better": "live", "worse": g["worse"]})
    live, first = models["live"], gains[0]
    verdict = ("better than" if first["low"] > 0 else "worse than" if first["high"] < 0 else "level with")
    return {"summary": f"{live['games']} games on {plural(first['days'], 'day')}: live model {verdict} bookmaker prices; "
                       f"top score right {live['top_score_hits']} times, {live['top_score_expected']:.0f} expected",
            "metrics": {"models": models, "gains": gains, "leagues": sorted(by_league, key=lambda r: -r["games"])[:12],
                        "website": {"games": live["games"], "days": first["days"], "verdict": verdict,
                                    "rows": [{"name": MODEL_NAMES[m], "log_loss": v["log_loss"], "top": v["top_score_hits"],
                                              "five": v["top_five_hits"], "wdl": v["win_draw_lose_hits"]}
                                             for m, v in models.items()], "kinds": live["kinds"]}}}


# ------------------------------------------------------------------------------------ zz-pairs

def pick_faults(rec, day):
    """Rules of the official pick, checked on the frozen record itself."""
    out, lines = [], [(x["score1"], x["score2"]) for x in rec["five"]["lines"]]
    legs = rec["fixtures"]
    if len(lines) != 5 or len(set(lines)) != 5:
        out.append("it does not hold exactly five different combinations")
    if len(legs) != 2 or legs[0]["fixture_id"] == legs[1]["fixture_id"]:
        out.append("it does not use two different matches")
    if not utc(rec["predicted_at_utc"]) < min(utc(x["kickoff_utc"]) for x in legs):
        out.append("it was not locked before the first kickoff")
    if rec["sydney_date"] != day:
        out.append("it is filed under another day")
    return out


def pairs_daily(ctx):
    base, now, today = ctx.base, ctx.now, sydney_day(ctx.now)
    days = []
    for path, rec in frozen(base, OFFICIAL):
        days.append(path.stem)
        for fault in pick_faults(rec, path.stem) if rec else ["the file is unreadable"]:
            ctx.issue("pick_rule", path.stem, f"Official pick of {path.stem}: {fault}", "zz-audit", "fail")
    plan = ((read(base / "v52" / "status.json") or {}).get("scan") or {}).get("days") or {}
    for day, row in sorted(plan.items()):
        lock = row.get("locks_at_utc")
        if row.get("status") == "preview" and lock and utc(lock) + timedelta(minutes=20) < now and day not in days:
            ctx.issue("missed_lock", day, f"The pick for {day} was due at {utc(lock):%H:%M} UTC and is not saved", "zz-update", "fail")
            ctx.ask("zz-data", "freshness", f"missed lock {day}")
    coming = next(((d, r) for d, r in sorted(plan.items()) if r.get("status") == "preview" and d not in days), None)
    out = {"locked_days": len(days), "today": today, "today_locked": today in days}
    out["trial"] = research.issue_trial(ctx)
    out["series"] = "v52_sets"
    role = "V52 challenger" if today >= routing.V56_FROM_DAY else "Today's pick"
    text = f"{role} is {'locked' if today in days else 'not locked'}"
    if coming:
        day, row = coming
        prev = row.get("preview") or {}
        cover = (prev.get("five") or {}).get("estimated_coverage")
        out["next"] = {"day": day, "locks_at": row.get("locks_at_utc"), "matches": row.get("games"),
                       "pairs_compared": row.get("eligible_pairs"), "estimate": cover,
                       "fixtures": [f"{x.get('home_team')} v {x.get('away_team')}" for x in prev.get("fixtures") or []]}
        text += f"; next: {row.get('eligible_pairs')} pairs compared for {day}"
        if cover:
            text += f", best estimate {100 * cover:.1f}%"
    return {"summary": text, "metrics": out}


# ------------------------------------------------------------------------------------ zz-audit

def audit_settlement(ctx):
    """Frozen picks unchanged, their fingerprints right, and every final matching the raw result files."""
    store = ctx.o.base / "frozen.json"
    known, marks = read(store, {}) if not store.exists() else read(store), {}
    if not isinstance(known, dict):              # never start again from what is there now
        raise Permanent("the list of frozen fingerprints cannot be read; restore it from GitHub history")
    finals, problems = raw_finals(ctx.root, ctx.now)
    for code, fid, text in problems:
        ctx.issue(code, fid, f"Match {fid}: {text}", "zz-data", "fail")
    counts = {"records": 0, "verified": 0, "pending": 0, "void": 0}
    official = {}
    for folder in FROZEN_DIRS:
        for path, rec in frozen(ctx.base, folder):
            name, label = f"{folder}/{path.name}", f"{SERIES[folder]} of {path.stem}"
            marks[name] = hashlib.sha256(path.read_bytes()).hexdigest()
            counts["records"] += 1
            if not rec or digest({k: v for k, v in rec.items() if k != "record_sha256"}) != rec.get("record_sha256"):
                ctx.issue("fingerprint", name, f"{label}: the record does not match its own fingerprint", "zz-audit", "fail")
                continue
            legs = rec.get("fixtures") or [rec["fixture"]]
            states = [leg_final(ctx.root, leg, finals, ctx.now) for leg in legs]
            if any(s == "mismatch" for s, _ in states):
                ctx.issue("teams", name, f"{label}: the stored final belongs to other teams", "zz-data", "fail")
            state = ("void" if any(s == "void" for s, _ in states) else
                     "verified" if all(s == "verified" for s, _ in states) else "pending")
            counts[state] += 1
            if folder == OFFICIAL:
                hit = [x for _, x in states] in [[x["score1"], x["score2"]] for x in rec["five"]["lines"]]
                official[path.stem] = (state, hit if state == "verified" else None)
    for name, mark in known.items():
        folder, file = name.split("/")
        label = f"{SERIES[folder]} of {Path(file).stem}"
        if name not in marks:
            ctx.issue("missing", name, f"{label}: the frozen record has disappeared", "zz-update", "fail")
        elif marks[name] != mark:
            ctx.issue("changed", name, f"{label}: the frozen record was changed after it was locked", "zz-audit", "fail")
    from zz_agent_tools import write
    if set(marks) - set(known):                  # first sight is kept for good; a later value never replaces it
        write(store, {**marks, **known})
    shown = ((read(ctx.base / "v52" / "status.json") or {}).get("record") or {}).get("official_five") or []
    for row in shown:
        mine = official.get(row["day"])
        if mine and mine[0] == "verified" and row.get("hit") is not None and bool(row["hit"]) != mine[1]:
            ctx.issue("settlement", row["day"], f"{row['day']}: the published result of the pick differs from the audit", "zz-data", "fail")
    wins = sum(h is True for _, h in official.values())
    done = sum(s == "verified" for s, _ in official.values())
    integrity = sum(i["code"] in ("changed", "missing", "fingerprint") for i in ctx.found)
    status = f"{integrity} integrity problems" if integrity else "unchanged"
    return {"summary": f"{counts['records']} frozen picks checked, {status}. V52 series (includes challenger days) won {wins} of {done}",
            "metrics": {**counts, "official": {"wins": wins, "settled": done}, "new_marks": len(set(marks) - set(known))}}


def audit_accuracy(ctx):
    """The four rates, each on its own, from raw files only. Then the website's numbers against them."""
    import zz_agent_accuracy
    finals, _ = raw_finals(ctx.root, ctx.now)
    games = {}
    records = {}
    for folder, last in (("v51_game_sets", V52_DAY), ("v52_game_sets", "9999")):
        for path, rec in frozen(ctx.base, folder):
            if not rec or not V51_DAY <= rec["sydney_date"] < last:
                continue
            if digest({k: v for k, v in rec.items() if k != "record_sha256"}) != rec.get("record_sha256") or \
                    not utc(rec["predicted_at_utc"]) < utc(rec["fixture"]["kickoff_utc"]):
                continue
            state, score = leg_final(ctx.root, rec["fixture"], finals, ctx.now, issued=rec["predicted_at_utc"])
            fid = str(rec["fixture"]["fixture_id"])
            records[fid] = rec
            games[fid] = (
                state, score, rec.get("v52_prediction") or rec["v51_prediction"], rec["fixture"]["kickoff_utc"])
    late = sum(s == "pending" and utc(k) + timedelta(hours=4) < ctx.now for s, _, _, k in games.values())
    if late:
        ctx.ask("zz-data", "freshness", "check overdue finals", {"matches": late})
    probabilities = zz_agent_accuracy.report((s, records[fid]) for fid, (st, s, _, _) in games.items() if st == "verified")
    settled = [(s, p) for st, s, p, _ in games.values() if st == "verified"]
    wdl = exact = 0
    for score, pred in settled:
        h, a = map(int, score.split("-"))
        sides = [pred["home_win"], pred["draw"], pred["away_win"]]
        wdl += (1, 0, -1)[sides.index(max(sides))] == (h > a) - (h < a)
        exact += pred["top_scores"][0]["score"] == score
    doubles = {"five": [], "ten": []}
    for folder, series in (("pair_sets", routing.V48_DAILY), ("v51_sets", routing.V51_BIG),
                           (OFFICIAL, routing.V52_BIG)):
        for path, rec in frozen(ctx.base, folder):
            if not rec or not routing.shows(series, path.stem):
                continue
            states = [leg_final(ctx.root, leg, finals, ctx.now, issued=rec.get("predicted_at_utc")) for leg in rec["fixtures"]]
            if all(s == "verified" for s, _ in states):
                for name, done in doubles.items():
                    hit = [x for _, x in states] in [[x["score1"], x["score2"]] for x in rec[name]["lines"]]
                    done.append((path.stem, hit, rec[name]["estimated_coverage"]))
    # Independently settle the routed V57 decisions from raw regulation scores.
    # No V52 fallback and no ten-line series after the switch.
    import v56_official
    import v57_big_five as big
    registration = read(big.folder(ctx.root) / "registration.json")
    for day, record in v56_official.decisions(ctx.root).items():
        try:
            if not big.validate(ctx.root, record, day, registration, ctx.now):
                raise ValueError("unverified V57 decision")
            if record["status"] == "skipped":
                continue
            states = [leg_final(ctx.root, leg["fixture"], finals, ctx.now, issued=record["issued"]) for leg in record["legs"]]
            if all(state == "verified" for state, _ in states):
                scores = [score for _, score in states]
                doubles["five"].append((day, scores in record["lines"], record["coverage"]))
        except big.BAD:
            ctx.issue("five_record", day, f"Invalid V57 record for {day}", "zz-pairs", "fail")
    rate = lambda w, n: {"wins": w, "settled": n, "rate": round(100 * w / n, 1) if n else None, "range": wilson(w, n)}  # noqa: E731
    rates = {"win_draw_lose": rate(wdl, len(settled)), "exact_score": rate(exact, len(settled))}
    for name, done in doubles.items():
        wins = sum(h for _, h, _ in done)
        rates[name] = {**rate(wins, len(done)), "expected": round(sum(e for *_, e in done), 2),
                       "chance_of_so_few": round(at_most(wins, [e for *_, e in done]), 3)}
        if len(done) >= 10 and rates[name]["chance_of_so_few"] < 0.05:
            ctx.issue("too_hopeful", name, f"Exact {name}: {wins} wins where its own estimates expected "
                      f"{rates[name]['expected']}; such a run has under a 5% chance", "zz-scores")
    site = ctx.result("zz-design", "website").get("metrics") or {}
    checked = None
    if site.get("finals") == len(finals) and site.get("rates"):
        pairs = {"win_draw_lose": "win_draw_lose", "exact_score": "exact_score", "five": "five", "ten": "ten"}
        wrong = [k for k in pairs if [rates[k]["wins"], rates[k]["settled"]] != site["rates"][k]]
        checked = not wrong
        for k in wrong:
            ctx.issue("website_differs", k, f"The website shows {site['rates'][k][0]} of {site['rates'][k][1]} for "
                      f"{k.replace('_', ' ')}; the audit finds {rates[k]['wins']} of {rates[k]['settled']}", "zz-design", "fail")
        if wrong:
            ctx.ask("zz-design", "website", f"counts differ {ctx.now:%Y-%m-%d}")
    return {"summary": f"Win/draw/lose {rates['win_draw_lose']['rate']}%, exact score {rates['exact_score']['rate']}%, "
                       f"exact five {rates['five']['wins']} of {rates['five']['settled']}",
            "metrics": {"rates": rates, "wdl": probabilities, "from_day": V51_DAY, "games_void": sum(s == "void" for s, *_ in games.values()),
                        "games_mismatched": sum(s == "mismatch" for s, *_ in games.values()),
                        "games_pending": sum(s == "pending" for s, *_ in games.values()),
                        "after_extra_time": sum(v[3] in ("AET", "PEN") for v in finals.values()),
                        "website_agrees": checked, "finals": len(finals)}}


def audit_review(ctx):
    """A second look at a claimed improvement. Only zz-audit decides, and never on its own claim."""
    author = ctx.task["from"]
    if author in ("zz-audit", "schedule"):
        raise Permanent("a proposal cannot be reviewed by the agent that made it")
    better, worse = ctx.payload.get("better"), ctx.payload.get("worse")
    names = [m for m, _ in MODELS]
    if better not in names or worse not in names:
        raise Permanent("the proposal names an unknown model")
    rows = frozen_games(ctx)
    gain = day_gain(rows, better, worse, draws=5000, seed=int(digest([better, worse])[:8], 16))
    days = sorted({r[0] for r in rows})
    halves = [day_gain(part, better, worse, draws=200)["gain"] for part in
              ([r for r in rows if r[0] in days[:len(days) // 2]], [r for r in rows if r[0] in days[len(days) // 2:]]) if part]
    need = []
    if len(rows) < 1000:
        need.append(f"{len(rows)} of 1,000 games")
    if len(days) < 28:
        need.append(f"{len(days)} of 28 days")
    if need:
        decision, why = "more_data", "Needs more unseen games: " + " and ".join(need)
    elif gain["low"] > 0 and all(h > 0 for h in halves):
        decision, why = "supported", f"Better on {len(rows)} unseen games and in both halves of the period"
    else:
        decision, why = "rejected", "The gain does not hold in a second, separate check"
    row = {"at": ctx.now.isoformat(), "by": "zz-audit", "from": author, "subject": ctx.task.get("subject"),
           "decision": decision, "why": why, "gain": gain, "changes_the_live_model": False}
    ctx.o.state["reviews"] = (ctx.o.state["reviews"] + [row])[-30:]
    return {"summary": f"{ctx.task.get('subject')}: {why}", "metrics": row}


# ------------------------------------------------------------------------------------ zz-design

def site_check(root, now):
    """Build the website's data as visitors get it. Runs on its own, without keys, so it costs no request."""
    import time
    import matchday_site
    t0 = time.monotonic()
    data = matchday_site.build(root=root, now=now)
    took, text = round(time.monotonic() - t0, 1), json.dumps(data, allow_nan=False)
    perf, summary = data["performance"], data["outcome_summary"]
    # The page also counts frozen games of the engine used before V51_DAY; the audit starts there.
    same = [g for g in data["outcome_results"] if g["day"] >= V51_DAY]
    shown = [d for d in data["doubles"] if d.get("lines")]
    archive = data["prediction_archive"]["rows"]
    archive_bad = sum(1 for r in archive if r["kind"] == "Exact five" and not r.get("recheck")
                      and r["status"] == "verified" and r["hit"] is not None and r.get("lines")
                      and (len(r["lines"]) != 5 or len(set(r["lines"])) != 5 or
                           len(r["finals"]) != 2 or not all(isinstance(f, str) and f for f in r["finals"]) or
                           r["hit"] != (" & ".join(r["finals"]) in r["lines"])))
    return {"archive_bad": archive_bad, "archives": len(archive), "seconds": took, "megabytes": round(len(text.encode()) / 1e6, 2), "games": len(data["games"]),
            "games_today": sum(g["day"] == data["today"] for g in data["games"]), "doubles": len(shown),
            "latest_final": data["latest_verified_at"], "finals": len(raw_finals(root, utc(now))[0]),
            "shown": {"win_draw_lose": [summary["correct"], summary["total"]],
                      "exact_score": [perf["exact"]["wins"], perf["exact"]["settled"]]},
            "rates": {"win_draw_lose": [sum(g["correct"] for g in same), len(same)],
                      "exact_score": [sum(bool(g["won"]) for g in same), len(same)],
                      "five": [perf["five"]["wins"], perf["five"]["settled"]],
                      "ten": [perf["ten"]["wins"], perf["ten"]["settled"]]},
            "bad_lines": [d["day"] for d in shown if len({(x[0], x[2]) for x in d["lines"][:5]}) != 5]}


def design_website(ctx):
    env = {k: v for k, v in ctx.env.items() if k not in SECRETS}
    run = subprocess.run([sys.executable, str(HERE / "zz_agent_tasks.py"), "--site-check", str(ctx.root), ctx.now.isoformat()],
                         cwd=HERE, env=env, capture_output=True, text=True, timeout=55)
    if run.returncode:
        raise RuntimeError("the website's data could not be built: " + (run.stderr.strip().splitlines() or ["no message"])[-1])
    out = json.loads(run.stdout.strip().splitlines()[-1])
    missing = [f for f in SITE_FILES if not (HERE / f).is_file()]
    for name in missing:
        ctx.issue("file", name, f"The website file {name} is missing", "zz-update", "fail")
    if out["archive_bad"]:
        ctx.issue("archive", "five", f"{out['archive_bad']} archived results disagree with their five lines", "zz-audit", "fail")
        ctx.ask("zz-audit", "accuracy", "archive mismatch")
    if out["bad_lines"]:
        ctx.issue("lines", ",".join(out["bad_lines"]), "A five double on the website does not show five different lines", "zz-pairs", "fail")
    if not out["games"]:
        ctx.issue("empty", "games", "The website has no games to show", "zz-data", "fail")
    if out["megabytes"] > 6:
        ctx.issue("heavy", "data", f"The website sends {out['megabytes']} MB to each phone", "zz-design")
    if out["seconds"] > 40:                      # the build is stopped at 55
        ctx.issue("slow", "build", f"The website's data takes {out['seconds']} seconds to build", "zz-design")
    return {"summary": f"Website data builds in {out['seconds']} s, {out['megabytes']} MB, {out['games_today']} games today",
            "metrics": out}


# ------------------------------------------------------------------------------------ zz-update

def github(ctx, path, body=None):
    import requests
    token = ctx.env.get("GH_TOKEN") or ctx.env.get("GITHUB_TOKEN")
    if not token:
        raise Unavailable("no GitHub token on this machine, so job history cannot be read")
    url = f"https://api.github.com/repos/{ctx.env.get('GITHUB_REPOSITORY') or REPO}/actions/workflows/{path}"
    head = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    r = requests.post(url, headers=head, json=body, timeout=15) if body else requests.get(url, headers=head, timeout=15)
    if r.status_code in (401, 403, 404):
        raise Unavailable(f"GitHub answered {r.status_code}, so job history cannot be read")
    r.raise_for_status()
    return r.json() if not body else {}


def shadow_due(ctx, runs):
    """Replace a missed half-hour check only after 45 quiet minutes.

    A long-running follower publishes many times under the same GitHub run ID.
    A rerun can also keep its old creation time. Respect both signs of activity.
    """
    base = ctx.root / "v64"
    switch = read(base / "switch.json")
    if not isinstance(switch, dict) or switch.get("mode") not in ("shadow", "live"):
        return False
    if not runs or runs[0].get("conclusion") in ("skipped", "cancelled"):
        return False
    if any(r.get("status") != "completed" for r in runs):
        return False
    status = read(base / "status.json")
    times = [status.get("checked_at")] if isinstance(status, dict) else []
    times.extend(r.get(k) for r in runs for k in ("run_started_at", "created_at"))
    for at in times:
        if not at:
            continue
        try:
            if ctx.now - utc(at) < timedelta(minutes=45):
                return False
        except (TypeError, ValueError, AttributeError):
            continue
    return True


def update_workflows(ctx):
    table, waiting = {}, []
    for name, (quiet, may_restart) in JOBS.items():
        runs = github(ctx, f"{name}/runs?branch=main&per_page=8").get("workflow_runs") or []
        active = [r for r in runs if r["status"] != "completed"]
        done = [r for r in runs if r["status"] == "completed" and r["conclusion"] not in ("cancelled", "skipped")]
        failed = next((i for i, r in enumerate(done) if r["conclusion"] == "success"), len(done))
        last = max((utc(r["created_at"]) for r in runs), default=None)
        row = table[name] = {"last": last.isoformat() if last else None, "active": len(active), "failed_in_a_row": failed,
                             "result": done[0]["conclusion"] if done else None, "link": done[0]["html_url"] if done else None}
        label = JOB_NAMES[name]
        if failed:
            ctx.issue("job_failed", name, f"'{label}' failed {plural(failed, 'time')} in a row", "zz-update",
                      "fail" if failed > 2 else "warn")
        late = quiet and (last is None or ctx.now - last > timedelta(hours=quiet)) and not active
        if name == SHADOW_JOB:
            late = shadow_due(ctx, runs)
            if not late:
                continue
        if late:
            duration = "45 minutes" if name == SHADOW_JOB else f"{quiet} hours"
            ctx.issue("job_quiet", name, f"'{label}' has not started for {duration}", "zz-update")
        if may_restart and not active and failed < 3 and (late or failed):
            waiting.append(name)
            # Ordinary repeated requests are deduplicated for six hours. Each missed
            # shadow slot has its own key. Dispatch also rechecks the latest run.
            subject = f"{label} {ctx.now:%Y%m%d%H%M}" if name == SHADOW_JOB else label
            ctx.ask("zz-update", "restart_job", subject, {"job": name})
    good = sum(r["result"] == "success" for r in table.values())
    return {"summary": f"{good} of {len(table)} main jobs passed their last run" +
                       (f"; restarting {', '.join(JOB_NAMES[w] for w in waiting)}" if waiting else ""), "metrics": {"jobs": table}}


def update_restart(ctx):
    """Start a listed job again. A missing schedule and a failing job have different limits."""
    job, now = ctx.payload.get("job"), ctx.now
    if not JOBS.get(job, (0, False))[1]:
        raise Permanent(f"{job} may not be started from here")
    past = [utc(d["at"]) for d in ctx.o.state["dispatches"] if d["job"] == job]
    today = sum(now - t < timedelta(days=1) for t in past)
    # At most 32 replacements of the 48 planned keyless slots. No other budget changes.
    if any(now - t < timedelta(minutes=45) for t in past) or today >= (32 if job == SHADOW_JOB else 6):
        return {"summary": f"{JOB_NAMES[job]} was started recently; waiting for it", "metrics": {"started": False}}
    # Recheck at execution time, including requests coming from the data agent.
    runs = github(ctx, f"{job}/runs?branch=main&per_page=8").get("workflow_runs") or []
    done = [r for r in runs if r["status"] == "completed" and r["conclusion"] not in ("cancelled", "skipped")]
    if job == SHADOW_JOB and (not shadow_due(ctx, runs) or not done
                              or (done[0]["conclusion"] != "success" and today >= 6)):
        return {"summary": "Private shadow check is paused, current or already running", "metrics": {"started": False}}
    if (any(r["status"] != "completed" for r in runs)
            or (len(done) >= 3 and all(r["conclusion"] != "success" for r in done[:3]))
            or (done and done[0]["conclusion"] == "success" and
                now - utc(done[0]["created_at"]) < timedelta(hours=JOBS[job][0]))):
        return {"summary": f"Skipped restart after rechecking {JOB_NAMES[job]}", "metrics": {"started": False}}
    body = {"ref": "main"}
    if job == SHADOW_JOB:
        body["inputs"] = {"task": "follow"}
    if job == "prematch-evidence.yml":
        body["inputs"] = {"recovery_light": "true"}      # never the request-heavy six-hour pass
    github(ctx, f"{job}/dispatches", body)
    ctx.o.state["dispatches"] = (ctx.o.state["dispatches"] + [{"job": job, "at": now.isoformat()}])[-60:]
    return {"summary": f"Started {JOB_NAMES[job]}; its result is not known yet", "metrics": {"started": True, "job": job}}


def update_integrity(ctx):
    """Saved files the live loop and the website depend on can be read, and today's are being written."""
    bad, read_ok = [], 0
    today = sydney_day(ctx.now)
    paths = [p for p in (ctx.base / "status.json", ctx.base / "v51" / "status.json", ctx.base / "v52" / "status.json",
                         ctx.base / "v51" / "weights.json", ctx.base / "v52" / "weights.json",
                         ctx.root / "prematch" / "verified_results.json")]
    for folder in (*FROZEN_DIRS, "results", "void"):
        paths += sorted((ctx.base / folder).glob("*.json"))
    for folder in GAME_DIRS:
        paths += sorted((ctx.base / folder / today).glob("*.json"))
    for path in paths:
        if read(path) is None:
            bad.append(str(path.relative_to(ctx.root)))
        else:
            read_ok += 1
    for name in bad[:8]:
        ctx.issue("unreadable", name, f"{name} cannot be read", "zz-update", "fail")
    return {"summary": f"{read_ok} of {len(paths)} key files readable", "metrics": {"files": len(paths), "unreadable": len(bad), "code": code_mark()}}


def code_mark(root=HERE):
    """Fingerprint of the website's own code, so the running site can say whether it is the newest."""
    out = hashlib.sha256()
    for name in SITE_FILES:
        path = Path(root) / name
        out.update(name.encode() + b"\0" + (path.read_bytes() if path.is_file() else b"missing"))
    return out.hexdigest()[:16]


def update_deployment(ctx):
    import requests
    try:
        r = requests.get(SITE, timeout=20, allow_redirects=False, headers={"User-Agent": "ZicZac-Health-Check/1.0"})
        host = ("private" if r.is_redirect and ("share.streamlit.io" in r.headers.get("Location", "") or
                                                "/-/" in r.headers.get("Location", "")) else
                "reachable" if r.status_code == 200 else "unclear" if r.is_redirect else "down")
        code = r.status_code
    except requests.RequestException:
        raise Unavailable("the website's address cannot be reached from this machine") from None
    if host == "down":
        ctx.issue("site_down", "host", f"The website's host answered {code}", "zz-update", "fail")
    words = {"private": "the host answers; the site is private, so its pages are not opened from here",
             "reachable": "the host answers", "unclear": "the host redirects", "down": f"the host answered {code}"}
    return {"summary": "Website: " + words[host], "metrics": {"host": host, "http": code}}


def v65_preview(ctx, directory, day, view, legs):
    """V65's lines for the pair V63 has just previewed. Written after all locking work; a young one is kept."""
    import v65_double as v65
    from zz_agent_tools import write
    path = directory / v65.PREVIEW
    saved = read(path)
    if not v65.fresh_enough(saved, view, ctx.now, legs):
        try:
            saved = v65.seal(v65.preview(ctx.root, directory, ctx.now, day, view, legs))
            write(path, saved)
        except v65.base.BAD + (OSError, RuntimeError) as exc:
            ctx.issue("v65_preview", day, f"The combined preview is unavailable: {type(exc).__name__}", "zz-pairs")
            # Retire the previous forecast when its inputs have changed but recomputation failed.
            write(path, v65.seal({"day": day, "as_of": ctx.now.isoformat(), "prediction_engine": None,
                                  "state": "unavailable", "preview_only": True, "eligible_for_grading": False}))
            return {"day": day, "state": "unavailable"}
    return {k: saved.get(k) for k in ("day", "as_of", "expires", "state", "coverage", "lines", "combination", "v63_lines", "v63_coverage", "v64_lines")}


def five_task(ctx):
    # Keep heavy statistical dependencies out of imports in the web process.
    # From 21 Dec 2026 (owner: "start predicting big league") the five-line tasks run V57,
    # the big-league exact five; V56's every-league study records are kept, not extended.
    from v57_big_five import JOBS as study
    kind = ctx.task["kind"]
    if kind == "five_select":
        import v57_big_five as daily
        import v63_double as hybrid
        import v65_double as v65
        directory = daily.folder(ctx.root)
        reg = hybrid.registration(directory, ctx.now)
        release = v65.start(ctx.root, directory, ctx.now, ctx.env)
        if release is None and v65.enabled(ctx.root, ctx.env):
            ctx.issue("v65_release", "files", "The new engine's weights or registration cannot be used. The earlier engine decides undecided days", "zz-update", "fail")
    result = study[kind](ctx)
    if kind in ("five_select", "five_results"):
        # After the official work of this run, which it can never stop, delay or change.
        import unofficial_pair
        try:
            result["metrics"]["unofficial"] = rows = (unofficial_pair.lock if kind == "five_select" else unofficial_pair.grade)(ctx)
            for row in rows:
                if row and row["state"] == "error":
                    ctx.issue("unofficial_pair", f"{row.get('track', 'unofficial')} {row['day']}", f"Unofficial pick of {row['day']} unavailable: {row['reason']}", "zz-pairs")
        except unofficial_pair.BAD + (OSError, RuntimeError) as exc:
            ctx.issue("unofficial_pair", kind, f"Unofficial pick unavailable: {type(exc).__name__}", "zz-pairs")
    if kind == "five_results":
        # The permanent copy of every hit and miss. It only reads the decisions and finals above.
        import hit_miss
        try:
            result["metrics"]["hit_miss"] = kept = hit_miss.update(ctx)
            for name in kept["not_saved"]:
                ctx.issue("hit_miss", name, f"The {name} pick failed its checks and was not added to the hit/miss record", "zz-audit")
        except hit_miss.base.BAD + (OSError, RuntimeError) as exc:
            ctx.issue("hit_miss", kind, f"Hit/miss record unavailable: {type(exc).__name__}", "zz-audit")
    if kind == "five_select":
        # Never spend any of the lock window producing a speculative preview before a decision.
        # The outer research flags are the worker's read-only training contract. The
        # separately registered official decision has its own engine and live status.
        ahead = daily.V.sydney_day(ctx.now + daily.owner.AHEAD)
        if ahead >= hybrid.FIRST:
            result["metrics"].update(version=hybrid.VERSION, official_engine="V63", reference_engine="V58",
                                     v63_started=reg["started"], v63_from_day=hybrid.FIRST)
            name = "V63"
            if release and ahead >= v65.FIRST:
                name = "V65"
                result["metrics"].update(version=v65.VERSION, official_engine="V65", reference_engine="V63",
                                         v65_started=release["started"], v65_from_day=v65.FIRST)
            result["summary"] = name + " Exact Five Double · " + result["summary"]
        shown = None
        for day in daily.owner.days_ahead(ctx.now):
            if not hybrid.active(directory, day, ctx.now) or (directory / "decisions" / (day+".json")).exists():
                continue
            try:
                from zz_agent_tools import write
                legs = []
                view = hybrid.preview(ctx.root, ctx.now, day, legs)
                # A day whose last window has passed has nothing to preview: look at the next one.
                if shown is None or view.get("fixtures"):
                    shown = view
                    write(directory / "v63_preview.json", hybrid.seal(view))
                    result["metrics"]["v63_preview"] = view
            except daily.BAD + (OSError, RuntimeError) as exc:
                ctx.issue("v63_preview", day, f"V63 preview unavailable: {type(exc).__name__}", "zz-pairs")
                break
            if view.get("fixtures"):
                if v65.active(ctx.root, directory, day, ctx.now, ctx.env):
                    result["metrics"]["v65_preview"] = v65_preview(ctx, directory, day, view, legs)
                break
        # The owner's own pairs, after the official preview: the agents review them before the lock too.
        try:
            result["metrics"]["unofficial_previews"] = unofficial_pair.preview(ctx)
        except unofficial_pair.BAD + (OSError, RuntimeError) as exc:
            ctx.issue("unofficial_preview", "preview", f"Unofficial preview unavailable: {type(exc).__name__}", "zz-pairs")
    if kind in ("five_select", "five_results"):
        # What the automatic rule would have chosen beside a named pair. Research, after the official work.
        import v57_big_five as daily
        import v63_study
        try:
            result["metrics"]["named_study"] = (
                [r for r in (v63_study.record(ctx, day) for day in daily.base.days(ctx.now)) if r] if kind == "five_select"
                else v63_study.grade(ctx.root, ctx.now, daily.V._results(ctx.root)))
        except daily.BAD + (OSError, RuntimeError) as exc:
            ctx.issue("named_study", kind, f"Named pair study unavailable: {type(exc).__name__}", "zz-pairs")
    if kind in ("five_select", "five_results") and ctx.env.get("ZZ_WORLD_SHADOW", "true") != "false":
        import v56_double as world
        for name in world.SHADOWS:
            try:
                run = world.select if kind == "five_select" else world.audit
                result["metrics"][name] = run(ctx, shadow=name)["metrics"]
            except world.BAD + (OSError, RuntimeError) as exc:
                ctx.issue(name, kind, f"Worldwide study unavailable: {type(exc).__name__}", "zz-pairs")
    if kind == "five_inputs":
        result["metrics"]["named_pair"] = diagnosis.named_pair(ctx)
        if result["metrics"]["named_pair"]:
            result["summary"] += " · " + result["metrics"]["named_pair"]["summary"]
        result["metrics"]["own_pairs"] = diagnosis.own_pairs(ctx)
        for row in result["metrics"]["own_pairs"]:
            result["summary"] += " · " + row["summary"]
    if kind == "five_health":
        result["metrics"]["windows"] = diagnosis.window_gaps(ctx)
    return monitored(ctx, result)


def monitored(ctx, result):
    # Only after the primary task. A corrupt study can never block the official task.
    try:
        import zz_agent_shadow
        result["metrics"]["engine_check"] = zz_agent_shadow.check(ctx, result["metrics"])
    except Exception as exc:  # noqa: BLE001
        ctx.issue("engine_check", ctx.agent, "Could not read the private comparison", "zz-update")
        result["metrics"]["engine_check"] = {"state": "unavailable", "problem": type(exc).__name__}
    return result


def news_task(ctx):
    return monitored(ctx, news.search(ctx))


def data_task(ctx):
    report = players.collect(ctx)
    if ctx.env.get("API_FOOTBALL_KEY") and not ctx.o.fixed:
        try:
            from v66_data import collect, save, folder
            status = collect(ctx)
            save(folder(ctx.root) / "collection.json", dict(at=ctx.now.isoformat(), **status))
            if status.get("dates"):
                ctx.ask("zz-pairs", "v66", ctx.now.isoformat())
        except Exception as exc:
            status = {"state": "unavailable", "error": type(exc).__name__}
        report["metrics"]["v66_collection"] = status
    return report

def _of(module, name):
    """The V65 studies need numpy and the engines. The website imports this file, so they are loaded only when run."""
    def run(ctx):
        import importlib
        return getattr(importlib.import_module(module), name)(ctx)
    return run


HANDLERS = {
    **{(agent, "v66"): _of("zz_agent_v66", "task") for agent in AGENTS},
    **{(agent, kind): five_task for agent, (kind, _) in FIVE_TASKS.items()},
    ("zz-data", "freshness"): data_freshness, ("zz-data", "fetch_finals"): data_fetch_finals,
    ("zz-scores", "compare_models"): scores_compare, ("zz-pairs", "daily_pick"): pairs_daily,
    ("zz-audit", "settlement"): audit_settlement, ("zz-audit", "accuracy"): audit_accuracy,
    ("zz-scores", "fit"): research.fit_scores, ("zz-pairs", "study"): research.pair_study,
    ("zz-audit", "misses"): diagnosis.misses, ("zz-scores", "ideas"): diagnosis.ideas,
    ("zz-audit", "ideas_check"): diagnosis.ideas_check,
    ("zz-news", "search"): news_task, ("zz-data", "players"): data_task,
    ("zz-scores", "matches"): matches.research, ("zz-audit", "matches_check"): matches.check,
    ("zz-audit", "replicate"): research.replicate, ("zz-audit", "trials"): research.inspect_trials,
    ("zz-audit", "review"): audit_review, ("zz-design", "website"): design_website,
    ("zz-update", "workflows"): update_workflows, ("zz-update", "restart_job"): update_restart,
    ("zz-update", "integrity"): update_integrity, ("zz-update", "deployment"): update_deployment,
    ("zz-scores", "register"): _of("zz_agent_v65", "register"), ("zz-audit", "engines"): _of("zz_agent_v65", "audit"),
    ("zz-update", "release"): _of("zz_agent_release", "check"), ("zz-market", "history"): _of("zz_agent_market", "task"),
    ("zz-tactics", "scenarios"): _of("zz_agent_tactics", "task"), ("zz-critic", "review"): _of("zz_agent_critic", "task"),
    ("zz-pairs", "early_pick"): _of("v65_early", "task"), ("zz-pairs", "week_plan"): _of("v65_week", "task"),
}

if __name__ == "__main__":
    if sys.argv[1:2] == ["--site-check"]:
        print(json.dumps(site_check(Path(sys.argv[2]), sys.argv[3])))
