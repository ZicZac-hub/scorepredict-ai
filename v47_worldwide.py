"""V47.2 worldwide pool: price the most predictable leagues, not just the 14 modelled ones.

Research (5 Dec 2026, 1,303 priced catalogue fixtures, 17 Sydney days): the best
five-double pair's bookmaker-implied coverage averaged 7.6% when only the 14
modelled leagues were eligible and 10.3% when any league with at least three
complete bookmaker correct-score lists was eligible. Low-scoring leagues
concentrate probability on 0-0, 1-0, 0-1 and 1-1. On settled modelled fixtures,
pairs in the top coverage quintile won about 9.4% versus 5-6% in the lower ones.

This module (all bounded by the shared V47 request budget):
* keeps a compact daily fixture list per UTC date (``/fixtures?date=``) for
  team names, team IDs, league season and kickoff identity;
* ranks leagues by how concentrated their correct-score prices have been and
  requests ``/odds?league&season&date`` for the most predictable leagues;
* settles frozen worldwide legs and back-fills finals for catalogue fixtures
  with ``/fixtures?ids=`` (20 per request) so the worldwide pool is validated on
  real results, not only on bookmaker estimates.
"""
from collections import defaultdict
from datetime import timedelta
import json
import re
from pathlib import Path
import statistics

MIN_BOOKS_WORLD = 3
PROFILE_MIN_FIXTURES = 5
TARGET_LEAGUES_PER_RUN = 30
FIXTURE_LIST_REFRESH = timedelta(hours=6)
RESULT_DELAY = timedelta(hours=2, minutes=30)
V51_GAMES_DUE = 60          # retained for compatibility; API request budgets bound polling, not archive size
RESEARCH_RESERVE = 150          # keep this many early requests for pricing
RESEARCH_DAILY_MAX = 30         # research back-fill: at most 30 x 20 finals per UTC day
RESEARCH_MAX_PER_RUN = 4        # 4 x 20 ids per run at most
# Exact-score pool: league games between senior men's first teams. On 2,207 settled
# games (19 Nov - 6 Dec 2026) cups, youth/reserve and women's games scored log loss
# 3.18 against 2.95 for league games, and their top score was rated 13% but came
# in 9%. The Result Five Double keeps them (its best pair still won 11 of 12 days).
_CUP = re.compile(r"\b(cup|pokal|pokalen|copa|coupe|coppa|kupa|kupası|kupasi|taça|taca|beker|trophy|"
                  r"shield|cupa|puchar|pohár|bikar|supercopa|supercup|friendl\w*)\b", re.I)
_YOUTH = re.compile(r"\b(u1[5-9]|u2[0-3]|youth|reserves?|primavera|juniors?|juniores|sub-?1[5-9]|"
                    r"sub-?2[0-3]|next pro|revelação|revelacao|development|diski)\b", re.I)
_WOMEN = re.compile(r"\b(women|womens|woman|feminine|feminin|femenil|femenina|frauen|"
                    r"damallsvenskan|wsl|nwsl|w)\b", re.I)
_TEAM = re.compile(r"(\s(u1[5-9]|u2[0-3]|ii|iii|b|w|reserves?|youth))$|^jong\s", re.I)


def exact_score_pool(forecast):
    """True for senior league games; False for cups, friendlies, youth/reserve
    and women's games (their exact-score prices were measured overconfident)."""
    comp = forecast.get("competition")
    name = comp.get("name") or comp.get("code") if isinstance(comp, dict) else comp
    name = str(name or "")
    if _CUP.search(name) or _YOUTH.search(name) or _WOMEN.search(name):
        return False
    for side in ("home", "away"):
        team = str(forecast.get(side + "_team") or "").strip()
        # In the Dutch top division the II is part of this senior club's name.
        # Require the provider identity and competition, never whitelist a suffix.
        if (team.casefold() == "willem ii" and str(forecast.get(side + "_team_id")) == "195"
                and (name == "DED" or str(forecast.get("league_id")) == "88")):
            continue
        if _TEAM.search(team):
            return False
    return True


