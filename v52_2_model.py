"""V52.2 shared mathematical definitions; research only, never imported by V52.
All probabilities represent a grid with a folded last row/column. Exact lines
exclude that tail without renormalizing, so coverage remains unconditional.
"""
import itertools
import math
import numpy as np

G = 11
H, A = np.indices((G, G))
TAIL = (H == G-1) | (A == G-1)
PROTOCOL = "v52.2-independent-exact-v1"
FEATURES = ("temperature", "draw", "zero_zero", "draw_x_total",
            "draw_x_balance", "temperature_x_evidence")
REGISTRY = {
    "legacy-v52-research-ensemble": {"inputs":["market_base","v52","dc","nb","biv"],
                                     "status":"historical only; not comparable to live D/F"},
    "legacy-v52-live-ensemble": {"inputs":["v52","v51_full","market_base"],
                                 "status":"historical live records preserved"},
    "v522-canonical-fixed-pair-arms-v1": {"inputs":["v52","v51_full","market_base"],
        "weights":"equal by component", "scenario_shifts":[-0.15,0,0.15],
        "tie_break":"v52_model.selection_arms pinned by source revision",
        "status":"diagnostic only; rejected caps not promoted"},
    "baseline-v52-live-v1": {"inputs": ["v52_grid"], "joint": "independent",
                            "policy": "original production; tail audit separately"},
    "v522-exact-safe-v1": {"inputs": ["v52_grid"], "joint": "independent",
                           "policy": "exclude folded tail, lexical score ties"},
    "v522-conditional-v1": {"inputs": ["v52_grid", "core_evidence"],
                             "joint": "independent", "fit": "ridge conditional tilt"},
    "v522-shared-day-bootstrap-v1": {"inputs": ["paired calibrated grids for each fitted day-block sample"],
                                     "joint": "mean of outer products; no ad hoc correlation"},
    "v522-early-eligible-v1": {"policy": "highest coverage among pairs due now",
                               "status": "exploratory, never official"},
}


def grid(value):
    q = np.asarray(value, dtype=float)
    if q.shape != (G, G) or not np.isfinite(q).all() or np.any(q < 0) or q.sum() <= 0:
        raise ValueError("invalid score grid")
    return q / q.sum()


def cell(actual):
    h, a = actual
    if type(h) is not int or type(a) is not int or min(h, a) < 0:
        raise ValueError("invalid score")
    return min(h, G-1), min(a, G-1)


def exact_label(score):
    h, a = score
    if max(h, a) >= G-1 or min(h, a) < 0:
        raise ValueError("folded tail is not an exact score")
    return f"{h}-{a}"


def parse(score):
    h, a = map(int, score.split("-"))
    cell((h, a))
    return h, a


def features(q, core):
    q = grid(q)
    logq = np.log(np.maximum(q, 1e-12))
    total = float(np.sum(q * (H + A)))
    balance = abs(float(np.sum(q * (H-A))))
    draw = ((H == A) & ~TAIL).astype(float)
    return np.stack([logq-logq.mean(), draw, ((H==0)&(A==0)).astype(float),
                     draw * np.clip(total-2.5, -2, 2),
                     draw * np.clip(balance, 0, 2),
                     (logq-logq.mean()) * float(bool(core))])


def apply(q, core, params):
    q = grid(q)
    w = np.asarray(params, dtype=float)
    if w.shape != (len(FEATURES),) or not np.isfinite(w).all():
        raise ValueError("invalid calibration parameters")
    if not np.any(w):
        return q
    z = np.log(np.maximum(q, 1e-12)) + np.tensordot(w, features(q, core), axes=1)
    p = np.exp(z-z.max())
    return grid(p)


