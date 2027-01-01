"""The last option: RapidAPI, asked only for what API-Football, GOAL API and Claude have all left open. Weight zero.

Owner, 1 January 2027: "just make it for last option like if there is any available in this api". What the subscribed API
(Free API Live Football Data) really has was looked at the same day:

* **Before a kickoff** an eleven for each team. The answer never says whether it is the announced or the expected one, and one was there
  two days ahead. So it is always called **expected**, never announced, and fills only the open question who stands in goal.
* **After a match** its statistics: expected goals, big chances, shots and 40 more. Asked for V65's official pair and
  the owner's own, when API-Football measured no expected goals.
* It has no injuries and gave no odds, so neither is asked.

The free plan holds 100 requests a month. ``today_left`` shares what is left over the days to the reset, V65's official pair goes first,
and ``rapidapi_client`` stops at a tenth of the allowance, before anything could cost money.

Every answer is sealed below ``data/v68/helper/last`` with its receipt time. ``known`` gives them to any version or agent. No engine, grid,
pair, line or lock reads them. A version that wants to calculate with them needs a test copy of its own first.
Off: repository variable ``RAPIDAPI=off``, or no ``RAPIDAPI_KEY``.
"""
import math

import rapidapi_client as R
import v68_config as C
import v68_helper as H

VERSION = "v68-last-1"
API, SOURCE = "free-api-live-football-data.p.rapidapi.com", "RapidAPI"
FROM, UNTIL = C.timedelta(hours=6), C.timedelta(minutes=20)        # an expected eleven is asked for in this time before a kickoff
AFTER_LOCK = C.timedelta(minutes=35)         # without an answer of Claude: so long after the lock his turn is over
PLAYED, TOO_OLD = C.timedelta(hours=5), C.timedelta(days=3)        # statistics of a match are asked for between these times after its kickoff
LIST_KEEPS = C.timedelta(hours=20)
THEIR_DAY = C.timedelta(hours=5)             # the provider's days begin at midnight of UTC+5
ELEVEN_OLD = C.timedelta(days=6)             # an eleven last written longer before the kickoff than this is of no use
TRIES = 2
BURST = 2                                    # a day may use this many times its even share of the month
NUMBERS = {"Expected Goals": "xg", "Expected Goals On Target": "xg_on_target", "Expected Assists": "expected_assists", "Big Chances Created": "big_chances", "Big Chances Missed": "big_chances_missed", "Total Shots": "shots", "Shots On Target": "shots_on_target",
           "Shots Inside The Box": "shots_in_the_box", "Corners": "corners", "Goalkeeper Saves": "saves", "Red Cards": "red_cards", "Possession": "possession"}


def folder(root):
    return H.folder(root)/"last"


def path(root, kind, fid):
    return folder(root)/kind/f"{fid}.json"


def usage_path(root):
    return C.folder(root)/"usage"/"rapidapi.json"


def off(env):
    return str(env.get("RAPIDAPI") or "").strip().lower() == "off"


# ------------------------------------------------------------------ for every version and agent

def _got(root, kind, fid, cutoff):
    rec = C.read(path(root, kind, fid))
    try:
        return rec if C.intact(rec) and rec["state"] == "answered" and (cutoff is None or C.utc(rec["received"]) <= C.utc(cutoff)) else None
    except C.BAD:
        return None


def known(root, fixture_id, cutoff=None):
    """{"line_ups", "statistics"} of a match that RapidAPI had answered by ``cutoff``, or None for each. Reads only.

    The eleven is an expected one. The statistics are measured after the match, so a forecast of that match can never see them."""
    return {"line_ups": _got(root, "line-ups", fixture_id, cutoff), "statistics": _got(root, "statistics", fixture_id, cutoff)}


# ------------------------------------------------------------------ the month's allowance

def today_left(client, now):
    """How many requests today may still use. None seen yet: one, whose answer names the allowance."""
    row = client.usage["hosts"].get(API) or {}
    a, sent = (row.get("allowances") or {}).get("requests"), (row.get("sent") or {}).get(now.date().isoformat(), 0)
    if not a or not a.get("resets_at") or now >= C.utc(a["resets_at"]):
        return max(0, 1 - sent) if not a else 1
    kept = max(R.LEAST_KEPT, math.ceil(R.KEEP*(a.get("limit") or 0)))
    days = max(1., (C.utc(a["resets_at"]) - now).total_seconds()/86400)
    free = a["remaining"] - kept
    return max(0, min(free, math.ceil(BURST*(free + sent)/days) - sent))


# ------------------------------------------------------------------ reading the answers

