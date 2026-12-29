"""Three daily research tracks under V67: football alone, bookmakers alone, and the one combined decision.

They answer one question: where do hits come from, the choice of the matches or the chances of the scores?

* **football**: ranks every qualifying match by the football calculation. ``football_rows`` is given no folder and no price
  setting, so it cannot open a price.
* **bookmakers**: ranks every qualifying match by valid prices. ``bookmaker_rows`` is given no football calculation.
* **combined**: a reference to the day's V67 decision, or to the note that it has none. It is never worked out here.

The first two choose their own pair, freeze five lines before kickoff and are private: no page shows their picks. Every record
is written once, with its own number, and graded on its own matches. A track that fails says so and costs nothing else.
The five-line rule, the floor of 5%, four different teams and the 20 minutes before kickoff are the decision's own.
"""
from collections import Counter

import v67_config as C
import v67_market as K
import v67_math as X
import v67_select as S

VERSION = "v67-tracks-1"
FROM_DAY = "2026-12-31"                      # the first Sydney match day with all three tracks
TRACKS = {"football": "football alone", "bookmakers": "bookmakers alone", "combined": "the one V67 decision"}
PRIVATE = ("football", "bookmakers")
AGAIN = C.timedelta(minutes=10)              # a track without a valid pair is tried again


def number(day, track):
    return f"v67-track-{track}-{day}"


def path_of(root, day, name):
    return S.path_of(root, "tracks", day, name)


def waiting_path(root, day):
    return C.folder(root) / "usage" / f"{day}-tracks.json"


def saved(root, day, track):
    rec = C.read(path_of(root, day, track))
    return rec if C.intact(rec) and rec.get("id") == number(day, track) else None


# ------------------------------------------------------------------ each source alone

def football_rows(matches, foot):
    """([{fixture, basis, grid}], {reason: count}) from football facts alone."""
    rows, refused = [], Counter()
    for f in matches:
        got, why = foot.answer({**f, "neutral": False})
        if got is None:
            refused[why] += 1
            continue
        rows.append({"fixture": S.wide(f), "basis": {"rates": got["rates"], "matches_known": got["matches_known"]}, "_grid": got["grid"]})
    return rows, dict(sorted(refused.items()))


def bookmaker_rows(root, matches, now, until, settings):
    """([{fixture, basis, grid}], {reason: count}) from accepted prices alone. ``until``: when the lines will be written."""
    rows, refused = [], Counter()
    for f in matches:
        got, why = K.answer(root, S.wide(f), now, settings, until=until)
        if got is None:
            refused[why] += 1
            continue
        grid = X.grid(got["grid"]).round(10)
        rows.append({"fixture": S.wide(f), "basis": {"grid": grid.tolist(), "bookmakers": got["bookmakers"], "age_minutes": got["age_minutes"], "first_expiry": got["first_expiry"], "prices_sha256": got["prices_sha256"]}, "_grid": X.grid(grid)})
    return rows, dict(sorted(refused.items()))


def qualifying(root, now, day):
    """The day's senior matches that could still be locked: the same pool for both sources, whatever either knows about them."""
    return [f for f in S.open_matches(root, now, day) if C.stamp(f["ko"]) - now >= C.LAST_LOCK + C.PRICE_LEAD and now.timestamp() - f["seen"] <= C.FEED_AGE.total_seconds()]


def choose(rows):
    """((first row, second row, five lines, pairs compared, pairs above the floor), None) or (None, why)."""
    if len(rows) < C.LEAST_MATCHES:
        return None, f"{len(rows)} matches could be worked out, at least {C.LEAST_MATCHES} are needed"
    pairs, compared = X.best_pairs([r["_grid"] for r in rows], [(r["fixture"]["home_team_id"], r["fixture"]["away_team_id"]) for r in rows], None, C.LEAST)
    for _, _, i, j in pairs:
        a, b = S.ordered(rows[i], rows[j])
        lines = X.five(a["_grid"], b["_grid"], X.MAIN, floor=C.LEAST)
        if lines and sum(r[0] for r in lines) >= C.LEAST:
            return (a, b, lines, compared, len(pairs)), None
    return None, f"no pair of four different teams reached {C.LEAST:.0%}"


# ------------------------------------------------------------------ freezing

def freeze(root, day, track, foot, s, clock, last=False):
    """Write one private track once. Returns its state. ``last``: nothing more can come, so a no-pick is final."""
    if saved(root, day, track):
        return "saved"
    now = max(foot.cutoff, C.utc(clock())) if track == "bookmakers" else foot.cutoff
    pool, got, why, rows, refused = qualifying(root, now, day), None, "", [], {}
    for _ in range(3):
        rows, refused = football_rows(pool, foot) if track == "football" else bookmaker_rows(root, pool, now, C.utc(clock()) + C.PRICE_LEAD, s["market"])
        got, why = choose(rows)
        issued = C.utc(clock())
        if got is None or track == "football" or all(C.utc(r["basis"]["first_expiry"]) >= issued for r in got[:2]):
            break
        got, why = None, S.EXPIRED
    if got and min(C.utc(r["fixture"]["kickoff_utc"]) for r in got[:2]) - issued < C.LAST_LOCK:
        got, why = None, "the deadline has passed"
    if got is None and not last:
        C.write(waiting_path(root, day), {**(C.read(waiting_path(root, day)) or {}), track: {"at": issued.isoformat(), "why": why}})
        return "waiting: " + why
    body = {"id": number(day, track), "day": str(day), "track": track, "source": TRACKS[track], "published": False, "official": False, "cutoff": now.isoformat(), "issued": issued.isoformat(),
            "pool": {"qualifying": len(pool), "worked_out": len(rows), "refused": refused, "fixtures": [r["fixture"]["fixture_id"] for r in rows]}, "line_rule": X.MAIN, "ranking": "coverage of its own five likeliest lines", **S.about_code(s)}
    if got:
        a, b, lines, compared, fine = got
        body.update(status="pick", fixtures=[r["fixture"] for r in (a, b)], identity=S.identity(r["fixture"] for r in (a, b)), lines=X.D.text(lines), chances=[round(r[0], 9) for r in lines], coverage=round(sum(r[0] for r in lines), 9),
                    basis=[r["basis"] for r in (a, b)], pairs_compared=compared, pairs_above_the_floor=fine)
    else:
        body.update(status="no pick", why=why)
    C.write(path_of(root, day, track), C.seal(body), once=True)
    return body["status"]


