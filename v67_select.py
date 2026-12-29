"""Which two matches, and the day's one decision. Only ``zz-pairs`` calls the functions that write here.

* **Every match counts.** The day's raw fixture list is the start. Each match is worked out by both engines or refused with
  the reason. No match is left out because it is not among the likeliest 14 or 24. Every pair of four different teams is compared.
* **Naming.** From 6 pm Sydney two days before the match day, normally by 9 pm, tried again until midnight when too little
  is known. It names two matches and shows no scores.
* **Decision.** At midnight of the match day both engines start again from what had been received by that moment. The five
  lines are written once. A name that cannot lock is tried again until 20 minutes before the earlier kickoff.
* **Automatic route.** Only when a day has no valid name: 25 to 20 minutes before a kickoff, two matches at most 20
  minutes apart, the same checks.
* Both engines must answer for both matches, or there is no decision. One engine never stands in for the other.

``reliability`` is V65's discount, kept as the ranking's starting rule. It is not a chance and is never shown as one.
"""
from collections import Counter
from functools import lru_cache
import os

import numpy as np

import v66_data as raw
import v67_config as C
import v67_football as F
import v67_market as K
import v67_math as X
import v67_players as P

VERSION = "v67-select-1"
CODE = C.code_mark()                         # of the code this process runs, also when newer files arrive beside it
FIELDS = ("fixture_id", "kickoff_utc", "home_team_id", "away_team_id", "home_team", "away_team", "league_id", "league", "country")
SAME = ("fixture_id", "kickoff_utc", "home_team_id", "away_team_id")


# ------------------------------------------------------------------ the raw fixture list

@lru_cache(maxsize=160)
def _feed(path, changed):
    """(received, UTC date, rows) of one stored whole-date answer, or None."""
    doc = C.read(path) or {}
    try:
        return (C.utc(doc["fetched_at_utc"]), doc["date"], doc["fixtures"]) if doc["provider"] == "API-Football" else None
    except C.BAD:
        return None


def feeds(root, now, days=(-4, 9)):
    """[(received, UTC date, rows)]: the newest answer of each date received by ``now``, from the shared collector and from
    V67's own, oldest first. The file names hold date and time, so older answers of a date are not opened."""
    now, out, dates = C.utc(now), [], {}
    low, high, latest = *((now + C.timedelta(days=n)).date().isoformat() for n in days), now.strftime("%Y%m%dT%H%M%S%f")
    for folder in (raw.folder(root) / "raw", C.folder(root) / "fixtures"):
        for path in folder.glob("20??-??-??-*.json"):
            date, at = path.stem[:10], path.stem[11:]
            if low <= date <= high and at <= latest:
                dates.setdefault((folder, date), []).append(path)
    for paths in dates.values():
        for path in sorted(paths, reverse=True):
            got = _feed(str(path), path.stat().st_mtime_ns)
            if got and got[0] <= now:
                out.append(got)
                break
    return sorted(out, key=lambda x: x[0])


def slate(root, now):
    """({fixture id: the newest row}, counts). The newest list of a date decides which matches that date has."""
    dates, counts, out = {}, Counter(), {}
    for at, date, rows in feeds(root, now):
        dates[date] = at, rows
    for date, (at, rows) in sorted(dates.items()):
        for row in rows:
            try:
                f = raw.fixture(row, at)
            except raw.BAD:
                counts["unreadable rows"] += 1
                continue
            old = out.get(str(f["id"]))
            if old and old["seen"] == f["seen"] and any(old[k] != f[k] for k in ("ko", "h", "a")):
                counts["conflicting rows"] += 1
            if old is None or f["seen"] >= old["seen"]:
                out[str(f["id"])] = {**f, "country": row.get("country"), "season": row.get("season")}
    return out, {"dates": len(dates), "matches": len(out), "newest": max((at for at, _ in dates.values()), default=None), **counts}


