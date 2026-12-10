"""V50 big games: a Champions League board, a big-game double and a strong-team double.

Owner's request (9 Dec 2026): pick strong teams too, research big games such as
the Champions League and start predicting them.

What it does (all tracked, never official)
==========================================

1. **Champions League board.** Every Champions League, Europa League and
   Conference League game of the Sydney day: its five most likely exact scores
   with their chances, and the home / draw / away chances. Locked once a day
   with the other picks, graded on the 90-minute score (top 1 / top 3 / top 5).
2. **Big-game Seven.** Of the day's big games (the three UEFA club
   competitions plus the Premier League, La Liga, Serie A, Bundesliga and
   Ligue 1), the one whose seven most likely scores have the highest chance:
   seven single bets, like the V49 Seven.
3. **Big-game double.** V49's rules, but both legs must be big games.
4. **Strong-team double.** V49's rules, but both legs must have a strong
   favourite (one side wins at least 60% of the time on V49 probabilities).
5. **Champions League Pro Five.** Champions League games only, V49's leg
   rules, five and ten exact-score doubles. When a dated research file
   (``data/v47_pro_five/v50_cl_analyst/<day>.json``) exists, each team's
   expected goals is nudged by a small factor (0.85-1.15) for researched
   team news (injuries, suspensions, form), and the bookmaker-led
   probabilities are tilted to match. The factors, notes and sources are
   copied into the locked record. Without a file the factors are 1 (pure
   market). The factors are judgement, not a tested model.

   **V49 approval.** Before the Pro Five locks, V49 checks it on its own
   (market-only) probabilities: the pair must be one of V49's three best
   Champions League pairs, all five lines must be in V49's own top ten for
   that pair, and V49 must rate the five at least 90% as likely as its own
   best five. If any check fails, V49's own pick is locked instead. The
   record says which happened (``v49_approval``). It also carries the
   API-Football research dossier (team form, head-to-head, injuries) when the
   live job collected it (``dossier``, information only, weight 0).

Every part uses V49's probabilities (bookmaker-led scores smoothed with a
fitted goal model) and V49's leg rules (at least four bookmakers, no match
whose most likely score is a clear favourite's 2-0). Locked write-once and
hashed at 12am Sydney (or 20 minutes before the first game, if earlier), at
the same moment as the official pair.

Measured before building it (2,417 settled league games with prices,
20 Sydney days, 19 Nov - 8 Dec 2026; ``python v50_research.py``)
------------------------------------------------------------------------

| One double a day | Five: days won | Ten: days won | Prices said (Five) |
| --- | --- | --- | --- |
| V49 (all league games) | 5 of 20 | 8 of 20 | 2.2 days |
| Strong-team double | 1 of 20 | 3 of 20 | 1.7 days |
| Big-game double | 1 of 15 | 3 of 15 | 1.1 days |

Big-game Seven: won 10 of 18 days (prices said 11.6).

Champions League games are the hardest exact scores in the data: bookmakers
expect about 3.6 goals a game this season, so the chances spread over more
scores (the most likely score averages 10% against 12% in other leagues).
Strong favourites are not easier either: their most likely score came in
10.1% of the time against 11.7% predicted. These picks are shown because the
owner asked for them; they are not expected to beat V49.
"""
from collections import defaultdict
from datetime import datetime, timezone
from itertools import combinations
import json
import re
from pathlib import Path

import v48_daily_pair as v48
import v49_dc_challenger as v49
import v49_single_seven as v49_seven

VERSION = "v50-big-games-v1"
REGISTERED_FROM_DAY = "2026-12-10"   # first Sydney day whose games were all unplayed when this was written
BOARD_DIR = "v50_board_sets"
BIG_DIR = "v50_big_sets"
STRONG_DIR = "v50_strong_sets"
CL_PRO_DIR = "v50_cl_pro_sets"
ANALYST_DIR = "v50_cl_analyst"
FACTOR_BAND = (0.85, 1.15)           # researched goal-rate nudges stay small
BIG_OFFICIAL_FROM_DAY = "2026-12-11"  # owner, 10 Dec: the official pick comes from researched big games
APPROVAL_TOP_PAIRS = 3               # V49 approval: the pair is one of V49's three best
APPROVAL_LINE_SHARE = 0.9            # ... and V49 rates the five lines >= 90% of its own best five
STRONG_MIN = 0.60                    # favourite's win chance for a "strong team" leg
BOARD_SCORES = 5
SEVEN = 7
BOARD_MIN_BOOKS = 3
UEFA = {2: "Champions League", 3: "Europa League", 848: "Conference League"}
TOP5 = {39: "Premier League", 140: "La Liga", 135: "Serie A", 78: "Bundesliga", 61: "Ligue 1"}
BIG = {**UEFA, **TOP5}
_CODES = {"CL": 2, "EL": 3, "PL": 39, "PD": 140, "SA": 135, "BL1": 78, "FL1": 61}
_NAMES = ((re.compile(r"\buefa champions league\b", re.I), 2),
          (re.compile(r"\buefa europa league\b", re.I), 3),
          (re.compile(r"\buefa (europa )?conference league\b", re.I), 848))
