"""What the agents share about V65: the open sets, the prospective register, the independent audit, reviews and skips.

* ``sets``: the five lines that are about to lock or have locked, with every source's grid.
* ``register`` (zz-scores): for every match the live system freezes, V64's and V65's grids at that match's own cutoff,
  written before kickoff and once, with V63's and the price grid made as the lock makes them (``live_v63``). This gives
  the engines hundreds of matched matches while the official double gives one a day.
* ``audit`` (zz-audit): works every V65 decision out again with its own arithmetic (no import of the engine), grades
  all engines on the same pairs and matches, and looks for the protocol's rollback triggers.
* ``reviews`` and ``skips``: what was known before kickoff, what happened, and which question to test next.

Previews, voids, skipped days and matches registered after kickoff never count. Nothing here changes a decision.
"""
from collections import defaultdict
from datetime import timedelta
import hashlib
import json
import math
from pathlib import Path

import numpy as np

import v47_pro_five as V
import v51_sources as S
import v56_double as base
from v56_double import read, settle, shape, slate
from zz_agent_tools import BIG_FIVE_DIR, DIR, OWN_TRACKS, TRACKS, utc, wilson, write

FOLDER = "v65"
ARMS = ("v63", "v64", "v65", "market")
ROUND = 7                                         # decimals of a stored register grid
BATCH = 14                                        # matches one pass may add
INPUTS = "accepted-prices-1"                      # rows without it were made from smoothed prices, which no lock uses
CHALLENGER = {"v63": .4, "v64": .6}               # fixed on 28 December 2026 before its first fresh match. Compared only, never used
DRAWS, SEED = 2000, 20261228
REVIEW_FROM = "2026-12-24"                        # V63's first official day: wins and losses alike


def folder(root):
    return Path(root) / DIR / FOLDER


def _decisions(root, track):
    where = Path(root) / DIR / TRACKS[track] / "decisions"
    for path in sorted(where.glob("????-??-??.json")):
        rec = read(path)
        if isinstance(rec, dict):
            yield path.stem, rec


def _parts(rec):
    import v65_double as v65
    if v65.is_v65(rec):
        return v65.parts_of(rec)
    return [{"V63": x["grid"], **({"exact-score prices": x["market_grid"]} if x.get("market_grid") else {})} for x in rec["legs"]]


def sets(root, now):
    """Open five-line sets, the nearest first: previews of V65 and decisions whose matches are not long over.
    The owner's own pairs are in it from their preview on, like the official one."""
    out, now = [], utc(now)
    for track in TRACKS:
        for day, rec in _decisions(root, track):
            try:
                kicks = [utc(x["fixture"]["kickoff_utc"]) for x in rec["legs"]]
                if max(kicks) + timedelta(hours=3) < now or not slate.intact(rec):
                    continue
                out.append({"day": day, "track": track, "locked": True, "engine": rec.get("prediction_engine") or "V63", "fixtures": [x["fixture"] for x in rec["legs"]],
                            "grids": [x["grid"] for x in rec["legs"]], "lines": rec["lines"], "parts": _parts(rec), "sha256": rec["record_sha256"], "first": min(kicks),
                            "coverage": rec["coverage"], "cutoff": rec["cutoff"]})
            except (KeyError, TypeError, ValueError):
                continue
    try:
        import v65_double as v65
        view = read(Path(root) / DIR / BIG_FIVE_DIR / v65.PREVIEW)
        if view and slate.intact(view) and view.get("prediction_engine") == "V65" and v65.preview_open(view, now) and not any(
                s["day"] == view["day"] and s["track"] == "official" for s in out):
            kicks = [utc(f["kickoff_utc"]) for f in view["fixtures"]]
            out.append({"day": view["day"], "track": "official", "locked": False, "engine": "V65", "fixtures": view["fixtures"], "grids": view["grids"],
                        "lines": [[x["score1"], x["score2"]] for x in view["lines"]], "parts": view["parts"], "sha256": view["record_sha256"], "first": min(kicks),
                        "coverage": view["coverage"], "cutoff": view["as_of"]})
    except (KeyError, TypeError, ValueError):
        pass
    import unofficial_pair
    for track in OWN_TRACKS:
        view = unofficial_pair.open_preview(root, track, now)
        if view:
            out.append({"day": view["day"], "track": track, "locked": False, "engine": "V65", "fixtures": view["fixtures"], "grids": view["grids"], "lines": view["lines"],
                        "parts": view["parts"], "sha256": view["record_sha256"], "first": min(utc(f["kickoff_utc"]) for f in view["fixtures"]),
                        "coverage": view["coverage"], "cutoff": view["as_of"]})
    return sorted(out, key=lambda s: (s["first"], s["track"]))


def watched(root, now, limit=8):
    """[(why, fixture)] the market and tactics agents follow: every match of every pair, then the next most relevant."""
    import zz_agent_matches as matches
    found = matches.targets(root, now)
    pairs = [x for x in found if x[0] in ("official", "unofficial")]
    return pairs + [x for x in found if x[0] not in ("official", "unofficial")][:max(2, limit - len(pairs))]


def coverage(grids, lines):
    qa, qb = (shape.grid(q) for q in grids)
    cells = [[tuple(int(n) for n in s.split("-")) for s in row] for row in lines]
    return float(sum(qa[a]*qb[b] for a, b in cells))


def same_pair(item, fixtures):
    return [str(f["fixture_id"]) for f in item["fixtures"]] == [str(f) for f in fixtures]