def link(root, day, s):
    """The combined track: which decision, or which note of a day without one, it stands for. It never makes one."""
    if saved(root, day, "combined"):
        return "saved"
    rec, none = S.decision(root, day), C.read(S.path_of(root, "skips", day))
    if rec is None and not C.intact(none):
        return "waiting for the decision"
    body = {"id": number(day, "combined"), "day": str(day), "track": "combined", "source": TRACKS["combined"], "published": rec is not None, "official": False}
    body.update({"status": "pick", "decision": rec["sha256"], "identity": S.identity(rec["fixtures"]), "issued": rec["issued"]} if rec else {"status": "no pick", "skip": none["sha256"], "why": "; ".join(none["why"])})
    C.write(path_of(root, day, "combined"), C.seal({**body, **S.about_code(s)}), once=True)
    return body["status"]


def lock_waits(root, day, now):
    """Is a lock due in these minutes: just before and after it opens, or shortly before its deadline? Then no research starts."""
    named = None if S.decision(root, day) or S.withdrawn(root, day) else S.nomination(root, day)
    if not named:
        return False
    first = S.first_kickoff(named["pair"])
    opens, closes, some = S.lock_opens(day, first), first - C.LAST_LOCK, C.timedelta(minutes=10)
    return opens - C.timedelta(minutes=3) <= now <= opens + some or closes - some <= now <= closes


def run(w, days):
    """({day: {track: state}}, faults, the next moment). ``w``: the pass (``v67_agents.Work``)."""
    out, faults, after = {}, [], []
    for day in days:
        now = C.utc(w.clock())
        if str(day) < FROM_DAY:
            continue
        state = {}
        opens, closes = S.register_opens(w.root, day, now), C.midnight(day) + C.REGISTER_UNTIL
        todo = [t for t in PRIVATE if not saved(w.root, day, t)]
        if todo and now < opens:
            after.append(opens)
        elif todo and any(lock_waits(w.root, d, now) for d in days):
            state.update(dict.fromkeys(todo, "after the lock"))
            after.append(now + C.timedelta(minutes=2))
        elif todo:
            old = C.read(waiting_path(w.root, day)) or {}
            for track in todo:
                last = now >= closes
                if not last and track in old and now - C.utc(old[track]["at"]) < AGAIN:
                    state[track] = "waiting: " + old[track]["why"]
                    after.append(C.utc(old[track]["at"]) + AGAIN)
                    continue
                try:
                    state[track] = freeze(w.root, day, track, w.football()[0], w.s, w.clock, last)
                except Exception as exc:  # noqa: BLE001  a private trial is written down and never stops anything else
                    state[track] = "failed"
                    faults.append(f"{day} track {track}: {type(exc).__name__}: {exc}"[:200])
                if state[track].startswith("waiting"):
                    after.append(now + AGAIN)
        try:
            state["combined"] = link(w.root, day, w.s)
        except Exception as exc:  # noqa: BLE001
            faults.append(f"{day} track combined: {type(exc).__name__}: {exc}"[:200])
        out[day] = state
    return out, faults, min(after, default=None)


# ------------------------------------------------------------------ checks

def wrong(root):
    """Every fault of the saved tracks, in words."""
    out = []
    for path in sorted((C.folder(root) / "tracks").glob("????-??-??/*.json")):
        day, name = path.parent.name, path.stem
        if name not in TRACKS:
            continue
        rec = saved(root, day, name)
        if rec is None:
            out.append(f"tracks/{day}/{name} was changed after it was saved")
        elif name == "combined":
            there = C.read(S.path_of(root, "decisions", day)) or {}
            if rec["status"] == "pick" and rec["decision"] != there.get("sha256"):
                out.append(f"tracks/{day}/combined names another decision")
        elif rec["status"] == "pick":
            teams = {t for f in rec["fixtures"] for t in (f["home_team_id"], f["away_team_id"])}
            if len({tuple(x) for x in rec["lines"]}) != 5 or len(teams) != 4 or rec["coverage"] < C.LEAST or C.utc(rec["issued"]) > S.first_kickoff(rec["fixtures"]) - C.LAST_LOCK:
                out.append(f"tracks/{day}/{name} breaks a rule of the five lines")
    return out


__all__ = ["FROM_DAY", "PRIVATE", "TRACKS", "bookmaker_rows", "choose", "football_rows", "freeze", "link", "qualifying", "run", "saved", "wrong"]