BETS = v48.BETS
DOUBLES = {
    "big": {"dir": BIG_DIR, "mode": "v50_big_game_double",
            "rule": "V49 rules; both legs from the Champions League, Europa League, Conference League "
                    "or the top five European leagues"},
    "strong": {"dir": STRONG_DIR, "mode": "v50_strong_team_double",
               "rule": f"V49 rules; both legs have a favourite with at least {STRONG_MIN:.0%} win chance"},
    "cl_pro": {"dir": CL_PRO_DIR, "mode": "v50_champions_league_pro_five",
               "rule": "Champions League games only; V49 leg rules; bookmaker-led probabilities nudged by "
                       "researched team news (goal-rate factors 0.85-1.15) when a research file exists"},
}


def _v():
    import v47_pro_five
    return v47_pro_five


# ------------------------------------------------------------------ match facts

def league_id(forecast):
    """API-Football league id of a forecast (from its id, its code, or a UEFA name)."""
    comp = forecast.get("competition")
    lid = forecast.get("league_id")
    if lid is None and isinstance(comp, dict):
        lid = comp.get("id")
    try:
        return int(lid)
    except (TypeError, ValueError):
        pass
    codes = [comp.get("code"), comp.get("name")] if isinstance(comp, dict) else [comp]
    for code in codes:
        code = str(code or "").strip()
        if code in _CODES:
            return _CODES[code]
        if re.fullmatch(r"API-\d+", code):
            return int(code[4:])
    comp = " ".join(str(c or "") for c in codes)
    for pattern, ident in _NAMES:
        if pattern.search(str(comp or "")):
            return ident
    return None


_SMOOTH = {}


def smoothed(row):
    """V49 probabilities of a row, computed once per run."""
    raw = row.get("v48_probs") or row["probs"]
    key = (str(row["forecast"]["fixture_id"]), tuple(sorted(raw.items())))
    if key not in _SMOOTH:
        if len(_SMOOTH) > 5000:
            _SMOOTH.clear()
        _SMOOTH[key] = v49.smooth(raw)
    return _SMOOTH[key]


def win_chances(probs):
    home = sum(p for (h, a), p in probs.items() if h > a)
    away = sum(p for (h, a), p in probs.items() if h < a)
    return home, max(0.0, 1 - home - away), away


def favourite(probs):
    home, _, away = win_chances(probs)
    return max(home, away)


def _books(row):
    return len((row["market"] or {}).get("bookmakers") or [])


def v49_leg(row):
    """V49's leg rules: real prices, senior league game, four bookmakers, no 2-0 favourite."""
    return bool(row["market"] and row.get("exact_pool", True)
                and v49.eligible(row.get("v48_probs") or row["probs"]) and _books(row) >= v49.MIN_BOOKS)


def is_big(row):
    return v49_leg(row) and league_id(row["forecast"]) in BIG


def is_strong(row):
    return v49_leg(row) and favourite(smoothed(row)) >= STRONG_MIN


def is_cl(row):
    return v49_leg(row) and league_id(row["forecast"]) == 2


KEEP = {"big": is_big, "strong": is_strong, "cl_pro": is_cl}


# ------------------------------------------------------------------ researched team news

def analyst_file(root, day):
    return Path(root) / _v().OUT_NAME / ANALYST_DIR / f"{day}.json"


