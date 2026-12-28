"""The owner's private comparison page: ``?view=compare``. V63, V64, V65 and the V65.1 shadow side by side.

It uses the lock of the storage page (``archive_admin_ui.allowed``): without a password set by the owner nobody gets in.
No link of the website leads here, and its numbers are not sent with the match pages. It reads the saved record
(``data/v65_1/scoreboard.json``) and works nothing out, so it opens fast and cannot change a pick.
"""
import json
from pathlib import Path

import archive_admin_ui as admin

BOARD = Path("v65_1") / "scoreboard.json"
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
        out.append({"Day": r["day"], "Pair": "Chosen by V65.1" if r["track"] == "own" else "V65's official pair", "Matches": " and ".join(r["matches"]), "Stages": ", ".join(r["stages"]), "Lines": "  ".join(" & ".join(x) for x in r["lines"]),
                    "Scores": " and ".join(s or "?" for s in r["scores"] or ()), "Result": r["result"], "Chance of the five lines": percent(r["chance"]),
                    "Football data known": percent(sum(blocks.values())/len(blocks), 0) if blocks else "", "Line-ups": " and ".join("yes" if x else "no" for x in known.get("line_ups") or ()), "Why not": r["why"] or ""})
    return out


def stage_rows(board, track):
    return [{"Stage": stage, "Version": arm, "Won": a["hits"], "Finished": a["doubles"], "Expected wins": a["expected"], "Joint log loss": a["joint_log_loss"]}
            for stage, arms in board["tracks"][track]["stages"].items() for arm, a in arms.items()]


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
    st.dataframe(engine_rows(board), hide_index=True, use_container_width=True)
    st.caption("Kinds are never added together. A void match, a day without a pick and a forecast still waiting count neither as won nor as lost.")
    for track, title in (("official", "Official picks"), ("unofficial", "Unofficial picks")):
        st.subheader(title)
        st.dataframe(pick_rows(board, track), hide_index=True, use_container_width=True)
    st.subheader("V65.1 shadow forecasts")
    rows = shadow_rows(board)
    if rows:
        st.dataframe(rows, hide_index=True, use_container_width=True)
    else:
        st.write("None yet.")
    for track, title in (("own", "V65.1's own pairs by stage"), ("official", "V65's pairs with V65.1's versions")):
        got = stage_rows(board, track)
        if got:
            st.subheader(title)
            st.dataframe(got, hide_index=True, use_container_width=True)
    if board["skipped_days"]:
        st.write("Days on which V65.1 found no pair: " + ", ".join(board["skipped_days"][-14:]))


def render(st):
    if not admin.allowed(st):
        return
    show(st, read(admin.folders()))
