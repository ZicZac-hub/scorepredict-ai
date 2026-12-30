"""V65 names the day's two official matches 30 to 54 hours before they start (owner, 28 December 2026).

Until then V65 took the first kickoff slot of the day with a pair that qualified, 25 to 20 minutes before it. Now it
compares every match of a Sydney day at 6 pm Sydney two days before, and names the pair with the highest chance,
reduced for price age, disagreement, missing team news and missing evidence at the cutoff. The names are
normally given by 9 pm, so at least a day before the first match. ``v65_week`` follows each day from a week ahead.

* **V65 alone chooses the official pair** (owner, 28 December 2026). Matches the owner gives are followed as the
  unofficial pair (``v59_owner_pair.extra``) and never replace it.
* **The matches are fixed early, the scores are not.** The five scores lock at midnight Sydney of the match day through
  the named-pair lock (``v61_owner_lock``), with prices of that moment. On 476 finished matches a forecast made about
  30 hours ahead was worse than one made an hour ahead (0.012 log loss a match, range -0.005 to +0.027), more than V65
  gains over V63. Until the lock the page shows provisional scores. One decision a day and every price rule stay.
* **Nothing is swapped.** A named pair changes only when a match is called off, moved or cannot be priced before the
  deadline. Then the name is withdrawn, with the reason, and the day falls back to the automatic rule.

Files: ``data/zz_agents/v65/nominations/<day>.json`` (written once) and ``<day>.withdrawn.json``. Off: repository
variable ``V65_EARLY=off`` or ``data/v65/early.json``. Undecided days then go back to the automatic rule.
"""
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from itertools import combinations
import json
import os
from pathlib import Path

import v65_evidence as evidence

DATA = Path(__file__).resolve().parent / "data"
VERSION = "v65-early-2"
BY = "V65"
FIRST = "2026-12-30"                      # first Sydney day whose pair V65 names
BEFORE = timedelta(hours=6)               # before the Sydney day that precedes the match day: 6 pm
WAIT = timedelta(hours=3)                 # how long the price collector may still be working through the day's leagues
HORIZON = timedelta(hours=56)
PRICE_AGE = timedelta(hours=16)           # the newest stored price answer of a match may be this old at the naming
SHORTLIST = 14                            # matches worked out in full: those with the most concentrated prices
LEAST = .05
LEAST_MATCHES = 4
LEAD = timedelta(hours=1)                 # prices are asked for from this long before the naming
PER_RUN, PER_DAY = 20, 150                # league pages a collector cycle, and requests a day (about 100 are needed)
COLLECTED = "ahead_prices.json"           # data/v47_pro_five/<this>: what the collector still has to ask


def _folder(root):
    return Path(root) / "zz_agents" / "v65" / "nominations"


@lru_cache(maxsize=256)
def _json(path, stamp):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _read(path):
    try:
        return _json(str(path), path.stat().st_mtime_ns)
    except (OSError, ValueError):
        return None


def switched_on(root, env=None):
    env = os.environ if env is None else env
    if str(env.get("V65_EARLY", "")).strip().lower() in ("off", "false", "0"):
        return False
    rule = _read(Path(root) / "v65" / "early.json") or {}
    return rule.get("mode") == "on" and bool(rule.get("approved_by_owner"))


@lru_cache(maxsize=256)
def _sealed(path, stamp):
    """The saved file when nothing in it was changed since, else None."""
    import v47_pro_five as V
    rec = _json(path, stamp)
    return rec if isinstance(rec, dict) and rec.get("record_sha256") == V.digest({k: v for k, v in rec.items() if k != "record_sha256"}) else None


def saved(root, day):
    """The intact nomination of a day as it was written, whatever became of it, or None."""
    path = _folder(root) / f"{day}.json"
    try:
        rec = _sealed(str(path), path.stat().st_mtime_ns)
    except (OSError, ValueError, TypeError):
        return None
    return rec if rec and rec.get("version") == VERSION and rec.get("day") == str(day) else None


def nomination(day, root=None):
    """The pair V65 named for a day, in the owner pair's own form, or None.

    Once the day is decided its record says which way it was made, and nothing written later changes that: a lock
    of the named pair keeps its name, any other decision never had one. Before that a withdrawn name counts for nothing."""
    root, day = Path(root or DATA), str(day)
    if day < FIRST:
        return None
    rec = saved(root, day)
    if not rec:
        return None
    done = root / "zz_agents" / "exact_five_big" / "decisions" / f"{day}.json"
    if done.exists():
        if ((_read(done) or {}).get("owner_pair") or {}).get("nomination") != rec["record_sha256"]:
            return None
    elif withdrawn(root, day) or not switched_on(root, {}):
        return None
    return {"asked": rec["asked"], "by": BY, "nomination": rec["record_sha256"],
            "games": tuple({k: str(g[k]) for k in ("home_team_id", "away_team_id", "home_team", "away_team", "fixture_id")} for g in rec["games"])}


