"""The only door to RapidAPI: one key, known hosts, and a hard stop before any plan's included requests run out.

RapidAPI is a marketplace. One key opens every API its owner subscribed to, and each has its own host, plan and allowance. Some plans
charge for every request above the allowance, so this client never goes there:

* only hosts in ``data/rapidapi/catalogue.json`` are asked, and only below ``.p.rapidapi.com``. Redirects are not followed, because
  that could carry the key to somebody else;
* every answer's ``x-ratelimit-…-remaining`` headers are kept (``usage.json``, or the caller's own ``place``). At ``KEEP`` of an allowance the host is closed until
  its reset. Every billing object counts, not only "requests";
* an API whose plan has not been seen yet may be asked ``UNKNOWN_A_DAY`` times a UTC day at most;
* nothing here can subscribe, upgrade or pay. RapidAPI offers no such request to a consumer key, and none is written.

The key is read from ``RAPIDAPI_KEY`` only. It is never stored, printed or put into an address.
"""
from datetime import datetime, timedelta, timezone
import json
import math
import os
from pathlib import Path
import re
import tempfile

VERSION = "rapidapi-client-1"
UTC = timezone.utc
DIR = "rapidapi"
HOST = re.compile(r"[a-z0-9][a-z0-9-]{0,80}\.p\.rapidapi\.com")
KEEP = .10                                   # of every allowance stays unused
LEAST_KEPT = 2                               # and never fewer requests than this
UNKNOWN_A_DAY = 1                            # requests to a host whose allowance no header has named yet
TIMEOUT = 15
LARGEST = 12_000_000                         # bytes of one answer
STATES = ("subscribed", "not subscribed", "no such API", "key refused", "rate limited", "failed", "unclear")


def utc(value):
    at = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if at.utcoffset() is None:
        raise ValueError("no time zone")
    return at.astimezone(UTC)


