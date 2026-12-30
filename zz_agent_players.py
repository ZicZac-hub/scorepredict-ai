"""Player facts counted from the provider's own match records (owner, 25 Dec 2026: "do research online for missing
data and fullfill it").

API-Football has no player statistics for leagues such as Tunisia's, but it does have each match's line-ups, goals and
cards. This counts them for the official matches' teams: who scores, who starts, who was sent off last time. One
request returns up to 20 finished matches, a finished match is asked for once, and the task has its own small cap.
When the batch includes shots, keep the measured counts for the dossier. Never infer xG from them.

Also used for identity checks in the private absence experiment.
"""
from __future__ import annotations

from collections import Counter
from datetime import timedelta
from html import unescape
from pathlib import Path

from zz_agent_tools import DIR, Unavailable, read, utc, write

FOLDER = "player_games"
GROUP, PER_RUN, DAY_LIMIT = 20, 3, 30          # matches in one request, requests in one task and in one UTC day
LAST = 15                                      # the team's latest matches of the season
DONE = {"FT", "AET", "PEN"}
AGAIN = timedelta(hours=24)                    # an empty record may be filled in later
KEEP = timedelta(days=200)
NO_GOAL = {"Missed Penalty", "Own Goal"}


def folder(root):
    return Path(root) / DIR / FOLDER


def games(root, team, kickoff):
    """The team's stored matches of this season before ``kickoff``, newest first: [(id, day, goals for)]."""
    import v51_sources as S
    ko = utc(kickoff)
    for season in (ko.year, ko.year - 1):
        rows = (S.cached(root, f"team_{team}_{season}") or {}).get("games") or []
        rows = [(str(g[0]), str(g[1]), g[4] if str(g[2]) == str(team) else g[5]) for g in rows
                if str(team) in (str(g[2]), str(g[3])) and utc(g[1]) < ko]
        if rows:
            return sorted(rows, key=lambda g: g[1], reverse=True)[:LAST]
    return []


def _who(p):
    p = p or {}
    return [str(p["id"]), unescape(str(p.get("name") or "")).strip()[:60]] if p.get("id") and p.get("name") else None


def compact(item, now):
    """The part of one provider answer that is kept, or None while the match is not finished."""
    fixture = item.get("fixture") or {}
    if (fixture.get("status") or {}).get("short") not in DONE:
        return None
    xi = {str((side.get("team") or {}).get("id")): [w for w in (_who((p or {}).get("player")) for p in side.get("startXI") or []) if w]
          for side in item.get("lineups") or []}
    events = [{"minute": (e.get("time") or {}).get("elapsed"), "team": str((e.get("team") or {}).get("id")), "type": e.get("type"),
               "detail": e.get("detail"), "player": _who(e.get("player")), "assist": _who(e.get("assist"))}
              for e in item.get("events") or [] if e.get("type") in ("Goal", "Card")]
    import v65_shots
    try:
        shots = v65_shots.compact(item)
    except (TypeError, ValueError, KeyError, AttributeError, OverflowError, IndexError):
        shots = {}  # Bad optional stats must not discard a valid card or starting XI.
    return {"shots": shots, "fixture_id": str(fixture.get("id")), "kickoff": utc(fixture["date"]).isoformat(), "xi": xi, "events": events,
            "seen_at": utc(now).isoformat()}


def _known(root, fid, now):
    saved = read(folder(root) / (fid + ".json"))
    if not isinstance(saved, dict):
        return None
    return None if not (saved["xi"] or saved["events"]) and now - utc(saved["seen_at"]) > AGAIN else saved


