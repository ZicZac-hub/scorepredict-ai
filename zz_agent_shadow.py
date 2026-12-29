"""Read-only checks of the two engines, performed after each worker's main task.

The external research panel may match fixture identities. Only aggregate results
go to the website. Neither model's lines are sent to any external service here.
"""
from datetime import timedelta
from zoneinfo import ZoneInfo

from zz_agent_tools import BIG_FIVE_DIR, DIR, OWN_TRACKS, TRACKS, UNOFFICIAL_DIR, read, utc


def v63_part(rec):
    """V63's sealed answer inside a V65 decision, or the record itself. This comparison stays V63 against V64."""
    return rec["v63_reference"] if isinstance(rec, dict) and isinstance(rec.get("v63_reference"), dict) else rec


def shared_targets(root, now):
    """Return only fixture identities. Do not give either model's scores to the external panel."""
    base = root / "v64"
    primary = root / DIR / BIG_FIVE_DIR
    try:
        if (read(base / "switch.json") or {}).get("mode") != "shadow":
            return []
        from v53_slate import intact
        report, status = read(base / "comparison.json"), read(base / "status.json")
        current = read(primary / "v63_preview.json")
        if not (intact(report) and intact(current)):
            return []
        preview = report["preview"]
        zone = ZoneInfo("Australia/Sydney")
        day = now.astimezone(zone).date()
        if not (report["primary"] == status["official_engine"] == current["prediction_engine"] == "V63"
                and report["shadow"] == "V64" and status["mode"] == "shadow" and not status.get("problem")
                and report["research_only"] is True and report["promotion"] == "manual review only"
                and status["checked_at"] == report["checked_at"]
                and now - timedelta(hours=2) <= utc(report["checked_at"]) <= now
                and preview["state"] == "forecast" and preview["preview_only"] is True
                and current["preview_only"] is True and current["state"] == "preview only"
                and preview["day"] == current["day"]
                and current["day"] in (day.isoformat(), (day + timedelta(days=1)).isoformat())
                and utc(preview["cutoff"]) <= utc(preview["made"]) <= now < utc(preview["expires"])
                and utc(preview["cutoff"]) <= utc(current["as_of"]) <= now < utc(current["expires"])
                and not (primary / "decisions" / (current["day"] + ".json")).exists()):
            return []
        # The primary can refresh several times between shadow runs. Match the same two
        # identities in order, even when the most recent price update has a new digest.
        keys = ("fixture_id", "home_team_id", "away_team_id", "kickoff_utc")
        targets = [{k: str(f[k]) for k in keys} for f in current["fixtures"]]
        ids = [f["fixture_id"] for f in targets]
        if (len(ids) == len(set(ids)) == 2 and ids == preview["ids"]
                and all(f[k].isdecimal() for f in targets for k in keys[:-1])
                and all(now < utc(f["kickoff_utc"]) and
                        utc(f["kickoff_utc"]).astimezone(zone).date().isoformat() == current["day"]
                        for f in targets)):
            return targets
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
        pass
    return []


GAP = timedelta(minutes=15)


def official_targets(root, now):
    """The first of ``open_pairs``: the official pair while it is open."""
    return next(iter(open_pairs(root, now)), ([], None))


def open_pairs(root, now):
    """[(two fixtures, what they belong to)]: V65's open previews and fresh locks, the official one first, then the owner's own pairs.

    Identities only: no engine's scores go to an outside service. The panel takes the first pair it has not asked about
    yet, so every pair gets its turn and no question is asked twice.
    A preview whose prices ran out minutes ago still names the pair until zz-pairs has made the next one."""
    from v53_slate import intact
    folder, found = root / DIR / BIG_FIVE_DIR, []
    keys = ("fixture_id", "home_team_id", "away_team_id", "kickoff_utc")
    view = read(folder / "v65_preview.json")
    try:
        if intact(view) and view["prediction_engine"] == "V65" and view["preview_only"] is True and now < utc(view["expires"]) + GAP and not (
                folder / "decisions" / (view["day"] + ".json")).exists():
            found.append((view["fixtures"], {"engine": "V65", "kind": "official preview", "day": view["day"], "as_of": view["as_of"], "sha256": view["record_sha256"]}))
    except (KeyError, TypeError, ValueError, AttributeError):
        pass
    for track, sub in OWN_TRACKS.items():
        view = read(root / DIR / sub / "preview.json")
        try:
            if intact(view) and view["prediction_engine"] == "V65" and view["preview_only"] is True and now < utc(view["expires"]) + GAP and not (
                    root / DIR / sub / "decisions" / (view["day"] + ".json")).exists():
                found.append((view["fixtures"], {"engine": "V65", "kind": track + " preview", "day": view["day"], "as_of": view["as_of"], "sha256": view["record_sha256"]}))
        except (KeyError, TypeError, ValueError, AttributeError):
            pass
    for track, sub in TRACKS.items():
        for path in sorted((root / DIR / sub / "decisions").glob("????-??-??.json"))[-2:]:
            rec = read(path)
            try:
                if rec["prediction_engine"] == "V65" and intact(rec) and now < min(utc(x["fixture"]["kickoff_utc"]) for x in rec["legs"]):
                    found.append(([x["fixture"] for x in rec["legs"]], {"engine": "V65", "kind": track + " lock", "day": rec["day"], "as_of": rec["cutoff"], "sha256": rec["record_sha256"]}))
            except (KeyError, TypeError, ValueError):
                continue
    out = []
    for fixtures, about in found:
        targets = [{k: str(f[k]) for k in keys} for f in fixtures if all(f.get(k) is not None for k in keys)]
        if len({t["fixture_id"] for t in targets}) == 2 and all(t[k].isdecimal() for t in targets for k in keys[:-1]):
            out.append((targets, about))
    return out


def panel_overlap(root, ids):
    """Latest research run only. Selection does not establish that a vote was saved."""
    report = read(root / "llm_research" / "status.json") or {}
    if not isinstance(report, dict):
        return None
    outcomes = report.get("last_attempt_fixture_outcomes") or {}
    selected = list(outcomes) if isinstance(outcomes, dict) and outcomes else report.get("selected_fixture_ids")
    if not isinstance(selected, list):
        return None
    return len(set(ids).intersection(str(fid) for fid in selected))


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
            ref = v63_part(read(ctx.root / DIR / folder / "decisions" / (day + ".json")))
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
        overlap = panel_overlap(ctx.root, ids) if ids else None
        if overlap is not None:
            result["panel_matches"] = overlap
            result["summary"] += f". Latest AI panel selected {overlap} of {len(ids)}"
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
            rec = v63_part(read(ctx.root / DIR / BIG_FIVE_DIR / "decisions" / (row["day"] + ".json")))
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
