"""The website's official exact-five double from 22 Dec 2026: V57 big-league decisions.

Owner's decisions (Sydney): 21 Dec 2026, make the five-line engine primary from Tue 22 Dec 2026
with no fallback (V56); 21 Dec 2026 20:16, "start predicting big league": the engine is V57,
the same five-line rules on Champions League, Europa League, Conference League and top-five
league matches only (``v57_big_five``). From ``website_routing.V56_FROM_DAY`` the website's
daily exact five is V57's decision for that Sydney day. A day V57 skips has no official pick.
The series key stays ``website_routing.V56_BIG`` (an internal name); the label says V57.

Read-only. Only the zz-pairs worker writes decisions (``v57_big_five.select``). This module
reads those decisions, checks each one with the engine's own validator
(``v57_big_five.validate``), grades it with the V51 settlement rules (``v51_settle``) and
shapes it for the website and the archive. It issues five lines only, so these days have no
exact ten. V56's every-league study records (``zz_agents/exact_five``) are kept, not shown.
"""
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import website_routing

LABEL = "V57 big-league five"
ENGINE = "V57"
POOL = "big"
# Day states without lines (matchday_site.STATE_NOTES has the wording).
WAITING, SKIPPED, INVALID, NOT_RECORDED = ("v56_waiting", "v56_no_pair", "v56_invalid", "v56_not_recorded")


def _modules():
    import v47_pro_five as V
    import v51_settle as settle
    import v52_score_shape as shape
    import v57_big_five as study
    return V, settle, shape, study


def owner_day(day):
    """The pool name on a day whose two matches the owner named (``v59_owner_pair``), else None."""
    import v59_owner_pair
    return v59_owner_pair.POOL if v59_owner_pair.pair(day) else None


def named_by(day, rec=None):
    """"owner", "V65" or None: who chose the day's two matches ahead of time. A saved decision says so itself."""
    if rec is not None:
        return rec["owner_pair"].get("by", "owner") if isinstance(rec.get("owner_pair"), dict) else None
    import v59_owner_pair
    return v59_owner_pair.by(day)


def decisions(root):
    """{day: record} of every V57 decision file the website routes to V56 (not yet validated)."""
    _, _, _, study = _modules()
    out = {}
    for path in sorted((study.folder(root) / "decisions").glob("*.json")):
        if website_routing.shows(website_routing.V56_BIG, path.stem):
            out[path.stem] = study.read(path)
    return out


def _fixture(root, day, leg):
    """The decision's frozen fixture plus its competition (display only) from the source game record."""
    f = dict(leg["fixture"])
    game = _source_game(root, day, leg)
    for key in ("competition", "league_id"):
        value = (game.get("fixture") or {}).get(key)
        if value is not None:
            f.setdefault(key, value)
    return f


def _lines(rec):
    """The five lines with each leg's probability and the joint probability, from the frozen grids."""
    _, _, shape, _ = _modules()
    qa, qb = (shape.grid(leg["grid"]) for leg in rec["legs"])
    out = []
    for first, second in rec["lines"]:
        h1, a1 = map(int, first.split("-"))
        h2, a2 = map(int, second.split("-"))
        p1, p2 = float(qa[h1, a1]), float(qb[h2, a2])
        out.append({"score1": first, "score2": second, "first_probability": p1,
                    "second_probability": p2, "joint_probability": p1 * p2})
    return out


def _prices(leg, cutoff, V):
    """Bookmakers behind one leg and both ages of their price lists at the decision (minutes).

    ``newest``/``oldest``: since the app received them. ``updated_*``: since the bookmaker itself last
    changed them. A download 12 minutes old can hold prices from almost five hours before."""
    def ages(key):
        out = []
        for book in leg.get("books") or []:
            try:
                out.append(round((V.utc(cutoff) - V.utc(book[key])).total_seconds() / 60, 1))
            except (KeyError, TypeError, ValueError):
                continue
        return (min(out), max(out)) if out else (None, None)
    received, updated = ages("receipt_utc"), ages("provider_update_utc")
    return {"books": len(leg.get("books") or []) or None, "newest": received[0], "oldest": received[1],
            "updated_newest": updated[0], "updated_oldest": updated[1]}


def _source_game(root, day, leg):
    """The match forecast behind one leg: inside a midnight lock, else the frozen match record."""
    V, _, _, study = _modules()
    return leg.get("game") or study.read(
        Path(root) / V.OUT_NAME / "v52_game_sets" / day / (str(leg["fixture"]["fixture_id"]) + ".json")) or {}


