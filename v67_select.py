"""Which two matches, and the day's one decision. Only ``zz-pairs`` calls the functions that write here.

* **Every match counts.** The day's raw fixture list is the start. Each match is worked out by both engines or refused with
  the reason. No match is left out because it is not among the likeliest 14 or 24. Every pair of four different teams is compared.
* **Naming.** From 6 pm Sydney two days before the match day, normally by 9 pm, tried again until midnight when too little
  is known. It names two matches and shows no scores.
* **One moment.** Every match of a naming, a decision, a register or a snapshot is judged at the same cutoff. A price that is
  too old at that cutoff does not count, however good it was when it came. Expired ones are asked for again first.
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
import v67_diversification as diversification
import v67_football as F
import v67_market as K
import v67_math as X
import v67_players as P
import v67_trials as V

VERSION = "v67-select-2"
EXPIRED = "a price list expired during the calculation"
CODE = C.code_mark()                         # of the code this process runs, also when newer files arrive beside it
FIELDS = ("fixture_id", "kickoff_utc", "home_team_id", "away_team_id", "home_team", "away_team", "league_id", "league", "country")
SAME = ("fixture_id", "kickoff_utc", "home_team_id", "away_team_id")
MOVED = C.timedelta(minutes=5)               # a kickoff that differs by no more than this is still the same match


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


def open_matches(root, now, day):
    """The day's matches that could still enter a forecast at ``now``."""
    return [f for f in day_list(root, now, day)[0] if f["status"] == "NS" and f["ko"] > C.utc(now).timestamp() and senior(f)]


def price_table(root, now, day):
    """{"fresh", "expired", "none": [fixtures]} of the day's open matches at ``now``."""
    out = {"fresh": [], "expired": [], "none": []}
    for f in open_matches(root, now, day):
        out[K.state(root, wide(f), now)].append(f)
    return out


def prices_in(root, day, now):
    """Has the shared collector asked about every league of the day? From 9 pm the naming waits no longer, so it also works
    when that collector is off."""
    if now >= C.opens(day) + C.TARGET:
        return True
    note = C.read(C.Path(root) / "v47_pro_five" / "ahead_prices.json") or {}
    try:
        done = note["left"] == 0 or note.get("allowance_used") is True            # what cannot come any more is not waited for
        return note["day"] == str(day) and done and now - C.timedelta(hours=1) <= C.utc(note["at"]) <= now
    except C.BAD:
        return False


# ------------------------------------------------------------------ which match a forecast belongs to

def identity(fixtures):
    """What ties a forecast to its matches: number, home side, away side and kickoff of each, in the order of the forecast."""
    return [{k: str(f[k]) if k != "kickoff_utc" else C.utc(f[k]).isoformat() for k in SAME} for f in fixtures]


def same_fixture(a, b):
    """One match in two records: the same number, the same home and away side, and a kickoff within five minutes."""
    return all(str(a[k]) == str(b[k]) for k in ("fixture_id", "home_team_id", "away_team_id")) and abs(C.utc(a["kickoff_utc"]) - C.utc(b["kickoff_utc"])) <= MOVED


# ------------------------------------------------------------------ one match by both engines

def reliability(age, gap, absences, lineup):
    return (1 - .12*min(age/360, 1))*(1 - gap)*(1 if absences else .9)*(1 if lineup else .8)


def both(root, f, foot, s, *, at=None, until=None, neutral=False):
    """(one match worked out by both engines, None) or (what the football engine alone says, why there is no more).

    ``at``: the common cutoff of both engines and of every match beside this one. Prices must pass every limit at that very
    moment, at the naming as at the lock. Until 29 December 2026 the naming judged each price at its own receipt.
    ``until``: when the result is to be written. A price list that will have run out by then takes no part in the grid."""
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
    market, why = K.answer(root, w, now, s["market"], until=until)
    if market is None:
        return alone, why
    # What is saved is what is used: the grid is rounded first, so the record gives the same combination again.
    grid = X.grid(market["grid"]).round(10)
    q, method = X.combine(foot_says["grid"], grid, market["quoted"], s["weights"]["bookmaker"])
    gap = X.disagreement(foot_says["grid"], grid)
    if gap > C.MAX_GAP:
        return alone, "the two engines disagree about the result"
    return {**alone, "market": {"grid": grid.tolist(), "quoted": [X.text(c) for c in X.CELLS if market["quoted"][c]], "judged_at": now.isoformat(),
                                **{k: market[k] for k in ("rates", "rates_from", "bookmakers", "age_minutes", "ages", "newest_update", "newest_receipt", "expires", "first_expiry", "prices_sha256", "same_feed", "refused")}},
            "weight": {"football": round(1 - s["weights"]["bookmaker"], 6), "bookmakers": s["weights"]["bookmaker"]}, "method": method, "gap": round(gap, 6), "_grid": q, "_market": market, "_football": foot_says}, None


