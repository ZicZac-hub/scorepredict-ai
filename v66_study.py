"""Offline only. Never imported by the live model or selector."""

from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict
import math
import numpy as np
from v66_data import (
    history,
    known,
    lists,
    slate,
    utc,
    day,
    read,
    save,
    SYD,
    UTC,
    ident,
    valid,
)
from v66_model import Fit, fold, rank, joint


def finals(root, obs, asof):
    out = {r[2]: r for r in known(obs, asof)}
    for p in (Path(root) / "v47_pro_five" / "results").glob("*.json"):
        r = read(p, {})
        if (
            r.get("score_basis") != "regulation"
            or r.get("provider") != "API-Football"
            or r.get("status") not in ("FT", "PEN", "AET")
        ):
            continue
        t = utc(r["verified_at_utc"]).timestamp()
        ko = utc(r["kickoff_utc"]).timestamp()
        i = ident(r["fixture_id"])
        x, y = r["home_goals"], r["away_goals"]
        if ko + 5400 <= t <= asof and valid(x, y) and (i not in out or t > out[i][0]):
            out[i] = (
                t,
                ko,
                i,
                int(r["home_team_id"]),
                int(r["away_team_id"]),
                x,
                y,
                int(r["league_id"]),
                None,
                None,
            )
    return out


def label(f, out):
    r = out.get(f["id"])
    if r and (r[1], r[3], r[4], r[7]) == (f["ko"], f["h"], f["a"], f["l"]):
        return r[5:7]


def measure(q, score):
    i, j = score
    p = float(q[min(10, i), min(10, j)])
    top = np.argsort(-q[:10, :10].ravel(), kind="stable")[:5]
    k = i * 10 + j if max(score) < 10 else -1
    return [
        -math.log(max(1e-300, p)),
        float(1 - 2 * p + (q * q).sum()),
        int(k == top[0]),
        int(k in top),
        float(q[:10, :10].max()),
    ]


def stats(rows):
    if not rows:
        return {"n": 0}
    a = np.array(rows)
    bins = (a[:, 4] * 20).astype(int)
    return dict(
        n=len(a),
        loss=a[:, 0].mean(),
        brier=a[:, 1].mean(),
        exact=a[:, 2].mean(),
        top5=a[:, 3].mean(),
        ece=sum(abs((a[bins == k, 2] - a[bins == k, 4]).sum()) for k in set(bins))
        / len(a),
    )


def summary(scores, pairs):
    groups = defaultdict(list)
    for d, l, n, m in scores:
        for key in (
            "all",
            "league " + str(l),
            "week " + d[:8] + str((int(d[-2:]) - 1) // 7 + 1),
            "confidence " + str(int(m[4] * 20) * 5),
            "history " + ("50+" if n >= 50 else "<50"),
        ):
            groups[key].append(m)
    done = [r for r in pairs if r.get("hit") is not None]
    n = len(done)
    w = sum(r["hit"] for r in done)
    p = w / max(1, n)
    z = 1.96
    ci = (
        [
            (p * n + z * z / 2 + s * z * math.sqrt(n * p * (1 - p) + z * z / 4))
            / (n + z * z)
            for s in (-1, 1)
        ]
        if n
        else None
    )
    return dict(
        matches=stats(groups.pop("all", [])),
        split={k: stats(v) for k, v in groups.items()},
        settled=n,
        wins=w,
        losses=n - w,
        void=sum(bool(r.get("void")) for r in pairs),
        pending=sum(
            r.get("hit") is None and "ids" in r and not r.get("void") for r in pairs
        ),
        skips=sum("ids" not in r for r in pairs),
        expected=sum(r["coverage"] for r in done),
        wilson95=ci,
        days=pairs,
    )


def grade(d, pair, actual):
    if not pair:
        return dict(day=d)
    a, b = [actual.get(i) for i in pair["ids"]]
    hit = (
        None
        if a is None or b is None
        else any([f"{x}-{y}" for x, y in (a, b)] == line[:2] for line in pair["lines"])
    )
    return dict(
        day=d, ids=pair["ids"], coverage=pair["coverage"], actual=[a, b], hit=hit
    )


def study(root, now):
    obs, audit = history(root, now)
    out = finals(root, obs, now.timestamp())
    snapshots, _ = lists(root, True)
    arms = "A B C D E F BP".split()
    scores = defaultdict(list)
    pairs = defaultdict(list)
    loss = defaultdict(list)
    d = datetime.fromtimestamp(snapshots[0][0], SYD).date() + timedelta(days=1)
    days = []
    while d < now.astimezone(SYD).date():
        date = str(d)
        cut = datetime.combine(d, datetime.min.time(), SYD).timestamp()
        d += timedelta(days=1)
        train = known(obs, cut)
        if not train:
            continue
        fit = Fit(train, cut)
        recent = Fit(train, cut, True)
        fs = [
            f
            for f in slate(snapshots, cut).values()
            if f["day"] == date
            and f["ko"] > cut
            and f["status"] == "NS"
            and f["h"] in fit.hist
            and f["a"] in fit.hist
        ]
        actual = {f["id"]: label(f, out) for f in fs}
        days.append(
            dict(
                day=date,
                train=len(train),
                eligible=len(fs),
                settled=sum(s is not None for s in actual.values()),
            )
        )
        print(days[-1], flush=True)
        for arm in arms:
            grids = []
            measured = []
            for f in fs:
                if arm == "F" and not fit.half:
                    continue
                q = fold((recent if arm == "E" else fit).matrix(f, arm))
                grids.append(dict(f, grid=q))
                if actual[f["id"]] is not None:
                    m = measure(q, actual[f["id"]])
                    measured.append(m[0])
                    scores[arm].append(
                        (
                            date,
                            f["l"],
                            min(len(fit.hist[f["h"]]), len(fit.hist[f["a"]])),
                            m,
                        )
                    )
            if measured:
                loss[arm].append((sum(measured), len(measured)))
            r = grade(date, rank(grids, False)[0], actual)
            if any(i in out and actual[i] is None for i in r.get("ids", [])):
                r["void"] = True
            pairs[arm].append(r)
    results = {k: summary(scores[k], pairs[k]) for k in arms}
    rng = np.random.default_rng(66)
    for k in arms:
        if len(loss[k]) == len(loss["A"]) and loss[k]:
            a, b = np.array(loss["A"]), np.array(loss[k])
            idx = rng.integers(0, len(a), size=(2000, len(a)))
            results[k]["gain95"] = np.quantile(
                (a[idx, 0] - b[idx, 0]).sum(axis=1) / a[idx, 1].sum(axis=1),
                [0.025, 0.975],
            ).tolist()
    return dict(
        cutoff=now.isoformat(),
        audit=audit,
        usable=len(known(obs, now.timestamp())),
        days=days,
        models=results,
    )


if __name__ == "__main__":
    result = study("data", datetime.now(UTC))
    save(Path("work/v66-study.json"), result)
    for k, r in result["models"].items():
        print(k, r["matches"], r["wins"], r["settled"], r.get("gain95"))
