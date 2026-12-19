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
import v54_goals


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


def pending_evidence(graded, day, eligible):
    """Bound extra samples from unresolved locks only. Never supply a training row."""
    counts = Counter()
    candidates, seen_finals = Counter(), set()
    for entry in graded:
        state = entry.get("leg_state") or {}
        try:
            rec = entry["record"]
            leg = rec["fixture"]
            fid = str(leg["fixture_id"])
            if state.get("state") == "verified":
                seen_finals.add(fid)
                continue
            if state.get("state") != "pending":
                continue
            if rec["sydney_date"] >= day:
                counts["same_or_future_day"] += 1
                continue
            if (not fid.isdigit() or rec.get("status") != "frozen" or rec.get("prospective") is not True
                    or not V.utc(rec["predicted_at_utc"]) < V.utc(leg["kickoff_utc"])
                    or (day >= double.FROM_DAY and double.exclusion(rec))):
                counts["ineligible"] += 1
                continue
            shape.grid(rec["v52_grid"])
            candidates[fid] += 1
        except (KeyError, ValueError, TypeError, AttributeError, OverflowError):
            if state.get("state") == "pending":
                counts["ineligible"] += 1
    possible = sum(n == 1 and fid not in seen_finals for fid, n in candidates.items())
    counts["duplicate_or_conflicting"] = sum(candidates.values()) - possible
    return {"possible_prior_games": possible, "same_or_future_day": counts["same_or_future_day"],
            "invalid_or_ineligible": counts["ineligible"], "duplicates": counts["duplicate_or_conflicting"],
            "shortfall_if_all_verify": max(0, strength.MIN_GAMES - eligible - possible)}


def readiness(graded, finals, day, cutoff, files=None):
    reasons = Counter()
    rows, ratios, meta = double.assess(graded, finals, day, cutoff, reasons=reasons)
    if files is not None:
        reasons["unreadable_or_failed_integrity"] += max(0, files-len(graded))
    report = dict(meta, as_of=cutoff.isoformat(), target_sydney_day=day,
                  blockers=blockers(meta), snapshot_only=True,
                  pending_evidence=pending_evidence(graded, day, len(rows)),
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
                issued=rec["predicted_at_utc"], engine=v54_goals.engine_name(rec.get("fixtures") or (), used),
                requested="V52.5" if routing else "V52", fallback=None if used else routing.get("reason"),
                matches=gate.get("training_games"), days=gate.get("training_days"),
                fixtures=[[f["home_team"],f["away_team"]] for f in legs],
                pairs=rec.get("eligible_pairs"), lineups=rec.get("lineups_confirmed_legs"),
                status=row["status"], actual=row["actual_scores"], hit=row["five"]["hit"],
                leg_states=row.get("legs", []), qualification_at_lock=blockers(gate),
                lines=out, coverage=coverage)


def _grade_selection(root, comparison, policy, row, issued, finals, cutoff):
    """Settle the saved pair in its own order. Never rank it again after kickoff."""
    import v51_settle as settle
    best = policy["best"]
    ids = best["ids"]
    if (not 0 < policy["certified"] <= comparison["eligible_pairs"]
            or len(ids) != 2 or len(set(ids)) != 2 or not all(i.isdigit() for i in ids)):
        raise ValueError("invalid pair")
    legs = [comparison["fixtures"][fid] for fid in ids]
    for fid, leg in zip(ids, legs):
        kickoff = V.utc(leg["kickoff_utc"])
        if (str(leg["fixture_id"]) != fid or leg.get("core_evidence") is not True
                or not all(str(leg[k]).isdigit() for k in ("home_team_id", "away_team_id"))
                or kickoff <= issued or V.sydney_day(kickoff) != row["day"]):
            raise ValueError("invalid fixture")
    pairs, coverage = set(), 0.
    for line in best["lines"]:
        scores = tuple(line["scores"])
        a, b, p = line["first"], line["second"], line["joint"]
        if (len(scores) != 2 or any(len(s) != 3 or s[1] != "-" or not s[::2].isdigit() for s in scores)
                or not (0 < a <= 1 and 0 < b <= 1 and 0 < p <= 1 and abs(a*b-p) < 1e-10)):
            raise ValueError("invalid joint score")
        pairs.add(scores)
        coverage += p
    if (len(best["lines"]) != 5 or len(pairs) != 5
            or not (0 < coverage <= 1 and abs(coverage-best["coverage"]) < 1e-10)):
        raise ValueError("invalid five")
    states = [settle.leg_state(root, leg, issued, finals, cutoff) for leg in legs]
    status = settle.pair_state(states)
    actual = [s["score"] for s in states]
    return dict(day=row["day"], ids=ids, status=status, actual=actual, coverage=coverage,
                same_pair=set(ids) == {str(f["fixture_id"]) for f in row["fixtures"]},
                hit=tuple(actual) in pairs if status == "verified" else None,
                official_status=row["status"], official_hit=row["five"]["hit"])


def selection_results(root, records, finals, cutoff):
    """One matched day per method. Ignore days before comparable picks were frozen."""
    import v51_settle as settle
    errors = (ValueError, KeyError, TypeError, AttributeError, OverflowError, IndexError)
    results, seen, invalid = {}, set(), 0
    for row, rec in records:
        try:
            comparison = rec["v52"].get("v527_comparison")
            if comparison is None or row["day"] in seen:
                continue
            settle._intact(rec, row["day"])
            issued = V.utc(rec["predicted_at_utc"])
            if (not public_record(rec, row) or comparison.get("research_only") is not True
                    or comparison.get("scope") != "official_cutoff_certified_slate"
                    or not V.utc(comparison["cutoff"]) == V.utc(row["decision_cutoff_utc"]) <= issued <= cutoff
                    or comparison["eligible_pairs"] != rec["eligible_pairs"]
                    or not isinstance(comparison["policies"], dict)):
                raise ValueError("invalid comparison")
            seen.add(row["day"])
        except errors:
            invalid += 1
            continue
        for method, policy in comparison["policies"].items():
            if method not in ("matrix", "market", "strength"):
                continue
            stats = results.setdefault(method, dict(matched_days=0, different_pair_days=0,
                official_hits=0, alternate_hits=0, official_only_hits=0, alternate_only_hits=0,
                pending=0, void=0, invalid=0, no_pick=0, days=[]))
            try:
                if policy["best"] is None and policy["certified"] == 0:
                    stats["no_pick"] += 1
                    continue
                grade = _grade_selection(root, comparison, policy, row, issued, finals, cutoff)
            except errors:
                stats["invalid"] += 1
                continue
            stats["days"].append(grade)
            if "void" in (grade["status"], row["status"]):
                stats["void"] += 1
            elif grade["status"] != "verified" or row["status"] != "verified":
                stats["pending"] += 1
            else:
                a, b = grade["official_hit"], grade["hit"]
                stats["matched_days"] += 1
                stats["different_pair_days"] += not grade["same_pair"]
                stats["official_hits"] += a
                stats["alternate_hits"] += b
                stats["official_only_hits"] += a and not b
                stats["alternate_only_hits"] += b and not a
    return dict(research_only=True, promotion_allowed=False, invalid_records=invalid, policies=results)