def grids_of(row, s, w=None):
    """(football, bookmakers, combined) of a saved row, worked out again from what it stores."""
    f, m, quoted = F.rebuilt(row["football"]["rates"], s["football"]["shape"]), X.grid(row["market"]["grid"]), np.zeros((X.G, X.G), dtype=bool)
    for score in row["market"]["quoted"]:
        quoted[X.cell(score)] = True
    return f, m, X.combine(f, m, quoted, row["weight"]["bookmakers"] if w is None else w)[0]


def evaluate(root, matches, foot, s, *, at=None, until=None):
    """(rows that both engines worked out, football-only rows, {reason: count}, [each refused match and why])."""
    rows, alone, refused = [], [], []
    for f in matches:
        try:
            got, why = both(root, f, foot, s, at=at, until=until)
        except C.BAD as exc:                   # one unreadable match must not cost the others
            got, why = None, "could not be worked out: " + type(exc).__name__
        if why is None:
            rows.append(got)
            continue
        refused.append({"fixture_id": str(f["id"]), "match": f"{f['home']} v {f['away']}", "league": f["league"], "kickoff_utc": C.stamp(f["ko"]).isoformat(), "why": why})
        if why.startswith("prices"):
            last = K.received(root, f["id"], C.utc(at or foot.cutoff))
            refused[-1]["prices_received"] = last and last.isoformat()
        if got:
            alone.append({**got, "why": why})
    return rows, alone, dict(sorted(Counter(r["why"] for r in refused).items())), refused


def counts(row, at):
    """Does every single price list in the row's grid still count at ``at``? Three other valid lists are no excuse for an old one."""
    return C.utc(row["market"]["first_expiry"]) >= C.utc(at)


def renewed(root, rows, matches, foot, s, clock):
    """(rows whose every price counts now, rows that lost too many, the moment). A row with a list that ran out while the
    others were worked out is made again without that list."""
    by, gone, at = {str(f["id"]): f for f in matches}, [], clock()
    for _ in range(3):
        old = [r for r in rows if not counts(r, at)]
        if not old:
            break
        fresh = {}
        for r in old:
            fid = r["fixture"]["fixture_id"]
            try:
                got, why = both(root, by[fid], foot, s, until=at + C.PRICE_LEAD)
            except C.BAD:
                got, why = None, "could not be worked out"
            fresh[fid] = got if why is None else None
        gone += [r for r in old if fresh[r["fixture"]["fixture_id"]] is None]
        rows = [r for r in (fresh.get(r["fixture"]["fixture_id"], r) for r in rows) if r is not None]
        at = clock()
    return [r for r in rows if counts(r, at)], gone + [r for r in rows if not counts(r, at)], at


def saved_row(row):
    return {k: v for k, v in row.items() if not k.startswith("_")}


def with_trials(rows, s, trials):
    """Adds what the private trials say about each match (``v67_trials``). Returns every match's bookmaker doubts. A trial that
    cannot be worked out is left out. It never costs the match."""
    doubts = []
    for row in rows:
        doubt = K.doubts(row["_market"], s["market"])[0]
        doubts.append(doubt)
        try:
            row["trial"] = V.evidence(row, doubt, trials) if trials else None
        except C.BAD:
            row["trial"] = None
    return doubts


KNOWN = ("both teams' last 20 matches", "five bookmakers", "prices of the last three hours", "absences", "home line-up", "away line-up")