def analyst(root, day, cutoff):
    """The day's research file, if valid and written before ``cutoff`` (else None)."""
    v = _v()
    path = analyst_file(root, day)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["sydney_date"] != day or not v.utc(data["written_at_utc"]) <= v.utc(cutoff):
            return None
        for item in data["fixtures"].values():
            for side in ("home_attack", "away_attack"):
                if not FACTOR_BAND[0] <= float(item[side]) <= FACTOR_BAND[1]:
                    return None
        return dict(data, file_sha256=v.digest(data))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def adjusted(raw, home_factor=1.0, away_factor=1.0):
    """V49 smoothing with each side's expected goals scaled by a researched factor.

    The fitted goal model is refitted with the scaled rates, and the
    bookmaker-led probabilities are tilted by the same ratio before the 50/50
    blend. With both factors 1 this is V49's smoothing.
    """
    if home_factor == 1.0 and away_factor == 1.0:
        return v49.smooth(raw)
    lh, la, rho = v49.fit_dc(raw)
    base, moved = v49.dc_grid(lh, la, rho), v49.dc_grid(lh * home_factor, la * away_factor, rho)
    tilted = {k: p * moved[k] / base[k] for k, p in raw.items() if k in base}
    total = sum(tilted.values())
    keys = set(tilted) | set(moved)
    out = {k: v49.DC_WEIGHT * tilted.get(k, 0.0) / total + (1 - v49.DC_WEIGHT) * moved.get(k, 0.0) for k in keys}
    norm = sum(out.values())
    return {k: p / norm for k, p in out.items() if p > 0}


def _factors(view, row):
    item = ((view or {}).get("fixtures") or {}).get(str(row["forecast"]["fixture_id"])) or {}
    return float(item.get("home_attack", 1.0)), float(item.get("away_attack", 1.0)), item


def _label(score):
    return f"{score[0]}-{score[1]}"


def _top(probs, n):
    return sorted(probs.items(), key=lambda kv: (-kv[1], kv[0]))[:n]


def _leg(row):
    v = _v()
    leg = v._leg(row)
    leg.pop("calibrated_grid", None)
    probs = smoothed(row)
    home, draw, away = win_chances(probs)
    lid = league_id(row["forecast"])
    leg["league_id"] = lid
    leg["league_name"] = BIG.get(lid)
    leg["v50_prediction"] = {
        "top_scores": [{"score": _label(s), "probability": p} for s, p in _top(probs, BOARD_SCORES)],
        "home_win": home, "draw": draw, "away_win": away, "favourite_win": max(home, away),
        "expected_goals": sum((h + a) * p for (h, a), p in probs.items())}
    return leg


# ------------------------------------------------------------------ ranking

def rank_pairs(rows, keep, probs_of=None):
    """Same-day pairs of kept legs, ranked by their ten best lines on V49 probabilities."""
    v = _v()
    probs_of = probs_of or smoothed
    ready = [dict(row, probs=probs_of(row), v48_probs=row["probs"]) for row in rows if keep(row)]
    ranked = []
    for a, b in combinations(ready, 2):
        if not v._distinct(a, b):
            continue
        if v.sydney_day(a["forecast"]["kickoff_utc"]) != v.sydney_day(b["forecast"]["kickoff_utc"]):
            continue
        first, second = sorted((a, b), key=lambda r: (v.utc(r["forecast"]["kickoff_utc"]),
                                                      str(r["forecast"]["fixture_id"])))
        ten, coverage = v.optimal_five(first["probs"], second["probs"], k=v48.TEN)
        ranked.append((coverage, first, second, ten))
    ranked.sort(key=lambda r: (-r[0], str(r[1]["forecast"]["fixture_id"]),
                               str(r[2]["forecast"]["fixture_id"])))
    return ranked


def board_rows(rows):
    """The day's UEFA club games with real prices (three or more bookmakers), by kickoff."""
    v = _v()
    keep = [r for r in rows if r["market"] and _books(r) >= BOARD_MIN_BOOKS
            and league_id(r["forecast"]) in UEFA]
    return sorted(keep, key=lambda r: (v.utc(r["forecast"]["kickoff_utc"]), str(r["forecast"]["fixture_id"])))


def rank_seven(rows):
    """Big games ranked by the chance of their seven most likely scores."""
    ranked = []
    for row in rows:
        if not is_big(row):
            continue
        top = _top(smoothed(row), SEVEN)
        ranked.append((sum(p for _, p in top), row, top))
    ranked.sort(key=lambda r: (-r[0], str(r[1]["forecast"]["fixture_id"])))
    return ranked


# ------------------------------------------------------------------ record bodies

def _pair_key(entry):
    return str(entry[1]["forecast"]["fixture_id"]), str(entry[2]["forecast"]["fixture_id"])