def _known(root, day, legs, own):
    """What was really known about each match, and where its goal adjustment was made. Display only."""
    import v63_evidence
    out = []
    for leg, game in zip(legs, own):
        try:
            game = game or _source_game(root, day, leg)
            out.append({"inputs": v63_evidence.of_record(leg, game), "goals": v63_evidence.goal_stage(leg, game)})
        except (KeyError, TypeError, ValueError, AttributeError):
            out.append(None)
    return out


def _risk(rec):
    """What the five lines need together (``v63_double.concentration``), from the lock's own grids."""
    import v63_double
    try:
        return v63_double.concentration(rec["legs"], rec["lines"])
    except (KeyError, TypeError, ValueError, IndexError):
        return None


def rows(root, now, finals=None):
    """One row per Sydney day that has a V56 decision file and is routed to V56.

    ``status``: locked (frozen, not started), pending, verified, void, ``SKIPPED`` (V56
    recorded that no pair qualified) or ``INVALID`` (the record failed the study's checks).
    """
    V, settle, _, study = _modules()
    root = Path(root)
    finals = V._results(root) if finals is None else finals
    registration = study.read(study.folder(root) / "registration.json") or {}
    out = []
    for day, rec in decisions(root).items():
        try:
            if not study.validate(root, rec, day, registration, now):
                raise ValueError("invalid")
            if rec["status"] == "skipped":
                out.append({"day": day, "status": SKIPPED, "record": rec, "closed": rec["closed"]})
                continue
            # A midnight lock carries its own match records; the hour-before records come later.
            own = rec.get("games") or [None, None]
            fixtures = [_fixture(root, day, {**leg, "game": game}) for leg, game in zip(rec["legs"], own)]
            states = [settle.leg_state(root, f, rec["issued"], finals, now) for f in fixtures]
            status = settle.pair_state(states)
            scores = [s["score"] for s in states] if status == "verified" else None
            hit = (scores in rec["lines"]) if scores else None
            if status == "pending" and min(V.utc(f["kickoff_utc"]) for f in fixtures) > now:
                status = "locked"
            elif status == "pending":
                # Show each verified leg in its original slot while the pair remains ungraded.
                scores = [s["score"] for s in states]
            out.append({"day": day, "status": status, "record": rec, "fixtures": fixtures,
                        "lines": _lines(rec), "coverage": rec["coverage"], "issued": rec["issued"],
                        "cutoff": rec["cutoff"], "leg_states": states, "actual_scores": scores, "hit": hit,
                        "winning_line": rec["lines"].index(scores) + 1 if hit else None,
                        "lineups": [bool(leg["lineup"]) for leg in rec["legs"]],
                        "injury_feeds": [bool(leg["injury_feed"]) for leg in rec["legs"]],
                        "known": _known(root, day, rec["legs"], own), "risk": _risk(rec),
                        "prices": [_prices(leg, rec["cutoff"], V) for leg in rec["legs"]]})
        except (ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError):
            out.append({"day": day, "status": INVALID, "record": rec})
    return out


def end_of_day_utc(day):
    """Midnight at the end of a Sydney day, in UTC (orders days without a pick on the page)."""
    end = datetime.combine(date.fromisoformat(day) + timedelta(days=1), time(), ZoneInfo("Australia/Sydney"))
    return end.astimezone(timezone.utc)


PREVIEW_FILE = Path("v47_pro_five") / "v52" / "games_preview.json"


