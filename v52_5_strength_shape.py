"""V52.5 research: calibrate winner-relative score shapes by pre-match strength.

Uses only previously authenticated V52 frozen grids and final scores supplied
by v52_score_shape.training_rows. No new API calls, no official pick changes.
"""
import numpy as np
import v52_score_shape as S

NAME = "I_v525_strength_margin_v1"
MIN_GAMES = 200
MIN_DAYS = 5
MIN_FIT = 100
MIN_VALIDATION = 50
MIN_BAND = 40
PRIOR = 40.0
MIN_GAIN = .001
H, A = S.H, S.A
EXACT = S.EXACT
# Exact groups partition each winner-relative outcome. Draws retain separate
# 0-0, 1-1 and 2+ groups. Multi-goal wins distinguish clean sheets.
GROUPS = (
    EXACT & (H == A) & (H == 0),
    EXACT & (H == A) & (H == 1),
    EXACT & (H == A) & (H >= 2),
    EXACT & (abs(H-A) == 1) & (np.minimum(H,A) == 0),
    EXACT & (abs(H-A) == 1) & (np.minimum(H,A) > 0),
    EXACT & (abs(H-A) == 2) & (np.minimum(H,A) == 0),
    EXACT & (abs(H-A) == 2) & (np.minimum(H,A) > 0),
    EXACT & (abs(H-A) == 3) & (np.minimum(H,A) == 0),
    EXACT & (abs(H-A) == 3) & (np.minimum(H,A) > 0),
    EXACT & (abs(H-A) >= 4) & (np.minimum(H,A) == 0),
    EXACT & (abs(H-A) >= 4) & (np.minimum(H,A) > 0),
)
NAMES = ("draw_0", "draw_1", "draw_2plus", "margin1_clean", "margin1_btts",
         "margin2_clean", "margin2_btts", "margin3_clean", "margin3_btts",
         "margin4plus_clean", "margin4plus_btts")
# Bands use exact-cell outcome probability relative to all exact-cell mass.
# Overflow mass is not assigned an invented win/draw/loss orientation.
def band(q, outcome):
    mass = float(q[EXACT].sum())
    p = float(q[outcome & EXACT].sum()) / mass if mass else 0.
    return 0 if p < .35 else 1 if p < .60 else 2

def fit(rows):
    seen = np.zeros((3, 3), dtype=int)
    obs = np.zeros((3, 3, len(GROUPS)))
    exp = np.zeros_like(obs)
    for _, raw, (h,a) in rows:
        if not (0 <= h < 10 and 0 <= a < 10):
            continue
        q = S.grid(raw)
        idx = 1 if h == a else 0
        # Pool home and away winners in the same strength band.
        outcome = S.OUTCOMES[0 if h > a else 1 if h == a else 2]
        mask = outcome & EXACT
        mass = float(q[mask].sum())
        if mass <= 0:
            continue
        b = band(q, outcome)
        seen[idx,b] += 1
        for k,g in enumerate(GROUPS):
            obs[idx,b,k] += bool(g[h,a])
            exp[idx,b,k] += float(q[mask & g].sum()) / mass
    ratio = np.ones_like(obs)
    for i in (0,1):
        pooled = np.clip((obs[i].sum(axis=0)+PRIOR)/(exp[i].sum(axis=0)+PRIOR), .75, 1.35)
        for b in range(3):
            if seen[i,b] >= MIN_BAND:
                ratio[i,b] = np.clip((obs[i,b]+PRIOR*pooled)/(exp[i,b]+PRIOR), .75, 1.35)
            else:
                ratio[i,b] = pooled
    return ratio, seen

def apply(raw, ratios):
    q = S.grid(raw)
    ratios = np.asarray(ratios, dtype=float)
    if ratios.shape != (3,3,len(GROUPS)) or not np.isfinite(ratios).all() or (ratios <= 0).any():
        raise ValueError("invalid_ratios")
    out = q.copy()
    for i,outcome in enumerate(S.OUTCOMES):
        mask = outcome & EXACT
        r = ratios[1 if i == 1 else 0, band(q,outcome)]
        for g,x in zip(GROUPS,r):
            out[mask & g] *= x
        old,new = float(q[mask].sum()),float(out[mask].sum())
        if new:
            out[mask] *= old/new
    return out

def split_history(rows, *, available=None):
    """Chronological holdout. A previous match day alone is not a receipt."""
    days = sorted({r[0] for r in rows})
    if len(days) < 2:
        return [], [], {}
    split = days[int(len(days)*.7)]
    train = [r for r in rows if r[0] < split]
    valid = [r for r in rows if r[0] >= split]
    details = {"validation_from": split}
    if available is not None:
        import v51_full_evidence as F
        # Earliest possible decision for the first Sydney validation day,
        # independent of which games later settle or have complete data.
        start, _ = F.day_window(split, F.lock_minutes())
        before = len(train)
        train = [r for r, receipt in zip(rows, available, strict=True)
                 if r[0] < split and receipt < start]
        details.update(fit_before_utc=start.isoformat(), late_fit_results=before-len(train))
    return train, valid, details


