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
import math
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
# V52.1 (owner, 13 Dec 2026: "make API-Football the main source"): GOAL API is a fallback only.
# "fallback" (default): it is asked only for confirmed line-ups, near kickoff, when API-Football
# has none; its predictions (not in the free plan) and head-to-head (API-Football has it) are no
# longer requested. "full" restores the earlier behaviour; "off" never calls it.
GOAL_MODE_ENV = "GOAL_API_MODE"
GOAL_MODES = ("fallback", "full", "off")


def goal_mode(environ=None):
    env = os.environ if environ is None else environ
    mode = str(env.get(GOAL_MODE_ENV) or "fallback").strip().lower()
    return mode if mode in GOAL_MODES else "fallback"


LINEUP_FROM = timedelta(minutes=90)
LINEUP_RETRY = timedelta(minutes=8)
GOAL_REFRESH = timedelta(hours=6)
QUOTA_PAUSE = timedelta(minutes=20)
RATE_PAUSE = timedelta(seconds=65)      # a per-minute refusal is over a minute later
MAX_PAUSE = timedelta(hours=6)          # longest exponential backoff of one provider
# A finished match's regulation score is treated as public this long after its
# kickoff when a list's receipt time cannot prove it (research reconstructions only).
RESULT_PUBLIC_AFTER = timedelta(hours=2, minutes=15)
STARTERS = 11
DEFAULT_LIMITS = {"live": {"api_football": 800, "goal_api": 100},
                  "research": {"api_football": 1500, "goal_api": 0},
                  # v5: match statistics (provider xG) of settled games' teams, 20 games per request,
                  # own budget so the history back-fill cannot starve it.
                  "stats": {"api_football": 600, "goal_api": 0}}
MAX_LIMIT = 4000
# Of the fallback provider's 100 requests a day, kept for the official pair. On 19 Dec 2026
# background matches had used all 100 by 13:33 UTC.
GOAL_RESERVE = 16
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
             "research": {"api_football": "V51_RESEARCH_REQUESTS", "goal_api": "V51_RESEARCH_GOAL_REQUESTS"},
             "stats": {"api_football": "V51_STATS_REQUESTS", "goal_api": "V51_STATS_GOAL_REQUESTS"}}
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
        self.endpoint_errors = dict(saved.get("endpoint_errors") or {})
        # v5: successes per endpoint, endpoints switched off for the rest of the UTC day
        # (the provider's plan does not include them) and how often each provider was paused.
        self.endpoint_ok = dict(saved.get("endpoint_ok") or {})
        self.unavailable = dict(saved.get("unavailable") or {})
        self.pauses = dict(saved.get("pauses") or {})
        # Refusals by cause ("per_minute", "daily", "unknown") with the first time of each, and
        # answers served from the local cache (counted here, but never sent to the provider).
        self.refusals = dict(saved.get("refusals") or {})
        self.cached = dict(saved.get("cached_answers") or {})
        # Set by the jobs: write after every request, so a job stopped by its time limit still
        # leaves an account of what it spent.
        self.autosave = False
        self.limit = dict(limit)
        # A subset of counts, never a second provider budget. Old ledgers predate discovery.
        used = saved.get("discovery_calls", 0)
        self.discovery_calls = min(self.used("api_football"), max(0, used)) if type(used) is int else 0

    def blocked(self, provider):
        until = self.paused.get(provider)
        return bool(until) and V.utc(until) > self.now

    def take(self, provider, reserve=0):
        """Count one request. ``reserve`` keeps that many of the day's requests for
        priority work (both legs' late refreshes): background work passes it."""
        if self.blocked(provider) or self.counts.get(provider, 0) >= self.limit.get(provider, 0) - reserve:
            return False
        self.counts[provider] = self.counts.get(provider, 0) + 1
        if self.autosave:
            self.save()
        return True

    def refused(self, provider, kind, at=None):
        """One refusal by its cause, with the first time it was seen this UTC day."""
        row = self.refusals.setdefault(provider, {}).setdefault(
            kind, {"count": 0, "first_at_utc": V.utc(at or self.now).isoformat()})
        row["count"] += 1

    def why_blocked(self, provider, reserve=0):
        """Reason a request would not be sent now, or None: the provider's own refusal, or
        this job's allowance (the part kept for urgent work included)."""
        if self.blocked(provider):
            kinds = self.refusals.get(provider) or {}
            return "daily_quota" if kinds.get("daily") else "provider_paused"
        if self.counts.get(provider, 0) >= self.limit.get(provider, 0) - reserve:
            return "budget_exhausted"
        return None

    def error(self, provider, kind, keys=None, pause=False, endpoint=None, quota=None):
        bucket = self.errors.setdefault(provider, {})
        label = kind + (":" + ",".join(sorted(keys)) if keys else "")
        bucket[label] = bucket.get(label, 0) + 1
        if endpoint:
            per = self.endpoint_errors.setdefault(provider, {}).setdefault(str(endpoint), {})
            per[label] = per.get(label, 0) + 1
        if quota:
            self.refused(provider, quota)
        if pause and quota == "per_minute":
            # The rest of this cycle only: the next one starts minutes later.
            self.paused[provider] = (self.now + RATE_PAUSE).isoformat()
        elif pause and quota == "daily":
            # Nothing is answered before 00:00 UTC, when the provider's day (and this ledger) renews.
            self.paused[provider] = datetime.combine(
                self.now.date() + timedelta(days=1), datetime.min.time(), tzinfo=timezone.utc).isoformat()
        elif pause:
            # Exponential backoff: 20, 40, 80 ... minutes, at most MAX_PAUSE, counted per UTC day.
            n = self.pauses.get(provider, 0)
            self.pauses[provider] = n + 1
            wait = min(QUOTA_PAUSE * (2 ** n), MAX_PAUSE)
            self.paused[provider] = (self.now + wait).isoformat()

    def success(self, provider, endpoint):
        per = self.endpoint_ok.setdefault(provider, {})
        per[str(endpoint)] = per.get(str(endpoint), 0) + 1

    def disable(self, provider, endpoint, reason):
        """Switch one endpoint off for the rest of the UTC day (circuit breaker): its
        answer says the plan does not include it, so asking again only wastes requests."""
        self.unavailable.setdefault(provider, {})[str(endpoint)] = reason

    def available(self, provider, endpoint):
        return str(endpoint) not in (self.unavailable.get(provider) or {})

    def resume(self, provider):
        self.paused.pop(provider, None)

    def used(self, provider):
        return self.counts.get(provider, 0)

    def save(self):
        _write(self.path, {"counts": self.counts, "limits": self.limit, "errors": self.errors,
                           "endpoint_errors": self.endpoint_errors, "paused_until": self.paused,
                           "endpoint_ok": self.endpoint_ok, "unavailable": self.unavailable,
                           "pauses": self.pauses,
                           **({"refusals": self.refusals} if self.refusals else {}),
                           **({"cached_answers": self.cached} if self.cached else {}),
                           **({"discovery_calls": self.discovery_calls} if self.discovery_calls else {})})

    def summary(self):
        return {"counts": dict(self.counts), "limits": dict(self.limit), "errors": dict(self.errors),
                "endpoint_errors": dict(self.endpoint_errors), "paused_until": dict(self.paused),
                "endpoint_ok": dict(self.endpoint_ok), "unavailable": dict(self.unavailable),
                "headroom": {p: self.limit.get(p, 0) - self.counts.get(p, 0) for p in self.limit}}

    def capabilities(self, provider):
        """Per endpoint: answered, failed, or not in the plan. Authentication or fixture
        matching working is NOT the same as data arriving: each endpoint is judged alone."""
        ok = self.endpoint_ok.get(provider) or {}
        bad = self.endpoint_errors.get(provider) or {}
        off = self.unavailable.get(provider) or {}
        out = {}
        for ep in sorted(set(ok) | set(bad) | set(off)):
            if ep in off:
                state = "not_in_plan"
            elif ok.get(ep) and not bad.get(ep):
                state = "working"
            elif ok.get(ep):
                state = "partly_failing"
            else:
                state = "failing"
            out[ep] = {"state": state, "answered": ok.get(ep, 0), "errors": dict(bad.get(ep) or {}),
                       **({"reason": off[ep]} if ep in off else {})}
        return out


def receipt_time(client, cycle):
    """Production sources use the time after the response. Replays supply their clock."""
    clock = getattr(client, "receipt_clock", None)
    return max(V.utc(cycle), V.utc(clock())) if callable(clock) else V.utc(cycle)


class ApiFootball:
    """API-Football through the app's cached client, counted by the ledger."""

    PROVIDER = "api_football"

    def __init__(self, key, ledger, request=None, max_calls=None, min_interval=0.0, reserve=0, cycle_reserve=0):
        self.key, self.ledger = key, ledger
        self.receipt_clock = now_utc if request is None else None
        if request is None:
            from api_football import _request as request
        self.request = request
        self.calls = 0
        self.max_calls = max_calls          # per run, so one cycle never holds up the live loop
        self.min_interval = min_interval    # seconds between requests (per-minute rate limit)
        self._last = 0.0
        # Requests kept back from background work for the pair's late refreshes:
        # ``reserve`` of the day's allowance and ``cycle_reserve`` of this run's.
        self.reserve, self.cycle_reserve = int(reserve), int(cycle_reserve)
        self.priority = False               # set by ``priority_calls`` for late refreshes
        # Only priority work may run: the shared account is nearly used up, and what is left
        # belongs to the official pair and to final results.
        self.urgent_only = False
        self.last = {}                      # how the latest request went (never its content)

    def why_not_ready(self):
        """Reason code while ``ready`` is False or the allowance is spent, else None."""
        if not self.key:
            return "no_key"
        if self.urgent_only and not self.priority:
            return "account_reserved_for_urgent_work"
        blocked = self.ledger.why_blocked(self.PROVIDER, 0 if self.priority else self.reserve)
        if blocked:
            return blocked
        return None if self.ready else "cycle_limit"

    @property
    def ready(self):
        if self.urgent_only and not self.priority:
            return False
        cap = self.max_calls if self.priority or self.max_calls is None else self.max_calls - self.cycle_reserve
        return (bool(self.key) and not self.ledger.blocked(self.PROVIDER)
                and (cap is None or self.calls < cap))

    def get(self, endpoint, params, max_age=600, *, with_metadata=False):
        why = None if self.ready else (self.why_not_ready() or "cycle_limit")
        if why or not self.ledger.take(self.PROVIDER, 0 if self.priority else self.reserve):
            self.last = {"endpoint": endpoint, "outcome": why or self.why_not_ready() or "budget_exhausted"}
            return None
        self.calls += 1
        asked = receipt_time(self, self.ledger.now)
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
            self.ledger.success(self.PROVIDER, endpoint)
            meta = (envelope.get("metadata") or {}) if isinstance(envelope, dict) else {}
            self.last = {"endpoint": endpoint, "requested_at_utc": asked.isoformat(),
                         "received_at_utc": receipt_time(self, self.ledger.now).isoformat(),
                         "cache_status": meta.get("cache_status"),
                         "cache_age_seconds": round(float(meta.get("age_seconds") or 0.0), 1),
                         "outcome": "stale_cache_after_provider_error" if meta.get("stale") else "answered"}
            if meta.get("cache_status") == "fresh_cache":
                self.ledger.cached[self.PROVIDER] = self.ledger.cached.get(self.PROVIDER, 0) + 1
            if with_metadata:
                return envelope if isinstance(envelope, dict) and isinstance(data, list) else None
            return data if isinstance(data, list) else []
        except Exception as exc:  # noqa: BLE001  provider faults are recorded, never fatal
            name = type(exc).__name__
            quota = getattr(exc, "quota_kind", "unknown") if name == "ProviderQuotaError" else None
            self.ledger.error(self.PROVIDER, name, getattr(exc, "error_keys", None),
                              pause=name == "ProviderQuotaError", endpoint=endpoint, quota=quota)
            self.last = {"endpoint": endpoint, "requested_at_utc": asked.isoformat(),
                         "received_at_utc": receipt_time(self, self.ledger.now).isoformat(),
                         "outcome": {"daily": "daily_quota", "per_minute": "rate_limited_per_minute",
                                     "unknown": "quota_refused_cause_unknown"}.get(quota)
                         or "provider_error:" + name}
            return None