def withdrawn(root, day):
    return _read(_folder(root) / f"{day}.withdrawn.json")


# ------------------------------------------------------------------ choosing

def opens(day):
    """6 pm Sydney two days before the match day (7 or 5 pm when the clocks change that night)."""
    from datetime import date
    import v59_owner_pair as owner
    return owner.midnight((date.fromisoformat(str(day)) - timedelta(days=1)).isoformat()) - BEFORE


def days(now):
    """The Sydney days the naming looks at: today, tomorrow and the day after."""
    from datetime import date
    import v59_owner_pair as owner
    today = date.fromisoformat(owner.sydney_day(now))
    return [d for d in ((today + timedelta(days=i)).isoformat() for i in range(3)) if d >= FIRST]


def fixtures(root, now, day):
    """Every listed match of the day between senior first teams in a league the app knows, not started."""
    import v47_pro_five as V
    import v47_worldwide as W
    out = {}
    listed = W.world_forecasts(root, now, set(), horizon=HORIZON)
    found = {**listed, **V.latest_forecasts(root, now, horizon=HORIZON)}
    leagues = {fid: r.get("league_id") for fid, r in W.world_fixture_index(root).items()}
    for fid, f in found.items():
        if V.sydney_day(f["kickoff_utc"]) == day and W.exact_score_pool(f) and all(f.get(k) for k in ("home_team_id", "away_team_id")):
            out[str(fid)] = {**f, "league_id": f.get("league_id") or leagues.get(str(fid)), "competition": (listed.get(fid) or f).get("competition")}      # country and league, not a code
    return out


def _moment(root, fid, now, age=PRICE_AGE):
    """Just after the match's newest price answer stored by ``now``, or None when that is too old."""
    import v47_pro_five as V
    stamps = []
    for path in (Path(root) / V.OUT_NAME / "odds" / str(fid)).glob("*Z_*.json"):
        try:
            stamps.append(datetime.strptime(path.name.split("_")[0], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc))
        except ValueError:
            continue
    last = max((at for at in stamps if at <= now), default=None)
    return min(now, last + timedelta(minutes=1)) if last is not None and last >= now - age else None


def shortlist(root, now, day, pool=None, age=PRICE_AGE):
    """(the matches worth working out in full, counts). Ordered by how much chance the prices put on five scores.
    ``pool``: only these matches (``v65_week``), otherwise every listed one."""
    import v62_prices as P
    rows, count = [], {"listed": 0, "without_recent_prices": 0, "priced": 0}
    if pool is None:
        count["screened"] = {}
    for fid, f in (fixtures(root, now, day) if pool is None else pool).items():
        count["listed"] += 1
        at = _moment(root, fid, now, age)
        ev = P.for_fixture(root, f, at) if at else None
        market = P.consensus(ev) if ev and ev["ok"] else None
        if pool is None:
            count["screened"][str(fid)] = evidence.screen(f, at or now, market)
        if not market:
            count["without_recent_prices"] += 1
            continue
        count["priced"] += 1
        rows.append((sum(sorted(market["probs"].values(), reverse=True)[:5]), fid, f, at, market))
    rows.sort(key=lambda r: (-r[0], r[1]))
    return rows[:SHORTLIST], count