def wide(f):
    """The provider-style form of a fixture that the price and player readers use."""
    return {"fixture_id": str(f["id"]), "kickoff_utc": C.stamp(f["ko"]).isoformat(), "home_team_id": str(f["h"]), "away_team_id": str(f["a"]), "home_team": f["home"], "away_team": f["away"],
            "league_id": f["l"], "league": f["league"], "country": f.get("country"), "provider": "API-Football"}


def narrow(w):
    """``wide`` undone, as Engine F reads a match. A saved record needs nothing else."""
    return {"id": int(w["fixture_id"]), "ko": C.utc(w["kickoff_utc"]).timestamp(), "h": int(w["home_team_id"]), "a": int(w["away_team_id"]), "l": int(w["league_id"])}


def senior(f):
    """The validated pool: senior first-team league matches. The project's own rule (``v47_worldwide.exact_score_pool``)."""
    from v47_worldwide import exact_score_pool
    return exact_score_pool({"competition": " · ".join(str(x) for x in (f.get("country"), f["league"]) if x), "home_team": f["home"], "away_team": f["away"], "home_team_id": str(f["h"]), "away_team_id": str(f["a"]), "league_id": f["l"]})


def day_list(root, now, day):
    found, about = slate(root, now)
    return sorted((f for f in found.values() if f["day"] == str(day)), key=lambda f: (f["ko"], f["id"])), about


# ------------------------------------------------------------------ one match by both engines

def reliability(age, gap, absences, lineup):
    return (1 - .12*min(age/360, 1))*(1 - gap)*(1 if absences else .9)*(1 if lineup else .8)


def both(root, f, foot, s, *, at=None, strict=False, neutral=False):
    """(one match worked out by both engines, None) or (what the football engine alone says, why there is no more).

    ``at``: the common cutoff. ``strict``: prices must pass every limit at that very moment, as at a lock. Otherwise the
    newest answer of the last 16 hours is judged at its own moment, as at the naming."""
    now, w = C.utc(at or foot.cutoff), wide(f)
    if f["status"] != "NS":
        return None, "not scheduled: " + str(f["status"])
    if f["ko"] <= now.timestamp():
        return None, "started"
    if now.timestamp() - f["seen"] > C.FEED_AGE.total_seconds():
        return None, "the fixture list is too old"
    if not senior(f):
        return None, "cup, friendly, youth, reserve or women's match"
    foot_says, why = foot.answer({**f, "neutral": neutral})
    if foot_says is None:
        return None, "football: " + why
    alone = {"fixture": w, "football": {k: foot_says[k] for k in ("rates", "range_80", "matches_known", "neutral")}}
    moment = now if strict else K.moment(root, w["fixture_id"], now)
    if moment is None:
        return alone, "prices: no answer in the last 16 hours"
    market, why = K.answer(root, w, moment, s["market"])
    if market is None:
        return alone, why
    # What is saved is what is used: the grid is rounded first, so the record gives the same combination again.
    grid = X.grid(market["grid"]).round(10)
    q, method = X.combine(foot_says["grid"], grid, market["quoted"], s["weights"]["bookmaker"])
    gap = X.disagreement(foot_says["grid"], grid)
    if gap > C.MAX_GAP:
        return alone, "the two engines disagree about the result"
    return {**alone, "market": {"grid": grid.tolist(), "quoted": [X.text(c) for c in X.CELLS if market["quoted"][c]], "judged_at": moment.isoformat(),
                                **{k: market[k] for k in ("rates", "rates_from", "bookmakers", "age_minutes", "newest_update", "newest_receipt", "expires", "prices_sha256", "same_feed", "refused")}},
            "weight": {"football": round(1 - s["weights"]["bookmaker"], 6), "bookmakers": s["weights"]["bookmaker"]}, "method": method, "gap": round(gap, 6), "_grid": q, "_market": market, "_football": foot_says}, None


