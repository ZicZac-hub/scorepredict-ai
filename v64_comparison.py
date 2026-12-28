"""Private, prospective V63 vs V64 comparisons. The only writer is the keyless V64 job."""
from datetime import timedelta
import json
from pathlib import Path

import unofficial_pair
import v57_big_five as daily
import v59_owner_pair as owner
import v64_config as config
import v64_news as news
import v64_worker as W
from zz_agent_tools import BIG_FIVE_DIR, DIR, UNOFFICIAL_DIR, utc

TRACKS = {"official": BIG_FIVE_DIR, "unofficial": UNOFFICIAL_DIR}
FIRST = "2026-12-28"
IDENTITY = ("fixture_id", "home_team_id", "away_team_id", "home_team", "away_team")


def _same_fixture(shadow_leg, primary_leg, track):
    """Compare instants, including equivalent Z and +00:00 encodings, without editing either lock."""
    f, ref = shadow_leg["fixture"], primary_leg["fixture"]
    if (ref.get("provider") != "API-Football" or utc(f["kickoff_utc"]) != utc(ref["kickoff_utc"])
            or any(str(f[k]) != str(ref[k]) for k in IDENTITY)):
        return False
    if f.get("provider") == ref["provider"]:
        return True
    # Earlier named-pair forecasts used the raw V47 fixture list, which omitted
    # the provider label. Require the exact same pre-match price evidence in
    # both sealed records. Never infer a provider from a name or a kickoff alone.
    digest = primary_leg.get("prices_sha256")
    return (track == "unofficial" and f.get("provider") is None
            and isinstance(digest, str) and len(digest) == 64
            and all(c in "0123456789abcdef" for c in digest)
            and (shadow_leg.get("prices") or {}).get("exact_sha256") == digest)


def _preview(root):
    return W.read(Path(root) / DIR / BIG_FIVE_DIR / "v63_preview.json") or {}


def near_decision(root, now):
    """Stay awake through short decision windows. Idle days are covered by the regular schedule."""
    root = Path(root)
    preview = _preview(root)
    for day in owner.days_ahead(now):
        path = root / DIR / BIG_FIVE_DIR / "decisions" / f"{day}.json"
        try:
            if path.exists():
                rec = W.v63_part(W.read(path))
                if (rec.get("prediction_engine") == "V63" and not _path(root, "official", day).exists()
                        and now < min(utc(x["fixture"]["kickoff_utc"]) for x in rec["legs"])):
                    return True
                continue
            if owner.pair(day):
                first = owner.first_kickoff(root, day)
                if first and owner.lock_opens(day, first) - timedelta(minutes=90) <= now < first:
                    return True
            elif preview.get("day") == day and any(timedelta() < utc(f["kickoff_utc"]) - now <= timedelta(minutes=90)
                                                   for f in preview.get("fixtures", [])):
                return True
        except W.BAD:
            continue
    return False


def _path(root, track, day):
    return config.folder(root) / "matched" / track / f"{day}.json"


def _fixtures(rec):
    """Use the primary lock only for identities, order and time. V64 reads its own evidence."""
    leagues = {str(x["fixture"]["fixture_id"]): x["fixture"].get("league_id") for x in rec.get("games", [])}
    out = []
    for leg in rec["legs"]:
        f = leg["fixture"]
        out.append({**f, "league_id": f.get("league_id") or leagues.get(str(f["fixture_id"]))})
    return out


def _pair(fixtures, at):
    return {"asked": at.isoformat(), "games": [
        {k: str(f[k]) for k in ("home_team_id", "away_team_id", "home_team", "away_team")} for f in fixtures]}


def _reference(rec):
    return {"from": "saved lock", "sha256": rec["record_sha256"], "lines": rec["lines"],
            "any_line": rec["coverage"], "grids": [x["grid"] for x in rec["legs"]]}


