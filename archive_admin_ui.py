"""The administrator's storage page: ``?view=storage``.

It is not part of the public website: no link leads to it, its numbers are never sent with the match pages, and it
stays shut unless the owner has set a password in Streamlit's secrets. ``ZICZAC_ADMIN_PASSWORD`` opens this page alone.
Without it, a site that is already behind ``ZICZAC_ACCESS_PASSWORD`` asks for that one again.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import threading
import time

from private_access import matches

STATUS = Path("archive") / "status.json"
TRIES, WAIT = 5, 15 * 60
# Counted for the whole server, not per visitor: a reload or a second browser does not give more guesses.
_WRONG = {"count": 0, "until": 0.0}
_LOCK = threading.Lock()


def _secret(st):
    for name in ("ZICZAC_ADMIN_PASSWORD", "ZICZAC_ACCESS_PASSWORD"):
        try:
            value = st.secrets.get(name, "")
        except Exception:  # noqa: BLE001  no secrets file
            value = ""
        value = str(value or os.environ.get(name, ""))
        if value:
            return value
    return ""


def allowed(st):
    """Shut by default: without a password set by the owner nobody gets in."""
    secret = _secret(st)
    if not secret:
        st.title("Storage")
        st.info("This page is locked. To open it, add ZICZAC_ADMIN_PASSWORD to the app's Secrets on Streamlit.")
        return False
    if st.session_state.get("zz_admin") is True:
        return True
    st.title("Storage")
    with _LOCK:
        shut = time.monotonic() < _WRONG["until"]
    if shut:
        st.error("Too many wrong passwords. Try again in 15 minutes.")
        return False
    with st.form("zz_admin_login", clear_on_submit=True):
        given = st.text_input("Administrator password", type="password")
        sent = st.form_submit_button("Open", type="primary")
    if sent:
        right = matches(given, secret)
        with _LOCK:
            _WRONG["count"] = 0 if right else _WRONG["count"] + 1
            if _WRONG["count"] >= TRIES:
                _WRONG.update(count=0, until=time.monotonic() + WAIT)
        if right:
            st.session_state["zz_admin"] = True
            st.rerun()
        st.error("Wrong password.")
    return False


def folders():
    """The app's own checkout, and the newer copy of the data the website keeps beside it."""
    import website_data_sync
    out = [Path(__file__).parent / "data"]
    if website_data_sync._MIRROR is not None:
        out.append(Path(website_data_sync._MIRROR) / "data")
    return out


