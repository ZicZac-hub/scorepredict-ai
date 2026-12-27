"""A separate, pre-match absence sensitivity test for both engines. No production weights."""
from datetime import date, timedelta
from pathlib import Path
import re
import unicodedata

import v64_model as model
from zz_agent_tools import DIR, read, utc


def _name(s):
    return " ".join(re.findall(r"[a-z0-9]+", unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()))


def _reports(root, f, cutoff):
    """Use each service's last complete search known by the cutoff. Never use the merged website text."""
    doc = read(Path(root) / DIR / "news" / (str(f["fixture_id"]) + ".json")) or {}
    if (str(doc.get("fixture_id")) != str(f["fixture_id"]) or doc.get("home") != f["home_team"]
            or doc.get("away") != f["away_team"] or utc(doc["kickoff"]) != utc(f["kickoff_utc"])):
        return {}
    latest, players = {}, {}
    for check in doc.get("checks", []):
        at, service = utc(check["received"]), check["service"]
        if service in ("gemini", "openai") and cutoff - timedelta(hours=12) <= at <= cutoff:
            if service not in latest or at > utc(latest[service]["received"]):
                latest[service] = check
    for service, check in latest.items():
        for item in check["out"]:
            day, name = date.fromisoformat(item["said"]), _name(item["player"])
            if not cutoff.date() - timedelta(days=7) <= day <= utc(check["received"]).date() or len(name.split()) < 2:
                continue
            domains = set()
            for _, url in item["sources"]:
                host = re.fullmatch(r"https://([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})(?:[/?#].*)?", url)
                if host:
                    domains.add(host[1].lower().removeprefix("www."))
            if domains:
                players.setdefault((item["side"], name), {})[service] = {
                    "received": check["received"], "domains": sorted(domains)}
    return {key: rows for key, rows in players.items()
            if len(rows) == 2 and len({d for row in rows.values() for d in row["domains"]}) >= 2}


def _scorers(root, team, cutoff):
    """Require a unique player identity and at least two goals in five or more stored line-ups."""
    rows = []
    for path in (Path(root) / DIR / "player_games").glob("[0-9]*.json"):
        r = read(path)
        if r and r.get("xi", {}).get(team) and path.stem == r.get("fixture_id") and utc(r["kickoff"]) < utc(r["seen_at"]) <= cutoff:
            rows.append(r)
    recent = sorted(rows, key=lambda r: r["kickoff"], reverse=True)[:15]
    names, goals = {}, {}
    if len(recent) < 5:
        return set()
    for r in recent:
        for pid, name in r["xi"][team]:
            names.setdefault(_name(name), set()).add(pid)
        for e in r["events"]:
            if (e.get("type") == "Goal" and e.get("detail") not in ("Own Goal", "Missed Penalty")
                    and e.get("team") == team and e.get("player")):
                pid, name = e["player"]
                names.setdefault(_name(name), set()).add(pid)
                goals[pid] = goals.get(pid, 0) + 1
    return {name for name, ids in names.items() if len(ids) == 1 and goals.get(next(iter(ids)), 0) >= 2}


def evidence(root, ref, shadow, cutoff):
    out = []
    for i, (primary, other) in enumerate(zip(ref["legs"], shadow["legs"])):
        f = primary["fixture"]
        if primary.get("player_adjustment") or primary.get("lineup") or other["news"]["lineups_confirmed"]:
            continue
        reports = _reports(root, f, cutoff)
        for side in ("home", "away"):
            if not any(s == side for s, _ in reports):
                continue
            scorers = _scorers(root, str(f[side + "_team_id"]), cutoff)
            for name in sorted(scorers):
                if (side, name) in reports:
                    out.append({"leg": i, "side": side, "player": name, "checks": reports[side, name]})
    return out


def trial(root, ref, shadow, cutoff, lines_of):
    """Fixed stress test. A 2% log tilt per corroborated scorer, capped at 4% per side."""
    facts = evidence(root, ref, shadow, cutoff)
    if not facts:
        return {"state": "no qualifying absence"}
    result = {"state": "tested", "evidence": facts}
    for key, rec in (("v63", ref), ("v64", shadow)):
        grids = []
        for i, leg in enumerate(rec["legs"]):
            shifts = [-.02 * min(2, sum(x["leg"] == i and x["side"] == side for x in facts)) for side in ("home", "away")]
            grids.append(model.tilt(model.grid(leg["grid"]), *shifts))
        got = lines_of(*grids)
        if not got:
            return {"state": "insufficient exact grid"}
        result[key] = {"lines": got["lines"], "coverage": got["any_line"]}
    return result
