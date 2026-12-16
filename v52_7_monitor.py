"""Read-only readiness and prospective same-cutoff controls. No policy promotion."""
from collections import Counter
from datetime import timedelta
from pathlib import Path
import hashlib
import numpy as np
import v52_score_shape as shape
import v52_double_calibration as double
import v52_5_strength_shape as strength
import v47_pro_five as V


def blockers(meta):
    """List all observed failures together. Missing tests never count as passes."""
    failures = []
    for scope, check in (("eligible", meta), ("all", meta.get("all_games_control"))):
        if not check:
            continue
        for key, limit in (("training_games", strength.MIN_GAMES), ("training_days", strength.MIN_DAYS),
                           ("fit_games", strength.MIN_FIT), ("validation_games", strength.MIN_VALIDATION),
                           ("validation_gain_vs_v52", strength.MIN_GAIN),
                           ("validation_gain_vs_unsegmented", strength.MIN_GAIN)):
            value = check.get(key)
            if value is not None and value < limit:
                failures.append(dict(scope=scope, check=key, actual=value, minimum=limit,
                                     shortfall=limit-value))
    return failures


def readiness(graded, finals, day, cutoff, files=None):
    reasons = Counter()
    rows, ratios, meta = double.assess(graded, finals, day, cutoff, reasons=reasons)
    if files is not None:
        reasons["unreadable_or_failed_integrity"] += max(0, files-len(graded))
    report = dict(meta, as_of=cutoff.isoformat(), target_sydney_day=day,
                  blockers=blockers(meta), snapshot_only=True,
                  rejected=dict(reasons), eligible_by_day=dict(Counter(r[0] for r in rows)),
                  minimum_games=strength.MIN_GAMES, minimum_days=strength.MIN_DAYS,
                  minimum_gain=strength.MIN_GAIN, minimum_fit=strength.MIN_FIT,
                  minimum_validation=strength.MIN_VALIDATION,
                  planned_fit=meta["fit_games"], planned_validation=meta["validation_games"],
                  qualified=ratios is not None, evaluated_on_lock=True)
    if ratios is not None:
        report["ratios_sha256"] = V.digest(report.pop("ratios"))
    return report


def monitor(root, graded, finals, cutoff, folder):
    today = cutoff.astimezone(V.SYDNEY).date()
    files = sum(1 for _ in (Path(root)/V.OUT_NAME/folder).glob("*/*.json"))
    settlement = Counter(item["leg_state"]["state"] for item in graded)
    return {"frozen_files":files, "graded_records":len(graded),
            "settlement": {k: settlement[k] for k in ("verified", "pending", "void")},
            "code_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "current":readiness(graded, finals, today.isoformat(), cutoff, files),
            "next_day_as_of_now":readiness(graded, finals, (today+timedelta(days=1)).isoformat(), cutoff, files)}


def comparison(ranked, cutoff, ratios=None):
    """Condition on the actual lock and its certified V52 slate, never later odds."""
    methods = ["matrix","market"] + (["strength"] if ratios is not None else [])
    grids, legs, pairs = {}, {}, []
    for _,a,b,_ in ranked:
        ids = []
        for m in (a,b):
            f = m["row"]["forecast"]
            fid = str(f["fixture_id"])
            ids.append(fid)
            if fid not in legs:
                legs[fid] = {k:f.get(k) for k in ("fixture_id","home_team_id","away_team_id","kickoff_utc")}
                legs[fid]["core_evidence"] = bool(m.get("core_evidence"))
                grids[fid] = {"matrix":shape.grid(m["matrix"]),"market":shape.grid(m["market"])}
                if ratios is not None:
                    grids[fid]["strength"] = strength.apply(m["matrix"],ratios)
                legs[fid]["hashes"] = {k:V.digest(q.tolist()) for k,q in grids[fid].items()}
        pairs.append(tuple(ids))
    result = dict(research_only=True, scope="official_cutoff_certified_slate",
                  cutoff=cutoff.isoformat(), fixtures=legs, eligible_pairs=len(pairs), policies={})
    for method in methods:
        best = None
        certified = 0
        for x,y in pairs:
            a,b = grids[x][method],grids[y][method]
            choice = strength.exact_five(a,b)
            if choice is None:
                continue
            certified += 1
            lines,prob = choice
            if best is None or prob > best["coverage"]:
                best = dict(ids=[x,y],coverage=prob,lines=[
                    dict(scores=[f"{h}-{i}",f"{j}-{k}"],first=float(a[h,i]),second=float(b[j,k]),
                         joint=float(a[h,i]*b[j,k])) for (h,i),(j,k) in lines])
        result["policies"][method] = dict(certified=certified,best=best)
    return result


def public_record(rec, row):
    """One settlement snapshot joined to the same immutable official record."""
    if not (rec.get("official") is True and rec.get("official_frozen") is True
            and rec.get("prospective") is True and rec.get("status") == "frozen"
            and rec.get("record_sha256") == row["record_sha256"]
            and rec.get("sydney_date") == row["day"]):
        return None
    legs = row["fixtures"]
    if len(legs)!=2 or len({str(f["fixture_id"]) for f in legs})!=2:
        return None
    lines = rec["five"]["lines"]
    if len(lines)!=5 or len({(x["score1"],x["score2"]) for x in lines})!=5:
        return None
    out = []
    for line in lines:
        if any(len(line[k])!=3 or line[k][1]!="-" or not line[k][::2].isdigit()
               for k in ("score1","score2")):
            return None
        a,b,p = (line[k] for k in ("first_probability","second_probability","joint_probability"))
        if not (0<a<=1 and 0<b<=1 and 0<p<=1 and abs(p-a*b)<1e-10):
            return None
        out.append([line["score1"],line["score2"],a,b,p])
    coverage = sum(x[4] for x in out)
    if not (0<coverage<=1 and abs(coverage-row["five"]["estimated_coverage"])<1e-10):
        return None
    routing = rec.get("v525_primary") or {}
    gate = rec["v52"].get("strength_shape_research") or {}
    used = routing.get("status")=="v525_primary"
    return dict(day=row["day"], digest=row["record_sha256"], lock=row["decision_cutoff_utc"],
                issued=rec["predicted_at_utc"], engine="V52.5" if used else "V52",
                requested="V52.5" if routing else "V52", fallback=None if used else routing.get("reason"),
                matches=gate.get("training_games"), days=gate.get("training_days"),
                fixtures=[[f["home_team"],f["away_team"]] for f in legs],
                pairs=rec.get("eligible_pairs"), lineups=rec.get("lineups_confirmed_legs"),
                status=row["status"], actual=row["actual_scores"], hit=row["five"]["hit"],
                leg_states=row.get("legs", []), qualification_at_lock=blockers(gate),
                lines=out, coverage=coverage)