def collect_views(root, reviewed, now):
    """Each agent's own number for the same five lines, side by side. The critic calls this after writing its own.

    The numbers are not votes: they share most of their evidence, so they are listed and never averaged."""
    out = []
    for row in reviewed:
        path = folder(root) / "views" / f"{row['day']}_{row['track']}.json"
        saved = read(path) or {}
        if saved.get("locked"):
            out.append(saved)
            continue
        views = {"zz-critic": {"chance_no_line_hits": row["review"]["no_line_hits"], "one_event_ends_all": row["review"]["one_event_ends_all"]}}
        for agent in ("zz-scores", "zz-tactics", "zz-market", "zz-news"):
            found = (read(Path(root) / DIR / "findings" / f"{agent}.json") or {}).get("views") or {}
            mine = found.get(f"{row['day']}_{row['track']}")
            if mine and mine.get("set_sha256") == row["source_sha256"]:
                views[agent] = {k: v for k, v in mine.items() if k != "set_sha256"}
        numbers = [v["any_line"] for v in views.values() if v.get("any_line") is not None]
        made = {"day": row["day"], "track": row["track"], "locked": row["kind"] == "lock", "set_sha256": row["source_sha256"], "at": now.isoformat(), "views": views,
                "spread": round(max(numbers) - min(numbers), 5) if len(numbers) > 1 else None, "note": "shared evidence: compared, never averaged or counted as votes"}
        if {k: v for k, v in saved.items() if k != "at"} != {k: v for k, v in made.items() if k != "at"}:
            write(path, made)
        out.append(made)
    return out


# ------------------------------------------------------------------ the prospective register (zz-scores)

def _register_path(root, day):
    return folder(root) / "register" / f"{day}.jsonl"