def ask(api, endpoint, params, max_age):
    """(rows, how it went). Rows are None unless the provider itself answered.

    A provider error can come back as an older cached answer. For line-ups and injuries that
    used to be stored as a new empty answer, so a failure looked like "nothing published"."""
    data = api.get(endpoint, params, max_age=max_age)
    last = dict(getattr(api, "last", None) or {})
    if last.get("outcome") == "stale_cache_after_provider_error":
        data = None
    if not last:                                      # replays and simple clients
        last = {"endpoint": endpoint, "outcome": "answered" if data is not None else "no_answer"}
    return data, last


def account_status(api):
    """API-Football plan and today's account-wide usage (the /status call costs no quota).

    Other workflows share the key, so V51 checks the whole account, not only
    its own counts, before spending requests.
    """
    if api is None or not api.key:
        return None
    try:
        env = api.request(api.key, "/status", {}, with_metadata=True, max_cache_age_seconds=0)
        if isinstance(env, dict) and (env.get("metadata") or {}).get("stale"):
            return {"error": "stale_account_status"}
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


def goal_endpoint(path):
    """Endpoint family of a GOAL API path, for counting and circuit breaking.

    '/fixtures/date/2026-12-12' -> 'fixtures/date'; '/fixtures/<id>/predictions' ->
    'fixtures/predictions'; '/fixtures/<id>' -> 'fixtures/detail'; '/h2h/<a>/<b>/stats'
    -> 'h2h/stats'. (Before v5 every one of these was counted as 'fixtures', so a 403 on
    predictions could not be told apart from one on the day lists.)
    """
    parts = [p for p in str(path).split("/") if p]
    if not parts:
        return ""
    if parts[0] == "fixtures":
        if len(parts) >= 2 and parts[1] == "date":
            return "fixtures/date"
        if len(parts) >= 3:
            return "fixtures/" + parts[2]
        return "fixtures/detail" if len(parts) == 2 else "fixtures"
    if parts[0] == "h2h":
        return "h2h/" + (parts[3] if len(parts) >= 4 else "list")
    return parts[0]


def plan_refusal(status, body):
    """True when a 402/403 answer says the plan does not include this capability.

    Measured 12 Dec 2026 (scripts/v51_provider_diagnostics.py): on the free plan
    GOAL API answers /fixtures/<id>/predictions with HTTP 403 and a JSON body with
    'capability' and 'upgrade' fields, while day lists, line-ups, fixture detail and
    head-to-head stats answer 200 with the same key. Such a 403 is not an
    authentication failure and must not pause the other endpoints.
    """
    if status == 402:
        return True
    if status != 403 or not isinstance(body, dict):
        return False
    if body.get("upgrade") or body.get("capability"):
        return True
    text = " ".join(str(body.get(k) or "") for k in ("code", "error")).lower()
    return any(w in text for w in ("plan", "upgrade", "capability", "subscription"))


class GoalApi:
    """GOAL API (goal-api.com): Bearer key, GET only, {success, data} envelope."""

    PROVIDER = "goal_api"

    def __init__(self, key, ledger, enabled=True, session=None, reserve=0, max_calls=None):
        self.key, self.ledger = (key or "").strip(), ledger
        self.max_calls = max_calls      # per run, like ApiFootball
        self.reserve = int(reserve)     # of the day's requests, kept for the official pair
        self.priority = False
        self.last = {}
        self.enabled = bool(enabled) and bool(self.key)
        self.receipt_clock = now_utc if session is None else None
        if session is None:
            import requests as session
        self.http = session
        self.calls = 0

    @property
    def ready(self):
        return (self.enabled and not self.ledger.blocked(self.PROVIDER)
                and (self.max_calls is None or self.calls < self.max_calls))

    def available(self, path):
        return self.ready and self.ledger.available(self.PROVIDER, goal_endpoint(path))

    def get(self, path, params=None):
        endpoint = goal_endpoint(path)
        reserve = 0 if self.priority else self.reserve
        if not self.ready or not self.ledger.available(self.PROVIDER, endpoint):
            self.last = {"endpoint": endpoint, "outcome": "not_enabled" if not self.enabled else
                         self.ledger.why_blocked(self.PROVIDER) or
                         ("cycle_limit" if not self.ready else "not_in_plan")}
            return None          # an endpoint outside the plan costs no request
        if not self.ledger.take(self.PROVIDER, reserve):
            self.last = {"endpoint": endpoint, "outcome": "budget_exhausted"}
            return None
        self.calls += 1
        asked = receipt_time(self, self.ledger.now)
        before = dict((self.ledger.errors.get(self.PROVIDER) or {}))
        body = self._get(path, params, endpoint)
        new = [k for k, n in (self.ledger.errors.get(self.PROVIDER) or {}).items() if n != before.get(k, 0)]
        self.last = {"endpoint": endpoint, "requested_at_utc": asked.isoformat(),
                     "received_at_utc": receipt_time(self, self.ledger.now).isoformat(),
                     "outcome": "provider_error:" + new[0] if new else "answered"}
        return body

    def _get(self, path, params, endpoint):
        try:
            resp = self.http.get(GOAL_BASE + path, params=params or {}, timeout=20,
                                 headers={"Authorization": "Bearer " + self.key, "Accept": "application/json"})
            status = getattr(resp, "status_code", 0)
            if status == 429:
                self.ledger.error(self.PROVIDER, "rate_limited", pause=True, endpoint=endpoint)
                return None
            if status in (401, 402, 403):
                try:
                    body = resp.json()
                except Exception:  # noqa: BLE001  e.g. an HTML block page
                    body = None
                if plan_refusal(status, body):
                    self.ledger.error(self.PROVIDER, "plan_capability_unavailable", endpoint=endpoint)
                    self.ledger.disable(self.PROVIDER, endpoint, f"http_{status}_plan")
                    return None
                # Authentication or an edge block (no capability body): back off the whole provider.
                self.ledger.error(self.PROVIDER, f"http_{status}", pause=True, endpoint=endpoint)
                return None
            if status == 404:
                self.ledger.success(self.PROVIDER, endpoint)
                return {}
            if status != 200:
                # Server-side faults are retryable: recorded, retried next cycle; the third
                # in a UTC day pauses the provider (exponential backoff).
                self.ledger.error(self.PROVIDER, f"http_{status}", endpoint=endpoint,
                                  pause=sum((self.ledger.endpoint_errors.get(self.PROVIDER) or {})
                                            .get(endpoint, {}).values()) >= 2)
                return None
            body = resp.json()
            if not isinstance(body, dict) or body.get("success") is False:
                self.ledger.error(self.PROVIDER, "unsuccessful", endpoint=endpoint)
                return None
            self.ledger.success(self.PROVIDER, endpoint)
            return body
        except Exception as exc:  # noqa: BLE001
            self.ledger.error(self.PROVIDER, type(exc).__name__, endpoint=endpoint)
            return None


# --------------------------------------------------------------- compact data

def compact_fixture(item):
    """API-Football fixture -> [id, kickoff, home_id, away_id, hg, ag, league_id] (finished only)."""
    try:
        fx, teams = item.get("fixture") or {}, item.get("teams") or {}
        if (fx.get("status") or {}).get("short") not in FINISHED:
            return None
        status = (fx.get("status") or {}).get("short")
        full = (item.get("score") or {}).get("fulltime") or {}
        goals = item.get("goals") or {}
        hg, ag = full.get("home"), full.get("away")
        if status == "FT":
            # 90 minutes only: the total must agree with the regulation score when both exist.
            if type(hg) is not int or type(ag) is not int:
                hg, ag = goals.get("home"), goals.get("away")
            elif all(type(goals.get(k)) is int for k in ("home", "away")) and (goals["home"], goals["away"]) != (hg, ag):
                return None
        # AET / PEN: only score.fulltime is the regulation score (``goals`` adds extra time).
        if type(hg) is not int or type(ag) is not int or hg < 0 or ag < 0:
            return None
        return [str(fx["id"]), V.utc(fx["date"]).isoformat(), str(teams["home"]["id"]),
                str(teams["away"]["id"]), hg, ag, (item.get("league") or {}).get("id")]
    except (KeyError, TypeError, AttributeError, *V.BAD):
        return None


def halftime_of(item):
    """[home, away] half-time score of a finished fixture, or None."""
    try:
        ht = (item.get("score") or {}).get("halftime") or {}
        h, a = ht.get("home"), ht.get("away")
        return [h, a] if type(h) is int and type(a) is int and h >= 0 and a >= 0 else None
    except AttributeError:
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
    """Freshest cached list for ``key`` from either job's folder.

    Match statistics are the exception: the newest USABLE answer wins over a newer empty
    one (``stats_record``)."""
    if str(key).startswith("stats_"):
        return stats_record(root, str(key)[len("stats_"):])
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
    now = receipt_time(api, now)
    games = [g for g in (compact_fixture(i) for i in data) if g]
    out = {"key": key, "params": params, "fetched_at_utc": V.utc(now).isoformat(), "games": games,
           "names": _names(data), "answer_rows": len(data),
           "seen": merge_seen(rec, games, now),
           # Half-time scores (first/second-half scoring patterns); kept apart from the rows.
           "halftime": {str((i.get("fixture") or {}).get("id")): halftime_of(i) for i in data
                        if isinstance(i, dict) and halftime_of(i) is not None}}
    _write(_cache_dirs(root)[0 if job == "live" else 1] / f"{key}.json", out)
    return out, True


def merge_seen(previous, games, now):
    """First time each finished game's regulation score was received.

    A game already in the previous list keeps its earlier time (the previous
    file's ``fetched_at_utc`` proves it was received by then), so refreshing a
    list after a lock never makes older evidence look newer, and a result first
    received after a lock is never treated as known at the lock. A changed score
    counts as received again.
    """
    prev = previous or {}
    old_seen = dict(prev.get("seen") or {})
    old_rows = {g[0]: g for g in prev.get("games") or ()}
    out = {}
    for g in games:
        old = old_rows.get(g[0])
        if old is not None and list(old[4:6]) == list(g[4:6]):
            out[g[0]] = old_seen.get(g[0]) or prev.get("fetched_at_utc") or V.utc(now).isoformat()
        else:
            out[g[0]] = V.utc(now).isoformat()
    return out


def received_at(rec, game, *, reconstructed=False):
    """When ``game`` (a cached list row) was received: (time, how). None if unknown.

    Live: the per-game receipt time, or the list's fetch time for lists saved
    before receipt times were kept. Research reconstruction (``reconstructed``):
    kickoff plus RESULT_PUBLIC_AFTER when the list was fetched later than that.
    """
    seen = (rec.get("seen") or {}).get(game[0]) if rec else None
    if seen:
        return V.utc(seen), "received"
    if rec and rec.get("fetched_at_utc"):
        fetched = V.utc(rec["fetched_at_utc"])
        if not reconstructed:
            return fetched, "list_fetched"
        return min(fetched, V.utc(game[1]) + RESULT_PUBLIC_AFTER), "reconstructed"
    return None, None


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


# --------------------------------------------------------------- what the provider says it covers

COVERAGE_DIR = "league_coverage"        # write-once <receipt time>.json, only when something changed
COVERAGE_REFRESH = timedelta(hours=24)
COVERAGE_FLAGS = ("lineups", "statistics", "player_statistics", "injuries", "predictions", "odds")


def parse_league_coverage(rows):
    """/leagues?current=true -> {league id: {"season", and one True/False/None per flag}}.

    What the provider declares for the current season. A statistics flag does not say that
    expected goals are included, so xG is only ever judged by what arrived
    (``observed_statistics``)."""
    out = {}
    for row in rows or ():
        try:
            lid = str(row["league"]["id"])
            seasons = [s for s in row.get("seasons") or () if isinstance(s, dict)]
            season = next((s for s in seasons if s.get("current") is True), seasons[-1] if seasons else None)
            cov = season["coverage"]
            fx = cov.get("fixtures") or {}
            flags = (fx.get("lineups"), fx.get("statistics_fixtures"), fx.get("statistics_players"),
                     cov.get("injuries"), cov.get("predictions"), cov.get("odds"))
            if lid.isdecimal():
                out[lid] = {"season": season.get("year"),
                            **{k: v if type(v) is bool else None for k, v in zip(COVERAGE_FLAGS, flags)}}
        except (KeyError, TypeError, AttributeError):
            continue
    return out