def grids_of(row, s, w=None):
    """(football, bookmakers, combined) of a saved row, worked out again from what it stores."""
    f, m, quoted = F.rebuilt(row["football"]["rates"], s["football"]["shape"]), X.grid(row["market"]["grid"]), np.zeros((X.G, X.G), dtype=bool)
    for score in row["market"]["quoted"]:
        quoted[X.cell(score)] = True
    return f, m, X.combine(f, m, quoted, row["weight"]["bookmakers"] if w is None else w)[0]


def evaluate(root, matches, foot, s, *, at=None, strict=False):
    """(rows that both engines worked out, football-only rows, {reason: count}, [each refused match and why])."""
    rows, alone, refused = [], [], []
    for f in matches:
        try:
            got, why = both(root, f, foot, s, at=at, strict=strict)
        except C.BAD as exc:                   # one unreadable match must not cost the others
            got, why = None, "could not be worked out: " + type(exc).__name__
        if why is None:
            rows.append(got)
            continue
        refused.append({"fixture_id": str(f["id"]), "match": f"{f['home']} v {f['away']}", "league": f["league"], "kickoff_utc": C.stamp(f["ko"]).isoformat(), "why": why})
        if got:
            alone.append({**got, "why": why})
    return rows, alone, dict(sorted(Counter(r["why"] for r in refused).items())), refused


def saved_row(row):
    return {k: v for k, v in row.items() if not k.startswith("_")}


# ------------------------------------------------------------------ pairs

def known_team_news(root, row, cutoff):
    """(is there an absence answer that says something, is the line-up out) for the discount."""
    sheet, _ = P.published(root, row["fixture"], cutoff)
    return P.absences(root, row["fixture"], cutoff)["state"] in ("reported", "none listed"), bool(sheet)


def ranking(root, rows, cutoff):
    """(every eligible pair best first, how many pairs were compared). Adds each row's discount."""
    for row in rows:
        news = known_team_news(root, row, cutoff)
        row["reliability"] = {"value": round(reliability(row["market"]["age_minutes"], row["gap"], *news), 6), "price_age_minutes": row["market"]["age_minutes"], "disagreement": row["gap"], "absences_known": news[0], "lineup_out": news[1]}
    return X.best_pairs([r["_grid"] for r in rows], [(r["fixture"]["home_team_id"], r["fixture"]["away_team_id"]) for r in rows], [r["reliability"]["value"] for r in rows], C.LEAST)


def scenarios(a, b, s):
    """[(name, first grid, second grid)]: other weights, each bookmaker left out, and the line-up arm when it exists."""
    out = []
    for w in s["weights"]["compared"]:
        out.append((f"{round(100*w)}% bookmakers", *(X.combine(r["_football"]["grid"], r["market"]["grid"], r["_market"]["quoted"], w)[0] for r in (a, b))))
    for i, r in enumerate((a, b)):
        for name, q in K.doubts(r["_market"], s["market"])[1].items():
            pair = [a["_grid"], b["_grid"]]
            pair[i] = X.combine(r["_football"]["grid"], q, r["_market"]["quoted"], r["weight"]["bookmakers"])[0]
            out.append((f"without {name}, match {i + 1}", *pair))
    if a.get("_lineup_grid") is not None and b.get("_lineup_grid") is not None:
        out.append(("with the line-up effect", a["_lineup_grid"], b["_lineup_grid"]))
    return out


def stability(a, b, lines, others):
    """How many of the five lines stay, and what they cover, when one input is changed."""
    kept, cover = [], []
    want = {r[1:] for r in lines}
    for _, x, y in others:
        again = X.five(x, y, "A")
        if again:
            kept.append(len(want & {r[1:] for r in again}))
        cover.append(sum(float(x[r[1]]*y[r[2]]) for r in lines))
    return {"variants": len(others), "lines_kept_least": min(kept, default=None), "lines_kept_mean": round(sum(kept)/len(kept), 3) if kept else None,
            "coverage_lowest": round(min(cover, default=0.), 6), "coverage_highest": round(max(cover, default=0.), 6)}


