"""Single writer. A daily decision and independent research checkpoints. Never reads another selection."""

from datetime import datetime, timedelta
from pathlib import Path
import math
import numpy as np
from v66_data import (
    BAD,
    SYD,
    UTC,
    VERSION,
    VOID,
    FINAL,
    day,
    utc,
    history,
    known,
    freeze_training,
    lists,
    slate,
    save,
    read,
    folder,
    digest,
    valid,
)
from v66_model import Fit, SETTINGS, describe, rank


def evidence(root, f, cut):
    """Auxiliary measurements are for research only. Unknown does not mean no absences."""
    cache = Path(root) / "v47_pro_five" / "v51"
    from v66_evidence import availability

    parts = availability(cache, f, cut)
    lineups = parts.get("lineups")
    for p in cache.glob(f"cache_*/lineup_{f['id']}.json"):
        r = read(p, {})
        try:
            at = utc(r["fetched_at_utc"]).timestamp()
            if at > cut or at >= f["ko"] or lineups and at <= lineups["seen"]:
                continue
            sides = [r["teams"][str(f[k])] for k in ("h", "a")]
            if all(
                len(set(s["ids"])) == len(s["ids"]) == 11
                and all(str(i).isdigit() and int(i) > 0 for i in s["ids"])
                for s in sides
            ):
                lineups = dict(
                    seen=at,
                    source=r.get("source"),
                    formation=[s.get("formation") for s in sides],
                    starters=[s["ids"] for s in sides],
                )
        except BAD:
            continue
    return dict(
        lineups=lineups,
        injuries=parts.get("injuries"),
        missing=["weather"]
        + ([] if parts.get("injuries") else ["injuries", "suspensions"])
        + ([] if lineups else ["confirmed XI"]),
    )


def make(root, fit, fs, stamp, training, forced=None):
    cut = stamp.timestamp()
    games = []
    skip = {}
    for f in sorted(fs, key=lambda x: x["id"]):
        if (
            f["status"] != "NS"
            or not f["seen"] <= cut < f["ko"]
            or cut - f["seen"] > 86400
        ):
            skip[str(f["id"])] = (
                f["status"] if f["status"] != "NS" else "started or stale"
            )
            continue
        if not all(f[t] in fit.hist for t in ("h", "a")):
            skip[str(f["id"])] = "missing team history"
            continue
        games.append(
            dict(
                f,
                **describe(fit.matrix(f)),
                rates=fit.rates(f),
                evidence=fit.evidence(f),
                aux=evidence(root, f, cut),
            )
        )
    pair, board = rank(games)
    if forced:
        pair = rank([f for f in games if f["id"] in forced])[0]
    if pair:
        from v66_evidence import measured

        for g in games:
            if g["id"] in pair["ids"]:
                g["aux"]["measurements"] = [
                    measured(Path(root) / "v47_pro_five" / "v51", fit.hist[t], t, cut)
                    for t in (g["h"], g["a"])
                ]
    return dict(
        version=VERSION,
        settings=SETTINGS,
        training=training,
        created=stamp.isoformat(),
        games=games,
        pair=pair,
        board=board,
        skipped=skip,
        reason=(
            None
            if pair
            else (
                "named pair unavailable"
                if forced
                else "fewer than two eligible disjoint fixtures"
            )
        ),
        exploratory=True,
    )


