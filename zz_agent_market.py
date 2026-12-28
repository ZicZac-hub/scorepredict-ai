"""zz-market: where the prices of the followed matches came from and where they went.

It reads the stored price answers only and asks no provider. The live loop keeps collecting inside its own request
limits. For fixed moments before kickoff it takes the newest answer that had arrived by then, or says that there was
none: an earlier price is never made up from a later one. Margins are removed (Shin's method), and each moment shows
how many bookmakers stood behind it, how far they were apart and how old their prices were. What arrives after a lock
is marked as such and is for the audit only.

Prices moved nothing in V65's tests once the latest consensus was known (``research/v65/REPORT.md``), so the weight
of movement is zero. The pricing block compares a real quoted price with the model. It is no advice and no promise.
"""
from datetime import timedelta
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v53_market as books_of
import v64_data as data
import v64_model as M
import v64_worker
import v65_model as X
import zz_agent_v65 as shared
from zz_agent_tools import DIR, read, utc, write

VERSION = "zz-market-1"
MOMENTS = (("48 h", 2880), ("24 h", 1440), ("12 h", 720), ("6 h", 360), ("3 h", 180), ("120 min", 120), ("60 min", 60), ("30 min", 30))
OLD = timedelta(hours=8)                        # an answer older than this at its moment is shown as stale
TURN = .005                                     # half a percentage point: smaller steps are noise, not a turn
METHOD = "shin"


def answers(root, fixture):
    """[(received, answer)] of one match, oldest first, for this kickoff only."""
    out, kickoff = [], utc(fixture["kickoff_utc"])
    for path in sorted((Path(root) / V.OUT_NAME / "odds" / str(fixture["fixture_id"])).glob("*.json")):
        rec = read(path)
        try:
            body = {k: v for k, v in rec.items() if k != "record_sha256"}
            quotes = rec["correct_score_market_quotes"]
            if V.digest(body) == rec["record_sha256"] and quotes and all(abs(utc(q["kickoff_utc"]) - kickoff) <= timedelta(minutes=5) for q in quotes):
                out.append((utc(rec["observed_at_utc"]), rec))
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return sorted(out, key=lambda r: r[0])


def _tables(rec):
    """{market: {bookmaker: {outcome: raw price}}} of one stored answer."""
    out = {"exact scores": {}, "win/draw/win": {}, "both teams to score": {}, "handicap": {}}
    for q in rec["correct_score_market_quotes"]:
        if not q.get("suspended"):
            out["exact scores"].setdefault(q["bookmaker"], {})[tuple(q["score"])] = float(q["decimal_odds"])
    for book, kinds in (rec.get("other_markets") or {}).items():
        low = {k: {str(a).casefold(): b for a, b in (v.get("prices") or {}).items()} for k, v in kinds.items()}
        if all(k in low.get("1x2", {}) for k in ("home", "draw", "away")):
            out["win/draw/win"][book] = {k: low["1x2"][k] for k in ("home", "draw", "away")}
        if all(k in low.get("btts", {}) for k in ("yes", "no")):
            out["both teams to score"][book] = {k: low["btts"][k] for k in ("yes", "no")}
        for line in ("1.5", "2.5", "3.5", "4.5"):
            pair = {side: low.get("over_under", {}).get(f"{side} {line}") for side in ("over", "under")}
            if all(pair.values()):
                out.setdefault(f"goals {line}", {})[book] = pair
    for book, entry in (rec.get("handicap_markets") or {}).items():
        got = _handicap(entry.get("prices") or {})
        if got:
            out["handicap"][book] = got
    return {k: v for k, v in out.items() if v}


def _handicap(prices):
    """The home side's line nearest to an even price, with both sides' prices, or None.

    A provider may label the away side with the home line ("Away -0.5") or with its own ("Away +0.5"). The pairing
    whose two prices carry an ordinary bookmaker's margin is the right one. If both could be, the line is left out."""
    home, away = {}, {}
    for label, price in prices.items():
        try:
            side, line = str(label).split()
            {"home": home, "away": away}[side.casefold()][float(line)] = float(price)
        except (ValueError, KeyError):
            continue
    found = {}
    for line, price in home.items():
        fits = {away[k] for k in {line, -line} if k in away and 1 < 1/price + 1/away[k] < 1.15}
        if len(fits) == 1:
            found[line] = {"home": price, "away": fits.pop()}
    if not found:
        return None
    line = min(found, key=lambda k: (abs(found[k]["home"] - found[k]["away"]), k))
    return {**found[line], "line": line}


def _updated(rec):
    times = [q.get("updated_at_utc") for q in rec["correct_score_market_quotes"]]
    times += [e.get("update_utc") for kinds in (rec.get("other_markets") or {}).values() for e in kinds.values()]
    times = [utc(t) for t in times if t]
    return (min(times), max(times)) if times else (None, None)