def named(row):
    return f"{row['fixture']['home_team']} v {row['fixture']['away_team']}"


def ordered(a, b):
    return sorted((a, b), key=lambda r: (r["fixture"]["kickoff_utc"], int(r["fixture"]["fixture_id"])))


# ------------------------------------------------------------------ places

def path_of(root, kind, day, name=None):
    base = C.folder(root) / kind
    return base / str(day) / f"{name}.json" if name else base / f"{day}.json"


def decision(root, day):
    """The day's sealed decision, or None. A damaged one raises: it must never be taken for a missing one."""
    path = path_of(root, "decisions", day)
    if not path.exists():
        return None
    rec = C.read(path)
    if not C.intact(rec) or rec.get("day") != str(day):
        raise ValueError(f"the decision of {day} was changed after it was saved")
    return rec


def nomination(root, day):
    rec = C.read(path_of(root, "nominations", day))
    return rec if C.intact(rec) and rec.get("day") == str(day) else None


def withdrawn(root, day):
    rec = C.read(path_of(root, "nominations", day, "withdrawn"))
    return rec if C.intact(rec) else None


def first_kickoff(fixtures):
    return min(C.utc(f["kickoff_utc"]) for f in fixtures)


def lock_opens(day, first):
    """Midnight Sydney, or an hour before a kickoff that comes sooner after midnight."""
    return min(C.midnight(day), first - C.FIRST_AFTER_MIDNIGHT)


def about_code(s):
    return {"version": C.VERSION, "code": CODE, "revision": os.environ.get("GITHUB_SHA"), "settings": {k: v["sha256"] for k, v in s.items()}}


# ------------------------------------------------------------------ naming the pair

def name_pair(root, day, foot, s, clock):
    """(the sealed naming and the sealed grids of every match, None) or (None, why there is none yet)."""
    now = foot.cutoff
    matches, about = day_list(root, now, day)
    late = C.midnight(day)
    rows, alone, reasons, refused = evaluate(root, matches, foot, s)
    if len(rows) < C.LEAST_MATCHES:
        return None, f"{len(rows)} of {len(matches)} matches were worked out by both engines, at least {C.LEAST_MATCHES} are needed"
    pairs, compared = ranking(root, rows, now)
    if not pairs:
        return None, f"no pair of four different teams reached {C.LEAST:.0%}"
    value, coverage, i, j = pairs[0]
    a, b = ordered(rows[i], rows[j])
    lines = X.five(a["_grid"], b["_grid"], X.MAIN, floor=C.LEAST)
    plain = X.best_pairs([r["_grid"] for r in rows], [(r["fixture"]["home_team_id"], r["fixture"]["away_team_id"]) for r in rows], None, C.LEAST)[0][0]
    made = clock()
    if not made < late:
        return None, "the match day has begun"
    grids = C.seal({"day": str(day), "cutoff": now.isoformat(), "matches": [saved_row(r) for r in rows], "football_only": alone, **about_code(s)})
    words = lambda p: {"matches": [named(rows[k]) for k in p[2:]], "ranking_value": round(p[0], 6), "coverage": round(p[1], 6)}          # noqa: E731
    body = {"day": str(day), "testing": True, "official": False, "cutoff": now.isoformat(), "made": made.isoformat(), "pair": [r["fixture"] for r in (a, b)], "scores": "not published. They are worked out again and locked at midnight Sydney of the match day",
            "coverage": round(sum(r[0] for r in lines), 9), "ranking": {"rule": "coverage of the five likeliest lines times both discounts", "value": round(value, 9), "coverage": round(coverage, 9), "is_a_chance": False, "discounts": [r["reliability"] for r in (a, b)],
                                                                       "lock_chance": lock_record(root)},
            "listed": len(matches), "worked_out": len(rows), "football_only": len(alone), "pairs_compared": compared, "pairs_eligible": len(pairs), "refused": reasons, "refused_matches": refused,
            "next_best": [words(p) for p in pairs[1:6]], "best_by_coverage_alone": words(plain), "same_as_coverage_alone": {plain[2], plain[3]} == {i, j}, "stability": stability(a, b, lines, scenarios(a, b, s)),
            "why_these": why_these(a, b, coverage, len(rows), compared), "feed": {"newest": about["newest"].isoformat() if about["newest"] else None}, "training": {"results": foot.n, "sha256": foot.training}, "grids_sha256": grids["sha256"], **about_code(s)}
    return (C.seal(body), grids), None


