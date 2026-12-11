"""V51 evidence: every source the app can reach, collected with a request budget.

Sources
=======

* **API-Football (paid Pro plan):** each team's fixtures for three seasons
  (all competitions), the match league's and each team's domestic league's
  full fixture lists (so opponents' strength is known), head-to-head,
  injuries and suspensions, confirmed line-ups, each team's previous line-up,
  API-Football's own prediction, and fresh odds just before the lock.
* **GOAL API (goal-api.com, free plan):** the fixture is matched by team names
  and kickoff, then its prediction, line-ups and head-to-head stats. Used as a
  second opinion and as the back-up when API-Football has no line-up.
  Needs ``GOAL_API_ENABLED=true`` and the ``GOAL_API_KEY`` secret.
* **Sportmonks:** stored historical xG (``data/sportmonks_xg``), read only.

Rules
=====

* Every request is counted per UTC day per provider (``requests_<job>``) and
  stops at its limit. A quota/rate-limit answer pauses that provider for
  20 minutes instead of firing every remaining request into the wall (on
  10 Dec 2026 one such outage left the official pick with no history at all).
* Error *kinds* are recorded (never the provider's message or the key).
* Cached lists are re-used: finished seasons forever, the current season
  after 12 hours. The live job and the research job write to separate cache
  folders (so their commits never collide) and read both.
* Match evidence (injuries, line-ups, predictions, GOAL API) is stored
  write-once with the time it was seen; a pick only uses what was seen
  before its lock.
"""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import unicodedata

import v47_pro_five as V
import v51_model as M

SUB = "v51"
FINISHED = ("FT", "AET", "PEN")
UEFA = {2, 3, 848}
CURRENT_REFRESH = timedelta(hours=12)
H2H_REFRESH = timedelta(days=7)
INJURY_REFRESH = timedelta(hours=3)
INJURY_REFRESH_LATE = timedelta(minutes=30)
PREDICTION_REFRESH = timedelta(hours=6)
LINEUP_FROM = timedelta(minutes=90)
LINEUP_RETRY = timedelta(minutes=8)
GOAL_REFRESH = timedelta(hours=6)
QUOTA_PAUSE = timedelta(minutes=20)
DEFAULT_LIMITS = {"live": {"api_football": 800, "goal_api": 100},
                  "research": {"api_football": 1500, "goal_api": 0}}
MAX_LIMIT = 4000
GOAL_BASE = "https://api.goal-api.com/v1"


def base(root):
    return Path(root) / V.OUT_NAME / SUB


def now_utc():
    return datetime.now(timezone.utc)


