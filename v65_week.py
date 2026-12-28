"""V65 looks a week ahead (owner, 28 December 2026: choose and research a day, two days or a week in advance).

For every Sydney day of the coming week it keeps the pair it likes best now, so the agents can research both matches
long before the day. A favourite is not a pick. It may change while more bookmakers publish and prices move, until
``v65_early`` names the day's pair 30 to 54 hours ahead from every match of that day.

* ``collect`` (live loop): the fixtures and all exact-score prices of the next eight dates, three times a day,
  about 40 requests a sweep. Until 28 December nobody asked that early and the documents said such prices do not exist. A check
  of every league that day found three or more bookmakers for about 200 matches up to eight days ahead. Right after a
  date the full price lists of its ``SHORT`` most promising matches of each day follow, where they are fresh enough.
* ``task`` (zz-pairs): the best pair of each day. V65's own grid where the full lists pass the ordinary limits. Several
  days ahead bookmakers often update less than every six hours. Such a match is then estimated from its exact-score
  prices alone and says so. The official choice never does that: it needs lists that pass every limit.
* Every new favourite is saved once under ``weekly/``, to compare early choices with later ones when they are graded.

Low-scoring leagues such as Egypt, Algeria or Tunisia are often priced only a day or two before. That is why the final
choice waits: a pair fixed a week ahead would miss them.
"""
from datetime import timedelta
import math
from pathlib import Path

import v65_early as early

FORM = 2                                 # of the saved lists: 2 also holds the chance of every score
FOLDER = "week"                          # data/v47_pro_five/<this>: one list per UTC date
DATES = range(1, 9)                      # UTC dates after today
LIST_AGE, RETRY = timedelta(hours=8), timedelta(hours=1)
PAGES = 15                               # price pages a date: ten matches each
SHORT = 8                                # matches a Sydney day with full price lists
FULL_AGE, AGAIN = timedelta(hours=20), timedelta(hours=5)     # full lists once a day; sooner when the last were too old to use
JUST = timedelta(hours=2)                # full lists are asked for this soon after the date's own answer
PRICES_ONLY = .9                         # discount of a match estimated from prices alone
PER_CYCLE, DAILY, SHARE = 8, 240, .60    # full lists a cycle; requests a UTC day; only below this share of the account
AHEAD = timedelta(days=9)
PRICE_AGE = timedelta(hours=30)
STAY = 1.03                              # a new pair must beat the present favourite by this much
FRESH = timedelta(hours=6)               # a day is worked out again after this, or when it has newer prices
SECONDS = 40.


def _base(root):
    return Path(root) / "v47_pro_five" / FOLDER


def days(now):
    """The Sydney days that still wait for their name: from tomorrow to a week ahead."""
    from datetime import date
    import v59_owner_pair as owner
    today = date.fromisoformat(owner.sydney_day(now))
    ahead = ((today + timedelta(days=i)).isoformat() for i in range(1, 8))
    return [d for d in ahead if d >= early.FIRST and now < early.opens(d)]


def fixtures(root, now):
    """{fixture id: listed match with early prices}, from the newest list of each date."""
    import v47_pro_five as V
    out = {}
    for path in sorted(_base(root).glob("????-??-??.json")):
        rec = early._read(path) or {}
        for f in rec.get("fixtures") or []:
            try:
                if now < V.utc(f["kickoff_utc"]) <= now + AHEAD:
                    out[str(f["fixture_id"])] = {**f, "model_key": "market_only", "forecast_id": None, "input_digest": None, "captured_at_utc": now.isoformat(), "seen": rec["fetched_at_utc"]}
            except (KeyError, TypeError, ValueError):
                continue
    return out


def shortlist(root, now, day):
    """The day's matches with the most concentrated early prices, best first."""
    import v47_pro_five as V
    mine = [f for f in fixtures(root, now).values() if V.sydney_day(f["kickoff_utc"]) == day and f["books"] >= 3]
    return sorted(mine, key=lambda f: (-f["five"], str(f["fixture_id"])))[:SHORT]


# ------------------------------------------------------------------ prices

