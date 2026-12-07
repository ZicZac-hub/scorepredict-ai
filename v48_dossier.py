"""V48 match research dossier for the one daily pair.

What a professional analyst checks before backing a scoreline, built only
from information that existed before the pick locked:

* price movement: how the bookmakers' consensus moved between the first and
  the last capture (team news usually shows up here first);
* bookmaker agreement on the most likely score;
* the league's track record: how often the prices' top scores came in on
  settled games in that league;
* both teams' recent finals already stored by the site, and, when the live
  loop has collected them for the chosen pair, each team's last ten matches,
  the head-to-head record and the injury/suspension list from API-Football.

The dossier is shown for the owner's judgement and is saved with the pick,
but it carries no numerical weight: the chances come from bookmaker prices,
which already move on this information, and on 2,294 settled games no extra
fact tested so far (xG, lineups, rest, bookmaker disagreement, fresher
prices) improved them by more than noise.
"""
from collections import Counter
from datetime import timedelta
import json
from pathlib import Path
import statistics

import v47_pro_five as V

DOSSIER_DIR = "dossier"
COLLECT_WITHIN = timedelta(hours=8)     # collect once the first kickoff is this close
RECOLLECT_AFTER = timedelta(hours=6)
FINISHED = ("FT", "AET", "PEN")
RESEARCH_FILE = "value_research.json"