def _read(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


def _stamp(t):
    return V.utc(t).strftime("%Y%m%dT%H%M%SZ")


# --------------------------------------------------------------- budget

def limits(job, environ=None):
    env = os.environ if environ is None else environ
    out = dict(DEFAULT_LIMITS[job])
    names = {"live": {"api_football": "V51_DAILY_REQUESTS", "goal_api": "GOAL_API_DAILY_REQUEST_LIMIT"},
             "research": {"api_football": "V51_RESEARCH_REQUESTS", "goal_api": "V51_RESEARCH_GOAL_REQUESTS"}}
    for provider, name in names[job].items():
        try:
            out[provider] = max(0, min(MAX_LIMIT, int(env.get(name) or out[provider])))
        except (TypeError, ValueError):
            pass
    return out


class Ledger:
    """Per-UTC-day request counts, error kinds and pauses for one job."""

    def __init__(self, root, now, job, limit):
        self.now = V.utc(now)
        self.path = base(root) / f"requests_{job}" / (self.now.date().isoformat() + ".json")
        saved = _read(self.path, {}) or {}
        self.counts = dict(saved.get("counts") or {})
        self.errors = dict(saved.get("errors") or {})
        self.paused = dict(saved.get("paused_until") or {})
        self.limit = dict(limit)

    def blocked(self, provider):
        until = self.paused.get(provider)
        return bool(until) and V.utc(until) > self.now

    def take(self, provider):
        if self.blocked(provider) or self.counts.get(provider, 0) >= self.limit.get(provider, 0):
            return False
        self.counts[provider] = self.counts.get(provider, 0) + 1
        return True

    def error(self, provider, kind, keys=None, pause=False):
        bucket = self.errors.setdefault(provider, {})
        label = kind + (":" + ",".join(sorted(keys)) if keys else "")
        bucket[label] = bucket.get(label, 0) + 1
        if pause:
            self.paused[provider] = (self.now + QUOTA_PAUSE).isoformat()

    def resume(self, provider):
        self.paused.pop(provider, None)

    def used(self, provider):
        return self.counts.get(provider, 0)

    def save(self):
        _write(self.path, {"counts": self.counts, "limits": self.limit, "errors": self.errors,
                           "paused_until": self.paused})

    def summary(self):
        return {"counts": dict(self.counts), "limits": dict(self.limit), "errors": dict(self.errors),
                "paused_until": dict(self.paused)}


class ApiFootball:
    """API-Football through the app's cached client, counted by the ledger."""

    PROVIDER = "api_football"

    def __init__(self, key, ledger, request=None, max_calls=None, min_interval=0.0):
        self.key, self.ledger = key, ledger
        if request is None:
            from api_football import _request as request
        self.request = request
        self.calls = 0
        self.max_calls = max_calls          # per run, so one cycle never holds up the live loop
        self.min_interval = min_interval    # seconds between requests (per-minute rate limit)
        self._last = 0.0

    @property
    def ready(self):
        return (bool(self.key) and not self.ledger.blocked(self.PROVIDER)
                and (self.max_calls is None or self.calls < self.max_calls))

    def get(self, endpoint, params, max_age=600):
        if not self.ready or not self.ledger.take(self.PROVIDER):
            return None
        self.calls += 1
        if self.min_interval:
            import time
            wait = self._last + self.min_interval - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
        try:
            envelope = self.request(self.key, endpoint, params, with_metadata=True,
                                    max_cache_age_seconds=max_age)
            data = envelope["data"] if isinstance(envelope, dict) and "data" in envelope else envelope
            return data if isinstance(data, list) else []
        except Exception as exc:  # noqa: BLE001  provider faults are recorded, never fatal
            name = type(exc).__name__
            self.ledger.error(self.PROVIDER, name, getattr(exc, "error_keys", None),
                              pause=name == "ProviderQuotaError")
            return None


def account_status(api):
    """API-Football plan and today's account-wide usage (the /status call costs no quota).

    Other workflows share the key, so V51 checks the whole account, not only
    its own counts, before spending requests.
    """
    if api is None or not api.key:
        return None
    try:
        env = api.request(api.key, "/status", {}, with_metadata=True, max_cache_age_seconds=300)
        data = env["data"] if isinstance(env, dict) and "data" in env else env
        if isinstance(data, list):
            data = data[0] if data else {}
        req, sub = data.get("requests") or {}, data.get("subscription") or {}
        return {"plan": sub.get("plan"), "active": sub.get("active"), "end": sub.get("end"),
                "used_today": req.get("current"), "limit_day": req.get("limit_day")}
    except Exception as exc:  # noqa: BLE001
        return {"error": type(exc).__name__}


def headroom(status, share):
    """False once the account has used ``share`` of its daily allowance (unknown = allowed)."""
    try:
        return float(status["used_today"]) < share * float(status["limit_day"])
    except (TypeError, KeyError, ValueError):
        return True


class GoalApi:
    """GOAL API (goal-api.com): Bearer key, GET only, {success, data} envelope."""

    PROVIDER = "goal_api"

    def __init__(self, key, ledger, enabled=True, session=None):
        self.key, self.ledger = (key or "").strip(), ledger
        self.enabled = bool(enabled) and bool(self.key)
        if session is None:
            import requests as session
        self.http = session
        self.calls = 0

    @property
    def ready(self):
        return self.enabled and not self.ledger.blocked(self.PROVIDER)

    def get(self, path, params=None):
        if not self.ready or not self.ledger.take(self.PROVIDER):
            return None
        self.calls += 1
        try:
            resp = self.http.get(GOAL_BASE + path, params=params or {}, timeout=20,
                                 headers={"Authorization": "Bearer " + self.key, "Accept": "application/json"})
            status = getattr(resp, "status_code", 0)
            if status == 429:
                self.ledger.error(self.PROVIDER, "rate_limited", pause=True)
                return None
            if status in (401, 403):
                self.ledger.error(self.PROVIDER, f"http_{status}", pause=True)
                return None
            if status == 402:
                self.ledger.error(self.PROVIDER, "plan_upgrade_required:" + path.split("/")[1])
                return None
            if status == 404:
                return {}
            if status != 200:
                self.ledger.error(self.PROVIDER, f"http_{status}")
                return None
            body = resp.json()
            if not isinstance(body, dict) or body.get("success") is False:
                self.ledger.error(self.PROVIDER, "unsuccessful")
                return None
            return body
        except Exception as exc:  # noqa: BLE001
            self.ledger.error(self.PROVIDER, type(exc).__name__)
            return None


# --------------------------------------------------------------- compact data

def compact_fixture(item):
    """API-Football fixture -> [id, kickoff, home_id, away_id, hg, ag, league_id] (finished only)."""
    try:
        fx, teams = item.get("fixture") or {}, item.get("teams") or {}
        if (fx.get("status") or {}).get("short") not in FINISHED:
            return None
        full = (item.get("score") or {}).get("fulltime") or {}
        goals = item.get("goals") or {}
        hg = full.get("home") if full.get("home") is not None else goals.get("home")
        ag = full.get("away") if full.get("away") is not None else goals.get("away")
        if type(hg) is not int or type(ag) is not int:
            return None
        return [str(fx["id"]), V.utc(fx["date"]).isoformat(), str(teams["home"]["id"]),
                str(teams["away"]["id"]), hg, ag, (item.get("league") or {}).get("id")]
    except (KeyError, TypeError, AttributeError, *V.BAD):
        return None


def game_dict(row):
    fid, ko, hid, aid, hg, ag, lid = row
    return {"fixture_id": fid, "kickoff_utc": ko, "home_id": hid, "away_id": aid, "hg": hg, "ag": ag,
            "league_id": lid}


def _names(items):
    out = {}
    for item in items or ():
        for side in ("home", "away"):
            t = ((item.get("teams") or {}).get(side) or {}) if isinstance(item, dict) else {}
            if t.get("id") is not None and t.get("name"):
                out[str(t["id"])] = t["name"]
    return out


# --------------------------------------------------------------- caches

def _cache_dirs(root):
    b = base(root)
    return b / "cache_live", b / "cache_research"


def cached(root, key):
    """Freshest cached list for ``key`` from either job's folder."""
    best = None
    for folder in _cache_dirs(root):
        rec = _read(folder / f"{key}.json")
        if rec and (best is None or rec.get("fetched_at_utc", "") > best.get("fetched_at_utc", "")):
            best = rec
    return best


def finished_season(season, now):
    """True once no more games of this season label can be played (calendar or European season)."""
    now = V.utc(now)
    return int(season) <= now.year - 2 or (int(season) == now.year - 1 and now.month >= 8)


def _fresh(rec, now, kickoff, finished, refresh=CURRENT_REFRESH):
    """A cached list answers the question if it is complete enough for this kickoff."""
    if not rec:
        return False
    fetched = V.utc(rec["fetched_at_utc"])
    if finished:
        return True
    if V.utc(kickoff) <= V.utc(now):
        return fetched >= V.utc(kickoff)          # research: must include every game before kickoff
    return V.utc(now) - fetched < refresh         # live: refreshed every few hours


def fixture_list(root, api, job, key, params, *, now, kickoff, finished=False, refresh=CURRENT_REFRESH):
    """Cached API-Football fixture list (team season, league season or head-to-head)."""
    rec = cached(root, key)
    if _fresh(rec, now, kickoff, finished, refresh):
        return rec, False
    if api is None or not api.ready:
        return rec, False
    data = api.get("/fixtures/headtohead" if "h2h" in params else "/fixtures", params,
                   max_age=86400 if finished else 600)
    if data is None:
        return rec, False
    games = [g for g in (compact_fixture(i) for i in data) if g]
    out = {"key": key, "params": params, "fetched_at_utc": V.utc(now).isoformat(), "games": games,
           "names": _names(data), "answer_rows": len(data)}
    _write(_cache_dirs(root)[0 if job == "live" else 1] / f"{key}.json", out)
    return out, True


def seasons_for(kickoff, n=3):
    year = V.utc(kickoff).year
    return [year - i for i in range(n)]


def team_history(root, api, job, team_id, kickoff, now):
    """A team's finished games in all competitions over three seasons."""
    games, names, fetched = {}, {}, 0
    for season in seasons_for(kickoff):
        rec, new = fixture_list(root, api, job, f"team_{team_id}_{season}",
                                {"team": int(team_id), "season": int(season)}, now=now, kickoff=kickoff,
                                finished=finished_season(season, now))
        fetched += new
        for g in (rec or {}).get("games") or ():
            games[g[0]] = g
        names.update((rec or {}).get("names") or {})
    return list(games.values()), names, fetched


def league_history(root, api, job, league_id, kickoff, now, seasons=2):
    games, fetched = {}, 0
    for season in seasons_for(kickoff, seasons):
        rec, new = fixture_list(root, api, job, f"league_{league_id}_{season}",
                                {"league": int(league_id), "season": int(season)}, now=now, kickoff=kickoff,
                                finished=finished_season(season, now))
        fetched += new
        for g in (rec or {}).get("games") or ():
            games[g[0]] = g
    return list(games.values()), fetched


def domestic_league(games, team_id):
    """The non-UEFA league a team played most often in (its domestic league)."""
    counts = {}
    for g in games:
        if team_id in (g[2], g[3]) and g[6] is not None and int(g[6]) not in UEFA:
            counts[int(g[6])] = counts.get(int(g[6]), 0) + 1
    return max(sorted(counts), key=counts.get) if counts else None


def head_to_head(root, api, job, home_id, away_id, kickoff, now):
    a, b = sorted((str(home_id), str(away_id)))
    # Every meeting the provider has (no "last" limit): at least the last five where they exist.
    rec, new = fixture_list(root, api, job, f"h2h_{a}_{b}", {"h2h": f"{a}-{b}"}, now=now,
                            kickoff=kickoff, refresh=H2H_REFRESH)
    return (rec or {}).get("games") or [], new


# --------------------------------------------------------------- match evidence

def _evidence_dir(root, fixture_id, job):
    return base(root) / ("evidence" if job == "live" else "evidence_research") / str(fixture_id)


def save_part(root, job, fixture_id, part, payload, seen_at):
    rec = {"fixture_id": str(fixture_id), "part": part, "seen_at_utc": V.utc(seen_at).isoformat(),
           "job": job, **payload}
    rec["record_sha256"] = V.digest(rec)
    V._once(_evidence_dir(root, fixture_id, job) / f"{part}_{_stamp(seen_at)}.json", rec)
    return rec


def latest_part(root, fixture_id, part, cutoff, *, backfilled=False):
    """Newest stored ``part`` seen before ``cutoff`` (research may also use back-filled parts)."""
    best = None
    jobs = ("live", "research") if backfilled else ("live",)
    for job in jobs:
        for path in sorted(_evidence_dir(root, fixture_id, job).glob(f"{part}_*.json")):
            rec = _read(path)
            if not rec:
                continue
            seen = V.utc(rec["seen_at_utc"])
            if job == "live" and seen > V.utc(cutoff):
                continue
            if best is None or seen > V.utc(best["seen_at_utc"]):
                best = rec
    return best


def _part_age(root, fixture_id, part, now):
    rec = latest_part(root, fixture_id, part, now)
    return None if rec is None else V.utc(now) - V.utc(rec["seen_at_utc"])


def parse_injuries(data, home_id, away_id):
    out = {"home": [], "away": []}
    for item in data or ():
        try:
            team = str((item.get("team") or {}).get("id"))
            player = item.get("player") or {}
        except AttributeError:
            continue
        side = "home" if team == str(home_id) else "away" if team == str(away_id) else None
        if side:
            out[side].append({"id": str(player.get("id")), "name": player.get("name"),
                              "type": player.get("type"), "reason": player.get("reason")})
    return out


def parse_lineups(data, home_id, away_id):
    out = {}
    for item in data or ():
        try:
            team = str((item.get("team") or {}).get("id"))
            xi = [((p or {}).get("player") or {}) for p in item.get("startXI") or ()]
        except AttributeError:
            continue
        side = "home" if team == str(home_id) else "away" if team == str(away_id) else None
        if side and len(xi) >= 10:
            out[side] = {"ids": [str(p.get("id")) for p in xi], "names": [p.get("name") for p in xi],
                         "formation": item.get("formation")}
    return out if len(out) == 2 else {}


def parse_prediction(data):
    try:
        pred = (data[0] or {}).get("predictions") or {}
        pct = pred.get("percent") or {}
        out = {k: M.percent(pct.get(k)) for k in ("home", "draw", "away")}
        if None in out.values() or not sum(out.values()) > 0:
            return None
        cmp_ = (data[0] or {}).get("comparison") or {}
        return {"outcome": out, "advice": pred.get("advice"), "under_over": pred.get("under_over"),
                "goals": pred.get("goals"), "comparison": {k: (v or {}) for k, v in cmp_.items()}}
    except (IndexError, TypeError, AttributeError):
        return None


def previous_fixture(games, team_id, kickoff):
    """Id of the team's most recent finished game before ``kickoff``."""
    best = None
    for g in games:
        if team_id in (g[2], g[3]) and g[1] < V.utc(kickoff).isoformat():
            if best is None or g[1] > best[1]:
                best = g
    return best[0] if best else None


def previous_xi(root, api, job, fixture_id, team_id):
    """Starting XI of ``team_id`` in a past fixture (cached for good)."""
    if not fixture_id:
        return None
    rec = cached(root, f"lineup_{fixture_id}")
    if rec is None and api is not None and api.ready:
        data = api.get("/fixtures/lineups", {"fixture": int(fixture_id)}, max_age=86400)
        if data is None:
            return None
        teams = {}
        for item in data:
            try:
                tid = str((item.get("team") or {}).get("id"))
                teams[tid] = {"ids": [str(((p or {}).get("player") or {}).get("id")) for p in item.get("startXI") or ()],
                              "names": [((p or {}).get("player") or {}).get("name") for p in item.get("startXI") or ()]}
            except AttributeError:
                continue
        rec = {"key": f"lineup_{fixture_id}", "fetched_at_utc": V.utc(api.ledger.now).isoformat(), "teams": teams}
        _write(_cache_dirs(root)[0 if job == "live" else 1] / f"lineup_{fixture_id}.json", rec)
    return ((rec or {}).get("teams") or {}).get(str(team_id))


def _norm(name):
    text = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    drop = {"fc", "cf", "sc", "afc", "ac", "as", "ssc", "club", "de", "fk", "sk", "if", "bk", "cd", "ud", "sv",
            "the", "and", "1", "04", "1909", "calcio", "real", "sporting", "football"}
    return {t for t in text.split() if t not in drop and len(t) > 1}


def same_team(a, b):
    x, y = _norm(a), _norm(b)
    if not x or not y:
        return False
    return len(x & y) / min(len(x), len(y)) >= 0.5


def changes(xi, previous):
    """Starters not in the previous starting XI (by id, or by name for GOAL API line-ups)."""
    if not xi or not previous:
        return None
    if xi.get("ids") and previous.get("ids") and all(i not in (None, "None") for i in xi["ids"]):
        return len([i for i in xi["ids"] if i not in set(previous["ids"])])
    names = [n for n in (xi.get("names") or []) if n]
    prev = previous.get("names") or []
    if len(names) < 10 or len(prev) < 10:
        return None
    return len([n for n in names if not any(same_team(n, p) for p in prev)])


# --------------------------------------------------------------- players

PLAYER_REFRESH = timedelta(hours=24)
DEFENSIVE = ("Defender", "Goalkeeper")


def _player_row(item, team_id):
    """Season totals of one player for one team (all its competitions)."""
    player = item.get("player") or {}
    out = {"id": str(player.get("id")), "name": player.get("name"), "pos": None, "minutes": 0, "goals": 0,
           "assists": 0, "apps": 0}
    for st in item.get("statistics") or ():
        if str((st.get("team") or {}).get("id")) != str(team_id):
            continue
        games, goals = st.get("games") or {}, st.get("goals") or {}
        out["pos"] = out["pos"] or games.get("position")
        out["minutes"] += int(games.get("minutes") or 0)
        out["apps"] += int(games.get("appearences") or 0)
        out["goals"] += int(goals.get("total") or 0)
        out["assists"] += int(goals.get("assists") or 0)
    return out


def team_players(root, api, team_id, kickoff, now):
    """API-Football season statistics of a team's players (cached a day; pages of 20)."""
    for season in (V.utc(kickoff).year, V.utc(kickoff).year - 1):
        key = f"players_{team_id}_{season}"
        rec = cached(root, key)
        if rec and V.utc(now) - V.utc(rec["fetched_at_utc"]) < PLAYER_REFRESH:
            if rec.get("players"):
                return rec
            continue
        if api is None or not api.ready:
            if rec and rec.get("players"):
                return rec
            continue
        players = []
        for page in (1, 2, 3, 4):
            data = api.get("/players", {"team": int(team_id), "season": int(season), "page": page}, max_age=3600)
            if data is None:
                break
            players += [_player_row(i, team_id) for i in data if isinstance(i, dict)]
            if len(data) < 20:
                break
        rec = {"key": key, "fetched_at_utc": V.utc(now).isoformat(), "season": season,
               "players": [p for p in players if p["minutes"] > 0]}
        _write(_cache_dirs(root)[0] / f"{key}.json", rec)
        if rec["players"]:
            return rec
    return None


def player_impact(players, missing_ids):
    """Share of a side's goals+assists and of its defenders'/goalkeeper's minutes that is missing."""
    if not players:
        return None
    contrib = sum(p["goals"] + p["assists"] for p in players)
    dmin = sum(p["minutes"] for p in players if p.get("pos") in DEFENSIVE)
    gone = [p for p in players if p["id"] in set(missing_ids)]
    return {"attack_share_missing": round(sum(p["goals"] + p["assists"] for p in gone) / contrib, 4) if contrib else 0.0,
            "defence_share_missing": round(sum(p["minutes"] for p in gone if p.get("pos") in DEFENSIVE) / dmin, 4)
            if dmin else 0.0,
            "missing_players": [{"name": p["name"], "pos": p.get("pos"), "minutes": p["minutes"],
                                 "goals": p["goals"], "assists": p["assists"]}
                                for p in sorted(gone, key=lambda p: -p["minutes"])][:12]}


def regulars(players, n=14):
    return [p["id"] for p in sorted(players or [], key=lambda p: -p["minutes"])[:n]]


def compact_events(data):
    out = []
    for e in data or ():
        try:
            out.append({"minute": (e.get("time") or {}).get("elapsed"), "team": str((e.get("team") or {}).get("id")),
                        "type": e.get("type"), "detail": e.get("detail")})
        except AttributeError:
            continue
    return out


# --------------------------------------------------------------- GOAL API

def _walk(obj, depth=0):
    if depth > 6:
        return
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from _walk(v, depth + 1)
    elif isinstance(obj, list):
        for v in obj[:50]:
            yield from _walk(v, depth + 1)


def _team_name(item, side):
    for key in (f"{side}Team", f"{side}_team", side, f"{side}TeamName"):
        v = item.get(key)
        if isinstance(v, dict) and v.get("name"):
            return v.get("name"), v.get("id")
        if isinstance(v, str) and v:
            return v, item.get(f"{side}TeamId")
    return None, None


def _kickoff(item):
    for key in ("utcDate", "date", "matchDate", "startTime", "kickoff", "kickoffUtc", "dateTime", "time"):
        v = item.get(key)
        if v:
            try:
                return V.utc(str(v))
            except V.BAD:
                continue
    return None


def goal_fixtures(root, goal, day, now):
    key = f"goal_fixtures_{day}"
    rec = cached(root, key)
    if rec and V.utc(now) - V.utc(rec["fetched_at_utc"]) < GOAL_REFRESH:
        return rec.get("items") or []
    if goal is None or not goal.ready:
        return (rec or {}).get("items") or []
    items = []
    for offset in (0, 100, 200):
        body = goal.get(f"/fixtures/date/{day}", {"limit": 100, "offset": offset})
        if not body:
            break
        data = body.get("data") or []
        for it in data if isinstance(data, list) else []:
            home, hid = _team_name(it, "home")
            away, aid = _team_name(it, "away")
            ko = _kickoff(it)
            if home and away:
                items.append({"id": str(it.get("id") or it.get("fixtureId") or it.get("matchApiId")),
                              "home": home, "away": away, "home_id": str(hid) if hid is not None else None,
                              "away_id": str(aid) if aid is not None else None,
                              "kickoff_utc": ko.isoformat() if ko else None})
        if not ((body.get("pagination") or {}).get("hasMore")):
            break
    _write(_cache_dirs(root)[0] / f"{key}.json", {"key": key, "fetched_at_utc": V.utc(now).isoformat(),
                                                  "items": items})
    return items


def goal_match(items, fixture):
    ko = V.utc(fixture["kickoff_utc"])
    for it in items:
        if not (same_team(it["home"], fixture["home_team"]) and same_team(it["away"], fixture["away_team"])):
            continue
        if it.get("kickoff_utc") and abs(V.utc(it["kickoff_utc"]) - ko) > timedelta(hours=3):
            continue
        return it
    return None


def goal_outcome(body):
    """Home/draw/away chances anywhere in a GOAL API prediction body, if it has them."""
    for d in _walk(body):
        low = {str(k).lower(): v for k, v in d.items()}
        for keys in (("home", "draw", "away"), ("homewin", "draw", "awaywin"),
                     ("homewinprobability", "drawprobability", "awaywinprobability"),
                     ("home_win", "draw", "away_win"), ("homepercent", "drawpercent", "awaypercent")):
            if all(k in low for k in keys):
                vals = [M.percent(low[k]) for k in keys]
                if None not in vals and 0.8 <= sum(vals) <= 1.2:
                    s = sum(vals)
                    return {"home": vals[0] / s, "draw": vals[1] / s, "away": vals[2] / s}
    return None


def goal_lineups(body):
    """Starting XI names for both sides anywhere in a GOAL API line-ups body."""
    sides = {}
    for d in _walk(body):
        for side in ("home", "away"):
            for key in (f"{side}StartXI", f"{side}Lineup", f"{side}_lineup", f"{side}Starting"):
                v = d.get(key)
                if isinstance(v, list) and len(v) >= 10:
                    names = []
                    for p in v:
                        if isinstance(p, dict):
                            names.append(p.get("name") or p.get("playerName") or (p.get("player") or {}).get("name"))
                        elif isinstance(p, str):
                            names.append(p)
                    if len([n for n in names if n]) >= 10:
                        sides.setdefault(side, {"names": [n for n in names if n][:11]})
    return sides if len(sides) == 2 else {}


def _trim(obj, limit=20000):
    text = json.dumps(obj, sort_keys=True, default=str)
    return json.loads(text) if len(text) <= limit else {"truncated": True, "preview": text[:limit]}


# --------------------------------------------------------------- collection

def collect_leg(root, fixture, now, *, api=None, goal=None, job="live", with_lineups=True,
                with_prediction=True, league_id=None, team_histories=True):
    """Fetch what is missing or stale for one match. Returns a short report."""
    now = V.utc(now)
    kickoff = V.utc(fixture["kickoff_utc"])
    fid = str(fixture["fixture_id"])
    hid, aid = str(fixture["home_team_id"]), str(fixture["away_team_id"])
    lead = kickoff - now
    report = {"fixture_id": fid, "new_lists": 0, "new_parts": []}
    # 1) Histories: both teams (three seasons, all competitions) and the leagues around them.
    if team_histories:
        hg, _, n1 = team_history(root, api, job, hid, kickoff, now)
        ag, _, n2 = team_history(root, api, job, aid, kickoff, now)
    else:   # research on smaller leagues: the league's own fixture lists stand in (fewer requests)
        hg, n1 = league_history(root, api, job, league_id, kickoff, now) if league_id is not None else ([], 0)
        ag, n2 = hg, 0
    report["new_lists"] += n1 + n2
    leagues = set()
    if league_id is not None:
        leagues.add(int(league_id))
    for games, team in ((hg, hid), (ag, aid)):
        d = domestic_league(games, team)
        if d is not None:
            leagues.add(d)
    for lid in sorted(leagues):
        _, n = league_history(root, api, job, lid, kickoff, now)
        report["new_lists"] += n
    _, n = head_to_head(root, api, job, hid, aid, kickoff, now)
    report["new_lists"] += n
    # 2) Previous starting XIs (for line-up changes).
    for games, team in ((hg, hid), (ag, aid)):
        previous_xi(root, api, job, previous_fixture(games, team, kickoff), team)
    if job != "live":
        # Research back-fill of a played match: its injury list and line-ups, once.
        for part, endpoint, parse in (("injuries", "/injuries", lambda d: {"teams": parse_injuries(d, hid, aid),
                                                                              "rows": len(d)}),
                                      ("lineups", "/fixtures/lineups",
                                       lambda d: {"teams": parse_lineups(d, hid, aid), "source": "api_football"})):
            if latest_part(root, fid, part, now, backfilled=True) is None and api is not None and api.ready:
                data = api.get(endpoint, {"fixture": int(fid)}, max_age=86400)
                if data is not None:
                    save_part(root, job, fid, part, {**parse(data), "backfilled": True}, now)
                    report["new_parts"].append(part)
        return report
    if lead <= timedelta(0):
        return report
    # 3) Injuries and suspensions.
    age = _part_age(root, fid, "injuries", now)
    due = INJURY_REFRESH_LATE if lead <= timedelta(hours=3) else INJURY_REFRESH
    if (age is None or age >= due) and api is not None and api.ready:
        data = api.get("/injuries", {"fixture": int(fid)}, max_age=900)
        if data is not None:
            save_part(root, job, fid, "injuries", {"teams": parse_injuries(data, hid, aid), "rows": len(data)}, now)
            report["new_parts"].append("injuries")
    # 3b) Player season statistics, frozen into the match evidence (so research never
    #     sees totals from after the match).
    if latest_part(root, fid, "players", now) is None or (
            _part_age(root, fid, "players", now) or timedelta(0)) >= PLAYER_REFRESH:
        snap = {}
        for side, team in (("home", hid), ("away", aid)):
            rec = team_players(root, api, team, kickoff, now)
            if rec:
                snap[side] = {"season": rec["season"], "fetched_at_utc": rec["fetched_at_utc"],
                              "players": rec["players"]}
        if len(snap) == 2:
            save_part(root, job, fid, "players", {"teams": snap}, now)
            report["new_parts"].append("players")
    # 4) API-Football's own prediction.
    if with_prediction:
        age = _part_age(root, fid, "prediction", now)
        if (age is None or age >= PREDICTION_REFRESH) and api is not None and api.ready:
            data = api.get("/predictions", {"fixture": int(fid)}, max_age=3600)
            if data is not None:
                save_part(root, job, fid, "prediction", {"prediction": parse_prediction(data)}, now)
                report["new_parts"].append("prediction")
    # 5) Confirmed line-ups, from 90 minutes before kickoff until found.
    have_lineups = latest_part(root, fid, "lineups", now)
    found = bool(have_lineups and (have_lineups.get("teams") or {}))
    if with_lineups and lead <= LINEUP_FROM and not found:
        age = _part_age(root, fid, "lineups", now)
        if (age is None or age >= LINEUP_RETRY) and api is not None and api.ready:
            data = api.get("/fixtures/lineups", {"fixture": int(fid)}, max_age=300)
            if data is not None:
                teams = parse_lineups(data, hid, aid)
                save_part(root, job, fid, "lineups", {"teams": teams, "source": "api_football"}, now)
                report["new_parts"].append("lineups")
                found = bool(teams)
    # 6) GOAL API: prediction, head-to-head stats and (if API-Football has none) line-ups.
    if goal is not None and goal.ready:
        rec = latest_part(root, fid, "goal_api", now)
        due = rec is None or now - V.utc(rec["seen_at_utc"]) >= GOAL_REFRESH or (
            lead <= LINEUP_FROM and not found and not (rec.get("lineups") or {})
            and now - V.utc(rec["seen_at_utc"]) >= LINEUP_RETRY)
        if due:
            match = goal_match(goal_fixtures(root, goal, kickoff.date().isoformat(), now), fixture)
            payload = {"matched": bool(match), "goal_fixture": match}
            if match and match.get("id") not in (None, "None"):
                pred = goal.get(f"/fixtures/{match['id']}/predictions")
                payload["prediction_raw"] = _trim(pred) if pred else None
                payload["prediction"] = goal_outcome(pred) if pred else None
                if lead <= LINEUP_FROM:
                    lu = goal.get(f"/fixtures/{match['id']}/lineups")
                    payload["lineups_raw"] = _trim(lu, 8000) if lu else None
                    payload["lineups"] = goal_lineups(lu) if lu else {}
                if match.get("home_id") and match.get("away_id") and rec is None:
                    h2h = goal.get(f"/h2h/{match['home_id']}/{match['away_id']}/stats")
                    payload["h2h_stats"] = _trim(h2h, 8000) if h2h else None
            save_part(root, job, fid, "goal_api", payload, now)
            report["new_parts"].append("goal_api")
    return report


def match_events(root, api, fixture_id, now):
    """Goals, cards and substitutions of a finished match (for the failure investigation)."""
    if latest_part(root, fixture_id, "events", now) is not None or api is None or not api.ready:
        return False
    data = api.get("/fixtures/events", {"fixture": int(fixture_id)}, max_age=3600)
    if not data:
        return False
    save_part(root, "live", fixture_id, "events", {"events": compact_events(data)}, now)
    return True


def refresh_odds(root, api, fixture, now):
    """Fresh correct-score prices for a leg just before the V51 lock (stored like V47's own)."""
    if api is None or not api.ready:
        return False
    out = Path(root) / V.OUT_NAME
    last = V._last_capture(out, fixture["fixture_id"])
    if last is not None and V.utc(now) - last < timedelta(minutes=10):
        return False
    data = api.get("/odds", {"fixture": int(fixture["fixture_id"])}, max_age=300)
    if not data:
        return False
    query = {"fixture": int(fixture["fixture_id"])}
    return bool(V._save_quotes(out, fixture, data, V.utc(now), V.utc(now).isoformat(), "late", query))


# --------------------------------------------------------------- reading evidence

def evidence(root, fixture, cutoff, *, league_id=None, backfilled=False):
    """Everything known about a match before ``cutoff`` (no requests)."""
    kickoff = V.utc(fixture["kickoff_utc"])
    fid = str(fixture["fixture_id"])
    hid, aid = str(fixture["home_team_id"]), str(fixture["away_team_id"])
    games, names = {}, {}
    team_counts = {}
    for team in (hid, aid):
        n = 0
        for season in seasons_for(kickoff):
            rec = cached(root, f"team_{team}_{season}")
            for g in (rec or {}).get("games") or ():
                if g[1] < kickoff.isoformat():
                    games[g[0]] = g
                    n += 1
            names.update((rec or {}).get("names") or {})
        team_counts[team] = n
    leagues = set()
    if league_id is not None:
        leagues.add(int(league_id))
    for team in (hid, aid):
        d = domestic_league(list(games.values()), team)
        if d is not None:
            leagues.add(d)
    league_games = 0
    for lid in sorted(leagues):
        for season in seasons_for(kickoff, 2):
            rec = cached(root, f"league_{lid}_{season}")
            for g in (rec or {}).get("games") or ():
                if g[1] < kickoff.isoformat():
                    if g[0] not in games:
                        league_games += 1
                    games[g[0]] = g
    a, b = sorted((hid, aid))
    h2h = [g for g in ((cached(root, f"h2h_{a}_{b}") or {}).get("games") or ()) if g[1] < kickoff.isoformat()]
    all_games = list(games.values())
    prev = {}
    for team, side in ((hid, "home"), (aid, "away")):
        prev[side] = (cached(root, f"lineup_{previous_fixture(all_games, team, kickoff)}") or {}).get(
            "teams", {}).get(team)
    inj = latest_part(root, fid, "injuries", cutoff, backfilled=backfilled)
    lu = latest_part(root, fid, "lineups", cutoff, backfilled=backfilled)
    pred = latest_part(root, fid, "prediction", cutoff)
    goal = latest_part(root, fid, "goal_api", cutoff)
    squad = latest_part(root, fid, "players", cutoff)
    xi = (lu or {}).get("teams") or {}
    source = "api_football" if xi else None
    if not xi and goal and (goal.get("lineups") or {}):
        xi, source = goal["lineups"], "goal_api"
    def missing(side):
        rows = ((inj or {}).get("teams") or {}).get(side) or []
        return len([r for r in rows if str(r.get("type") or "").lower().startswith("missing")])

    def missing_ids(side):
        out = {str(r.get("id")) for r in ((inj or {}).get("teams") or {}).get(side) or []
               if str(r.get("type") or "").lower().startswith("missing")}
        lineup = xi.get(side) or {}
        team_players_ = (((squad or {}).get("teams") or {}).get(side) or {}).get("players") or []
        if lineup.get("ids"):   # regulars not in the confirmed XI count as missing too
            out |= {i for i in regulars(team_players_) if i not in set(lineup["ids"])}
        return out

    impact = {}
    if squad and (inj is not None or xi):
        for side in ("home", "away"):
            impact[side] = player_impact((((squad.get("teams") or {}).get(side)) or {}).get("players"),
                                         missing_ids(side))
    return {
        "games": [game_dict(g) for g in all_games],
        "team_games": {"home": team_counts[hid], "away": team_counts[aid]},
        "league_games": league_games,
        "leagues": sorted(leagues),
        "h2h": [game_dict(g) for g in h2h],
        "injuries": {"found": inj is not None, "home_missing": missing("home"), "away_missing": missing("away"),
                     "seen_at_utc": (inj or {}).get("seen_at_utc"),
                     "home": [r.get("name") for r in ((inj or {}).get("teams") or {}).get("home") or []][:15],
                     "away": [r.get("name") for r in ((inj or {}).get("teams") or {}).get("away") or []][:15]},
        "lineups": {"found": bool(xi), "source": source,
                    "home_changes": changes(xi.get("home"), prev.get("home")) if xi else None,
                    "away_changes": changes(xi.get("away"), prev.get("away")) if xi else None,
                    "seen_at_utc": (lu or goal or {}).get("seen_at_utc") if xi else None},
        "players": {"found": bool(impact.get("home") and impact.get("away")), **impact},
        "prediction": ((pred or {}).get("prediction") or {}).get("outcome") if pred else None,
        "prediction_detail": (pred or {}).get("prediction"),
        "goal_api": {"checked": goal is not None, "matched": bool((goal or {}).get("matched")),
                     "prediction": (goal or {}).get("prediction")},
        "names": {k: names.get(k) for k in (hid, aid)},
    }
