"""Extra tasks on the existing ten-agent queue, plus the data worker's bounded collection hook."""

from datetime import datetime
from pathlib import Path
import math
import numpy as np
from v66_data import (
    BAD,
    SYD,
    VERSION,
    UTC,
    utc,
    day,
    folder,
    lists,
    slate,
    read,
    save,
    collect,
    digest,
    history,
    known,
    frozen_training,
)
from v66_live import decide, verify, settle
from v66_model import Fit, LABELS, fold


def reproduce(rec):
    verify(rec)
    if not rec["pair"]:
        return False
    a, b = [next(g for g in rec["games"] if g["id"] == i) for i in rec["pair"]["ids"]]

    def marginal(mu):
        return [math.exp(-mu) * mu**n / math.factorial(n) for n in range(10)]

    def grid(g):
        u, v = [marginal(r["mu"]) for r in g["rates"]]
        q = [x * y for x in u for y in v]
        if not np.allclose(
            q, np.array(g["grid"])[:10, :10].ravel(), rtol=1e-10, atol=1e-15
        ):
            raise ValueError("independent grid disagreement")
        return q

    p, q = grid(a), grid(b)
    five = sorted((-x * y, i, j) for i, x in enumerate(p) for j, y in enumerate(q))[:5]
    for (neg, i, j), (s, t, prob) in zip(five, rec["pair"]["lines"]):
        if [LABELS[i], LABELS[j]] != [s, t] or abs(neg + prob) > 1e-10:
            raise ValueError("independent lines disagree")
    return True


def scorecard(base):
    windows = {}
    for p in sorted((base / "decisions").glob("*.json")):
        rec = read(p)
        verify(rec)
        if rec["window"] == "preferred":
            continue
        r = read(base / "results" / p.name, {})
        if r.get("source_sha") != rec["sha"]:
            r = {}
        box = windows.setdefault(
            rec["window"],
            dict(
                win=0,
                loss=0,
                pending=0,
                void=0,
                expected=0,
                matches=0,
                exact=0,
                top5=0,
                loss_sum=0,
                brier_sum=0,
                top_expected=0,
            ),
        )
        state = r.get("state", "pending")
        box[state] += 1
        if state in ("win", "loss"):
            box["expected"] += rec["pair"]["coverage"]
        for f in rec["games"]:
            m = r.get("matches", {}).get(str(f["id"]), {})
            if m.get("state") != "finished":
                continue
            box["matches"] += 1
            box["exact"] += m["exact"]
            box["top5"] += m["five"]
            box["loss_sum"] += m["log_loss"]
            box["brier_sum"] += m["brier"]
            box["top_expected"] += f["top"][0][1]
    for box in windows.values():
        n = box["matches"]
        if n:
            box.update(
                log_loss=box["loss_sum"] / n,
                brier=box["brier_sum"] / n,
                calibration_gap=(box["top_expected"] - box["exact"]) / n,
            )
    return windows


def audit(root, now):
    base = folder(root)
    current = slate(lists(root)[0], now.timestamp())
    checked = finished = 0
    for p in sorted((base / "decisions").glob("*.json")):
        rec = read(p)
        if rec["window"] == "preferred":
            continue
        checked += reproduce(rec)
        r = settle(rec, current)
        old = read(base / "results" / p.name, {})
        if old.get("source_sha") == rec["sha"]:
            r["matches"] = {**old["matches"], **r["matches"]}
            if r["state"] == "pending" and old["state"] != "pending":
                r = {**old, "matches": r["matches"]}
        if old != r:
            save(base / "grades" / p.stem / (digest(r) + ".json"), r, True)
            save(base / "results" / p.name, r)
        finished += r["state"] in ("win", "loss")
    from v66_books import grade

    market_checked = grade(root, current)
    table = scorecard(base)
    save(base / "accuracy.json", table)
    # Compared only here, after every arm is sealed. No forecaster reads this file.
    from v66_scoreboard import build

    board = build(Path(root), now, current)
    save(base / "scoreboard.json", board)
    return dict(
        checked=checked,
        settled=finished,
        windows=list(table),
        market_checked=market_checked,
        compared=board["common"][0]["n"],
        refused=sum(board["records_refused"].values()),
    )