def team_facts(root, team, kickoff):
    """What the stored match records say about one team, with how many matches and goals they cover."""
    rows = games(root, team, kickoff)
    found = [(g, read(folder(root) / (g[0] + ".json"))) for g in rows]
    found = [(g, r) for g, r in found if isinstance(r, dict) and (r["xi"].get(str(team)) or r["events"])]
    if not found:
        return None
    names, goals, assists, yellow, red, starts = {}, Counter(), Counter(), Counter(), Counter(), Counter()
    for _, r in found:
        for pid, name in r["xi"].get(str(team)) or []:
            names[pid], starts[pid] = name, starts[pid] + 1
        for e in r["events"]:
            if e["team"] != str(team) or not e["player"]:
                continue
            pid, name = e["player"]
            names.setdefault(pid, name)
            if e["type"] == "Goal" and e["detail"] not in NO_GOAL:
                goals[pid] += 1
                if e["assist"]:
                    names.setdefault(*e["assist"])
                    assists[e["assist"][0]] += 1
            elif e["type"] == "Card":
                (yellow if e["detail"] == "Yellow Card" else red)[pid] += 1
    best = sorted(goals, key=lambda p: (-goals[p], -assists[p], names[p]))
    line_ups = sum(bool(r["xi"].get(str(team))) for _, r in found)
    # Only the team's latest match of all: a red card before that has been served or is out of these records.
    last = found[0][1] if found[0][0] == rows[0] else None
    off = sorted({e["player"][1] for e in (last or {}).get("events", []) if e["team"] == str(team) and e["type"] == "Card"
                  and e["player"] and e["detail"] != "Yellow Card"})
    return {"matches": len(found), "of": len(rows), "line_ups": line_ups, "goals_named": sum(goals.values()), "goals": sum(g[2] for g, _ in found),
            "scorers": [[names[p], goals[p], assists[p]] for p in best[:4]],
            "regulars": sum(n * 3 >= line_ups * 2 for n in starts.values()) if line_ups >= 3 else None, "players_started": len(starts),
            "sent_off_last": off, "last_known": last is not None,
            "cards": [[names[p], yellow[p], red[p]] for p in sorted({*yellow, *red}, key=lambda p: (-red[p], -yellow[p], names[p]))[:3]]}


def collect(ctx, request=None):
    """zz-data: fetch the finished matches of the official teams that are not stored yet."""
    from datetime import datetime, timezone
    import zz_agent_matches as matches
    from api_football import ProviderQuotaError
    root, now, base = ctx.root, ctx.now, folder(ctx.root)
    sides = [(f, str(f[side + "_team_id"])) for why, f in matches.targets(root, now) if why in ("official", "unofficial")
             for side in ("home", "away")]
    wanted = list(dict.fromkeys(g[0] for f, team in sides for g in games(root, team, f["kickoff_utc"])))
    todo = [fid for fid in wanted if _known(root, fid, now) is None]
    used = read(base / "usage.json") or {}
    used = used if used.get("day") == now.date().isoformat() else {"day": now.date().isoformat(), "requests": 0}
    stored = 0
    if todo and used["requests"] < DAY_LIMIT:
        key = ctx.env.get("API_FOOTBALL_KEY")
        if not key and request is None:
            raise Unavailable("no API-Football key on this machine")
        if request is None:
            from api_football import _request as request
        for start in range(0, min(len(todo), GROUP * PER_RUN), GROUP):
            if used["requests"] >= DAY_LIMIT:
                break
            group = todo[start:start + GROUP]
            used["requests"] += 1
            write(base / "usage.json", used)
            try:
                data = request(key, "/fixtures", {"ids": "-".join(group)}, with_metadata=True, max_cache_age_seconds=0)["data"]
            except ProviderQuotaError:
                raise Unavailable("API-Football refused more requests; the match records stay due") from None
            for item in data or []:
                try:
                    rec = compact(item, now if ctx.o.fixed else datetime.now(timezone.utc))
                except (KeyError, TypeError, ValueError, AttributeError):
                    continue
                if rec and rec["fixture_id"] in group:
                    write(base / (rec["fixture_id"] + ".json"), rec)
                    stored += 1
    for path in base.glob("*.json"):
        saved = read(path) or {}
        if saved.get("kickoff") and now - utc(saved["kickoff"]) > KEEP:
            path.unlink()
    have = sum(_known(root, fid, now) is not None for fid in wanted)
    return {"summary": f"{have} of {len(wanted)} match records stored for {len(sides)} teams, {used['requests']} of {DAY_LIMIT} requests used today",
            "metrics": {"wanted": len(wanted), "have": have, "stored_now": stored, "requests_today": used["requests"], "live_change": False}}