def _priced(raw, f, received):
    """(bookmakers, how many of them the ordinary age limit still accepts, chance the prices put on the five likeliest
    scores, the chance of every score) of one match in a date's answer."""
    import v62_prices as P
    import v47_pro_five as V
    from correct_score_market import parse_correct_score_quotes
    got = parse_correct_score_quotes(raw, V._fixture_identity(f), observed_at=received, verified_provider_fetched_at=received.isoformat(), max_age_hours=48)
    at = received + timedelta(seconds=1)
    market = V.market_distribution(got["quotes"], cutoff=at, kickoff=f["kickoff_utc"], coherent=True) if got.get("ready") else None
    if not market:
        return 0, 0, 0., {}
    fresh = P.evaluate(got["quotes"], cutoff=at, kickoff=f["kickoff_utc"], fixture_id=f["fixture_id"])["accepted"]
    return len(market["bookmakers"]), fresh, round(sum(sorted(market["probs"].values(), reverse=True)[:5]), 5), {f"{h}-{a}": round(p, 5) for (h, a), p in market["probs"].items() if p >= .0005}


def _sweep(root, now, api, date):
    """Fixtures and exact-score prices of one UTC date. Nothing is written when the list itself did not arrive."""
    import v47_pro_five as V
    import v47_worldwide as W
    import v51_sources as S
    listed = api.get("/fixtures", {"date": date}, max_age=3600)
    if not listed:
        return False
    keep = set(W.ranked_leagues(root)) | {str(x) for x in V.LEAGUE_IDS.values()}
    raw, whole = [], False
    for page in range(1, PAGES + 1):
        rows = api.get("/odds", {"date": date, "bet": 10, **({"page": page} if page > 1 else {})}, max_age=600) if api.ready else None
        if rows is None:
            break
        raw += rows
        if len(rows) < 10:
            whole = True
            break
    received, by_id, out, known = S.receipt_time(api, now), {}, [], 0
    for item in raw:
        by_id.setdefault(str((item.get("fixture") or {}).get("id")), []).append(item)
    for item in listed:
        try:
            f = {**W._compact(item), "provider": "API-Football"}
            f["competition"] = " · ".join(x for x in (f.get("country"), f.get("league")) if x)
            if str(f["league_id"]) not in keep or f["status"] not in ("NS", "TBD") or f["home_team_id"] == f["away_team_id"] or not W.exact_score_pool(f):
                continue
            known += 1
            f["books"], f["fresh"], f["five"], f["scores"] = _priced(by_id.get(str(f["fixture_id"]), []), f, received)
            if f["books"]:
                out.append(f)
        except (KeyError, TypeError, ValueError):
            continue
    W._write(_base(root) / f"{date}.json", {"date": date, "form": FORM, "fetched_at_utc": received.isoformat(), "whole": whole, "listed": known,
                                          "fixtures": sorted(out, key=lambda f: (f["kickoff_utc"], str(f["fixture_id"])))})
    return True


def wanted(root, f, now):
    """True when a match needs its full price lists now: the date's own answer just showed three lists inside the ordinary
    limits, and there are none for a day or the last ones were already too old when they arrived."""
    import v47_pro_five as V
    import v62_prices as P
    if f["fresh"] < 3 or now - V.utc(f["seen"]) > JUST:
        return False
    at = early._moment(root, f["fixture_id"], now, FULL_AGE)
    return at is None or now - at >= AGAIN and not P.for_fixture(root, f, at)["ok"]