def why_these(a, b, coverage, matches, pairs):
    out = [f"The highest value of {pairs} pairs from {matches} matches: five lines cover {coverage:.1%}"]
    for r in (a, b):
        v = X.view(r["_grid"])
        top = ", ".join(f"{t} {p:.0%}" for t, p in v["top"][:3])
        out.append(f"{named(r)}: {top}; {len(r['market']['bookmakers'])} bookmakers; the engines differ by {r['gap']:.0%} about the result")
    return out


def lock_record(root):
    """How often a named pair could be locked, from V67's own earlier days. Below 20 days it only counts."""
    done = [p.stem for p in (C.folder(root) / "nominations").glob("????-??-??.json")]
    locked = sum((C.read(path_of(root, "decisions", d)) or {}).get("route") == "named" for d in done)
    failed = sum(path_of(root, "nominations", d, "withdrawn").exists() for d in done)
    n = locked + failed
    return {"days": n, "locked": locked, "estimate": round((locked + 1)/(n + 2), 4) if n >= 20 else None}


def withdraw(root, day, now, why, s):
    rec = nomination(root, day)
    return C.write(path_of(root, "nominations", day, "withdrawn"), C.seal({"day": str(day), "at": C.utc(now).isoformat(), "why": why, "nomination": rec and rec["sha256"], **about_code(s)}), once=True)


def problem(root, day, now):
    """Why the named pair cannot lock any more, or None. A match must still be the same one in the newest list."""
    rec = nomination(root, day)
    if rec is None:
        return "the naming was changed or damaged"
    found, _ = slate(root, now)
    for f in rec["pair"]:
        new = found.get(f["fixture_id"])
        if new is None:
            continue                            # a missing row is tried again. It does not end the name
        if new["status"] in raw.VOID:
            return f"{f['home_team']} v {f['away_team']} was called off ({new['status']})"
        if any(str(wide(new)[k]) != str(f[k]) for k in SAME[2:]):
            return f"{f['home_team']} v {f['away_team']} now has other teams under its number"
        if abs(C.utc(wide(new)["kickoff_utc"]) - C.utc(f["kickoff_utc"])) > C.timedelta(minutes=5):
            return f"{f['home_team']} v {f['away_team']} was moved"
    if now > first_kickoff(rec["pair"]) - C.LAST_LOCK:
        return "the scores could not be locked before the deadline"
    return None


# ------------------------------------------------------------------ the decision

def with_players(root, row, foot, squads, s):
    """Adds both teams' facts, players and the research grid with the line-up effect. None of it moves the issued grid."""
    try:
        facts, values = P.report(root, squads, row["fixture"], foot.cutoff) if squads else (None, None)
    except C.BAD as exc:
        facts, values = {"error": type(exc).__name__}, None
    row["players"], row["teams"] = facts, foot.teams(narrow(row["fixture"]))
    effect = (s["football"].get("players") or {}).get("effect")
    rates = P.tilt(row["football"]["rates"], values, effect) if effect else None
    if rates:
        row["lineup_effect"] = {"rates": [round(x, 6) for x in rates], "used": False}
        row["_lineup_grid"] = X.combine(F.rebuilt(rates, s["football"]["shape"]), row["market"]["grid"], row["_market"]["quoted"], row["weight"]["bookmakers"])[0]
    return row


