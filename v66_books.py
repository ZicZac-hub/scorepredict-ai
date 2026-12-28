"""Price-assisted shadow arm. Reads sealed football grids and raw prices only."""

from collections import Counter
from datetime import datetime, timedelta
import math
import numpy as np
import v62_prices
from v66_data import SYD, UTC, utc, day, folder, read, save, digest, lists, slate
from v66_model import rank, LABELS
from v66_live import verify, settle

VERSION = "V66-M.1"
SHARE = 0.5


def with_prices(game, ev):
    consensus = v62_prices.consensus(ev)
    if not consensus:
        return None
    # Compare like for like. Never interpret an unquoted score as impossible.
    quoted = {
        s: p for s, p in consensus["probs"].items() if 0 <= s[0] < 10 and 0 <= s[1] < 10
    }
    if not quoted:
        return None
    q = np.asarray(game["grid"], dtype=float).copy()
    mass = math.fsum(float(q[s]) for s in quoted)
    denom = math.fsum(quoted.values())
    for s, p in quoted.items():
        q[s] = (1 - SHARE) * q[s] + SHARE * mass * p / denom
    i, j = np.indices(q.shape)
    order = np.argsort(-q[:10, :10].ravel(), kind="stable")[:5]
    item = {
        k: game[k]
        for k in (
            "id",
            "ko",
            "h",
            "a",
            "day",
            "home",
            "away",
            "league",
            "l",
            "seen",
            "rates",
        )
    }
    return dict(
        item,
        grid=q.tolist(),
        football_grid=game["grid"],
        top=[[LABELS[x], float(q[x // 10, x % 10])] for x in order],
        wdl=[float(q[m].sum()) for m in (i > j, i == j, i < j)],
        btts=float(q[1:, 1:].sum()),
        prices=dict(
            check=v62_prices.view(ev),
            sha=v62_prices.digest(ev),
            accepted=consensus["bookmakers"],
            lists={
                k: {f"{x}-{y}": p for (x, y), p in b["prices"].items()}
                for k, b in ev["books"].items()
            },
            probabilities={f"{x}-{y}": p for (x, y), p in quoted.items()},
            quoted_mass=mass,
        ),
    )


def build(root, rec, now, fixtures, clock):
    verify(rec)
    if utc(rec["issued"]) > now:
        return None, {"future source": 1}
    reasons = Counter()
    games = []
    for g in rec["games"]:
        current = fixtures.get(g["id"])
        if (
            not current
            or current["status"] != "NS"
            or g["ko"] <= now.timestamp()
            or now.timestamp() - current["seen"] > 86400
            or any(g[k] != current[k] for k in ("ko", "h", "a", "l"))
        ):
            reasons["started, stale or changed"] += 1
            continue
        ev = v62_prices.for_fixture(
            root,
            dict(fixture_id=g["id"], kickoff_utc=datetime.fromtimestamp(g["ko"], UTC)),
            now,
        )
        leg = with_prices(g, ev)
        if leg is not None:
            games.append(leg)
        else:
            reasons[ev["state"]] += 1
    pair, board = rank(games)
    if not pair:
        return None, dict(reasons, eligible=len(games))
    issued = clock()
    if day(issued) != day(now) or any(
        issued.timestamp() >= g["ko"] or issued > utc(g["prices"]["check"]["expires"])
        for g in games
    ):
        return None, {"expired during calculation": 1}
    r = dict(
        version=VERSION,
        day=rec["day"],
        window=(
            "preview"
            if rec["day"] != day(now)
            else (
                "midnight"
                if now.astimezone(SYD).hour == 0 and now.minute < 10
                else "late-start"
            )
        ),
        created=now.isoformat(),
        issued=issued.isoformat(),
        football_sha=rec["sha"],
        football_cut=rec["created"],
        training=rec["training"],
        share=SHARE,
        games=games,
        board=board,
        pair=pair,
        skipped=dict(reasons),
        exploratory=True,
    )
    r["sha"] = digest(r)
    verify(r)
    return r, dict(reasons, eligible=len(games))


def tick(root, now, clock):
    base = folder(root)
    fixtures = slate(lists(root)[0], now.timestamp())
    report = {}
    for offset in (0, 1, 2):
        d = str(now.astimezone(SYD).date() + timedelta(days=offset))
        lock = base / "market_locks" / (d + ".json")
        if lock.exists():
            verify(read(lock))
            report[d] = {"state": "locked"}
            continue
        source = (
            read(base / "decisions" / (d + ".json"))
            if not offset
            else read(base / "previews" / (d + "-preview.json"))
        )
        if not source:
            report[d] = {"state": "waiting for football grids"}
            continue
        r, why = build(root, source, now, fixtures, clock)
        report[d] = {"state": "waiting for two priced fixtures", "checks": why}
        if r:
            path = base / "market_previews" / lock.name if offset else lock
            old = read(path, {})

            # A fresh receipt creates a revision. Unchanged prices do not create duplicate picks.
            def signature(item):
                return item.get("football_sha"), [
                    (g["id"], g["prices"]["sha"]) for g in item.get("games", [])
                ]

            if not offset or signature(r) != signature(old):
                save(path, r, not offset)
            report[d].update(
                state="preview" if offset else "locked", sha=read(path)["sha"]
            )
    save(
        base / "market_status.json",
        dict(at=now.isoformat(), version=VERSION, days=report),
    )
    return report


def grade(root, fixtures):
    base = folder(root)
    count = 0
    for p in sorted((base / "market_locks").glob("*.json")):
        rec = read(p)
        verify(rec)
        graded = settle(rec, fixtures)
        dest = base / "market_results" / p.name
        old = read(dest, {})
        if old.get("source_sha") == rec["sha"]:
            if old["state"] != "pending":
                continue
            graded["matches"] = {**old["matches"], **graded["matches"]}
        if graded != old:
            save(
                base / "market_grades" / p.stem / (digest(graded) + ".json"),
                graded,
                True,
            )
            save(dest, graded)
        count += 1
    return count
