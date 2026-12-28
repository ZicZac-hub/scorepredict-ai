"""Strict projection of API-Football facts. No forecast, provider tips, price or shortlist readers."""

from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import json, os, tempfile, hashlib

SYD = ZoneInfo("Australia/Sydney")
UTC = timezone.utc
VERSION = "V66-A.1"
BAD = (KeyError, TypeError, ValueError, IndexError, AttributeError, OverflowError)
VOID = {"PST", "ABD", "CANC", "AWD", "WO"}
FINAL = {"FT", "AET", "PEN"}


def utc(value):
    t = (
        value
        if isinstance(value, datetime)
        else datetime.fromisoformat(value.replace("Z", "+00:00"))
    )
    if t.utcoffset() is None:
        raise ValueError("no timezone")
    return t.astimezone(UTC)


def day(t):
    return utc(t).astimezone(SYD).date().isoformat()


def folder(root):
    return Path(root) / "zz_agents" / "v66"


def read(p, default=None):
    try:
        return json.loads(p.read_bytes())
    except (ValueError, OSError):
        return default


def encode(x):
    return json.dumps(
        x, sort_keys=True, allow_nan=False, separators=(",", ":")
    ).encode()


def digest(x):
    return hashlib.sha256(encode(x)).hexdigest()


def save(p, x, once=False):
    p.parent.mkdir(parents=True, exist_ok=True)
    # A mutable pointer may change repeatedly before Git publishes. Carry
    # each distinct previous version forward so a later mirror can catch up.
    if not once and p.is_file() and "v66" in p.parts and "zz_agents" in p.parts:
        base = next(a for a in p.parents if a.name == "v66")
        key = p.relative_to(base).as_posix()
        if not key.startswith(("history/", "storage/")):
            previous = read(p)
            if previous is None:
                raise ValueError("unreadable V66 record")
            if encode(previous) != encode(x):
                save(
                    base
                    / "history"
                    / key.removesuffix(".json")
                    / (digest(previous) + ".json"),
                    previous,
                    True,
                )
    with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(encode(x))
            f.flush()
            os.fsync(f.fileno())
            if once:
                os.link(tmp, p)
            else:
                os.replace(tmp, p)
            return True
        except FileExistsError:
            return False
        finally:
            tmp.unlink(missing_ok=True)


def ident(x):
    if not str(x).isascii() or not str(x).isdecimal() or not int(x):
        raise ValueError("bad ID")
    return int(x)


def valid(x, y):
    return type(x) == type(y) == int and min(x, y) >= 0 and x + y <= 20


def history(root, cut):
    """Each observation: received epoch, kickoff, id, home, away, goals, league, half, half receipt."""
    counts = Counter()
    obs = set()
    cache = Path(root) / "v47_pro_five" / "v51"
    for kind in ("league", "team"):
        for p in sorted(cache.glob("cache_*/" + kind + "_*.json")):
            r = read(p, {})
            if (
                not isinstance(r, dict)
                or p.stem != r.get("key")
                or not isinstance(r.get("games"), list)
            ):
                counts["bad_file"] += 1
                continue
            halves = r.get("halftime") or {}
            seen = r.get("seen") or {}
            for g in r["games"]:
                counts["copies"] += 1
                try:
                    fid, ko, h, a, x, y, l = g
                    start = utc(ko).timestamp()
                    fetched = utc(r["fetched_at_utc"]).timestamp()
                    at = utc(seen.get(str(fid)) or r["fetched_at_utc"]).timestamp()
                    fid, h, a, l = map(ident, (fid, h, a, l))
                    if (
                        h == a
                        or not valid(x, y)
                        or at < start + 90 * 60
                        or at > fetched
                    ):
                        raise ValueError()
                    if at > cut.timestamp():
                        counts["later"] += 1
                        continue
                    half = halves.get(str(fid))
                    ht = (
                        tuple(half)
                        if half and valid(*half) and half[0] <= x and half[1] <= y
                        else None
                    )
                    obs.add(
                        (at, start, fid, h, a, x, y, l, ht, fetched if ht else None)
                    )
                except BAD:
                    counts["invalid"] += 1
    counts["cache_ids"] = len({o[2] for o in obs})
    for p in (folder(root) / "raw").glob("*.json"):
        r = read(p, {})
        for row in r.get("fixtures", []):
            try:
                f = fixture(row, r["fetched_at_utc"])
                if f["status"] in FINAL and f["seen"] <= cut.timestamp():
                    obs.add(observation(f))
            except BAD:
                counts["bad_update"] += 1
    return sorted(obs, key=lambda x: (x[:8], x[8] or ())), dict(counts)


