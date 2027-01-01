"""The data check of every chosen match: what is present, missing or old, what Claude found for it, and where sources disagree.

For V65's official pair, V68's pair and the owner's own pairs, each match once however many pairs it stands in. A card has eight
items (``ITEMS``) with a state, a source and a time:

* **present**  received and still new enough
* **old**      received, but longer ago than the item keeps (``KEEPS``)
* **missing**  not received, or an answer that says nothing. An empty injury list is "not known", never "nobody is out"
* **conflict** two sources say different things

Before the lock Claude checks V65's official pair, the owner's own and V68's in any case (``claude_first``), after it only what is missing is asked
(``missing``). A fact of his counts only with a page he really opened (``v68_helper``). The card says which it is. Nothing here has any
weight: no engine, pair or line reads a card. A card is written again until the kickoff and
never afterwards, so that it can be compared with the real line-ups and the score (``v68_unofficial``).
"""
from collections import defaultdict
from functools import lru_cache

import v66_data as raw
import v66_evidence as evidence
import v67_config as C67
import v67_market as K
import v67_players as P
import v68_collect as collector
import v68_config as C
import v68_helper as H
import v68_last
import v68_math as M
import v68_select as S
from v68_view import View

VERSION = "v68-check-1"
ITEMS = ("kickoff time", "teams", "prices", "injuries", "suspensions", "line-ups", "goalkeepers", "expected goals")
ASKED = ("injuries", "suspensions", "goalkeepers")      # one question of Claude looks for these. Line-ups have a question of their own
KEEPS = {"injuries": C.timedelta(hours=12)}             # how long an answer counts as new. Fixture lists and prices have the engines' own limits
MEASURED = 5                                 # matches with measured expected goals that each team needs
AGAIN = C.timedelta(minutes=15)              # a card is worked out again after this, sooner when an answer arrived or a kickoff is near
NEAR = C.timedelta(minutes=95)
NOT_KNOWN = "not known. An empty or missing list says nothing about who is out"
PRICE_WORDS = {"provider expired": "the bookmakers changed them too long ago to count", "receipt expired": "downloaded too long ago to count", "missing": "none received"}
WHO = {"official": "V65 official", "unofficial": "V65 unofficial", "unofficial_2": "V65 unofficial 2"}


def path(root, day, fid):
    return H.folder(root)/"cards"/str(day)/f"{fid}.json"


def cards(root, day):
    return [r for p in sorted((H.folder(root)/"cards"/str(day)).glob("*.json")) for r in [C.read(p)] if r]


# ------------------------------------------------------------------ which matches

def subjects(root, day, now):
    """[(fixture, whose it is)] of all chosen matches of a day, V65's official pair first. Each match once."""
    import v59_owner_pair as owner
    import v65_early
    from v68_results import official
    rows, order, who = S.S67.slate(root, now)[0], [], defaultdict(list)

    def add(ids, name):
        for i in ids:
            if i in rows:
                order.append(i)
                who[i].append(name)
    v65 = official(root, day)
    add([str(f["fixture_id"]) for f in v65["fixtures"]] if v65 else [str(g["fixture_id"]) for g in (v65_early.nomination(day, C.Path(root)) or {}).get("games") or ()], WHO["official"])
    rec = S.decision(root, day)
    view = {} if rec else (C.read(C.path_of(root, "outlook", day)) or {}).get("forecast") or {}
    held = [] if rec else S.held(root, day)            # the pair V68's lock waits with, until Claude has checked it
    add([f["fixture_id"] for f in rec["fixtures"]] if rec else [f["fixture_id"] for f in held] or ([f["fixture_id"] for f in view["fixtures"]] if view and (S.preview_expires(view) or now) > now else []), "V68")
    for track, pair in owner.extras(day):
        teams = {(str(g["home_team_id"]), str(g["away_team_id"])) for g in pair["games"]}
        add([i for i, f in rows.items() if (str(f["h"]), str(f["a"])) in teams and C.sydney_day(C.stamp(f["ko"])) == str(day)], WHO.get(track, track))
    return [(S.fixture(rows[i]), who[i]) for i in dict.fromkeys(order)]


# ------------------------------------------------------------------ one card from stored answers

def _item(name, state, words, source=None, at=None):
    return {"item": name, "state": state, "words": words, "source": source, "at": at}


def _names(rows):
    return ", ".join(f"{p['name'] or 'a player'} ({p['side']}, {'out' if p['sure'] else 'doubtful'})" for p in rows[:8]) + (f" and {len(rows) - 8} more" if len(rows) > 8 else "")


def _absent(gone, name, now):
    """Injuries or suspensions from API-Football's answer."""
    rows = [{**p, "side": side, "sure": p["state"] == "confirmed"} for side in ("home", "away") for p in gone[side] if (p["kind"] == "suspension") == (name == "suspensions")]
    if not rows:
        return _item(name, "missing", NOT_KNOWN)
    old = now - C.utc(gone["received"]) > KEEPS["injuries"]
    return _item(name, "old" if old else "present", _names(rows), "API-Football", gone["received"])


