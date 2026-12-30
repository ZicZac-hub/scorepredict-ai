"""Match research: one dossier per match that matters, refreshed by the agents.

Which matches: the official pair of today and tomorrow (locked, named or previewed) and the owner's
unofficial pairs of the same days, with the same share of the work, then the
matches with the most predictable scores, then big-league matches of the coming days
(``v60_ahead`` collects those). What is in it: both teams' stored seasons, home and away form,
the usual scores, meetings, measured xG, rest, absences, line-ups, how the prices moved, and what
each score source expects. Only stored files are read; every number says how many matches it is
from. A dossier never changes a chance. The forward tests found that these facts add nothing
provable to the prices, so it is there to be read and checked, not to push a pick.
"""
from __future__ import annotations

from collections import Counter
from datetime import timedelta
from html import unescape
from pathlib import Path

from zz_agent_tools import DIR, read, utc, write

FOLDER = "matches"
LIMIT, PER_RUN = 26, 8                 # dossiers kept current, and written in one pass
KEEP = timedelta(days=3)
NEAR, FAR = timedelta(minutes=14), timedelta(hours=3)        # how old a dossier may get
OUTSIDE = ("prediction", "goal_api")   # advice splits, not measured chances


# ------------------------------------------------------------------ which matches

def targets(root, now):
    """[(why, fixture)] with the official pairs first and no match twice."""
    import v47_pro_five as V
    import v47_worldwide as W
    import v56_official as O
    import v59_owner_pair as owner
    import v60_ahead as ahead
    from zz_agent_tools import BIG_FIVE_DIR
    root, now = Path(root), utc(now)
    base, out, seen = root / "v47_pro_five", [], set()
    known = {str(k): v for k, v in W.world_fixture_index(root).items()}
    known.update({str(k): v for k, v in V.latest_forecasts(root, now).items()})

    def add(why, f):
        try:
            fid = str(f["fixture_id"])
            full = f if f.get("home_team_id") is not None else known.get(fid)
            if fid in seen or not full or not now < utc(full["kickoff_utc"]):
                return
            seen.add(fid)
            out.append((why, {**full, "fixture_id": fid}))
        except (KeyError, TypeError, ValueError):
            return

    for day in owner.days_ahead(now):
        lock = read(root / DIR / BIG_FIVE_DIR / "decisions" / (day + ".json"))
        lock = lock if isinstance(lock, dict) else {}
        for leg in lock.get("legs") or []:
            add("official", leg["fixture"])
        if not lock:
            for f in owner.fixtures(root, now, day) if owner.pair(day) else ():
                add("official", f)
            for f in (O.outlook(root, now, day) or {}).get("fixtures") or []:
                add("official", f)
        # Every unofficial pair of the day comes before the next day's matches and before all general research.
        for _, found in owner.extras(day):
            for f in owner.fixtures(root, now, day, found):
                add("unofficial", f)
    preview = (read(base / "v52" / "games_preview.json") or {}).get("games") or []
    ranked = sorted((g for g in preview if g.get("core")), key=lambda g: -sum(p for _, p in g["top"][:5]))
    for g in ranked[:6]:
        add("predictable", g)
    for f in ahead.first(root, now):        # V65's favourites of the coming week: researched long before their day
        add("planned", f)
    for f in ahead.fixtures(root, now):
        add("coming", f)
    return out[:LIMIT]


# ------------------------------------------------------------------ one dossier

def _side(game, team):
    """(goals for, goals against, at home?) of ``team`` in one stored match."""
    home = str(game["home_id"]) == team
    return (game["hg"], game["ag"], True) if home else (game["ag"], game["hg"], False)


def record(games, team):
    rows = [_side(g, team) for g in games]
    n = len(rows)
    if not n:
        return {"matches": 0}
    return {"matches": n, "won": sum(f > a for f, a, _ in rows), "drawn": sum(f == a for f, a, _ in rows),
            "lost": sum(f < a for f, a, _ in rows), "scored": round(sum(f for f, _, _ in rows)/n, 2),
            "conceded": round(sum(a for _, a, _ in rows)/n, 2), "clean_sheets": sum(a == 0 for _, a, _ in rows),
            "no_goal": sum(f == 0 for f, _, _ in rows), "both_scored": sum(f > 0 and a > 0 for f, a, _ in rows),
            "over_2_5": sum(f + a > 2 for f, a, _ in rows)}