def observation(f):
    if not valid(*f["score"]) or f["seen"] < f["ko"] + 5400:
        raise ValueError("invalid regulation result")
    return (
        f["seen"],
        f["ko"],
        f["id"],
        f["h"],
        f["a"],
        *f["score"],
        f["l"],
        None,
        None,
    )


def known(obs, cut):
    byid = {}
    halves = {}
    for o in obs:
        if o[0] > cut:
            break
        key = o[2]
        prev = byid.get(key)
        if prev and prev[0] == o[0] and prev[1:8] != o[1:8]:
            byid[key] = None
        elif key not in byid or prev and o[0] > prev[0]:
            byid[key] = o
        if o[8] and o[9] <= cut and (key not in halves or o[9] > halves[key][9]):
            halves[key] = o
    return [
        (
            *o[:8],
            *(
                halves[o[2]][8:]
                if o[2] in halves and halves[o[2]][1:8] == o[1:8]
                else (None, None)
            ),
        )
        for o in byid.values()
        if o
    ]


def fixture(r, seen):
    h, a = map(ident, (r["home_team_id"], r["away_team_id"]))
    if h == a:
        raise ValueError("same team")
    ko = utc(r["kickoff_utc"])
    score = r.get("regulation_score") or {}
    return dict(
        id=ident(r["fixture_id"]),
        ko=ko.timestamp(),
        day=day(ko),
        seen=utc(seen).timestamp(),
        h=h,
        a=a,
        l=ident(r["league_id"]),
        league=str(r["league"]),
        home=str(r["home_team"]),
        away=str(r["away_team"]),
        status=r["status"],
        score=[score.get("home"), score.get("away")] if r["status"] in FINAL else None,
    )


def lists(root, archive=False):
    base = Path(root) / "v47_pro_five"
    paths = (
        base.glob("fixture_lists/*/*.json")
        if archive
        else (folder(root) / "raw").glob("*.json")
    )
    out = []
    errors = Counter()
    for p in sorted(paths):
        doc = read(p, {})
        try:
            at = utc(doc["fetched_at_utc"])
            rows = {}
            for r in doc["fixtures"]:
                try:
                    f = fixture(r, at)
                    if f["id"] in rows and rows[f["id"]] != f:
                        errors["conflicting ID"] += 1
                        rows[f["id"]] = None
                    else:
                        rows[f["id"]] = f
                except BAD:
                    errors["invalid fixture"] += 1
            out.append((at.timestamp(), doc["date"], [f for f in rows.values() if f]))
        except BAD:
            errors["invalid snapshot"] += 1
    return sorted(out, key=lambda x: x[0]), dict(errors)


def slate(snapshots, cut):
    dates = {}
    for t, d, rows in snapshots:
        if t > cut:
            break
        dates[d] = rows
    found = {}
    for rows in dates.values():
        for f in rows:
            if found.get(f["id"], {}).get("seen", -1) < f["seen"]:
                found[f["id"]] = f
    return found


def settlement_dates(base, now):
    """Refresh whole UTC dates with ungraded, overdue matches, without selecting by odds or results."""
    pending = set()
    for offset in range(3):
        date = (now.astimezone(SYD).date() - timedelta(days=offset)).isoformat()
        for selections, results in (
            ("decisions", "results"),
            ("market_locks", "market_results"),
        ):
            rec = read(base / selections / (date + ".json"))
            if not rec or not rec.get("pair"):
                continue
            grade = read(base / results / (date + ".json"), {})
            if grade.get("source_sha") != rec["sha"]:
                grade = {}
            for game in rec["games"]:
                if grade.get("matches", {}).get(str(game["id"]), {}).get("state") in (
                    "finished",
                    "void",
                ):
                    continue
                if 7200 <= now.timestamp() - game["ko"] <= 48 * 3600:
                    pending.add(str(datetime.fromtimestamp(game["ko"], UTC).date()))
    return pending


