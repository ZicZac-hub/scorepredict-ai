"""Price-assisted shadow arm. Reads sealed football grids and raw prices only."""

from collections import Counter
from datetime import datetime, timedelta
import math
from pathlib import Path
import numpy as np
import v62_prices
from v66_data import SYD, UTC, utc, day, folder, read, save, digest, lists, slate
from v66_model import rank, LABELS
from v66_live import verify, settle

VERSION = "V66-M.2"
STUDY = Path(__file__).resolve().parent / "research/v66/market_share.json"
EVEN = 0.5  # only when the study is not there


def mixed(grid, probabilities, share):
    """V66's grid with ``share`` of its mass on the quoted scores spread as the bookmakers' prices say.
    A score nobody quotes keeps its football chance: unquoted is not impossible."""
    q = np.asarray(grid, dtype=float).copy()
    mass = math.fsum(float(q[s]) for s in probabilities)
    total = math.fsum(probabilities.values())
    for s, p in probabilities.items():
        q[s] = (1 - share) * q[s] + share * mass * p / total
    return q, mass


def share_for(root, day):
    """The weight of the prices for one match day, learned from results known before it.

    It starts from the study of finished matches in research/v66 and adds every match this arm has itself locked and
    seen settled on an earlier day. Each match counts once. The share with the lowest total log loss is used."""
    study = read(STUDY, {})
    if not study.get("shares"):
        return EVEN, dict(study=0, own=0)
    shares = np.array([float(w) for w in study["shares"]])
    total = np.array([r["log_loss"] * study["matches"] for r in study["shares"].values()])
    base, own = folder(root), 0
    for path in sorted((base / "market_results").glob("*.json")):
        if not study["last"] < path.stem < day:  # the study already holds the matches up to its last day
            continue
        rec, grade = read(base / "market_locks" / path.name, {}), read(path, {})
        if not rec or grade.get("source_sha") != rec.get("sha"):
            continue
        verify(rec)
        for g in rec["games"]:
            got = grade["matches"].get(str(g["id"]), {})
            if got.get("state") != "finished":
                continue
            cell = tuple(min(10, int(x)) for x in got["score"].split("-"))
            quoted = {tuple(map(int, s.split("-"))): p for s, p in g["prices"]["probabilities"].items()}
            football = float(np.asarray(g["football_grid"], float)[cell])
            priced = float(mixed(g["football_grid"], quoted, 1)[0][cell])
            total -= np.log(np.maximum(1e-12, (1 - shares) * football + shares * priced))
            own += 1
    return float(shares[int(np.argmin(total))]), dict(study=study["matches"], own=own, study_sha=digest(study))


def with_prices(game, ev, share=EVEN):
    consensus = v62_prices.consensus(ev)
    if not consensus:
        return None
    # Compare like for like. Never interpret an unquoted score as impossible.
    quoted = {
        s: p for s, p in consensus["probs"].items() if 0 <= s[0] < 10 and 0 <= s[1] < 10
    }
    if not quoted:
        return None
    q, mass = mixed(game["grid"], quoted, share)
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
    share, learned = share_for(root, rec["day"])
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
        leg = with_prices(g, ev, share)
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
        share=share,
        share_from=learned,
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

            # A fresh receipt, another rule or another weight creates a revision. Unchanged prices do not
            # create duplicate picks.
            def signature(item):
                return item.get("version"), item.get("share"), item.get("football_sha"), [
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