def _parse_score(label):
    h, a = label.split("-")
    return int(h), int(a)


def v49_approval(ranked, v49_ranked):
    """V49 checks the researched pick on its own probabilities.

    Returns (the ranking to lock, the approval record). When a check fails,
    V49's own ranking is locked instead, so the locked pick is always one V49
    approves.
    """
    if not ranked:
        return ranked, None
    key = _pair_key(ranked[0])
    picked = [(line["score1"], line["score2"]) for line in ranked[0][3][:v48.FIVE]]
    own = next((r for r in v49_ranked if _pair_key(r) == key), None)
    checks = {"legs_pass_v49_rules": all(v49_leg(row) for row in ranked[0][1:3]),
              "pair_rank_for_v49": next((i + 1 for i, r in enumerate(v49_ranked) if _pair_key(r) == key), None)}
    approved = False
    if own:
        ten = {(line["score1"], line["score2"]) for line in own[3][:v48.TEN]}
        a, b = own[1]["probs"], own[2]["probs"]
        chance = sum(a.get(_parse_score(s1), 0.0) * b.get(_parse_score(s2), 0.0) for s1, s2 in picked)
        best = sum(line["joint_probability"] for line in own[3][:v48.FIVE])
        checks.update(lines_in_v49_top_ten=sum(p in ten for p in picked), v49_chance_of_five=chance,
                      v49_best_five=best, share_of_v49_best=chance / best if best else 0.0)
        approved = (checks["legs_pass_v49_rules"] and checks["pair_rank_for_v49"] <= APPROVAL_TOP_PAIRS
                    and checks["lines_in_v49_top_ten"] == len(picked)
                    and chance >= APPROVAL_LINE_SHARE * best)
    rule = (f"pair in V49's top {APPROVAL_TOP_PAIRS}; all five lines in V49's top ten; V49 rates the five "
            f"at least {APPROVAL_LINE_SHARE:.0%} of its own best five")
    if approved:
        return ranked, {"approved_by": "V49", "decision": "research_pick_approved", "rule": rule, "checks": checks}
    return v49_ranked, {"approved_by": "V49", "decision": "v49_pick_used", "rule": rule, "checks": checks,
                        "reason": "the researched pick failed a V49 check, so V49's own pick was used"}


def _researched(row, probs, item, fh, fa):
    return {"home_attack": fh, "away_attack": fa, "notes": item.get("notes") or [],
            "sources": item.get("sources") or [],
            "top_scores": [{"score": _label(s), "probability": p} for s, p in _top(probs, BOARD_SCORES)]}


def _pair_body(root, day, kind, ranked, cutoff, view=None, games=None, approval=None):
    _, first, second, lines = ranked[0]
    legs = [_leg(first), _leg(second)]
    if kind == "cl_pro":
        for leg, row in zip(legs, (first, second)):
            fh, fa, item = _factors(view, row)
            leg["cl_pro_prediction"] = _researched(row, row["probs"], item, fh, fa)
    bets = {name: v48._bet(root, legs, group, cutoff) for name, group in v48.split(lines).items()}
    body = {"version": VERSION, "mode": DOUBLES[kind]["mode"], "kind": kind, "rule": DOUBLES[kind]["rule"],
            "sydney_date": day, "fixtures": legs, "five": bets["five"], "ten": bets["ten"],
            "eligible_pairs": len(ranked), "official": False, "compared_with": v48.SET_DIR}
    if kind == "cl_pro":
        body["v49_approval"] = approval
        try:
            import v48_dossier
            body["dossier"] = v48_dossier.build(root, legs, cutoff, lines=lines)
        except Exception:  # noqa: BLE001  research must never stop the pick
            body["dossier"] = None
        body["dossier_weight"] = 0.0
        body["research"] = None if not view else {
            "file_sha256": view["file_sha256"], "written_at_utc": view["written_at_utc"],
            "author": view.get("author"), "method": view.get("method")}
        body["all_games"] = []
        for row in games or []:
            fh, fa, item = _factors(view, row)
            f = row["forecast"]
            body["all_games"].append({"fixture_id": str(f["fixture_id"]), "home_team": f["home_team"],
                                      "away_team": f["away_team"], "kickoff_utc": v_utc(f["kickoff_utc"]),
                                      **_researched(row, adjusted(row["probs"], fh, fa), item, fh, fa)})
    return body


def v_utc(value):
    return _v().utc(value).isoformat()