def missing(row):
    """What is not known about one match, in words."""
    out, p = [], row.get("players") or {}
    if (p.get("absences") or {}).get("state") not in ("reported", "none listed"):
        out.append("absences: " + str((p.get("absences") or {}).get("state") or "not known"))
    for side in ("home", "away"):
        if (p.get(side) or {}).get("lineup") != "confirmed":
            out.append(f"{side} line-up: " + str((p.get(side) or {}).get("lineup") or "not known"))
    for team, side in zip((row.get("teams") or {}).get("teams") or (), ("home", "away")):
        if team["not_known"]:
            out.append(f"{side} team: " + ", ".join(team["not_known"]))
    return out + ["weather, pitch, travel, altitude, referee and derby status are not collected"]


def make_decision(root, day, fixtures, foot, squads, s, clock, route, source=None):
    """((the sealed decision, the private comparison), None) or (None, why not). Nothing is written here."""
    cutoff, found = foot.cutoff, slate(root, foot.cutoff)[0]
    rows = []
    for f in fixtures:
        new = found.get(str(f["fixture_id"]))
        if new is None or any(str(wide(new)[k]) != str(f[k]) for k in ("fixture_id", "home_team_id", "away_team_id")) or abs(C.utc(wide(new)["kickoff_utc"]) - C.utc(f["kickoff_utc"])) > C.timedelta(minutes=5):
            return None, f"{f['home_team']} v {f['away_team']} is not the same match in the newest list"
        row, why = both(root, new, foot, s, strict=True)
        if why:
            return None, f"{f['home_team']} v {f['away_team']}: {why}"
        rows.append(row)
    if len({t for r in rows for t in (r["fixture"]["home_team_id"], r["fixture"]["away_team_id"])}) != 4 or {C.sydney_day(r["fixture"]["kickoff_utc"]) for r in rows} != {str(day)}:
        return None, "the two matches need four different teams and one Sydney day"
    ranking(root, rows, cutoff)
    a, b = (with_players(root, r, foot, squads, s) for r in ordered(*rows))
    base = X.five(a["_grid"], b["_grid"], "A")
    if base is None or sum(r[0] for r in base) < C.LEAST:
        return None, f"five lines cover less than {C.LEAST:.0%}" if base else "ten or more goals could outrank a line"
    others = scenarios(a, b, s)
    lines = X.five(a["_grid"], b["_grid"], X.MAIN, floor=C.LEAST)
    first, issued = first_kickoff([a["fixture"], b["fixture"]]), clock()
    if not cutoff <= issued <= first - C.LAST_LOCK:
        return None, "the deadline has passed"
    if any(issued > C.utc(r["market"]["expires"]) for r in (a, b)):
        return None, "a price list expired during the calculation"
    matches = []
    for r in (a, b):
        got = r["_market"]
        doubt, _ = K.doubts(got, s["market"])
        matches.append({**saved_row(r), "prices": K.plain(got["lists"], got["goal_lists"]), "bookmaker_doubts": doubt, "grid": r["_grid"].round(12).tolist(), "missing": missing(r),
                        "views": {"football": X.view(r["_football"]["grid"]), "bookmakers": X.view(r["market"]["grid"]), "combined": X.view(r["_grid"])}})
    body = {"day": str(day), "engine": "V67", "testing": True, "official": False, "route": route, "nomination": source, "cutoff": cutoff.isoformat(), "issued": issued.isoformat(), "first_kickoff": first.isoformat(),
            "fixtures": [a["fixture"], b["fixture"]], "matches": matches, "lines": X.D.text(lines), "chances": [round(r[0], 9) for r in lines], "about": X.about(a["_grid"], b["_grid"], lines, sum(r[0] for r in base)),
            "coverage": round(sum(r[0] for r in lines), 9), "calibrated": None, "calibrated_why": "too few finished V67 days to correct the raw figure", "line_rule": X.MAIN, "fifth_line_moved": lines != base,
            "stability": stability(a, b, lines, others), "training": {"results": foot.n, "sha256": foot.training}, **about_code(s)}
    rec = C.seal(body)
    fgrids = tuple(r["_football"]["grid"] for r in (a, b))
    private = {"day": str(day), "decision": rec["sha256"], "published": False, "note": "Research only. The day's one V67 pick is the decision file.",
               "rules": X.strategies(a["_grid"], b["_grid"], floor=C.LEAST, football=fgrids, scenarios=[(a["_grid"], b["_grid"], 1.), *((x, y, 1/max(len(others), 1)) for _, x, y in others)]),
               "sources": {name: X.D.text(X.five(x, y, "A") or []) for name, x, y in (("football only", *fgrids), ("bookmakers only", *(X.grid(r["market"]["grid"]) for r in (a, b))), *others)}}
    return (rec, C.seal(private)), None


