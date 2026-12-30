"""V65, V66 and V66 + Bookmakers side by side, from sealed pre-kickoff records and verified results only.

An evaluator. It reads every arm, so no forecaster may ever read what it writes: v66_live, v66_model and v66_data do
not import it, and tests/test_v66_isolation.py watches the files a V66 decision opens. Replays of old matches are not
counted here. They stay in research/v66.

* ``pairs``    each model's own daily double, one a day, with the lines it was sealed with
* ``matches``  each model's own sealed score grids, whatever matches it covered
* ``common``   the same matches for every model compared. V65 seals a match about an hour before kickoff and V66 at
               Sydney midnight, so V65 has the later information and the difference is not the method alone
"""

from datetime import date, timedelta
import json
import math
import re
import numpy as np
from v66_data import BAD, FINAL, UTC, VOID, day, digest, folder, read, utc, valid
from v66_live import verify

ARMS = ("V65", "V66", "V66-M")
STARTED = {"V65": "2026-12-29", "V66": "2026-12-29", "V66-M": "2026-12-30"}  # first full Sydney day
NEED = dict(pairs=60, matches=1000, days=28)  # below this no model may be called better
SCORE_BINS = (0, 0.08, 0.10, 0.12, 0.15, 1)
PAIR_BINS = (0, 0.05, 0.10, 0.15, 0.20, 1)
DAY = re.compile(r"\d{4}-\d\d-\d\d")


def wilson(hits, n, z=1.959964):
    if not n:
        return None
    p, d = hits / n, 1 + z * z / n
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    mid = (p + z * z / (2 * n)) / d
    return [round(max(0.0, mid - half), 4), round(min(1.0, mid + half), 4)]


def interval(values, days):
    """Mean and 95% range. Whole days are drawn again, because one day's matches are not independent."""
    names = sorted(set(days))
    if not len(values):
        return None
    out = dict(mean=round(float(np.mean(values)), 5), low=None, high=None)
    if len(names) > 1:
        at = np.array([names.index(d) for d in days])
        total, size = np.bincount(at, np.asarray(values, float)), np.bincount(at)
        pick = np.random.default_rng(66).integers(0, len(names), (2000, len(names)))
        low, high = np.quantile(total[pick].sum(1) / size[pick].sum(1), [0.025, 0.975])
        out.update(low=round(float(low), 5), high=round(float(high), 5))
    return out


class Results:
    """The verified 90-minute score of a match. Two sources that disagree count as no result."""

    def __init__(self, root, current):
        self.root, self.current, self.conflicts = root, current, set()

    def of(self, fid, ko, issued, tolerance=0, *, saved=None):
        """("finished", [x, y]) | ("void", None) | ("pending", None)"""
        found = []
        r = self.current.get(fid)
        if r and r["seen"] > issued:
            if r["status"] in VOID or abs(r["ko"] - ko) > tolerance:
                return "void", None
            if r["status"] in FINAL and r["seen"] >= r["ko"] + 5400 and valid(*r["score"]):
                found.append(list(r["score"]))
        g = saved if saved is not None else read(self.root / "v47_pro_five" / "results" / f"{fid}.json", {})
        try:
            if (
                g.get("provider") == "API-Football"
                and g.get("score_basis") == "regulation"
                and g.get("status") in FINAL
                and utc(g["verified_at_utc"]).timestamp() >= utc(g["kickoff_utc"]).timestamp() + 5400
                and valid(g["home_goals"], g["away_goals"])
            ):
                if abs(utc(g["kickoff_utc"]).timestamp() - ko) > tolerance:
                    return "void", None
                found.append([g["home_goals"], g["away_goals"]])
        except BAD:
            pass
        if found and any(f != found[0] for f in found):
            self.conflicts.add(fid)
            return "pending", None
        return ("finished", found[0]) if found else ("pending", None)


def measure(grid, score):
    q = np.asarray(grid, float)
    q = q / q.sum()
    x, y = score
    p = float(q[min(10, x), min(10, y)])
    order = np.argsort(-q[:10, :10].ravel(), kind="stable")[:5]
    k = 10 * x + y if max(score) < 10 else -1
    i, j = np.indices(q.shape)
    wdl = np.array([q[i > j].sum(), q[i == j].sum(), q[i < j].sum()])
    real = 0 if x > y else 1 if x == y else 2
    return dict(
        loss=-math.log(max(p, 1e-12)),
        brier=float(1 - 2 * p + (q * q).sum()),
        exact=int(k == order[0]),
        five=int(k in order),
        top=float(q[:10, :10].max()),
        result=int(np.argmax(wdl) == real),
        result_loss=-math.log(max(float(wdl[real]), 1e-12)),
        result_brier=float(((wdl - np.eye(3)[real]) ** 2).sum()),
    )