def calibrate(rows, *, available=None):
    if available is None:
        rows = [r for r in rows if all(0 <= x < 10 for x in r[2])]
    elif len(rows) != len(available) or any(not all(0 <= x < 10 for x in r[2]) for r in rows):
        raise ValueError("invalid_receipted_rows")
    days = sorted({r[0] for r in rows})
    meta = {"research_only": True, "status": "insufficient_history",
            "training_games": len(rows), "training_days": len(days)}
    train, valid, details = split_history(rows, available=available)
    meta.update(fit_games=len(train), validation_games=len(valid), **details)
    if (len(rows) < MIN_GAMES or len(days) < MIN_DAYS or
            len(train) < MIN_FIT or len(valid) < MIN_VALIDATION):
        return None,meta
    ratios,_ = fit(train)
    # Also compare with the existing unsegmented H challenger.
    old = S.fit(train)
    base, current, new = [],[],[]
    for _,q,(h,a) in valid:
        for dst,p in ((base,S.grid(q)),(current,S.apply(q,old)),(new,apply(q,ratios))):
            dst.append(-np.log(max(float(p[h,a]),1e-12)))
    gain = float(np.mean(np.asarray(base)-new))
    incremental = float(np.mean(np.asarray(current)-new))
    meta.update(validation_gain_vs_v52=gain, validation_gain_vs_unsegmented=incremental)
    if min(gain,incremental)<MIN_GAIN:
        meta["status"]="chronological_gate_failed"
        return None,meta
    ratios,counts = fit(rows)
    meta.update(status="shadow_eligible", band_counts=counts.tolist(), ratios=ratios.tolist())
    return ratios,meta

def exact_five(qa,qb):
    qa,qb = S.grid(qa), S.grid(qb)
    try:
        lines = S.five_lines(qa,qb)
    except ValueError:                 # fewer than five possible exact outcomes
        return None
    probabilities = [float(qa[a]*qb[b]) for a,b in lines]
    # Any exact outcome hidden in an overflow cell cannot exceed its folded mass.
    bound = max(float(qa[~EXACT].max()*qb.max()),float(qb[~EXACT].max()*qa.max()))
    if bound > 0 and bound >= probabilities[-1]:
        return None
    return lines, sum(probabilities)


def bias_diagnostics(rows):
    """Unconditional observed vs expected score-family frequencies, by pre-match
    favourite strength. Descriptive only; no ratios are fitted from this report.
    Exclude ambiguous folded finals rather than labeling them literal scores.
    """
    events = {
        "draw_1_1": EXACT & (H == 1) & (A == 1),
        "win_1_0": EXACT & (np.maximum(H,A) == 1) & (np.minimum(H,A) == 0),
        "win_2_0": EXACT & (np.maximum(H,A) == 2) & (np.minimum(H,A) == 0),
        "win_3plus_clean": EXACT & (np.maximum(H,A) >= 3) & (np.minimum(H,A) == 0),
        "win_margin_2plus": EXACT & (abs(H-A) >= 2),
        "draw_0_0": EXACT & (H == 0) & (A == 0),
    }
    report = {name: {"games": 0, "events": {
        k: {"expected": 0., "observed": 0} for k in events}}
        for name in ("all", "below_45", "45_to_60", "60_plus")}
    for _, raw, (h,a) in rows:
        if not (0 <= h < 10 and 0 <= a < 10):
            continue
        q = S.grid(raw)
        # Conditional on exact-cell space because overflow finals were excluded.
        mass = float(q[EXACT].sum())
        if not mass:
            continue
        p = max(float(q[m & EXACT].sum()) for m in (S.OUTCOMES[0], S.OUTCOMES[2])) / mass
        label = "below_45" if p < .45 else "45_to_60" if p < .60 else "60_plus"
        for key in ("all", label):
            bucket = report[key]
            bucket["games"] += 1
            for name, mask in events.items():
                item = bucket["events"][name]
                item["expected"] += float(q[mask].sum()) / mass
                item["observed"] += int(mask[h,a])
    for bucket in report.values():
        n = bucket["games"]
        for item in bucket["events"].values():
            item["expected"] = round(item["expected"], 6)
            item["observed_minus_expected_rate"] = (
                round((item["observed"] - item["expected"]) / n, 6) if n else None)
    return report


