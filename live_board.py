"""Live, unofficial scores for the website's games while they are being played.

Owner's request (12 Dec 2026): show the live score of games in progress, and
show it when a game that is live is opened.

Rules
=====
* Source: API-Football ``/fixtures?live=all``, joined on API-Football fixture
  ids only (the ids every ZicZac prediction is stored under). One request
  answers every live game. The provider renews its live scores every 15 seconds,
  so the website asks every 15 seconds (owner, 26 Dec 2026: "no delay"), shared by
  every visitor, and only while a shown game is inside its live window and someone
  has the page open.
* Bounded: at most ``DAILY_CAP`` requests per UTC day from the website. After
  ``FAST_REQUESTS`` of them it asks once a minute, and it stops while the account has
  fewer than ``KEEP_FOR_PICKS`` left, because prices and results use the same
  allowance. An error backs off (one, two, four ... minutes, at most 15).
* Unofficial: a live score is shown, never stored in a prediction record and
  never used to grade anything. Results still count only when verified.
* A game that drops out of the live list is asked for by its id once, so full time
  shows at once with the provider's own final. Without an answer it keeps its last
  seen score marked "finished, awaiting verified result" until the verified result
  replaces it.
"""
from datetime import datetime, timedelta, timezone
import os
import threading

ROOT = "https://v3.football.api-sports.io"
LIVE = {"1H", "HT", "2H", "ET", "BT", "P", "INT", "LIVE", "SUSP"}
FINAL = {"FT", "AET", "PEN"}
BEFORE = timedelta(minutes=10)        # a kick-off can come early in the provider's clock
AFTER = timedelta(hours=3)            # extra time, penalties and stoppages
CACHE_SECONDS = 15
SLOW_SECONDS = 60
FAST_REQUESTS = 1200                  # five hours of live football at full speed
DAILY_CAP = 2000
KEEP_FOR_PICKS = 700                  # of the account's daily allowance
MAX_AGE = 5 * 60                      # an older live score is not shown as live
IDS = 20                              # the provider's limit for one request by id
MAX_BACKOFF = 15 * 60

_LOCK = threading.Lock()
_STATE = {"at": None, "scores": {}, "seen": {}, "day": None, "count": 0, "fail": 0, "until": 0.0, "left": None, "ok": 0.0}
_KEY = {"value": None}


def set_key(key):
    """The website passes the API-Football key it reads from its secrets (never logged)."""
    if key:
        _KEY["value"] = str(key).strip()


def api_key(environ=None):
    env = os.environ if environ is None else environ
    return _KEY["value"] or (env.get("API_FOOTBALL_KEY") or "").strip() or None


def in_window(kickoff, now):
    return kickoff - BEFORE <= now <= kickoff + AFTER


def label(short, elapsed, extra=None):
    if short == "HT":
        return "HT"
    if short in ("BT", "P"):
        return "ET break" if short == "BT" else "Penalties"
    if short in ("SUSP", "INT"):
        return "Suspended" if short == "SUSP" else "Interrupted"
    if elapsed is None:
        return "Live"
    return f"{elapsed}+{extra}'" if extra else f"{elapsed}'"


def parse(response):
    """/fixtures?live=all answer -> {fixture id: live entry}."""
    out = {}
    for match in response or ():
        try:
            fx = match.get("fixture") or {}
            status = fx.get("status") or {}
            short = status.get("short") or ""
            goals = match.get("goals") or {}
            home, away = goals.get("home"), goals.get("away")
            if short not in LIVE | FINAL or home is None or away is None:
                continue
            out[str(fx.get("id"))] = {
                "score": f"{int(home)}-{int(away)}", "status": short,
                "minute": status.get("elapsed"),
                "label": "FT" if short in FINAL else label(short, status.get("elapsed"), status.get("extra")),
                "finished": short in FINAL}
        except (AttributeError, TypeError, ValueError):
            continue
    return out


def _request(key, params=None):
    import requests
    r = requests.get(ROOT + "/fixtures", params=params or {"live": "all"}, headers={"x-apisports-key": key}, timeout=(4, 8))
    r.raise_for_status()
    try:
        _STATE["left"] = int(r.headers["x-ratelimit-requests-remaining"])
    except (KeyError, TypeError, ValueError):
        _STATE["left"] = None
    body = r.json()
    if body.get("errors"):
        raise RuntimeError("provider_error")
    return body.get("response") or []


def _by_id(key, ids):
    return _request(key, {"ids": "-".join(ids)})