def market(root, now, rec):
    """Only after a seal. Stored separately and never read by the predictor."""
    if not rec or not rec["pair"] or utc(rec["issued"]) >= now:
        return dict(state="awaiting lock")
    verify(rec)
    import v62_prices

    rows = {}
    for f in rec["games"]:
        if f["id"] not in rec["pair"]["ids"]:
            continue
        fixture = dict(
            fixture_id=str(f["id"]),
            home_team_id=str(f["h"]),
            away_team_id=str(f["a"]),
            kickoff_utc=datetime.fromtimestamp(f["ko"], UTC).isoformat(),
            home_team=f["home"],
            away_team=f["away"],
        )
        market = v62_prices.consensus(
            v62_prices.for_fixture(root, fixture, utc(rec["created"]))
        )
        if market:
            rows[str(f["id"])] = [
                [s, p, market["probs"].get(tuple(map(int, s.split("-"))))]
                for s, p in f["top"]
            ]
    if rows:
        save(
            folder(root) / "comparisons" / (rec["sha"] + ".json"),
            dict(locked=rec["sha"], checked=now.isoformat(), rows=rows),
            True,
        )
    return dict(
        compared=len(rows), state="post-lock" if rows else "no comparable prices"
    )


def evaluate(ctx):
    root, agent, now = ctx.root, ctx.agent, ctx.now
    base = folder(root)
    if agent == "zz-data":
        source, errors = lists(root)
        return dict(
            raw_dates=len(set(r[1] for r in source)),
            fixtures=len(slate(source, now.timestamp())),
            errors=errors,
            collector=read(base / "collection.json"),
        )
    if agent == "zz-pairs":
        return decide(root, now, lambda: now if ctx.o.fixed else datetime.now(UTC))
    if agent == "zz-audit":
        return audit(root, now)
    lock = base / "decisions" / (day(now) + ".json")
    rec = read(lock)
    if rec:
        verify(rec)
    if agent == "zz-update":
        last = read(base / "collection.json", {})
        return dict(
            locked=bool(rec),
            source=last.get("state", "waiting"),
            last_collection=last.get("at"),
            errors=last.get("error"),
            latest_skip=read(base / "skips" / (day(now) + "-late-start.json")),
        )
    if agent == "zz-market":
        from v66_books import tick

        report = tick(root, now, lambda: now if ctx.o.fixed else datetime.now(UTC))
        return dict(market(root, now, rec), priced_days=report)
    if agent == "zz-design":
        from v66_site import view

        card = view(root, day(now))
        return dict(
            available=bool(card),
            visible_lines=len(card["pair"]["lines"]) if card and card["pair"] else 0,
        )
    if not rec or not rec["pair"]:
        return dict(state="awaiting daily lock")
    games = [g for g in rec["games"] if g["id"] in rec["pair"]["ids"]]
    if agent == "zz-news":
        from v66_live import evidence

        updates = {
            str(g["id"]): evidence(root, g, min(g["ko"] - 1, now.timestamp()))
            for g in games
        }
        save(base / "news" / lock.name, updates)
        return dict(
            confirmed=sum(bool(u["lineups"]) for u in updates.values()),
            missing=[u["missing"] for u in updates.values()],
        )
    if agent == "zz-critic":
        lines = rec["pair"]["lines"]
        risks = [
            dict(
                unique=len({l[i] for l in lines}),
                all_fail_if_missing=sorted({l[i] for l in lines}),
                alternatives=[s for s, p in g["top"] if s not in {l[i] for l in lines}],
            )
            for i, g in enumerate(games)
        ]
        return dict(risks=risks, miss=rec["pair"]["miss"])
    at = utc(rec["created"])
    training = frozen_training(root, rec["training"])
    if training is None:
        obs, _ = history(root, at)
        training = known(obs, at.timestamp())
    if digest(training) != rec["training"]["digest"]:
        raise ValueError("source revision, replay requires original checkout")
    mode = (
        "retrospective replay"
        if any(now.timestamp() >= g["ko"] for g in games)
        else "pre-match research"
    )
    if agent == "zz-scores":
        model = Fit(training, at.timestamp(), True)
        grids = [fold(model.matrix(g)).tolist() for g in games]
        save(
            base / "challengers" / lock.name,
            dict(
                source=rec["sha"], mode=mode, model="E", grids=grids, at=now.isoformat()
            ),
            True,
        )
        return dict(
            model="E",
            mode=mode,
            grids=len(grids),
            training=len(training),
            calibration=scorecard(base).get("midnight", {}).get("calibration_gap"),
        )
    if agent == "zz-tactics":
        fit = Fit(training, at.timestamp())
        if not fit.half:
            return dict(state="no half-time data")
        grids = [fold(fit.matrix(g, "F")).tolist() for g in games]
        save(
            base / "tactics" / lock.name,
            dict(
                source=rec["sha"], mode=mode, model="F", grids=grids, at=now.isoformat()
            ),
            True,
        )
        return dict(halftimes=fit.half[0], grids=len(grids), mode=mode)
    raise ValueError("unknown agent")


