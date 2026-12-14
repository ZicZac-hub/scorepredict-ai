"""V52.5 research: calibrate winner-relative score shapes by pre-match strength.

Uses only previously authenticated V52 frozen grids and final scores supplied
by v52_score_shape.training_rows. No new API calls, no official pick changes.
"""
import numpy as np
import v52_score_shape as S

NAME = "I_v525_strength_margin_v1"
MIN_GAMES = 200
MIN_DAYS = 5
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

def calibrate(rows):
    rows = [r for r in rows if all(0 <= x < 10 for x in r[2])]
    days = sorted({r[0] for r in rows})
    meta = {"research_only": True, "status": "insufficient_history",
            "training_games": len(rows), "training_days": len(days)}
    if len(rows) < MIN_GAMES or len(days) < MIN_DAYS:
        return None,meta
    split = days[int(len(days)*.7)]
    train = [r for r in rows if r[0] < split]
    valid = [r for r in rows if r[0] >= split]
    meta.update(fit_games=len(train), validation_games=len(valid), validation_from=split)
    if len(train)<100 or len(valid)<50:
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
    lines = S.five_lines(qa,qb)
    probabilities = [float(qa[a]*qb[b]) for a,b in lines]
    # Any exact outcome hidden in an overflow cell cannot exceed its folded mass.
    bound = max(float(qa[~EXACT].max()*qb.max()),float(qb[~EXACT].max()*qa.max()))
    if bound > 0 and bound >= probabilities[-1]:
        return None
    return lines, sum(probabilities)
