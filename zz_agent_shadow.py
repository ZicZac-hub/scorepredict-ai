"""Read-only checks of the two engines, performed after each worker's main task.

Only aggregate results leave this module. Model code and shadow score lines stay
out of the primary task and the public website.
"""
from datetime import timedelta

from zz_agent_tools import BIG_FIVE_DIR, DIR, UNOFFICIAL_DIR, read, utc


def _audit(ctx, rows, totals):
    from zz_agent_tasks import leg_final, raw_finals
    from v53_slate import intact
    done = [r for r in rows if r["state"] == "verified"]
    finals = raw_finals(ctx.root, ctx.now)[0] if done else {}
    boards = []
    for track, folder in (("official", BIG_FIVE_DIR), ("unofficial", UNOFFICIAL_DIR)):
        counts = totals[track]
        cases = [r for r in done if r["track"] == track]
        wins = [0, 0]
        for case in cases:
            day = case["day"]
            if utc(day + "T00:00:00Z").date().isoformat() != day:
                raise ValueError("invalid day")
            ref = read(ctx.root / DIR / folder / "decisions" / (day + ".json"))
            matched = read(ctx.root / "v64" / "matched" / track / (day + ".json"))
            if not (intact(ref) and intact(matched) and matched["record_sha256"] == case["matched_sha256"]
                    and ref["record_sha256"] == case["primary_sha256"] and intact(matched["forecast"])
                    and matched["forecast"]["v63"]["sha256"] == ref["record_sha256"]
                    and ref["cutoff"] == matched["forecast"]["cutoff"] == case["cutoff"]):
                raise ValueError("broken comparison link")
            scores = [leg_final(ctx.root, x["fixture"], finals, ctx.now)[1] for x in ref["legs"]]
            if not all(scores) or scores != case["scores"]:
                raise ValueError("finals disagree")
            for i, rec in enumerate((ref, matched["forecast"])):
                wins[i] += scores in rec["lines"]
        if (len(cases) != counts["verified"] or wins != [counts["v63"]["hits"], counts["v64"]["hits"]]
                or counts["invalid"] or counts["pending"] != sum(r["track"] == track and r["state"] == "pending" for r in rows)):
            raise ValueError("totals disagree")
        boards.append({"track": track, "verified": len(cases), "primary": wins[0], "shadow": wins[1],
                       "pending": counts["pending"], "invalid": counts["invalid"]})
    return boards


def check(ctx, metrics):
    from v53_slate import intact
    base = ctx.root / "v64"
    status, report = read(base / "status.json") or {}, read(base / "comparison.json")
    mode = (read(base / "switch.json") or {}).get("mode", "off")
    result = {"primary": "V63", "shadow": "V64", "mode": mode, "worker": ctx.agent, "live_change": False,
              "research_only": True, "state": "waiting", "summary": "Awaiting a private comparison"}
    if mode == "off":
        return {**result, "state": "off", "summary": "Shadow worker switched off"}
    if not report:
        if status.get("problem"):
            ctx.issue("shadow_worker", "status", "The shadow worker reported a problem", "zz-update")
        return result
    if not (intact(report) and report["primary"] == "V63" and report["shadow"] == "V64"
            and report["research_only"] is True and report["promotion"] == "manual review only"
            and status.get("official_engine") == "V63" and status.get("mode") == mode):
        raise ValueError("invalid shadow report")
    when = utc(report["checked_at"])
    rows, totals = report["rows"], report["totals"]
    preview = report.get("preview") or {}
    if preview.get("expires") and utc(preview["expires"]) <= ctx.now:
        preview = {}
    verified = sum(t["verified"] for t in totals.values())
    result.update(as_of=when.isoformat(), state="checked", verified=verified, preview=preview.get("state"))
    if (ctx.now - when > timedelta(hours=2) or when > ctx.now + timedelta(minutes=2) or status.get("problem")
            or status.get("checked_at") != report["checked_at"] or preview.get("state") == "invalid"
            or any(t["invalid"] for t in totals.values())):
        ctx.issue("shadow_worker", "status", "The private comparison is stale or invalid", "zz-update")
        return {**result, "state": "unavailable", "summary": "Comparison needs checking"}
    if ctx.agent == "zz-data":
        ids = preview.get("ids") or []
        have = sum(any((ctx.base / "odds" / fid).glob("*.json")) for fid in ids if fid.isdecimal())
        result.update(fixture_count=len(ids), price_files_for=have,
                      summary=f"Price files for {have} of {len(ids)} preview matches" if ids else "No active preview")
    elif ctx.agent == "zz-scores":
        result["loss"] = {k: [v[m]["mean_joint_log_loss"] for m in ("v63", "v64")] for k, v in totals.items()}
        result["news_pairs"] = sum(t["news_tested"] for t in totals.values())
        result["summary"] = f"{verified} verified comparisons, {result['news_pairs']} with a news adjustment"
    elif ctx.agent == "zz-pairs":
        if preview.get("v64"):
            shared = len(set(map(tuple, preview["v63"])) & set(map(tuple, preview["v64"])))
            result.update(shared_preview_lines=shared, summary=f"{shared} of 5 preview lines in common")
        else:
            result.update(summary=f"{sum(r.get('same_lines') is not None for r in rows)} matched forecasts")
        result["missed"] = sum(r["state"] == "missed" for r in rows)
        if result["missed"]:
            ctx.issue("comparison_gap", "pairs", "Some primary locks have no matching shadow forecast", "zz-update")
    elif ctx.agent == "zz-audit":
        result.update(scoreboard=_audit(ctx, rows, totals), summary=f"{verified} pairs checked against verified scores")
    elif ctx.agent == "zz-design":
        import website_routing
        current = [r for r in rows if r["track"] == "official" and r.get("matched_sha256")]
        for row in current:
            rec = read(ctx.root / DIR / BIG_FIVE_DIR / "decisions" / (row["day"] + ".json"))
            if website_routing.five_engine(row["day"], rec) != "V63" or rec["record_sha256"] != row["primary_sha256"]:
                raise ValueError("primary route changed")
        result.update(routes=len(current), summary=f"{len(current)} primary records checked for separation")
    elif ctx.agent == "zz-update":
        result.update(age_minutes=round((ctx.now-when).total_seconds()/60), summary="Private comparison is up to date")
    elif ctx.agent == "zz-news":
        ids = {str(fid) for fid in preview.get("ids", [])}
        ids.update(str(fid) for r in rows if r.get("first") and utc(r["first"]) > ctx.now for fid in r["ids"])
        covered = 0
        for fid in ids:
            doc = read(ctx.root / DIR / "news" / (fid + ".json")) if fid.isdecimal() else None
            covered += any(s.get("searched") for s in ((doc or {}).get("last") or {}).values())
        result.update(covered=covered, fixtures=len(ids), services=metrics.get("services", {}),
                      summary=f"News searches cover {covered} of {len(ids)} shared matches" if ids else "No shared matches due")
    return result