def _board_body(root, day, games, sevens, cutoff):
    seven = None
    if sevens:
        coverage, row, top = sevens[0]
        leg = _leg(row)
        lines = [{"score": _label(s), "probability": p} for s, p in top]
        seven = {"fixture": leg, "lines": lines, "line_count": len(lines), "estimated_coverage": coverage,
                 "money": v49_seven._money(root, leg, lines, cutoff), "eligible_matches": len(sevens)}
    return {"version": VERSION, "mode": "v50_champions_league_board", "sydney_date": day,
            "fixtures": [_leg(r) for r in games], "big_seven": seven, "official": False}


# ------------------------------------------------------------------ freeze

def _lock(summary, path, body, cutoff, observed, kickoffs, decision, official, publish):
    """Preview before the daily lock; write-once hashed record at it."""
    v = _v()
    if (cutoff < decision and not official) or not publish:
        summary["status"] = "preview"
        summary["preview"] = {**body, "status": "provisional_preview", "official_frozen": False,
                              "observed_at_utc": cutoff.isoformat(), "freezes_at_utc": decision.isoformat()}
        return
    predicted = observed()
    if any(k - predicted <= v.MIN_LEAD for k in kickoffs):
        summary["status"] = "decision_expired_retry"
        return
    first = min(kickoffs)
    record = {**body, "status": "frozen", "official_frozen": True, "prospective": True,
              "cutoff_utc": cutoff.isoformat(), "predicted_at_utc": predicted.isoformat(),
              "locked_by": ("with_official_pair" if official and cutoff < decision
                            else v.lock_reason(cutoff, first))}
    record = json.loads(json.dumps(record, allow_nan=False))
    record["record_sha256"] = v.digest(record)
    summary["status"] = "frozen" if v._once(path, record) else "already_frozen"
    summary["frozen"] = record


def freeze(*, root=None, now=None, publish=True, worldwide=None):
    """Board, big-game double and strong-team double for each Sydney day (one shared scan)."""
    v = _v()
    root = Path(root or v.ROOT)
    base = root / v.OUT_NAME
    cutoff, observed = v.capture_clock(now)
    rows = v.candidate_rows(root, cutoff, worldwide=worldwide)
    by_day = defaultdict(list)
    for row in rows:
        by_day[v.sydney_day(row["forecast"]["kickoff_utc"])].append(row)
    out = {"checked_at_utc": cutoff.isoformat(), "version": VERSION,
           "board": {"days": {}}, "big": {"days": {}}, "strong": {"days": {}}, "cl_pro": {"days": {}}}
    if publish:
        from v50_match_coverage import freeze as freeze_matches
        out["match_coverage"] = freeze_matches(root, rows, cutoff, observed, v, __import__(__name__))
    for day, day_rows in sorted(by_day.items()):
        official = (base / v48.SET_DIR / f"{day}.json").exists() or (
            base / v48.CUSTOM_DIR / f"{day}.json").exists()
        live = [r for r in day_rows if v.utc(r["forecast"]["kickoff_utc"]) - cutoff > v.MIN_LEAD]
        for kind in ("cl_pro", "big", "strong"):
            summary = out[kind]["days"][day] = {"fixtures": len(day_rows)}
            path = base / DOUBLES[kind]["dir"] / f"{day}.json"
            if path.exists():
                summary["status"] = "already_frozen"
                continue
            if day < REGISTERED_FROM_DAY:
                summary["status"] = "before_registration"
                continue
            view, probs_of, games = None, None, None
            if kind == "cl_pro":
                view = analyst(root, day, cutoff)
                probs_of = (lambda row, view=view: adjusted(row.get("v48_probs") or row["probs"],
                                                            *_factors(view, row)[:2]))
                games = [r for r in board_rows(live) if league_id(r["forecast"]) == 2]
                summary["research_file"] = bool(view)
            ranked = rank_pairs(live, KEEP[kind], probs_of)
            approval = None
            if kind == "cl_pro":
                ranked, approval = v49_approval(ranked, rank_pairs(live, KEEP[kind]))
                summary["v49_decision"] = (approval or {}).get("decision")
            summary["eligible_pairs"] = len(ranked)
            if not ranked:
                summary["status"] = "no_valid_pair"
                continue
            kickoffs = [v.utc(r["forecast"]["kickoff_utc"]) for r in ranked[0][1:3]]
            decision = v.lock_at(day, ranked[0][1]["forecast"]["kickoff_utc"])
            _lock(summary, path, _pair_body(root, day, kind, ranked, cutoff, view, games, approval), cutoff,
                  observed, kickoffs, decision, official, publish)
        summary = out["board"]["days"][day] = {"fixtures": len(day_rows)}
        path = base / BOARD_DIR / f"{day}.json"
        if path.exists():
            summary["status"] = "already_frozen"
            continue
        if day < REGISTERED_FROM_DAY:
            summary["status"] = "before_registration"
            continue
        games, sevens = board_rows(live), rank_seven(live)
        summary["games"] = len(games)
        if not games and not sevens:
            summary["status"] = "no_big_games"
            continue
        kickoffs = [v.utc(r["forecast"]["kickoff_utc"]) for r in games]
        if sevens:
            kickoffs.append(v.utc(sevens[0][1]["forecast"]["kickoff_utc"]))
        decision = v.lock_at(day, min(kickoffs).isoformat())
        _lock(summary, path, _board_body(root, day, games, sevens, cutoff), cutoff, observed,
              kickoffs, decision, official, publish)
    return out