def verify(rec):
    if not rec or rec.get("sha") != digest(
        {k: v for k, v in rec.items() if k != "sha"}
    ):
        raise ValueError("seal mismatch")
    when = utc(rec["issued"]).timestamp()
    cut = utc(rec["created"]).timestamp()
    for f in rec["games"]:
        q = np.asarray(f["grid"])
        if (
            q.shape != (11, 11)
            or not np.isfinite(q).all()
            or q.min() < 0
            or abs(q.sum() - 1) > 1e-9
        ):
            raise ValueError("grid")
        if not f["seen"] <= cut <= when < f["ko"] or f["day"] != rec["day"]:
            raise ValueError("late")
    if rec["pair"]:
        a, b = [
            next(f for f in rec["games"] if f["id"] == i) for i in rec["pair"]["ids"]
        ]
        if len({a["h"], a["a"], b["h"], b["a"]}) != 4:
            raise ValueError("overlap")
        check = rank([a, b])[0]
        # Python 3.12 changed float summation. Accept either exact reconstruction
        # of this five-term total, never a tolerance on line identities or masses.
        terms = [line[2] for line in check["lines"]]
        sequential = 0.0
        for term in terms:
            sequential += term
        if not any(
            dict(check, coverage=c, miss=1 - c) == rec["pair"]
            for c in (sequential, math.fsum(terms), check["coverage"])
        ):
            raise ValueError("joint ranking")
    return True


def window(stamp, offset, first=None):
    local = stamp.astimezone(SYD)
    if first is not None:
        left = (first - stamp.timestamp()) / 60
        return next((f"T-{n}" for n in (120, 60, 30) if n - 10 < left <= n), None)
    if offset == 0:
        return "midnight" if local.hour == 0 and local.minute < 10 else "late-start"
    if offset == 2 and 18 <= local.hour < 21:
        return "preferred"
    return "preview"


def hold_preview(old, offset, stamp, fs):
    """May the saved preview stay? The price-assisted arm reads the next two days, so those follow every new date
    feed. Later days are written once a day, or when a match of their pair moved, stopped or left the feed."""
    if not old:
        return False
    age = stamp - utc(old["created"])
    if offset <= 2:
        return (
            age < timedelta(hours=3)
            and max(f["seen"] for f in fs) <= utc(old["created"]).timestamp()
        )
    if not old["pair"] or age >= timedelta(hours=24):
        return False
    now = {f["id"]: f for f in fs}
    return all(
        now.get(g["id"], {}).get("status") == "NS"
        and all(now[g["id"]][k] == g[k] for k in ("ko", "h", "a", "l"))
        for g in old["games"]
        if g["id"] in old["pair"]["ids"]
    )


def decide(root, stamp, clock, days=8):
    base = folder(root)
    snapshots, errors = lists(root)
    fixtures = slate(snapshots, stamp.timestamp())
    if not fixtures:
        return dict(state="waiting for raw fixture dates", errors=errors)
    local = stamp.astimezone(SYD)
    fit = None
    written = []
    issues = {}
    for i in range(days):
        d = (local.date() + timedelta(days=i)).isoformat()
        fs = [f for f in fixtures.values() if f["day"] == d]
        if not fs:
            issues[d] = "no date feed or no matches"
            continue
        lock = base / "decisions" / (d + ".json")
        preferred = base / "decisions" / (d + "-preferred.json")
        prior = read(lock)
        kind = window(stamp, i)
        forced = None
        if lock.exists():
            verify(prior)
            if not prior["pair"]:
                continue
            forced = prior["pair"]["ids"]
            first = min(f["ko"] for f in prior["games"] if f["id"] in forced)
            kind = window(stamp, i, first)
            if not kind:
                continue
            fs = [f for f in fs if f["id"] in forced]
        elif not i and preferred.exists():
            named = read(preferred)
            verify(named)
            forced = named["pair"]["ids"] if named["pair"] else None
        path = (
            lock
            if kind in ("midnight", "late-start")
            else base
            / ("previews" if kind == "preview" else "decisions")
            / (d + "-" + kind + ".json")
        )
        if kind == "preview":
            if hold_preview(read(path), i, stamp, fs):
                continue
        elif path.exists():
            continue
        if fit is None:
            obs, counts = history(root, stamp)
            rows = known(obs, stamp.timestamp())
            if not rows:
                return dict(state="no verified training history")
            fit = Fit(rows, stamp.timestamp())
            training = dict(n=len(rows), digest=digest(rows), audit=counts)
        rec = make(root, fit, fs, stamp, training, forced)
        if kind in ("midnight", "late-start") and rec["pair"]:
            freeze_training(root, rows, training["digest"])
        issued = clock()
        if day(issued) != day(stamp) or any(
            f["ko"] <= issued.timestamp() for f in rec["games"]
        ):
            issues[d] = "kickoff or date passed during fit"
            continue
        if not rec["pair"] and (kind == "preferred" or not i):
            issues[d] = rec["reason"]
            save(
                base / "skips" / (d + "-" + kind + ".json"),
                dict(
                    at=issued.isoformat(), reason=rec["reason"], skipped=rec["skipped"]
                ),
            )
            continue
        rec.update(day=d, window=kind, issued=issued.isoformat())
        rec["sha"] = digest(rec)
        verify(rec)
        if save(path, rec, kind != "preview"):
            written.append(path.stem)
    return dict(
        state="scanned",
        written=written,
        issues=issues,
        fixtures=len(fixtures),
        invalid=errors,
    )