def compact(body):
    """[{id, home_id, home, away_id, away, kickoff_utc, league}] of a day's list. An unreadable row is left out."""
    out = []
    for m in ((body or {}).get("response") or {}).get("matches") or () if isinstance((body or {}).get("response"), dict) else ():
        try:
            out.append({"id": str(int(m["id"])), "home_id": str(int(m["home"]["id"])), "home": str(m["home"]["name"]), "away_id": str(int(m["away"]["id"])), "away": str(m["away"]["name"]), "kickoff_utc": C.utc(m["time"]).isoformat(), "league": m.get("leagueId")})
        except C.BAD:
            continue
    return out


def eleven(body, team, kickoff):
    """({players, goalkeeper, written}, None) of one team's answer, or (None, why it cannot be used)."""
    parts = ((body or {}).get("response") or {}).get("lineup") if isinstance((body or {}).get("response"), dict) else None
    parts = [p for p in parts if isinstance(p, dict)] if isinstance(parts, list) else []
    rows = next((p["PlayerMetricsData"].get("Rows") for p in parts if isinstance(p.get("PlayerMetricsData"), dict)), None) or []
    men = [r["Athlete"] for r in rows if isinstance(r, dict) and isinstance(r.get("Athlete"), dict) and r["Athlete"].get("ID") and str(r["Athlete"].get("Name") or "").strip()]
    if not men:
        return None, "no line-up"
    if len(men) != 11 or len({m["ID"] for m in men}) != 11:
        return None, "not eleven different players"
    if sum(str(team) in (str(m.get("Club")), str(m.get("NationalTeamID"))) for m in men) < 9:
        return None, "players of another team"
    keepers = [m for m in men if m.get("PositionId") == 1]
    if len(keepers) != 1:
        return None, "not one goalkeeper"
    times = [v.get("LastUpdateTime") for p in parts for k in p.get("KeyMetricsData") or () if isinstance(k, dict) for v in k.values() if isinstance(v, dict)]
    try:
        written = max((C.utc(t) for t in times if t), default=None)
    except C.BAD:
        written = None
    if written is None or C.utc(kickoff) - written > ELEVEN_OLD:
        return None, "no time, or an old line-up"
    name = lambda m: " ".join(str(m["Name"]).split())[:60]                                                                # noqa: E731
    return {"players": [name(m) for m in men], "goalkeeper": name(keepers[0]), "written": written.isoformat()}, None


def statistics(body, home, away):
    """{"home": {xg, ...}, "away": {...}} or None unless expected goals of both teams are there. A missing number stays missing."""
    rows = ((body or {}).get("response") or {}).get("stats") if isinstance((body or {}).get("response"), dict) else None
    out = {str(home): {}, str(away): {}}
    for r in rows if isinstance(rows, list) else ():
        try:
            side, key = out.get(str(r["competitorId"])), NUMBERS.get(r["name"])
            value = float(str(r["value"]).rstrip("%"))
        except C.BAD:
            continue
        if side is not None and key and math.isfinite(value) and 0 <= value <= 100:
            side[key] = value
    h, a = out[str(home)], out[str(away)]
    return {"home": h, "away": a} if home != away and "xg" in h and "xg" in a and max(h["xg"], a["xg"]) <= 15 else None


# ------------------------------------------------------------------ what is due

def _state(card, name):
    return next((x["state"] for x in card["items"] if x["item"] == name), None)


def _others_have_it(root, fid, now):
    """Did GOAL API already bring both announced elevens?"""
    from v51_sources import confirmed_goal_lineups, latest_part
    return any(confirmed_goal_lineups(latest_part(root, fid, part, now)) for part in ("goal_api", "goal_api_late"))


def _measured(root, fid, now):
    from v51_sources import has_xg, stats_record
    return has_xg(stats_record(root, fid, now))


def open_(root, kind, fid, state):
    return not path(root, kind, fid).exists() and (state.get("tried") or {}).get(f"{fid} {kind}", 0) < TRIES


def still_chosen(root, day, now):
    """(matches chosen now, matches of V65's locked pair and the owner's own). A card can be of a pair that was dropped: no request for it."""
    import v59_owner_pair as owner
    import v68_check as K68
    from v68_results import official
    made = {str(f["fixture_id"]) for f in (official(root, day) or {"fixtures": ()})["fixtures"]}
    own = {(str(g["home_team_id"]), str(g["away_team_id"])) for _, pair in owner.extras(day) for g in pair["games"]}
    made |= {c["fixture_id"] for c in K68.cards(root, day) if (str(c["fixture"]["home_team_id"]), str(c["fixture"]["away_team_id"])) in own}
    return {f["fixture_id"] for f, _ in K68.subjects(root, day, now)}, made