def cl_pro_pair(root, rows, day, cutoff):
    """Forecasts of the day's Champions League Pro pair (after V49 approval), for the API dossier."""
    view = analyst(root, day, cutoff)
    ranked = rank_pairs(rows, is_cl, lambda row: adjusted(row["probs"], *_factors(view, row)[:2]))
    ranked, _ = v49_approval(ranked, rank_pairs(rows, is_cl))
    return [[ranked[0][1]["forecast"], ranked[0][2]["forecast"]]] if ranked else []


# ------------------------------------------------------------------ official pick (from 11 Dec)

def _latest_dossier(root, fixture_id, cutoff):
    folder = Path(root) / _v().OUT_NAME / "dossier" / str(fixture_id)
    best = None
    for path in sorted(folder.glob("*.json")) if folder.exists() else []:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if _v().utc(data["observed_at_utc"]) <= _v().utc(cutoff):
                best = data
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return best


def _form(games, venue=None, n=5):
    picked = [g for g in games if venue is None or g.get("venue") == venue][:n]
    if not picked:
        return None
    scored = [g["home_goals"] if g["venue"] == "H" else g["away_goals"] for g in picked]
    conceded = [g["away_goals"] if g["venue"] == "H" else g["home_goals"] for g in picked]
    return {"games": len(picked), "scored_per_game": round(sum(scored) / len(picked), 2),
            "conceded_per_game": round(sum(conceded) / len(picked), 2),
            "record": "".join(g.get("result", "?") for g in picked),
            "scores": [g.get("score") for g in picked]}


def scoring_profile(root, fixture_id, cutoff):
    """Home side's home form, away side's away form and head-to-head, from the API dossier (information only)."""
    data = _latest_dossier(root, fixture_id, cutoff)
    if not data:
        return None
    try:
        home = (data.get("teams") or {}).get("home", {}).get("games") or []
        away = (data.get("teams") or {}).get("away", {}).get("games") or []
        h2h = [{"date": g.get("date"), "home": g.get("home"), "away": g.get("away"),
                "score": f"{g.get('home_goals')}-{g.get('away_goals')}"} for g in (data.get("head_to_head") or [])[:5]]
        return {"observed_at_utc": data["observed_at_utc"], "home_team_at_home": _form(home, "H"),
                "away_team_away": _form(away, "A"), "home_team_last5": _form(home), "away_team_last5": _form(away),
                "head_to_head": h2h,
                "injuries": [{"team": i.get("team"), "player": i.get("player"), "reason": i.get("reason"),
                              "type": i.get("type")} for i in (data.get("injuries") or [])][:30]}
    except (KeyError, TypeError, ValueError):
        return None


def leg_research(root, row, view, cutoff):
    """What the official record shows for one leg: goal outlook, win chances, research and API form."""
    raw = row.get("v48_probs") or row["probs"]
    fh, fa, item = _factors(view, row)
    lh, la, _ = v49.fit_dc(raw)
    probs = adjusted(raw, fh, fa)
    home, draw, away = win_chances(probs)
    return {"league_id": league_id(row["forecast"]), "league_name": BIG.get(league_id(row["forecast"])),
            "expected_goals": {"market": [round(lh, 3), round(la, 3)],
                               "researched": [round(lh * fh, 3), round(la * fa, 3)]},
            "home_win": home, "draw": draw, "away_win": away, "home_attack": fh, "away_attack": fa,
            "notes": item.get("notes") or [], "sources": item.get("sources") or [],
            "scoring_profile": scoring_profile(root, row["forecast"]["fixture_id"], cutoff)}