def valid(rec, s=None):
    """Is this a genuine decision? Its seal, its times, both sources, four teams and its lines, worked out again."""
    try:
        if not C.intact(rec) or rec["official"] is not False or rec["engine"] != "V67" or len(rec["matches"]) != 2 or len(rec["lines"]) != 5 or len({tuple(x) for x in rec["lines"]}) != 5:
            return False
        cutoff, issued, first = C.utc(rec["cutoff"]), C.utc(rec["issued"]), first_kickoff(rec["fixtures"])
        if not cutoff <= issued <= first - C.LAST_LOCK or C.utc(rec["first_kickoff"]) != first or len({t for f in rec["fixtures"] for t in (f["home_team_id"], f["away_team_id"])}) != 4:
            return False
        for m in rec["matches"]:
            if not 0 < m["weight"]["bookmakers"] < 1 or len(m["market"]["bookmakers"]) < C.MIN_BOOKS or max(C.utc(m["market"]["newest_update"]), C.utc(m["market"]["newest_receipt"])) > cutoff:
                return False
        if any(C.sydney_day(f["kickoff_utc"]) != rec["day"] for f in rec["fixtures"]):
            return False
        a, b = (X.grid(m["grid"]) for m in rec["matches"])
        lines = X.five(a, b, rec["line_rule"], floor=C.LEAST)
        if X.D.text(lines) != rec["lines"] or abs(sum(r[0] for r in lines) - rec["coverage"]) > 1e-6 or rec["coverage"] < C.LEAST:
            return False
        if s and rec["settings"] == {k: v["sha256"] for k, v in s.items()}:
            return all(np.abs(grids_of(m, s)[2] - X.grid(m["grid"])).max() < 1e-7 for m in rec["matches"])
        return True
    except (*C.BAD, OSError):
        return False


def decide(root, day, fixtures, foot, squads, s, clock, route, source=None):
    """Write the day's one decision. (its state, why). A second writer finds the file and stops."""
    if decision(root, day):
        return "decided", None
    made, why = make_decision(root, day, fixtures, foot, squads, s, clock, route, source)
    if made is None:
        return "not yet", why
    rec, private = made
    if not valid(rec, s):
        raise ValueError("the decision failed its own check")
    if not C.write(path_of(root, "decisions", day), rec, once=True):
        return "decided", "another writer was first"
    C.write(path_of(root, "comparisons", day, "lock"), private, once=True)
    return "decided", None