def collect(ctx, request=None):
    """Unfiltered UTC dates. Reuse the authorised data worker. No network at all without account headroom."""
    from types import SimpleNamespace
    from v51_sources import account_status
    from v47_worldwide import _compact
    from zz_agent_tools import priority_room

    if request is None:
        from api_football import _request as request
    key = ctx.env.get("API_FOOTBALL_KEY")
    base = folder(ctx.root)
    now = ctx.now
    usage = base / "usage" / (str(now.date()) + ".json")
    used = read(usage, {"calls": 0})
    if not key or used["calls"] >= 48:
        return {"state": "no key or daily cap"}
    dates = [str(now.date() + timedelta(days=i)) for i in range(-1, 9)]
    times = {d: t for t, d, _ in lists(ctx.root)[0]}
    due = [
        d
        for i, d in enumerate(dates)
        if now.timestamp() - times.get(d, 0) > 3600 * (2 if i < 3 else 12)
    ]
    pending = settlement_dates(base, now)
    overdue = sorted(d for d in pending if now.timestamp() - times.get(d, 0) >= 3600)
    due = sorted(set(due).union(overdue))
    if not due:
        return {"state": "current"}
    status = account_status(SimpleNamespace(key=key, request=request)) or {}
    room = priority_room(status)
    if not room or room <= 0 or not status.get("active"):
        return {"state": "quota reserved or unavailable"}
    if status["used_today"] >= 0.6 * status["limit_day"]:
        # Preserve the discovery stop. At most one result date per pass,
        # still counted against the same 48 requests and official reserve.
        if not overdue or room <= 1:
            return {"state": "quota reserved or unavailable"}
        due = [min(overdue, key=lambda d: times.get(d, 0))]
    n = 0
    for d in sorted(due, key=lambda d: (d not in overdue, times.get(d, 0)))[
        : min(3, 48 - used["calls"], room)
    ]:
        used["calls"] += 1
        save(usage, used)
        answer = request(
            key, "/fixtures", {"date": d}, with_metadata=True, max_cache_age_seconds=0
        )
        meta = answer["metadata"]
        if meta.get("stale") or not answer["data"]:
            continue
        at = utc(meta["retrieved_at_utc"])
        rows = []
        for item in answer["data"]:
            try:
                r = _compact(item)
                if str(utc(r["kickoff_utc"]).date()) != d:
                    continue
                if r["status"] in FINAL:
                    from v51_sources import compact_fixture

                    g = compact_fixture(item)
                    if not g:
                        continue
                    r["regulation_score"] = dict(home=g[4], away=g[5])
                fixture(r, at)
                rows.append(r)
            except BAD:
                continue
        if rows:
            save(
                base / "raw" / (d + "-" + at.strftime("%Y%m%dT%H%M%S%f") + ".json"),
                dict(
                    date=d,
                    fetched_at_utc=at.isoformat(),
                    measured=meta["fetched_at_utc"],
                    provider="API-Football",
                    fixtures=rows,
                ),
                True,
            )
            n += 1
    return {
        "state": "collected" if n else "no fresh answer",
        "dates": n,
        "used": used["calls"],
    }


def freeze_training(root, rows, key):
    """Keep the projected history, independent of mutable collector caches."""
    import base64, zlib

    path = folder(root) / "training" / (key + ".json")
    raw = encode(rows)
    if hashlib.sha256(raw).hexdigest() != key:
        raise ValueError("training mismatch")
    body = dict(
        sha=key,
        n=len(rows),
        codec="zlib",
        rows=base64.b64encode(zlib.compress(raw, 5)).decode("ascii"),
    )
    if not save(path, body, True) and read(path) != body:
        # Different compression libraries can produce different valid streams.
        frozen_training(root, dict(n=len(rows), digest=key))


def frozen_training(root, training):
    import base64, zlib

    key = training["digest"]
    if len(key) != 64 or any(c not in "0123456789abcdef" for c in key):
        raise ValueError("invalid training digest")
    path = folder(root) / "training" / (key + ".json")
    if not path.exists():
        return None
    body = read(path)
    blob = base64.b64decode(body["rows"], validate=True)
    dec = zlib.decompressobj()
    raw = dec.decompress(blob, 128 * 1024 * 1024)
    if not dec.eof or dec.unused_data or hashlib.sha256(raw).hexdigest() != key:
        raise ValueError("training snapshot damaged")
    rows = json.loads(raw)
    if len(rows) != training["n"] or body["n"] != len(rows) or body["sha"] != key:
        raise ValueError("training snapshot mismatch")
    return rows