def due(root, now, days, lock_of, env, state):
    """[(kind, day, fixture, is it V65's official pair)], the official pair first, the nearest kickoff first."""
    import v68_check as K68
    before, after = [], []
    claude = bool(str(env.get("ANTHROPIC_API_KEY") or "").strip()) and not H.switched_off(env)
    for day in days:
        cards = K68.cards(root, day)
        now_chosen, locked = still_chosen(root, day, now) if cards else ((), ())
        for c in cards:
            f, fid = c["fixture"], c["fixture_id"]
            left, official = C.utc(f["kickoff_utc"]) - now, K68.WHO["official"] in c["for"]
            if fid in now_chosen and UNTIL < left <= FROM and _state(c, "goalkeepers") == "missing" and open_(root, "line-ups", fid, state):
                his_turn_is_over = not claude or bool(H.asks(root, day, fid, "news")) or now >= lock_of(day) + AFTER_LOCK
                if his_turn_is_over and not _others_have_it(root, fid, now):
                    before.append((not official, left, int(fid), ("line-ups", day, f, official)))
            elif fid in locked and PLAYED <= -left <= TOO_OLD and open_(root, "statistics", fid, state) and not _measured(root, fid, now):
                after.append((not official, left, int(fid), ("statistics", day, f, official)))
    once = {}
    for *_, q in [*sorted(before, key=lambda r: r[:3]), *sorted(after, key=lambda r: r[:3])]:
        once.setdefault((q[0], q[2]["fixture_id"]), q)
    return list(once.values())


def kept_for_the_official(root, now, days, state):
    """Requests that V65's official matches of the next hours could still need today: everybody else leaves these."""
    import v68_check as K68
    some = {c["fixture_id"]: c for day in days for c in K68.cards(root, day) if K68.WHO["official"] in c["for"] and c["fixture_id"] in still_chosen(root, day, now)[0] and _state(c, "goalkeepers") == "missing" and open_(root, "line-ups", c["fixture_id"], state)
            and now + UNTIL < C.utc(c["fixture"]["kickoff_utc"]) and (C.utc(c["fixture"]["kickoff_utc"]) - FROM).date() <= now.date()}
    lists = {their_day(c["fixture"]) for c in some.values()} - {d for c in some.values() for d in [their_day(c["fixture"])] if fresh_list(root, d, now)}
    return 2*len(some) + len(lists)


# ------------------------------------------------------------------ asking

def their_day(f):
    return (C.utc(f["kickoff_utc"]) + THEIR_DAY).date().isoformat()


def fresh_list(root, day, now):
    rec = C.read(folder(root)/"lists"/f"{day}.json")
    try:
        return rec["matches"] if rec and now - C.utc(rec["received"]) < LIST_KEEPS else None
    except C.BAD:
        return None


class Later(Exception):
    """Not now. The reason is the text."""


def _ask(client, where, params):
    try:
        got = client.get(API, where, params)
    except R.Closed as exc:
        raise Later(client.hide(exc).removeprefix(API + ": ")) from None
    if got["status"] != 200 or not isinstance(got["body"], dict) or got["body"].get("status") not in (None, "success"):
        raise Later(f"no usable answer ({got['state']}, {got['status']})")
    return got["body"], got["received"]


def event_of(client, root, f, now):
    """Their match that is ours, or None. Both names, the sides and the kickoff must agree, and no second match may be as near."""
    from v51_sources import goal_match
    day = their_day(f)
    rows = fresh_list(root, day, now)
    if rows is None:
        body, at = _ask(client, "/football-get-matches-by-date", {"date": day.replace("-", "")})
        rows = compact(body)
        C.write(folder(root)/"lists"/f"{day}.json", {"day": day, "received": at, "matches": rows})
    return goal_match(rows, f)


def cost(root, kind, f, now):
    other = C.read(path(root, "line-ups", f["fixture_id"])) or {}
    return (2 if kind == "line-ups" else 1) + (not (kind == "statistics" and other.get("event")) and fresh_list(root, their_day(f), now) is None)