def completeness(row):
    """{"known", "of", "missing"}: how much of what matters was really there. Counted, never filled in and without weight."""
    p = row.get("players") or {}
    has = (min(row["football"]["matches_known"]) >= 20, len(row["market"]["bookmakers"]) >= 5, row["market"]["age_minutes"] <= 180, (p.get("absences") or {}).get("state") in ("reported", "none listed"),
           *((p.get(side) or {}).get("lineup") == "confirmed" for side in ("home", "away")))
    return {"known": sum(has), "of": len(KNOWN), "missing": [k for k, ok in zip(KNOWN, has) if not ok]}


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
    base = {tuple(x) for x in X.D.text(X.five(a["_grid"], b["_grid"], "A") or [])}
    without = {name: X.five(x, y, "A") for name, x, y in others if name.startswith("without ")}
    return {"bookmakers_that_change_a_line": sorted(name[8:] for name, x in without.items() if x is None or {tuple(y) for y in X.D.text(x)} != base), "bookmakers_left_out_in_turn": len(without), "variants": len(others), "lines_kept_least": min(kept, default=None), "lines_kept_mean": round(sum(kept)/len(kept), 3) if kept else None,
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
    rows, alone, reasons, refused = evaluate(root, matches, foot, s, until=max(now, clock()) + C.PRICE_LEAD)
    rows, gone, made = renewed(root, rows, matches, foot, s, clock)
    for r in gone:
        why = "prices: expired during the calculation"
        reasons[why] = reasons.get(why, 0) + 1
        refused.append({"fixture_id": r["fixture"]["fixture_id"], "match": named(r), "league": r["fixture"]["league"], "kickoff_utc": r["fixture"]["kickoff_utc"], "why": why})
        alone.append({k: r[k] for k in ("fixture", "football")} | {"why": why})
    if len(rows) < C.LEAST_MATCHES:
        return None, f"{len(rows)} of {len(matches)} matches were worked out by both engines, at least {C.LEAST_MATCHES} are needed" + (f" ({'; '.join(f'{k}: {n}' for k, n in sorted(reasons.items()))})" if reasons else "")
    pairs, compared = ranking(root, rows, now)
    if not pairs:
        return None, f"no pair of four different teams reached {C.LEAST:.0%}"
    value, coverage, i, j = pairs[0]
    a, b = ordered(rows[i], rows[j])
    lines = X.five(a["_grid"], b["_grid"], X.MAIN, floor=C.LEAST)
    plain = X.best_pairs([r["_grid"] for r in rows], [(r["fixture"]["home_team_id"], r["fixture"]["away_team_id"]) for r in rows], None, C.LEAST)[0][0]
    if not made < late:
        return None, "the match day has begun"
    asked = refresh_note(root, day)
    for r in refused:
        tried = (asked.get("attempts") or {}).get(r["fixture_id"])
        if tried:
            r["asked_again"] = tried
    trials = V.settings(root)
    doubts = with_trials(rows, s, trials)
    try:
        private = V.choices(rows, doubts, trials) if trials else None
    except C.BAD:
        private = None
    grids = C.seal({"day": str(day), "cutoff": now.isoformat(), "matches": [saved_row(r) for r in rows], "football_only": alone, "choices": private, "trials": trials and trials["sha256"], **about_code(s)})
    words = lambda p: {"matches": [named(rows[k]) for k in p[2:]], "ranking_value": round(p[0], 6), "coverage": round(p[1], 6)}          # noqa: E731
    body = {"day": str(day), "testing": True, "official": False, "cutoff": now.isoformat(), "made": made.isoformat(), "pair": [r["fixture"] for r in (a, b)], "scores": "not published. They are worked out again and locked at midnight Sydney of the match day",
            "coverage": round(sum(r[0] for r in lines), 9), "ranking": {"rule": "coverage of the five likeliest lines times both discounts", "value": round(value, 9), "coverage": round(coverage, 9), "is_a_chance": False, "discounts": [r["reliability"] for r in (a, b)],
                                                                       "lock_chance": lock_record(root)},
            "listed": len(matches), "worked_out": len(rows), "football_only": len(alone), "pairs_compared": compared, "pairs_eligible": len(pairs), "refused": reasons, "refused_matches": refused,
            "next_best": [words(p) for p in pairs[1:6]], "best_by_coverage_alone": words(plain), "same_as_coverage_alone": {plain[2], plain[3]} == {i, j}, "stability": stability(a, b, lines, scenarios(a, b, s)),
            "why_these": why_these(a, b, coverage, len(rows), compared), "price_rule": C.PRICE_RULE, "prices": price_note(rows, made), "refresh": {k: asked.get(k) for k in ("requests", "saved", "blocked")}, "feed": {"newest": about["newest"].isoformat() if about["newest"] else None}, "training": {"results": foot.n, "sha256": foot.training}, "grids_sha256": grids["sha256"], **about_code(s)}
    return (C.seal(body), grids), None


def refresh_note(root, day):
    """What ``v67_collect`` wrote about asking for expired prices again before the naming, or {}."""
    return C.read(C.folder(root) / "usage" / f"{day}-naming-prices.json") or {}


def price_note(rows, at):
    """How old the prices behind a choice were at its cutoff, and how long every one of them still counted when it was made."""
    left = [(C.utc(r["market"]["first_expiry"]) - C.utc(at)).total_seconds()/60 for r in rows]
    return {"judged_at": rows[0]["market"]["judged_at"], "matches": len(rows), "expired": sum(x < 0 for x in left), "oldest_update_minutes": max(r["market"]["ages"]["update"]["oldest"] for r in rows),
            "oldest_receipt_minutes": max(r["market"]["ages"]["receipt"]["oldest"] for r in rows), "soonest_expiry_minutes": round(min(left), 1)}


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


def same_match(f, new):
    """Is ``new`` (a row of the newest list) still the match that was named?"""
    return same_fixture(f, wide(new))


def make_decision(root, day, fixtures, foot, squads, s, clock, route, source=None):
    """((the sealed decision, the private comparison), None) or (None, why not). Nothing is written here."""
    cutoff, found = foot.cutoff, slate(root, foot.cutoff)[0]
    until = max(cutoff, clock()) + C.PRICE_LEAD
    rows = []
    for f in fixtures:
        new = found.get(str(f["fixture_id"]))
        if new is None or not same_match(f, new):
            return None, f"{f['home_team']} v {f['away_team']} is not the same match in the newest list"
        row, why = both(root, new, foot, s, until=until)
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
    with_trials((a, b), s, V.settings(root))
    lines = X.five(a["_grid"], b["_grid"], X.MAIN, floor=C.LEAST)
    first, issued = first_kickoff([a["fixture"], b["fixture"]]), clock()
    if not cutoff <= issued <= first - C.LAST_LOCK:
        return None, "the deadline has passed"
    if not all(counts(r, issued) for r in (a, b)):
        return None, EXPIRED
    matches = []
    for r in (a, b):
        got = r["_market"]
        doubt, _ = K.doubts(got, s["market"])
        row = saved_row(r)
        row["market"] = {**row["market"], "at_lock": price_ages(r, issued)}
        matches.append({**row, "prices": K.plain(got["lists"], got["goal_lists"]), "bookmaker_doubts": doubt, "handicaps": K.handicaps(K.answers(root, r["fixture"]["fixture_id"]), r["fixture"], cutoff, got["grid"]), "completeness": completeness(r), "grid": r["_grid"].round(12).tolist(), "missing": missing(r),
                        "views": {"football": X.view(r["_football"]["grid"]), "bookmakers": X.view(r["market"]["grid"]), "combined": X.view(r["_grid"])}})
    body = {"day": str(day), "engine": "V67", "testing": True, "official": False, "route": route, "nomination": source, "cutoff": cutoff.isoformat(), "issued": issued.isoformat(), "first_kickoff": first.isoformat(),
            "fixtures": [a["fixture"], b["fixture"]], "matches": matches, "lines": X.D.text(lines), "chances": [round(r[0], 9) for r in lines], "about": X.about(a["_grid"], b["_grid"], lines, sum(r[0] for r in base)),
            "coverage": round(sum(r[0] for r in lines), 9), "calibrated": None, "calibrated_why": "too few finished V67 days to correct the raw figure", "line_rule": X.MAIN, "fifth_line_moved": lines != base,
            "stability": stability(a, b, lines, others), "training": {"results": foot.n, "sha256": foot.training}, **about_code(s)}
    rec = C.seal(body)
    fgrids = tuple(r["_football"]["grid"] for r in (a, b))
    alone = {}                                   # all three sources on the same two matches, at one cutoff, under the line rule in use
    for name, x, y in (("football only", *fgrids), ("bookmakers only", *(X.grid(r["market"]["grid"]) for r in (a, b))), *others):
        own = X.five(x, y, X.MAIN, floor=C.LEAST)
        alone[name] = X.D.text(own or [])
    private = {"day": str(day), "decision": rec["sha256"], "identity": identity(rec["fixtures"]), "published": False, "note": "Research only. The day's one V67 pick is the decision file.",
               "rules": X.strategies(a["_grid"], b["_grid"], floor=C.LEAST, football=fgrids, scenarios=[(a["_grid"], b["_grid"], 1.), *((x, y, 1/max(len(others), 1)) for _, x, y in others)]),
               "source_rule": X.MAIN, "sources": alone}
    # Use the same rounded grids available to the independent audit. Research cannot block a lock.
    try:
        adaptive = diversification.trial(*(m["grid"] for m in rec["matches"]))
        if adaptive and adaptive["baseline"] == rec["lines"]:
            private["adaptive"] = adaptive
        else:
            private["adaptive_error"] = "baseline mismatch"
    except Exception as exc:  # noqa: BLE001
        private["adaptive_error"] = type(exc).__name__
    return (rec, C.seal(private)), None


def price_ages(row, at):
    """The accepted prices' ages again at another moment, so a record says how old they were when the lines were written."""
    more = (C.utc(at) - C.utc(row["market"]["judged_at"])).total_seconds()/60
    return {"at": C.utc(at).isoformat(), "ages": {k: {n: round(x + more, 1) for n, x in v.items()} for k, v in row["market"]["ages"].items()},
            "expires_in_minutes": round((C.utc(row["market"]["first_expiry"]) - C.utc(at)).total_seconds()/60, 1)}


def valid(rec, s=None):
    """Is this a genuine decision? Its seal, its times, both sources, four teams and its lines, worked out again."""
    try:
        if not C.intact(rec) or rec["official"] is not False or rec["engine"] != "V67" or len(rec["matches"]) != 2 or len(rec["lines"]) != 5 or len({tuple(x) for x in rec["lines"]}) != 5:
            return False
        cutoff, issued, first = C.utc(rec["cutoff"]), C.utc(rec["issued"]), first_kickoff(rec["fixtures"])
        if not cutoff <= issued <= first - C.LAST_LOCK or C.utc(rec["first_kickoff"]) != first or len({t for f in rec["fixtures"] for t in (f["home_team_id"], f["away_team_id"])}) != 4:
            return False
        if (len(rec["fixtures"]) != 2 or len({str(f["fixture_id"]) for f in rec["fixtures"]}) != 2
                or identity(rec["fixtures"]) != identity([m["fixture"] for m in rec["matches"]])):
            return False
        for m in rec["matches"]:
            if not 0 < m["weight"]["bookmakers"] < 1 or len(m["market"]["bookmakers"]) < C.MIN_BOOKS or max(C.utc(m["market"]["newest_update"]), C.utc(m["market"]["newest_receipt"])) > cutoff:
                return False
            if "first_expiry" in m["market"] and not counts(m, issued):         # records before 30 December 2026 do not say it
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


def last_look(root, rec, at):
    """Why a finished decision may not be written at ``at``, or None: the deadline, both fixtures in the newest list, and every
    price list in both grids, looked at again from the files."""
    if at > first_kickoff(rec["fixtures"]) - C.LAST_LOCK:
        return "the deadline has passed"
    found = slate(root, at)[0]
    for f, m in zip(rec["fixtures"], rec["matches"]):
        new, name = found.get(f["fixture_id"]), f"{f['home_team']} v {f['away_team']}"
        if new is None or not same_match(f, new):
            return f"{name} is not the same match in the newest list"
        if new["status"] != "NS":
            return f"{name}: not scheduled: {new['status']}"
        if not counts(m, at):
            return EXPIRED
        lost = K.no_longer(root, f, at, m["prices"])
        if lost:
            return f"{name}: newer prices arrived or ended the lists of " + ", ".join(lost)
    return None


def decide(root, day, fixtures, foot, squads, s, clock, route, source=None):
    """Write the day's one decision. (its state, why). A second writer finds the file and stops.

    Both fixtures and every price list are looked at again right before the file is written. A list that ran out meanwhile is
    left out and everything is worked out again at once. Later than the deadline nothing is written."""
    if decision(root, day):
        return "decided", None
    why = EXPIRED
    for _ in range(3):
        made, why = make_decision(root, day, fixtures, foot, squads, s, clock, route, source)
        if made is None:
            if why == EXPIRED:
                continue
            return "not yet", why
        rec, private = made
        if not valid(rec, s):
            raise ValueError("the decision failed its own check")
        at = clock()
        why = last_look(root, rec, at)
        if why == EXPIRED:
            continue
        if why:
            return "not yet", why
        if not C.write(path_of(root, "decisions", day), rec, once=True):
            return "decided", "another writer was first"
        C.write(path_of(root, "comparisons", day, "lock"), C.seal({**private, "last_look": {"at": C.utc(at).isoformat(), "fixtures": "unchanged", "prices": "every list counted"}}), once=True)
        return "decided", None
    return "not yet", why


def slot_matches(root, now, day):
    """The matches of the next automatic slot while its prices can still be asked for: 50 to 25 minutes before its first
    kickoff, every match that starts at most 20 minutes after it, and only where two or more can form a pair."""
    ahead = [f for f in open_matches(root, now, day) if C.stamp(f["ko"]) - now > C.FALLBACK_OPENS]
    if not ahead or C.stamp(ahead[0]["ko"]) - now > C.FALLBACK_OPENS*2:
        return []
    some = [f for f in ahead if f["ko"] - ahead[0]["ko"] <= C.FALLBACK_GAP.total_seconds()]
    return some if len(some) > 1 else []


def automatic(root, day, foot, s):
    """The best pair of the automatic route at this moment, or (None, why). Both kickoffs lie in one short slot."""
    now = foot.cutoff
    near = [f for f in day_list(root, now, day)[0] if C.LAST_LOCK <= C.stamp(f["ko"]) - now <= C.FALLBACK_OPENS + C.FALLBACK_GAP]
    rows, _, reasons, _ = evaluate(root, near, foot, s, until=now + C.PRICE_LEAD)
    pairs, _ = ranking(root, rows, now)
    for _, _, i, j in pairs:
        two = [C.utc(rows[k]["fixture"]["kickoff_utc"]) for k in (i, j)]
        if min(two) - now <= C.FALLBACK_OPENS and max(two) - min(two) <= C.FALLBACK_GAP:
            return [r["fixture"] for r in ordered(rows[i], rows[j])], None
    return None, f"{len(rows)} of {len(near)} matches passed every check" + (f" ({'; '.join(f'{k}: {n}' for k, n in reasons.items())})" if reasons else "")


# ------------------------------------------------------------------ research around the decision

def register_opens(root, day, now):
    """When the day's register is sealed: at midnight Sydney, or an hour before a first kickoff that comes sooner after it.
    Until 29 December 2026 it was always midnight, so a match at midnight was never in it."""
    first = min((f["ko"] for f in open_matches(root, now, day)), default=None)
    start = C.midnight(day)
    return start if first is None else min(start, C.stamp(first) - C.REGISTER_LEAD)


def register(root, day, foot, s, clock):
    """Every match of the day by both engines at one moment before kickoff, and football alone where prices are missing.
    These are the matches on which the engines are compared. They are not picks."""
    path = path_of(root, "combined", day)
    if path.exists():
        return "saved"
    matches, _ = day_list(root, foot.cutoff, day)
    rows, alone, reasons, _ = evaluate(root, matches, foot, s, until=max(foot.cutoff, clock()) + C.PRICE_LEAD)
    rows, gone, issued = renewed(root, rows, matches, foot, s, clock)
    if gone:
        reasons["prices: expired during the calculation"] = len(gone)
        alone += [{k: r[k] for k in ("fixture", "football")} | {"why": "prices: expired during the calculation"} for r in gone]
    rows, alone = ([r for r in some if C.utc(r["fixture"]["kickoff_utc"]) > issued] for some in (rows, alone))
    if not rows and not alone:
        return "no match"
    with_trials(rows, s, V.settings(root))
    C.write(path, C.seal({"day": str(day), "cutoff": foot.cutoff.isoformat(), "issued": issued.isoformat(), "published": False, "matches": [saved_row(r) for r in rows], "football_only": alone, "refused": reasons,
                          "shape": s["football"]["shape"],
                          "training": {"results": foot.n, "sha256": foot.training}, **about_code(s)}), once=True)
    return f"{len(rows)} by both engines, {len(alone)} by football alone"


def belongs(snap, source):
    """Was this snapshot made for ``source``, a naming or a decision? By the seals it names, never by the day alone."""
    if "pair" in source:
        return snap.get("nomination") == source["sha256"]
    return snap.get("decision") == source["sha256"] or bool(source.get("nomination")) and snap.get("nomination") == source["nomination"]


def snapshot_path(root, day, stage, source):
    """The file of one moment of one pair. A day whose first pair was withdrawn keeps that pair's file, and the pair that took
    its place gets its own, so neither is ever read as the other's."""
    path = path_of(root, "comparisons", day, stage)
    old = C.read(path)
    return path if old is None or belongs(old, source) else path_of(root, "comparisons", day, f"{stage}-{source['sha256'][:10]}")


def open_source(root, day):
    """The record a snapshot of ``day`` works on now: the decision, or before it the naming that still stands."""
    return decision(root, day) or (None if withdrawn(root, day) else nomination(root, day))


def snapshot(root, day, stage, foot, squads, s, clock, last=True):
    """What the same calculation says at a named moment before kickoff. Research: it never changes or replaces the decision.

    Before the lock it works on the named pair and says so. It is no decision then, and the lock does not read it. ``last``:
    False while there is still time to try again, so an answer that is about to arrive is not written off."""
    rec, source = decision(root, day), open_source(root, day)
    path = source and snapshot_path(root, day, stage, source)
    if source is None or path.exists():
        return "saved" if source else "no pair"
    pair = source["fixtures"] if rec else source["pair"]
    first, body = first_kickoff(pair), {"day": str(day), "stage": stage, "published": False, "basis": "decision" if rec else "nomination", "decision": rec and rec["sha256"], "nomination": rec["nomination"] if rec else source["sha256"], "identity": identity(pair), "line_rule": X.MAIN, "cutoff": foot.cutoff.isoformat()}
    found, rows, whys = slate(root, foot.cutoff)[0], [], []
    for f in pair:
        new = found.get(f["fixture_id"])
        row, why = both(root, new, foot, s, until=max(foot.cutoff, clock()) + C.PRICE_LEAD) if new and same_match(f, new) else (None, "not the same match in the newest list")
        if why:
            whys.append(f"{f['home_team']} v {f['away_team']}: {why}")
        else:
            rows.append(with_players(root, row, foot, squads, s))
    if not whys and not all(counts(r, clock()) for r in rows):
        whys.append(EXPIRED)
    if whys and not last:
        return "waiting"
    if whys:
        body.update(status="no forecast", why=whys)
    else:
        a, b = rows                              # in the order of ``identity``
        lines, old = X.five(a["_grid"], b["_grid"], X.MAIN, floor=C.LEAST), {tuple(x) for x in rec["lines"]} if rec else None
        before = [m["grid"] for m in rec["matches"]] if rec else [None, None]
        body.update(status="forecast", lines=X.D.text(lines or []), coverage=round(sum(r[0] for r in lines or ()), 9), lines_kept=None if old is None else len(old & {tuple(x) for x in X.D.text(lines or [])}),
                    matches=[{**saved_row(r), "moved": None if g is None else round(X.X.moved(r["_grid"], g), 6), "lineups": [(r["players"] or {}).get(x, {}).get("lineup") for x in ("home", "away")],
                              "expected_goals": [g and X.view(g)["expected_goals"], X.view(r["_grid"])["expected_goals"]]} for r, g in zip(rows, before)])
    body["issued"] = clock().isoformat()
    if C.utc(body["issued"]) >= first:                # finished after the first kickoff: worthless, not saved
        return "missed"
    C.write(path, C.seal({**body, **about_code(s)}), once=True)
    return body["status"]


def skip(root, day, now, whys, s):
    """The sealed note that a day has no V67 pick."""
    return C.write(path_of(root, "skips", day), C.seal({"day": str(day), "at": C.utc(now).isoformat(), "state": "no pick", "why": whys, **about_code(s)}), once=True)
