"""Private, read-only comparisons of sealed V65 and V67 match forecasts and official doubles.

Use the actual issue times for settlement. Matching the same fixture does not imply the
same cutoff. A comparison never creates a new forecast or substitutes a different pair.
"""
from collections import Counter
import json

import numpy as np

import v66_data as raw
import v67_config as C
import v67_math as X
import v67_select as S
from v66_scoreboard import measure, wilson


def _intact(rec, field):
    return isinstance(rec, dict) and rec.get(field) == raw.digest({k: v for k, v in rec.items() if k != field})


def _identity(f):
    return (f["provider"], str(f["fixture_id"]), str(f["home_team_id"]), str(f["away_team_id"]), C.utc(f["kickoff_utc"]))


def official_rows(root, day, now):
    """V65 rows link to their team's identity by the digest of the original game."""
    file = C.Path(root) / "zz_agents/v65/register" / f"{day}.jsonl"
    rows, rejected, duplicates = {}, 0, set()
    if not file.is_file():
        return rows, rejected
    for text in file.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(text)
            fid = str(row["fixture"])
            if not fid.isdecimal() or not _intact(row, "sha256") or row["inputs"] != "accepted-prices-1":
                raise ValueError("not a sealed accepted-price forecast")
            game = C.read(C.Path(root) / "v47_pro_five/v52_game_sets" / day / f"{fid}.json")
            if (not _intact(game, "record_sha256") or row["source_sha256"] != game["record_sha256"]
                    or game["status"] != "frozen" or game["prospective"] is not True):
                raise ValueError("no matching game")
            key = _identity(game["fixture"])
            cutoff, made = C.utc(row["cutoff"]), C.utc(row["made"])
            if (key[0] != "API-Football" or key[1] != fid or key[4] != C.utc(row["kickoff"])
                    or day != row["day"] or day != game["sydney_date"] or day != C.sydney_day(key[4])
                    or cutoff != C.utc(game["cutoff_utc"]) or not cutoff <= C.utc(game["predicted_at_utc"]) <= made < key[4]
                    or made > now):
                raise ValueError("identity or time")
            if key in rows and rows[key]["sha256"] != row["sha256"]:
                duplicates.add(key)
            rows[key] = row
        except C.BAD:
            rejected += 1
    return {k: r for k, r in rows.items() if k not in duplicates}, rejected + len(duplicates)


def _totals(rows):
    if not rows:
        return {"n": 0}
    n = len(rows)
    hits = sum(item["result"] for item in rows)
    return {"n": n, "hits": hits, "range": wilson(hits, n),
            **{k: round(sum(item[k] for item in rows)/n, 6) for k in ("result_loss", "result_brier", "loss", "brier")}}


def matches(root, now, rows, found):
    official, seen, counts, by_day = {}, set(), Counter(), Counter()
    scores = {"V65": [], "V67": [], "V65 market": []}
    for row in rows:
        if "q" not in row:
            continue
        day = row["day"]
        if day not in official:
            official[day], bad = official_rows(root, day, now)
            counts["rejected_official"] += bad
        try:
            key = _identity(row["fixture"])
            match = official[day].get(key)
            if not match:
                counts["not_matched"] += 1
                continue
            if key[:2] in seen:
                counts["duplicate"] += 1
                continue
            state, actual = found.of(row["fixture"], match["made"])
            if state != "finished" or list(actual) != list(row["score"]):
                counts["unverified"] += 1
                continue
            q = X.grid(np.reshape(match["v65"], (11, 11)))
            market = X.grid(np.reshape(match["market"], (11, 11)))
            cut = C.utc(match["cutoff"])
            values = [measure(g, actual) for g in (q, row["q"], market)]
            counts["same_cutoff" if cut == row["cutoff"] else "V65_later" if cut > row["cutoff"] else "V67_later"] += 1
            counts["legacy_price_detail"] += int(not row["expiry_recorded"])
            seen.add(key[:2])
            by_day[day] += 1
            for engine, value in zip(scores, values):
                scores[engine].append(value)
        except C.BAD:
            counts["invalid"] += 1
    return {"days": len(by_day), "matches": len(seen), "counts": dict(counts),
            "engines": {name: _totals(values) for name, values in scores.items()}}


def pairs(root, now, graded, found):
    """Compare issued lines on identical pairs only. A different pair on a common day is separate."""
    counts = Counter()
    board = C.read(C.Path(root) / "zz_agents/v65/scoreboard.json")
    official = {}
    if (board and _intact(board, "sha256") and board.get("engine") == "V65"
            and C.utc(board["checked_at"]) <= now):
        official = board["decisions"]["official"]
    for item in graded["history"]:
        day = item["day"]
        rec = C.read(C.Path(root) / "zz_agents/exact_five_big/decisions" / f"{day}.json")
        try:
            decision = official.get(day) or {}
            if (decision.get("state") != "verified" or not _intact(rec, "record_sha256")
                    or decision.get("sha256") != rec["record_sha256"]
                    or rec["day"] != day or rec["status"] != "frozen"
                    or rec["prediction_engine"] != "V65" or len(rec["legs"]) != 2
                    or len(rec["lines"]) != 5 or len({tuple(line) for line in rec["lines"] if len(line) == 2}) != 5):
                counts["no_verified_lock"] += 1
                continue
            pair = [leg["fixture"] for leg in rec["legs"]]
            shadow = S.decision(root, day)
            if {_identity(f) for f in pair} != {_identity(f) for f in shadow["fixtures"]}:
                counts["different_pair"] += 1
                continue
            issued = C.utc(rec["issued"])
            if not C.utc(rec["cutoff"]) <= issued < S.first_kickoff(pair) or issued > now:
                raise ValueError("late")
            got = [found.of(f, issued) for f in pair]
            if any(kind != "finished" for kind, _ in got):
                counts["unverified"] += 1
                continue
            hit = [X.text(score) for _, score in got] in rec["lines"]
            counts["matched"] += 1
            counts["V65_hits"] += int(hit)
            counts["V67_hits"] += int(item["won"])
            counts["same_cutoff"] += int(C.utc(rec["cutoff"]) == C.utc(shadow["cutoff"]))
        except C.BAD:
            counts["invalid"] += 1
    return dict(counts)
