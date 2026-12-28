"""How much weight the bookmakers' correct-score prices deserve beside V66. Offline: it writes one table, see below.

    python research/v66/market_share.py data work/market_share.json

For every finished match with stored price lists: V66's grid as of Sydney midnight, and the last three or more lists the
live rule accepts before kickoff. The two are mixed exactly as v66_books does, with every share from 0 to 1. A share is
only ever judged on days after the ones it was chosen on. Old results count as known three hours after kickoff.
"""
from collections import defaultdict
from datetime import datetime, timedelta
import json
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import v47_pro_five as V                                    # noqa: E402
import v62_prices as P                                      # noqa: E402
from v66_data import SYD, UTC, day, history, known          # noqa: E402
from v66_model import Fit, fold                             # noqa: E402
from v66_scoreboard import interval                         # noqa: E402

SHARES = [round(x / 20, 2) for x in range(21)]


def rows_of(root):
    now = datetime.now(UTC)
    obs, _ = history(root, now)
    done = sorted(((r[1] + 10800, *r[1:8], None, None) for r in known(obs, now.timestamp())), key=lambda r: r[1])
    kicks = np.array([r[1] for r in done])
    names = {p.name for p in (root / "v47_pro_five/odds").iterdir()} | {p.name for p in (root / "v24_market_catalog/fixtures").iterdir()}
    by = defaultdict(list)
    for r in done:
        if str(r[2]) in names:
            by[day(datetime.fromtimestamp(r[1], UTC))].append(r)
    out = []
    for d in sorted(by):
        cut = datetime.fromisoformat(d).replace(tzinfo=SYD).timestamp()
        fit = Fit([r for r in done[: np.searchsorted(kicks, cut)] if r[0] <= cut], cut)
        for r in by[d]:
            ko = datetime.fromtimestamp(r[1], UTC)
            quotes = V.load_quotes(root, r[2])
            stamps = sorted({V.utc(q["receipt_utc"]) for q in quotes if q.get("receipt_utc") and V.utc(q["receipt_utc"]) < ko}) if quotes and "receipt_utc" in quotes[0] else None
            if stamps is None:
                stamps = sorted({V.utc(q[k]) for q in quotes for k in ("retrieved_at_utc", "observed_at_utc", "fetched_at_utc") if q.get(k) and V.utc(q[k]) < ko})
            for at in reversed(stamps[-4:]):
                when = min(at + timedelta(minutes=1), ko - timedelta(seconds=30))
                ev = P.evaluate(quotes, cutoff=when, kickoff=ko, fixture_id=str(r[2]))
                market = P.consensus(ev)
                if market:
                    break
            else:
                continue
            if r[3] not in fit.hist or r[4] not in fit.hist:
                continue
            f = dict(h=r[3], a=r[4], l=r[7])
            q = fold(fit.matrix(f))
            quoted = {s: p for s, p in market["probs"].items() if max(s) < 10}
            mass, total = math.fsum(q[s] for s in quoted), math.fsum(quoted.values())
            m = q.copy()
            for s, p in quoted.items():
                m[s] = mass * p / total
            score = (min(r[5], 10), min(r[6], 10))
            i, j = np.indices(q.shape)
            real = [i > j, i == j, i < j][0 if r[5] > r[6] else 1 if r[5] == r[6] else 2]
            hit = lambda g: int(tuple(np.unravel_index(np.argmax(g[:10, :10]), (10, 10))) == score)          # noqa: E731
            top5 = lambda g: int(score in {(k // 10, k % 10) for k in np.argsort(-g[:10, :10].ravel(), kind="stable")[:5]})   # noqa: E731
            line = dict(day=d, id=r[2], league=r[7], books=len(market["bookmakers"]), hours=round((ko - when).total_seconds() / 3600, 2), n=min(len(fit.hist[r[3]]), len(fit.hist[r[4]])),
                        loss=[], result=[], exact=[], five=[])
            for w in SHARES:
                g = (1 - w) * q + w * m
                line["loss"].append(-math.log(max(g[score], 1e-12)))
                line["result"].append(-math.log(max(g[real].sum(), 1e-12)))
                line["exact"].append(hit(g))
                line["five"].append(top5(g))
            out.append(line)
        print(d, len(by[d]), len(out), flush=True)
    return out


def best(rows):
    return SHARES[int(np.argmin(np.mean([r["loss"] for r in rows], axis=0)))]


def report(rows):
    days = sorted({r["day"] for r in rows})
    table = {str(w): dict(log_loss=round(float(np.mean([r["loss"][k] for r in rows])), 5), result_loss=round(float(np.mean([r["result"][k] for r in rows])), 5),
                          exact=round(float(np.mean([r["exact"][k] for r in rows])), 4), five=round(float(np.mean([r["five"][k] for r in rows])), 4)) for k, w in enumerate(SHARES)}
    ahead = []                                              # chosen on all earlier days, judged on the next one
    for d in days[7:]:
        past = [r for r in rows if r["day"] < d]
        w = best(past)
        ahead += [dict(r, share=w) for r in rows if r["day"] == d]
    at = {w: k for k, w in enumerate(SHARES)}
    gain = lambda other: interval([r["loss"][at[other]] - r["loss"][at[r["share"]]] for r in ahead], [r["day"] for r in ahead])    # noqa: E731
    groups = {}
    for name, key in (("books 3-5", lambda r: r["books"] <= 5), ("books 6-8", lambda r: 6 <= r["books"] <= 8), ("books 9+", lambda r: r["books"] >= 9),
                      ("history under 30", lambda r: r["n"] < 30), ("history 30+", lambda r: r["n"] >= 30),
                      ("prices within 2 h of kickoff", lambda r: r["hours"] <= 2), ("prices 2-6 h", lambda r: 2 < r["hours"] <= 6), ("prices over 6 h", lambda r: r["hours"] > 6)):
        part = [r for r in rows if key(r)]
        if len(part) >= 50:
            groups[name] = dict(n=len(part), best=best(part), v66=round(float(np.mean([r["loss"][0] for r in part])), 4), half=round(float(np.mean([r["loss"][at[0.5]] for r in part])), 4), prices=round(float(np.mean([r["loss"][-1] for r in part])), 4))
    return dict(matches=len(rows), days=len(days), first=days[0], last=days[-1], shares=table, best=best(rows), groups=groups,
                ahead=dict(matches=len(ahead), shares=sorted({r["share"] for r in ahead}), last=ahead[-1]["share"], gain_on_v66=gain(0.0), gain_on_half=gain(0.5), gain_on_prices=gain(1.0)))


if __name__ == "__main__":
    result = report(rows_of(Path(sys.argv[1])))
    Path(sys.argv[2]).write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "shares"}, indent=1))
    for w, r in result["shares"].items():
        print(w, r)
