"""Autonomous experiments using only frozen data. No production writer imports this module."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import math

from zz_agent_tools import read, utc

# Convex pool of three forecasts made at the same time. The first is the live baseline.
GRIDS = ("v52_grid", "v51_grid", "market_grid")
WEIGHTS = [(i / 4, j / 4, (4-i-j) / 4) for i in range(4, -1, -1) for j in range(4-i, -1, -1)]


def sample(root, now, day, *, with_records=False):
    """One observed-score likelihood per source. Require first-hand timestamps at every split."""
    import v47_pro_five as V
    import v51_settle
    import v52_score_shape as shape

    finals = V._results(root)
    def graded():
        for path in sorted((root / V.OUT_NAME / "v52_game_sets").glob("*/*.json")):
            r = read(path)
            try:
                if path.parent.name != r["sydney_date"] or path.parent.name >= day:
                    continue
                if V.digest({k: v for k, v in r.items() if k != "record_sha256"}) != r["record_sha256"]:
                    continue
                if utc(r["cutoff_utc"]) > utc(r["predicted_at_utc"]):
                    continue
                state = v51_settle.leg_state(root, r["fixture"], r["predicted_at_utc"], finals, now)
                yield {"record": r, "leg_state": state, "final": state["score"]}
            except (KeyError, ValueError, TypeError, AttributeError):
                continue

    verified = shape.training_rows(graded(), finals, day, now, utc, with_source=True)
    if with_records:
        return verified
    rows = []
    for (date, q, score), rec, receipt in verified:
        try:
            p = [float(q[score])] + [float(shape.grid(rec[key])[score]) for key in GRIDS[1:]]
            rows.append((date, utc(rec["cutoff_utc"]), receipt, p, rec["record_sha256"]))
        except (KeyError, TypeError, ValueError):
            continue
    return rows


def estimate(rows):
    """Test on complete later days. A late result or correction never trains an earlier fold."""
    import numpy as np
    from zz_agent_tasks import digest

    days = sorted({r[0] for r in rows})
    result = {"games": len(rows), "days": len(days), "research_only": True, "live_change": False,
              "status": "collecting", "validation_games": 0, "validation_days": 0, "gain": None}
    if len(days) < 5 or len(rows) < 200:
        return result
    likelihoods = np.asarray([r[3] for r in rows], dtype=float) @ np.array(WEIGHTS).T
    losses = -np.log(np.maximum(likelihoods, 1e-12))
    gains, folds = [], []
    for day in days:
        cutoff = min(r[1] for r in rows if r[0] == day)
        train = [i for i, r in enumerate(rows) if r[0] < day and r[2] < cutoff]
        if len(train) < 100:
            continue
        held = [i for i, r in enumerate(rows) if r[0] == day]
        best = int(losses[train].mean(axis=0).argmin())
        delta = losses[held, 0] - losses[held, best]
        gains.extend(delta.tolist())
        folds.append({"day": day, "cutoff": cutoff.isoformat(), "train": len(train), "test": len(held),
                      "weights": WEIGHTS[best], "gain": round(float(delta.mean()), 6)})
    result.update(validation_games=len(gains), validation_days=len(folds), folds=folds[-14:])
    if len(gains) < 50 or len(folds) < 2:
        return result
    gain = round(sum(gains) / len(gains), 6)
    best = int(losses.mean(axis=0).argmin())
    result.update(status="trial_ready" if gain >= .001 and best else "keep_baseline", gain=gain,
                  weights=WEIGHTS[best], through=days[-1], last_receipt=max(r[2] for r in rows).isoformat(),
                  sample_id=digest([(r[4], r[2].isoformat(), r[3]) for r in rows]))
    return result


def fit_scores(ctx):
    from zz_agent_tasks import sydney_day
    report = estimate(sample(ctx.root, ctx.now, sydney_day(ctx.now)))
    report["as_of"] = ctx.now.isoformat()
    if report["status"] == "trial_ready" and not (
            (ctx.result("zz-audit", "replicate").get("metrics") or {}).get("sample_id") == report["sample_id"] and
            (ctx.result("zz-audit", "replicate").get("metrics") or {}).get("eligible")):
        ctx.ask("zz-audit", "replicate", "check score fit " + report["sample_id"][:12],
                {"report": report})
    message = {"trial_ready": "Requested an independent check", "collecting": "Waiting for more earlier results",
               "keep_baseline": "No clear gain, keeping the current model"}[report["status"]]
    return {"summary": f"{report['games']} eligible games, tested on {report['validation_games']} later games. {message}",
            "metrics": report}


def replicate(ctx):
    """Independently recompute day splits and losses without using the generating optimiser."""
    from zz_agent_tasks import digest, sydney_day
    from zz_agent_tools import Permanent
    proposal = ctx.payload.get("report", {})
    if ctx.task["from"] != "zz-scores" or proposal.get("status") != "trial_ready":
        raise Permanent("only a score research trial may request replication")
    cutoff = utc(proposal["as_of"])
    if cutoff > ctx.now:
        raise Permanent("future training cutoff")
    rows = sample(ctx.root, cutoff, sydney_day(cutoff))
    days = sorted(set(r[0] for r in rows))
    def cost(row, weights):
        return -math.log(max(1e-12, sum(w*p for w, p in zip(weights, row[3]))))
    def choose(train):
        return min(WEIGHTS, key=lambda w: math.fsum(cost(r, w) for r in train))
    deltas, tests = [], 0
    for day in days:
        held = [r for r in rows if r[0] == day]
        start = min(r[1] for r in held)
        train = [r for r in rows if r[0] < day and r[2] < start]
        if len(train) >= 100:
            w = choose(train)
            deltas.extend(cost(r, WEIGHTS[0]) - cost(r, w) for r in held)
            tests += 1
    sample_id = digest([(r[4], r[2].isoformat(), r[3]) for r in rows])
    gain = round(math.fsum(deltas)/len(deltas), 6) if deltas else None
    valid = (len(rows) >= 200 and len(days) >= 5 and len(deltas) >= 50 and tests >= 2 and
             sample_id == proposal.get("sample_id") and gain == proposal.get("gain") and gain >= .001
             and list(choose(rows)) == list(proposal.get("weights", [])) and choose(rows) != WEIGHTS[0])
    if not valid:
        ctx.issue("fit_mismatch", "score fit", "Independent score test did not reproduce the proposed gain", "zz-scores", "fail")
    return {"summary": "Score fit reproduced for a research trial" if valid else "Score fit failed independent review",
            "metrics": {"eligible": valid, "sample_id": sample_id, "gain": gain, "weights": proposal.get("weights"),
                        "live_change": False, "through": days[-1] if days else None, "as_of": cutoff.isoformat()}}


def five_lines(legs, weights):
    import v52_score_shape as shape
    grids = [sum(w*shape.grid(leg[key]) for w, key in zip(weights, GRIDS)) for leg in legs]
    lines = shape.five_lines(*grids)
    a, b = grids
    if max(a[~shape.EXACT].max()*b.max(), b[~shape.EXACT].max()*a.max()) >= a[lines[-1][0]]*b[lines[-1][1]]:
        return []
    return [[f"{i}-{j}", f"{k}-{l}"] for (i, j), (k, l) in lines]


def issue_trial(ctx):
    """At most one dated, write-once five-line trial per official pair, strictly before both kickoffs."""
    import v47_pro_five as V
    from zz_agent_tasks import pick_faults
    fit = ctx.result("zz-scores", "fit").get("metrics") or {}
    review = ctx.result("zz-audit", "replicate")
    check = review.get("metrics") or {}
    if not (fit.get("status") == "trial_ready" and check.get("eligible") is True and
            fit["sample_id"] == check["sample_id"] and fit["weights"] == check["weights"]
            and tuple(fit["weights"]) in WEIGHTS and fit["through"] == check["through"]):
        return "awaiting tested fit"
    for source in sorted((ctx.base / "v52_sets").glob("*.json"), reverse=True):
        day = source.stem
        path = ctx.o.base / "trials" / source.name
        if day <= fit["through"] or path.exists():
            continue
        rec = read(source)
        if (not rec or rec.get("prospective") is not True or rec.get("status") != "frozen"
                or rec.get("sydney_date") != day or pick_faults(rec, day)
                or V.digest({k: v for k, v in rec.items() if k != "record_sha256"}) != rec["record_sha256"]):
            continue
        legs = rec["fixtures"]
        cutoff = utc(rec["decision_cutoff_utc"])
        first = min(utc(leg["kickoff_utc"]) for leg in legs)
        if not (max(utc(fit["last_receipt"]), utc(check["as_of"]), utc(review["at"])) < cutoff
                <= utc(rec["predicted_at_utc"]) <= ctx.now < first):
            continue
        lines = five_lines(legs, check["weights"])
        written = ctx.now if ctx.o.fixed else datetime.now(timezone.utc)
        if len(lines) != 5 or written >= first:
            continue
        body = {"day": day, "official_record": rec["record_sha256"], "sample_id": check["sample_id"],
                "fit_through": fit["through"], "fit_as_of": check["as_of"], "verified_at": review["at"],
                "weights": check["weights"], "lines": lines, "written_at": written.isoformat(),
                "research_only": True, "author": "zz-pairs"}
        if V._once(path, {**body, "record_sha256": V.digest(body)}):
            return "locked research trial " + day
    return "waiting for an eligible new pair"


def inspect_trials(ctx):
    import v47_pro_five as V
    import v51_settle as S
    from zz_agent_tasks import pick_faults
    finals = V._results(ctx.root)
    out = Counter(verified=0, wins=0, official_wins=0, pending=0, void=0, invalid=0)
    for path in sorted((ctx.o.base / "trials").glob("*.json")):
        try:
            r, rec = read(path), read(ctx.base / "v52_sets" / path.name)
            legs, written = rec["fixtures"], utc(r["written_at"])
            if not (r["day"] == path.stem and r["author"] == "zz-pairs" and r["research_only"] is True
                    and r["fit_through"] < r["day"] and tuple(r["weights"]) in WEIGHTS
                    and all(V.digest({k: v for k, v in x.items() if k != "record_sha256"}) == x["record_sha256"]
                            for x in (r, rec)) and rec["record_sha256"] == r["official_record"]
                    and not pick_faults(rec, path.stem) and rec["status"] == "frozen" and rec["prospective"] is True
                    and utc(r["fit_as_of"]) <= utc(r["verified_at"]) < utc(rec["decision_cutoff_utc"])
                    <= utc(rec["predicted_at_utc"]) <= written <= ctx.now
                    and written < min(utc(leg["kickoff_utc"]) for leg in legs)
                    and len(r["lines"]) == 5 and r["lines"] == five_lines(legs, r["weights"])):
                raise ValueError("invalid trial")
            states = [S.leg_state(ctx.root, leg, written, finals, ctx.now) for leg in legs]
            status = S.pair_state(states)
            out[status] += 1
            if status == "verified":
                actual = [s["score"] for s in states]
                out["wins"] += actual in r["lines"]
                out["official_wins"] += actual in [[x["score1"], x["score2"]] for x in rec["five"]["lines"]]
        except (TypeError, ValueError, KeyError, AttributeError):
            out["invalid"] += 1
            ctx.issue("trial", path.stem, f"Trial of {path.stem} quarantined", "zz-pairs", "fail")
    return {"summary": f"Research trials won {out['wins']} of {out['verified']}, official picks won {out['official_wins']} on those days",
            "metrics": {**out, "live_change": False}}


def pair_study(ctx):
    import exact_five_history as history
    import v47_pro_five as V
    import v51_settle as S
    import v52_live
    import v53_slate

    finals = V._results(ctx.root)
    rows, invalid = S.grade_pair_dir(ctx.root, "v52_sets", ctx.now, finals)
    good, reasons, recent = [], Counter(), []
    for row in rows:
        if row["status"] != "verified":
            continue
        lines = [line.split(" & ") for line in row["five"]["lines"]]
        if len(lines) != 5 or len({tuple(x) for x in lines}) != 5:
            invalid += 1
            continue
        actual = row["actual_scores"]
        good.append(row)
        why = None if actual in lines else history.miss_reason(lines, actual)
        if why:
            reasons[why] += 1
        recent.append({"day": row["day"], "scores": actual, "reason": why, "hit": why is None})
    shadows = v53_slate.grade(ctx.root, finals, ctx.now, rows)
    counts = {k: {name: row[name] for name in ("hits", "settled", "expected", "paired_days", "official_hits_same_days",
                                               "same_pair_days", "void", "pending")} for k, row in shadows["pair_arms"].items()}
    won = len(good) - sum(reasons.values())
    if invalid or shadows["invalid_records"]:
        ctx.issue("invalid_pairs", "history", "Some pairs failed integrity checks", "zz-audit", "fail")
    msg = f"{won} of {len(good)} V52 pairs won (includes challenger days)"
    if reasons:
        msg += ". Most common miss: " + history.MISS_LABELS[reasons.most_common(1)[0][0]]
    return {"summary": msg, "metrics": {"official": {"wins": won, "verified": len(good)},
            "recent": recent[-7:], "reasons": dict(reasons), "other_pairs": counts,
            "same_pair": v52_live.arms_record(ctx.root, ctx.now, finals), "invalid": invalid,
            "live_change": False}}
