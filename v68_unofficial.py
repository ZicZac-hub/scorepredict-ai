"""When the Claude helper is asked, what its finds are worth, and the unofficial pick with web prices. See ``v68_helper``.

* **After the lock**, never before it: the prices of matches that API-Football had none for, with V68's own two matches beside them,
  for which both sources have prices. From these comes one separate pick a day, the *unofficial* one. V68's pick stays as it is.
* **Before the lock** (``claude_first``): in the last three hours Claude checks V65's official pair, the owner's own and V68's in any case,
  before every other question. A lock waits for it, half an hour at most, so this question may also start while V68's lock is held for it.
* **Absences** that are missing for any chosen match in the last three hours before the lock, or right after it.
* **Line-ups** from 52 minutes before each kickoff, twice at most.
* **The last option**: RapidAPI, for what is still open after everybody else (``v68_last``), within its free plan.
* **Compared later** with API-Football, by itself: web prices with its next prices, found line-ups with the real ones after the match.
  From ``NEEDED`` price comparisons on, the owner can judge whether Claude may be a backup. No program decides it.

Everything lies below ``data/v68/helper`` and has its own record. Nothing of it enters V68's forecasts, record or shares.
"""
from statistics import median

import numpy as np

import claude_first
import v67_config as C67
import v67_market as K
import v68_budget as budget
import v68_check as K68
import v68_collect as collector
import v68_config as C
import v68_engines as E
import v68_helper as H
import v68_last
import v68_math as M
import v68_pairs as L
import v68_select as S
from v66_scoreboard import wilson
from v68_view import View

VERSION = "v68-unofficial-1"
NEEDED = 100                                 # price comparisons before the owner judges
GAPS = 4                                     # matches without a price that are looked for each day
QUIET = H.SECONDS + 30                       # seconds that must be left before a lock or a later moment
BEFORE_LOCK = C.timedelta(hours=3)           # absences of a provisional pair
LEAD = C.timedelta(minutes=35)               # prices are looked for only when a kickoff is further away than this
PICK_LEAD = C.timedelta(minutes=5)           # the unofficial pick is sealed so long before its first kickoff at the latest
GIVE_UP = C.timedelta(hours=2)               # after the lock: no longer waiting for prices of the web
SHEETS = ((C.timedelta(minutes=52), 1), (C.timedelta(minutes=24), 2))      # {from so long before a kickoff: how many looks for the line-ups}
LAST_SHEET = C.timedelta(minutes=12)
FIRST_MOST = 10                              # checks before a lock a day: pairs change, and money is short
FIRST_TRIES = 3                              # for each match, when an answer could not be used
API_AGAIN = C.timedelta(minutes=60)          # API-Football is asked for a web match's prices no more often than this, three times at most


def pick_path(root, day):
    return H.folder(root)/"picks"/f"{day}.json"


def compared_path(root, day, fid, kind):
    return H.folder(root)/"compared"/str(day)/f"{fid}-{kind}.json"


def compared(root, kind):
    return [r for r in _notes(root, kind) if r.get("state") not in ("nothing to compare with", "refused")]


def _notes(root, kind):
    return [r for p in sorted((H.folder(root)/"compared").glob(f"????-??-??/*-{kind}.json")) for r in [C.read(p)] if r]


def recent(root, now, days=4):
    """The intact answers of the last days, oldest first. Older ones have nothing left to be compared with."""
    first = C.later(C.sydney_day(now), -days)
    found = [C.read(p) for d in sorted((H.folder(root)/"asks").glob("????-??-??")) if d.name >= first for p in sorted(d.glob("*.json"))]
    return [a for a in found if C.intact(a)]


# ------------------------------------------------------------------ what is worth a question

def answers_at_the_lock(root, day):
    """The three sealed engine answers of the newest look at the whole day, or None."""
    recs = {k: C.read(C.path_of(root, "engines", day, f"{C.MAIN}-{k}")) for k in C.ENGINES}
    cutoff = (recs["V67"] or {}).get("cutoff")
    return recs if cutoff and all(E.valid(r, k, day, cutoff) for k, r in recs.items()) else None