def _expected_goals(root, fixture, now, results):
    """How many of each team's last matches have measured expected goals. Never filled in. ``results``: gives all known results, read once."""
    keep = {int(fixture["home_team_id"]): [], int(fixture["away_team_id"]): []}
    for r in results():
        for t in (r[3], r[4]):
            if t in keep:
                keep[t].append(r)
    counts = [sum("xg" in g for g in evidence.measured(C.Path(root)/"v47_pro_five"/"v51", rows, t, now.timestamp())["games"]) for t, rows in keep.items()]
    words = f"measured in {counts[0]} and {counts[1]} of the last 20 matches"
    return _item("expected goals", "present" if min(counts) >= MEASURED else "missing", words, "API-Football" if max(counts) else None, now.isoformat() if max(counts) else None)


def _one(root, view, day, fixture, who, now, row, settings, old, results):
    items, fid = [], fixture["fixture_id"]
    if row is None:
        items += [_item("kickoff time", "missing", "the match is not in the newest list"), _item("teams", "missing", "the match is not in the newest list")]
    else:
        seen = C.stamp(row["seen"])
        state = "old" if now - seen > C.FEED_AGE else "present"
        items += [_item("kickoff time", state, C.stamp(row["ko"]).isoformat(), "API-Football", seen.isoformat()), _item("teams", state, f"{row['home']} v {row['away']}, numbers {row['h']} and {row['a']}", "API-Football", seen.isoformat())]
    got, why = K.answer(view, fixture, now, settings)
    newest = collector.newest(root, fid)
    items.append(_item("prices", "present", f"{len(got['lists'])} bookmakers", "API-Football", got["newest_receipt"]) if got else _item("prices", "old" if newest else "missing", PRICE_WORDS.get(str(why).replace("prices: ", ""), str(why).replace("prices: ", "")), "API-Football" if newest else None, newest and newest.isoformat()))
    gone = P.absences(view, fixture, now)
    items += [_absent(gone, name, now) for name in ("injuries", "suspensions")]
    sheet, at = P.published(view, fixture, now)
    left = C.utc(fixture["kickoff_utc"]) - now
    items.append(_item("line-ups", "present", "both announced elevens", "API-Football", at) if sheet else _item("line-ups", "missing", "not out yet. Teams publish them about an hour before the kickoff" if left > C.timedelta(minutes=75) else "not received"))
    first = [(sheet[s][2] or [None])[0] for s in ("home", "away")] if sheet else [None]
    items.append(_item("goalkeepers", "present", f"{first[0]} and {first[1]}, first on the two line-ups", "API-Football", at) if all(first) else _item("goalkeepers", "missing", "not known"))
    before = next((x for x in (old or {}).get("items") or () if x["item"] == "expected goals"), None)
    items.append(before if before and now - C.utc(old["measured_at"]) < C.timedelta(hours=12) else _expected_goals(view, fixture, now, results))
    chances = got and M.X.view(got["grid"])["result"]
    side = got and max(("home", "away"), key=lambda s: chances[s])
    return {"day": str(day), "fixture_id": fid, "match": S.named(fixture), "fixture": fixture, "for": who, "at": now.isoformat(), "measured_at": old["measured_at"] if before is items[-1] else now.isoformat(),
            "items": items, "favourite": side and {"side": side, "team": fixture[f"{side}_team"], "chance": chances[side]}, "conflicts": [], "favourite_could_fail": None, "expected_line_ups": [], "cost": 0., "asked": [], "weight_in_any_forecast": 0, "version": VERSION}