def team_view(games, team, at_home):
    mine = sorted((g for g in games if team in (str(g["home_id"]), str(g["away_id"]))),
                  key=lambda g: g["kickoff_utc"], reverse=True)
    here = [g for g in mine if (str(g["home_id"]) == team) == at_home]
    usual = Counter(f"{g['hg']}-{g['ag']}" for g in here)
    return {"all": record(mine, team), "last_10": record(mine[:10], team), "venue": record(here, team),
            "venue_last_10": record(here[:10], team),
            "usual_scores": [[s, n] for s, n in sorted(usual.items(), key=lambda x: (-x[1], x[0]))[:5]],
            "latest": [{"day": g["kickoff_utc"][:10], "score": f"{g['hg']}-{g['ag']}",
                        "home": str(g["home_id"]) == team, "fixture_id": str(g["fixture_id"])} for g in mine[:6]]}


def price_moves(root, fixture, now):
    """Win, draw, loss and the likeliest score at the first and the newest stored price list."""
    import v47_pro_five as V
    import v51_model as M
    quotes = V.load_quotes(root, fixture["fixture_id"])
    stamps = sorted({q["observed_at_utc"] for q in quotes if q.get("observed_at_utc") and utc(q["observed_at_utc"]) <= now})
    points = []
    for at in dict.fromkeys(stamps[:1] + stamps[-1:]):
        got = V.market_distribution(quotes, cutoff=utc(at), kickoff=fixture["kickoff_utc"], coherent=True)
        if not got:
            continue
        m = M.to_matrix(got["probs"])
        top = max(got["probs"], key=got["probs"].get)
        points.append({"at": at, "bookmakers": len(got["bookmakers"]), "hda": [round(x, 3) for x in M.outcome(m)],
                       "goals": round(sum(M.expected_goals(m)), 2), "top": f"{top[0]}-{top[1]}"})
    return points


def absences(root, ev, fid, now, games):
    """Listed absentees, and which of them played in the team's last match with player data."""
    import v51_sources as S
    listed = (S.latest_part(root, fid, "injuries", now) or {}).get("teams") or {}
    out = {}
    for side, team in games.items():
        past = sorted((g for g in ev["games"] if team in (str(g["home_id"]), str(g["away_id"]))),
                      key=lambda g: g["kickoff_utc"], reverse=True)
        played = set()
        for g in past[:3]:
            rows = ((S.cached(root, f"stats_{g['fixture_id']}") or {}).get("players") or {}).get(team) or []
            if rows:
                played = {str(p[0]) for p in rows if p[3]}
                break
        names = [r for r in listed.get(side) or [] if str(r.get("type") or "").lower().startswith("missing")]
        out[side] = {"out": [unescape(r["name"]) for r in names if str(r.get("id")) not in played][:12],
                     "listed_but_played": [unescape(r["name"]) for r in names if str(r.get("id")) in played][:12]}
    return out


def squad(root, team, kickoff):
    """What is stored of one team's season statistics, also when its opponent has none. For reading only:
    the score model still needs both teams, or it would move one side alone."""
    import v51_sources as S
    for season in (utc(kickoff).year, utc(kickoff).year - 1):
        players = (S.cached(root, f"players_{team}_{season}") or {}).get("players") or []
        if players:
            best = sorted((p for p in players if p["goals"] + p["assists"]), key=lambda p: (-p["goals"], -p["assists"], p["name"]))
            return {"season": season, "players": len(players), "matches": max(p["apps"] for p in players),
                    "best": [[unescape(p["name"]), p["goals"], p["assists"]] for p in best[:3]]}
    return None