def without_prices(root, day, now, recs, matches):
    """[fixture] whose prices API-Football did not have at the lock. First those it had too old or too few prices for, then those
    of leagues it says it has odds for: elsewhere the web seldom has any. Among them the most certain scores by football results first."""
    from v51_sources import league_coverage
    out = []
    for f in matches:
        fid = str(f["id"])
        own = recs["V66"]["answers"].get(fid)
        why = str(recs["V67"]["refused"].get(fid) or "")
        if own and why.startswith("prices:") and C.stamp(f["ko"]) > now + LEAD:
            q = np.where(M.EXACT, M.grid(own["grid"]), 0).ravel()
            out.append((why == "prices: missing", (league_coverage(root, f["l"], now) or {}).get("odds") is not True, -float(np.sort(q)[-5:].sum()), int(fid), S.fixture(f)))
    return [f for *_, f in sorted(out, key=lambda r: r[:4])]


def open_matches(root, now, day):
    return S.S67.open_matches(root, now, day)


def looked(root, day, fid, kind):
    """How often this was asked, also when nothing usable came. A saved answer counts even when the run broke off before its note."""
    return max(((C.read(H.state_path(root)) or {}).get("tried") or {}).get(f"{day} {fid} {kind}", 0), len(list((H.folder(root)/"asks"/str(day)).glob(f"{fid}-{kind}-*.json"))))


def before_the_lock(root, now, day, lock, env=None):
    """The checks a lock of this day waits for (``claude_first``): V65's official pair first, then the owner's own, then V68's. Each match once."""
    if not claude_first.on(root, day, env) or lock - now >= BEFORE_LOCK:
        return []
    from v68_results import official
    from zz_agent_tools import OWN_TRACKS
    done = {K68.WHO["official"]: official(root, day), **{K68.WHO[t]: (C.Path(root)/"zz_agents"/place/"decisions"/f"{day}.json").exists() for t, place in OWN_TRACKS.items()}, "V68": S.decision(root, day) or C.path_of(root, "skips", day).exists()}
    open_ = {name for name, made in done.items() if not made}
    if not open_:
        return []
    asked, out = len(list((H.folder(root)/"asks"/str(day)).glob("*-news-*.json"))), []
    for f, who in sorted(K68.subjects(root, day, now), key=lambda r: min(list(done).index(name) for name in r[1])):       # the pairs as they are now. A card can be of a pair that was dropped
        n = looked(root, day, f["fixture_id"], "news")
        if open_ & set(who) and n < FIRST_TRIES and not claude_first.answer(root, day, f, now) and C.utc(f["kickoff_utc"]) - now > LEAD and asked + len(out) < FIRST_MOST:
            out.append(("news", day, {**f, "missing": list(K68.ASKED), "first": True}, n + 1))
    return out


def wanted(root, now, days, lock_of, env=None):
    """[(kind, day, fixture, number of the look)] that are due now, the most pressing first."""
    first, sheets, news, prices = [], [], [], []
    for day in days:
        rec, lock = S.decision(root, day), lock_of(day)
        first += before_the_lock(root, now, day, lock, env)
        done = {q[2]["fixture_id"] for q in first}
        chosen = [(c["fixture"], c) for c in K68.cards(root, day)]             # V65's official pair, V68's and the owner's own, each match once
        pair = [f for f, c in chosen if rec or c["for"] != ["V68"]]
        for f in pair:
            left = C.utc(f["kickoff_utc"]) - now
            n = looked(root, day, f["fixture_id"], "line-ups")
            most = max((k for since, k in SHEETS if left <= since), default=0)
            if n < most and left > LAST_SHEET and not any(a["found"]["state"] == "confirmed by two sites" for a in H.asks(root, day, f["fixture_id"], "line-ups")):
                sheets.append((left, ("line-ups", day, f, n + 1)))
        if lock - now < BEFORE_LOCK:
            wants = {c["fixture_id"]: K68.missing(c) for _, c in chosen}
            news += [("news", day, {**f, "missing": wants[f["fixture_id"]]}, 1) for f, _ in chosen if wants[f["fixture_id"]] and f["fixture_id"] not in done and not looked(root, day, f["fixture_id"], "news") and C.utc(f["kickoff_utc"]) - now > LEAD]
        if not pick_path(root, day).exists() and (rec or now >= lock + C.timedelta(minutes=20)):
            recs = answers_at_the_lock(root, day)
            if recs and now - C.utc(recs["V67"]["cutoff"]) < GIVE_UP:
                some = without_prices(root, day, now, recs, open_matches(root, now, day))[:GAPS]
                own = [f for f in (rec["fixtures"] if rec else ()) if C.utc(f["kickoff_utc"]) - now > LEAD]
                prices += [("prices", day, f, 1) for f in (*some, *own) if not looked(root, day, f["fixture_id"], "prices")]
    return first + [q for _, q in sorted(sheets, key=lambda r: r[0])] + news + prices