def big_candidates(rows, view, limit=8):
    """The day's big games most likely to become legs (for the research passes)."""
    out = []
    for row in rows:
        if not is_big(row):
            continue
        raw = row["probs"]
        fh, fa, _ = _factors(view, row)
        probs = adjusted(raw, fh, fa)
        lh, la, _ = v49.fit_dc(raw)
        f = row["forecast"]
        out.append({"fixture_id": str(f["fixture_id"]), "match": f"{f['home_team']} v {f['away_team']}",
                    "league": BIG.get(league_id(f)), "kickoff_utc": v_utc(f["kickoff_utc"]),
                    "market_expected_goals": [round(lh, 2), round(la, 2)],
                    "top_five_chance": round(sum(p for _, p in _top(probs, 5)), 4),
                    "top_scores": [_label(s) for s, _ in _top(probs, 3)]})
    out.sort(key=lambda x: (-x["top_five_chance"], x["fixture_id"]))
    return out[:limit]


def official_ranking(root, rows, day, cutoff):
    """The official pair from 11 Dec: researched big games, approved by V49.

    Legs come from the Champions League, Europa League, Conference League and
    the top five European leagues, under V49's leg rules, on V49 probabilities
    nudged by the day's research file. If fewer than two big games qualify, the
    same method runs on every senior league. Returns (ranking, policy record).
    """
    view = analyst(root, day, cutoff)

    def probs_of(row):
        return adjusted(row.get("v48_probs") or row["probs"], *_factors(view, row)[:2])

    name, keep = "big_games_researched", is_big
    ranked = rank_pairs(rows, keep, probs_of)
    if not ranked:
        name, keep = "fallback_all_leagues_v49", v49_leg
        ranked = rank_pairs(rows, keep, probs_of)
    def five_rank(entries):
        return sorted(entries, key=lambda x: -sum(line["joint_probability"] for line in x[3][:v48.FIVE]))

    ranked, approval = v49_approval(five_rank(ranked), five_rank(rank_pairs(rows, keep)))
    policy = {"name": name, "from_day": BIG_OFFICIAL_FROM_DAY, "leagues": [BIG[k] for k in sorted(BIG)],
              "rule": ("both legs from the Champions League, Europa League, Conference League or the top five "
                       "European leagues; V49 leg rules (4+ bookmakers, no 2-0 favourite); V49 probabilities "
                       "nudged by researched team news (0.85-1.15); pair ranked by its five lines; V49 approval"),
              "v49_approval": approval,
              "research": None if not view else {"file_sha256": view["file_sha256"],
                                                 "written_at_utc": view["written_at_utc"],
                                                 "revision": view.get("revision"), "author": view.get("author")},
              "big_candidates": big_candidates(rows, view)}
    return ranked, policy


# ------------------------------------------------------------------ grading

def _check(rec, path, kickoffs):
    v = _v()
    body = {k: val for k, val in rec.items() if k != "record_sha256"}
    if v.digest(body) != rec["record_sha256"] or rec["sydney_date"] != path.stem:
        raise ValueError("record_integrity")
    if kickoffs and not v.utc(rec["predicted_at_utc"]) < min(v.utc(k) for k in kickoffs):
        raise ValueError("not_pre_kickoff")


def _score(root, leg, finals, cutoff):
    v = _v()
    if v._world().is_void(root, leg["fixture_id"]):
        return "void"
    goals = v._final(leg, finals.get(("API-Football", leg["fixture_id"])), cutoff)
    return f"{goals[0]}-{goals[1]}" if goals else None