def gaps(d, declared):
    """What is missing for this match and why, in plain words."""
    out = []
    if d["injury_feed"] == "feed_not_covered":
        out.append("Injury list: our data provider has none for this competition.")
    elif d["injury_feed"] in ("feed_unknown", "not_checked"):
        out.append("Injury list: not answered yet.")
    empty = [d[side] for side in ("home", "away") if not d["squads"][side]]
    facts = d.get("player_facts") or {}
    if empty and all(facts.get(side) for side in ("home", "away") if not d["squads"][side]):
        out.append("Player minutes, shots and ratings: our data provider has none for this competition. "
                   "Goals, starts and cards are counted from its match records instead.")
    elif empty:
        out.append(f"Player statistics: none stored for {' or '.join(empty)}"
                   + (", because our data provider has none for this competition." if declared.get("player_statistics") is False else "."))
    if "xg_provider" not in d["sources"]:
        out.append("Measured expected goals: " + ("our data provider has none for this competition."
                                                  if declared.get("statistics") is False else "too few matches with a measurement."))
    if not d["lineups"]:
        out.append("Line-ups: not out yet. The app asks for them from 90 minutes before kick-off.")
    return out


def dossier(root, fixture, now, why="official"):
    import numpy as np
    import v47_pro_five as V
    import v49_dc_challenger as C
    import v50_big_games as v50
    import v51_full_evidence as F
    import v51_model as M
    import v51_sources as S
    import press_news
    import zz_agent_news
    import zz_agent_players
    root, now = Path(root), utc(now)
    fid, hid, aid = (str(fixture[k]) for k in ("fixture_id", "home_team_id", "away_team_id"))
    ko, lid = utc(fixture["kickoff_utc"]), v50.league_id(fixture)
    ev = S.evidence(root, fixture, now, league_id=lid)
    games = [g for g in ev["games"] if utc(g["kickoff_utc"]) < min(now, ko)]
    moves = price_moves(root, fixture, now)
    prices = V.market_distribution(V.load_quotes(root, fid), cutoff=now, kickoff=fixture["kickoff_utc"], coherent=True)
    enough = prices and len(prices["bookmakers"]) >= 3
    strength = M.fit_strength(games, ko, half_life=180)
    rates = M.match_rates(strength, hid, aid) if strength else None
    market = M.to_matrix(C.smooth(prices["probs"])) if enough else (M.dc_matrix(*rates) if rates else None)
    sources, comps, info = {}, {}, {}
    if market is not None:
        comps, info = F.components(root, market, ev, fixture, now, 180)
        for name, grid in {**({"prices": market} if enough else {}), **comps}.items():
            if grid is None:
                continue
            sources[name] = {"hda": [round(x, 3) for x in M.outcome(grid)],
                             "goals": [round(x, 2) for x in M.expected_goals(grid)],
                             "top": "{}-{}".format(*np.unravel_index(int(np.asarray(grid).argmax()), grid.shape))}
    live = next((g for g in (read(root / "v47_pro_five" / "v52" / "games_preview.json") or {}).get("games") or []
                 if str(g.get("fixture_id")) == fid), None)
    lock = read(root / "v47_pro_five" / "v52_game_sets" / V.sydney_day(ko) / f"{fid}.json") or {}
    pred = lock.get("v52_prediction")
    scores = ([[x["score"], round(x["probability"], 4)] for x in pred["top_scores"][:7]] if pred else
              live["top"][:7] if live else None)
    meetings = M.meetings(hid, aid, ev["h2h"], games)
    met = sorted((g for g in meetings if utc(g["kickoff_utc"]) < min(now, ko)), key=lambda g: g["kickoff_utc"], reverse=True)
    rest = M.rest_features(games, hid, aid, fixture["kickoff_utc"]) if games else None
    xi = ev["lineups"]
    comp = fixture.get("competition") or fixture.get("league")
    out = {"fixture_id": fid, "why": why, "made_at": now.isoformat(), "kickoff": ko.isoformat(), "day": V.sydney_day(ko),
           "home": fixture["home_team"], "away": fixture["away_team"],
           "competition": (comp.get("name") if isinstance(comp, dict) else comp),
           "home_view": team_view(games, hid, True), "away_view": team_view(games, aid, False),
           "meetings": {"matches": len(met), "home_side": record(met, hid),
                        "latest": [{"day": g["kickoff_utc"][:10], "score": f"{g['hg']}-{g['ag']}",
                                    "at_this_ground": str(g["home_id"]) == hid} for g in met[:6]]},
           "rest": rest and {k: rest[k] for k in ("home_rest_days", "away_rest_days", "home_games_14d", "away_games_14d")},
           "absences": absences(root, ev, fid, now, {"home": hid, "away": aid}),
           "injury_feed": ev["injuries"].get("status"), "lineups": bool(xi["found"]),
           "formations": (ev.get("formations") or {}).get("confirmed"), "prices": moves, "sources": sources,
           "scores": scores, "scores_locked": bool(pred), "changes_the_chances": False}
    out["player_facts"] = {"home": zz_agent_players.team_facts(root, hid, ko), "away": zz_agent_players.team_facts(root, aid, ko)}
    out["squads"] = {"home": squad(root, hid, ko), "away": squad(root, aid, ko)}
    import v62_prices
    import v63_evidence
    import v65_evidence
    import v65_shots
    if now < ko:
        inputs = v63_evidence.states({"evidence": ev, "info": info}, now, coverage=S.league_coverage(root, lid, now))
        core = all(comps.get(k) is not None for k in ("history", "venue"))
        model = {"evidence": {"core_evidence": core, "lineups_confirmed": bool(xi["found"])}, "input_states": inputs}
        out["checklist"] = v65_evidence.profile(model, now, prices=bool(v62_prices.consensus(v62_prices.for_fixture(root, fixture, now))))
    out["shot_quality"] = {side: v65_shots.history(root, games, team, min(now, ko))
                           for side, team in (("home", hid), ("away", aid))}
    out["news"] = press_news.of(fid, now, fixture)
    out["ai_news"] = zz_agent_news.of(root, fid, fixture, now)
    out["missing"] = gaps(out, S.league_coverage(root, lid, now) or {})
    out["notes"] = notes(out)
    return out