# ------------------------------------------------------------------ the unofficial pick

def football_of(recs, fid):
    return (recs["V66"]["answers"].get(fid) or {}).get("grid")


def priced(root, day, recs, settings):
    """{fixture id: (its sealed answer, its web grid)} and {fixture id: why its web prices cannot be used}."""
    out, why = {}, {}
    for path in sorted((H.folder(root)/"asks"/str(day)).glob("*-prices-*.json")):
        a = C.read(path)
        if not C.intact(a):
            continue
        got, no = H.web_grid(a["found"], settings, football_of(recs, a["fixture_id"]))
        if got:
            out[a["fixture_id"]] = a, got
        else:
            why[a["fixture_id"]] = no
    return out, why


def make_pick(root, day, clock, s, service="ready"):
    """Seal the unofficial pick of the day: V68's own way to choose, on V68's matches and those that only the web had prices for."""
    recs, now = answers_at_the_lock(root, day), C.utc(clock())
    rec, listed = S.decision(root, day), open_matches(root, now, day)
    matches = [f for f in listed if str(f["id"]) in recs["V67"]["asked"] and C.stamp(f["ko"]) > now + C.LAST_LOCK]
    rows, _ = S.rows_of(matches, recs, s)
    own = {r["fixture"]["fixture_id"] for r in rows}
    found, why = priced(root, day, recs, C67.settings(root)["market"])
    web = [{"fixture": S.fixture(f), "grid": found[str(f["id"])][1]["mixed"].round(10), "web": found[str(f["id"])]} for f in matches if str(f["id"]) in found and str(f["id"]) not in own]
    pool = [{"fixture": r["fixture"], "grid": r["grid"], "web": None} for r in rows] + web
    head = {"id": f"v68-{day}-unofficial", "day": str(day), "unofficial": True, "official": False, "testing": True, "what": "V68's way to choose, with prices that Claude found on the web for matches API-Football had none for", "decision": rec and rec["sha256"],
            "cutoff": recs["V67"]["cutoff"], "looked_for": sorted({*found, *why}, key=int), "prices_from_the_web": sorted((r["fixture"]["fixture_id"] for r in web), key=int), "not_usable": why, "weight_in_the_forecast": 0, "version": VERSION, "code": S.CODE}
    pairs = M.best_pairs([r["grid"] for r in pool], [S.teams(r) for r in pool])[0] if web and len(pool) > 1 else []
    body = None
    if pairs:
        a, b = S.ordered(pool[pairs[0][2]], pool[pairs[0][3]])
        issued = s["lines"]["strategy"]
        five = M.write(a["grid"], b["grid"], issued, keep=S.keep_of(s, issued), floor=C.LEAST)
        first = min(C.utc(r["fixture"]["kickoff_utc"]) for r in (a, b))
        made = C.utc(clock())
        if five and first - made >= PICK_LEAD:
            ids = {r["fixture"]["fixture_id"] for r in (a, b)}
            body = {"state": "made", "made": made.isoformat(), "first_kickoff": first.isoformat(), "fixtures": [r["fixture"] for r in (a, b)], "lines": M.D.text(five), "chances": [round(p, 9) for p, *_ in five], "coverage": round(sum(p for p, *_ in five), 9), "pairs_compared": len(pairs), "web_matches_in_the_pair": sum(bool(r["web"]) for r in (a, b)),
                    "same_pair_as_V68": bool(rec) and ids == {f["fixture_id"] for f in rec["fixtures"]}, "V68_coverage": rec and rec["coverage"],
                    "matches": [{"fixture_id": r["fixture"]["fixture_id"], "prices": "the web" if r["web"] else "API-Football", "grid": M.grid(r["grid"]).round(10).tolist(), **({"bookmakers": r["web"][1]["bookmakers"], "sites": r["web"][0]["found"]["sites"], "answer": r["web"][0]["sha256"]} if r["web"] else {})} for r in (a, b)]}
    if body is None:
        no = f"Claude could not be asked: {service}" if not found and not why and service != "ready" else "Claude found no usable web price for a match that API-Football had none for" if not web else "no pair could be written in time"
        body = {"state": "no pick", "made": C.utc(clock()).isoformat(), "why": no}
    C.write(pick_path(root, day), C.seal({**head, **body}), once=True)
    return body["state"]