def legs(root, now, day, pool=None, age=PRICE_AGE):
    """V65's grid and the reliability discount of each short-listed match, as of its own newest prices. Reads only."""
    import v47_pro_five as V
    import v56_double as base
    import v61_owner_lock as midnight
    import v62_official as official
    import v63_double as v63
    import v63_inputs as inputs
    import v65_adapters as adapters
    import v65_double as v65
    rows, count = shortlist(root, now, day, pool, age)
    w, made = v65.weights(root), []
    if not rows:
        return [], count
    second = adapters.Second(root, min(r[3] for r in rows))
    count["refused"] = {}
    for _, fid, f, at, market in rows:
        try:
            support = {"support": inputs.gather(root, f, at)}
            row = V.candidate(root, f, at, market=market, **support)
            if not row or not row.get("probs"):
                raise ValueError("no forecast could be made")
            row.update(support)
            game = midnight.forecast(root, row, at)
            leg, why = base.leg(root, game, at, 0., proof=True)
            why = why or official.check_leg(leg, game, at) or inputs.problem(game, at)
            if why:
                raise ValueError(why)
            leg = v63.blend(leg)
            answer, no = second.grid({**leg["fixture"], "league_id": f.get("league_id")}, cutoff=at)
            whole, note = v65.combined(leg, answer, no, w)
            item = {"fixture": {**leg["fixture"], "league_id": f.get("league_id"), "competition": f.get("competition")},
                    "grid": whole["grid"], "state": note["state"], "reliability": leg["reliability"],
                    "as_of": at.isoformat(), "bookmakers": len(leg["books"])}
            if pool is None:  # Official nominations only. The week-ahead research pool has price-only legs.
                proof = evidence.profile(game, at, prices=len(leg["books"]) >= 3)
                item.update(evidence=proof, base_reliability=leg["reliability"],
                            reliability=round(leg["reliability"] * evidence.factor(proof), 8))
            made.append(item)
        except (*base.BAD, IndexError) as exc:
            why = str(exc)[:80] if isinstance(exc, ValueError) else type(exc).__name__
            count["refused"][why] = count["refused"].get(why, 0) + 1
            if str(fid) in count.get("screened", {}):
                count["screened"][str(fid)]["stage"] = "failed input checks"
    return made, count


def ranked(made, least=LEAST):
    """Pairs of four different teams, best first: V65's chance for five lines times both reliability discounts."""
    import v56_double as base
    import v65_double as v65
    out = []
    for a, b in combinations(made, 2):
        if not base.distinct(a["fixture"], b["fixture"]):
            continue
        five = v65.five([a, b])
        if five and five[0] >= least:
            out.append((five[0]*a["reliability"]*b["reliability"], five[0], five[1], a, b))
    return sorted(out, key=lambda r: (-r[0], str(r[3]["fixture"]["fixture_id"]), str(r[4]["fixture"]["fixture_id"])))


def described(a, b, day=""):
    """A pair in the form that is saved: both matches by kickoff, the five provisional lines and their chances."""
    import v65_double as v65
    import v65_model as X
    a, b = sorted((a, b), key=lambda x: (x["fixture"]["kickoff_utc"], str(x["fixture"]["fixture_id"])))
    mass, lines, policy = v65.published_five([a, b], day)
    ranking_mass = policy.get("fifth_line", {}).get("original_coverage", mass)
    qa, qb = X.grid(a["grid"]), X.grid(b["grid"])
    keep = ("fixture_id", "home_team_id", "away_team_id", "home_team", "away_team", "kickoff_utc", "league_id", "competition")
    return {**policy, "games": [{k: x["fixture"].get(k) for k in keep} for x in (a, b)], "legs": [a, b], "coverage": mass, "ranking_score": ranking_mass*a["reliability"]*b["reliability"],
            "provisional_lines": [{"score1": u, "score2": v, "first_probability": float(qa[X.cell(u)]), "second_probability": float(qb[X.cell(v)]),
                                   "joint_probability": float(qa[X.cell(u)]*qb[X.cell(v)])} for u, v in lines]}


def collected(root, now, day):
    """True when the price collector has nothing left to ask about this day, or has had ``WAIT`` to do so."""
    import v47_pro_five as V
    if now >= opens(day) + WAIT:
        return True
    asked = _read(Path(root) / V.OUT_NAME / COLLECTED) or {}
    try:
        return asked["day"] == day and asked["left"] == 0 and now - timedelta(hours=1) <= V.utc(asked["at"]) <= now
    except (KeyError, TypeError, ValueError):
        return False