SOURCE_WORDS = {"history": "team strength over the seasons", "venue": "home and away form", "form": "the last ten matches",
                "elo": "the Elo rating", "h2h": "past meetings", "xg_provider": "measured expected goals",
                "common": "shared opponents", "similar": "matches against similar teams"}


def notes(d):
    """What stands out, in plain words, each from the numbers above. No forecast of its own."""
    out = []
    pct = lambda x: f"{100*x:.0f}%"  # noqa: E731
    prices = d["sources"].get("prices")
    models = {k: v for k, v in d["sources"].items() if k in SOURCE_WORDS}
    if prices and models:
        side = 0 if prices["hda"][0] >= prices["hda"][2] else 2
        team = d["home"] if side == 0 else d["away"]
        lower = [SOURCE_WORDS[k] for k, v in models.items() if v["hda"][side] < prices["hda"][side] - .08]
        higher = [SOURCE_WORDS[k] for k, v in models.items() if v["hda"][side] > prices["hda"][side] + .08]
        for names, word in ((lower, "lower"), (higher, "higher")):
            if names:
                who = ", ".join(names) if len(names) < 4 else f"{len(names)} of our {len(models)} team sources"
                out.append(f"Bookmakers give {team} {pct(prices['hda'][side])} to win. Clearly {word}: {who}.")
    if len(d["prices"]) == 2:
        a, b = d["prices"]
        move = b["hda"][0] - a["hda"][0]
        if abs(move) >= .02:
            out.append(f"Prices moved towards {d['home'] if move > 0 else 'a draw or ' + d['away']}: "
                       f"home win {pct(a['hda'][0])} to {pct(b['hda'][0])}.")
    for side, name in (("home", d["home"]), ("away", d["away"])):
        view, gone = d[side + "_view"], d["absences"][side]
        ten = view["last_10"]
        if ten["matches"] == 10 and (ten["won"] <= 2 or ten["won"] >= 7):
            out.append(f"{name} won {ten['won']}, drew {ten['drawn']} and lost {ten['lost']} of their last ten.")
        if gone["listed_but_played"]:
            out.append(f"{name}: the injury list names {len(gone['listed_but_played'])} who played in their latest match "
                       f"({', '.join(gone['listed_but_played'][:4])}). Wait for the line-up.")
    if d["injury_feed"] == "feed_not_covered":
        out.append("The data provider has no injury list for this competition.")
    met = d["meetings"]
    if met["matches"] >= 4:
        r = met["home_side"]
        out.append(f"{met['matches']} stored meetings: {d['home']} won {r['won']}, drew {r['drawn']}, lost {r['lost']}.")
    if d["scores"]:
        top = d["scores"][:5]
        out.append(f"The five likeliest scores together hold {pct(sum(p for _, p in top))}. "
                   f"About {round(10*(1-sum(p for _, p in top)))} times in ten the real score is another one.")
    return out