def sound(rec):
    """Is this a genuine unofficial pick, or a genuine note that there is none?"""
    try:
        if not C.intact(rec) or rec["unofficial"] is not True or rec["official"] is not False or rec["weight_in_the_forecast"] != 0:
            return False
        return rec["state"] == "no pick" or len({tuple(x) for x in rec["lines"]}) == 5 and C.utc(rec["cutoff"]) <= C.utc(rec["made"]) < C.utc(rec["first_kickoff"]) and abs(sum(rec["chances"]) - rec["coverage"]) < 1e-6
    except C.BAD:
        return False


def grade(root, scores, now):
    """The verified result of each unofficial pick, in a file of its own."""
    for path in sorted((H.folder(root)/"picks").glob("????-??-??.json")):
        rec, target = C.read(path), H.folder(root)/"results"/path.name
        old = C.read(target) or {}
        if not sound(rec) or rec["state"] != "made" or old.get("state") in ("won", "lost") and C.midnight(path.stem) < now - C.timedelta(days=10):
            continue
        got = [scores.of(f, rec["made"]) for f in rec["fixtures"]]
        text = [x and M.text(x) for _, x in got]
        state = ("won" if text in rec["lines"] else "lost") if [k for k, _ in got] == ["finished"]*2 else next(k for k, _ in got if k != "finished")
        new = {"day": path.stem, "pick": rec["sha256"], "state": state, "scores": text, "coverage": rec["coverage"], "web_matches": rec["web_matches_in_the_pair"], "same_pair_as_V68": rec["same_pair_as_V68"]}
        if new != {k: v for k, v in old.items() if k != "at"} and not (old.get("state") in ("won", "lost") and state == "pending"):
            C.write(target, {**new, "at": now.isoformat()})


# ------------------------------------------------------------------ the comparison with API-Football

def five_of(q):
    return [s for s, _ in M.X.view(q)["top"][:5]]


def compare_prices(root, now, settings):
    """Each web price answer once beside API-Football's prices nearest to it. [the new comparisons]."""
    todo = []
    for a in recent(root, now):
        if a["kind"] == "prices" and not compared_path(root, a["day"], a["fixture_id"], "prices").exists():
            recs = answers_at_the_lock(root, a["day"])
            got, why = H.web_grid(a["found"], settings["market"], recs and football_of(recs, a["fixture_id"]))
            if got:
                todo.append((a, got))
            elif why.startswith("far from"):
                C.write(compared_path(root, a["day"], a["fixture_id"], "prices"), {"day": a["day"], "fixture_id": a["fixture_id"], "match": a["match"], "kind": "prices", "answer": a["sha256"], "state": "refused", "why": why, "at": now.isoformat()})
    made = []
    if not todo:
        return made
    with View(root) as view:
        for a, web in todo:
            f, asked = a["fixture"], C.utc(a["received"])
            newest = K.received(view.root, f["fixture_id"], min(now, C.utc(f["kickoff_utc"]) - C.timedelta(minutes=1)))
            api = next((x for at in (asked, newest and newest > asked and newest + C.timedelta(seconds=1)) if at for x in [K.answer(view.root, f, at, settings["market"])[0]] if x), None)
            path = compared_path(root, a["day"], f["fixture_id"], "prices")
            head = {"day": a["day"], "fixture_id": f["fixture_id"], "match": a["match"], "kind": "prices", "answer": a["sha256"], "asked": a["received"], "at": now.isoformat()}
            if api is None:
                if now > C.utc(f["kickoff_utc"]) + C.timedelta(hours=1):
                    C.write(path, {**head, "state": "nothing to compare with", "why": "API-Football had no usable prices of this match before its kickoff"})
                continue
            q, p = M.grid(web["grid"]), M.grid(api["grid"])
            theirs = {k: {M.text(c): v for c, v in x.items()} for k, x in api["lists"].items()}
            both = [abs(v/theirs[k][c] - 1) for k, y in a["found"]["lists"].items() if k in theirs for c, v in y["scores"].items() if c in theirs[k]]
            row = {**head, "state": "compared", "api_received": api["newest_receipt"], "minutes_between": round(abs((C.utc(api["newest_receipt"]) - asked).total_seconds())/60, 1), "apart": round(M.X.X.moved(q, p), 5), "goals": {"web": web["rates"], "API-Football": [round(x, 4) for x in api["rates"]]},
                   "five_likeliest": {"web": five_of(q), "API-Football": five_of(p)}, "shared_of_five": len(set(five_of(q)) & set(five_of(p))), "same_likeliest": five_of(q)[0] == five_of(p)[0], "bookmakers": {"web": len(web["bookmakers"]), "API-Football": len(api["bookmakers"])}, "same_prices_compared": len(both), "their_middle_difference": round(median(both), 5) if both else None}
            C.write(path, row)
            made.append(row)
    return made