def summary(agent, detail):
    """Render the outcome without publishing a truncated Python dictionary."""
    if agent == "zz-market":
        live = sum(
            x["state"] in ("locked", "preview") for x in detail["priced_days"].values()
        )
        return f"{live} price-assisted dates · {detail.get('compared',0)} independent legs compared"
    if detail.get("state") and detail["state"] != "scanned":
        return detail["state"]
    if agent == "zz-data":
        return f"{detail['fixtures']} fixtures across {detail['raw_dates']} dates · {len(detail['errors'])} invalid sources"
    if agent == "zz-pairs":
        return f"{detail['fixtures']} fixtures checked · {len(detail['written'])} updates · {len(detail['issues'])} dates need review"
    if agent == "zz-update":
        return f"Daily lock {'saved' if detail['locked'] else 'pending'} · collection {'failed' if detail['errors'] else detail['source']}"
    if agent == "zz-scores":
        return f"{detail['grids']} time-weighted grids · {detail['training']} matches"
    if agent == "zz-tactics":
        return f"{detail['grids']} match-state grids · {detail['halftimes']} half-time records"
    if agent == "zz-news":
        return f"{detail['confirmed']} confirmed team sheets"
    if agent == "zz-design":
        return f"{detail['visible_lines']} lines available on the match card"
    if agent == "zz-critic":
        return f"{detail['miss']:.1%} estimated miss risk"
    if agent == "zz-audit":
        return f"{detail['checked']} locks reviewed · {detail['settled']} settled"
    return "See the dated research receipt"


STALE, GONE = 15, 180  # minutes after the time a report was due


def worker_status(root, agent, now):
    """What the saved records prove about one worker's V66 task. Being scheduled proves nothing.

    Running       the queue holds this task with a lease that has not ended
    Successful    the last run finished and the next is not overdue
    Failed        the last run stopped on an error, or its report does not hold together
    Stale         the next report is more than 15 minutes late
    Disconnected  no report at all, or none for three hours after one was due
    """
    base = Path(root) / "zz_agents"
    item = read(folder(root) / "agents" / (agent + ".json"), {})
    out = dict(status="Disconnected", text="No report has arrived", last=None, due=None)
    try:
        if item:
            last = utc(item["last_success"]) if item.get("last_success") else None
            at, due = utc(item["at"]), utc(item["next"])
            late = (now - due).total_seconds() / 60
            out.update(last=last, due=due)
            if item.get("error"):
                out.update(status="Failed", text=item["error"])
            elif not item.get("work") or last != at or at > now or at >= due:
                out.update(status="Failed", text="The report does not hold together")
            else:
                out.update(status="Successful", text=summary(agent, item["work"]))
            if late > GONE:
                out.update(status="Disconnected", text="No report since " + at.astimezone(SYD).strftime("%d %b %H:%M"))
            elif late > STALE and out["status"] == "Successful":
                out.update(status="Stale", text=f"Report {late:.0f} minutes late. Last: " + out["text"])
        open_tasks = (read(base / "queue.json", {}) or {}).get("open", [])
        if any(t["agent"] == agent and t["kind"] == "v66" and t["status"] == "running" and utc(t["lease_until"]) > now for t in open_tasks):
            out.update(status="Running")
    except (*BAD, AttributeError):
        out.update(status="Failed", text="The report does not hold together")
    return out


def task(ctx):
    from zz_agent_tools import SCHEDULE

    period = next(m for a, k, m, *_ in SCHEDULE if k == "v66" and a == ctx.agent)
    base = folder(ctx.root)
    path = base / "agents" / (ctx.agent + ".json")
    prev = read(path, {})
    report = dict(
        version=VERSION,
        agent=ctx.agent,
        at=ctx.now.isoformat(),
        next=datetime.fromtimestamp(
            (int(ctx.now.timestamp() // 60) // period + 1) * period * 60, UTC
        ).isoformat(),
    )
    try:
        detail = evaluate(ctx)
        report.update(work=detail, last_success=report["at"])
    except Exception as exc:
        save(
            path,
            dict(
                report, error=type(exc).__name__, last_success=prev.get("last_success")
            ),
        )
        raise
    save(path, report)
    return dict(
        summary="V66 shadow · " + summary(ctx.agent, detail),
        metrics=dict(research_only=True, live_change=False, **detail),
    )