def automatic(root, day, foot, s):
    """The best pair of the automatic route at this moment, or (None, why). Both kickoffs lie in one short slot."""
    now = foot.cutoff
    near = [f for f in day_list(root, now, day)[0] if C.LAST_LOCK <= C.stamp(f["ko"]) - now <= C.FALLBACK_OPENS + C.FALLBACK_GAP]
    rows, _, reasons, _ = evaluate(root, near, foot, s, strict=True)
    pairs, _ = ranking(root, rows, now)
    for _, _, i, j in pairs:
        two = [C.utc(rows[k]["fixture"]["kickoff_utc"]) for k in (i, j)]
        if min(two) - now <= C.FALLBACK_OPENS and max(two) - min(two) <= C.FALLBACK_GAP:
            return [r["fixture"] for r in ordered(rows[i], rows[j])], None
    return None, f"{len(rows)} of {len(near)} matches passed every check" + (f" ({'; '.join(f'{k}: {n}' for k, n in reasons.items())})" if reasons else "")


# ------------------------------------------------------------------ research around the decision

def register(root, day, foot, s, clock):
    """Every match of the day by both engines at one moment before kickoff, and football alone where prices are missing.
    These are the matches on which the engines are compared. They are not picks."""
    path = path_of(root, "combined", day)
    if path.exists():
        return "saved"
    matches, _ = day_list(root, foot.cutoff, day)
    rows, alone, reasons, _ = evaluate(root, matches, foot, s)
    issued = clock()
    rows, alone = ([r for r in some if C.utc(r["fixture"]["kickoff_utc"]) > issued] for some in (rows, alone))
    if not rows and not alone:
        return "no match"
    C.write(path, C.seal({"day": str(day), "cutoff": foot.cutoff.isoformat(), "issued": issued.isoformat(), "published": False, "matches": [saved_row(r) for r in rows], "football_only": alone, "refused": reasons,
                          "training": {"results": foot.n, "sha256": foot.training}, **about_code(s)}), once=True)
    return f"{len(rows)} by both engines, {len(alone)} by football alone"


def snapshot(root, day, stage, foot, squads, s, clock):
    """What the same calculation says closer to kickoff. Research: it never changes or replaces the decision."""
    rec, path = decision(root, day), path_of(root, "comparisons", day, stage)
    if rec is None or path.exists():
        return "saved" if rec else "no decision"
    first, body = C.utc(rec["first_kickoff"]), {"day": str(day), "stage": stage, "published": False, "decision": rec["sha256"], "cutoff": foot.cutoff.isoformat()}
    found, rows, whys = slate(root, foot.cutoff)[0], [], []
    for f in rec["fixtures"]:
        new = found.get(f["fixture_id"])
        row, why = both(root, new, foot, s, strict=True) if new else (None, "not in the newest list")
        if why:
            whys.append(f"{f['home_team']} v {f['away_team']}: {why}")
        else:
            rows.append(with_players(root, row, foot, squads, s))
    if whys:
        body.update(status="no forecast", why=whys)
    else:
        a, b = rows
        lines, old = X.five(a["_grid"], b["_grid"], X.MAIN, floor=C.LEAST), {tuple(x) for x in rec["lines"]}
        body.update(status="forecast", lines=X.D.text(lines or []), coverage=round(sum(r[0] for r in lines or ()), 9), lines_kept=len(old & {tuple(x) for x in X.D.text(lines or [])}),
                    matches=[{**saved_row(r), "moved": round(X.X.moved(r["_grid"], m["grid"]), 6), "lineups": [(r["players"] or {}).get(x, {}).get("lineup") for x in ("home", "away")],
                              "expected_goals": [X.view(m["grid"])["expected_goals"], X.view(r["_grid"])["expected_goals"]]} for r, m in zip(rows, rec["matches"])])
    body["issued"] = clock().isoformat()
    if C.utc(body["issued"]) >= first:                # finished after the first kickoff: worthless, not saved
        return "missed"
    C.write(path, C.seal({**body, **about_code(s)}), once=True)
    return body["status"]


def skip(root, day, now, whys, s):
    """The sealed note that a day has no V67 pick."""
    return C.write(path_of(root, "skips", day), C.seal({"day": str(day), "at": C.utc(now).isoformat(), "state": "no pick", "why": whys, **about_code(s)}), once=True)