def brief(d):
    """The part the website shows."""
    keep = ("matches", "won", "drawn", "lost", "scored", "conceded")
    small = lambda r: {k: r.get(k) for k in keep}  # noqa: E731
    return {**{k: d[k] for k in ("fixture_id", "why", "made_at", "kickoff", "day", "home", "away", "competition", "notes",
                                 "lineups", "rest", "scores", "absences")},
            "home_view": {"all": small(d["home_view"]["all"]), "venue_last_10": small(d["home_view"]["venue_last_10"]),
                          "usual": d["home_view"]["usual_scores"][:3]},
            "away_view": {"all": small(d["away_view"]["all"]), "venue_last_10": small(d["away_view"]["venue_last_10"]),
                          "usual": d["away_view"]["usual_scores"][:3]},
            **{k: d.get(k) for k in ("squads", "player_facts", "news", "ai_news", "missing", "checklist")},
            "shot_quality": {side: {**{k: v for k, v in r.items() if k not in ("observations", "conflicts")},
                                    "disputed": len(r["conflicts"])} for side, r in (d.get("shot_quality") or {}).items()},
            "sources": [[SOURCE_WORDS.get(k, "bookmakers"), v["hda"], v["goals"]] for k, v in d["sources"].items()
                        if k == "prices" or k in SOURCE_WORDS]}


def shown(root, now, limit=12):
    """Dossiers of matches that have not finished, for the website: official first, then by kickoff."""
    rows = []
    for path in folder(root).glob("*.json"):
        d = read(path) or {}
        try:
            if utc(d["kickoff"]) + timedelta(hours=3) > utc(now):
                rows.append(brief(d))
        except (KeyError, TypeError, ValueError):
            continue
    return sorted(rows, key=lambda d: (d["why"] != "official", d["kickoff"], d["fixture_id"]))[:limit]


# ------------------------------------------------------------------ the agents' tasks

def folder(root):
    return Path(root) / DIR / FOLDER


def displaced_previews(root, now, wanted):
    """Rebuild an earlier preview as general research after both named fixtures are confirmed.

    Only rolling dossiers are refreshed. Never change a pick or give an old report a new timestamp.
    An incomplete selection or a missing fixture is not evidence that the match was replaced.
    """
    import v59_owner_pair as owner
    import v62_official as official
    current = {str(f["fixture_id"]) for why, f in wanted if why in ("official", "unofficial")}
    days = Counter(owner.sydney_day(f["kickoff_utc"]) for why, f in wanted
                   if why == "official" and owner.matches(f))
    if not any(n == 2 for n in days.values()):
        return []
    rows, replaced = None, []
    for path in sorted(folder(root).glob("*.json")):
        d = read(path)
        if not isinstance(d, dict) or d.get("why") != "official" or path.stem in current:
            continue
        try:
            if (d["fixture_id"] != path.stem or days[d["day"]] != 2 or utc(d["kickoff"]) <= now
                    or utc(d["made_at"]) > now):
                continue
            if rows is None:
                rows = official.newest_rows(root)
            f, received = rows[path.stem]
            if (received > now or utc(f["kickoff_utc"]) != utc(d["kickoff"])
                    or owner.sydney_day(f["kickoff_utc"]) != d["day"]
                    or f["home_team"] != d["home"] or f["away_team"] != d["away"]
                    or owner.wanted(f)
                    or official.fixture_problem(root, f, now, rows)):
                continue
            replaced.append(("coming", {**f, "fixture_id": path.stem}))
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return replaced