def _predict(root, day, fixtures, at, clock, settings, track, reference):
    if settings.get("fitted_at") and utc(settings["fitted_at"]) > at:
        raise ValueError("weights unavailable at cutoff")
    if (len(fixtures) != 2 or len({str(f["fixture_id"]) for f in fixtures}) != 2
            or any(not str(f["fixture_id"]).isdecimal() or f["provider"] != "API-Football"
                   or owner.sydney_day(f["kickoff_utc"]) != day for f in fixtures)):
        raise ValueError("invalid comparison fixtures")
    return W.forecast(root, day, _pair(fixtures, at), "paired_" + track, at, clock, settings,
                      listed=[(None, f, None) for f in fixtures], reference=reference)


def _preview_only(root, now, clock, settings):
    rec = _preview(root)
    if not (W.intact(rec) and rec.get("prediction_engine") == "V63" and rec.get("preview_only") is True
            and rec.get("state") == "preview only" and len(rec.get("lines", [])) == 5):
        return None
    day, at = rec["day"], utc(rec["as_of"])
    if day not in owner.days_ahead(now) or not at <= now < utc(rec["expires"]):
        return None
    if (Path(root) / DIR / BIG_FIVE_DIR / "decisions" / f"{day}.json").exists():
        return None
    fixtures = [{"provider": "API-Football", **f} for f in rec["fixtures"]]
    first = min(utc(f["kickoff_utc"]) for f in fixtures)
    if now >= first - config.LAST_LOCK:
        return None
    side = _predict(root, day, fixtures, at, clock, settings, "preview", {"from": "preview only"})
    if utc(side["made"]) >= min(first, utc(rec["expires"])):
        return None
    return {"day": day, "preview_only": True, "eligible_for_grading": False, "cutoff": rec["as_of"],
            "expires": rec["expires"], "made": side["made"], "source_sha256": rec["record_sha256"],
            "ids": [str(f["fixture_id"]) for f in fixtures], "state": side["status"], "why": side["why"],
            "v63": [[x["score1"], x["score2"]] for x in rec["lines"]], "v64": side.get("lines"),
            "v63_mass": rec["coverage"], "v64_mass": side.get("any_line")}


def _capture(root, day, track, ref, fixtures, now, clock, settings):
    path = _path(root, track, day)
    first, cutoff = min(utc(f["kickoff_utc"]) for f in fixtures), utc(ref["cutoff"])
    if path.exists() or not utc(ref["issued"]) <= now < first:
        return
    # Named unofficial pairs already have an independent same-cutoff forecast. Reuse it once.
    if track == "unofficial":
        src = W.pair_folder(root, day, owner.extra(day)) / f"{config.SAME_AS_V63}.json"
        side = W.read(src)
        if not side or side.get("status") != "forecast":
            return
        if not (W.valid(side, day, owner.extra(day)) and side["v63"] == _reference(ref)):
            raise ValueError("invalid unofficial comparison")
    else:
        side = _predict(root, day, fixtures, cutoff, clock, settings, track, _reference(ref))
    if side["status"] != "forecast" or utc(side["made"]) >= first:
        return
    try:
        trial = news.trial(root, ref, side, cutoff, W.lines_of)
    except W.BAD:
        trial = {"state": "unusable evidence"}
    made = clock()
    if made < first:
        W.once(path, W.seal({"track": track, "day": day, "research_only": True, "official": False,
                             "made": made.isoformat(), "forecast": side, "news_trial": trial}))


