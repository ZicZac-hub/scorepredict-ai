"""Supplemental measurements. Never used to choose teams, estimate goal rates or change lines."""

from collections import Counter
from pathlib import Path
import math
from v66_data import BAD, utc, read, digest, ident


def availability(cache, f, cut):
    source = cache / "evidence" / str(f["id"])
    out = {}
    for part in ("lineups", "injuries"):
        for path in sorted(source.glob(part + "_*.json")):
            doc = read(path, {})
            try:
                t = utc(doc["seen_at_utc"]).timestamp()
                if (
                    t > cut
                    or t >= f["ko"]
                    or doc.get("backfilled")
                    or doc["job"] != "live"
                    or doc["part"] != part
                    or ident(doc["fixture_id"]) != f["id"]
                    or t <= out.get(part, {}).get("seen", -1)
                    or digest({k: v for k, v in doc.items() if k != "record_sha256"})
                    != doc["record_sha256"]
                ):
                    continue
                sides = [doc["teams"][s] for s in ("home", "away")]
                common = dict(
                    seen=t, age_seconds=cut - t, source="API-Football", measured=None
                )
                if part == "lineups":
                    ids = [[ident(i) for i in s["ids"]] for s in sides]
                    if all(len(set(v)) == len(v) == 11 for v in ids) and not set(
                        ids[0]
                    ).intersection(ids[1]):
                        out[part] = dict(
                            common,
                            starters=ids,
                            formation=[s.get("formation") for s in sides],
                        )
                elif any(sides):
                    out[part] = dict(
                        common,
                        reported=[
                            [
                                dict(
                                    player=ident(p["id"]),
                                    missing=str(p.get("type", ""))
                                    .lower()
                                    .startswith("missing"),
                                    suspension="suspen"
                                    in str(p.get("reason", "")).lower(),
                                )
                                for p in side
                            ]
                            for side in sides
                        ],
                    )
            except BAD:
                continue
    return out


def measured(cache, rows, team, cut):
    """The newest direct measurements for up to 20 prior games, with per-metric denominators."""
    samples = []
    players = Counter()
    for row in rows[-20:]:
        best = None
        for kind in ("cache_live", "cache_research"):
            key = "stats_" + str(row[2])
            r = read(cache / kind / (key + ".json"), {})
            if not r or r.get("key") != key:
                continue
            for rec in [r, *(r.get("versions") or [])]:
                try:
                    at = utc(rec["fetched_at_utc"]).timestamp()
                    if not row[1] + 5400 <= at <= cut or best and best[0] >= at:
                        continue
                    if rec.get("source") not in (
                        "api_football_fixtures_ids",
                        "api_football",
                        "api_football_statistics",
                    ):
                        continue
                    if not all(rec["teams"].get(s) for s in ("home", "away")):
                        continue
                    best = (at, rec)
                except BAD:
                    continue
        if not best:
            continue
        at, rec = best
        a, b = ("home", "away") if row[3] == team else ("away", "home")
        item = dict(id=row[2], kickoff=row[1], received=at, age_seconds=cut - at)
        for key in (
            "xg",
            "shots",
            "shots_on_target",
            "corners",
            "saves",
            "goals_prevented",
            "possession",
        ):
            for name, side in ((key, a), (key + "_against", b)):
                value = rec["teams"][side].get(key)
                if (
                    type(value) in (int, float)
                    and math.isfinite(value)
                    and (key == "goals_prevented" or value >= 0)
                ):
                    item[name] = value
        for player in (rec.get("players") or {}).get(str(team), []):
            try:
                if type(player[3]) == int and 0 < player[3] <= 130:
                    players[ident(player[0])] += player[3]
            except BAD:
                continue
        samples.append(item)
    return dict(
        source="API-Football",
        games=samples,
        minutes=players.most_common(16),
        measured_xg=sum("xg" in r for r in samples),
    )