def rank_calibrated_pairs(candidates, ratios):
    """Same-cutoff research comparison of all already-eligible pairs.
    Each candidate is (fixture id A, fixture id B, unadjusted grid A, grid B).
    Never relax the existing chronological gate or the exact-score tail bound.
    """
    cache, ranked = {}, []
    inputs, seen = {}, set()
    total = 0
    for ida,idb,qa,qb in candidates:
        ida,idb = str(ida),str(idb)
        if ida == idb:
            raise ValueError("duplicate_fixture")
        for fid,q in ((ida,qa),(idb,qb)):
            raw = S.grid(q)
            if fid in inputs and not np.array_equal(inputs[fid], raw):
                raise ValueError("conflicting_fixture_grid")
            if fid not in cache:
                inputs[fid] = raw.copy()
                cache[fid] = apply(q, ratios)
        key = tuple(sorted((ida, idb)))
        if key in seen:
            continue
        seen.add(key)
        total += 1
        result = exact_five(cache[ida], cache[idb])
        if result is not None:
            lines, coverage = result
            ranked.append({"fixture_ids": [ida,idb], "estimated_coverage": float(coverage),
                           "five": [[f"{a[0]}-{a[1]}",f"{b[0]}-{b[1]}"] for a,b in lines]})
    ranked.sort(key=lambda item: (-item["estimated_coverage"], *item["fixture_ids"]))
    return {"status": "compared" if ranked else "no_certified_pair",
            "research_only": True, "scope": "same_cutoff_candidate_snapshot",
            "candidate_pairs": total, "certified_pairs": len(ranked),
            "best": ranked[0] if ranked else None}


def paired_results(observations, *, required_status="shadow_eligible"):
    """Same-pair prospective comparison, never treat missing arms as losses."""
    out = {"research_only": True, "verified_official_days": 0, "matched_days": 0,
           "unavailable_days": 0, "baseline_hits": 0, "challenger_hits": 0,
           "challenger_only_hits": 0, "baseline_only_hits": 0,
           "baseline_coverage_sum": 0., "challenger_coverage_sum": 0.}
    seen = set()
    for day, actual, base, arm in observations:
        if day in seen:
            raise ValueError("duplicate day")
        seen.add(day)
        out["verified_official_days"] += 1
        if not isinstance(arm, dict) or arm.get("status") != required_status:
            out["unavailable_days"] += 1
            continue
        lines = arm.get("five")
        if (not isinstance(lines,list) or len(lines)!=5
                or any(not isinstance(x,list) or len(x)!=2 or not all(
                    isinstance(s,str) and len(s)==3 and s[1]=="-" and
                    s[0] in "0123456789" and s[2] in "0123456789" for s in x) for x in lines)
                or len({tuple(x) for x in lines}) != 5):
            out["unavailable_days"] += 1
            continue
        try:
            p=float(arm["challenger_coverage"])
            b=float(base["estimated_coverage"])
            if not np.isfinite([p,b]).all() or not (0<=p<=1 and 0<=b<=1):
                raise ValueError
        except (KeyError,TypeError,ValueError):
            out["unavailable_days"] += 1
            continue
        bh, ch = bool(base["hit"]), list(actual) in lines
        out["matched_days"] += 1
        out["baseline_hits"] += int(bh)
        out["challenger_hits"] += int(ch)
        out["challenger_only_hits"] += int(ch and not bh)
        out["baseline_only_hits"] += int(bh and not ch)
        out["baseline_coverage_sum"] += b
        out["challenger_coverage_sum"] += p
    n=out["matched_days"]
    out["baseline_rate"] = out["baseline_hits"]/n if n else None
    out["challenger_rate"] = out["challenger_hits"]/n if n else None
    out["promotion_allowed"] = False
    return out


# Owner-authorised conditional primary policy. A cutoff before the request
# must always reproduce the old policy. Untrained models do not issue picks.
PRIMARY_FROM_UTC = "2026-12-14T02:31:30+00:00"

def primary_lines(qa, qb, shadow, cutoff):
    from datetime import datetime
    if cutoff < datetime.fromisoformat(PRIMARY_FROM_UTC):
        return None
    if not isinstance(shadow, dict) or shadow.get("status") != "shadow_eligible":
        return None
    ca,cb=apply(qa,shadow["ratios"]),apply(qb,shadow["ratios"])
    certified=exact_five(ca,cb)
    if certified is None:
        return None
    # Keep the ten-line historical compatibility field, with its first five
    # exactly the certified primary lines. No folded tail is a literal score.
    cells_a=sorted(((float(ca[h,a]),(h,a)) for h in range(10) for a in range(10)),key=lambda x:(-x[0],x[1]))[:10]
    cells_b=sorted(((float(cb[h,a]),(h,a)) for h in range(10) for a in range(10)),key=lambda x:(-x[0],x[1]))[:10]
    joint=sorted(((pa*pb,sa,sb,pa,pb) for pa,sa in cells_a for pb,sb in cells_b),
                 key=lambda x:(-x[0],x[1],x[2]))[:10]
    if [(a,b) for _,a,b,_,_ in joint[:5]]!=certified[0]:
        raise ValueError("primary_exact_five_mismatch")
    return [{"score1":f"{a[0]}-{a[1]}","score2":f"{b[0]}-{b[1]}",
             "first_probability":pa,"second_probability":pb,"joint_probability":p}
            for p,a,b,pa,pb in joint]