def real_names(root, fid):
    """The two elevens API-Football gave for a match, by name, from every folder that holds its answers. Or None."""
    for folder in (C.folder(root)/"lineups", C.Path(root)/"v67/lineups", C.Path(root)/"v47_pro_five/v51/evidence"):
        for path in sorted((folder/str(fid)).glob("lineups_*.json"), reverse=True):
            teams = (C.read(path) or {}).get("teams") or {}
            if all(len([n for n in (teams.get(s) or {}).get("names") or () if n]) == 11 for s in ("home", "away")):
                return {s: teams[s]["names"] for s in ("home", "away")}
    return None


def compare_lineups(root, now):
    """Each match's found line-up once beside the real one. The best answer counts: two sites, one site, a predicted one."""
    made, seen = [], {}
    for a in recent(root, now):
        if a["kind"] in ("line-ups", "news"):
            seen.setdefault((a["day"], a["fixture_id"]), []).append(a)
    for (day, fid), some in seen.items():
        path, f = compared_path(root, day, fid, "line-ups"), some[0]["fixture"]
        if path.exists() or now < C.utc(f["kickoff_utc"]):
            continue
        real = real_names(root, fid)
        if real is None:
            continue
        best = None
        for a in some:
            x = a["found"]
            pages = [((3, sum(map(bool, (x["home"], x["away"])))), x["state"], x["home"], x["away"], x["sites"])] if a["kind"] == "line-ups" and (x["home"] or x["away"]) else [
                (({"announced": 2}.get(p["kind"], 1), sum(map(bool, (p["home"], p["away"])))), "found at one site" if p["kind"] == "announced" else "predicted by a site", p["home"], p["away"], [p["site"]]) for p in x.get("pages", x.get("expected")) or ()]
            best = max([best, *pages] if best else pages, key=lambda r: r[0], default=best)
        if best is None:
            continue
        right = [names and H.overlap(names, real[s]) for s, names in (("home", best[2] or None), ("away", best[3] or None))]      # None for a team that nobody showed
        absent = [n["name"] for a in some if a["kind"] == "news" for n in a["found"]["absent"] if n["sure"]]
        keepers = {k["side"]: k["name"] for a in some if a["kind"] == "news" for k in a["found"].get("goalkeepers") or ()}
        wrong = [n for n in absent if H.overlap([n], real["home"] + real["away"])]
        row = {"day": day, "fixture_id": fid, "match": some[0]["match"], "kind": "line-ups", "state": best[1], "sites": best[4], "right": sum(n or 0 for n in right), "of": 11*sum(n is not None for n in right), "right_by_side": right, "said_absent": len(absent), "said_absent_but_started": wrong, "goalkeepers_said": len(keepers), "goalkeepers_right": sum(bool(H.overlap([n], real[s][:1])) for s, n in keepers.items()), "at": now.isoformat()}
        C.write(path, row)
        made.append(row)
    return made


