"""V52.3 isolated research primitives. No production imports or provider calls."""
from datetime import datetime, timedelta, time, timezone
from zoneinfo import ZoneInfo
import hashlib
import json
import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp

SEALED_START = "2027-01-15"
SEALED_END = "2027-07-15"
SYDNEY = ZoneInfo("Australia/Sydney")

def utc(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if value.tzinfo is None:
        raise ValueError("timestamp must include offset")
    return value.astimezone(timezone.utc)

def day_window(day):
    d = datetime.fromisoformat(day).date()
    return tuple(datetime.combine(x, time.min, SYDNEY).astimezone(timezone.utc)
                 for x in (d, d + timedelta(days=1)))

def shared_cutoff(first, second):
    return min(utc(first), utc(second)) - timedelta(minutes=60)

def eligible_evidence(row, cutoff):
    """Require both source and receipt timestamps; result data is not pre-match odds."""
    try:
        return (row["provider"] == "API-Football"
                and bool(row["source_id"]) and bool(row["payload_sha256"])
                and utc(row["source_at"]) <= utc(row["received_at"]) <= utc(cutoff)
                and row["kind"] in {"prematch_stats", "prematch_odds", "lineups"})
    except (KeyError, TypeError, ValueError, AttributeError):
        return False

def payload_hash(payload):
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()

def grid(q):
    q = np.asarray(q, dtype=float)
    if q.shape != (11, 11) or not np.isfinite(q).all() or (q < 0).any() or not np.isclose(q.sum(), 1):
        raise ValueError("invalid folded score distribution")
    return q / q.sum()

def devig(odds, method="proportional"):
    p = 1 / np.asarray(odds, dtype=float)
    if p.ndim != 1 or len(p) < 2 or not np.isfinite(p).all() or (p <= 0).any() or (p >= 1).any():
        raise ValueError("complete mutually exclusive decimal odds required")
    if method == "proportional":
        return p / p.sum()
    if method != "power":
        raise ValueError("unknown method")
    lo, hi = 0., 1.
    while (p ** hi).sum() > 1:
        hi *= 2
    for _ in range(80):
        mid = (lo + hi) / 2
        if (p ** mid).sum() > 1:
            lo = mid
        else:
            hi = mid
    q = p ** ((lo + hi) / 2)
    return q / q.sum()

def market_mask(kind, value=None):
    h, a = np.indices((11, 11))
    if kind == "over" and value in (0.5, 1.5, 2.5, 3.5, 4.5):
        return h + a > value
    if kind == "btts":
        return (h > 0) & (a > 0)
    if kind in ("home_over", "away_over") and value in (0.5, 1.5, 2.5, 3.5, 4.5):
        return (h if kind == "home_over" else a) > value
    if kind == "exact" and isinstance(value, (tuple, list)) and len(value) == 2 and all(isinstance(x, int) and 0 <= x < 10 for x in value):
        return (h == value[0]) & (a == value[1])
    raise ValueError("ambiguous or unsupported market; never label overflow as exact")

def reconstruct(prior, markets, ridge=1.0):
    """KL-regularized soft market constraints. Conflicting quotes remain residuals.
    Markets: (kind, value, fair probability, reliability weight).
    No WDL constraints: the double-overflow cell has unknown result orientation.
    """
    if not np.isfinite(ridge) or ridge <= 0:
        raise ValueError("positive regularization required")
    p = grid(prior).ravel()
    if not markets:
        return p.reshape(11, 11), []
    masks, targets, weights = [], [], []
    for kind, value, target, weight in markets:
        if not (np.isfinite(target) and 0 <= target <= 1 and np.isfinite(weight) and weight > 0):
            raise ValueError("invalid market target or reliability")
        masks.append(market_mask(kind, value).ravel().astype(float))
        targets.append(target)
        weights.append(weight)
    M, t, w = np.array(masks), np.array(targets), np.array(weights)
    # Preserve zero support, never turn unquoted cells into zero probabilities.
    support = p > 0
    M = M[:, support]
    logp = np.log(p[support])
    def objective(z):
        logq = logp + z - logsumexp(logp + z)
        q = np.exp(logq)
        residual = M @ q - t
        g = ridge * (logq - logp + 1) + M.T @ (w * residual)
        return ridge * np.sum(q * (logq-logp)) + .5 * np.sum(w*residual**2), q*(g-q@g)
    result = minimize(objective, np.zeros(len(logp)), jac=True, method="L-BFGS-B",
                      options={"maxiter": 300, "ftol": 1e-12})
    if not result.success:
        raise RuntimeError("market reconstruction did not converge")
    q = np.zeros_like(p)
    z = logp + result.x
    q[support] = np.exp(z-logsumexp(z))
    return grid(q.reshape(11,11)), (M @ q[support] - t).tolist()

def opponent_adjusted(rows, cutoff, ridge=8., half_life_days=180.):
    """Results-only historical challenger: regularized Poisson attack/defence.
    Rows must be verified before cutoff. League-specific inputs supplied by caller.
    No odds, lineup or prospective claim from retrospective results.
    """
    if ridge <= 0 or half_life_days <= 0:
        raise ValueError("positive shrinkage and decay required")
    cutoff = utc(cutoff)
    valid = []
    seen = set()
    for r in rows:
        if r["fixture_id"] in seen:
            raise ValueError("duplicate fixture")
        seen.add(r["fixture_id"])
        if not utc(r["kickoff"]) < utc(r["verified_at"]) < cutoff:
            continue
        regulation = r["status"] == "FT" or (
            r["status"] == "FINISHED" and r.get("score_basis") == "regulation")
        if not regulation or r["provider"] != "API-Football":
            continue
        if not all(isinstance(r[k], int) and not isinstance(r[k], bool) and r[k] >= 0 for k in ("home_goals", "away_goals")):
            raise ValueError("invalid regulation score")
        valid.append(r)
    if not valid:
        raise ValueError("no eligible history")
    teams = sorted({r[k] for r in valid for k in ("home", "away")})
    ids = {t:i for i,t in enumerate(teams)}
    n = len(teams)
    X, y, w = [], [], []
    for r in valid:
        age = (cutoff-utc(r["kickoff"])).total_seconds()/86400
        for atk, defense, home, score in ((r["home"],r["away"],1,r["home_goals"]),
                                         (r["away"],r["home"],0,r["away_goals"])):
            x = np.zeros(2+2*n)
            x[0], x[1], x[2+ids[atk]], x[2+n+ids[defense]] = 1, home, 1, 1
            X.append(x); y.append(score); w.append(2**(-age/half_life_days))
    X,y,w = np.array(X), np.array(y), np.array(w)
    penalty = np.r_[0.1, 1., np.full(2*n,ridge)]
    def obj(b):
        eta = X@b
        mu = np.exp(eta)
        return np.sum(w*(mu-y*eta))+.5*np.sum(penalty*b*b), X.T@(w*(mu-y))+penalty*b
    fit = minimize(obj, np.zeros(X.shape[1]), jac=True, method="L-BFGS-B",
                   bounds=[(-5,5)]*X.shape[1])
    if not fit.success:
        raise RuntimeError("team model failed")
    b=fit.x
    return {"games":len(valid),"base":float(b[0]),"home_advantage":float(b[1]),
            "attack":dict(zip(teams,b[2:2+n].tolist())),
            "defence_weakness":dict(zip(teams,b[2+n:].tolist()))}

def rates(model, home, away):
    a,d=model["attack"],model["defence_weakness"]
    if home not in a or away not in a:
        raise ValueError("unseen team; no forecast")
    b,h=model["base"],model["home_advantage"]
    return tuple(np.exp([b+h+a[home]+d[away], b+a[away]+d[home]]))

def failure_ranks(first, second, actual_first, actual_second, lines):
    a,b=grid(first),grid(second)
    if any(not isinstance(x,int) or x < 0 for x in (*actual_first,*actual_second)):
        raise ValueError("invalid score")
    if len(lines)!=5 or len(set(lines))!=5:
        raise ValueError("five distinct joint lines required")
    exact = [(h,v) for h in range(10) for v in range(10)]
    rank_a = sorted(exact,key=lambda s:(-a[s],s))
    rank_b = sorted(exact,key=lambda s:(-b[s],s))
    pairs = sorted(((s,t) for s in exact for t in exact),key=lambda st:(-a[st[0]]*b[st[1]],st))
    def rank(seq,x):
        return seq.index(x)+1 if x in seq else None
    one=actual_first in {x[0] for x in lines}
    two=actual_second in {x[1] for x in lines}
    return {"first_rank":rank(rank_a,actual_first),"second_rank":rank(rank_b,actual_second),
            "joint_rank":rank(pairs,(actual_first,actual_second)),
            "first_covered":one,"second_covered":two,"hit":(actual_first,actual_second) in lines,
            "actual_joint_probability":float(a[actual_first]*b[actual_second]) if actual_first in exact and actual_second in exact else None}