def snapshot(rec, at):
    """One moment: fair chances per market with bookmakers, margin, distance between them and age of the prices."""
    out, (oldest, newest) = {}, _updated(rec)
    for name, table in _tables(rec).items():
        fair, margin, lines = [], [], []
        for prices in table.values():
            raw = {k: v for k, v in prices.items() if k != "line"}
            p = M.fair(raw, METHOD)
            if p:
                fair.append(p)
                margin.append(sum(1/x for x in raw.values()) - 1)
                lines.append(prices.get("line"))
        if not fair:
            continue
        row = {"bookmakers": len(fair), "margin": round(float(np.mean(margin)), 4)}
        if name == "exact scores":
            common = sorted({k for p in fair for k in p}, key=lambda s: -np.median([p.get(s, 0) for p in fair]))[:5]
            row["fair"] = {f"{h}-{a}": round(float(np.median([p.get((h, a), 0) for p in fair])), 4) for h, a in common}
            row["apart"] = round(max(max(p.get(s, 0) for p in fair) - min(p.get(s, 0) for p in fair) for s in common), 4)
        elif name == "handicap":
            main = max(set(lines), key=lines.count)
            same = [p for p, line in zip(fair, lines) if line == main]
            row.update(line=main, bookmakers=len(same), fair={"home": round(float(np.median([p["home"] for p in same])), 4)},
                       apart=round(max(p["home"] for p in same) - min(p["home"] for p in same), 4))
        else:
            row["fair"] = {k: round(float(np.median([p[k] for p in fair])), 4) for k in fair[0]}
            row["apart"] = round(max(max(p[k] for p in fair) - min(p[k] for p in fair) for k in fair[0]), 4)
        out[name] = row
    seen = utc(rec["observed_at_utc"])
    return {"received": seen.isoformat(), "stale": at - seen > OLD, "minutes_old": round((at - seen).total_seconds()/60),
            "oldest_update": oldest and oldest.isoformat(), "newest_update": newest and newest.isoformat(), "markets": out}


def history(root, fixture, now, cutoff=None, lineup_at=None):
    """The whole price story of one match as known at ``now``."""
    found, kickoff = answers(root, fixture), utc(fixture["kickoff_utc"])
    found = [(seen, rec) for seen, rec in found if seen <= now]
    out = {"fixture_id": str(fixture["fixture_id"]), "match": f"{fixture['home_team']} v {fixture['away_team']}", "kickoff": kickoff.isoformat(),
           "answers": len(found), "moments": {}, "missing": {}}
    if not found:
        return {**out, "note": "no stored price answer for this kickoff"}
    out["moments"]["first stored"] = snapshot(found[0][1], found[0][0])
    for name, minutes in MOMENTS:
        at = kickoff - timedelta(minutes=minutes)
        if at > now:
            out["missing"][name] = "not reached yet"
            continue
        by = [rec for seen, rec in found if seen <= at]
        if not by:
            out["missing"][name] = "no price had been stored by then"
            continue
        out["moments"][name] = {**snapshot(by[-1], at), **({"after_lock": True} if cutoff and at > utc(cutoff) else {})}
    out["moments"]["latest"] = {**snapshot(found[-1][1], now), **({"after_lock": True} if cutoff and found[-1][0] > utc(cutoff) else {})}
    out["movement"] = movement(found, cutoff, lineup_at)
    return out


def movement(found, cutoff=None, lineup_at=None):
    """Direction, size, turns and the step around a line-up for the home, draw and away chance and over 2.5 goals."""
    series = {}
    for seen, rec in found:
        if cutoff and seen > utc(cutoff):
            continue                                    # after a lock: audit only, in the moments above
        markets = snapshot(rec, seen)["markets"]
        for key, market, side in (("home", "win/draw/win", "home"), ("draw", "win/draw/win", "draw"), ("away", "win/draw/win", "away"), ("over 2.5", "goals 2.5", "over")):
            if market in markets:
                series.setdefault(key, []).append((seen, markets[market]["fair"][side]))
    out = {}
    for key, rows in series.items():
        steps, last = [], rows[0][1]
        for _, p in rows[1:]:
            if abs(p - last) >= TURN:
                steps.append(1 if p > last else -1)
                last = p
        row = {"from": rows[0][1], "to": rows[-1][1], "change": round(rows[-1][1] - rows[0][1], 4), "answers": len(rows),
               "turns": sum(a != b for a, b in zip(steps, steps[1:])), "direction": "up" if rows[-1][1] - rows[0][1] >= TURN else "down" if rows[0][1] - rows[-1][1] >= TURN else "level"}
        if lineup_at:
            before, after = [p for t, p in rows if t <= utc(lineup_at)], [p for t, p in rows if t > utc(lineup_at)]
            row["around_lineup"] = round(after[0] - before[-1], 4) if before and after else None
        out[key] = row
    return out


def price_grid(root, fixture, now, settings):
    """The exact-score grid from the accepted prices alone, by V64's method, or None."""
    got = data.prices_at(root, fixture, now)
    if not got["scores"]:
        return None
    offered = data.offers(got["books"], settings["margin_method"])
    rates = M.market_rates(offered, settings["shape"]) if offered else None
    return M.score_grid(got["scores"], settings["margin_method"], settings["shape"], rates)