def _read(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _hda(probs):
    out = {"home_win": 0.0, "draw": 0.0, "away_win": 0.0, "over_2_5": 0.0}
    for (h, a), p in probs.items():
        out["home_win" if h > a else "draw" if h == a else "away_win"] += p
        if h + a > 2:
            out["over_2_5"] += p
    return out


def _top(probs):
    (h, a), p = max(probs.items(), key=lambda kv: (kv[1], -kv[0][0], -kv[0][1]))
    return f"{h}-{a}", round(p, 4)


# --------------------------------------------------------------- markets

def price_movement(root, leg, cutoff):
    """Consensus at the first capture versus at the lock."""
    quotes = V.load_quotes(root, leg["fixture_id"])
    stamps = sorted({V.utc(q["observed_at_utc"]) for q in quotes
                     if q.get("market") == "correct_score_90min" and q.get("observed_at_utc")
                     and V.utc(q["observed_at_utc"]) <= V.utc(cutoff)})
    if not stamps:
        return None
    late = V.market_distribution(quotes, cutoff=cutoff, kickoff=leg["kickoff_utc"])
    early = V.market_distribution(quotes, cutoff=stamps[0], kickoff=leg["kickoff_utc"])
    if not late:
        return None
    out = {"to_utc": late["newest_observed_utc"], "bookmakers_now": len(late["bookmakers"]),
           "now": {k: round(x, 4) for k, x in _hda(late["probs"]).items()},
           "top_score_now": _top(late["probs"])}
    if early and stamps[-1] - stamps[0] >= timedelta(hours=1):
        out.update({"from_utc": stamps[0].isoformat(), "bookmakers_first": len(early["bookmakers"]),
                    "first": {k: round(x, 4) for k, x in _hda(early["probs"]).items()},
                    "top_score_first": _top(early["probs"])})
        moves = {k: out["now"][k] - out["first"][k] for k in out["now"]}
        big = max(moves, key=lambda k: abs(moves[k]))
        out["biggest_move"] = {"market": big, "change": round(moves[big], 4)}
    return out


def bookmaker_agreement(root, leg, cutoff):
    """Spread of the bookmakers' fair chance for the consensus top score."""
    import v48_money
    books = v48_money.book_prices(V.load_quotes(root, leg["fixture_id"]), cutoff=cutoff,
                                  kickoff=leg["kickoff_utc"])
    fair = {}
    for book, prices in books.items():
        f = V.devig_power({k: 1 / p for k, p in prices.items()})
        if f:
            fair[book] = f
    if len(fair) < 2:
        return None
    top = V._score_key(leg["top_scores"][0]["score"].split("-")) if leg.get("top_scores") else None
    if top is None:
        return None
    values = {b: f.get(top, 0.0) for b, f in fair.items()}
    return {"score": f"{top[0]}-{top[1]}", "lowest": round(min(values.values()), 4),
            "highest": round(max(values.values()), 4),
            "lowest_book": min(sorted(values), key=values.get),
            "highest_book": max(sorted(values), key=values.get), "books": len(values)}


def league_track(root, leg):
    record = (_read(Path(root) / V.OUT_NAME / RESEARCH_FILE, {}) or {}).get("league_record") or {}
    return record.get(str(leg.get("league_id")))


# --------------------------------------------------------------- teams

def _finals(root):
    """Every stored 90-minute final: (kickoff, home_id, away_id, hg, ag, home, away)."""
    rows = {}
    for (_, fid), rec in V._results(root).items():
        try:
            rows[str(fid)] = (V.utc(rec["kickoff_utc"]), str(rec["home_team_id"]), str(rec["away_team_id"]),
                              int(rec["home_goals"]), int(rec["away_goals"]),
                              rec.get("home_team"), rec.get("away_team"))
        except (KeyError, *V.BAD):
            continue
    for path in sorted((Path(root) / V.OUT_NAME / "archive" / "results").glob("*.json")):
        for fid, rec in ((_read(path, {}) or {}).get("fixtures") or {}).items():
            score = rec.get("regulation_score") or {}
            if rec.get("status") not in FINISHED or not all(
                    type(score.get(s)) is int for s in ("home", "away")):
                continue
            try:
                rows.setdefault(str(fid), (V.utc(rec["kickoff_utc"]), str(rec["home_team_id"]),
                                           str(rec["away_team_id"]), score["home"], score["away"],
                                           rec.get("home_team"), rec.get("away_team")))
            except (KeyError, *V.BAD):
                continue
    return rows


def recent_finals(finals, team_id, before, n=6):
    team_id, before = str(team_id), V.utc(before)
    games = []
    for ko, hid, aid, hg, ag, hname, aname in finals.values():
        if ko >= before or team_id not in (hid, aid):
            continue
        home = team_id == hid
        gf, ga = (hg, ag) if home else (ag, hg)
        games.append({"date": ko.date().isoformat(), "venue": "H" if home else "A",
                      "opponent": aname if home else hname, "score": f"{gf}-{ga}",
                      "result": "W" if gf > ga else "D" if gf == ga else "L"})
    games.sort(key=lambda g: g["date"], reverse=True)
    return games[:n]


def form_summary(games):
    """W/D/L, goals and common scorelines for a list of a team's games."""
    if not games:
        return None
    goals = [tuple(int(x) for x in g["score"].split("-")) for g in games]
    return {"games": len(games), "form": "".join(g["result"] for g in games),
            "goals_for_per_game": round(statistics.mean(gf for gf, _ in goals), 2),
            "goals_against_per_game": round(statistics.mean(ga for _, ga in goals), 2),
            "clean_sheets": sum(ga == 0 for _, ga in goals),
            "failed_to_score": sum(gf == 0 for gf, _ in goals),
            "under_2_5": sum(gf + ga <= 2 for gf, ga in goals),
            "common_scores": [s for s, _ in Counter(g["score"] for g in games).most_common(3)]}


# --------------------------------------------------------------- API research

def _compact_fixture(item, team_id=None):
    fx, teams = item.get("fixture") or {}, item.get("teams") or {}
    status = (fx.get("status") or {}).get("short")
    full = (item.get("score") or {}).get("fulltime") or {}
    goals = item.get("goals") or {}
    hg = full.get("home") if full.get("home") is not None else goals.get("home")
    ag = full.get("away") if full.get("away") is not None else goals.get("away")
    if status not in FINISHED or not isinstance(hg, int) or not isinstance(ag, int):
        return None
    home, away = teams.get("home") or {}, teams.get("away") or {}
    row = {"fixture_id": str(fx.get("id")), "date": str(fx.get("date") or "")[:10],
           "league": (item.get("league") or {}).get("name"),
           "home": home.get("name"), "away": away.get("name"), "home_goals": hg, "away_goals": ag}
    if team_id is not None:
        is_home = str(home.get("id")) == str(team_id)
        gf, ga = (hg, ag) if is_home else (ag, hg)
        row.update(venue="H" if is_home else "A", opponent=away.get("name") if is_home else home.get("name"),
                   score=f"{gf}-{ga}", result="W" if gf > ga else "D" if gf == ga else "L")
    return row


def collect(root, now, call, pairs, attempts=None, report=None):
    """Team form, head-to-head and injuries for the day's chosen pair(s).

    ``call(endpoint, params)`` returns API-Football ``response`` data or
    None. At most four requests per leg, once per ``RECOLLECT_AFTER``.
    Stored write-once per capture under ``dossier/<fixture_id>/``.
    """
    now = V.utc(now)
    out = Path(root) / V.OUT_NAME / DOSSIER_DIR
    done = 0
    for legs in pairs:
        if min(V.utc(f["kickoff_utc"]) for f in legs) - now > COLLECT_WITHIN:
            continue
        for fc in legs:
            fid = str(fc["fixture_id"])
            key = "dossier:" + fid
            if attempts is not None and attempts.recent(key, RECOLLECT_AFTER):
                continue
            if V.utc(fc["kickoff_utc"]) <= now:
                continue
            if attempts is not None:
                attempts.mark(key)
            rec = {"fixture_id": fid, "observed_at_utc": now.isoformat(), "teams": {}}
            for side in ("home", "away"):
                team = str(fc[f"{side}_team_id"])
                data = call("/fixtures", {"team": int(team), "last": 10}) or []
                games = [g for g in (_compact_fixture(i, team) for i in data) if g]
                rec["teams"][side] = {"team_id": team, "last_games": games}
            data = call("/fixtures/headtohead",
                        {"h2h": f"{fc['home_team_id']}-{fc['away_team_id']}", "last": 5}) or []
            rec["head_to_head"] = [g for g in (_compact_fixture(i) for i in data) if g]
            data = call("/injuries", {"fixture": int(fid)}) or []
            rec["injuries"] = [{"team_id": str((i.get("team") or {}).get("id")),
                                "team": (i.get("team") or {}).get("name"),
                                "player": (i.get("player") or {}).get("name"),
                                "type": (i.get("player") or {}).get("type"),
                                "reason": (i.get("player") or {}).get("reason")}
                               for i in data if isinstance(i, dict)]
            rec["record_sha256"] = V.digest(rec)
            V._once(out / fid / (now.strftime("%Y%m%dT%H%M%SZ") + ".json"), rec)
            done += 1
    if report is not None:
        report["dossier_fixtures"] = report.get("dossier_fixtures", 0) + done
    return done


def api_research(root, fixture_id, cutoff):
    """Newest collected API research for a fixture, captured before ``cutoff``."""
    best = None
    for path in sorted((Path(root) / V.OUT_NAME / DOSSIER_DIR / str(fixture_id)).glob("*.json")):
        rec = _read(path)
        try:
            if rec and V.utc(rec["observed_at_utc"]) <= V.utc(cutoff):
                best = rec
        except (KeyError, *V.BAD):
            continue
    return best


# --------------------------------------------------------------- dossier

def build(root, legs, cutoff):
    finals = _finals(root)
    out = []
    for leg in legs:
        api = api_research(root, leg["fixture_id"], cutoff)
        teams = {}
        for side in ("home", "away"):
            api_games = ((api or {}).get("teams") or {}).get(side, {}).get("last_games") if api else None
            games = api_games or recent_finals(finals, leg[f"{side}_team_id"], leg["kickoff_utc"])
            teams[side] = {"name": leg[f"{side}_team"], "source": "API-Football last 10" if api_games
                           else "finals stored by the site", "games": games[:10],
                           "summary": form_summary(games[:10])}
        out.append({"fixture_id": leg["fixture_id"], "match": f"{leg['home_team']} v {leg['away_team']}",
                    "movement": price_movement(root, leg, cutoff),
                    "agreement": bookmaker_agreement(root, leg, cutoff),
                    "league_track_record": league_track(root, leg), "teams": teams,
                    "head_to_head": (api or {}).get("head_to_head"),
                    "injuries": (api or {}).get("injuries"),
                    "api_research_at_utc": (api or {}).get("observed_at_utc")})
    return {"legs": out, "built_at_utc": V.utc(cutoff).isoformat(), "numerical_weight": 0.0}