def compare_scores(root, now, scores):
    """Each finished chosen match once: did the favourite win, what was said about how he could fail, and what was still missing at the kickoff."""
    made = []
    for folder in sorted((H.folder(root)/"cards").glob("????-??-??"))[-4:]:
        for c in K68.cards(root, folder.name):
            path = compared_path(root, folder.name, c["fixture_id"], "score")
            if path.exists() or not c["favourite"] or now < C.utc(c["fixture"]["kickoff_utc"]) + C.timedelta(minutes=100):
                continue
            state, score = scores().of(c["fixture"], c["at"])
            if state != "finished":
                continue
            side = c["favourite"]["side"]
            row = {"day": folder.name, "fixture_id": c["fixture_id"], "match": c["match"], "for": c["for"], "kind": "score", "state": "compared", "card": C.digest(c), "score": M.text(score), "favourite": side, "favourites_chance": c["favourite"]["chance"], "favourite_won": M.result(tuple(score)) == side,
                   "said": c["favourite_could_fail"], "missing_at_kickoff": [x["item"] for x in c["items"] if x["state"] != "present"], "cost": c["cost"], "at": now.isoformat()}
            C.write(path, row)
            made.append(row)
    return made


def ask_api(root, now, env, request):
    """The few requests to API-Football that make a comparison possible, within V68's own allowance. (requests, faults)."""
    state = C.read(H.state_path(root)) or {}
    asked, due = state.get("api") or {}, []
    for a in recent(root, now):
        f, fid = a["fixture"], a["fixture_id"]
        kickoff, what = C.utc(f["kickoff_utc"]), "prices" if a["kind"] == "prices" else "line-ups"
        before = asked.get(f"{fid} {what}") or {"n": 0}
        if compared_path(root, a["day"], fid, what).exists() or any(x[0]["fixture_id"] == fid and x[1] == what for x in due):
            continue
        if what == "prices":
            if len(a["found"]["lists"]) >= H.BOOKS and now < kickoff and now - C.utc(a["received"]) >= API_AGAIN and before["n"] < 3 and now - C.utc(before.get("at") or a["asked"]) >= API_AGAIN:
                due.append((f, what))
        elif (a["found"].get("pages") or a["found"].get("expected")) and C.timedelta(hours=2) <= now - kickoff < C.timedelta(days=2) and before["n"] < 3 and (not before.get("at") or now - C.utc(before["at"]) >= C.timedelta(hours=6)) and real_names(root, fid) is None:
            due.append((f, what))
    if not due:
        return 0, []
    client = collector.Client(root, now, env, request)
    for f, what in due[:8]:
        if client.why_not("sweep"):
            break
        if what == "prices":
            data, at = client.get("/odds", {"fixture": int(f["fixture_id"])}, "the helper's comparison", "sweep")
            if data:
                collector.keep_prices(root, f, data, at)
        else:
            from v51_sources import parse_lineups
            data, at = client.get("/fixtures/lineups", {"fixture": int(f["fixture_id"])}, "the helper's comparison", "sweep")
            if data is not None:
                collector.keep_part(root, "lineups", f, {"teams": parse_lineups(data, f["home_team_id"], f["away_team_id"]), "source": "api_football"}, at)
        asked[f"{f['fixture_id']} {what}"] = {"n": (asked.get(f"{f['fixture_id']} {what}") or {"n": 0})["n"] + 1, "at": now.isoformat()}
    C.write(H.state_path(root), {**state, "api": dict(list(asked.items())[-400:])})
    return client.sent, client.faults


# ------------------------------------------------------------------ the helper's own record