def with_finds(card, asks, last=None):
    """The card with what Claude found for it. API-Football's own facts stay, and a different kickoff time is said as a conflict.
    ``last``: RapidAPI's expected line-ups. They fill only what is still open after him (``v68_last``)."""
    items = {x["item"]: x for x in card["items"]}
    card = {**card, "cost": round(sum(a["dollars"] for a in asks), 5), "asked": [{"kind": a["kind"], "at": a["received"], "model": a["model"], "dollars": a["dollars"], "opened": len(a["pages"])} for a in asks]}
    for a in asks:
        x, at = a["found"], a["received"]
        if a["kind"] == "news":
            listed = [p.split(" (")[0] for name in ("injuries", "suspensions") if items[name]["source"] == "API-Football" for p in items[name]["words"].split("), ")]
            for name in ("injuries", "suspensions"):
                rows = [n for n in x["absent"] if (n["why"] == "suspension") == (name == "suspensions")]
                more = [n for n in rows if not any(H.alike(n["name"], p) >= H.ALIKE for p in listed)]
                if rows and items[name]["state"] != "present":
                    items[name] = _item(name, "present", _names(rows), ", ".join(sorted({s for n in rows for s in n["sites"]})), at)
                elif more and items[name]["source"] == "API-Football":      # both were asked: who is missing in API-Football's list is said
                    items[name] = {**items[name], "words": f"{items[name]['words']}. Also found by Claude: {_names(more)}", "source": ", ".join(["API-Football", *sorted({s for n in more for s in n["sites"]})])}
            keepers = x.get("goalkeepers") or []
            if keepers and items["goalkeepers"]["state"] != "present":
                both = {k["side"] for k in keepers} == {"home", "away"}
                items["goalkeepers"] = _item("goalkeepers", "present" if both else "missing", "expected: " + ", ".join(f"{k['name']} ({k['side']})" for k in keepers) + ("" if both else ". The other one is not known"), ", ".join(sorted({s for k in keepers for s in k["sites"]})), at)
            ours = C.utc(card["fixture"]["kickoff_utc"]).strftime("%H:%M")
            apart = [k for k in x.get("kickoff") or () if _minutes(k["utc"], ours) > 5]
            if apart:
                items["kickoff time"] = {**items["kickoff time"], "state": "conflict", "words": f"{ours} UTC in API-Football's list, " + ", ".join(f"{k['utc']} UTC on {k['site']}" for k in apart)}
            card["conflicts"] = [*card["conflicts"], *(x.get("conflicts") or ())]
            card["favourite_could_fail"] = x.get("favourite_could_fail") or card["favourite_could_fail"]
            card["expected_line_ups"] = [p["site"] for p in x.get("expected") or ()] or card["expected_line_ups"]
        elif a["kind"] == "line-ups" and items["line-ups"]["state"] != "present":
            if x["state"] == "confirmed by two sites":
                items["line-ups"] = _item("line-ups", "present", "announced, the same players on two sites", ", ".join(x["sites"]), at)
            elif x["state"] != "not found":
                words = {"two sites differ": "the sites name different players", "one team confirmed by two sites": "one team's is confirmed by two sites, the other team's is not"}.get(x["state"], "on one site only. Two different sites are needed")
                items["line-ups"] = _item("line-ups", "conflict" if x["state"] == "two sites differ" else "missing", words, ", ".join(x["sites"]), at)
    card = v68_last.on_card(items, card, last, _item)
    return {**card, "items": [items[k] for k in ITEMS]}


def _minutes(a, b):
    """The distance of two clock times, over midnight as well."""
    x, y = (int(t[:2])*60 + int(t[3:]) for t in (a, b))
    return min(abs(x - y), 1440 - abs(x - y))


def missing(card):
    """What Claude should look for: the items of its one question that nobody has delivered."""
    return [x["item"] for x in card["items"] if x["item"] in ASKED and x["state"] != "present"]


def build(root, day, some, now, old=None):
    """The cards of these matches from everything that was received by ``now``. Nothing is written."""
    now, rows, settings = C.utc(now), S.S67.slate(root, C.utc(now))[0], C67.settings(root)["market"]
    with View(root) as view:
        results = lru_cache(maxsize=1)(lambda: raw.known(raw.history(view.root, now)[0], now.timestamp()))
        made = [_one(root, view.root, day, f, who, now, rows.get(f["fixture_id"]), settings, (old or {}).get(f["fixture_id"]), results) for f, who in some]
    return [with_finds(c, [a for kind in ("news", "line-ups") for a in H.asks(root, day, c["fixture_id"], kind)], v68_last.known(root, c["fixture_id"], now)["line_ups"]) for c in made]


def refresh(root, day, now, force=False):
    """Write the cards that are due. Nothing after a kickoff: the last card before it stays. Returns every card of the day."""
    now, have = C.utc(now), {c["fixture_id"]: c for c in cards(root, day)}

    def due(f, who):
        left, c = C.utc(f["kickoff_utc"]) - now, have.get(f["fixture_id"])
        if left <= C.timedelta(0):
            return False
        asks = sum(len(H.asks(root, day, f["fixture_id"], k)) for k in ("news", "line-ups"))
        return force or c is None or c["for"] != who or len(c["asked"]) != asks or left <= NEAR or now - C.utc(c["at"]) >= AGAIN
    some = [(f, who) for f, who in subjects(root, day, now) if due(f, who)]
    for c in build(root, day, some, now, have) if some else ():
        C.write(path(root, day, c["fixture_id"]), c)
        have[c["fixture_id"]] = c
    return list(have.values())


# ------------------------------------------------------------------ for the pages

def view(card):
    """What the pages show of one card."""
    return {**{k: card.get(k) for k in ("fixture_id", "match", "for", "at", "items", "favourite", "conflicts", "favourite_could_fail", "cost", "asked")}, "found": [x["item"] for x in card["items"] if x["state"] == "present"], "still_missing": [x["item"] for x in card["items"] if x["state"] != "present"]}


__all__ = ["ASKED", "ITEMS", "build", "cards", "missing", "path", "refresh", "subjects", "view", "with_finds"]