FINISHED = ("FT", "AET", "PEN")
VOID = ("PST", "CANC", "ABD", "AWD", "WO")


def _v47():
    import v47_pro_five
    return v47_pro_five


def _read(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n")
    tmp.replace(path)


# ----------------------------------------------------------------- league profile

def league_profile(root):
    """Mean top-scoreline probability per league from archived pre-kickoff prices."""
    v = _v47()
    root = Path(root)
    tops = defaultdict(list)
    seen = set()
    for folder in (root / "v24_market_catalog" / "fixtures").iterdir() if (root / "v24_market_catalog" / "fixtures").exists() else []:
        files = sorted(folder.glob("*.json"))
        rec = _read(files[-1], {}) if files else {}
        league, kickoff = rec.get("source_league_id"), rec.get("source_fixture_kickoff_utc")
        if league is None or not kickoff:
            continue
        try:
            md = v.market_distribution(v.load_quotes(root, folder.name),
                                       cutoff=v.utc(kickoff) - v.DECISION_LEAD, kickoff=kickoff)
        except v.BAD:
            continue
        if md and len(md["bookmakers"]) >= MIN_BOOKS_WORLD:
            tops[str(league)].append(max(md["probs"].values()))
            seen.add(folder.name)
    for rec in world_fixture_index(root).values():
        fid = rec["fixture_id"]
        if fid in seen:
            continue
        try:
            md = v.market_distribution(v.load_quotes(root, fid),
                                       cutoff=v.utc(rec["kickoff_utc"]) - v.DECISION_LEAD,
                                       kickoff=rec["kickoff_utc"])
        except v.BAD:
            continue
        if md and len(md["bookmakers"]) >= MIN_BOOKS_WORLD:
            tops[str(rec["league_id"])].append(max(md["probs"].values()))
    return {lg: {"fixtures": len(x), "mean_top_score_probability": statistics.mean(x)}
            for lg, x in tops.items() if len(x) >= PROFILE_MIN_FIXTURES}


def ranked_leagues(root):
    profile = _read(Path(root) / _v47().OUT_NAME / "league_profile.json", {}) or {}
    leagues = profile.get("leagues", {})
    return [lg for lg, _ in sorted(leagues.items(), key=lambda x: -x[1]["mean_top_score_probability"])]


# ------------------------------------------------------------------- fixture lists

def _compact(item):
    from api_football import _convert
    row = _convert(item, "")
    comp = row.get("competition") or {}
    league = item.get("league") or {}
    return {"fixture_id": str(row["id"]), "kickoff_utc": row["utcDate"],
            "league_id": comp.get("id"), "league": comp.get("name"),
            "country": league.get("country"), "season": comp.get("season"),
            "status": row.get("provider_status"),
            "home_team": row["homeTeam"]["name"], "home_team_id": str(row["homeTeam"]["id"]),
            "away_team": row["awayTeam"]["name"], "away_team_id": str(row["awayTeam"]["id"]),
            "regulation_score": row["score"]["fullTime"]}


LIST_HISTORY = "fixture_lists"      # write-once copies: <UTC date>/<fetched at>.json
_LIST_CACHE = {}


def _list_stamp(value):
    return _v47().utc(value).strftime("%Y%m%dT%H%M%S%fZ")


def keep_fixture_list(root, record):
    """Keep every fetched list. ``fixtures/<date>.json`` is overwritten about four times a day, and
    after the matches its statuses read FT, so a replay of a worldwide lock found no fixtures at
    all (all six official legs of 16-18 Dec 2026 came from these lists)."""
    from datetime import date
    path = (Path(root) / _v47().OUT_NAME / LIST_HISTORY / date.fromisoformat(record["date"]).isoformat()
            / f"{_list_stamp(record['fetched_at_utc'])}.json")
    if not path.exists():
        _write(path, record)
    return path


def _list_versions(root, date):
    folder = Path(root) / _v47().OUT_NAME / LIST_HISTORY / date
    out = []
    for path in sorted(folder.glob("*.json")):
        key = str(path.resolve())
        if key not in _LIST_CACHE:          # write-once files: one read per process is enough
            rec = _read(path, {}) or {}
            try:
                _LIST_CACHE[key] = (_v47().utc(rec["fetched_at_utc"]), rec)
            except (KeyError, *_v47().BAD):
                continue
        out.append(_LIST_CACHE[key])
    return sorted(out, key=lambda x: x[0])


def world_fixture_index(root, as_of=None):
    """Listed fixtures by id. ``as_of``: the lists exactly as received by that instant; a date
    whose first list arrived later contributes nothing (it was not known yet)."""
    base = Path(root) / _v47().OUT_NAME
    index = {}
    if as_of is None:
        for path in sorted((base / "fixtures").glob("*.json")):
            for rec in (_read(path, {}) or {}).get("fixtures", []):
                index[rec["fixture_id"]] = rec
        return index
    v = _v47()
    as_of = v.utc(as_of)
    dates = {p.stem for p in (base / "fixtures").glob("*.json")}
    dates |= {p.name for p in (base / LIST_HISTORY).glob("*") if p.is_dir()}
    for date in sorted(dates):
        known = [rec for at, rec in _list_versions(root, date) if at <= as_of]
        rec = known[-1] if known else None
        current = _read(base / "fixtures" / f"{date}.json", {}) or {}
        try:
            # The current file may be newer than its last kept copy (written by older code). One
            # without a receipt time cannot be shown to have been known, so it is never used here.
            if v.utc(current["fetched_at_utc"]) <= as_of and (
                    rec is None or v.utc(rec["fetched_at_utc"]) < v.utc(current["fetched_at_utc"])):
                rec = current
        except (KeyError, *v.BAD):
            pass
        for item in (rec or {}).get("fixtures", []):
            index[item["fixture_id"]] = item
    return index


def refresh_fixture_lists(root, now, fetch_raw, keep_leagues, clock=None, horizon=timedelta(hours=30)):
    """One ``/fixtures?date`` per UTC date in the next ``horizon`` (30 hours), every 6 hours.

    ``clock``: the time after each reply, so a list is never stamped as received before it was."""
    import v59_owner_pair as owner        # a pair the owner named is kept whatever its league
    v = _v47()
    out = Path(root) / v.OUT_NAME / "fixtures"
    first, last = now.date(), (now + horizon).date()
    dates = [first + timedelta(days=i) for i in range((last - first).days + 1)]
    fetched = 0
    for day in dates:
        path = out / f"{day.isoformat()}.json"
        old = _read(path, {}) or {}
        try:
            age = now - v.utc(old["fetched_at_utc"]) if old else None
            if old and age < FIXTURE_LIST_REFRESH and not (
                    age >= owner.LIST_RETRY and owner.missing(world_fixture_index(root).values(), now, day)):
                continue
        except v.BAD:
            pass
        raw = fetch_raw({"date": day.isoformat()})
        if raw is None:
            return fetched
        rows = []
        for item in raw:
            try:
                rec = _compact(item)
                if ((str(rec["league_id"]) in keep_leagues or owner.wanted(rec))
                        and rec["home_team_id"] != rec["away_team_id"]):
                    rows.append(rec)
            except (KeyError, TypeError, ValueError):
                continue
        received = max(now, v.utc(clock())) if clock is not None else now
        record = {"date": day.isoformat(), "fetched_at_utc": received.isoformat(),
                  "fixtures": sorted(rows, key=lambda r: (r["kickoff_utc"], r["fixture_id"]))}
        try:          # the copy this file replaces, if older code wrote it; a damaged one is let go
            if old.get("fetched_at_utc"):
                keep_fixture_list(root, {**old, "date": day.isoformat()})
        except (KeyError, *v.BAD):
            pass
        keep_fixture_list(root, record)
        _write(path, record)
        fetched += 1
    return fetched


def world_forecasts(root, cutoff, exclude, horizon=timedelta(hours=30)):
    """Forecast-like rows for listed fixtures not already covered by a V8 forecast."""
    v = _v47()
    rows = {}
    for fid, rec in world_fixture_index(root, as_of=cutoff).items():
        if fid in exclude or rec.get("status") not in ("NS", "TBD"):
            continue
        try:
            kickoff = v.utc(rec["kickoff_utc"])
        except v.BAD:
            continue
        if not cutoff < kickoff <= cutoff + horizon:
            continue
        rows[fid] = {"provider": "API-Football", "fixture_id": fid, "model_key": "market_only",
                     "forecast_id": None, "input_digest": None,
                     "captured_at_utc": cutoff.isoformat(), "kickoff_utc": kickoff.isoformat(),
                     "home_team": rec["home_team"], "away_team": rec["away_team"],
                     "home_team_id": rec["home_team_id"], "away_team_id": rec["away_team_id"],
                     "competition": " · ".join(x for x in (rec.get("country"), rec.get("league")) if x),
                     "league_id": rec["league_id"], "season": rec.get("season")}
    return rows


def odds_targets(root, cutoff, priced_recently):
    """(league, season, date) queries for the most predictable leagues playing soon."""
    v = _v47()
    order = {lg: i for i, lg in enumerate(ranked_leagues(root))}
    groups = {}
    for fid, rec in world_fixture_index(root).items():
        lg = str(rec.get("league_id"))
        if lg not in order or rec.get("status") not in ("NS", "TBD") or priced_recently(fid, rec):
            continue
        try:
            kickoff = v.utc(rec["kickoff_utc"])
        except v.BAD:
            continue
        if not cutoff + v.MIN_LEAD < kickoff <= cutoff + v.EARLY_CAPTURE_HORIZON:
            continue
        key = (int(rec["league_id"]), rec.get("season"), kickoff.date().isoformat())
        groups.setdefault(key, []).append(rec)
    ranked = sorted(groups.items(), key=lambda g: (order[str(g[0][0])], g[0][2]))
    return ranked[:TARGET_LEAGUES_PER_RUN]


# --------------------------------------------------------------------- results

def result_records(root):
    out = {}
    for path in (Path(root) / _v47().OUT_NAME / "results").glob("*.json"):
        rec = _read(path)
        if isinstance(rec, dict) and rec.get("fixture_id"):
            out[("API-Football", str(rec["fixture_id"]))] = rec
    return out


def _same_regulation_final(original, receipt):
    """Reconfirmation may supply a timestamp only for the identical recorded final."""
    v = _v47()
    try:
        return (original["provider"] == receipt["provider"] == "API-Football"
                and original["score_basis"] == receipt["score_basis"] == "regulation"
                and original["status"] in (*FINISHED, "FINISHED") and receipt["status"] in FINISHED
                and all(original[k] is not None and str(original[k]) == str(receipt[k])
                        for k in ("fixture_id", "home_team_id", "away_team_id"))
                and all(type(original[k]) is int and type(receipt[k]) is int and original[k] == receipt[k] >= 0
                        for k in ("home_goals", "away_goals"))
                and v.utc(original["kickoff_utc"]) == v.utc(receipt["kickoff_utc"])
                < v.utc(receipt["verified_at_utc"])
                and (not original.get("corrected_at_utc") or
                     v.utc(original["corrected_at_utc"]) <= v.utc(receipt["verified_at_utc"])))
    except v.BAD:
        return False


def apply_receipts(root, finals):
    """Use the actual recheck time. Preserve the original result and any earlier receipt."""
    for path in (Path(root) / _v47().OUT_NAME / "result_receipts").glob("*.json"):
        key = ("API-Football", path.stem.split(".", 1)[0])
        saved, receipt = finals.get(key), _read(path)
        if (isinstance(saved, dict) and not saved.get("verified_at_utc")
                and isinstance(receipt, dict) and _same_regulation_final(saved, receipt)):
            finals[key] = dict(saved, verified_at_utc=receipt["verified_at_utc"],
                               verification_source="API-Football reconfirmation")
    return finals


def accept_result(root, item, expected, now):
    """Store a 90-minute final when ID, teams and kickoff match. Never overwrite."""
    v = _v47()
    rec = _compact(item)
    if rec["fixture_id"] != str(expected["fixture_id"]) or rec["status"] not in FINISHED:
        return None
    moved = abs((v.utc(rec["kickoff_utc"]) - v.utc(expected["kickoff_utc"])).total_seconds())
    if moved > 300 and not expected.get("store_moved_kickoff"):
        return None
    for side in ("home_team_id", "away_team_id"):
        if expected.get(side) and str(expected[side]) != rec[side]:
            return None
    score = rec["regulation_score"]
    if not all(type(score.get(s)) is int and score[s] >= 0 for s in ("home", "away")):
        return None
    retry = expected.get("reconfirm_final")
    base = Path(root) / v.OUT_NAME
    path = base / "results" / f"{rec['fixture_id']}.json"
    if retry is not None:
        # Each corrected score can obtain its own receipt. A stale confirmation
        # cannot block a matching one or overwrite a previous observation.
        fields = ("provider", "fixture_id", "home_team_id", "away_team_id", "kickoff_utc",
                  "home_goals", "away_goals", "score_basis", "corrected_at_utc")
        signature = v.digest({k: retry.get(k) for k in fields})
        path = base / "result_receipts" / f"{rec['fixture_id']}.{signature}.json"
    if path.exists():
        return None
    result = {"provider": "API-Football", "fixture_id": rec["fixture_id"],
              "home_team_id": rec["home_team_id"], "away_team_id": rec["away_team_id"],
              "home_team": rec["home_team"], "away_team": rec["away_team"],
              "league_id": rec["league_id"], "kickoff_utc": v.utc(rec["kickoff_utc"]).isoformat(),
              "home_goals": score["home"], "away_goals": score["away"], "status": rec["status"],
              "score_basis": "regulation", "evidence_version": 2,
              "verified_at_utc": v.utc(now).isoformat(),
              "source": "API-Football /fixtures?ids (V47), score.fulltime"}
    # V52.1: the referee and venue the provider already sent with this answer (no extra request),
    # kept for referee/venue research; never used by any grader.
    fx = (item.get("fixture") or {}) if isinstance(item, dict) else {}
    if isinstance(fx.get("referee"), str) and fx["referee"].strip():
        result["referee"] = fx["referee"].strip()[:80]
    venue = fx.get("venue") if isinstance(fx.get("venue"), dict) else {}
    if venue.get("id") or venue.get("city"):
        result["venue"] = {"id": venue.get("id"), "name": venue.get("name"), "city": venue.get("city")}
    if moved > 300:
        # Stored with the provider's own kickoff; graders that need the frozen kickoff
        # (every pre-V51 grader) keep treating it as unsettled, V51's policy voids or
        # accepts it by v51_settle.KICKOFF_CORRECTION.
        result["frozen_kickoff_utc"] = v.utc(expected["kickoff_utc"]).isoformat()
    if retry is not None and not _same_regulation_final(retry, result):
        return None
    _write(path, result)
    return result


def note_wait(root, item, now):
    """V52.1: why a due final was not stored - the provider's own status for the fixture at the
    last check (e.g. NS, 2H, PST, FT without a full-time score). Overwritten each check; read
    by the settlement audit. No extra request: this is the answer already fetched."""
    v = _v47()
    try:
        fx = item.get("fixture") or {}
        fid = str(fx.get("id"))
        status = (fx.get("status") or {}).get("short")
        score = (item.get("score") or {}).get("fulltime") or {}
        rec = {"fixture_id": fid, "provider_status": status, "checked_at_utc": v.utc(now).isoformat(),
               "provider_kickoff_utc": fx.get("date"),
               "fulltime_score_present": score.get("home") is not None and score.get("away") is not None}
    except (AttributeError, TypeError, *v.BAD):
        return None
    path = Path(root) / v.OUT_NAME / "result_waits" / f"{fid}.json"
    before = _read(path) or {}
    same = (before.get("provider_status"), before.get("provider_kickoff_utc")) == (status, rec["provider_kickoff_utc"])
    # When this exact answer was first given; an answer saved before this field existed counts from then.
    rec["first_seen_utc"] = (before.get("first_seen_utc") or before.get("checked_at_utc") if same else None) or rec["checked_at_utc"]
    _write(path, rec)
    return rec


def is_void(root, fixture_id, *, kickoff=None, as_of=None):
    v = _v47()
    path = Path(root) / v.OUT_NAME / "void" / f"{fixture_id}.json"
    if kickoff is None and as_of is None:
        return path.exists()
    rec = _read(path)
    try:
        return (rec["provider"] == "API-Football" and str(rec["fixture_id"]) == str(fixture_id)
                and rec["status"] in VOID
                and (kickoff is None or v.utc(rec["original_kickoff_utc"]) == v.utc(kickoff))
                and (as_of is None or v.utc(rec["recorded_at_utc"]) <= v.utc(as_of)))
    except v.BAD:
        return False


def _moved_to_another_day(root, fixture, status, expected, now):
    """A match still "not started" after its frozen kickoff, with a new kickoff on another day.

    The provider drops the postponed mark once a new date is set, so these were asked for a final
    until that date, hourly after the first four hours (Norwich U21 v Ipswich U21 of 18 Dec 2026:
    22 March 2027).
    Needs the same answer in an earlier check at least 30 minutes before; V51's own correction
    limit decides what still counts as the same match."""
    from v51_settle import KICKOFF_CORRECTION
    v = _v47()
    if status not in ("NS", "TBD") or not expected.get("store_moved_kickoff"):
        return False
    try:
        frozen, actual = v.utc(expected["kickoff_utc"]), v.utc(fixture["date"])
        before = _read(Path(root) / v.OUT_NAME / "result_waits" / f"{expected['fixture_id']}.json") or {}
        return (actual - frozen > KICKOFF_CORRECTION and actual > v.utc(now) > frozen
                and before.get("provider_status") in ("NS", "TBD")
                and v.utc(before["provider_kickoff_utc"]) == actual
                and v.utc(now) - v.utc(before.get("first_seen_utc") or before["checked_at_utc"]) >= timedelta(minutes=30))
    except (KeyError, TypeError, *v.BAD):
        return False


def accept_void(root, item, expected, now):
    """Postponed, cancelled, abandoned or awarded: the set can never be graded."""
    v = _v47()
    fixture = item.get("fixture") or {}
    status = str((fixture.get("status") or {}).get("short") or "")
    if str(fixture.get("id")) != str(expected["fixture_id"]):
        return None
    moved = status not in VOID and _moved_to_another_day(root, fixture, status, expected, now)
    if status not in VOID and not moved:
        return None
    if "reconfirm_final" in expected:
        return None  # one conflicting reply cannot void a stored final
    for side in ("home", "away"):
        team_id = expected.get(side + "_team_id")
        if team_id is not None and str(team_id) != str(((item.get("teams") or {}).get(side) or {}).get("id")):
            return None
    path = Path(root) / v.OUT_NAME / "void" / f"{expected['fixture_id']}.json"
    if path.exists():
        return None
    record = {"provider": "API-Football", "fixture_id": str(expected["fixture_id"]),
              "status": status, "original_kickoff_utc": expected.get("kickoff_utc"),
              "provider_kickoff_utc": fixture.get("date"), "recorded_at_utc": v.utc(now).isoformat(),
              "source": "API-Football /fixtures?ids (V47)"}
    if moved:
        record.update(status="PST", provider_status=status, reason="moved_to_another_day")
    _write(path, record)
    return record


def due_results(root, now, known):
    """Prioritize the headline daily pair, then other frozen and research fixtures."""
    v = _v47()
    root = Path(root)
    live, research = {}, {}
    pair_dirs = ("pair_sets", "custom_sets", "v52_sets", "v52_world_sets", "v51_sets", "v51_world_sets")
    headline, frozen_due = set(), set()
    # Inspect every frozen game before filtering known and not-yet-due fixtures.
    # A newest-file slice could permanently exclude older unfinished predictions.
    # capture_odds still enforces its existing API request budget and batch size.
    v51_games = sorted((root / v.OUT_NAME / "v51_game_sets").glob("*/*.json"), reverse=True)
    v52_games = sorted((root / v.OUT_NAME / "v52_game_sets").glob("*/*.json"), reverse=True)
    sources = [(d, sorted((root / v.OUT_NAME / d).glob("*.json")))
               for d in (*pair_dirs, "v52_single_sets", "v51_single_sets", "sets", "result_sets", "v49_sets",
                         "v50_match_sets", "v50_board_sets", "v50_big_sets", "v50_strong_sets", "v50_cl_pro_sets")]
    sources.append(("v52_game_sets", v52_games))
    sources.append(("v51_game_sets", v51_games))
    for directory, paths in sources:
        for path in paths:
            rec = _read(path, {}) or {}
            legs = rec.get("fixtures") or ([rec["fixture"]] if isinstance(rec.get("fixture"), dict) else [])
            for leg in legs:
                try:
                    fid = str(leg["fixture_id"])
                    delay = timedelta(minutes=90)  # provider final status, not the clock, decides settlement
                    if v.utc(leg["kickoff_utc"]) + delay >= now:
                        continue
                    key = ("API-Football", fid)
                    if key in known:
                        saved = known[key]
                        if (not directory.startswith(("v51_", "v52_")) or not isinstance(saved, dict)
                                or saved.get("verified_at_utc") or saved.get("score_basis") != "regulation"
                                or saved.get("status") not in (*FINISHED, "FINISHED")):
                            continue
                        # A missing receipt keeps the game pending. Re-request in
                        # the normal queue, without rewriting its original result.
                        leg = dict(leg, reconfirm_final=saved)
                    frozen_due.add(fid)
                    if is_void(root, fid, kickoff=leg["kickoff_utc"], as_of=now):
                        continue
                    live.setdefault(fid, leg)
                    if directory.startswith(("v51_", "v52_")):
                        # V51 settles moved kickoffs itself (v51_settle): store them, never retry forever.
                        live[fid] = {**live[fid], "store_moved_kickoff": True}
                    if directory in pair_dirs:
                        headline.add(fid)
                except (*v.BAD, KeyError):
                    continue
    catalog = root / "v24_market_catalog" / "fixtures"
    for folder in catalog.iterdir() if catalog.exists() else []:
        fid = folder.name
        if ("API-Football", fid) in known or fid in frozen_due:
            continue
        files = sorted(folder.glob("*.json"))
        rec = _read(files[-1], {}) if files else {}
        try:
            kickoff = v.utc(rec["source_fixture_kickoff_utc"])
        except v.BAD:
            continue
        if kickoff + RESULT_DELAY < now and rec.get("correct_score_market_quotes"):
            research[fid] = {"fixture_id": fid, "kickoff_utc": kickoff.isoformat()}
    for fid, rec in world_fixture_index(root).items():
        try:
            if (("API-Football", fid) not in known and fid not in frozen_due and fid not in research
                    and v.utc(rec["kickoff_utc"]) + RESULT_DELAY < now and v.load_quotes(root, fid)):
                research[fid] = rec
        except v.BAD:
            continue
    live_order = sorted(live.items(), key=lambda item: (item[0] in headline, item[1]["kickoff_utc"]),
                        reverse=True)
    research_order = sorted(research.items(), key=lambda item: item[1]["kickoff_utc"], reverse=True)
    return live_order, research_order
