"""Descriptive shot quality from finished games. No scores or expected goals are imputed."""
from math import isfinite
from pathlib import Path

from zz_agent_tools import DIR, read, utc


# Independently collected public match reports. A duplicate publisher does not add a game.
# Bind both participants, fixture, time and reporting side. Keep conflicts visible.
REVIEWED = "2026-12-30T07:52:24+00:00"
REPORTS = {
    "1611421": ("904", "10780", "2026-12-26T17:00Z", "904", "Akbou", [
        ("Slott", 17, 13, None, "https://slott.com/bets/soccer/algeria/ligue-1/1970324854769126-cr-belouizdad-olympique-akbou"),
        ("SBK Scores", 19, 12, None, "https://sbkscores.com/en-GB/football/2026-12-26/cr-belouizdad-vs-olympique-akbou")]),
    "1611477": ("904", "918", "2026-12-22T19:00Z", "904", "JS Kabylie", [
        ("YSscores", 10, 7, None, "https://www.ysscores.com/en/match/5989908/CR-Belouizdad-vs-JS-Kabylie-events"),
        ("SBK Scores", 13, 7, None, "https://sbkscores.com/en-US/soccer/2026-12-22/cr-belouizdad-vs-js-kabylie")]),
    "1653769": ("904", "8064", "2026-12-18T19:00Z", "904", "Maniema", [
        ("YSscores", 12, 2, 9, "https://www.ysscores.com/en/match/49572903/CR-Belouizdad-vs-AS-Maniema-Union-statics"),
        ("Yalla Shoot", 12, 2, 9, "https://yallashoot-arab.com/en/match/CR-Belouizdad-vs-AS-Maniema-Union-49572903/statistics")]),
    "1611476": ("911", "907", "2026-12-18T16:00Z", "911", "MC Oran", [
        ("Stats Room", 15, 9, None, "https://statsroom.com/match/cs-constantine-vs-mc-oran-19789013"),
        ("SBK Scores", 17, 9, None, "https://sbkscores.com/en-US/soccer/2026-12-18/cs-constantine-vs-mc-oran")]),
    "1611473": ("10777", "911", "2026-12-04T16:45Z", "911", "MB Rouissat", [
        ("Stats Room", 4, 4, None, "https://statsroom.com/match/mb-rouissat-vs-cs-constantine-19789028")]),
}


def public_reports(g, team, at):
    record = REPORTS.get(str(g["fixture_id"]))
    if not record or utc(REVIEWED) > at:
        return []
    hid, aid, kickoff, sid, opponent, rows = record
    if (hid, aid, utc(kickoff), sid) != (str(g["home_id"]), str(g["away_id"]), utc(g["kickoff_utc"]), team):
        return []
    return [{"at": REVIEWED, "source": title, "opponent": opponent, "shots": shots, "shots_on_target": target,
             "shots_inside_box": box, "url": url} for title, shots, target, box, url in rows]


def _count(value):
    return (type(value) in (int, float) and isfinite(value) and
            0 <= value <= 200 and int(value) == value)


def _usable(row):
    return (_count(row.get("shots")) and _count(row.get("shots_on_target")) and
            row["shots_on_target"] <= row["shots"])


def compact(item):
    """Alternate observations from the player collector's existing batch.
    Use team totals when present. Player totals need complete minutes and shot
    entries for every participant, including an explicit zero for no shots.
    """
    from v51_sources import parse_statistics
    teams = item.get("teams") or {}
    ids = [str((teams.get(k) or {}).get("id") or "") for k in ("home", "away")]
    if not all(t.isdigit() for t in ids) or ids[0] == ids[1]:
        return {}
    result = {}
    stats = parse_statistics(item.get("statistics"), *ids)
    for side, team in zip(("home", "away"), ids):
        row = stats.get(side) or {}
        if _usable(row):
            result[team] = {k: int(row[k]) for k in ("shots", "shots_on_target", "shots_inside_box")
                            if _count(row.get(k)) and row[k] <= row["shots"]}
            result[team]["source"] = "team stats"
    for squad in item.get("players") or []:
        tid = str((squad.get("team") or {}).get("id"))
        if tid not in ids or tid in result:
            continue
        taken = {}
        for person in squad.get("players") or []:
            stats = (person.get("statistics") or [{}])[0]
            minutes = (stats.get("games") or {}).get("minutes")
            if minutes == 0:
                continue
            pid = (person.get("player") or {}).get("id")
            shots = stats.get("shots") or {}
            if (not pid or pid in taken or not _count(minutes) or not _count(shots.get("total"))
                    or not _count(shots.get("on")) or shots["on"] > shots["total"]):
                break
            taken[pid] = shots
        else:
            if len(taken) >= 11:
                result[tid] = {"shots": sum(x["total"] for x in taken.values()),
                               "shots_on_target": sum(x["on"] for x in taken.values()), "source": "player totals"}
    return result


def history(root, games, team, at):
    """One observation per match from the last 20. Duplicated feeds never count twice."""
    from v51_sources import stats_record
    team, at = str(team), utc(at)
    past = {str(g["fixture_id"]): g for g in games if team in (str(g["home_id"]), str(g["away_id"]))
            and utc(g["kickoff_utc"]) < at}
    rows, conflicts, reports = [], [], []
    for fid, g in sorted(past.items(), key=lambda kv: utc(kv[1]["kickoff_utc"]), reverse=True)[:20]:
        if not fid.isdigit():
            continue
        ko = utc(g["kickoff_utc"])
        side = "home" if str(g["home_id"]) == team else "away"
        observations = public_reports(g, team, at)
        reports.extend(observations)
        try:
            record = stats_record(root, fid, at) or {}
            row = (record.get("teams") or {}).get(side) or {}
            if record.get("key") == "stats_" + fid and _usable(row) and ko < utc(record["fetched_at_utc"]) <= at:
                observations.append({**row, "source": "team stats", "at": record["fetched_at_utc"]})
            saved = read(Path(root) / DIR / "player_games" / (fid + ".json")) or {}
            other = (saved.get("shots") or {}).get(team) or {}
            if (_usable(other) and str(saved.get("fixture_id")) == fid and utc(saved["kickoff"]) == ko
                    and ko < utc(saved["seen_at"]) <= at):
                observations.append({**other, "at": saved["seen_at"]})
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
            pass
        if not observations:
            continue
        if len({(r["shots"], r["shots_on_target"]) for r in observations}) > 1:
            conflicts.append(fid)
            continue
        row = observations[0]
        boxes = {r.get("shots_inside_box") for r in observations if _count(r.get("shots_inside_box"))
                 and r["shots_inside_box"] <= row["shots"]}
        rows.append({"id": fid, "shots": int(row["shots"]), "target": int(row["shots_on_target"]),
                     "box": int(next(iter(boxes))) if len(boxes) == 1 else None,
                     "sources": [[r["source"], r["at"]] for r in observations]})
    shots = sum(r["shots"] for r in rows)
    target = sum(r["target"] for r in rows)
    boxes = [r for r in rows if r["box"] is not None]
    box_shots = sum(r["shots"] for r in boxes)
    return {"games": len(rows), "looked_at": min(len(past), 20), "shots": shots if rows else None,
            "target": target if rows else None, "on_target_rate": round(target / shots, 4) if shots else None,
            "inside_box_rate": round(sum(r["box"] for r in boxes) / box_shots, 4) if box_shots else None,
            "box_games": len(boxes), "observations": rows, "conflicts": conflicts, "reports": reports}