def outlook(root, now, day, *, saved=True):
    """A preview of the pair V57 is most likely to lock on ``day`` (owner, 21 Dec 2026: "predict
    the exact double 5 for tomorrow"). Never a pick: V57 decides 20-45 minutes before kickoff.

    Big-league games only (owner, 21 Dec 2026). V57 locks the first pair that qualifies, so this is the best pair of the earliest kickoff
    window that can still be decided (first kickoff more than 20 minutes away): two games with
    core evidence, four different teams, kickoffs within 20 minutes, and five lines worth at
    least the 5% threshold. The numbers are the live per-game preview (five best scores of
    each game). V57 later adds line-up, injury and price checks. None when nothing qualifies.
    """
    V, _, _, study = _modules()
    preview = study.read(Path(root) / PREVIEW_FILE) or {}
    games = []
    for g in preview.get("games") or []:
        try:   # a malformed game is skipped, never allowed to drop the whole preview
            ko = V.utc(g["kickoff_utc"])
            top = [(str(score), float(p)) for score, p in g["top"][:5]]
            if not (g.get("day") == day and g.get("core") is True and ko - timedelta(minutes=20) > now
                    and (study.owner.matches(g, day) if study.owner.pair(day) else (website_routing.v58(day) and now >= V.utc(website_routing.V58_START_UTC)) or study.is_big(g))
                    and len(top) == 5 and all(0 < p <= 1 for _, p in top)
                    and all(isinstance(g[k], str) and g[k] for k in ("home_team", "away_team"))
                    and str(g["fixture_id"]).isdecimal()):
                continue
            games.append((ko, {**g, "fixture_id": str(g["fixture_id"]), "top": top}))
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    games.sort(key=lambda x: (x[0], str(x[1]["fixture_id"])))
    windows, pairs = {}, 0
    for (ka, a), (kb, b) in ((x, y) for i, x in enumerate(games) for y in games[i + 1:]):
        teams = {a["home_team"], a["away_team"], b["home_team"], b["away_team"]}
        if len(teams) < 4 or (kb - ka > timedelta(minutes=20) and not study.owner.early(day)) or a["fixture_id"] == b["fixture_id"]:
            continue
        joint = sorted(((pa * pb, sa, sb, pa, pb) for sa, pa in a["top"][:5] for sb, pb in b["top"][:5]),
                       key=lambda t: (-t[0], t[1], t[2]))[:5]
        mass = sum(t[0] for t in joint)
        if mass < study.floor(day):
            continue
        pairs += 1
        best = windows.get(ka)
        if best is None or mass > best["coverage"]:
            windows[ka] = {"coverage": mass, "fixtures": [a, b], "lines": [
                {"score1": sa, "score2": sb, "first_probability": pa, "second_probability": pb,
                 "joint_probability": p} for p, sa, sb, pa, pb in joint]}
    import v63_double as hybrid
    import v65_early
    named = v65_early.preview(root, day)  # a pair V65 named a day ahead is shown from that moment on, with V65's own lines
    if named and V.utc(named["decides_by"]) > now:
        ko = min(V.utc(f["kickoff_utc"]) for f in named["fixtures"])
        windows, pairs = {ko: {k: named[k] for k in ("fixtures", "lines", "coverage", "prediction_engine", "blend")}}, named["pairs"]
        preview = {"updated_at_utc": named["as_of"]}
    if not windows:
        return None
    first = min(windows)
    windows[first]["risk"] = hybrid.pattern(windows[first]["fixtures"], windows[first]["lines"])
    if saved:
        view = study.read(study.folder(root) / "v63_preview.json") or {}
        try:
            if not named:
                windows[first]["blend"] = "waiting" if hybrid.active(study.folder(root), day, now) else None
            if (view.get("day") == day and view.get("fixtures")
                    and hybrid.slate.intact(view) and hybrid.active(study.folder(root), day, V.utc(view["as_of"]))
                    and V.utc(view["as_of"]) <= now
                    and all(a[k] == b[k] for a, b in zip(view["fixtures"], windows[first]["fixtures"])
                            for k in ("fixture_id", "home_team", "away_team", "kickoff_utc"))):
                # Shown with its own check time, also when the lines themselves have expired.
                windows[first].update(readiness=view.get("readiness") or [], readiness_at=view["as_of"])
                if view.get("prediction_engine") == "V63" and now <= V.utc(view["expires"]):
                    windows[first].update(lines=view["lines"], coverage=view["coverage"], prediction_engine="V63", blend="shown",
                                          risk=view.get("risk") or hybrid.pattern(view["fixtures"], view["lines"]))
                    preview = {"updated_at_utc": view["as_of"]}
            import v65_site
            newest = v65_site.preview(root, now, day)
            if newest and all(a[k] == b[k] for a, b in zip(newest["fixtures"], windows[first]["fixtures"]) for k in ("fixture_id", "home_team", "away_team", "kickoff_utc")):
                # The engine that will decide this day, as long as its own preview is valid.
                windows[first].update(lines=newest["lines"], coverage=newest["coverage"], prediction_engine="V65", blend="shown",
                                      risk=newest["risk"], combined=v65_site.of_preview(newest))
                preview = {"updated_at_utc": newest["as_of"]}
        except study.BAD:
            pass
    if study.owner.early(day):
        return {**windows[first], "day": day, "pairs": pairs, "as_of": preview.get("updated_at_utc"),
                "decides_from": study.owner.lock_opens(day, first).isoformat(),
                "decides_by": (first - study.owner.LAST_LOCK).isoformat()}
    return {**windows[first], "day": day, "decides_from": (first - timedelta(minutes=25 if website_routing.v58(day) and now >= V.utc(website_routing.V58_START_UTC) else 45)).isoformat(),
            "decides_by": (first - timedelta(minutes=20)).isoformat(), "pairs": pairs,
            "as_of": preview.get("updated_at_utc")}