def collect(root, now, api, account):
    """Up to ``PER_CYCLE`` full price lists, or one date, a cycle. After everything a lock needs, and never with priority."""
    import v47_pro_five as V
    import v47_worldwide as W
    import v51_sources as S
    now, report = V.utc(now), {"dates": 0, "matches": 0, "requests": 0}
    if api is None or not api.ready or getattr(api, "urgent_only", False) or not S.headroom(account, SHARE) or not early.switched_on(root):
        return {**report, "status": "no room"}
    base = _base(root)
    used = (W._read(base / "requests.json", {}) or {}).get(now.date().isoformat(), 0)
    if used >= DAILY:
        return {**report, "status": "daily limit"}
    start = api.calls
    try:
        attempts = V._Attempts(base, now)
        for day in days(now):
            for f in shortlist(root, now, day):
                if report["matches"] < PER_CYCLE and api.ready and wanted(root, f, now) and not attempts.recent(str(f["fixture_id"]), AGAIN):
                    attempts.mark(str(f["fixture_id"]))          # an empty answer is not asked again every cycle
                    report["matches"] += 1
                    S.refresh_odds(root, api, f, now)
        due = None
        for n in DATES if not report["matches"] else ():
            date = (now.date() + timedelta(days=n)).isoformat()
            old = W._read(base / f"{date}.json") or {}
            if old.get("form") != FORM or now - V.utc(old["fetched_at_utc"]) >= (LIST_AGE if old.get("whole") else RETRY):
                due = date
                break
        if due:
            report["dates"] = int(_sweep(root, now, api, due))
        for path in base.glob("????-??-??.json"):
            if path.stem < now.date().isoformat():
                path.unlink()
    finally:
        report["requests"] = api.calls - start
        if report["requests"]:
            W._write(base / "requests.json", {now.date().isoformat(): used + report["requests"]})
    return {**report, "status": "ok"}


# ------------------------------------------------------------------ the favourite of each day

def _folder(root):
    return Path(root) / "zz_agents" / "v65"


def saved(root):
    from zz_agent_tools import read
    return read(_folder(root) / "week.json") or {}


def favourites(root, now):
    """The matches of the week's favourite pairs that have not started, soonest first, for the agents' research."""
    import v47_pro_five as V
    rows = {str(g["fixture_id"]): g for d in (saved(root).get("days") or {}).values() for g in d.get("games") or ()}
    return sorted((g for g in rows.values() if V.utc(g["kickoff_utc"]) > now), key=lambda g: (V.utc(g["kickoff_utc"]), str(g["fixture_id"])))


def _same(a, b):
    return sorted(str(g["fixture_id"]) for g in a) == sorted(str(g["fixture_id"]) for g in b)


def from_prices(f):
    """A match without usable full lists: its exact-score prices as they are, with the discounts of a match about which
    nothing else is known. For a favourite only."""
    import v47_pro_five as V
    import v56_double as base
    probs = {tuple(map(int, s.split("-"))): p for s, p in (f.get("scores") or {}).items()}
    if len(probs) < 10:
        return None
    return {"fixture": f, "grid": base.model.to_matrix(probs).tolist(), "state": "prices", "bookmakers": f["books"], "as_of": V.utc(f["seen"]).isoformat(),
            "reliability": PRICES_ONLY*base.reliability(360, 0., False, False)}


def favourite(root, now, day, before=None):
    """The day's best pair now, in the form that is saved, or the reason there is none."""
    import v47_pro_five as V
    pool = {str(f["fixture_id"]): f for f in shortlist(root, now, day)}
    listed = [f for f in fixtures(root, now).values() if V.sydney_day(f["kickoff_utc"]) == day]
    made, _ = early.legs(root, now, day, pool=pool, age=PRICE_AGE)
    whole = {str(x["fixture"]["fixture_id"]) for x in made}
    made += [x for f in pool.values() if str(f["fixture_id"]) not in whole and (x := from_prices(f))]
    pairs = early.ranked(made)
    out = {"made_at": now.isoformat(), "priced": len(listed), "worked_out": len(whole), "from_prices": len(made) - len(whole), "pairs": len(pairs), "names_from": early.opens(day).isoformat()}
    if not pairs:
        return {**out, "games": [], "reason": "no pair with enough bookmakers yet"}
    best = pairs[0]
    if before and before.get("games"):
        held = next((p for p in pairs if _same([x["fixture"] for x in p[3:]], before["games"])), None)
        best = held if held and best[0] < held[0]*STAY else best
    found = {k: v for k, v in early.described(best[3], best[4]).items() if k != "legs"}
    since = before["since"] if before and _same(before.get("games") or (), found["games"]) else now.isoformat()
    return {**out, **found, "basis": "V65" if all(str(x["fixture"]["fixture_id"]) in whole for x in best[3:]) else "prices", "since": since, "hours_ahead": round((min(V.utc(g["kickoff_utc"]) for g in found["games"]) - now)/timedelta(hours=1), 1)}