def _grade_boards(root, cutoff, finals):
    v = _v()
    rows, invalid = [], 0
    for path in sorted((root / v.OUT_NAME / BOARD_DIR).glob("*.json")):
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
            seven = rec.get("big_seven")
            kickoffs = [f["kickoff_utc"] for f in rec["fixtures"]] + ([seven["fixture"]["kickoff_utc"]]
                                                                     if seven else [])
            _check(rec, path, kickoffs)
            games = []
            for leg in rec["fixtures"]:
                score = _score(root, leg, finals, cutoff)
                picked = [x["score"] for x in leg["v50_prediction"]["top_scores"]]
                rank = picked.index(score) + 1 if score in picked else None
                games.append({"fixture_id": leg["fixture_id"], "home_team": leg["home_team"],
                              "away_team": leg["away_team"], "kickoff_utc": leg["kickoff_utc"],
                              "league_name": leg.get("league_name"), "actual_score": score,
                              "top_scores": picked, "rank": rank,
                              "status": "void" if score == "void" else ("verified" if score else "pending"),
                              "top1_chance": leg["v50_prediction"]["top_scores"][0]["probability"]})
            row = {"day": path.stem, "games": games, "seven": None}
            if seven:
                score = _score(root, seven["fixture"], finals, cutoff)
                picked = [x["score"] for x in seven["lines"]]
                if len(picked) != SEVEN or len(set(picked)) != SEVEN:
                    raise ValueError("invalid_bet")
                hit = None if score in (None, "void") else score in picked
                priced = [x for x in ((seven.get("money") or {}).get("lines") or []) if "best_price" in x]
                money = None
                if priced and hit is not None:
                    back = sum(x["best_price"] for x in priced if x["score"] == score) if hit else 0.0
                    money = {"staked": len(priced), "returned": round(back, 2),
                             "profit": round(back - len(priced), 2)}
                row["seven"] = {"fixture": {k: seven["fixture"].get(k) for k in (
                                    "fixture_id", "home_team", "away_team", "kickoff_utc", "league_name")},
                                "actual_score": score, "lines": picked, "hit": hit, "money": money,
                                "estimated_coverage": seven["estimated_coverage"],
                                "status": "void" if score == "void" else (
                                    "verified" if hit is not None else "pending")}
            rows.append(row)
        except v.BAD:
            invalid += 1
    return rows, invalid


def _board_summary(rows):
    games = [g for r in rows for g in r["games"] if g["status"] == "verified"]
    sevens = [r["seven"] for r in rows if r["seven"] and r["seven"]["status"] == "verified"]
    money = [s["money"] for s in sevens if s["money"]]
    return {"games_graded": len(games),
            "top1_hits": sum(g["rank"] == 1 for g in games),
            "top3_hits": sum(bool(g["rank"]) and g["rank"] <= 3 for g in games),
            "top5_hits": sum(bool(g["rank"]) for g in games),
            "top1_expected": round(sum(g["top1_chance"] for g in games), 2),
            "seven": {"verified_sets": len(sevens), "hits": sum(s["hit"] for s in sevens),
                      "expected_hits_from_model": round(sum(s["estimated_coverage"] for s in sevens), 2),
                      "money": {"sets": len(money), "staked": sum(m["staked"] for m in money),
                                "returned": round(sum(m["returned"] for m in money), 2),
                                "profit": round(sum(m["profit"] for m in money), 2)}}}


def evaluate(*, root=None, now=None):
    """Graded record of the board, the big-game double and the strong-team double."""
    v = _v()
    root = Path(root or v.ROOT)
    cutoff = v.utc(now or datetime.now(timezone.utc))
    finals = v._results(root)
    official, _ = v49._grade_dir(root, v48.SET_DIR, cutoff, finals)
    same = {r["day"]: r for r in official}
    out = {"version": VERSION, "registered_from_day": REGISTERED_FROM_DAY, "official": False}
    for kind in ("cl_pro", "big", "strong"):
        rows, invalid = v49._grade_dir(root, DOUBLES[kind]["dir"], cutoff, finals)
        both = [r for r in rows if r["day"] in same and r["status"] == same[r["day"]]["status"] == "verified"]
        out[kind] = {"mode": DOUBLES[kind]["mode"], "rule": DOUBLES[kind]["rule"], "rows": rows,
                     "five": v48._summary(rows, "five"), "ten": v48._summary(rows, "ten"),
                     "head_to_head": {name: {"days": len(both),
                                             "v50_wins": sum(bool(r[name]["hit"]) for r in both),
                                             "v48_wins": sum(bool(same[r["day"]][name]["hit"]) for r in both)}
                                      for name in BETS},
                     "pending_sets": sum(r["status"] == "pending" for r in rows),
                     "invalid_records": invalid}
    rows, invalid = _grade_boards(root, cutoff, finals)
    out["board"] = {"mode": "v50_champions_league_board", "rows": rows, "summary": _board_summary(rows),
                    "invalid_records": invalid}
    return out