def one(client, root, kind, day, f, clock):
    """Ask about one match and seal what came. Returns it in words."""
    now = C.utc(clock())
    event = (C.read(path(root, "line-ups", f["fixture_id"])) or {}).get("event") if kind == "statistics" else None
    event = event or event_of(client, root, f, now)
    about = {"kind": kind, "day": str(day), "fixture_id": f["fixture_id"], "match": f"{f['home_team']} v {f['away_team']}", "kickoff_utc": C.utc(f["kickoff_utc"]).isoformat(), "event": event, "source": SOURCE, "api": API, "weight_in_the_forecast": 0, "version": VERSION}
    if event is None:
        body = {"state": "nothing", "why": "the match is not in its list"}
    elif kind == "statistics":
        answer, _ = _ask(client, "/football-get-match-all-stats", {"eventid": event["id"]})
        teams = statistics(answer, event["home_id"], event["away_id"])
        body = {"state": "answered", "teams": teams} if teams else {"state": "nothing", "why": "no expected goals of both teams"}
    else:
        sides, why = {}, {}
        for side in ("home", "away"):
            answer, _ = _ask(client, f"/football-get-{side}team-lineup", {"eventid": event["id"]})
            sides[side], why[side] = eleven(answer, event[f"{side}_id"], f["kickoff_utc"])
        if sides["home"] and sides["away"] and set(sides["home"]["players"]) & set(sides["away"]["players"]):
            sides, why = {"home": None, "away": None}, {"home": "one player in both teams", "away": "one player in both teams"}
        body = {"state": "answered", "expected": True, "announced": False, **sides, "why": {k: v for k, v in why.items() if v}} if any(sides.values()) else {"state": "nothing", "why": why["home"] or why["away"]}
    at = C.utc(clock())
    if kind == "line-ups" and at >= C.utc(f["kickoff_utc"]):
        return f"{about['match']}: too late"
    C.write(path(root, kind, f["fixture_id"]), C.seal({**about, **body, "received": at.isoformat()}), once=True)
    word = "statistics after the match" if kind == "statistics" else "expected line-ups"
    return f"{about['match']}: {word} " + ("found" if body["state"] == "answered" else f"not found, {body['why']}")


def step(root, clock, env, days, lock_of, room=True, send=None):
    """One pass of the last option. {state, words, sent, left_this_month}. Never raises for a fault of the provider."""
    now, words = C.utc(clock()), []
    if off(env) or not str(env.get("RAPIDAPI_KEY") or "").strip():
        return {"state": "switched off" if off(env) else "not configured", "words": [], "sent": 0, "left_this_month": None}
    client = R.Rapid(root, clock, env, send, usage_path(root))
    state = C.read(folder(root)/"state.json") or {}
    wait = state.get("retry_at") and now < C.utc(state["retry_at"])
    days = list(dict.fromkeys([*(C.later(C.sydney_day(now), -n) for n in (3, 2, 1)), *days]))
    for kind, day, f, official in due(root, now, days, lock_of, env, state) if room and not wait else ():
        need, have = cost(root, kind, f, now), today_left(client, now)
        row = client.usage["hosts"].get(API) or {}
        need = min(need, 1) if not row.get("allowances") else need           # the very first answer names the allowance
        if have < need + (0 if official and kind == "line-ups" else kept_for_the_official(root, now, days, state)):
            continue
        try:
            words.append(one(client, root, kind, day, f, clock))
        except Later as exc:
            words.append(f"{f['home_team']} v {f['away_team']}: {exc}")
            tried = state.setdefault("tried", {})
            tried[f"{f['fixture_id']} {kind}"] = tried.get(f"{f['fixture_id']} {kind}", 0) + 1
            state.update(tried=dict(list(tried.items())[-200:]), retry_at=(now + C.timedelta(minutes=20)).isoformat())
            C.write(folder(root)/"state.json", state)
            break
    a = ((client.usage["hosts"].get(API) or {}).get("allowances") or {}).get("requests") or {}
    return {"state": "ready", "words": words, "sent": client.sent, "left_this_month": a.get("remaining")}


# ------------------------------------------------------------------ on the card

def on_card(items, card, rec, item):
    """Fill the goalkeepers that are still open. Nobody else's fact is replaced, and a man who is listed as out is a conflict."""
    if not rec or items["goalkeepers"]["state"] != "missing":
        return card
    some = {s: rec[s]["goalkeeper"] for s in ("home", "away") if rec.get(s)}
    if len(some) < 2 and items["goalkeepers"]["source"]:       # somebody else already named one of them
        return card
    out = [p.split(" (")[0].strip() for name in ("injuries", "suspensions") if items[name]["state"] in ("present", "old") for p in items[name]["words"].replace(". Also found by Claude: ", ", ").split("), ")]
    gone = [n for n in some.values() if any(H.alike(n, p) >= H.ALIKE for p in out)]
    both = len(some) == 2
    words = "expected: " + ", ".join(f"{n} ({s})" for s, n in some.items()) + ("" if both else ". The other one is not known")
    if gone:
        words += f". {' and '.join(gone)}: also listed as out"
    items["goalkeepers"] = item("goalkeepers", "conflict" if gone else "present" if both else "missing", words, SOURCE, rec["received"])
    return {**card, "expected_line_ups": [*card["expected_line_ups"], SOURCE]}


def faults(root):
    return [f"helper/last/{p.parent.name}/{p.name} was changed after it was saved" for kind in ("line-ups", "statistics") for p in sorted((folder(root)/kind).glob("*.json")) if not C.intact(C.read(p))]


__all__ = ["compact", "due", "eleven", "faults", "known", "on_card", "statistics", "step", "today_left"]