def pricing(root, item, now):
    """What one real bookmaker would pay for each line, next to the fair market estimate and the engine's chance.

    The two correct-score prices of the same bookmaker are multiplied: bookmakers need not accept that double."""
    tables = []
    for f in item["fixtures"]:
        got = [(seen, rec) for seen, rec in answers(root, f) if seen <= now]
        if not got:
            return None
        tables.append((got[-1][0], _tables(got[-1][1]).get("exact scores") or {}))
    shared_books, rows = sorted(set(tables[0][1]) & set(tables[1][1])), []
    qa, qb = (X.grid(q) for q in item["grids"])
    for a, b in item["lines"]:
        x, y = (tuple(int(n) for n in s.split("-")) for s in (a, b))
        offers = [(tables[0][1][k][x]*tables[1][1][k][y], k) for k in shared_books if x in tables[0][1][k] and y in tables[1][1][k]]
        fair = []
        for k in shared_books:
            p, q = M.fair(tables[0][1][k], METHOD), M.fair(tables[1][1][k], METHOD)
            if p and q and x in p and y in q:
                fair.append(p[x]*q[y])
        chance = float(qa[x]*qb[y])
        rows.append({"line": [a, b], "best_price": round(max(offers)[0], 2) if offers else None, "bookmaker": max(offers)[1] if offers else None,
                     "market_estimate": round(float(np.median(fair)), 5) if fair else None, "engine_chance": round(chance, 5),
                     "difference": round(chance - float(np.median(fair)), 5) if fair else None, "bookmakers": len(fair),
                     "spread_of_estimates": round(max(fair) - min(fair), 5) if fair else None})
    return {"received": [t.isoformat() for t, _ in tables], "lines": rows, "note": "research only. A difference is mostly noise and margin, not a promise of profit"}


def task(ctx):
    root, now = ctx.root, ctx.now
    folder, settings = shared.folder(root) / "market", v64_worker.weights(root)
    open_sets = shared.sets(root, now)
    cut = {str(f["fixture_id"]): s["cutoff"] for s in open_sets if s["locked"] for f in s["fixtures"]}
    rows, thin = [], []
    for why, f in shared.watched(root, now):
        fid = str(f["fixture_id"])
        import v51_sources as S
        lineup = (S.latest_part(root, fid, "lineups", now) or {})
        story = history(root, f, now, cut.get(fid), lineup.get("seen_at_utc") if lineup.get("teams") else None)
        path = folder / f"{fid}.json"
        if (read(path) or {}).get("story") != story:
            write(path, {"version": VERSION, "why": why, "written_at": now.isoformat(), "story": story})
        rows.append({"match": story["match"], "answers": story["answers"], "moments": len([m for m in story["moments"] if m not in ("first stored", "latest")]),
                     "home": (story.get("movement") or {}).get("home", {}).get("change")})
        if not story["answers"]:
            thin.append(story["match"])
    views, prices = {}, []
    for s in open_sets:
        at = utc(s["cutoff"]) if s["locked"] else now
        grids = [price_grid(root, f, at, settings) for f in s["fixtures"]]
        if all(q is not None for q in grids):
            views[f"{s['day']}_{s['track']}"] = {"set_sha256": s["sha256"], "any_line": round(shared.coverage(grids, s["lines"]), 5)}
        got = pricing(root, s, at)
        if got:
            prices.append({"day": s["day"], "track": s["track"], **got})
    if prices:
        write(folder / "pricing.json", {"version": VERSION, "written_at": now.isoformat(), "sets": prices})
    for old in folder.glob("[0-9]*.json"):
        if utc(((read(old) or {}).get("story") or {}).get("kickoff") or now) < now - timedelta(days=3):
            old.unlink()                             # rebuilt from the stored answers whenever it is wanted again
    moved = [f"{r['match']}: home {r['home']:+.1%}" for r in rows if r["home"] and abs(r["home"]) >= .02]
    handicaps = sum("handicap" in (m.get("markets") or {}) for p in folder.glob("[0-9]*.json") for m in ((read(p) or {}).get("story") or {}).get("moments", {}).values())
    return {"summary": f"{len(rows)} matches followed, {sum(r['answers'] for r in rows)} stored price answers" + (f"; moved most: {moved[0]}" if moved else "") +
            (f"; no prices for {', '.join(thin[:2])}" if thin else ""),
            "metrics": {"matches": rows, "without_prices": len(thin), "handicap_moments": handicaps, "requests": 0, "live_weight": 0, "research_only": True, "live_change": False},
            "views": views,
            "finding": {"sources": [f"stored price answers of {r['match']}" for r in rows], "confidence": "exact for what is stored; moments without a stored answer are listed as missing",
                        "observations": moved or ["no move of two points or more"], "recommendations": [], "influence": "none: movement has weight zero after its test",
                        "next": "the next stored answer"}}