def _price_line(r):
    """One named match's prices for the page: counts, both ages, expiry and the next request."""
    refused = {}
    for b in r["prices"]["books"]:
        if b["state"] not in ("READY", "AGEING"):
            refused[b["state"]] = refused.get(b["state"], 0) + 1
    return {"match": r["match"], "state": r["price_state"], "stored": r["stored"], "accepted": r["usable"], "refused": refused,
            "provider_minutes": r["price_minutes"], "receipt_minutes": r.get("receipt_minutes"), "good_until": r["good_until"],
            "last_attempt": r["last_attempt"], "last_outcome": r["last_outcome"],
            "next_retry": r["next_retry"], "no_retry": r["no_retry"]}


def _waits_for_claude(root, now, day, opens, closes):
    """[why] while the lock waits for Claude's check of the two matches (``claude_first``), else []."""
    import claude_first
    _, _, _, study = _modules()
    fixtures = [f for _, f, _ in study.owner.resolve(root, now, day) if f]
    if len(fixtures) != 2 or not claude_first.on(root, day):
        return []
    got = claude_first.look(root, day, fixtures, now, claude_first.until(opens, (closes, claude_first.LEAVE)))
    return [claude_first.why(got)] if got["state"] == "waiting" else []


def owner_status(root, now, day):
    """What the website says about a pair the owner named that has no decision yet, or None.

    ``state``: saved (waiting for midnight), trying (midnight has passed, a check is not met yet) or
    closed (the deadline passed). A named day of the old rule is only ever saved or closed."""
    _, _, _, study = _modules()
    owner = study.owner
    if not owner.pair(day):
        return None
    now, first = owner._utc(now), owner.first_kickoff(root, day)
    closes = first - owner.LAST_LOCK if first else None
    names = [f"{g['home_team']} v {g['away_team']}" for g in owner.pair(day)["games"]]
    out = {"teams": names, "closes": closes.isoformat() if closes else None, "opens": None, "problems": []}
    if closes and now > closes:
        return {**out, "state": "closed", "retry": False}
    if not owner.early(day):
        return {**out, "state": "saved"}
    opens = owner.lock_opens(day, first)
    rows = owner.readiness(root, now, day)
    ready = all(r["state"] in ("ready", "ageing") for r in rows)
    waits = _waits_for_claude(root, now, day, opens, closes) if ready and now >= opens else []
    return {**out, "opens": opens.isoformat(), "state": "saved" if now < opens else "trying", "retry": True,
            "problems": [r["text"] for r in rows if r["state"] != "ready"] + waits,
            # Shown apart from the lock deadline: when the first of the two matches runs out of prices.
            "prices_good_until": min(r["good_until"] for r in rows) if ready else None,
            "prices": [_price_line(r) for r in rows if r.get("prices")]}


def open_days(now):
    """Sydney days routed to V56 that can still get a decision: today, tomorrow and, once V65 has named its
    pair, the day after."""
    V, _, _, _ = _modules()
    today = date.fromisoformat(V.sydney_day(now))
    days = [today.isoformat(), (today + timedelta(days=1)).isoformat()]
    later = (today + timedelta(days=2)).isoformat()
    if named_by(later) == "V65":
        days.append(later)
    return [d for d in days if website_routing.shows(website_routing.V56_BIG, d)]


def closed_days(root, now):
    """Sydney days routed to V56 that have ended: from V56_FROM_DAY (or the study's first day,
    if later) up to yesterday. None before the study is registered."""
    V, _, _, study = _modules()
    started = (study.read(study.folder(root) / "registration.json") or {}).get("started")
    if not started:
        return []
    first = V.sydney_day(started)
    if website_routing.V56_FROM_DAY > first:
        first = website_routing.V56_FROM_DAY
    today = date.fromisoformat(V.sydney_day(now))
    d = date.fromisoformat(first)
    out = []
    while d < today:
        if website_routing.shows(website_routing.V56_BIG, d.isoformat()):
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out