def task(ctx):
    """zz-pairs: work out the favourite of each day of the week that has newer prices, a few days a run."""
    import time
    import v47_pro_five as V
    import v65_double as v65
    from zz_agent_tools import write
    root, now = Path(ctx.root), ctx.now
    if not (early.switched_on(root, ctx.env) and v65.enabled(root, ctx.env)):
        return {"summary": "The week ahead · switched off", "metrics": {"on": False}}
    if early.lock_near(root, now):
        return {"summary": "The week ahead · a lock comes first", "metrics": {"on": True, "waiting": True}}
    old, start, done = saved(root).get("days") or {}, time.monotonic(), []
    out = {d: old[d] for d in days(now) if d in old}

    def due(day):
        last = old.get(day)
        if not last:
            return -math.inf
        at = V.utc(last["made_at"])
        newer = any(V.utc(f["seen"]) > at or (m := early._moment(root, f["fixture_id"], now, PRICE_AGE)) and m > at for f in shortlist(root, now, day))
        return at.timestamp() if newer or now - at >= FRESH else None
    for day in sorted((d for d in days(now) if due(d) is not None), key=lambda d: (due(d), d)):
        if time.monotonic() - start > SECONDS:
            break
        got = favourite(root, now, day, old.get(day))
        out[day] = got
        done.append(day)
        if got["games"] and not (old.get(day) and _same(old[day].get("games") or (), got["games"])):
            body = {"version": "v65-week-1", "official": False, "day": day, **got}
            V._once(_folder(root) / "weekly" / f"{day}_{now:%Y%m%dT%H%M%SZ}.json", {**body, "record_sha256": V.digest(body)})
    write(_folder(root) / "week.json", {"made_at": now.isoformat(), "official": False, "days": dict(sorted(out.items()))})
    have = {d: x for d, x in out.items() if x.get("games")}
    return {"summary": f"The week ahead · a favourite for {len(have)} of {len(days(now))} days, {len(done)} worked out now",
            "metrics": {"on": True, "days": {d: {"coverage": x.get("coverage"), "matches": [str(g["fixture_id"]) for g in x["games"]]} for d, x in have.items()}, "updated": done},
            "finding": {"influence": "none on any pick: the agents research these matches early", "next": "in 30 minutes"}}


# ------------------------------------------------------------------ for the page

def view(root, now):
    """The coming days for the page: named or favourite pair, its chance, and when a favourite gets fixed. Or None."""
    import v59_owner_pair as owner
    if not early.switched_on(root):
        return None
    rows, known = [], saved(root).get("days") or {}
    for day in early.days(now) + days(now):
        if day in {r["day"] for r in rows} or (Path(root) / "zz_agents" / "exact_five_big" / "decisions" / f"{day}.json").exists():
            continue
        name, plan = early.saved(root, day) if owner.by(day) == "V65" else None, known.get(day) or {}
        games = name["games"] if name else plan.get("games") or [] if now < early.opens(day) else []
        rows.append({"day": day, "state": "named" if name else "favourite" if games else "open", "estimate": round(100*(name or plan)["coverage"], 1) if games else None,
                     "teams": [f"{g['home_team']} v {g['away_team']}" for g in games], "kickoffs": [g["kickoff_utc"] for g in games], "leagues": [g.get("competition") for g in games],
                     "at": name["asked"] if name else plan.get("made_at") if games else None, "priced": name["compared"]["priced"] if name else plan.get("priced"), "basis": None if name else plan.get("basis") and ("prices" if plan["basis"] == "prices" else "full"),
                     "fixed_from": early.opens(day).isoformat(), "fixed_by": (early.opens(day) + early.WAIT).isoformat()})
    return rows or None