def fit(rows, source="v52", *, active=None, min_games=200, ridge=0.1):
    """Fit regularized multinomial log-loss on verified earlier matches.
    rows are already filtered by caller for receipt time, not just match date.
    """
    active = tuple(range(len(FEATURES))) if active is None else tuple(active)
    w = np.zeros(len(FEATURES))
    usable = [r for r in rows if r.get(source) is not None]
    if len(usable) < min_games:
        return w.tolist()
    x = np.stack([features(r[source], r["core"]).reshape(len(w), -1).T for r in usable])
    logq = np.stack([np.log(np.maximum(grid(r[source]), 1e-12)).ravel() for r in usable])
    y = np.array([np.ravel_multi_index(cell(r["actual"]), (G,G)) for r in usable])
    observed = x[np.arange(len(y)), y].mean(axis=0)
    for _ in range(160):
        z = logq + np.einsum("ncf,f->nc", x, w)
        p = np.exp(z-z.max(axis=1, keepdims=True))
        p /= p.sum(axis=1, keepdims=True)
        grad = np.einsum("nc,ncf->f", p, x)/len(y)-observed+ridge*w
        for j in active:
            w[j] = np.clip(w[j]-0.08*grad[j], -0.5, 0.5)
    return w.tolist()


def joint(a, b):
    return np.outer(grid(a).ravel(), grid(b).ravel())


def posterior_joint(pairs):
    """Shared parameter draws; each pair must use the same fitted parameter draw."""
    pairs = list(pairs)
    if not pairs:
        raise ValueError("no paired parameter draws")
    return np.mean([joint(a, b) for a,b in pairs], axis=0)


def top_five(j):
    j = np.asarray(j, dtype=float)
    if j.shape != (G*G,G*G) or not np.isfinite(j).all() or np.any(j<0) or not np.isclose(j.sum(),1):
        raise ValueError("invalid joint distribution")
    exact = np.flatnonzero(~TAIL.ravel())
    rows = [(float(j[i,k]), divmod(int(i),G), divmod(int(k),G)) for i in exact for k in exact]
    rows.sort(key=lambda r:(-r[0],r[1],r[2]))
    return [(exact_label(a),exact_label(b),p) for p,a,b in rows[:5]]


def line_metrics(lines, a, b):
    a,b=grid(a),grid(b)
    sa={parse(x[0]) for x in lines}
    sb={parse(x[1]) for x in lines}
    return {"coverage":sum(float(x[2]) for x in lines),
            "distinct_scores":[len(sa),len(sb)],
            "leg_coverage":[float(sum(a[s] for s in sa)),float(sum(b[s] for s in sb))],
            "tail_mass":[float(a[TAIL].sum()),float(b[TAIL].sum())]}


def event_scores(p, hit):
    p=float(np.clip(p,1e-12,1-1e-12))
    return {"brier":(p-int(hit))**2,
            "log_loss":-math.log(p if hit else 1-p)}


def block_interval(values, seed=522, reps=4000):
    values=np.asarray(values,dtype=float)
    if len(values)<2:
        return None
    draws=np.random.default_rng(seed).choice(values,(reps,len(values)),replace=True).mean(axis=1)
    return [float(x) for x in np.quantile(draws,[.025,.975])]


def bootstrap_params(rows, *, samples=8, seed=522):
    """Learn shared parameter uncertainty by resampling past Sydney days."""
    days=sorted({r["day"] for r in rows})
    if len(days)<5 or len(rows)<200:
        return []
    blocks={d:[r for r in rows if r["day"]==d] for d in days}
    rng=np.random.default_rng(seed)
    return [fit([r for d in rng.choice(days,len(days),replace=True) for r in blocks[d]])
            for _ in range(samples)]

def standardized_arms(first,second):
    """One canonical fixed-pair input contract for historical/live research.
    Existing V52 arms are reused unchanged and legacy historical results retain
    their own protocol ID. A tail category is explicitly not an exact line.
    """
    import v52_model as L
    qa,qb=grid(first["matrix"]),grid(second["matrix"])
    va,vb=grid(first["v51_matrix"]),grid(second["v51_matrix"])
    ma,mb=grid(first["market"]),grid(second["market"])
    arms=L.selection_arms(qa,qb,q51a=va,q51b=vb,ens_a=[qa,va,ma],ens_b=[qb,vb,mb])
    out={}
    for name,lines in arms.items():
        tail=any(max(s)>=G-1 for pair in lines for s in pair)
        if tail or len(lines)!=5 or len(set(lines))!=5:
            out[name]={"status":"not_five_exact_lines"}
        else:
            out[name]={"status":"research_only","lines":[[exact_label(a),exact_label(b)] for a,b in lines],
                       "v52_coverage":L.coverage(lines,qa,qb)}
    return {"protocol":"v522-canonical-fixed-pair-arms-v1","arms":out}