def research(ctx):
    """zz-scores: refresh the dossiers that are due, the official pair first."""
    todo, done, failed = [], [], 0
    wanted = targets(ctx.root, ctx.now)
    # Use only spare writes from this run. Today's official and unofficial pairs always go first.
    displaced = displaced_previews(ctx.root, ctx.now, wanted)
    replaced = {f["fixture_id"] for _, f in displaced}
    selected = {str(f["fixture_id"]) for _, f in wanted}
    extra = [(why, f) for why, f in displaced if f["fixture_id"] not in selected]
    changed = False
    for why, f in wanted:
        path = folder(ctx.root) / (f["fixture_id"] + ".json")
        old = read(path) or {}
        limit = NEAR if why in ("official", "unofficial") else FAR
        if not old or old.get("why") != why or ctx.now - utc(old["made_at"]) >= limit:
            todo.append((why, f, path))
    todo.extend((why, f, folder(ctx.root) / (f["fixture_id"] + ".json")) for why, f in extra)
    for why, f, path in todo[:PER_RUN]:
        try:
            write(path, dossier(ctx.root, f, ctx.now, why))
            changed |= f["fixture_id"] in replaced
            done.append(f"{f['home_team']} v {f['away_team']}")
        except (KeyError, TypeError, ValueError, IndexError, ZeroDivisionError) as exc:
            failed += 1
            ctx.issue("dossier", f["fixture_id"], f"No match research for {f['home_team']} v {f['away_team']} "
                      f"({type(exc).__name__})", "zz-scores")
    for path in folder(ctx.root).glob("*.json"):
        if ctx.now - utc((read(path) or {}).get("kickoff") or ctx.now.isoformat()) > KEEP:
            path.unlink()
    counts = Counter(why for why, _ in wanted)
    ctx.ask("zz-audit", "matches_check", f"match research {ctx.now:%Y-%m-%d %H}" + (" pair changed" if changed else ""))
    return {"summary": f"{len(wanted)} matches followed ({counts['official']} official, {counts['unofficial']} unofficial, {counts['predictable']} most "
                       f"predictable, {counts['planned']} of V65's favourites for the week, {counts['coming']} other matches of the coming days); {len(done)} updated",
            "metrics": {"followed": len(wanted), "by_reason": dict(counts), "updated": done, "waiting": max(0, len(todo)-PER_RUN),
                        "failed": failed, "live_change": False}}


def check(ctx):
    """zz-audit: the dossiers' latest scores against the raw result files, and their age and arithmetic."""
    from zz_agent_tasks import raw_finals
    finals, _ = raw_finals(ctx.root, ctx.now)
    compared = wrong = 0
    files = sorted(folder(ctx.root).glob("*.json"))
    for path in files:
        d = read(path) or {}
        try:
            name = f"{d['home']} v {d['away']}"
            for side in ("home_view", "away_view"):
                view = d[side]
                for part in ("all", "last_10", "venue", "venue_last_10"):
                    r = view[part]
                    if r["matches"] and r["won"] + r["drawn"] + r["lost"] != r["matches"]:
                        raise ValueError("record does not add up")
                for g in view["latest"]:
                    if g["fixture_id"] in finals:
                        compared += 1
                        h, a, *_ = finals[g["fixture_id"]]
                        if f"{h}-{a}" != g["score"]:
                            wrong += 1
                            ctx.issue("dossier_score", g["fixture_id"], f"{name}: the research says {g['score']} on "
                                      f"{g['day']}, the verified final is {h}-{a}", "zz-data")
            if d["why"] == "official" and utc(d["kickoff"]) > ctx.now and ctx.now - utc(d["made_at"]) > timedelta(minutes=60):
                ctx.issue("dossier_old", d["fixture_id"], f"The research on {name} is over an hour old", "zz-scores")
        except (KeyError, TypeError, ValueError):
            wrong += 1
            ctx.issue("dossier_broken", path.stem, f"Match research {path.stem} failed its check", "zz-scores", "fail")
    return {"summary": f"{len(files)} match reports checked, {compared} recent scores compared with verified finals, {wrong} wrong",
            "metrics": {"reports": len(files), "compared": compared, "wrong": wrong, "live_change": False}}