def ranges(pairs, bins):
    """[(stated chance, hit)] in bands: what was promised beside what happened."""
    out = []
    for low, high in zip(bins, bins[1:]):
        got = [(p, h) for p, h in pairs if low <= p < high]
        if got:
            hits = sum(h for _, h in got)
            out.append(
                dict(low=low, high=high, n=len(got), stated=round(sum(p for p, _ in got) / len(got), 4),
                     hits=hits, actual=round(hits / len(got), 4), range=wilson(hits, len(got)))
            )
    return out


def match_table(rows, leagues=True):
    n = len(rows)
    if not n:
        return dict(n=0)
    days = [r["day"] for r in rows]
    out = dict(n=n, days=len(set(days)))
    for name in ("exact", "five", "result"):
        hits = sum(r[name] for r in rows)
        out[name] = dict(hits=hits, rate=round(hits / n, 4), range=wilson(hits, n))
    for name in ("loss", "brier", "result_loss", "result_brier"):
        out[name] = interval([r[name] for r in rows], days)
    bands = ranges([(r["top"], r["exact"]) for r in rows], SCORE_BINS)
    out["calibration"] = bands
    out["calibration_error"] = round(sum(b["n"] * abs(b["stated"] - b["actual"]) for b in bands) / n, 4)
    if leagues:
        by = {}
        for r in rows:
            by.setdefault(r.get("league") or "Unknown", []).append(r)
        out["leagues"] = [
            dict(league=k, n=len(v), exact=sum(r["exact"] for r in v), result=sum(r["result"] for r in v),
                 loss=round(float(np.mean([r["loss"] for r in v])), 4))
            for k, v in sorted(by.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:12]
        ]
    return out


def pair_table(rows, arm, today):
    """One row a day: {day, state, coverage, joint}."""
    first = min([STARTED[arm], *(r["day"] for r in rows)])
    if first >= today:
        due = 0
    else:
        due = (date.fromisoformat(today) - date.fromisoformat(first)).days
    past = [r for r in rows if r["day"] < today and r["state"] != "none"]
    done = [r for r in rows if r["state"] in ("win", "loss")]
    hits, n = sum(r["state"] == "win" for r in done), len(done)
    out = dict(
        predictions=sum(r["state"] != "none" for r in rows), settled=n, hits=hits, misses=n - hits,
        pending=sum(r["state"] == "pending" for r in rows), void=sum(r["state"] == "void" for r in rows),
        rate=round(hits / n, 4) if n else None, range=wilson(hits, n),
        expected=round(sum(r["coverage"] for r in done), 3),
        days=due, days_with_pick=len({r["day"] for r in past}), days_without_pick=max(0, due - len({r["day"] for r in past})),
    )
    if n:
        p = np.clip([r["coverage"] for r in done], 1e-9, 1 - 1e-9)
        h = np.array([r["state"] == "win" for r in done], float)
        out.update(
            brier=round(float(np.mean((p - h) ** 2)), 5),
            log_loss=round(float(-np.mean(h * np.log(p) + (1 - h) * np.log(1 - p))), 5),
            joint_log_loss=round(float(np.mean([r["joint"] for r in done])), 5),
            calibration=ranges(list(zip(p.tolist(), h.astype(int).tolist())), PAIR_BINS),
        )
    return out


def _pair(state, grids, scores, lines, coverage, d):
    row = dict(day=d, state=state, coverage=float(coverage))
    if state == "finished":
        text = [f"{x}-{y}" for x, y in scores]
        q = [np.asarray(g, float) / np.sum(g) for g in grids]
        row.update(
            state="win" if any(list(line[:2]) == text for line in lines) else "loss",
            joint=-sum(math.log(max(float(g[min(10, x), min(10, y)]), 1e-12)) for g, (x, y) in zip(q, scores)),
        )
    return row


def _together(states):
    kinds = [s for s, _ in states]
    return "void" if "void" in kinds else "finished" if set(kinds) == {"finished"} else "pending"