def read(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write(path, body):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(dir=path.parent, suffix=".part")
    with os.fdopen(handle, "w", encoding="utf-8") as out:
        json.dump(body, out, ensure_ascii=False, indent=1, sort_keys=True, allow_nan=False)
        out.write("\n")
    os.replace(name, path)
    return path


def catalogue(root):
    """{host: entry}. An entry with an address outside RapidAPI is refused, whoever wrote it."""
    rows = (read(Path(root)/DIR/"catalogue.json") or {}).get("apis") or []
    return {r["host"]: r for r in rows if isinstance(r, dict) and HOST.fullmatch(str(r.get("host")))}


def allowances(headers):
    """{billing object: {limit, remaining, reset_seconds}} from an answer's headers.

    ``x-ratelimit-limit`` without a name is the speed limit of a few seconds and not an allowance."""
    found = {}
    for name, value in dict(headers or {}).items():
        m = re.fullmatch(r"x-(?:ratelimit|rate-limit)-(.+)-(limit|remaining|reset)", str(name).casefold())
        if not m:
            continue
        try:
            number = float(str(value).split(",")[0])
        except ValueError:
            continue
        if math.isfinite(number):
            found.setdefault(m[1], {})[{"limit": "limit", "remaining": "remaining", "reset": "reset_seconds"}[m[2]]] = int(number)
    return {k: v for k, v in found.items() if "remaining" in v}


def state_of(status, body):
    """What an answer says about the subscription. ``body``: the decoded answer or its text."""
    said = str((body.get("message") or body.get("messages") or "") if isinstance(body, dict) else body or "").casefold()[:400]
    if "not subscribed" in said:
        return "not subscribed"
    if "invalid api key" in said or status == 401 and "key" in said:
        return "key refused"
    if "api doesn't exist" in said or "api does not exist" in said or "host you've provided is invalid" in said or "api unreachable" in said:
        return "no such API"
    if status == 429 or "exceeded the" in said and "quota" in said:
        return "rate limited"
    if re.search(r"endpoint .{0,200}does not exist", said) or 200 <= status < 300:
        return "subscribed"
    return "failed" if status >= 500 else "unclear"


class Closed(RuntimeError):
    """This request may not be sent. The reason is the text."""


class Rapid:
    """Counted requests. ``send(url, headers, params) -> (status, headers, body)`` is the network or a test's own."""

    def __init__(self, root, now=None, env=os.environ, send=None, place=None):
        self.root, self.clock = Path(root), now
        self._key = str(env.get("RAPIDAPI_KEY") or "").strip()
        self.send, self.known = send or _send, catalogue(root)
        self.path = Path(place) if place else self.root/DIR/"usage.json"
        self.usage = read(self.path) or {"version": VERSION, "hosts": {}}
        self.sent = 0

    def now(self):
        return utc(self.clock() if callable(self.clock) else self.clock or datetime.now(UTC))

    def has_key(self):
        return bool(self._key)

    def usual_form(self):
        """Whether the key looks like RapidAPI's: 50 letters and digits with "msh" and "jsn" inside. Says nothing else about it."""
        return bool(re.fullmatch(r"[0-9a-z]{10}msh[0-9a-z]+jsn[0-9a-z]{12}", self._key)) and len(self._key) == 50

    def why_not(self, host, ask_plan=False):
        """Why this host may not be asked now, or None. ``ask_plan``: a look whether the key is subscribed at all."""
        if not self._key:
            return "no RAPIDAPI_KEY"
        if not HOST.fullmatch(str(host)) or host not in self.known:
            return "a host that is not in the catalogue"
        row, now = self.usage["hosts"].get(host) or {}, self.now()
        until = row.get("closed_until")
        # A subscription can be made at any moment, so a look for one is not held back by an earlier "not subscribed".
        if until and now < utc(until) and not (ask_plan and row.get("last_state") in ("not subscribed", "no such API", "key refused")):
            return "closed until " + until
        for name, a in (row.get("allowances") or {}).items():
            if a.get("resets_at") and now >= utc(a["resets_at"]):
                continue                     # a new period: the next answer names the new allowance
            if a["remaining"] <= max(LEAST_KEPT, math.ceil(KEEP*(a.get("limit") or 0))):
                return f"only {a['remaining']} of {a.get('limit')} included {name} are left. More could cost money"
        today = now.date().isoformat()
        if not ask_plan and not row.get("allowances") and (row.get("sent") or {}).get(today, 0) >= UNKNOWN_A_DAY:
            return "its plan names no allowance, so more could cost money"
        return None

    def get(self, host, path, params=None, ask_plan=False):
        """{status, state, body, received, host, path, params}. Raises ``Closed`` instead of sending what may cost money."""
        why = self.why_not(host, ask_plan)
        if why:
            raise Closed(f"{host}: {why}")
        if not re.fullmatch(r"/[A-Za-z0-9_./%:,~-]*", path) or ".." in path or self._key in path or self._key in str(params):
            raise Closed(f"{host}: an address that is not allowed")
        now = self.now()
        row = self.usage["hosts"].setdefault(host, {})
        today = now.date().isoformat()
        row["sent"] = {d: n for d, n in (row.get("sent") or {}).items() if d >= (now - timedelta(days=40)).date().isoformat()}
        row["sent"][today] = row["sent"].get(today, 0) + 1
        self.sent += 1
        write(self.path, self.usage)         # counted before it is sent: a crash never makes a request free
        try:
            status, headers, body = self.send(f"https://{host}{path}", {"x-rapidapi-key": self._key, "x-rapidapi-host": host, "accept": "application/json"}, params or {})
        except Exception as exc:             # noqa: BLE001  the type only: a provider's text could repeat the address
            row.update(last_state="failed", last_error=type(exc).__name__, last_at=now.isoformat())
            write(self.path, self.usage)
            return {"status": 0, "state": "failed", "body": None, "received": now.isoformat(), "host": host, "path": path, "params": params or {}, "error": type(exc).__name__}
        got, state = self.now(), state_of(status, body)
        found = allowances(headers)
        if found:
            row["allowances"] = {k: {**v, "resets_at": (got + timedelta(seconds=v["reset_seconds"])).isoformat() if v.get("reset_seconds", 0) > 0 else None} for k, v in found.items()}
        if state == "rate limited":
            row["closed_until"] = (got + timedelta(minutes=30)).isoformat()
        elif state in ("not subscribed", "key refused", "no such API"):
            row["closed_until"] = (got + timedelta(hours=20)).isoformat()
            row.pop("allowances", None)
        else:
            row.pop("closed_until", None)
        row.update(last_state=state, last_status=status, last_at=got.isoformat())
        write(self.path, self.usage)
        return {"status": status, "state": state, "body": body, "received": got.isoformat(), "host": host, "path": path, "params": params or {}, "allowances": found}

    def hide(self, text):
        return str(text).replace(self._key, "[hidden]") if self._key else str(text)


def _send(url, headers, params):
    import requests
    with requests.get(url, headers=headers, params=params, timeout=TIMEOUT, allow_redirects=False, stream=True) as r:
        raw = r.raw.read(LARGEST + 1, decode_content=True)
        if len(raw) > LARGEST:
            raise ValueError("answer too large")
        text = raw.decode("utf-8", "replace")
        try:
            body = json.loads(text)
        except ValueError:
            body = text[:2000]
        return r.status_code, dict(r.headers), body


__all__ = ["Closed", "Rapid", "STATES", "allowances", "catalogue", "read", "state_of", "utc", "write"]