def _coverage_files(root):
    return sorted((base(root) / COVERAGE_DIR).glob("2*.json"))


def store_league_coverage(root, rows, received):
    """Keep the directory if it differs from the last one kept. Returns the leagues read."""
    leagues = parse_league_coverage(rows)
    if not leagues:
        return 0
    received = V.utc(received)
    files = _coverage_files(root)
    old = _read(files[-1]) if files else None
    if not old or old.get("leagues") != leagues:
        V._once(base(root) / COVERAGE_DIR / f"{_stamp(received)}.json",
                {"received_at_utc": received.isoformat(), "source": "API-Football /leagues?current=true",
                 "leagues": leagues})
    _write(base(root) / COVERAGE_DIR / "checked.json", {"checked_at_utc": received.isoformat(),
                                                        "leagues": len(leagues)})
    return len(leagues)


def refresh_league_coverage(root, api, now):
    """Ask for the directory once a day (the league search usually has already)."""
    last = (_read(base(root) / COVERAGE_DIR / "checked.json") or {}).get("checked_at_utc")
    if (last and V.utc(now) - V.utc(last) < COVERAGE_REFRESH) or api is None or not api.ready:
        return 0
    rows, _ = ask(api, "/leagues", {"current": "true"}, 3600)
    return store_league_coverage(root, rows, receipt_time(api, now)) if rows else 0


_COVERAGE_MEMO = {}


def league_coverage(root, league_id, cutoff):
    """What the provider declared for this league by ``cutoff``; {} when unknown."""
    cut, limit = _stamp(cutoff), V.utc(cutoff)
    for path in reversed(_coverage_files(root)) if league_id is not None else ():
        if path.stem > cut:
            continue
        key = str(path)
        if key not in _COVERAGE_MEMO:
            rec = _read(path) or {}
            _COVERAGE_MEMO[key] = (rec.get("received_at_utc"), rec.get("leagues") or {})
        received, leagues = _COVERAGE_MEMO[key]
        if received and V.utc(received) > limit:      # the file name has whole seconds only
            continue
        return dict(leagues.get(str(league_id)) or {})
    return {}


def injury_status(rec, coverage):
    """What an injury answer supports saying. An empty list never means a fully fit squad.

    reported: at least one player listed. none_reported: the provider covers injuries in this
    league and listed nobody. feed_not_covered: the provider says it has no injury feed here.
    feed_unknown: an empty answer and no statement of coverage. not_checked: no answer."""
    if rec is None:
        return "not_checked"
    if any((rec.get("teams") or {}).get(side) for side in ("home", "away")):
        return "reported"
    if rec.get("rows"):
        return "team_mismatch"
    declared = (coverage or {}).get("injuries")
    return "none_reported" if declared is True else "feed_not_covered" if declared is False else "feed_unknown"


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
    """Newest stored ``part`` received at or before ``cutoff``.

    Research may also use back-filled parts (``backfilled``); those were
    received after the match and carry ``_reference["reconstructed"] = True``.
    Every returned part carries ``_reference``: path, hash and receipt time.
    """
    best, best_path, best_job = None, None, None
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
                best, best_path, best_job = rec, path, job
    if best is not None:
        try:
            rel = str(best_path.relative_to(Path(root)))
        except ValueError:
            rel = str(best_path)
        best = {**best, "_reference": {"part": part, "path": rel, "record_sha256": best.get("record_sha256"),
                                       "received_at_utc": best["seen_at_utc"],
                                       "reconstructed": best_job != "live" or bool(best.get("backfilled"))}}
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
        ids = [p.get("id") for p in xi]
        # Complete only: exactly eleven starters, every one with a player id, no repeats.
        if (side and len(xi) == STARTERS and all(i not in (None, "", "None") for i in ids)
                and len({str(i) for i in ids}) == STARTERS):
            out[side] = {"ids": [str(i) for i in ids], "names": [p.get("name") for p in xi],
                         "formation": item.get("formation")}
    return out if len(out) == 2 else {}


def lineup_outcome(data, home_id, away_id, coverage=None):
    """Why an answered line-up request did or did not give two confirmed elevens.

    Returns (outcome, {"home": reason, "away": reason}). Reads the same rules as
    ``parse_lineups``, which alone decides what counts as confirmed; this only explains it."""
    sides = {}
    strangers = 0
    for item in data or ():
        try:
            team = str((item.get("team") or {}).get("id"))
            xi = [((p or {}).get("player") or {}) for p in item.get("startXI") or ()]
        except AttributeError:
            continue
        side = "home" if team == str(home_id) else "away" if team == str(away_id) else None
        if side is None:
            strangers += 1
            continue
        ids = [p.get("id") for p in xi]
        known = [str(i) for i in ids if i not in (None, "", "None")]
        if not xi:
            why = "no_starters"
        elif len(set(known)) != len(known):
            why = "repeated_player_ids"
        elif len(xi) != STARTERS:
            why = "incomplete_starters"
        elif len(known) != STARTERS:
            why = "missing_player_ids"
        else:
            why = "complete"
        if sides.get(side) != "complete":
            sides[side] = why
    if parse_lineups(data, home_id, away_id):
        return "complete", sides
    if strangers:
        return "team_mismatch", sides
    if not sides:
        return ("unsupported_competition" if (coverage or {}).get("lineups") is False else "empty_response"), sides
    if len(sides) == 1:
        return "one_team_only", sides
    bad = [v for v in sides.values() if v != "complete"]
    return (bad[0] if bad else "incomplete_starters"), sides


def parse_prediction(data):
    try:
        pred = (data[0] or {}).get("predictions") or {}
        pct = pred.get("percent") or {}
        trip = M.percent_triplet([pct.get(k) for k in ("home", "draw", "away")])
        if trip is None:
            return None
        out = dict(zip(("home", "draw", "away"), trip))
        cmp_ = (data[0] or {}).get("comparison") or {}
        teams = (data[0] or {}).get("teams") or {}
        ids = [str((teams.get(s) or {}).get("id")) for s in ("home", "away")]
        return {"outcome": out, "advice": pred.get("advice"), "under_over": pred.get("under_over"),
                "goals": pred.get("goals"), "comparison": {k: (v or {}) for k, v in cmp_.items()},
                # v5: the percent split follows the advice text (e.g. 10/45/45); not calibrated.
                "kind": "advice_split",
                **({"team_ids": ids} if all(i not in ("None", "") for i in ids) else {})}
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
        rec = {"key": f"lineup_{fixture_id}", "fetched_at_utc": receipt_time(api, api.ledger.now).isoformat(), "teams": teams}
        _write(_cache_dirs(root)[0 if job == "live" else 1] / f"lineup_{fixture_id}.json", rec)
    return ((rec or {}).get("teams") or {}).get(str(team_id))


# Letters Unicode does not decompose. Dropping them turned "Nordsjælland" into "nordsjlland" and
# "Wisła Płock" into "wisa pock", so GOAL API's fixture was never found (audited 18 Dec 2026).
_LETTERS = str.maketrans({"æ": "ae", "Æ": "ae", "ø": "o", "Ø": "o", "ł": "l", "Ł": "l", "đ": "d", "Đ": "d",
                          "ð": "d", "Ð": "d", "þ": "th", "Þ": "th", "ß": "ss", "ı": "i", "œ": "oe", "Œ": "oe"})


def _norm(name):
    text = unicodedata.normalize("NFKD", str(name or "").translate(_LETTERS)).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    drop = {"fc", "cf", "sc", "afc", "ac", "as", "ssc", "club", "de", "fk", "sk", "if", "bk", "cd", "ud", "sv",
            "the", "and", "1", "04", "1909", "calcio", "real", "sporting", "football"}
    return {t for t in text.split() if t not in drop and len(t) > 1}


def same_team(a, b):
    x, y = _norm(a), _norm(b)
    if not x or not y:
        return False
    return len(x & y) / min(len(x), len(y)) >= 0.5


# One club, two spellings no rule can join (API-Football name, GOAL API name).
_TEAM_ALIASES = ({"heart midlothian", "hearts"}, {"aarhus", "agf"}, {"copenhagen", "kobenhavn"},
                 {"paris saint germain", "psg"}, {"lyon", "olympique lyonnais"})
_WOMEN_SIDE = re.compile(r"\b(w|women|ladies)\b", re.I)
_SECOND_SIDE = re.compile(r"\b(ii|iii|b|u\d\d|jong|reserves?|youth|akatemia|academy)\b", re.I)
_GENERIC = {"al", "el", "of", "city", "town", "united", "rovers", "county", "jong", "ii", "iii", "women", "ladies"}


def _club(name):
    """Distinguishing words of a club name. Articles and words many clubs share are dropped:
    "Al" alone made "Al-Fayha" match "Al Amir Dongola", and the real fixture was then
    rejected as ambiguous. A name made only of such words keeps them."""
    words = {t for t in _norm(name) if not re.fullmatch(r"u\d\d", t)}
    return (words - _GENERIC) or words


