"""Matched frozen-grid diagnostics only. Never refit or promote from this report."""
import json
import numpy as np
import v52_live as live
import v52_score_shape as shape


def audit(root, cutoff, day):
    finals = live.V._results(root)
    graded = live.E.grade_games(root, cutoff, finals, from_day="0000")
    rows = shape.training_rows(graded, finals, day, cutoff, live.V.utc)
    metrics = []
    for entry in graded:
        if not shape.training_rows([entry], finals, day, cutoff, live.V.utc):
            continue
        rec = entry["record"]
        fid = str(rec["fixture"]["fixture_id"])
        metrics.append((fid, rec, tuple(map(int,entry["final"].split("-")))))
    from collections import Counter
    counts = Counter(x[0] for x in metrics)
    matched = []
    for fid, rec, actual in metrics:
        if counts[fid] != 1 or min(actual)<0 or max(actual)>=10:
            continue
        try:
            grids = {k:shape.grid(rec[k]) for k in ("market_grid","v51_grid","v52_grid")}
        except (KeyError,TypeError,ValueError):
            continue
        matched.append((grids,actual))
    report = dict(cutoff=cutoff.isoformat(), eligible=len(rows), days=len(set(x[0] for x in rows)),
                  matched=len(matched), promotion=False)
    for key in ("market_grid","v51_grid","v52_grid"):
        scores = []
        for grids, actual in matched:
            q = grids[key]
            p = q[actual]
            scores.append([-np.log(max(p,1e-15)), 1+np.sum(q*q)-2*p,
                           int(np.unravel_index(q.argmax(),q.shape)==actual),q[1,1],int(actual==(1,1))])
        if scores:
            report[key] = dict(zip(("loss","brier","accuracy","expected11_rate","actual11_rate"),
                                   np.mean(scores,axis=0).round(6).tolist()))
    return report


if __name__ == "__main__":
    import sys
    from zoneinfo import ZoneInfo
    cutoff = live.V.utc(sys.argv[1])
    day = cutoff.astimezone(ZoneInfo("Australia/Sydney")).date().isoformat()
    print(json.dumps(audit(live.V.ROOT, cutoff, day),indent=2))