def name(root, now, day):
    """(the sealed nomination, None) or (None, why there is none yet)."""
    import v47_pro_five as V
    made, count = legs(root, now, day)
    screened = count.pop("screened", {})
    pairs = ranked(made)
    if len(made) < LEAST_MATCHES or not pairs:
        # An unfinished screen is replaceable and never enters the comparison.
        if screened:
            from zz_agent_tools import write
            rows = evidence.for_page(evidence.snapshot(made, screened, [], day))
            write(_folder(root).parent / "screens" / f"{day}.json", {"at": now.isoformat(), "candidates": rows})
        return None, f"{count['priced']} of {count['listed']} matches have recent prices, {len(made)} passed every check"
    a, b = pairs[0][3:]
    found = described(a, b, day)
    a, b = found.pop("legs")
    body = {"version": VERSION, "day": day, "by": BY, "asked": now.isoformat(),
            "rule": "highest raw V65 five-line probability times both evidence-adjusted reliability factors",
            "field": evidence.snapshot(made, screened, pairs, day),
            **found, "legs": [{k: x[k] for k in ("grid", "state", "reliability", "as_of", "bookmakers")} for x in (a, b)],
            "compared": {**count, "worked_out": len(made), "pairs": len(pairs)},
            "next_best": [{"matches": [f"{x['fixture']['home_team']} v {x['fixture']['away_team']}" for x in (p[3], p[4])], "coverage": round(p[1], 5), "ranking_score": round(p[0], 5)}
                          for p in pairs[1:4]],
            "scores_lock": "midnight Sydney of the match day, with the prices of that moment"}
    return {**body, "record_sha256": V.digest(body)}, None


# ------------------------------------------------------------------ prices a day earlier

def price_targets(root, now):
    """(day, [((league, season, UTC date), matches)]) still without fresh prices for the pair to be named now, or
    (None, []). Only while a day is due, and each match once: the ordinary collector keeps its own times."""
    import v47_pro_five as V
    import v47_worldwide as W
    due = [d for d in days(now) if opens(d) - LEAD <= now < opens(d) + WAIT and not saved(root, d)]
    if not due or not switched_on(root):
        return None, []
    day, order, groups = due[0], {lg: i for i, lg in enumerate(W.ranked_leagues(root))}, {}
    for fid, rec in W.world_fixture_index(root).items():
        try:
            if rec.get("status") not in ("NS", "TBD") or V.sydney_day(rec["kickoff_utc"]) != day or rec.get("season") is None or not W.exact_score_pool(
                    {**rec, "competition": " · ".join(x for x in (rec.get("country"), rec.get("league")) if x)}):
                continue
            last = V._last_capture(Path(root) / V.OUT_NAME, fid)
            if last is None or last < opens(day) - LEAD:
                groups.setdefault((int(rec["league_id"]), rec["season"], V.utc(rec["kickoff_utc"]).date().isoformat()), []).append(rec)
        except (KeyError, TypeError, ValueError):
            continue
    return day, sorted(groups.items(), key=lambda g: (order.get(str(g[0][0]), len(order)), g[0][2]))


def list_horizon(root, now):
    """How far ahead the fixture lists must reach now."""
    return HORIZON if switched_on(root) else timedelta(hours=30)


def collect(root, now, fetch, asked, allowed):
    """Ask for the prices of the day to be named: at most ``PER_RUN`` league pages a cycle and ``PER_DAY`` a day.

    ``fetch``: (query, matches) -> False when the day's requests are used up. ``asked``: was this query just made?
    ``allowed``: how many requests of this kind are left today. Leaves a note of what is still missing."""
    import v47_pro_five as V
    from zz_agent_tools import write
    day, groups = price_targets(root, now)
    if day is None:
        return {}
    queries = [({"league": lg, "season": season, "date": date}, rows) for (lg, season, date), rows in groups]
    queries = [q for q in queries if not asked(q[0])]
    done = 0
    for query, rows in queries[:max(0, min(PER_RUN, allowed))]:
        if not fetch(query, rows):
            break
        done += 1
    note = {"day": day, "at": now.isoformat(), "asked": done, "left": len(queries) - done if allowed > done else 0}
    write(Path(root) / V.OUT_NAME / COLLECTED, note)
    return note


# ------------------------------------------------------------------ the agent's job

def withdraw(root, now, day):
    """Why the name of an undecided day no longer stands, or None."""
    import v59_owner_pair as owner
    if not saved(root, day):
        return "its file was changed or damaged"
    first = owner.first_kickoff(root, day)
    for _, f, why in owner.resolve(root, now, day):
        if f is None and why[0] in ("off", "moved", "swapped", "renumbered"):
            return why[1]                 # a match listed twice may still be put right, so it is tried again
    if first is not None and now > first - owner.LAST_LOCK:
        return "the scores could not be locked before the deadline"
    return None


def lock_near(root, now):
    """True while the ordinary lock of any day is due or minutes away. Naming can wait, a lock cannot."""
    import zz_agent_watch as watch
    window = watch.next_window(root, now)
    return bool(window) and window[0] - timedelta(minutes=6) <= now <= window[1]


def _names(games):
    return " and ".join(f"{g['home_team']} v {g['away_team']}" for g in games)


