"""The owner's private comparison page: ``?view=compare``. V63, V64, V65 and the V65.1 shadow side by side.

It uses the lock of the storage page (``archive_admin_ui.allowed``): without a password set by the owner nobody gets in.
No link of the website leads here, and its numbers are not sent with the match pages. It reads the saved record
(``data/v65_1/scoreboard.json``) and works nothing out, so it opens fast and cannot change a pick.
"""
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

import archive_admin_ui as admin

BOARD = Path("v65_1") / "scoreboard.json"
TRACKS = {"own": "Chosen by V65.1", "official": "V65's official pair", "unofficial": "Unofficial pair", "unofficial_2": "Second unofficial pair"}
TIMES = {"1": "Midnight", "2": "60 min", "3": "25 min"}
KINDS = {"official": "Official", "unofficial": "Unofficial", "shadow": "Private shadow"}
STATES = {"locked": "Locked", "pending": "Waiting for results", "verified": "Finished", "void": "Void", "skipped": "No pick", "invalid": "Failed its checks"}


def read(roots):
    """The newest record among these data folders, or None."""
    found = []
    for root in roots:
        try:
            found.append(json.loads((Path(root) / BOARD).read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return max((b for b in found if isinstance(b, dict)), key=lambda b: b.get("updated_at", ""), default=None)


def percent(x, digits=1):
    return "" if x is None else f"{100*x:.{digits}f}%"


def engine_rows(board):
    return [{"Engine": r["engine"], "Kind": KINDS.get(r["kind"], r["kind"]), "Picks": r["picks"], "Won": r["wins"], "Lost": r["losses"], "Expected wins": round(r["expected"], 2) if r["wins"] + r["losses"] else None,
             "Hit rate": percent(r["hit_rate"]), "95% range": f"{percent(r['range'][0])} to {percent(r['range'][1])}" if r["range"] else "", "Locked": r["locked"], "Waiting": r["pending"], "Void": r["void"],
             "Days without a pick": r["skipped"]} for r in board["engines"]]


def pick_rows(board, track):
    return [{"Day": p["day"], "Engine": p["engine"], "Matches": " and ".join(p["matches"] or ()), "Status": STATES.get(p["state"], p["state"]), "Scores": " and ".join(s or "?" for s in p["scores"] or ()),
             "Result": "" if p["hit"] is None else "Won" if p["hit"] else "Lost", "Chance of the five lines": percent(p["chance"])} for p in board["picks"] if p["track"] == track]


def shadow_rows(board):
    out = []
    for r in board["days"]:
        known = r.get("known") or {}
        blocks = known.get("football_blocks") or {}
        out.append({"Day": r["day"], "Pair": TRACKS[r["track"]], "Matches": " and ".join(r["matches"]), "Stages": ", ".join(r["stages"]), "Lines": "  ".join(" & ".join(x) for x in r["lines"]),
                    "Scores": " and ".join(s or "?" for s in r["scores"] or ()), "Result": r["result"], "Chance of the five lines": percent(r["chance"]),
                    "Football data known": percent(sum(blocks.values())/len(blocks), 0) if blocks else "", "Line-ups": " and ".join("yes" if x else "no" for x in known.get("line_ups") or ()), "Why not": r["why"] or ""})
    return out


def stage_rows(board, track):
    return [{"Stage": stage, "Version": arm, "Won": a["hits"], "Finished": a["doubles"], "Expected wins": a["expected"], "Gained": a.get("gained"), "Lost": a.get("lost"), "Brier score": a.get("brier"), "Joint log loss": a["joint_log_loss"]}
            for stage, arms in board["tracks"].get(track, {}).get("stages", {}).items() for arm, a in arms.items()]


def comparison_rows(board):
    out = []
    for row in board["days"]:
        for stage in row.get("comparisons", []):
            known = stage["known"]
            for i, leg in enumerate(stage["legs"]):
                dog = leg["underdog"]
                out.append({"Day": row["day"], "Group": TRACKS[row["track"]], "Stage": TIMES[stage["stage"]],
                            "Fixture": row["matches"][i], "All five require": leg["all_require"] or "Mixed",
                            "Less likely winner": dog or "Level", "Win chance": percent(leg["probability"].get(dog)),
                            "Lines covering it": leg["lines"].get(dog), "Confirmed XI": bool(known["line_ups"][i]),
                            "Injury feed": bool(known["injury_lists"][i])})
    return out


def alternatives(board):
    rows = []
    for day in board["days"]:
        for stage in day.get("comparisons", []):
            variants = stage["variants"]
            show = lambda line: " & ".join(line)
            rows.append({"Day": day["day"], "Group": TRACKS[day["track"]], "Stage": TIMES[stage["stage"]],
                         "Matches": " / ".join(day["matches"]), "Original fifth": show(stage["control"][4]),
                         "Different outcome": show(variants["fifth"]["lines"][4]), "Chance given up": percent(variants["fifth"]["cost"], 3),
                         "Underdog trial": show(variants["underdog"]["lines"][4]) if "underdog" in variants else "No V64 comparison",
                         "Only in V64": ", ".join(map(show, stage["v64_only"])) or ("None" if stage["v64_available"] else "Unavailable")})
    return rows


def calibration_rows(board):
    return [{"Group": TRACKS[track], "Stage": TIMES[stage], "Doubles": b["doubles"],
             "Forecast band": percent(b["from"], 0) + " to " + percent(b["to"], 0),
             "Mean forecast": percent(b["predicted"]), "Observed hits": percent(b["observed"])}
            for track, data in board["tracks"].items() for stage, info in data.get("calibration", {}).items() for b in info["bands"]]


def show(st, board):
    st.title("Engines compared")
    if board is None:
        st.warning("The V65.1 shadow has not published its first record yet.")
        return
    st.caption(f"Last update {board['updated_sydney']}, Sydney")
    c = board["claim"]
    st.info(f"V65 makes the official pick. V65.1 runs in private beside it and changes nothing. Better than V65? {c['state']} "
            f"So far {c['doubles']} of {c['needs']['settled_doubles']} finished doubles, {c['days']} of {c['needs']['days']} days and {c['matches']} of {c['needs']['matches']} matches.")
    if board["failed_checks"]:
        st.error(f"{board['failed_checks']} saved V65.1 forecasts failed their checks and are not counted.")
    st.subheader("Every engine")
    st.dataframe(engine_rows(board), hide_index=True)
    st.caption("Kinds are never added together. A void match, a day without a pick and a forecast still waiting count neither as won nor as lost.")
    for track, title in (("official", "Official picks"), ("unofficial", "Unofficial picks"), ("unofficial_2", "Second unofficial picks")):
        st.subheader(title)
        st.dataframe(pick_rows(board, track), hide_index=True)
    st.subheader("V65.1 shadow forecasts")
    rows = shadow_rows(board)
    if rows:
        st.dataframe(rows, hide_index=True)
    else:
        st.write("None yet.")
    if alternatives(board):
        st.subheader("Fifth-line comparisons")
        st.caption("Each trial keeps lines 1 to 4. Only the official pick counts toward the official result.")
        st.dataframe(alternatives(board), hide_index=True)
        st.subheader("Match coverage and missing evidence")
        st.dataframe(comparison_rows(board), hide_index=True)
    if calibration_rows(board):
        st.subheader("Predicted and observed hit rates")
        st.dataframe(calibration_rows(board), hide_index=True)
    st.caption("Gained and lost count differences against the unchanged five on the same verified pairs at the same time. A lower Brier score means better probability estimates.")
    for track, title in (("own", "V65.1's own pairs by stage"), ("official", "V65's pairs with V65.1's versions"), ("unofficial", "Unofficial pairs by stage")):
        got = stage_rows(board, track)
        if got:
            st.subheader(title)
            st.dataframe(got, hide_index=True)
    for title, rows in (("Individual AI services · result probabilities", board.get("agent_scores")),
                        ("Three or more goals by one side and underdog wins", board.get("tails")),
                        ("Fixture selection trials", [{"rule": k, **v} for k, v in board.get("selection", {}).get("rules", {}).items()])):
        if rows:
            st.subheader(title)
            st.dataframe(rows, hide_index=True)
    if board["skipped_days"]:
        st.write("Days on which V65.1 found no pair: " + ", ".join(board["skipped_days"][-14:]))


def latest_audit(roots, now):
    found = []
    for root in roots:
        try:
            data = json.loads((Path(root) / "zz_agents/results.json").read_text(encoding="utf-8"))
            row = data["zz-audit.accuracy"]
            at = datetime.fromisoformat(row["at"].replace("Z", "+00:00"))
            if at <= now and row["metrics"].get("wdl"):
                found.append((at, row["metrics"]))
        except (AttributeError, KeyError, TypeError, OSError, ValueError, OverflowError):
            continue
    return max(found, key=lambda item: item[0], default=None)


def show_audit(st, roots):
    now = datetime.now(timezone.utc)
    audit = latest_audit(roots, now)
    if not audit:
        return
    at, stats = audit
    w = stats["wdl"]
    st.subheader("Match forecasts · win, draw or loss")
    st.caption(f"All production match forecasts since {stats['from_day']}. Checked {at:%d %b %Y %H:%M %Z}. "
               "Each settled match counts once, separately from daily doubles.")
    if now - at > timedelta(hours=3):
        st.warning("This saved accuracy report is over three hours old.")
    groups = [("All verified matches", "production"), ("Same matches as market", "on_market_matches"),
              ("Saved market model", "frozen_market_model")]
    st.dataframe([{"Sample": label, "Correct": f"{r['hits']}/{r['n']}", "Accuracy": percent(r["accuracy"]),
                   "Log loss": r["log_loss"], "Brier": r["brier"]}
                  for label, key in groups for r in [w[key]]], hide_index=True)
    prices, xg = w["prices_at_cutoff"], w["measured_xg"]
    st.caption(f"{stats['games_pending']} awaiting results · {stats['games_void']} void · "
               f"{stats['games_mismatched']} mismatched · {w['invalid_predictions']} invalid forecasts.")
    st.caption(f"The benchmark uses the saved market model where every contributing price was fresh. "
               f"{prices.get('expired', 0)} expired · {prices.get('unknown', 0)} lacked timing evidence. "
               "Lower log loss and Brier scores are better.")
    st.caption(f"Measured xG · {xg.get('with_receipts', 0)} with linked receipts · "
               f"{xg.get('reported_without_receipts', 0)} reported without receipt links.")
    bands = w["production"]["calibration"]
    if bands:
        st.write("**How often the most likely result was correct**")
        st.dataframe([{"Confidence": f"{percent(r['from'], 0)}–{percent(r['to'], 0)}", "Matches": r["n"],
                       "Mean forecast": percent(r["expected"]), "Observed": percent(r["observed"])}
                      for r in bands], hide_index=True)


def render(st):
    if not admin.allowed(st):
        return
    roots = list(admin.folders())
    board = read(roots)
    current = []
    for root in roots:
        try:
            record = json.loads((Path(root) / "zz_agents/v65/scoreboard.json").read_text(encoding="utf-8"))
            if isinstance(record, dict) and record.get("engine") == "V65" and isinstance(record.get("checked_at"), str) and isinstance(record.get("pairs"), dict):
                current.append(record)
        except (ValueError, OSError):
            continue
    latest = max(current, key=lambda r: r["checked_at"], default=None)
    if latest and (not board or latest["checked_at"] > board["updated_at"]):
        st.warning("The research table is older. Current V65 totals appear below and take precedence.")
        st.caption("V65 checked at " + latest["checked_at"])
        st.dataframe([{"Track": k, "Verified": v["verified"], "Won": v["issued"]["hits"]}
                      for k, v in latest["pairs"].items() if isinstance(v, dict) and "verified" in v and isinstance(v.get("issued"), dict) and "hits" in v["issued"]], hide_index=True)
    show(st, board)
    show_audit(st, roots)