def official(root, results):
    """V65: its own daily double, and every match in the register it seals before kickoff."""
    import v51_settle

    slack = v51_settle.KICKOFF_CORRECTION.total_seconds()  # V65's own rule for a corrected kickoff
    pairs, matches, bad = [], [], 0
    for path in sorted((root / "zz_agents" / "exact_five_big" / "decisions").glob("*.json")):
        r = read(path, {})
        if path.stem < STARTED["V65"]:
            continue
        try:
            if digest({k: v for k, v in r.items() if k != "record_sha256"}) != r["record_sha256"]:
                raise ValueError("seal")
            if r["status"] != "frozen":
                pairs.append(dict(day=path.stem, state="none", coverage=0.0))
                continue
            if r.get("prediction_engine") != "V65":
                continue
            issued = utc(r["issued"]).timestamp()
            got = []
            for leg in r["legs"]:
                ko = utc(leg["fixture"]["kickoff_utc"]).timestamp()
                if issued >= ko:
                    raise ValueError("late")
                got.append(results.of(int(leg["fixture"]["fixture_id"]), ko, issued, slack))
            pairs.append(_pair(_together(got), [x["grid"] for x in r["legs"]], [s for _, s in got], r["lines"], r["coverage"], path.stem))
        except BAD:
            bad += 1
    seen = set()
    for path in sorted((root / "zz_agents" / "v65" / "register").glob("*.jsonl")):
        for text in path.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(text)
                if digest({k: v for k, v in r.items() if k != "sha256"}) != r["sha256"]:
                    raise ValueError("seal")
                made, ko, fid = utc(r["made"]).timestamp(), utc(r["kickoff"]).timestamp(), int(r["fixture"])
                if made >= ko or r["day"] < STARTED["V65"] or r.get("inputs") != "accepted-prices-1" or fid in seen:
                    continue
                state, score = results.of(fid, ko, made, slack)
                seen.add(fid)
                matches.append(dict(id=fid, day=r["day"], state=state, **(measure(np.reshape(r["v65"], (11, 11)), score) if score else {})))
            except BAD:
                bad += 1
    return pairs, matches, bad


def shadow(root, results, arm):
    """V66 or V66 + Bookmakers: the daily decision alone. Previews and the T-120 to T-30 studies never count."""
    base = folder(root)
    where = base / ("decisions" if arm == "V66" else "market_locks")
    pairs, matches, bad = [], [], 0
    for path in sorted(where.glob("*.json")):
        if not DAY.fullmatch(path.stem):
            continue
        try:
            r = read(path, {})
            verify(r)
            issued, states = utc(r["issued"]).timestamp(), {}
            for g in r["games"]:
                states[g["id"]] = state, score = results.of(g["id"], g["ko"], issued)
                matches.append(dict(id=g["id"], day=r["day"], state=state, league=g["league"], **(measure(g["grid"], score) if score else {})))
            if not r["pair"]:
                pairs.append(dict(day=r["day"], state="none", coverage=0.0))
                continue
            ids = r["pair"]["ids"]
            grids = [next(g["grid"] for g in r["games"] if g["id"] == i) for i in ids]
            pairs.append(_pair(_together([states[i] for i in ids]), grids, [states[i][1] for i in ids], r["pair"]["lines"], r["pair"]["coverage"], r["day"]))
        except BAD:
            bad += 1
    return pairs, matches, bad


def common(found, arms):
    """The same settled matches, sealed for the same day by every arm named."""
    keyed = [{(r["id"], r["day"]): r for r in found[a][1] if r["state"] == "finished"} for a in arms]
    keys = sorted(set.intersection(*map(set, keyed)), key=lambda k: (k[1], k[0]))
    out = dict(arms=list(arms), n=len(keys), days=len({d for _, d in keys}))
    if keys:
        rows = [[m[k] for k in keys] for m in keyed]
        out["scores"] = {a: match_table(r, leagues=False) for a, r in zip(arms, rows)}
        out["gain_on_v65"] = {
            a: interval([x["loss"] - y["loss"] for x, y in zip(rows[0], r)], [d for _, d in keys])
            for a, r in zip(arms[1:], rows[1:])
        }
    return out


def build(root, now, current):
    results = Results(root, current)
    today = day(now)
    found = {"V65": official(root, results), "V66": shadow(root, results, "V66"), "V66-M": shadow(root, results, "V66-M")}
    out = dict(started=STARTED, need=NEED, pairs={}, matches={}, records_refused={}, same_days=None)
    names = {r["id"]: r["league"] for r in found["V66"][1]}
    for arm, (pairs, matches, bad) in found.items():
        for r in matches:
            r.setdefault("league", names.get(r["id"]))
        done = [r for r in matches if r["state"] == "finished"]
        out["pairs"][arm] = pair_table(pairs, arm, today)
        out["matches"][arm] = dict(
            match_table(done), sealed=len(matches),
            pending=sum(r["state"] == "pending" for r in matches), void=sum(r["state"] == "void" for r in matches),
        )
        out["records_refused"][arm] = bad
    out["common"] = [common(found, ("V65", "V66")), common(found, ARMS)]
    by = [{r["day"]: r["state"] for r in found[a][0] if r["state"] in ("win", "loss")} for a in ("V65", "V66")]
    both = sorted(set(by[0]) & set(by[1]))
    out["same_days"] = dict(days=len(both), v65=sum(by[0][d] == "win" for d in both), v66=sum(by[1][d] == "win" for d in both))
    out["results_in_dispute"] = sorted(results.conflicts)
    out["enough"] = all(
        out["pairs"][a]["settled"] >= NEED["pairs"] and out["matches"][a]["n"] >= NEED["matches"]
        and out["matches"][a]["days"] >= NEED["days"] for a in ("V65", "V66")
    )
    return out