def record(root):
    """What the helper is worth so far. Counted apart from everything else of V68."""
    prices, sheets, ends = compared(root, "prices"), compared(root, "line-ups"), compared(root, "score")
    picks = [r for p in sorted((H.folder(root)/"picks").glob("????-??-??.json")) for r in [C.read(p)] if sound(r)]
    done = [r for p in sorted((H.folder(root)/"results").glob("????-??-??.json")) for r in [C.read(p)] if (r or {}).get("state") in ("won", "lost")]
    apart = sorted(r["apart"] for r in prices)
    by_state = {}
    for r in sheets:
        x = by_state.setdefault(r["state"], {"matches": 0, "right": 0, "of": 0})
        x.update(matches=x["matches"] + 1, right=x["right"] + r["right"], of=x["of"] + r["of"])
    won = sum(r["state"] == "won" for r in done)
    return {"prices": {"compared": len(prices), "refused": sum(r.get("state") == "refused" for r in _notes(root, "prices")), "needed": NEEDED, "ready_for_the_owner": len(prices) >= NEEDED, "apart": {"middle": round(median(apart), 5), "nine_of_ten_below": apart[min(len(apart) - 1, int(.9*len(apart)))]} if apart else None, "shared_of_five": round(float(np.mean([r["shared_of_five"] for r in prices])), 3) if prices else None,
                       "same_likeliest": sum(r["same_likeliest"] for r in prices)},
            "line-ups": {"matches": len(sheets), "right": sum(r["right"] for r in sheets), "of": sum(r["of"] for r in sheets), "by_state": by_state, "said_absent_but_started": sum(len(r["said_absent_but_started"]) for r in sheets)},
            "score": {"matches": len(ends), "favourite_failed": sum(not r["favourite_won"] for r in ends), "failures_expected": round(sum(1 - r["favourites_chance"] for r in ends), 2), "failed_with_a_reason_named_before": sum(not r["favourite_won"] and bool(r["said"]) for r in ends)},
            "goalkeepers": {"said": sum(r.get("goalkeepers_said", 0) for r in sheets), "right": sum(r.get("goalkeepers_right", 0) for r in sheets)},
            "pick": {"made": sum(r["state"] == "made" for r in picks), "with_a_web_match": sum(r.get("web_matches_in_the_pair", 0) > 0 for r in picks), "days_without": sum(r["state"] == "no pick" for r in picks), "finished": len(done), "won": won, "expected": round(sum(r["coverage"] for r in done), 3), "range": wilson(won, len(done))}}


def faults(root):
    """Every helper record that was changed after it was saved."""
    base, out = H.folder(root), []
    out += [f"helper/asks/{p.parent.name}/{p.name} was changed after it was saved" for p in base.glob("asks/????-??-??/*.json") if not C.intact(C.read(p))]
    out += v68_last.faults(root)
    return out + [f"helper/picks/{p.name} fails its own check" for p in base.glob("picks/????-??-??.json") if not sound(C.read(p))]


# ------------------------------------------------------------------ one pass