def read(roots):
    """The newest status file among these folders."""
    found = []
    for root in roots:
        try:
            found.append(json.loads((Path(root) / STATUS).read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return max(found, key=lambda s: s.get("updated_at", ""), default=None)


def size(n):
    if n is None:
        return "Not known"
    for unit, step in (("GB", 1e9), ("MB", 1e6), ("KB", 1e3)):
        if n >= step:
            return f"{n / step:,.1f} {unit}"
    return f"{n} bytes"


def sydney(value):
    from zoneinfo import ZoneInfo
    if not value:
        return "Never"
    return datetime.fromisoformat(value).astimezone(ZoneInfo("Australia/Sydney")).strftime("%a %d %b %Y, %I:%M %p")


def alarms(s, now=None):
    """What needs the owner's attention, most serious first."""
    now, out = now or datetime.now(timezone.utc), []
    age = (now - datetime.fromisoformat(s["updated_at"])).total_seconds() / 3600
    i, store = s["integrity"], s["storage"]
    if i["problem_count"]:
        out.append(("error", f"{i['problem_count']} archive files failed their check: " + "; ".join(i["problems"][:3])))
    if i["locked_records_changed"]:
        out.append(("error", f"{i['locked_records_changed']} locked records were edited or deleted after saving. See historical-archive/integrity/alerts."))
    if age > 12:
        out.append(("error" if age > 36 else "warning", f"The archive has not been updated for {age:.0f} hours. It should run every 3."))
    if store["level"] not in ("ok", "unknown"):
        out.append(("warning", f"GitHub storage is at {size(store['github_bytes'])}. GitHub strongly recommends staying under {store['limit_gb']:.0f} GB."))
    if s["could_not_read"]:
        out.append(("warning", f"{s['could_not_read']} new files could not be read. They are safe on main but not in the organised archive."))
    return out


def show(st, s, now=None):
    st.title("Storage")
    if s is None:
        st.warning("The archive has not published its first report yet.")
        return
    st.caption(f"Last update {sydney(s['updated_at'])}, Sydney")
    found = alarms(s, now)
    for level, text in found:
        getattr(st, level)(text)
    if not found:
        st.success("Everything stored matches its SHA-256, and nothing needs attention.")

    def row(*cells):
        for column, (label, value) in zip(st.columns(len(cells)), cells):
            column.metric(label, value)

    v, m, p, g = s["versions"], s["matches"], s["predictions"], s["storage"]
    row(("Versions saved", v["archived"]), ("Latest version", v["latest"]), ("Finished matches", f"{m['finished']:,}"), ("Teams", f"{m['teams']:,}"))
    row(("Checked results", f"{m['checked_results']:,}"), ("Official doubles", p["official_doubles"]), ("Unofficial doubles", p["unofficial_doubles"]),
        ("Match forecasts", f"{p['single_matches_total']:,}"))
    if v.get("without_tag"):
        st.info(f"{len(v['without_tag'])} versions are saved but have no tag on GitHub yet: {', '.join(v['without_tag'])}. The guide says how to add them.")
    st.subheader("GitHub")
    row(("Repository size", size(g["github_bytes"])), ("Archive", size(g["archive"]["bytes"])), ("New data a day", size(g["average_per_day"])),
        ("Last 30 days", size(g["last_30_days"])))
    st.caption("New data is counted before git compresses it. The repository size is after compression.")
    if g["new_data_by_day"]:
        st.bar_chart({"MB": {d: round(n / 1e6, 1) for d, n in g["new_data_by_day"].items()}}, height=220)
    if g.get("visibility") == "public":
        st.warning("The repository is public, so anyone can read the picks and the football data in it.")
    st.subheader("Backup on your PC")
    st.write(s["windows_backup"]["note"])
    st.subheader("Predictions by engine")
    now = p.get("official_engine") or "V63"
    st.caption(f"Each engine is counted alone. {now} issues the official and the unofficial pick now. Every earlier pick stays with the engine that made it. V64 is a private comparison.")
    st.dataframe([{"Engine": k, "Frozen": d["frozen"], "Official": d["official"], "Rejected candidates": d["rejected"], "Graded": d["graded"], "Hits": d["five_hits"]}
                  for k, d in sorted(p["by_engine"].items(), key=lambda kv: (not kv[0].startswith("V"), -int(kv[0][1:]) if kv[0][1:].isdigit() else 0))],
                 use_container_width=True, hide_index=True)
    st.subheader("AI agents")
    st.dataframe([{"Agent": k, "Findings saved": a["findings"], "Tasks done": a["tasks_done"], "Tasks failed": a["tasks_failed"]} for k, a in s["agents"].items()],
                 use_container_width=True, hide_index=True)
    st.subheader("Match detail")
    names = {"match-stats": "Match statistics", "player-games": "Player statistics", "lineups": "Line-ups", "injuries": "Injury lists", "events": "Match events",
             "provider-forecasts": "Outside forecasts", "odds-index": "Price lists"}
    st.dataframe([{"What": names.get(k, k), "Saved": n} for k, n in s["detail"].items()], use_container_width=True, hide_index=True)
    st.subheader("Not collected or not available")
    for x in s["missing_data"]:
        st.write(f"**{x['what']}.** {x['why']}")
    for x in v["missing"]:
        st.write(f"**{x['version']}.** {x['reason']}")
    for what, n in s["not_available"].items():
        st.write(f"**{what[0].upper() + what[1:]}:** {n:,} in the last run")
    i = s["integrity"]
    st.subheader("Checks")
    st.write(f"{i['files_on_record']:,} data files have a SHA-256 on record. {i['locked_files']:,} of them are locked predictions, prices and results, "
             f"and {i['locked_records_changed'] or 'none'} changed after being saved.")


def render(st, roots=None):
    if allowed(st):
        show(st, read(folders() if roots is None else roots))