def task(ctx):
    """zz-pairs: name the pair of the day after tomorrow, and take back a name that can no longer lock."""
    import v47_pro_five as V
    import v59_owner_pair as owner
    import v65_double as v65
    root, now, words, states = Path(ctx.root), ctx.now, [], {}
    on, busy = switched_on(root, ctx.env) and v65.enabled(root, ctx.env), lock_near(root, now)      # no V65, no names
    for day in days(now):
        path = _folder(root) / f"{day}.json"
        if (root / "zz_agents" / "exact_five_big" / "decisions" / f"{day}.json").exists():
            continue
        if path.exists():
            why = None if withdrawn(root, day) else withdraw(root, now, day) if on else "naming a day ahead was switched off"
            if why:
                body = {"version": VERSION, "day": day, "at": now.isoformat(), "reason": why, "nomination": (saved(root, day) or {}).get("record_sha256")}
                V._once(path.with_name(f"{day}.withdrawn.json"), {**body, "record_sha256": V.digest(body)})
                if on:
                    ctx.issue("v65_early", day, f"The pair V65 named for {day} was withdrawn: {why}", "zz-pairs")
            states[day] = "withdrawn" if withdrawn(root, day) else "named"
            if states[day] == "named":
                words.append(f"{day}: {_names(saved(root, day)['games'])} named, the scores lock at midnight")
            continue
        if not on or not opens(day) <= now < owner.midnight(day):
            continue
        if busy or not collected(root, now, day):
            states[day] = "waiting"
            words.append(f"{day}: " + ("a lock comes first" if busy else "prices are still being collected"))
            continue
        made, why = name(root, now, day)
        states[day] = "named" if made else "waiting"
        if made and V.utc(made["asked"]) < owner.midnight(day):
            V._once(path, made)
        words.append(f"{day}: {_names(made['games'])} named, five lines {made['coverage']:.1%} for now" if made else f"{day}: no pair yet, {why}")
    return {"summary": "Pair a day ahead · " + ("; ".join(words) or ("nothing is due" if on else "switched off")), "metrics": {"on": on, "days": states}}


# ------------------------------------------------------------------ for the page

def preview(root, day):
    """What was provisional at the naming, in the form of ``v56_official.outlook``, or None."""
    rec = saved(root, day)
    if not rec or not nomination(day, root):
        return None
    import v59_owner_pair as owner
    import v63_double as v63
    listed = {str(f["fixture_id"]): f["kickoff_utc"] for f in owner.listed(root, day)}        # a new time on the same day
    games = [{**g, "kickoff_utc": listed.get(str(g["fixture_id"]), g["kickoff_utc"]), "day": day, "league": g.get("competition")} for g in rec["games"]]
    first = owner.first_kickoff(root, day) or min(owner._utc(g["kickoff_utc"]) for g in games)
    return {"fixtures": games, "lines": rec["provisional_lines"], "coverage": rec["coverage"], "day": day, "pairs": rec["compared"]["pairs"], "as_of": rec["asked"],
            "prediction_engine": "V65", "blend": "shown", "risk": v63.pattern(games, rec["provisional_lines"]), "decides_from": owner.lock_opens(day, first).isoformat(),
            "decides_by": (first - owner.LAST_LOCK).isoformat()}


def about(root, day, now=None):
    """How V65 chose the day's pair, for the page, or None. ``now``: also say when an open day gets its pair."""
    import v59_owner_pair as owner
    rec = saved(root, day)
    if not rec:
        if now is None or str(day) < FIRST or not switched_on(root, {}) or owner.pair(day) or not opens(day) <= now < owner.midnight(day):
            return None
        screen = _read(_folder(root).parent / "screens" / f"{day}.json") or {}
        if screen.get("at") and opens(day) <= owner._utc(screen["at"]) <= now:
            return {"state": "comparing", "at": screen["at"], "candidates": screen["candidates"]}
        return {"state": "comparing"}
    gone, count = withdrawn(root, day), rec["compared"]
    return {"state": "withdrawn" if gone else "named", "at": rec["asked"], "teams": [f"{g['home_team']} v {g['away_team']}" for g in rec["games"]], "listed": count["listed"],
            "priced": count["priced"], "worked_out": count["worked_out"], "estimate": round(100*rec["coverage"], 1), "next": [round(100*x["coverage"], 1) for x in rec["next_best"]],
            "candidates": evidence.for_page(rec.get("field")),
            "selected": [str(g["fixture_id"]) for g in rec["games"]],
            "reason": gone and gone.get("reason")}