def club_similarity(a, b):
    """0-1: how surely two provider names are the same side (0 for different squads)."""
    from difflib import SequenceMatcher
    for kind in (_WOMEN_SIDE, _SECOND_SIDE):
        if bool(kind.search(str(a))) != bool(kind.search(str(b))):
            return 0.0
    x, y = _club(a), _club(b)
    if not x or not y:
        return 0.0
    if any({frozenset(x), frozenset(y)} <= {frozenset(t.split()) for t in group} for group in _TEAM_ALIASES):
        return 1.0
    shared = len(x & y) / min(len(x), len(y))
    if shared >= 0.5:
        return 0.5 + 0.5 * len(x & y) / len(x | y)
    # Transliterations: "Al-Hazm" / "Al Hazem", "Al Taawon" / "Al Taawoun".
    near = SequenceMatcher(None, " ".join(sorted(x)), " ".join(sorted(y))).ratio()
    return 0.5 * near if near >= 0.75 else 0.0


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
        for page in range(1, 9):
            data = api.get("/players", {"team": int(team_id), "season": int(season), "page": page}, max_age=3600)
            if not isinstance(data, list):
                # An interrupted request is not an empty season. Leave the
                # previous complete snapshot intact and retry next cycle.
                return None
            players += [_player_row(i, team_id) for i in data if isinstance(i, dict)]
            if len(data) < 20:
                break
        else:
            # Eight full pages do not establish that the squad is complete.
            return None
        rec = {"key": key, "fetched_at_utc": receipt_time(api, now).isoformat(), "season": season,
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


GOAL_PAGE = 100
GOAL_MAX_PAGES = 10     # 12 Dec 2026 had 823 GOAL fixtures; v4 read only the first 300


def _goal_items(body):
    items = []
    data = (body or {}).get("data") or []
    for it in data if isinstance(data, list) else []:
        home, hid = _team_name(it, "home")
        away, aid = _team_name(it, "away")
        ko = _kickoff(it)
        if home and away:
            items.append({"id": str(it.get("id") or it.get("fixtureId") or it.get("matchApiId")),
                          "home": home, "away": away, "home_id": str(hid) if hid is not None else None,
                          "away_id": str(aid) if aid is not None else None,
                          "kickoff_utc": ko.isoformat() if ko else None})
    return items


def goal_fixtures(root, goal, day, now, want=None):
    """GOAL API fixtures of one UTC day, paged until the list ends or ``want`` is found.

    v4 stopped after three pages (300 fixtures) and a big game later in the day's
    list could never be matched. Now pages continue (at most GOAL_MAX_PAGES) until
    the provider says there are no more, or the wanted fixture is in the list; a
    fresh but unfinished list is extended from where it stopped, not fetched again.
    """
    key = f"goal_fixtures_{day}"
    rec = cached(root, key)
    now = V.utc(now)
    fresh = bool(rec) and now - V.utc(rec["fetched_at_utc"]) < GOAL_REFRESH
    items = list((rec or {}).get("items") or []) if fresh else []
    complete = bool((rec or {}).get("complete")) if fresh else False

    def found(rows):
        return want is not None and goal_match(rows, want) is not None

    if fresh and (complete or want is None or found(items)):
        return items
    if goal is None or not goal.ready:
        return items or (rec or {}).get("items") or []
    total = (rec or {}).get("total") if fresh else None
    offset = len(items)
    pages = 0
    while offset < GOAL_PAGE * GOAL_MAX_PAGES:
        body = goal.get(f"/fixtures/date/{day}", {"limit": GOAL_PAGE, "offset": offset})
        if not body:
            break
        pages += 1
        page = _goal_items(body)
        items.extend(page)
        pg = body.get("pagination") or {}
        total = pg.get("total", total)
        if not pg.get("hasMore") or not page:
            complete = True
            break
        offset += GOAL_PAGE
        if found(items):
            break
    if pages:
        _write(_cache_dirs(root)[0] / f"{key}.json",
               {"key": key, "fetched_at_utc": (rec["fetched_at_utc"] if fresh else now.isoformat()),
                "extended_at_utc": now.isoformat(), "items": items, "complete": complete, "total": total})
    return items


GOAL_KICKOFF_TOLERANCE = timedelta(minutes=30)
GOAL_NAME_LEAD = 0.5      # how much better the best name match must be than the next one


def goal_match(items, fixture, *, explain=False):
    """The one GOAL API fixture that is this match, or None.

    Both team names must match on the right sides, the GOAL kickoff must be known and
    within GOAL_KICKOFF_TOLERANCE, and one fixture must be the clear best name match
    (two similar candidates, e.g. a reserve side, are ambiguous and rejected).
    """
    ko = V.utc(fixture["kickoff_utc"])
    found = {}
    for it in items:
        sides = [club_similarity(it[k], fixture[f"{k}_team"]) for k in ("home", "away")]
        if not min(sides):
            continue
        if not it.get("kickoff_utc") or abs(V.utc(it["kickoff_utc"]) - ko) > GOAL_KICKOFF_TOLERANCE:
            continue
        if it.get("id") in (None, "None", ""):
            continue
        found[str(it["id"])] = (sum(sides), it)      # overlapping pages repeat a fixture: one id is one match
    order = sorted(found.values(), key=lambda x: -x[0])
    clear = order and (len(order) == 1 or order[0][0] - order[1][0] >= GOAL_NAME_LEAD)
    match = order[0][1] if clear else None
    if explain:
        return match, ("matched" if match else "ambiguous" if found else "not_found")
    return match


def goal_outcome(body):
    """Home/draw/away chances anywhere in a GOAL API prediction body, if it has them."""
    for d in _walk(body):
        low = {str(k).lower(): v for k, v in d.items()}
        for keys in (("home", "draw", "away"), ("homewin", "draw", "awaywin"),
                     ("homewinprobability", "drawprobability", "awaywinprobability"),
                     ("home_win", "draw", "away_win"), ("homepercent", "drawpercent", "awaypercent")):
            if all(k in low for k in keys):
                vals = M.percent_triplet([low[k] for k in keys])
                if vals is not None:
                    return {"home": vals[0], "draw": vals[1], "away": vals[2]}
    return None


GOAL_XI_KEYS = ("startingLineups", "startingLineup", "startXI", "starting")


def _goal_player(p):
    """(name, GOAL API player id) of one starter; GOAL ids are never API-Football ids."""
    if isinstance(p, str):
        return p.strip() or None, None
    if not isinstance(p, dict):
        return None, None
    inner = p.get("player")
    name = p.get("lineupPlayer") or p.get("name") or p.get("playerName")
    if not name and isinstance(inner, dict):
        name = inner.get("name") or inner.get("playerName") or inner.get("fullName")
    if not name and isinstance(inner, str):
        name = inner
    pid = p.get("playerId") or (inner.get("id") if isinstance(inner, dict) else None)
    return (str(name).strip() or None) if name else None, (str(pid) if pid not in (None, "") else None)


def _goal_xi(rows, side, goal_id):
    """Eleven different starters of one side, or a reason the list is not a confirmed XI."""
    if not isinstance(rows, list) or len(rows) != STARTERS:
        return None, "not_eleven"
    names, ids = [], []
    for p in rows:
        if isinstance(p, dict):
            if p.get("team") in ("home", "away") and p["team"] != side:
                return None, "wrong_side"
            if goal_id and p.get("fixtureId") and str(p["fixtureId"]) != str(goal_id):
                return None, "wrong_fixture"
            if str(p.get("type") or "").lower() in ("coach", "substitute", "substitutes", "missing", "bench"):
                return None, "not_a_starter"
        name, pid = _goal_player(p)
        if not name:
            return None, "unnamed_player"
        names.append(name)
        ids.append(pid)
    known = [i for i in ids if i]
    if len({n.casefold() for n in names}) != STARTERS or len(set(known)) != len(known):
        return None, "repeated_player"
    return {"names": names, **({"goal_player_ids": ids} if known else {})}, None


def _goal_bench(rows):
    """Named substitutes of one side (coaches and unnamed rows are not a bench)."""
    return [p for p in rows if _goal_player(p)[0] and not (
        isinstance(p, dict) and str(p.get("type") or "").lower() == "coach")] if isinstance(rows, list) else []


def goal_lineups(body, goal_id=None, *, explain=False):
    """Both confirmed starting XIs in a GOAL API line-ups reply, else {}.

    The provider nests them as ``data.home.startingLineups`` / ``data.away.startingLineups``
    with ``lineupPlayer`` names (the earlier reader only knew flat ``homeStartXI`` keys and
    returned nothing for a complete reply). Exactly eleven different, named starters on each
    side; coaches, substitutes, another side's or another fixture's players reject the XI.
    An eleven without a named bench is the provider's probable XI (19 Dec 2026: all nine stored
    replies were written 2 to 2.5 hours before kickoff with no substitutes, and two of the three
    later checked against the official team sheet had wrong starters), so it is not confirmed.
    ``goal_id``: the GOAL fixture asked for. Receipt time is the caller's."""
    sides, why = {}, {}
    if goal_id and isinstance(body, dict) and body.get("fixtureId") and str(body["fixtureId"]) != str(goal_id):
        return ({}, {"body": "wrong_fixture"}) if explain else {}
    for d in _walk(body):
        for side in ("home", "away"):
            nested = d.get(side)
            lists = [nested.get(k) for k in GOAL_XI_KEYS] if isinstance(nested, dict) else []
            if any(lists) and not _goal_bench(nested.get("substitutes")):
                why[side] = "no_bench_probable_xi"
                continue
            lists += [d.get(k) for k in (f"{side}StartXI", f"{side}Lineup", f"{side}_lineup", f"{side}Starting")]
            for rows in lists:
                if rows is None or side in sides:
                    continue
                xi, reason = _goal_xi(rows, side, goal_id)
                if xi:
                    sides[side] = xi
                else:
                    why[side] = reason
    if len(sides) == 2 and {n.casefold() for n in sides["home"]["names"]} == {
            n.casefold() for n in sides["away"]["names"]}:
        sides, why = {}, {"both": "same_eleven_twice"}
    out = sides if len(sides) == 2 else {}
    return (out, why) if explain else out


def compact_goal_lineups(body):
    """The parts of a line-ups reply worth keeping, small enough never to be cut short."""
    data = (body or {}).get("data") if isinstance(body, dict) else None
    if not isinstance(data, dict):
        return _trim(body, 8000) if body else None
    out = {"fixtureId": body.get("fixtureId"), "source": body.get("source"), "hasLineups": data.get("hasLineups"),
           "homeFormation": data.get("homeFormation"), "awayFormation": data.get("awayFormation"), "data": {}}
    keep = ("lineupPlayer", "playerId", "lineupNumber", "lineupPosition", "team", "type", "updatedAt")
    for side in ("home", "away"):
        block = data.get(side) if isinstance(data.get(side), dict) else {}
        out["data"][side] = {k: ([{f: p.get(f) for f in keep if p.get(f) not in (None, "")} for p in block[k]
                                  if isinstance(p, dict)] if isinstance(block.get(k), list) else None)
                             for k in ("startingLineups", "substitutes", "missingPlayers", "coach")}
    return out


def _trim(obj, limit=20000):
    text = json.dumps(obj, sort_keys=True, default=str)
    return json.loads(text) if len(text) <= limit else {"truncated": True, "preview": text[:limit]}


# --------------------------------------------------------------- collection

def collect_leg(root, fixture, now, *, api=None, goal=None, job="live", with_lineups=True,
                with_prediction=True, league_id=None, team_histories=True, log=None):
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
        data, last = ask(api, "/injuries", {"fixture": int(fid)}, 900)
        status = last.get("outcome")
        if data is not None:
            rec = {"teams": parse_injuries(data, hid, aid), "rows": len(data)}
            status = injury_status(rec, league_coverage(root, league_id, now))
            save_part(root, job, fid, "injuries", rec, receipt_time(api, now))
            report["new_parts"].append("injuries")
        if log is not None:
            log.count("injuries", league_id, status)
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
            save_part(root, job, fid, "players", {"teams": snap}, receipt_time(api, now))
            report["new_parts"].append("players")
    # 4) API-Football's own prediction.
    if with_prediction:
        age = _part_age(root, fid, "prediction", now)
        if (age is None or age >= PREDICTION_REFRESH) and api is not None and api.ready:
            data = api.get("/predictions", {"fixture": int(fid)}, max_age=3600)
            if data is not None:
                save_part(root, job, fid, "prediction", {"prediction": parse_prediction(data)}, receipt_time(api, now))
                report["new_parts"].append("prediction")
    # 5) + 6) Confirmed line-ups, from 90 minutes before kickoff until found, then the fallback.
    got = capture_lineups(root, fixture, now, api=api if with_lineups else None, goal=goal, job=job, log=log,
                          with_goal=True, league_id=league_id)
    report["new_parts"] += got["new_parts"]
    return report


LATE_GOAL_PART = "goal_late"       # fallback answers after the official lock: no registered pick or
                                   # V53 window reads them, only the V55 timing report
LATE_PARTS = ("goal_api", LATE_GOAL_PART)


def _minutes(delta):
    return round(delta.total_seconds() / 60.0, 1)


# Outcomes of a request that never left: nothing was learned about the match.
NOT_SENT = ("budget_exhausted", "provider_paused", "daily_quota", "cycle_limit", "not_enabled", "no_key", "not_ready",
            "account_reserved_for_urgent_work")


def log_request(log, fixture, source, last, outcome, *, kickoff, cutoff=None, league_id=None, sides=None, season=None):
    """One line of the collection log: what was asked, when, and why it did or did not help.
    Fixture and league numbers and reason codes only; no names, no keys, no answers."""
    if log is None:
        return
    at = last.get("received_at_utc") or last.get("requested_at_utc")
    if cutoff is None and outcome in NOT_SENT:
        log.count(source, league_id, outcome)      # background matches: counted, not listed every cycle
        return
    log.add(fixture_id=str(fixture["fixture_id"]), league_id=league_id, season=season, source=source,
            endpoint=last.get("endpoint"), requested_at_utc=last.get("requested_at_utc"),
            received_at_utc=last.get("received_at_utc"), cache_status=last.get("cache_status"),
            cache_age_seconds=last.get("cache_age_seconds"), outcome=outcome,
            home=(sides or {}).get("home"), away=(sides or {}).get("away"),
            minutes_to_kickoff=_minutes(kickoff - V.utc(at)) if at else None,
            minutes_to_cutoff=_minutes(V.utc(cutoff) - V.utc(at)) if at and cutoff is not None else None)


def confirmed_goal_lineups(rec):
    """Both elevens of a stored fallback answer, judged again by today's rule.

    Answers stored before 19 Dec 2026 14:27 UTC may hold a probable eleven as if confirmed."""
    if not rec or rec.get("match_status") != "matched" or not rec.get("lineups"):
        return {}
    raw = rec.get("lineups_raw")
    if not isinstance(raw, dict) or not isinstance(raw.get("data"), dict):
        return {}
    return goal_lineups(raw, (rec.get("goal_fixture") or {}).get("id"))


def capture_lineups(root, fixture, now, *, api=None, goal=None, job="live", log=None, cutoff=None, league_id=None,
                    with_goal=True, goal_part="goal_api", captured_by=None, api_lineups=True):
    """The one line-up step of every worker: API-Football, then GOAL API if it still has none.

    Nothing is asked twice inside LINEUP_RETRY, whichever worker asked (the stored answers are
    shared), nothing is asked once both elevens are stored, and every answer keeps the time it
    was really received. ``cutoff``: the instant the answer was wanted by, for the log."""
    # The real time, not the cycle's start: an answer stored seconds ago must be seen here,
    # or the next step of the same cycle asks for it again.
    now = max(receipt_time(client, now) for client in (api, goal))
    kickoff = V.utc(fixture["kickoff_utc"])
    fid = str(fixture["fixture_id"])
    hid, aid = str(fixture["home_team_id"]), str(fixture["away_team_id"])
    lead = kickoff - now
    out = {"new_parts": [], "api_football": "not_due", "goal_api": "not_due", "goal_asked": False, "checks": 0}
    have = latest_part(root, fid, "lineups", now)
    found = bool(have and (have.get("teams") or {}))
    declared = league_coverage(root, league_id, now)
    meta = dict(kickoff=kickoff, cutoff=cutoff, league_id=league_id, season=declared.get("season"))
    extra = {"captured_by": captured_by} if captured_by else {}
    if found:
        out["api_football"] = "already_stored"
    elif api is None:
        out["api_football"] = "no_client"
    if api_lineups and not found and timedelta(0) < lead <= LINEUP_FROM and api is not None:
        age = None if have is None else now - V.utc(have["seen_at_utc"])
        failed = getattr(api, "failed_lineups", None)
        if failed is None:
            failed = api.failed_lineups = set()       # one failed request per match and run
        if fid in failed:
            out["api_football"] = "asked_recently"
        elif age is None or age >= LINEUP_RETRY:
            if getattr(api, "ready", True):
                data, last = ask(api, "/fixtures/lineups", {"fixture": int(fid)}, 300)
            else:
                why = getattr(api, "why_not_ready", lambda: None)()
                data, last = None, {"endpoint": "/fixtures/lineups", "requested_at_utc": None,
                                    "outcome": why or "not_ready"}
            if data is None:
                failed.add(fid)
                out["api_football"] = last.get("outcome") or "no_answer"
                log_request(log, fixture, "api_football", last, out["api_football"], **meta)
            else:
                teams = parse_lineups(data, hid, aid)
                outcome, sides = lineup_outcome(data, hid, aid, declared)
                seen = receipt_time(api, now)
                if teams and cutoff is not None and seen > V.utc(cutoff):
                    outcome = "late_arrival"
                save_part(root, job, fid, "lineups",
                          {"teams": teams, "source": "api_football", "outcome": outcome, "sides": sides, **extra}, seen)
                out["new_parts"].append("lineups")
                out["api_football"], out["checks"] = outcome, 1
                log_request(log, fixture, "api_football", last, outcome, sides=sides, **meta)
                found = bool(teams)
        else:
            out["api_football"] = "asked_recently"
    if with_goal:
        got, asked = _goal_step(root, fixture, now, goal, job, found, part=goal_part, log=log, meta=meta, extra=extra)
        out["goal_api"], out["goal_asked"] = got, asked
        if asked:
            out["new_parts"].append("goal_api")
    out["found"] = found or out["goal_api"] in ("complete", "already_stored")
    return out


def _goal_step(root, fixture, now, goal, job, found, *, part="goal_api", log=None, meta=None, extra=None):
    """GOAL API, a fallback to API-Football (V52.1): by default only line-ups, only near kickoff
    and only while API-Football has none; mode "full" also asks for its prediction and
    head-to-head stats (the earlier behaviour). Returns (reason code, whether an answer was stored)."""
    fid, kickoff = str(fixture["fixture_id"]), V.utc(fixture["kickoff_utc"])
    lead = kickoff - now
    mode = goal_mode()
    need_lineups = lead <= LINEUP_FROM and not found
    if found and mode != "full":
        return "not_needed", False
    if goal is None or mode == "off" or not getattr(goal, "enabled", True):
        return "not_enabled", False
    if not goal.ready:
        return "provider_paused", False
    if lead <= timedelta(0) or not (mode == "full" or (mode == "fallback" and need_lineups)):
        return "not_due", False
    parts = LATE_PARTS if part == LATE_GOAL_PART else (part,)
    recs = [r for r in (latest_part(root, fid, p, now) for p in parts) if r]
    rec = max(recs, key=lambda r: V.utc(r["seen_at_utc"])) if recs else None
    held = any(confirmed_goal_lineups(r) for r in recs) if part == LATE_GOAL_PART else bool((rec or {}).get("lineups"))
    if mode == "full" and part == "goal_api":
        due = rec is None or now - V.utc(rec["seen_at_utc"]) >= GOAL_REFRESH or (
            need_lineups and not held and now - V.utc(rec["seen_at_utc"]) >= LINEUP_RETRY)
    else:
        due = rec is None or (not held and now - V.utc(rec["seen_at_utc"]) >= LINEUP_RETRY)
    if not due:
        return ("already_stored" if held else "asked_recently"), False
    prev = (rec or {}).get("goal_fixture") if (rec or {}).get("match_status") == "matched" else None
    if prev and prev.get("kickoff_utc") and abs(V.utc(prev["kickoff_utc"]) - kickoff) <= GOAL_KICKOFF_TOLERANCE:
        match, why = prev, "matched"         # an unambiguous earlier match is reused (no list request)
    else:
        goal.last = {}
        match, why = goal_match(goal_fixtures(root, goal, kickoff.date().isoformat(), now, want=fixture),
                                fixture, explain=True)
        last = dict(getattr(goal, "last", None) or {})
        if match is None and last.get("outcome") not in (None, "answered"):
            why = last["outcome"]            # the day list itself was not answered: not "no such match"
    payload = {"matched": bool(match), "goal_fixture": match, "match_status": why, "mode": mode, **(extra or {})}
    outcome = {"not_found": "fallback_match_not_found", "ambiguous": "fallback_match_ambiguous"}.get(why, why)
    reasons = {}
    if match and match.get("id") not in (None, "None"):
        pred_path = f"/fixtures/{match['id']}/predictions"
        if mode != "full" or part != "goal_api":
            payload["prediction"] = None
            payload["prediction_status"] = "not_requested_api_football_is_main_source"
        elif goal.available(pred_path):
            pred = goal.get(pred_path)
            payload["prediction_raw"] = _trim(pred) if pred else None
            payload["prediction"] = goal_outcome(pred) if pred else None
        else:   # matched, but the plan has no predictions: say so instead of an empty value
            payload["prediction"] = None
            payload["prediction_status"] = "not_in_plan"
        outcome = "not_due"
        if lead <= LINEUP_FROM:
            lu = goal.get(f"/fixtures/{match['id']}/lineups")
            payload["lineups_raw"] = compact_goal_lineups(lu) if lu else None
            payload["lineups"], reasons = goal_lineups(lu, match["id"], explain=True) if lu else ({}, {})
            if reasons and not payload["lineups"]:
                payload["lineups_rejected"] = reasons
            outcome = goal_lineup_outcome(payload["lineups"], reasons, lu, getattr(goal, "last", None))
        if mode == "full" and part == "goal_api" and match.get("home_id") and match.get("away_id") and rec is None:
            h2h = goal.get(f"/h2h/{match['home_id']}/{match['away_id']}/stats")
            payload["h2h_stats"] = _trim(h2h, 8000) if h2h else None
    seen = receipt_time(goal, now)
    cutoff = (meta or {}).get("cutoff")
    if outcome == "complete" and cutoff is not None and seen > V.utc(cutoff):
        outcome = "late_arrival"
    last = dict(getattr(goal, "last", None) or {"endpoint": "fixtures/lineups"})
    log_request(log, fixture, "goal_api", last, outcome, sides=reasons, **(meta or {"kickoff": kickoff}))
    if outcome in NOT_SENT and (match is None or prev):
        return outcome, False                # nothing new was learned: nothing to store
    payload["outcome"] = outcome
    save_part(root, job, fid, part, payload, seen)
    return outcome, True


def goal_lineup_outcome(lineups, reasons, body, last=None):
    """The fallback provider's answer in the same reason codes as ``lineup_outcome``."""
    if lineups:
        return "complete"
    if body is None:
        return (last or {}).get("outcome") if (last or {}).get("outcome") not in (None, "answered") else "no_answer"
    why = set((reasons or {}).values())
    if why & {"wrong_fixture", "wrong_side"}:
        return "team_mismatch"
    if "no_bench_probable_xi" in why:
        return "probable_eleven_only"
    if why & {"repeated_player", "same_eleven_twice"}:
        return "repeated_player_ids"
    if "unnamed_player" in why:
        return "missing_player_ids"
    data = body.get("data") if isinstance(body, dict) else None
    rows = [len((data.get(side) or {}).get("startingLineups") or ()) if isinstance(data.get(side), dict) else 0
            for side in ("home", "away")] if isinstance(data, dict) else [0, 0]
    if not any(rows):
        return "empty_response"
    return "one_team_only" if 0 in rows else "incomplete_starters"


def match_events(root, api, fixture_id, now):
    """Goals, cards and substitutions of a finished match (for the failure investigation)."""
    if latest_part(root, fixture_id, "events", now) is not None or api is None or not api.ready:
        return False
    data = api.get("/fixtures/events", {"fixture": int(fixture_id)}, max_age=3600)
    if not data:
        return False
    save_part(root, "live", fixture_id, "events", {"events": compact_events(data)}, receipt_time(api, now))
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
    went = getattr(api, "last", None) or {}
    # After a provider error the client can answer with an older download. That is not a new receipt.
    if not data or went.get("outcome") == "stale_cache_after_provider_error":
        return False
    query = {"fixture": int(fixture["fixture_id"])}
    # A cached answer was received when it was downloaded, not when it was read again.
    received = receipt_time(api, now) - timedelta(seconds=float(went.get("cache_age_seconds") or 0))
    return bool(V._save_quotes(out, fixture, data, received, received.isoformat(), "late", query))


# --------------------------------------------------------------- reading evidence

def _cache_records(root, key):
    return [r for r in (_read(folder / f"{key}.json") for folder in _cache_dirs(root)) if r]


def received_games(root, key, cutoff, kickoff, *, reconstructed=False):
    """Finished games of a cached list played before ``kickoff`` and received by ``cutoff``.

    Returns (games, reference). A game counts from the earliest copy that holds
    it with the same score; games received after the cutoff are rejected and
    counted, never used.
    """
    cutoff, ko = V.utc(cutoff), V.utc(kickoff).isoformat()
    best, fetched = {}, []
    for rec in _cache_records(root, key):
        fetched.append(rec.get("fetched_at_utc"))
        for g in rec.get("games") or ():
            if g[1] >= ko:
                continue
            t, how = received_at(rec, g, reconstructed=reconstructed)
            if t is None:
                continue
            prev = best.get(g[0])
            if prev is None or t < prev[1]:
                best[g[0]] = (g, t, how)
    used = [g for g, t, _ in best.values() if t <= cutoff]
    late = sum(1 for _, t, _ in best.values() if t > cutoff)
    hows = sorted({how for _, t, how in best.values() if t <= cutoff})
    ref = {"key": key, "fetched_at_utc": sorted(f for f in fetched if f), "games_used": len(used),
           "rejected_received_after_cutoff": late, "receipt": hows,
           "newest_receipt_utc": max((t for _, t, _ in best.values() if t <= cutoff), default=None),
           "games_sha256": V.digest(sorted(used)) if used else None}
    if ref["newest_receipt_utc"] is not None:
        ref["newest_receipt_utc"] = ref["newest_receipt_utc"].isoformat()
    return used, ref


def evidence(root, fixture, cutoff, *, league_id=None, backfilled=False, backfilled_lineups=False):
    """Everything received about a match by ``cutoff`` (no requests).

    Live (``backfilled`` False) is strict: a history result, line-up, injury
    list or prediction received after the cutoff is never used. Research
    reconstructions (``backfilled``) may use lists fetched later, treating a
    result as public RESULT_PUBLIC_AFTER after its kickoff, and back-filled
    parts; ``inputs["reconstructed"]`` says so. Back-filled line-ups are left
    out unless ``backfilled_lineups`` (confirmed line-ups are often published
    after a 60-minute cutoff).
    """
    kickoff = V.utc(fixture["kickoff_utc"])
    cutoff = V.utc(cutoff)
    fid = str(fixture["fixture_id"])
    hid, aid = str(fixture["home_team_id"]), str(fixture["away_team_id"])
    games, names = {}, {}
    team_counts = {}
    refs = []
    for team in (hid, aid):
        n = 0
        for season in seasons_for(kickoff):
            used, ref = received_games(root, f"team_{team}_{season}", cutoff, kickoff, reconstructed=backfilled)
            for g in used:
                games[g[0]] = g
                n += 1
            refs.append(ref)
            for rec in _cache_records(root, f"team_{team}_{season}"):
                names.update(rec.get("names") or {})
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
            used, ref = received_games(root, f"league_{lid}_{season}", cutoff, kickoff, reconstructed=backfilled)
            refs.append(ref)
            for g in used:
                if g[0] not in games:
                    league_games += 1
                games[g[0]] = g
    a, b = sorted((hid, aid))
    h2h, ref = received_games(root, f"h2h_{a}_{b}", cutoff, kickoff, reconstructed=backfilled)
    refs.append(ref)
    all_games = list(games.values())
    prev = {}
    for team, side in ((hid, "home"), (aid, "away")):
        rec = cached(root, f"lineup_{previous_fixture(all_games, team, kickoff)}") or {}
        fetched = rec.get("fetched_at_utc")
        # The previous starting XI only counts if it was received by the cutoff.
        if fetched and (backfilled or V.utc(fetched) <= cutoff):
            prev[side] = (rec.get("teams") or {}).get(team)
        else:
            prev[side] = None
    inj = latest_part(root, fid, "injuries", cutoff, backfilled=backfilled)
    lu = latest_part(root, fid, "lineups", cutoff, backfilled=backfilled and backfilled_lineups)
    pred = latest_part(root, fid, "prediction", cutoff)
    goal = latest_part(root, fid, "goal_api", cutoff)
    squad = latest_part(root, fid, "players", cutoff)
    xi = (lu or {}).get("teams") or {}
    if xi and not all(len((xi.get(side) or {}).get("ids") or ()) == STARTERS for side in ("home", "away")):
        xi = {}                     # parts saved before the completeness rule: incomplete XI unused
    source = "api_football" if xi else None
    goal_xi = (goal or {}).get("lineups") or {}
    if (not xi and goal_xi and (goal or {}).get("match_status") == "matched"
            and all(len((goal_xi.get(side) or {}).get("names") or ()) == STARTERS for side in ("home", "away"))):
        xi, source = goal_xi, "goal_api"
    def missing(side):
        rows = ((inj or {}).get("teams") or {}).get(side) or []
        return len([r for r in rows if str(r.get("type") or "").lower().startswith("missing")])

    def present(out, lineup):
        """A player in the confirmed eleven is not missing, whatever the injury list says.

        Until 22 Dec 2026 a listed player who started still counted as absent: 108 players in
        62 of 519 matches with both lists (12%)."""
        return out - {str(i) for i in lineup.get("ids") or ()}

    def missing_ids(side):
        out = {str(r.get("id")) for r in ((inj or {}).get("teams") or {}).get(side) or []
               if str(r.get("type") or "").lower().startswith("missing")}
        lineup = xi.get(side) or {}
        team_players_ = (((squad or {}).get("teams") or {}).get(side) or {}).get("players") or []
        if lineup.get("ids"):   # regulars not in the confirmed XI count as missing too
            out |= {i for i in regulars(team_players_) if i not in set(lineup["ids"])}
        return present(out, lineup)

    def missing_ids_from(side, players):
        out = {str(r.get("id")) for r in ((inj or {}).get("teams") or {}).get(side) or []
               if str(r.get("type") or "").lower().startswith("missing")}
        lineup = xi.get(side) or {}
        if lineup.get("ids"):
            out |= {i for i in regulars(players) if i not in set(lineup["ids"])}
        return present(out, lineup)

    # v5: provider match statistics (xG, shots) of both teams' recent games, only records
    # received by the cutoff (research reconstructions: any stored record of a game that was
    # already in the history lists, i.e. finished and public by the cutoff).
    stats, xg_receipts = {}, {}
    for team in (hid, aid):
        own = sorted((g for g in all_games if team in (str(g[2]), str(g[3]))), key=lambda g: g[1],
                     reverse=True)[:STATS_LOOKUP]
        for g in own:
            # The newest usable answer this forecast could have had: a later one never replaces it.
            rec = stats_record(root, g[0], None if backfilled else cutoff)
            if rec and rec.get("teams"):
                fid_past = str(g[0])
                stats[fid_past] = {**rec["teams"], "players": rec.get("players") or {}}
                # Bind the selected version, not the latest version or the request time.
                if not backfilled and rec.get("key") == f"stats_{fid_past}" and has_xg(rec):
                    values = [rec["teams"][side]["xg"] for side in ("home", "away")]
                    if (all(type(v) in (int, float) and math.isfinite(v) and v >= 0 for v in values)
                            and V.utc(g[1]) < V.utc(rec["fetched_at_utc"]) <= cutoff):
                        xg_receipts[fid_past] = {"at": rec["fetched_at_utc"], "sha256": V.digest({
                            "fixture_id": fid_past, "at": rec["fetched_at_utc"], "xg": values})}
    formations = {side: recent_formations(root, all_games, team, kickoff, cutoff, backfilled=backfilled)
                  for side, team in (("home", hid), ("away", aid))}
    impact = {}
    if squad and (inj is not None or xi):
        for side in ("home", "away"):
            impact[side] = player_impact((((squad.get("teams") or {}).get(side)) or {}).get("players"),
                                         missing_ids(side))
    elif inj is not None or xi:
        # v5: no season snapshot received by the cutoff -> contributions from the stored
        # match-level player rows of the team's earlier games (never totals that include
        # games after the cutoff). Labelled with its basis.
        for side, team in (("home", hid), ("away", aid)):
            hist = players_from_matches(stats, all_games, team, kickoff)
            if hist and hist["games"] >= MIN_PLAYER_MATCHES:
                imp = player_impact(hist["players"], missing_ids_from(side, hist["players"]))
                if imp is not None:
                    impact[side] = {**imp, "basis": f"last {hist['games']} matches' player rows"}
    return {
        "games": [game_dict(g) for g in all_games],
        "team_games": {"home": team_counts[hid], "away": team_counts[aid]},
        "league_games": league_games,
        "leagues": sorted(leagues),
        "h2h": [game_dict(g) for g in h2h],
        "injuries": {"found": inj is not None, "status": injury_status(inj, league_coverage(root, league_id, cutoff)),
                     "home_missing": missing("home"), "away_missing": missing("away"),
                     "seen_at_utc": (inj or {}).get("seen_at_utc"),
                     "home": [r.get("name") for r in ((inj or {}).get("teams") or {}).get("home") or []][:15],
                     "away": [r.get("name") for r in ((inj or {}).get("teams") or {}).get("away") or []][:15]},
        "lineups": {"found": bool(xi), "source": source,
                    "home_changes": changes(xi.get("home"), prev.get("home")) if xi else None,
                    "away_changes": changes(xi.get("away"), prev.get("away")) if xi else None,
                    "seen_at_utc": (goal if source == "goal_api" else lu).get("seen_at_utc") if xi else None},
        "players": {"found": bool(impact.get("home") and impact.get("away")), **impact},
        "stats": stats, "xg_receipts": xg_receipts,
        "xg_coverage": {side: xg_coverage(all_games, team, kickoff, stats) for side, team in (("home", hid), ("away", aid))},
        "formations": {**formations,
                       "confirmed": {side: (xi.get(side) or {}).get("formation") for side in ("home", "away")}
                       if xi else None},
        "prediction": ((pred or {}).get("prediction") or {}).get("outcome") if pred else None,
        "prediction_detail": (pred or {}).get("prediction"),
        # Only an unambiguous match (one GOAL fixture, both names, kickoff within 30 minutes)
        # counts; parts saved under the older first-name-match rule are left unused.
        "goal_api": {"checked": goal is not None,
                     "matched": bool((goal or {}).get("matched")) and (goal or {}).get("match_status") == "matched",
                     "match_status": (goal or {}).get("match_status") or ("legacy_unverified" if goal else None),
                     "prediction": (goal or {}).get("prediction")
                     if (goal or {}).get("match_status") == "matched" else None},
        "names": {k: names.get(k) for k in (hid, aid)},
        "inputs": {"cutoff_utc": cutoff.isoformat(), "reconstructed": bool(backfilled),
                   "history_lists": refs,
                   "parts": {name: (rec or {}).get("_reference") for name, rec in (
                       ("injuries", inj), ("lineups", lu), ("prediction", pred), ("goal_api", goal),
                       ("players", squad))},
                   "rejected_received_after_cutoff": sum(r["rejected_received_after_cutoff"] for r in refs)},
    }


# --------------------------------------------------------------- match statistics (shadow evidence)

STAT_NAMES = {"Shots on Goal": "shots_on_target", "Total Shots": "shots", "expected_goals": "xg",
              "Goalkeeper Saves": "saves", "Corner Kicks": "corners", "Ball Possession": "possession",
              "Shots insidebox": "shots_inside_box", "Shots outsidebox": "shots_outside_box",
              "Blocked Shots": "blocked_shots", "goals_prevented": "goals_prevented"}


def parse_statistics(data, home_id, away_id):
    """API-Football /fixtures/statistics -> {"home": {...}, "away": {...}} (numbers or None)."""
    out = {}
    for item in data or []:
        team = str(((item or {}).get("team") or {}).get("id"))
        side = "home" if team == str(home_id) else "away" if team == str(away_id) else None
        if side is None:
            continue
        row = {}
        for st in item.get("statistics") or []:
            name = STAT_NAMES.get(st.get("type"))
            if not name:
                continue
            val = st.get("value")
            try:
                if isinstance(val, str) and val.endswith("%"):
                    val = float(val[:-1]) / 100.0
                elif val is not None:
                    val = float(val)
            except ValueError:
                val = None
            row[name] = val
        out[side] = row
    return out if len(out) == 2 else {}


def match_statistics(root, api, fixture_id, home_id, away_id, now, job="research"):
    """Shots, shots on target, xG and saves of one finished match, fetched once and cached."""
    if stats_record(root, fixture_id) is not None or api is None or not api.ready:
        return False
    data, _ = ask(api, "/fixtures/statistics", {"fixture": int(fixture_id)}, 86400)
    if data is None:
        return False
    store_statistics(root, fixture_id, {"teams": parse_statistics(data, home_id, away_id),
                                        "source": "api_football_fixtures_statistics"}, receipt_time(api, now), job)
    return True


# An answer can come back empty, or without expected goals, and be complete days later. Until
# 20 Dec 2026 the first answer was final: 10,866 of 32,248 stored answers are empty and no job
# ever asked again. Most of those leagues have no statistics at all, so a second request is
# only made where it can help (``stats_due``).
STATS_RETRY_ENV = "V51_STATS_RETRY_HOURS"       # wait before the first and the second retry
STATS_RETRY_HOURS = (24.0, 72.0)
STATS_MAX_RETRIES = 2
STATS_RECENT = timedelta(days=30)               # older matches are not asked again
OBSERVED_DAYS = timedelta(days=180)
OBSERVED_MIN = 10                               # answered matches of a league before its record counts
STATS_SHARE_MIN = 0.05                          # below this share with statistics: not covered
XG_SHARE_MIN = 0.5                              # at least this share with xG: a missing one may follow


def stats_retry_hours(environ=None):
    env = os.environ if environ is None else environ
    try:
        hours = tuple(float(x) for x in str(env.get(STATS_RETRY_ENV) or "").split(",") if x.strip())
    except ValueError:
        hours = ()
    hours = tuple(max(1.0, h) for h in hours)[:STATS_MAX_RETRIES]
    return hours + STATS_RETRY_HOURS[len(hours):]


def _stats_files(root, fixture_id):
    return [r for r in (_read(folder / f"stats_{fixture_id}.json") for folder in _cache_dirs(root)) if r]


def has_xg(rec):
    """Provider-measured expected goals for both sides. Missing is unknown, never zero."""
    teams = (rec or {}).get("teams") or {}
    return all((teams.get(side) or {}).get("xg") is not None for side in ("home", "away"))


def stats_record(root, fixture_id, cutoff=None):
    """The newest usable statistics answer received by ``cutoff`` (any time without one).

    Every answer is kept with its own receipt time: the current one at the top of the file,
    earlier ones under ``versions``, from both jobs' folders. An empty answer is returned only
    if nothing usable was received by then; None if nothing was received at all."""
    cut = None if cutoff is None else V.utc(cutoff)
    best, empty = None, None
    for rec in _stats_files(root, fixture_id):
        for obs in [rec, *(rec.get("versions") or ())]:
            if not obs.get("fetched_at_utc"):
                continue
            at = V.utc(obs["fetched_at_utc"])
            if cut is not None and at > cut:
                continue
            if obs.get("teams"):
                if best is None or at > best[0]:
                    best = (at, obs)
            elif empty is None or at > empty[0]:
                empty = (at, obs)
    found = best or empty
    # Later versions and retries are other events (``stats_history``), not part of this answer.
    return None if found is None else {k: v for k, v in found[1].items() if k not in ("versions", "retries")}


def stats_history(root, fixture_id, cutoff=None):
    """(number of retries, time of the latest answer) over both jobs' files, as known at ``cutoff``
    (everything without one). A retry or version received later did not exist yet at that time."""
    cut = None if cutoff is None else V.utc(cutoff)
    retries, latest = 0, None
    for rec in _stats_files(root, fixture_id):
        tries = [V.utc(t["at"]) for t in rec.get("retries") or [] if t.get("at")]
        answers = [V.utc(o["fetched_at_utc"]) for o in [rec, *(rec.get("versions") or ())] if o.get("fetched_at_utc")]
        if cut is not None:
            tries, answers = [t for t in tries if t <= cut], [t for t in answers if t <= cut]
        retries += len(tries)
        latest = max([*tries, *answers, *([latest] if latest else [])], default=None)
    return retries, latest


def store_statistics(root, fixture_id, obs, received, job):
    """Store one answer. The first is written as before; a later one is added to it.

    A usable later answer becomes the current one and the earlier stay under ``versions``
    unchanged. An empty later answer is only noted under ``retries``."""
    key = f"stats_{fixture_id}"
    path = _cache_dirs(root)[0 if job == "live" else 1] / f"{key}.json"
    stamp = V.utc(received).isoformat()
    teams = obs.get("teams") or {}
    new = {"key": key, "fetched_at_utc": stamp, **obs, "teams": teams, "empty": not teams}
    if not _stats_files(root, fixture_id):
        _write(path, new)
        return new
    note = {"at": stamp, "outcome": "empty" if not teams else "with_xg" if has_xg(new) else "without_xg"}
    own = _read(path)
    if own is None:
        # Noted beside a copy of what is already known, with its own receipt time: an empty file
        # of a later date would hide the other job's usable answer from a simpler reader.
        rec = {**(new if teams else stats_record(root, fixture_id)), "retries": [note]}
    elif teams:
        earlier = {k: v for k, v in own.items() if k not in ("versions", "retries")}
        rec = {**new, "versions": [earlier, *(own.get("versions") or ())],
               "retries": [*(own.get("retries") or ()), note]}
    else:
        rec = {**own, "retries": [*(own.get("retries") or ()), note]}
    _write(path, rec)
    return rec


def observed_statistics(root, league_id, now, memo=None):
    """What API-Football had really delivered by ``now`` for this league's finished matches of the
    half year before it: {"answered", "with_statistics", "with_xg"}.

    Matches count from the receipt of their final and answers from their own receipt, so the result
    for an instant never changes when more data is stored later. (Until 23 Dec 2026 it did: ten
    answers of 20-22 Dec moved a Tunisian league from 2 of 70 to 4 of 80, over the 5% line, in a
    question asked as of 20 Dec 00:10 UTC.) ``memo`` holds one entry per data folder, league and instant."""
    now = V.utc(now)
    key = (str(Path(root).resolve()), str(league_id), now.isoformat())
    if memo is not None and key in memo:
        return memo[key]
    out = {"answered": 0, "with_statistics": 0, "with_xg": 0}
    since, seen = (now - OBSERVED_DAYS).isoformat(), set()
    for season in seasons_for(now, 2) if league_id is not None else ():
        for g in received_games(root, f"league_{league_id}_{season}", now, now)[0]:
            if g[0] in seen or g[1] < since:
                continue
            seen.add(g[0])
            rec = stats_record(root, g[0], now)
            if rec:
                out["answered"] += 1
                out["with_statistics"] += bool(rec.get("teams"))
                out["with_xg"] += has_xg(rec)
    if memo is not None:
        memo[key] = out
    return out


def stats_due(root, fixture_id, now, *, kickoff=None, league_id=None, memo=None, environ=None):
    """(ask the provider for this finished match's statistics, reason code), as known at ``now``.

    Never asked: yes. Complete: no. Otherwise at most STATS_MAX_RETRIES more requests for a
    recent match, after the configured waits, and only where the league's own record (or, with
    too little record, the provider's statement) says the missing part exists."""
    now = V.utc(now)
    rec = stats_record(root, fixture_id, now)
    if rec is None:
        return True, "never_asked"
    if has_xg(rec):
        return False, "complete"
    if kickoff is None:
        return False, "already_answered"
    if now - V.utc(kickoff) > STATS_RECENT:
        return False, "too_old"
    retries, latest = stats_history(root, fixture_id, now)
    if retries >= STATS_MAX_RETRIES:
        return False, "retries_used"
    if now - latest < timedelta(hours=stats_retry_hours(environ)[retries]):
        return False, "waiting"
    seen = observed_statistics(root, league_id, now, memo)
    enough = seen["answered"] >= OBSERVED_MIN
    if not rec.get("teams"):
        if enough and seen["with_statistics"] < STATS_SHARE_MIN * seen["answered"]:
            return False, "league_not_covered"
        if not enough and league_coverage(root, league_id, now).get("statistics") is False:
            return False, "league_not_covered"
        return True, "empty_answer"
    # A statistics flag alone says nothing about xG: only this league's own record does.
    if enough and seen["with_xg"] >= XG_SHARE_MIN * max(1, seen["with_statistics"]):
        return True, "xg_missing"
    return False, "league_xg_not_observed"


def xg_coverage(games, team, before, stats, n=20):
    """How many of the team's last ``n`` matches have provider-measured xG. ``stats`` holds only
    what was received by the cutoff; matches without it are unknown, not zero."""
    before, team = V.utc(before).isoformat(), str(team)
    own = sorted((g for g in games if team in (str(g[2]), str(g[3])) and g[1] < before),
                 key=lambda g: g[1], reverse=True)[:n]
    have = [stats.get(str(g[0])) for g in own]
    return {"recent_matches": len(own), "with_statistics": sum(bool(s) for s in have),
            "measured_xg": sum(has_xg({"teams": s}) for s in have if s)}


BATCH_IDS = 20          # API-Football /fixtures?ids= takes up to 20 fixtures per request
STATS_LOOKUP = 40       # each team's most recent games looked up for stored statistics
MIN_PLAYER_MATCHES = 8  # match-level player rows needed before they stand in for season totals


def recent_formations(root, games, team, kickoff, cutoff, *, n=10, backfilled=False):
    """The team's formations in its last ``n`` games whose starting XI is stored (received by
    ``cutoff`` unless research). Descriptive evidence: no model weight until validated."""
    team = str(team)
    own = sorted((g for g in games if team in (str(g[2]), str(g[3])) and g[1] < V.utc(kickoff).isoformat()),
                 key=lambda g: g[1], reverse=True)[:n * 2]
    seen = []
    for g in own:
        rec = cached(root, f"lineup_{g[0]}")
        if not rec or not (backfilled or V.utc(rec.get("fetched_at_utc") or "2100-01-01") <= V.utc(cutoff)):
            continue
        f = ((rec.get("teams") or {}).get(team) or {}).get("formation")
        if f:
            seen.append(str(f))
        if len(seen) >= n:
            break
    if not seen:
        return {"games": 0}
    counts = {}
    for f in seen:
        counts[f] = counts.get(f, 0) + 1
    usual = max(counts, key=lambda f: (counts[f], -seen.index(f)))
    return {"games": len(seen), "usual": usual, "usual_share": round(counts[usual] / len(seen), 2),
            "last": seen[0], "counts": counts}


def _xi(item):
    """Starting XI (ids, names) and formation of each team in a /fixtures?ids= item."""
    teams = {}
    for lu in item.get("lineups") or ():
        try:
            tid = str((lu.get("team") or {}).get("id"))
            xi = [((p or {}).get("player") or {}) for p in lu.get("startXI") or ()]
        except AttributeError:
            continue
        teams[tid] = {"ids": [str(p.get("id")) for p in xi], "names": [p.get("name") for p in xi],
                      "formation": lu.get("formation")}
    return teams


def _match_context(item):
    """What the same answer says about coaches, benches, the ground and the round. No forecast reads it yet.

    Until 28 December 2026 it was thrown away, so a change of coach, the strength of a bench or a journey could never be
    tested (``v65_1_intel.NOT_COLLECTED``). It costs no request. Parts the provider leaves out stay out."""
    out = {"coach": {}, "bench": {}}
    try:
        for lu in item.get("lineups") or ():
            team, coach = str((lu.get("team") or {}).get("id")), lu.get("coach") or {}
            if coach.get("id") is not None:
                out["coach"][team] = [str(coach["id"]), coach.get("name")]
            bench = [str(((p or {}).get("player") or {}).get("id")) for p in lu.get("substitutes") or ()]
            bench = [i for i in bench if i not in ("None", "")]
            if bench:
                out["bench"][team] = bench
        ground, league = (item.get("fixture") or {}).get("venue") or {}, item.get("league") or {}
        out["venue"] = [None if ground.get("id") is None else str(ground["id"]), ground.get("name"), ground.get("city")] if any(ground.values()) else None
        out["round"] = league.get("round")
    except (AttributeError, TypeError, KeyError):
        pass                                     # an odd answer must never cost the statistics it came with
    return {k: v for k, v in out.items() if v}


MATCH_POSITIONS = {"G": "Goalkeeper", "D": "Defender", "M": "Midfielder", "F": "Attacker"}


def _match_players(item):
    """Compact per-match player rows from a /fixtures?ids= item:
    {team_id: [[player_id, name, position, minutes, goals, assists], ...]} (minutes > 0 only)."""
    out = {}
    for team in item.get("players") or ():
        try:
            tid = str((team.get("team") or {}).get("id"))
            rows = []
            for p in team.get("players") or ():
                st = ((p.get("statistics") or [{}])[0]) or {}
                games, goals = st.get("games") or {}, st.get("goals") or {}
                minutes = int(games.get("minutes") or 0)
                if minutes <= 0:
                    continue
                rows.append([str((p.get("player") or {}).get("id")), (p.get("player") or {}).get("name"),
                             MATCH_POSITIONS.get(games.get("position"), games.get("position")), minutes,
                             int(goals.get("total") or 0), int(goals.get("assists") or 0)])
        except (AttributeError, TypeError, ValueError):
            continue
        if rows:
            out[tid] = rows
    return out


def players_from_matches(stats, games, team, before, n=20):
    """A team's player contributions over its last ``n`` games with stored match players,
    built only from matches before ``before`` (no season totals that include later games).
    Same shape as ``team_players`` rows, for ``player_impact``."""
    team = str(team)
    own = sorted((g for g in games if team in (str(g[2]), str(g[3])) and g[1] < V.utc(before).isoformat()),
                 key=lambda g: g[1], reverse=True)
    totals, used = {}, 0
    for g in own:
        rows = ((stats.get(str(g[0])) or {}).get("players") or {}).get(team)
        if not rows:
            continue
        used += 1
        for pid, name, pos, minutes, goals, assists in rows:
            t = totals.setdefault(pid, {"id": pid, "name": name, "pos": pos, "minutes": 0, "goals": 0,
                                        "assists": 0, "apps": 0})
            t["minutes"] += minutes
            t["goals"] += goals
            t["assists"] += assists
            t["apps"] += 1
            t["pos"] = t["pos"] or pos
        if used >= n:
            break
    return {"games": used, "players": list(totals.values())} if used else None


def fixture_details(root, api, fixture_ids, now, job="research", max_requests=None, *, games=None, environ=None):
    """Statistics (shots, shots on target, xG, saves) and starting XIs with formations of
    finished games, 20 games per request (``/fixtures?ids=``).

    Measured 12 Dec 2026: the batch answer carries every game's statistics,
    including ``expected_goals``, line-ups with formations and player ratings.
    v4 fetched statistics one game per request and, sharing the research budget
    with the histories, had stored none (actual xG coverage 0). Written to the
    same ``stats_<id>`` records as before (plus ``lineup_<id>`` where missing),
    each with its receipt time; a game not finished yet is not stored.

    ``games``: {fixture id: (kickoff, league id)}. With it, an earlier answer that was empty or
    had no xG can be asked for again within the limits of ``stats_due``; without it every
    stored answer counts as final, as before.
    """
    games = games or {}
    memo, skipped = {}, {}
    absent = _absent(root)
    todo, again = [], set()
    asked_at = receipt_time(api, now)          # the real clock: answers of this very cycle are known already
    for f in dict.fromkeys(str(x) for x in fixture_ids if x not in (None, "", "None")):
        ko, league = games.get(f) or (None, None)
        due, why = stats_due(root, f, asked_at, kickoff=ko, league_id=league, memo=memo, environ=environ)
        if due and not _absent_due(absent.get(f), now, environ):
            due, why = False, "absent_from_earlier_batches"
        if due:
            todo.append(f)
            if why != "never_asked":
                again.add(f)
        else:
            skipped[why] = skipped.get(why, 0) + 1
    folder = _cache_dirs(root)[0 if job == "live" else 1]
    out = {"requests": 0, "games": 0, "with_xg": 0, "retried": 0, "filled_by_retry": 0, "absent": 0, "skipped": skipped}
    for i in range(0, len(todo), BATCH_IDS):
        if api is None or not api.ready or (max_requests is not None and out["requests"] >= max_requests):
            break
        chunk = todo[i:i + BATCH_IDS]
        data, last = ask(api, "/fixtures", {"ids": "-".join(chunk)}, 86400)
        if data is None:
            out["stopped"] = last.get("outcome")
            break
        out["requests"] += 1
        seen = receipt_time(api, now)
        stamp = seen.isoformat()
        if not data and len(chunk) >= WHOLE_BATCH:
            # Nothing at all for a batch of finished matches is a fault of that answer, not news
            # about each match: ask again in an hour, without using up their retries.
            _note_absent(root, job, chunk, set(), seen, whole=True)
            out["stopped"] = "empty_batch"
            break
        answered = set()
        for item in data:
            fx = item.get("fixture") or {}
            fid = str(fx.get("id"))
            if fid not in chunk or ((fx.get("status") or {}).get("short")) not in FINISHED:
                continue
            answered.add(fid)
            teams = item.get("teams") or {}
            hid, aid = str((teams.get("home") or {}).get("id")), str((teams.get("away") or {}).get("id"))
            stats = parse_statistics(item.get("statistics"), hid, aid)
            earlier = stats_record(root, fid) if fid in again else None
            about = _match_context(item)
            store_statistics(root, fid, {"teams": stats, "players": _match_players(item),
                                         **({"context": about} if about else {}),
                                         "source": "api_football_fixtures_ids"}, seen, job)
            found = has_xg({"teams": stats})
            out["games"] += 1
            out["with_xg"] += found
            if fid in again:
                # Filled only if it brought something new: statistics where there were none, or
                # xG where it was missing. The same answer again is a retry that changed nothing.
                out["retried"] += 1
                out["filled_by_retry"] += bool(stats and not (earlier or {}).get("teams")) or (found and not has_xg(earlier))
            xi = _xi(item)
            had = cached(root, f"lineup_{fid}")
            if xi and not (had or {}).get("teams"):
                _write(folder / f"lineup_{fid}.json", {
                    "key": f"lineup_{fid}", "fetched_at_utc": stamp, "teams": xi, "source": "api_football_fixtures_ids",
                    **({"versions": [{k: v for k, v in had.items() if k != "versions"}]} if had else {})})
        # Asked for but not answered (or not finished after all): its own short list, so the
        # rest of the batch counts and these are not asked again every cycle.
        gone = [f for f in chunk if f not in answered]
        if gone or any(f in absent for f in answered):
            _note_absent(root, job, gone, answered, seen)
            out["absent"] += len(gone)
    return out


WHOLE_BATCH = 5
WHOLE_BATCH_WAIT = timedelta(hours=1)


def _absent_path(root, job):
    return base(root) / "stats_absent" / f"{'live' if job == 'live' else 'research'}.json"


def _absent(root):
    """{fixture: [times asked without an answer, last time]} over both jobs."""
    out = {}
    for job in ("live", "research"):
        for fid, (n, at) in (_read(_absent_path(root, job)) or {}).items():
            have = out.get(fid)
            out[fid] = (n + (have[0] if have else 0), max(at, have[1]) if have else at)
    return out


def _absent_due(row, now, environ=None):
    if row is None:
        return True
    n, at = row
    if n == 0:
        return V.utc(now) - V.utc(at) >= WHOLE_BATCH_WAIT
    if n > STATS_MAX_RETRIES:
        return False
    return V.utc(now) - V.utc(at) >= timedelta(hours=stats_retry_hours(environ)[min(n, STATS_MAX_RETRIES) - 1])


def _note_absent(root, job, gone, answered, seen, whole=False):
    path = _absent_path(root, job)
    rows = {f: r for f, r in (_read(path) or {}).items()
            if f not in answered and V.utc(seen) - V.utc(r[1]) <= 2 * STATS_RECENT}
    for f in gone:
        rows[f] = [(rows.get(f) or [0])[0] + (not whole), V.utc(seen).isoformat()]
    _write(path, rows)


def recent_game_ids(root, team, before, n, league_ids=()):
    """Ids of ``team``'s last ``n`` finished games before ``before`` in the cached lists
    (its own lists, then the league lists), newest first."""
    return [fid for fid, _, _ in recent_games(root, team, before, n, league_ids)]


def recent_games(root, team, before, n, league_ids=()):
    """The same games as (fixture id, kickoff, league id)."""
    before = V.utc(before)
    team = str(team)
    keys = [f"team_{team}_{s}" for s in seasons_for(before)]
    keys += [f"league_{lid}_{s}" for lid in league_ids or () for s in seasons_for(before, 2)]
    games = {}
    for key in keys:
        for rec in _cache_records(root, key):
            for g in rec.get("games") or ():
                try:
                    if team in (str(g[2]), str(g[3])) and V.utc(g[1]) < before:
                        games[str(g[0])] = (g[1], g[6] if len(g) > 6 else None)
                except (IndexError, TypeError, ValueError):
                    continue
    return [(fid, ko, lid) for fid, (ko, lid) in sorted(games.items(), key=lambda x: x[1][0], reverse=True)[:n]]


def stats_coverage(root, ids, cutoff=None):
    """How many of ``ids`` have stored statistics (received by ``cutoff`` if given) and provider xG."""
    have = xg = 0
    for fid in ids:
        rec = stats_record(root, fid, cutoff)
        if not rec or not rec.get("teams"):
            continue
        have += 1
        xg += has_xg(rec)
    return {"games": len(ids), "with_statistics": have, "with_provider_xg": xg}


def team_profile(games, team, before, *, stats=None, halftime=None, strength=None,
                 windows=(5, 10, 20, 50, 100)):
    """Attacking and defensive profile of ``team`` from its finished games before ``before``.

    Per window (last 5, 10, 20, 50, 100 games): goals for / against per game,
    the share of games with 0, 1, 2, 3, 4+ goals scored and conceded, clean
    sheets, conceding two or more, home and away splits, goals against what an
    opponent-adjusted model expected (``strength`` from ``v51_model.fit_strength``),
    and, where match statistics or half-time scores were collected, xG, shots on
    target, conversion and first-half share. Descriptive: no model weight.
    """
    before = V.utc(before).isoformat()
    team = str(team)
    own = sorted((g for g in games if g[1] < before and team in (str(g[2]), str(g[3]))), key=lambda g: g[1],
                 reverse=True)
    out = {"games_available": len(own)}
    for w in windows:
        sub = own[:w]
        if not sub:
            continue
        gf, ga, venue, adj_f, adj_a = [], [], [], [], []
        xg_f, xg_a, sot_f, sot_a, first_half = [], [], [], [], []
        goals_with_shots = []
        for g in sub:
            home = str(g[2]) == team
            f, a = (g[4], g[5]) if home else (g[5], g[4])
            gf.append(f)
            ga.append(a)
            venue.append("home" if home else "away")
            if strength is not None:
                try:
                    import v51_model as _M
                    lh, la = _M.match_rates(strength, str(g[2]), str(g[3]))
                    ef, ea = (lh, la) if home else (la, lh)
                    adj_f.append(f - ef)
                    adj_a.append(a - ea)
                except Exception:  # noqa: BLE001  teams outside the fit
                    pass
            st = ((stats or {}).get(str(g[0])) or {}).get("teams") or {}
            mine, theirs = (st.get("home"), st.get("away")) if home else (st.get("away"), st.get("home"))
            if mine and theirs:
                if mine.get("xg") is not None and theirs.get("xg") is not None:
                    xg_f.append(mine["xg"])
                    xg_a.append(theirs["xg"])
                if mine.get("shots_on_target") is not None and theirs.get("shots_on_target") is not None:
                    sot_f.append(mine["shots_on_target"])
                    sot_a.append(theirs["shots_on_target"])
                    goals_with_shots.append(f)
            ht = (halftime or {}).get(str(g[0]))
            if ht and f:
                first_half.append((ht[0] if home else ht[1]) / f)
        n = len(sub)

        def share(vals, k):
            return round(sum(1 for x in vals if (x >= 4 if k == 4 else x == k)) / n, 3)

        def mean(vals):
            return round(sum(vals) / len(vals), 3) if vals else None
        out[f"last_{w}"] = {
            "games": n, "goals_for": mean(gf), "goals_against": mean(ga),
            "scored_share": {str(k) + ("+" if k == 4 else ""): share(gf, k) for k in range(5)},
            "conceded_share": {str(k) + ("+" if k == 4 else ""): share(ga, k) for k in range(5)},
            "clean_sheets": round(sum(1 for x in ga if x == 0) / n, 3),
            "conceded_two_plus": round(sum(1 for x in ga if x >= 2) / n, 3),
            "home": {"games": venue.count("home"), "goals_for": mean([x for x, v in zip(gf, venue) if v == "home"]),
                     "goals_against": mean([x for x, v in zip(ga, venue) if v == "home"])},
            "away": {"games": venue.count("away"), "goals_for": mean([x for x, v in zip(gf, venue) if v == "away"]),
                     "goals_against": mean([x for x, v in zip(ga, venue) if v == "away"])},
            "goals_for_above_expected": mean(adj_f), "goals_against_above_expected": mean(adj_a),
            "xg_for": mean(xg_f), "xg_against": mean(xg_a), "games_with_xg": len(xg_f),
            "shots_on_target_for": mean(sot_f), "shots_on_target_against": mean(sot_a),
            "games_with_shots_on_target": len(sot_f), "games_missing_shots_on_target": n - len(sot_f),
            "conversion_per_shot_on_target": (round(sum(goals_with_shots) / sum(sot_f), 3)
                                               if sum(sot_f) > 0 else None),
            "first_half_goal_share": mean(first_half), "games_with_half_time": len(first_half)}
    return out
