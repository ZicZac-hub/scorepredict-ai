"""Read-only display of existing graded predictions; never creates forecasts."""
from pathlib import Path
import json


def read(path):
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def score_lines(lines):
    out = []
    for line in lines or []:
        if isinstance(line, str):
            out.append(line)
        elif isinstance(line, dict):
            if "score1" in line and "score2" in line:
                out.append(f"{line['score1']} & {line['score2']}")
            elif "result1" in line and "result2" in line:
                out.append(f"{line['result1']} & {line['result2']}")
            elif "score" in line:
                out.append(str(line["score"]))
    return out


def archive(root):
    root = Path(root)
    base = root / "v47_pro_five"
    status = read(base / "status.json")
    rows = []

    def add(label, kind, row, arm=None, lines=None, official=False):
        if not isinstance(row, dict) or not isinstance(row.get("day"), str):
            return
        arm = row if arm is None else arm
        if not isinstance(arm, dict):
            return
        fixtures = row.get("fixtures") or ([row["fixture"]] if row.get("fixture") else [])
        teams = [f"{f.get('home_team', '?')} v {f.get('away_team', '?')}" for f in fixtures
                 if isinstance(f, dict)]
        if not teams:
            return
        finals = row.get("actual_scores") or ([row["actual_score"]] if row.get("actual_score") else [])
        state = row.get("status", "pending")
        hit = arm.get("hit")
        # Only explicitly verified graded rows can count as hits or misses.
        hit = hit if state == "verified" and isinstance(hit, bool) else None
        combinations = score_lines(lines if lines is not None else arm.get("lines", row.get("five_doubles")))
        rows.append({"model": label, "kind": kind, "day": row["day"], "teams": teams,
                     "finals": finals, "lines": combinations, "hit": hit,
                     "status": state, "official": official,
                     "line_count": row.get("line_count", len(combinations))})

    def both(label, report, official=False):
        for row in report.get("rows", []):
            for key, kind in (("five", "Exact five"), ("ten", "Exact ten")):
                if isinstance(row.get(key), dict):
                    add(label, kind, row, row[key], official=official)

    for row in status.get("record", {}).get("rows", []):
        add("V47 separate pair", "Exact five", row)
    pair = status.get("pair_record", {})
    both("V48 daily pair", pair, official=True)
    for row in pair.get("rows", []):
        arm = row.get("bookmaker_challenger")
        if isinstance(arm, dict):
            saved = read(base / "pair_sets" / (row["day"] + ".json"))
            add("V48 bookmaker challenger", "Exact five", row, arm,
                (saved.get("bookmaker_challenger") or {}).get("lines", []))
    both("V49", status.get("v49_record", {}))
    v50 = status.get("v50_record", {})
    for key, label in (("big", "V50 Big Games"), ("strong", "V50 Strong Teams"),
                       ("cl_pro", "V50 Champions League Pro")):
        both(label, v50.get(key, {}))
    for row in read(root / "v45_daily_selection" / "status.json").get("rows", []):
        add("V45 daily selection", "Exact five", row)
    for row in status.get("result_record", {}).get("rows", []):
        add("V47 Result Five", "Win / draw / loss double", row)
    for row in status.get("exact70_record", {}).get("rows", []):
        saved = read(base / "exact70_sets" / (row["day"] + ".json"))
        add("V47 expanded exact", "Expanded exact (more than five)", row,
            lines=saved.get("lines", []))
    for row in status.get("v49_seven_record", {}).get("rows", []):
        if isinstance(row.get("seven"), dict):
            add("V49 single match", "Single match seven scores", row, row["seven"])
    for row in v50.get("board", {}).get("rows", []):
        seven = row.get("seven")
        if isinstance(seven, dict):
            add("V50 Big Game single", "Single match seven scores",
                {**seven, "day": row.get("day")})

    rows.sort(key=lambda row: (row["day"], row["model"], row["kind"]), reverse=True)
    summaries = {}
    for row in rows:
        key = (row["model"], row["kind"])
        summary = summaries.setdefault(key, {"model": key[0], "kind": key[1],
                                             "wins": 0, "losses": 0, "pending": 0, "void": 0})
        if row["hit"] is True:
            summary["wins"] += 1
        elif row["hit"] is False:
            summary["losses"] += 1
        elif row["status"] == "void":
            summary["void"] += 1
        else:
            summary["pending"] += 1
    for summary in summaries.values():
        n = summary["wins"] + summary["losses"]
        summary["rate"] = round(100 * summary["wins"] / n, 1) if n else None
    return {"rows": rows, "summaries": list(summaries.values()),
            "checked_at": (status.get("capture") or {}).get("checked_at_utc")}