def status(games, now=None, *, key=None, clock=None):
    """Why live scores are missing while a shown game is being played, or None when they are not."""
    import time
    now = now or datetime.now(timezone.utc)
    if not any(g.get("ko") and _utc(g["ko"]) <= now <= _utc(g["ko"]) + AFTER for g in games):
        return None
    if not (key or api_key()):
        return "no_key"
    with _LOCK:
        if _STATE["day"] == now.date().isoformat() and (
                _STATE["count"] >= DAILY_CAP or _STATE["left"] is not None and _STATE["left"] < KEEP_FOR_PICKS):
            return "allowance"
        return "provider" if _STATE["fail"] and (clock or time.time)() < _STATE["until"] else None


def scores(games, now=None, *, key=None, fetch=None, clock=None, fetch_ids=None):
    """Live entries for the given games ({id, ko}) that are inside their live window.

    ``fetch(key)``, ``fetch_ids(key, ids)`` and ``clock()`` are for tests. Returns {fixture id: entry}; empty when
    no shown game is live, when there is no key, or when the provider is backing off.
    """
    import time
    now = now or datetime.now(timezone.utc)
    t = (clock or time.time)()
    wanted = {str(g["id"]) for g in games if g.get("ko") and in_window(_utc(g["ko"]), now)}
    if not wanted:
        return {}
    key = key or api_key()
    fetch_ids = fetch_ids or (_by_id if fetch is None else None)
    fetch = fetch or _request
    with _LOCK:
        day = now.date().isoformat()
        if _STATE["day"] != day:
            _STATE.update(day=day, count=0, left=None)
        wait = CACHE_SECONDS if _STATE["count"] < FAST_REQUESTS else SLOW_SECONDS
        fresh = _STATE["at"] is not None and t - _STATE["at"] < wait
        can = (key and not fresh and t >= _STATE["until"] and _STATE["count"] < DAILY_CAP
               and not (_STATE["left"] is not None and _STATE["left"] < KEEP_FOR_PICKS))
        if can:
            _STATE["count"] += 1
            _STATE["at"] = t
    if can:
        try:
            got = parse(fetch(key))
            with _LOCK:
                gone = sorted(fid for fid in wanted if fid not in got and fid in _STATE["seen"]
                              and not _STATE["seen"][fid]["finished"])[:IDS]
                if gone and fetch_ids:
                    _STATE["count"] += 1
            if gone and fetch_ids:
                try:
                    got.update({fid: x for fid, x in parse(fetch_ids(key, gone)).items() if fid in gone})
                except Exception:  # noqa: BLE001  not known to be over: keep the last seen entry and ask again,
                    # but only while the provider itself reported it in the last minutes.
                    got.update({fid: _STATE["seen"][fid] for fid in gone if t - _STATE["seen"][fid]["heard"] <= MAX_AGE})
            with _LOCK:
                _STATE["scores"], _STATE["ok"] = got, t
                _STATE["fail"] = 0
                for fid, entry in got.items():
                    _STATE["seen"][fid] = {"heard": t, **entry, "seen_at": now.isoformat()}
        except Exception:  # noqa: BLE001  the page keeps working without live scores
            with _LOCK:
                _STATE["fail"] += 1
                _STATE["until"] = t + min(60 * 2 ** (_STATE["fail"] - 1), MAX_BACKOFF)
    with _LOCK:
        current, seen = dict(_STATE["scores"]), dict(_STATE["seen"])
        if t - _STATE["ok"] > MAX_AGE:   # never an hour-old minute under the word "live"
            current = {}
            seen = {fid: x for fid, x in seen.items() if x["finished"]}
    out = {}
    for fid in wanted:
        if fid in current:
            out[fid] = current[fid]
        elif fid in seen:   # dropped out of the live list: last seen score, awaiting verification
            out[fid] = dict(seen[fid], label="FT", finished=True, last_seen=True)
    return out


def still_possible(pick, live_score):
    """Can a predicted score still happen from the current live score? (Goals never go down.)"""
    try:
        ph, pa = map(int, str(pick).split("-"))
        lh, la = map(int, str(live_score).split("-"))
    except (TypeError, ValueError):
        return None
    return ph >= lh and pa >= la


def _utc(value):
    dt = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def reset():
    """Forget everything (tests)."""
    with _LOCK:
        _STATE.update(at=None, scores={}, seen={}, day=None, count=0, fail=0, until=0.0, left=None, ok=0.0)