def _row(root, day, track, ref, now, clock, settings, finals):
    out = {"day": day, "track": track, "state": "invalid"}
    if not (ref and ref.get("status") != "skipped"):
        return {**out, "state": "skipped"} if ref and not _path(root, track, day).exists() else out
    valid = (ref.get("prediction_engine") == "V63" and daily.validate(root, ref, day, None, now, archive=True)
             if track == "official" else unofficial_pair.valid(ref, day))
    if not valid or utc(ref["issued"]) > now:
        return out
    fixtures = _fixtures(ref)
    first = min(utc(f["kickoff_utc"]) for f in fixtures)
    out.update(ids=[str(f["fixture_id"]) for f in fixtures], cutoff=ref["cutoff"], first=first.isoformat(),
               primary_sha256=ref["record_sha256"])
    _capture(root, day, track, ref, fixtures, now, clock, settings)
    path = _path(root, track, day)
    if not path.exists():
        return {**out, "state": "missed" if now >= first else "waiting"}
    saved = W.read(path)
    side = saved["forecast"]
    pair = _pair(fixtures, utc(ref["cutoff"])) if track == "official" else owner.extra(day)
    if not (W.intact(saved) and saved["track"] == track and saved["day"] == day and saved["official"] is False
            and saved["research_only"] is True and side["research_only"] is True and W.valid(side, day, pair)
            and side["window"] == ("paired_official" if track == "official" else config.SAME_AS_V63)
            and side["v63"] == _reference(ref) and side["cutoff"] == ref["cutoff"]
            and utc(ref["issued"]) <= utc(side["made"]) <= utc(saved["made"]) < first and utc(saved["made"]) <= clock()
            and len(ref["legs"]) == 2
            and all(_same_fixture(x, y, track) for x, y in zip(side["legs"], ref["legs"]))):
        return out
    # Use the later, complete study timestamp so a corrected earlier kickoff can invalidate the comparison.
    got = W.graded(root, {**side, "made": saved["made"]}, finals, now)
    trial = saved["news_trial"]
    out.update(state=got["state"], matched_sha256=saved["record_sha256"], made=saved["made"],
               same_lines=len(set(map(tuple, side["lines"])) & set(map(tuple, ref["lines"]))),
               news=trial["state"], v63_mass=ref["coverage"], v64_mass=side["any_line"])
    if got["state"] == "verified":
        out.update(scores=got["scores"], v63_hit=got["v63"]["hit"], v64_hit=got["hit"],
                   v63_loss=got["v63"]["log_loss"], v64_loss=got["log_loss"])
        if trial["state"] == "tested":
            out["news_hits"] = {key: got["scores"] in trial[key]["lines"] for key in ("v63", "v64")}
    return out


def summarize(rows):
    done = [r for r in rows if r["state"] == "verified"]
    n = len(done)
    result = {"verified": n, "pending": sum(r["state"] == "pending" for r in rows),
              "invalid": sum(r["state"] == "invalid" for r in rows), "news_tested": sum("news_hits" in r for r in done)}
    for model in ("v63", "v64"):
        result[model] = {"hits": sum(r[model + "_hit"] for r in done),
                         "expected_hits": round(sum(r[model + "_mass"] for r in done), 5),
                         "mean_joint_log_loss": round(sum(r[model + "_loss"] for r in done)/n, 5) if n else None,
                         "baseline_hits_on_news_sample": sum(r[model + "_hit"] for r in done if "news_hits" in r),
                         "news_hits": sum(r["news_hits"][model] for r in done if "news_hits" in r)}
    return result


def update(root, now, clock, settings, finals):
    rows = []
    for track, sub in TRACKS.items():
        folder = Path(root) / DIR / sub / "decisions"
        paths = {p.stem for p in folder.glob("????-??-??.json")} | {p.stem for p in _path(root, track, "").parent.glob("????-??-??.json")}
        for day in sorted(paths):
            if day < FIRST:
                continue
            try:
                rows.append(_row(root, day, track, W.v63_part(W.read(folder / f"{day}.json")), now, clock, settings, finals))
            except W.BAD as exc:
                rows.append({"day": day, "track": track, "state": "invalid", "problem": type(exc).__name__})
    try:
        preview = _preview_only(root, now, clock, settings)
    except W.BAD as exc:
        preview = {"state": "invalid", "problem": type(exc).__name__, "preview_only": True, "eligible_for_grading": False}
    totals = {track: summarize([r for r in rows if r["track"] == track]) for track in TRACKS}
    report = W.seal({"checked_at": now.isoformat(), "primary": "V63", "shadow": "V64", "research_only": True,
                     "promotion": "manual review only", "preview": preview, "rows": rows, "totals": totals})
    W.renew(config.folder(root) / "comparison.json", json.dumps(report, sort_keys=True, indent=1, allow_nan=False) + "\n")
    return {"verified": sum(t["verified"] for t in totals.values()), "invalid": sum(t["invalid"] for t in totals.values()),
            "preview": (preview or {}).get("state"), "promotion": False}