def register_rows(root, day=None):
    out = []
    for path in sorted((folder(root) / "register").glob(f"{day or '*'}.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
                if V.digest({k: v for k, v in row.items() if k != "sha256"}) == row["sha256"]:
                    out.append(row)
            except (ValueError, KeyError, TypeError):
                continue
    return out


def _frozen(root, day):
    for path in sorted((Path(root) / V.OUT_NAME / "v52_game_sets" / day).glob("*.json")):
        rec = read(path)
        try:
            f, cutoff = rec["fixture"], utc(rec["cutoff_utc"])
            if rec["status"] == "frozen" and rec["prospective"] is True and slate.intact(rec) and str(f["fixture_id"]) == path.stem and rec.get("market_grid"):
                yield path.stem, rec, f, cutoff
        except (KeyError, TypeError, ValueError):
            continue


def v63_parts(rec):
    """(V58's grid, the price grid) of a frozen match as V63's official rule reads it: from accepted prices only when the
    record holds that version, else the record's own grids."""
    import v63_inputs as inputs
    game, why = inputs.repaired(rec)
    use = game if why is None else rec
    return base.base_grid(use)[0], shape.grid(use["market_grid"])


def live_v63(root, rec, f, cutoff):
    """(V63's grid, the price grid) exactly as a lock makes them: half V58, half the accepted price lists. None when the
    live price rule refuses the match, since no lock could have used it. The ``market_grid`` of a match's own record is
    a smoothed price grid for the website's forecast and differs by about 4%."""
    import v62_prices as pricing
    offered = pricing.consensus(pricing.for_fixture(root, f, cutoff))
    if not offered:
        return None
    market = shape.grid(base.model.to_matrix(offered["probs"]))
    return shape.grid((v63_parts(rec)[0] + market)/2), market


def register(ctx):
    """Add every newly frozen match with V64's and V65's grids at its own cutoff, before kickoff and once."""
    import v65_adapters as adapters
    import v65_double as v65
    import v65_model as X
    root, now = ctx.root, ctx.now
    reg = v65.registration(Path(root) / DIR / BIG_FIVE_DIR)
    if not reg or not v65.enabled(root, ctx.env):
        return {"summary": "The register starts with V65's first run", "metrics": {"added": 0, "research_only": True, "live_change": False}}
    w, waiting, late = v65.weights(root), [], 0
    for day in sorted({V.sydney_day(now + timedelta(hours=h)) for h in (0, 2)}):
        have = {r["fixture"] for r in register_rows(root, day)}
        for fid, rec, f, cutoff in _frozen(root, day):
            if fid in have or cutoff < utc(reg["started"]) or cutoff > now:
                continue
            if now >= utc(f["kickoff_utc"]):
                late += 1                          # a forecast written after kickoff would prove nothing
                continue
            waiting.append((utc(f["kickoff_utc"]), fid, day, rec, f, cutoff))
    waiting.sort(key=lambda r: r[:2])
    batch, added, without, refused = [], 0, 0, 0
    for item in waiting:
        if len(batch) == BATCH:
            break
        made63 = live_v63(root, *item[3:])
        refused += made63 is None
        if made63 is not None:
            batch.append((*item, *made63))
    if batch:
        second = adapters.Second(root, min(r[5] for r in batch), seconds=50)
        for kickoff, fid, day, rec, f, cutoff, q63, market in batch:
            got, why = second.grid(f, cutoff)
            use = got is not None and w["mode"] == "combined"
            q65 = X.combine(q63, got["grid"], w["form"], w["weights"]) if use else q63
            made = base.now_at_write(ctx)
            if made >= kickoff:
                late += 1
                continue
            row = {"fixture": fid, "day": day, "kickoff": f["kickoff_utc"], "cutoff": cutoff.isoformat(), "made": made.isoformat(), "source_sha256": rec["record_sha256"],
                   "weights_sha256": w["record_sha256"], "state": "combined" if use else "degraded", "why": why, "inputs": INPUTS,
                   "v63": np.round(q63, ROUND).ravel().tolist(), "market": np.round(market, ROUND).ravel().tolist(),
                   "v64": None if got is None else np.round(np.asarray(got["grid"]), ROUND).ravel().tolist(), "v65": np.round(q65, ROUND).ravel().tolist()}
            path = _register_path(root, day)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps({**row, "sha256": V.digest(row)}, sort_keys=True, separators=(",", ":")) + "\n")
            added += 1
            without += not use
    views = {}
    for s in sets(root, now):
        views[f"{s['day']}_{s['track']}"] = {"set_sha256": s["sha256"], "any_line": round(s["coverage"], 5)}
    total = len(register_rows(root))
    return {"summary": f"{added} matches added to the register, {total} so far" + (f", {without} without V64" if without else "") + (f", {late} frozen matches seen too late" if late else ""),
            "metrics": {"added": added, "registered": total, "waiting": len(waiting) - len(batch) - refused, "prices_refused": refused, "too_late": late, "without_v64": without, "started": reg["started"],
                        "research_only": True, "live_change": False},
            "views": views,
            "finding": {"sources": [f"match record {r[1]}" for r in batch], "confidence": "exact: grids at each match's own cutoff",
                        "observations": [f"{added} added, {without} without a V64 answer"], "recommendations": [], "influence": "none: the register is compared later",
                        "next": "the next frozen matches"}}


# ------------------------------------------------------------------ zz-audit's own arithmetic

def _check_price_swap(rec, pairs, grids):
    """Independent search over the original ranking. No saved fifth-line decision is an input."""
    legs, details = rec["v63_reference"]["legs"], rec["v65"]["matches"]
    if any(m["state"] != "combined" for m in details) or any(not leg.get("market_grid") for leg in legs):
        return None
    best = pairs[:5]

    def exposures(rows):
        required = set()
        for i in (1, 2):
            scores = [r[i] for r in rows]
            if max(h + a for h, a in scores) < 3:
                required.add((i, "under"))
            if max(h for h, _ in scores) == 0:
                required.add((i, "no home goal"))
            if max(a for _, a in scores) == 0:
                required.add((i, "no away goal"))
            results = {int(np.sign(h - a)) for h, a in scores}
            if len(results) == 1:
                required.add((i, results.pop()))
        return required

    before = exposures(best)
    if not before:
        return None
    sources = [[shape.grid(leg["grid"]) for leg in legs],
               [shape.grid(m["v64"]["grid"]) for m in details],
               [shape.grid(leg["market_grid"]) for leg in legs]]

    def totals(rows):
        return [sum(float(a[x] * b[y]) for _, x, y in rows) for a, b in sources]

    base_totals = totals(best)
    upper = max(max(max(q[10]), max(r[10] for r in q)) * max(map(max, grids[1-i])) for i, q in enumerate(grids))
    candidates = []
    for p, a, b in pairs[5:]:
        if -p < -.95*best[4][0] or -p <= upper:
            break
        rows = best[:4] + [(p, a, b)]
        if -sum(r[0] for r in rows) < .05 or not exposures(rows) < before:
            continue
        totals_now = totals(rows)
        if totals_now[2] > base_totals[2] + 1e-12 and min(totals_now) > min(base_totals) + 1e-12:
            candidates.append((p, -min(totals_now), a, b))
    if candidates:
        p, _, a, b = min(candidates)
        return p, a, b


def _again(rec):
    """V65's grids and lines from the record's two parts, with plain loops. Deliberately not the engine's code."""
    own, grids = rec["v65"], []
    for leg, part in zip(rec["v63_reference"]["legs"], own["matches"]):
        a = [[float(x) for x in row] for row in leg["grid"]]
        total = sum(map(sum, a))
        a = [[x/total for x in row] for row in a]
        if part["state"] == "combined":
            b = [[float(x) for x in row] for row in part["v64"]["grid"]]
            total = sum(map(sum, b))
            b = [[x/total for x in row] for row in b]
            u, v = float(own["weights"]["v63"]), float(own["weights"]["v64"])
            if own["form"] == "linear":
                q = [[u*x + v*y for x, y in zip(r, s)] for r, s in zip(a, b)]
            else:
                q = [[math.exp(u*math.log(max(x, 1e-15)) + v*math.log(max(y, 1e-15))) for x, y in zip(r, s)] for r, s in zip(a, b)]
        else:
            q = a
        total = sum(map(sum, q))
        grids.append([[x/total for x in row] for row in q])
    # The publisher stores each cell at twelve decimals. Apply that precision before
    # ranking so a tie on the stored grid is also a tie here.
    use_fifth = rec.get("day", "") >= "2026-12-30"
    if use_fifth:
        grids = [shape.grid(np.round(q, 12)).tolist() for q in grids]
    pairs = []
    for h1 in range(10):
        for a1 in range(10):
            for h2 in range(10):
                for a2 in range(10):
                    pairs.append((-grids[0][h1][a1]*grids[1][h2][a2], (h1, a1), (h2, a2)))
    pairs.sort()
    best = pairs[:5]
    if use_fifth:
        # Independent exhaustive check. Never consult the saved replacement or its flag.
        def result(cell):
            return (cell[0] > cell[1]) - (cell[0] < cell[1])
        same = [i for i in (1, 2) if len({result(row[i]) for row in best}) == 1]
        if same:
            folded = [max(max(q[10]), max(row[10] for row in q)) for q in grids]
            peak = [max(map(max, q)) for q in grids]
            bound = max(folded[0]*peak[1], folded[1]*peak[0])
            for row in pairs[5:]:
                if -row[0] < .95*(-best[4][0]) or -row[0] <= bound or -sum(p for p, _, _ in best[:4]) - row[0] < .05:
                    break
                if any(result(row[i]) != result(best[0][i]) for i in same):
                    best[4] = row
                    break
        import v65_double as v65
        if best[4] == pairs[4] and v65.coverage_approved(rec["day"], [x["fixture"] for x in rec["v63_reference"]["legs"]], rec["version"]):
            best[4] = _check_price_swap(rec, pairs, grids) or best[4]
    return grids, [[f"{x[0]}-{x[1]}", f"{y[0]}-{y[1]}"] for _, x, y in best], -sum(p for p, _, _ in best)


def reproduce(rec):
    """Why an independent calculation disagrees with a V65 decision, or None."""
    body = {k: v for k, v in rec.items() if k != "record_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest() != rec["record_sha256"]:
        return "the record does not match its own fingerprint"
    grids, lines, mass = _again(rec)
    if lines != rec["lines"]:
        return "the issued lines differ from the independent calculation"
    if abs(mass - rec["coverage"]) > 1e-9:
        return "the combined chance differs"
    for mine, leg in zip(grids, rec["legs"]):
        if max(abs(x - float(y)) for r, s in zip(mine, leg["grid"]) for x, y in zip(r, s)) > 1e-9:
            return "a score grid differs"
    if not utc(rec["cutoff"]) <= utc(rec["issued"]) < min(utc(x["fixture"]["kickoff_utc"]) for x in rec["legs"]):
        return "it was not issued between its cutoff and the first kickoff"
    return None


def _arms(rec):
    """{arm: (grids, lines)} of one decision, every engine on the same two matches and cutoff."""
    import v65_double as v65
    legs = rec["v63_reference"]["legs"] if v65.is_v65(rec) else rec["legs"]
    out = {"v63": [x["grid"] for x in legs]}
    if all(x.get("market_grid") for x in legs):
        out["market"] = [x["market_grid"] for x in legs]
    if v65.is_v65(rec):
        out["v65"] = [x["grid"] for x in rec["legs"]]
        if all(m["v64"] for m in rec["v65"]["matches"]):
            out["v64"] = [m["v64"]["grid"] for m in rec["v65"]["matches"]]
    found = {}
    for k, grids in out.items():
        if k == "v65":
            found[k] = (grids, rec["lines"], rec["coverage"])
            continue
        joint = slate.five_of(*(slate._leg_top(q) for q in grids))
        if joint:
            found[k] = (grids, [base.strings(u, v) for _, u, v, _, _ in joint[1]], joint[0])
    return found


def _row(day, rec, scores):
    """One verified decision, all arms. Ten or more goals fall into the last cell of a grid."""
    cells, out = [tuple(min(10, int(n)) for n in s.split("-")) for s in scores], {}
    for k, (grids, lines, mass) in _arms(rec).items():
        p = [float(shape.grid(q)[c]) for q, c in zip(grids, cells)]
        joint = max(p[0]*p[1], 1e-15)
        squares = [float((shape.grid(q)**2).sum()) for q in grids]
        out[k] = {"hit": scores in lines, "expected": mass, "joint_log_loss": -math.log(joint), "joint_brier": squares[0]*squares[1] - 2*joint + 1,
                  "lines": lines}
    row = {"day": day, "arms": out}
    fifth = rec.get("v65", {}).get("fifth_line")
    if fifth:
        before = scores in rec["lines"][:4] + [fifth["original"]]
        hit = out["v65"]["hit"]
        row["fifth_line"] = {"changed": fifth["changed"], "gained": hit and not before, "lost": before and not hit}
    return row


def spread(values, days, level=.05):
    """Mean and 95% range, whole Sydney days drawn again. None before a second day exists."""
    names = sorted(set(days))
    if len(names) < 2:
        return {"n": len(values), "days": len(names), "mean": round(float(np.mean(values)), 5) if len(values) else None, "low": None, "high": None}
    at = np.array([names.index(d) for d in days])
    total, size = np.bincount(at, np.asarray(values, dtype=float), len(names)), np.bincount(at, minlength=len(names))
    pick = np.random.default_rng(SEED).integers(0, len(names), (DRAWS, len(names)))
    means = total[pick].sum(1)/size[pick].sum(1)
    return {"n": len(values), "days": len(names), "mean": round(float(np.mean(values)), 5), "low": round(float(np.quantile(means, level/2)), 5),
            "high": round(float(np.quantile(means, 1 - level/2)), 5)}


V63_DECIDED = "V63 decided"                       # V65 was off or its release was damaged, so V63's own lock was issued


def issued_table(rows):
    """Every verified pick that was really issued, with the lines it was issued with, whatever engine made them.

    ``pair_table`` compares engines and needs all four on a pair. A pick made without V64's answer, or by V63 while V65
    was off, is missing there. It was issued all the same, and this table is the record of what was issued."""
    out = {"picks": len(rows), "hits": 0, "expected": 0., "by_state": {}}
    for r in rows:
        one = r["arms"]["v63" if r.get("state") == V63_DECIDED else "v65"]
        part = out["by_state"].setdefault(r.get("state") or "combined", {"picks": 0, "hits": 0, "expected": 0.})
        part["picks"] += 1
        for t in (out, part):
            t["hits"] += int(one["hit"])
            t["expected"] = round(t["expected"] + one["expected"], 6)
    out["range"] = wilson(out["hits"], len(rows)) if rows else None
    return out


def pair_table(rows):
    """Every engine on the same verified pairs. A pair without all four engines is left out of the comparison,
    and counted under ``issued`` with every other issued pick."""
    full = [r for r in rows if set(r["arms"]) == set(ARMS)]
    n, days = len(full), [r["day"] for r in full]
    out = {"verified": len(rows), "compared": n, "arms": {}, "issued": issued_table(rows)}
    fifth = [r["fifth_line"] for r in rows if "fifth_line" in r]
    out["fifth_line"] = {"verified": len(fifth), **{k: sum(r[k] for r in fifth) for k in ("changed", "gained", "lost")}}
    for k in ARMS if n else ():
        got = [r["arms"][k] for r in full]
        hits = sum(x["hit"] for x in got)
        out["arms"][k] = {"hits": hits, "expected": round(sum(x["expected"] for x in got), 4), "range": wilson(hits, n),
                          "joint_log_loss": round(sum(x["joint_log_loss"] for x in got)/n, 5), "joint_brier": round(sum(x["joint_brier"] for x in got)/n, 6)}
    if n:
        for k in ("v63", "v64", "market"):
            out[f"v65_against_{k}"] = {"gained": sum(r["arms"]["v65"]["hit"] and not r["arms"][k]["hit"] for r in full),
                                       "lost": sum(r["arms"][k]["hit"] and not r["arms"]["v65"]["hit"] for r in full),
                                       "shared_lines": round(sum(len({tuple(x) for x in r["arms"]["v65"]["lines"]} & {tuple(x) for x in r["arms"][k]["lines"]}) for r in full)/n, 2),
                                       "joint_log_gain": spread([r["arms"][k]["joint_log_loss"] - r["arms"]["v65"]["joint_log_loss"] for r in full], days)}
    return out


def match_table(root, now, finals):
    """Every engine on the same registered matches with a verified final."""
    loss, brier, days, states = {k: [] for k in (*ARMS, "challenger")}, {k: [] for k in ARMS}, [], defaultdict(int)
    issued, alone, once = [], 0, set()
    for row in register_rows(root):
        rec = read(Path(root) / V.OUT_NAME / "v52_game_sets" / row["day"] / (row["fixture"] + ".json"))
        try:
            if not slate.intact(rec) or rec["record_sha256"] != row["source_sha256"] or not utc(row["cutoff"]) <= utc(row["made"]) < utc(row["kickoff"]):
                states["invalid"] += 1
                continue
            if row.get("inputs") != INPUTS:
                states["earlier_inputs"] += 1      # kept, never compared: not the engine that decides
                continue
            got = settle.leg_state(root, rec["fixture"], row["made"], finals, now)
            states[got["state"]] += 1
            if got["state"] != "verified":
                continue
            if row["fixture"] in once:                 # one match is one observation: its first sealed forecast counts
                states["verified"] -= 1
                states["duplicate"] += 1
                continue
            once.add(row["fixture"])
            c = tuple(min(10, int(n)) for n in got["score"].split("-"))
            issued.append(-math.log(max(float(shape.grid(np.array(row["v65"]).reshape(11, 11))[c]), 1e-12)))
            if row["v64"] is None:
                states["without_v64"] += 1
                alone += 1
                continue
            grids = {k: shape.grid(np.array(row[k]).reshape(11, 11)) for k in ARMS}
        except base.BAD:
            states["invalid"] += 1
            continue
        days.append(row["day"])
        for k, q in grids.items():
            loss[k].append(-math.log(max(float(q[c]), 1e-12)))
            brier[k].append(float((q**2).sum() - 2*q[c] + 1))
        loss["challenger"].append(-math.log(max(float(sum(w*grids[k][c] for k, w in CHALLENGER.items())), 1e-12)))
    out = {"states": dict(states), "compared": len(days), "days": len(set(days)), "arms": {}}
    if issued:                                     # V65's own forecasts, with and without V64's answer
        out["issued"] = {"matches": len(issued), "without_v64": alone, "log_loss": round(float(np.mean(issued)), 5)}
    if days:
        out["arms"] = {k: {"log_loss": round(float(np.mean(loss[k])), 5), "brier": round(float(np.mean(brier[k])), 5)} for k in ARMS}
        out["gain_on"] = {k: spread(np.array(loss[k]) - np.array(loss["v65"]), days) for k in ("v63", "v64", "market")}
        out["challenger"] = {"shares": CHALLENGER, "used": False, "log_loss": round(float(np.mean(loss["challenger"])), 5),
                             "gain_on_v65": spread(np.array(loss["v65"]) - np.array(loss["challenger"]), days)}
    return out


def triggers(root, tables, matches, bad):
    """The protocol's rollback triggers. A true one is an open issue for a person. Nothing switches by itself."""
    against = (matches.get("gain_on") or {}).get("v63") or {}
    return {"a V65 record fails its own validation": bool(bad),
            "V65 clearly behind V63": bool(matches["compared"] >= 200 and against.get("mean") is not None and against["mean"] <= -.01 and (against.get("high") or 0) < 0)}


def audit(ctx):
    """Reproduce every V65 decision, grade all engines on the same evidence and write the register's report."""
    import unofficial_pair
    import v57_big_five as daily
    import v65_double as v65
    root, now, finals = ctx.root, ctx.now, V._results(ctx.root)
    import v65_beside
    import v65_coverage
    beside, damaged = [], 0
    trial = dict(verified=0, invalid=0, changed=0, official_hits=0, trial_hits=0, gained=0, lost=0)
    tables, bad, checked, rows, decided = {}, [], 0, {}, {track: {} for track in TRACKS}
    for track in TRACKS:
        rows[track], counts = [], defaultdict(int)
        for day, rec in _decisions(root, track):
            if not v65.is_v65(rec):
                counts["skipped"] += rec.get("status") == "skipped" and day >= v65.FIRST
                if day >= v65.FIRST and rec.get("legs"):         # issued by V63 on a day of V65: counted, never compared
                    try:
                        states = [settle.leg_state(root, x["fixture"], rec["issued"], finals, now) for x in rec["legs"]]
                        state = settle.pair_state(states)
                        counts["V63 decided, " + state] += 1
                        if state == "verified":
                            rows[track].append({**_row(day, rec, [s["score"] for s in states]), "state": V63_DECIDED})
                    except base.BAD:
                        counts["V63 decided, invalid"] += 1
                continue
            checked += 1
            try:
                why = reproduce(rec)
                ok = daily.validate(root, rec, day, None, now, archive=True) if track == "official" else unofficial_pair.valid(rec, day, root, track)
                why = why or (None if ok else "the engine's own validator refuses it")
            except base.BAD as exc:
                why = type(exc).__name__
            if why:
                bad.append({"day": day, "track": track, "why": why})
                ctx.issue("v65_record", f"{track} {day}", f"The {track} five of {day} could not be reproduced independently: {why}", "zz-pairs", "fail")
                continue
            states = [settle.leg_state(root, x["fixture"], rec["issued"], finals, now) for x in rec["legs"]]
            state = settle.pair_state(states)
            counts[state] += 1
            decided[track][day] = {"state": state, "engine_state": rec["v65"]["state"], "sha256": rec["record_sha256"]}
            if state == "verified":
                scores = [s["score"] for s in states]
                rows[track].append({**_row(day, rec, scores), "state": rec["v65"]["state"]})
                if track == "official":
                    try:
                        result = v65_coverage.grade(root, rec, scores)
                        if result:
                            trial["verified"] += 1
                            for key, value in result.items():
                                trial[key] += int(value)
                    except (OSError, ValueError, TypeError, KeyError, IndexError, ArithmeticError):
                        trial["invalid"] += 1
                        ctx.issue("coverage_trial", day, "The trial could not be reproduced. Excluded from comparison.", "zz-audit")
                    try:
                        got = v65_beside.grade(root, rec, scores)
                        beside += [got] if got else []
                    except (OSError, ValueError, TypeError, KeyError, IndexError, ArithmeticError):
                        damaged += 1
                        ctx.issue("beside_the_five", day, "The balanced five of this day could not be reproduced. Not counted.", "zz-audit")
        tables[track] = {**pair_table(rows[track]), "states": dict(counts)}
    matches = match_table(root, now, finals)
    found = triggers(root, tables, matches, bad)
    if found["V65 clearly behind V63"]:
        ctx.issue("v65_behind", "register", "On the fresh matches V65 is clearly behind V63. The protocol asks for a rollback decision", "zz-update", "fail")
    done = {"reviews": reviews(root, now, finals), "skips": skips(root, now)}
    report = {"coverage_trial": {**trial, "version": v65_coverage.VERSION, "research_only": True},
              "beside": {**v65_beside.table(beside), "invalid": damaged, "version": v65_beside.VERSION, "research_only": True},
              "checked_at": now.isoformat(), "engine": "V65", "research_only": True, "pairs": tables, "matches": matches, "decisions": decided, "rollback_triggers": found,
              "superiority_proven": False, "alternative_pairs": _alternatives(root, now, finals), "ai_evidence": _ai(root, now, finals)}
    write(folder(root) / "scoreboard.json", {**report, "sha256": V.digest(report)})
    o = tables["official"]
    text = (f"{checked} V65 decisions reproduced independently, {len(bad)} problems. Official pairs compared {o['compared']}, register matches compared {matches['compared']}")
    return {"summary": text, "metrics": {"checked": checked, "problems": bad, "official": o, **{track: tables[track] for track in OWN_TRACKS}, "matches": matches, "rollback_triggers": found,
                                         **done, "research_only": True, "live_change": False},
            "finding": {"sources": ["sealed decisions", "verified 90-minute results", "the prospective register"], "confidence": "ranges resample whole Sydney days",
                        "observations": [text], "recommendations": [], "influence": "none: a failed check opens an issue", "next": "the next verified result"}}


def _alternatives(root, now, finals):
    """Pair choice on its own: the pair V65's own ranking would have taken in the same window, graded like the real one."""
    out, days = {"verified": 0, "changed": 0, "alternative_hits": 0, "official_hits": 0}, 0
    for path in sorted((folder(root) / "pairs").glob("*.json")):
        rec, real = read(path), None
        try:
            if not slate.intact(rec):
                continue
            days += 1
            official = read(Path(root) / DIR / BIG_FIVE_DIR / "decisions" / path.name)
            if not official or official["record_sha256"] != rec["official_sha256"]:
                continue
            states = [settle.leg_state(root, f, rec["issued"], finals, now) for f in rec["alternative"]["fixtures"]]
            real = [settle.leg_state(root, x["fixture"], rec["issued"], finals, now) for x in official["legs"]]
            if settle.pair_state(states) != "verified" or settle.pair_state(real) != "verified":
                continue
            out["verified"] += 1
            out["changed"] += [str(f["fixture_id"]) for f in rec["alternative"]["fixtures"]] != [str(x["fixture"]["fixture_id"]) for x in official["legs"]]
            out["alternative_hits"] += [s["score"] for s in states] in rec["alternative"]["lines"]
            out["official_hits"] += [s["score"] for s in real] in official["lines"]
        except base.BAD:
            continue
    return {**out, "saved": days}


AI_WEIGHT = .1                                    # a hypothesis to test, never used in a pick


def _ai(root, now, finals):
    """The outside AI panel's result chances added to V65's grid with a fixed small weight, on decided pairs only.

    Only answers received before the decision's cutoff count, each service once per match. The services read the same
    briefing, so their mean is one source. Compared with the same grid without it."""
    import v65_double as v65
    out, rows = {"pairs": 0, "legs_with_votes": 0, "with": 0, "without": 0, "log_gain": None, "weight_tested": AI_WEIGHT}, []
    for track in TRACKS:
        for day, rec in _decisions(root, track):
            if not v65.is_v65(rec):
                continue
            states = [settle.leg_state(root, x["fixture"], rec["issued"], finals, now) for x in rec["legs"]]
            if settle.pair_state(states) != "verified":
                continue
            grids, votes = [], 0
            for leg in rec["legs"]:
                q = shape.grid(leg["grid"])
                mean = panel(root, leg["fixture"], rec["cutoff"])["mean"]
                if mean:
                    votes += 1
                    q = q.copy()
                    for name, mask in (("home", shape.H > shape.A), ("draw", shape.H == shape.A), ("away", shape.H < shape.A)):
                        mass = float(q[mask].sum())
                        q[mask] *= ((1 - AI_WEIGHT)*mass + AI_WEIGHT*mean[name])/mass
                grids.append(q)
            if not votes:
                continue
            scores = [s["score"] for s in states]
            c = [tuple(min(10, int(n)) for n in s.split("-")) for s in scores]
            joint = v65.published_five([{"grid": q} for q in grids], day)
            out["pairs"] += 1
            out["legs_with_votes"] += votes
            out["with"] += bool(joint) and scores in joint[1]
            out["without"] += scores in rec["lines"]
            rows.append((day, sum(math.log(max(float(q[x]), 1e-12)) - math.log(max(float(shape.grid(leg["grid"])[x]), 1e-12)) for q, x, leg in zip(grids, c, rec["legs"]))))
    if rows:
        out["log_gain"] = spread([g for _, g in rows], [d for d, _ in rows])
    return out


def panel(root, fixture, cutoff):
    """The outside AI services' saved answers about one match that were received by ``cutoff``."""
    fid, votes = str(fixture["fixture_id"]), {}
    where = Path(root) / "llm_research"
    for path in [*sorted((where / "forecasts").glob(f"API-Football_{fid}_*.json")), *sorted((where / "v65").glob(f"{fid}_*.json"))]:
        rec = read(path) or {}
        try:
            if (rec["research_only"] is True and str(rec["fixture_id"]) == fid and utc(rec["captured_at_utc"]) <= utc(cutoff) < utc(rec["kickoff_utc"])
                    and utc(rec["kickoff_utc"]) == utc(fixture["kickoff_utc"])           # an answer about an earlier date says nothing about the new one
                    and all(str(rec[k]) == str(fixture[k]) for k in ("home_team_id", "away_team_id"))):
                for name, v in rec["votes"].items():
                    votes.setdefault(name, {"home": v["home"], "draw": v["draw"], "away": v["away"], "score": v["score"], "model": (rec.get("models") or {}).get(name),
                                            "received": rec["captured_at_utc"], "evidence_sha256": rec.get("shared_evidence_sha256")})
        except (KeyError, TypeError, ValueError):
            continue
    mean = {k: sum(v[k] for v in votes.values())/len(votes) for k in ("home", "draw", "away")} if votes else None
    return {"votes": votes, "mean": mean}


# ------------------------------------------------------------------ reviews: wins and losses alike

def _facts(root, fixture, now):
    """What the provider measured in the match, each part only when it exists."""
    fid, out = str(fixture["fixture_id"]), {"missing": []}
    stats = None
    for where in S._cache_dirs(root):
        found = read(Path(where) / f"stats_{fid}.json") or {}
        teams = found.get("teams") or {}
        if teams.get("home") and teams.get("away"):
            stats = teams
            break
    if stats:
        out["statistics"] = {side: {k: stats[side].get(k) for k in ("xg", "shots", "shots_on_target", "corners", "possession") if stats[side].get(k) is not None} for side in ("home", "away")}
    if not stats or stats["home"].get("xg") is None:
        out["missing"].append("measured expected goals" if stats else "match statistics")
    events = (read(Path(root) / DIR / "player_games" / f"{fid}.json") or {}).get("events")
    if events:
        names = {str(fixture["home_team_id"]): fixture["home_team"], str(fixture["away_team_id"]): fixture["away_team"]}
        out["goals"] = [{"minute": e.get("minute"), "team": names.get(str(e.get("team"))), "kind": e.get("detail")} for e in events if e.get("type") == "Goal"]
        out["red_cards"] = [{"minute": e.get("minute"), "team": names.get(str(e.get("team")))} for e in events if e.get("type") == "Card" and "Red" in str(e.get("detail"))]
    else:
        out["missing"].append("goal and card minutes")
    return out


def _market_after(root, fixture, cutoff):
    """How the exact-score prices moved after the lock. For the review only: no lock can see it."""
    import v62_prices as pricing
    later = pricing.for_fixture(root, fixture, utc(fixture["kickoff_utc"]) - timedelta(minutes=1))
    offered = pricing.consensus(later) if later["ok"] else None
    if not offered or max(b["receipt"] for b in later["books"].values()) <= utc(cutoff):
        return None                                  # nothing newer was stored: no change can be claimed
    q = shape.grid(base.model.to_matrix(offered["probs"]))
    return {"home": round(float(q[shape.H > shape.A].sum()), 4), "draw": round(float(q[shape.H == shape.A].sum()), 4), "away": round(float(q[shape.H < shape.A].sum()), 4),
            "newest_receipt": max(b["receipt"] for b in later["books"].values()).isoformat()}


def explain(rec, scores, facts):
    """Possible explanations, each marked as a finding or a hypothesis. One match proves no wrong probability."""
    import zz_agent_critic as critic
    r = critic.review([x["fixture"] for x in rec["legs"]], [x["grid"] for x in rec["legs"]], rec["lines"], _parts(rec))
    qa, qb = (shape.grid(x["grid"]) for x in rec["legs"])
    c = [tuple(min(10, int(n)) for n in s.split("-")) for s in scores]
    p = float(qa[c[0]]*qb[c[1]])
    rank = int((np.outer(qa[shape.EXACT], qb[shape.EXACT]) > p*(1 + 1e-12)).sum()) + 1
    won, out = scores in rec["lines"], []
    out.append({"kind": "normal uncertainty", "status": "finding", "text": f"The five lines had {rec['coverage']:.1%} together, so "
                + ("a win like this is the less likely outcome and proves no skill by itself." if won else f"a miss was the normal outcome ({1 - rec['coverage']:.0%}).")})
    if not won:
        if scores == rec.get("v65", {}).get("fifth_line", {}).get("original"):
            out.append({"kind": "combination choice", "status": "finding", "text": "The original fifth line would have won. The replacement missed."})
        elif rank <= 10:
            out.append({"kind": "combination choice", "status": "finding", "text": f"The real pair of scores was ranked {rank}, just outside the five lines. That is not a near win."})
        else:
            out.append({"kind": "fixture or score", "status": "finding", "text": f"The real pair of scores was ranked {rank} of 10,000 with a chance of {p:.2%}."})
        one = r["one_event_ends_all"]
        if r["must_stay_scoreless_on_every_line"]:
            scored = [t for t in r["must_stay_scoreless_on_every_line"] for f, s in zip([x["fixture"] for x in rec["legs"]], scores)
                      if (t == f["home_team"] and int(s.split("-")[0]) > 0) or (t == f["away_team"] and int(s.split("-")[1]) > 0)]
            if scored:
                out.append({"kind": "shared dependence", "status": "finding", "text": f"Every line needed {' and '.join(r['must_stay_scoreless_on_every_line'])} to stay scoreless. "
                            f"{' and '.join(scored)} scored."})
        elif one:
            out.append({"kind": "shared dependence", "status": "finding", "text": f"One event would have ended every line: {one['event']} ({one['chance']:.0%})."})
    for x, f, s in zip(rec["legs"], facts, scores):
        name = f"{x['fixture']['home_team']} v {x['fixture']['away_team']}"
        if f.get("red_cards"):
            out.append({"kind": "exceptional event", "status": "hypothesis", "text": f"{name} had a red card ({', '.join(str(e['minute']) for e in f['red_cards'])}'). Whether it changed the score is not known."})
        xg = {side: ((f.get("statistics") or {}).get(side) or {}).get("xg") for side in ("home", "away")}
        if None not in xg.values():
            goals, q = [int(n) for n in s.split("-")], shape.grid(x["grid"])
            want = [float((q*shape.H).sum()), float((q*shape.A).sum())]
            for side, g, e in zip(("home", "away"), goals, want):
                if abs(float(xg[side]) - e) >= 1:
                    out.append({"kind": "tactical mismatch", "status": "hypothesis", "text": f"{x['fixture'][side + '_team']} created {float(xg[side]):.1f} expected goals where {e:.1f} were forecast."})
                elif abs(g - float(xg[side])) >= 1.5:
                    out.append({"kind": "finishing", "status": "hypothesis", "text": f"{x['fixture'][side + '_team']} scored {g} from {float(xg[side]):.1f} expected goals."})
        if f["missing"]:
            out.append({"kind": "missing evidence", "status": "finding", "text": f"{name}: no {' and no '.join(f['missing'])} from the provider."})
    alt = r["alternative"]
    test = (f"Would {' & '.join(alt['line'])} (with {r['one_event_ends_all']['event']} in {r['one_event_ends_all']['match']}) in place of {' & '.join(alt['instead_of'])} hit more often? "
            "Counted on matched pairs."
            if alt and r["one_event_ends_all"] else "V65, V63, V64 and the prices on the next matched pairs.")
    return r, rank, p, won, out, test


def reviews(root, now, finals):
    """One file per verified pair since V63 became official: known before, happened after, open question. Rewritten only
    when a result is corrected or the provider delivers a missing part."""
    import zz_agent_critic as critic
    made = total = 0
    for track in TRACKS:
        for day, rec in _decisions(root, track):
            if day < REVIEW_FROM or not rec.get("legs"):
                continue
            try:
                states = [settle.leg_state(root, x["fixture"], rec["issued"], finals, now) for x in rec["legs"]]
                if settle.pair_state(states) != "verified":
                    continue
                total += 1
                path, scores = folder(root) / "reviews" / track / f"{day}.json", [s["score"] for s in states]
                facts = [_facts(root, x["fixture"], now) for x in rec["legs"]]
                old = read(path)
                if old and old["scores"] == scores and old["facts"] == facts and old["decision_sha256"] == rec["record_sha256"]:
                    continue
                r, rank, p, won, found, test = explain(rec, scores, facts)
                body = {"day": day, "track": track, "official": track == "official", "engine": rec.get("prediction_engine") or rec["version"], "decision_sha256": rec["record_sha256"],
                        "result": "hit" if won else "miss", "scores": scores, "winning_line": rec["lines"].index(scores) + 1 if won else None, "rank_of_real_pair": rank,
                        "chance_of_real_pair": round(p, 6), "known_before_kickoff": {
                            "locked_at": rec["issued"], "lines": rec["lines"], "any_line": rec["coverage"], "needs": critic.sentences(r),
                            "matches": [{"match": f"{x['fixture']['home_team']} v {x['fixture']['away_team']}", "kickoff": x["fixture"]["kickoff_utc"],
                                         "expected_goals": [round(float((shape.grid(x["grid"])*m).sum()), 2) for m in (shape.H, shape.A)], "bookmakers": len(x["books"]),
                                         "lineup_confirmed": x["lineup"]} for x in rec["legs"]]},
                        "changed_afterwards": [_market_after(root, x["fixture"], rec["cutoff"]) for x in rec["legs"]], "facts": facts, "explanations": found, "next_test": test,
                        "earlier": [*(old or {}).get("earlier", []), *([{k: old[k] for k in ("scores", "result", "written_at")}] if old and old["scores"] != scores else [])],
                        "written_at": now.isoformat()}
                write(path, body)
                made += 1
            except (*base.BAD, OSError):
                continue
    return {"written": made, "verified": total}


# ------------------------------------------------------------------ skipped days

def skips(root, now):
    """For every official day without a pick: which checks failed, when, and whether the data came too late or never."""
    import v63_double as hybrid
    where, made = Path(root) / DIR / BIG_FIVE_DIR, 0
    for day, rec in _decisions(root, "official"):
        path = folder(root) / "skips" / f"{day}.json"
        if rec.get("status") != "skipped" or path.exists() or day < hybrid.FIRST:
            continue
        checks = (read(hybrid.checks_file(where, day)) or {}).get("checks") or {}
        why = hybrid.skipped_why(where, day)
        last = checks[max(checks)] if checks else {}
        prices = why.get("refused_for_prices") or 0
        write(path, {"day": day, "recorded_reason": rec["reason"], "closed": rec["closed"], "checks": why, "last_check": max(checks) if checks else None,
                     "last_reason": last.get("reason"), "excluded_at_last_check": last.get("excluded"),
                     "could_data_have_arrived_in_time": "yes: matches were refused for prices that a newer download could have replaced" if prices else
                     "not a data question: no check was saved" if not checks else "no: the refusals were not about prices",
                     "recovery": f"{len(checks)} five-minute checks were made before the deadline and none ended in a lock", "counted_as": "no pick, not a miss"})
        made += 1
    return {"written": made}