def settle(rec, current):
    verify(rec)
    marks = {}
    actual = {}
    for f in rec["games"]:
        i = f["id"]
        r = current.get(i)
        if not r or r["seen"] <= utc(rec["issued"]).timestamp():
            continue
        if r["status"] in VOID or any(r[k] != f[k] for k in ("ko", "h", "a", "l")):
            marks[str(i)] = {
                "state": "void",
                "seen": r["seen"],
                "reason": "identity, start or status changed",
            }
            continue
        if (
            r["status"] not in FINAL
            or r["seen"] < r["ko"] + 5400
            or not valid(*r["score"])
        ):
            continue
        x, y = r["score"]
        s = f"{x}-{y}"
        actual[i] = s
        q = np.array(f["grid"])
        p = q[min(x, 10), min(y, 10)]
        top = [t[0] for t in f["top"]]
        notes = []
        for side, n, mode in zip(("home", "away"), (x, y), map(int, top[0].split("-"))):
            if n != mode:
                notes.append(
                    side + (" underestimated" if n > mode else " overestimated")
                )
        if x == y and f["wdl"][1] < max(f["wdl"]):
            notes.append("unexpected draw")
        if x + y >= 5:
            notes.append("high total")
        if x * y == 0 and f["btts"] > 0.5:
            notes.append("unexpected clean sheet")
        marks[str(i)] = dict(
            state="finished",
            score=s,
            seen=r["seen"],
            exact=s == top[0],
            five=s in top,
            log_loss=-math.log(max(1e-300, p)),
            brier=float(1 - 2 * p + (q * q).sum()),
            notes=notes,
        )
    result = dict(source_sha=rec["sha"], matches=marks, state="pending")
    pair = rec["pair"]
    if pair:
        ids = pair["ids"]
        if any(marks.get(str(i), {}).get("state") == "void" for i in ids):
            result.update(state="void")
        elif all(i in actual for i in ids):
            scores = [actual[i] for i in ids]
            hit = any(line[:2] == scores for line in pair["lines"])
            apart = all(
                any(line[j] == s for line in pair["lines"])
                for j, s in enumerate(scores)
            )
            if max(int(v) for s in scores for v in s.split("-")) < 10:
                from v66_model import LABELS

                grids = [
                    np.array(next(g for g in rec["games"] if g["id"] == i)["grid"])[
                        :10, :10
                    ].ravel()
                    for i in ids
                ]
                products = np.outer(*grids).ravel()
                pos = 100 * LABELS.index(scores[0]) + LABELS.index(scores[1])
                result["rank"] = (
                    1
                    + int((products > products[pos]).sum())
                    + int((products[:pos] == products[pos]).sum())
                )
            result.update(
                state="win" if hit else "loss",
                actual=scores,
                review=(
                    "both on same line"
                    if hit
                    else "both on different lines" if apart else "outside top five"
                ),
            )
    return result