def step(root, clock, env, post, request, days, nearest, s, scores, github=None, rapid=None):
    """Everything that is due for the helper now. ``nearest``: the next lock or later moment of V68. ``github``: how the owner is asked (``v68_budget``)."""
    now, words, cost, used = C.utc(clock()), [], 0., 0
    settings = C67.settings(root)
    key, off = str(env.get("ANTHROPIC_API_KEY") or "").strip(), H.switched_off(env)
    state = C.read(H.state_path(root)) or {}
    waiting = state.get("retry_at") and now < C.utc(state["retry_at"])
    room = nearest is None or (nearest - now).total_seconds() >= QUIET
    held = {d for d in days if S.held(root, d) or L.held(root, d, now)}          # V68's own lock, or its five for a named pair, waits for Claude
    broken = []
    for day in [d for d in days if room or d in held]:             # what is present, missing or old at every chosen match, before anything is asked
        try:
            K68.refresh(root, day, now)
        except Exception as exc:  # noqa: BLE001  a card that cannot be made costs no question and no comparison
            broken.append(f"data check of {day}: {type(exc).__name__}: {exc}"[:200])
    may = (room or held) and not off and key
    words += budget.listen(root, now, env, github) if may else []          # the owner may have allowed more for today
    due = wanted(root, now, days, lambda d: S.opens(root, d, now)[0], env) if may else []
    due = due if room else [q for q in due if q[2].get("first")]      # a lock is held for this check: nothing else may start now
    service = "switched off" if off else "not configured" if not key else str(state.get("state") or "ready")
    fits = [q for q in due if H.affordable(root, now.date().isoformat(), q[0], bool(q[2].get("first")))]
    if due and not fits:
        words.append(f"{len(due)} question{'s'*(len(due) != 1)} waiting: today's budget is used")
    if not waiting:
        words += budget.ask(root, now, env, [q for q in due if q not in fits and H.used_up(root, now.date().isoformat(), q[0], bool(q[2].get("first")))], github)
    if fits and not waiting and state.get("state") != "ready":       # one word first: without credit nothing else is tried
        service, cost = H.check_key(root, key, now, post)
        fits, waiting = fits if service == "ready" else [], service != "ready"
    if fits and not waiting:
        states, paid = H.ask_many(root, fits, key, clock, post)
        cost += paid
        state = C.read(H.state_path(root)) or {}
        tried = state.get("tried") or {}
        for kind, day, f, n in due:
            if states.get((kind, f["fixture_id"])) in ("answered", "answer not usable", "too late"):
                tried[f"{day} {f['fixture_id']} {kind}"] = n
        C.write(H.state_path(root), {**state, "tried": dict(list(tried.items())[-400:])})
        said = sorted(set(states.values()))
        words.append(f"{len(states)} question{'s'*(len(states) != 1)}: {', '.join(said)}")
        words += [f"{f['home_team']} v {f['away_team']}, {kind}: {H.rejected(root, day, f['fixture_id'], kind, n) or 'no reason was kept'}" for kind, day, f, n in due if states.get((kind, f["fixture_id"])) == "answer not usable"]
        service = state.get("state") or service
    elif not due and key and not off and not waiting and room and (not state.get("checked") or now - C.utc(state["checked"]) >= H.KEY_CHECK):
        service, cost = H.check_key(root, key, now, post)
    later, wrong, new = C.utc(clock()), broken, []

    def apart(do, *a):
        """A comparison that breaks off is said, and costs neither the pick nor the rest."""
        try:
            return do(*a)
        except Exception as exc:  # noqa: BLE001
            wrong.append(f"{do.__name__ if hasattr(do, '__name__') else 'a comparison'}: {type(exc).__name__}: {exc}"[:200])
            return None
    if not off:
        used, faults_ = apart(ask_api, root, later, env, request) or (0, [])
        wrong += faults_
    new = [x for do, a in ((compare_prices, (root, later, settings)), (compare_lineups, (root, later)), (compare_scores, (root, later, scores))) for x in apart(do, *a) or ()]
    if fits:
        for day in days:
            apart(K68.refresh, root, day, later)              # the cards with what was just found
    near = nearest is not None and (nearest - later).total_seconds() < QUIET
    last = apart(v68_last.step, root, clock, env, days, lambda d: S.opens(root, d, later)[0], not near, rapid) or {"state": "failed", "words": [], "sent": 0, "left_this_month": None}
    words += [f"RapidAPI, {w}" for w in last["words"]]
    for day in days if last["words"] else ():
        apart(K68.refresh, root, day, C.utc(clock()), True)
    for day in days:
        recs = None if pick_path(root, day).exists() else answers_at_the_lock(root, day)
        if recs is None or not (S.decision(root, day) or later >= S.opens(root, day, later)[0] + C.timedelta(minutes=20)):
            continue
        open_ = any(q[0] == "prices" and q[1] == day for q in wanted(root, later, [day], lambda d: S.opens(root, d, later)[0])) if key and not off else False
        broke = H.affordable(root, later.date().isoformat(), "prices") == 0
        if not open_ or broke or later - C.utc(recs["V67"]["cutoff"]) >= GIVE_UP:
            unasked = "the day's money for price questions was used" if open_ and broke and service == "ready" else service
            words.append(f"{day}: unofficial pick {make_pick(root, day, clock, s, unasked)}")
    apart(grade, root, scores(), later)
    return {"service": service, "words": words, "dollars": cost, "requests": used, "last_option": {k: last[k] for k in ("state", "sent", "left_this_month")}, "faults": wrong, "compared": new, "spent_today": H.spent(root, later.date().isoformat()), "record": record(root)}


def next_look(root, now, days):
    """When line-ups are due next, so that the worker is awake."""
    out = []
    for day in days:
        for f in {f["fixture_id"]: f for f in [*(S.decision(root, day) or {"fixtures": ()})["fixtures"], *(c["fixture"] for c in K68.cards(root, day) if c["for"] != ["V68"])]}.values():
            out += [at for since, _ in SHEETS if (at := C.utc(f["kickoff_utc"]) - since) > now]
    return min(out, default=None)


__all__ = ["NEEDED", "compare_lineups", "compare_prices", "compared", "faults", "grade", "make_pick", "next_look", "pick_path", "recent", "record", "sound", "step", "wanted"]
