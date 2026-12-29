"""The V67 Testing Engine page: ``?view=v67``. It reads saved records only and cannot start, change or grade anything.

One card a day, one pair, five lines. The private comparisons (other line rules, single engines, later moments) are never
shown as scores here. The official pick has its own page and is not touched.
"""
from datetime import date, datetime, timezone
from html import escape
from pathlib import Path

import v67_agents as agents
import v67_config as C
import v67_select as S

SITE = "https://ziczacscorepredict-ai.streamlit.app/"
SECTIONS = {"pick": "Double 5", "accuracy": "Accuracy", "agents": "Workers", "replay": "Past matches", "about": "How it works"}
STATES = {"too early": "Not open yet", "looking": "Comparing matches", "named": "Two matches chosen", "pending": "Locked", "won": "Won", "lost": "Lost", "postponed": "Postponed", "cancelled": "Cancelled", "abandoned": "Abandoned",
          "void": "Void", "disputed": "Result in dispute", "invalid": "Failed its check", "no pick": "No pick"}
COLOURS = {"won": "#1f9d55", "lost": "#d64545"}
CSS = """<style>
.v67{border:1px solid rgba(128,140,160,.35);border-radius:14px;padding:18px 18px 14px;margin:4px 0 14px;max-width:760px}
.v67 .top{display:flex;justify-content:space-between;gap:12px;align-items:baseline;flex-wrap:wrap}
.v67 .state{font-weight:700;padding:3px 11px;border-radius:99px;background:rgba(128,140,160,.18)}
.v67 .m{display:flex;justify-content:space-between;gap:12px;padding:11px 0;border-top:1px solid rgba(128,140,160,.25)}
.v67 .m b{display:block;overflow-wrap:anywhere}.v67 small{opacity:.75}
.v67 .fin{font-size:1.35rem;font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap}
.v67 table{width:100%;border-collapse:collapse;margin:8px 0 4px;font-variant-numeric:tabular-nums}
.v67 th{font-size:.78rem;text-align:left;opacity:.7;font-weight:500;padding:4px 6px}
.v67 td{padding:9px 6px;border-top:1px solid rgba(128,140,160,.2);font-size:1.05rem}
.v67 table,.v67 th,.v67 td{border-left:0!important;border-right:0!important}.v67 th{border-top:0!important}
.v67 td.s{font-weight:700;font-size:1.2rem}.v67 td:last-child,.v67 th:last-child{text-align:right}
.v67 tr.hit td{background:rgba(31,157,85,.16)}
@media(max-width:480px){h1{font-size:1.7rem!important}.v67{padding:14px 12px}.v67 td{padding:8px 4px}}
</style>"""


def sydney(value, short=False):
    at = C.utc(value).astimezone(C.SYDNEY)
    return at.strftime("%H:%M" if short else "%a %d %b, %H:%M") + ("" if short else " Sydney")


def pct(x, digits=1):
    return "–" if x is None else f"{100*x:.{digits}f}%"


# ------------------------------------------------------------------ what the card says

def card(root, day, now):
    """The day's one card in plain values. A naming shows two matches and no scores. A damaged record shows nothing."""
    root, now = Path(root), C.utc(now)
    base = {"day": str(day), "testing": True, "official": False, "lines": None}
    if str(day) < C.FIRST_DAY:
        return {**base, "state": "too early", "why": f"V67 starts with the matches of {C.FIRST_DAY}"}
    try:
        rec = S.decision(root, day)
        fine = rec is None or S.valid(rec)
    except ValueError:
        rec, fine = None, False
    if not fine:
        return {**base, "state": "invalid", "why": "The saved record failed its check, so its scores are withheld"}
    if rec:
        grade = C.read(S.path_of(root, "results", day)) or {}
        grade = grade if grade.get("decision") == rec["sha256"] else {}
        scores = grade.get("scores") or [None, None]
        return {**base, "state": grade.get("state") or "pending", "route": rec["route"], "locked_at": rec["issued"], "first_kickoff": rec["first_kickoff"], "coverage": rec["coverage"], "calibrated": rec["calibrated"], "calibrated_why": rec["calibrated_why"],
                "matches": [{"home": f["home_team"], "away": f["away_team"], "league": " · ".join(str(x) for x in (f["country"], f["league"]) if x), "kickoff": f["kickoff_utc"], "score": s} for f, s in zip(rec["fixtures"], scores)],
                "lines": [{"n": i, "scores": x, "chance": c, "hit": grade.get("line") == i} for i, (x, c) in enumerate(zip(rec["lines"], rec["chances"]), 1)], "fifth_line_moved": rec["fifth_line_moved"]}
    skipped = C.read(S.path_of(root, "skips", day))
    if skipped:
        return {**base, "state": "no pick", "why": "; ".join(skipped["why"])}
    named, gone = S.nomination(root, day), S.withdrawn(root, day)
    last = ((C.read(agents.report_path(root, "zz-pairs")) or {}).get("evidence") or {}).get("days", {}).get(str(day)) or {}
    if named and not gone:
        first = S.first_kickoff(named["pair"])
        return {**base, "state": "named", "named_at": named["made"], "locks_at": S.lock_opens(day, first).isoformat(), "first_kickoff": first.isoformat(), "why": last.get("why"), "compared": {k: named[k] for k in ("listed", "worked_out", "pairs_compared")}, "reasons": named["why_these"][:1],
                "matches": [{"home": f["home_team"], "away": f["away_team"], "league": " · ".join(str(x) for x in (f["country"], f["league"]) if x), "kickoff": f["kickoff_utc"], "score": None} for f in named["pair"]]}
    if now < C.opens(day):
        return {**base, "state": "too early", "why": f"The two matches are chosen from {sydney(C.opens(day))}"}
    return {**base, "state": "looking", "why": ("The first pair was withdrawn: " + gone["why"] + ". " if gone else "") + (last.get("why") or "")}


def card_html(c):
    colour = COLOURS.get(c["state"])
    out = [f'<div class="v67"><div class="top"><b>V67 test pick</b><span class="state"{f" style=background:{colour};color:#fff" if colour else ""}>{escape(STATES[c["state"]])}</span></div>']
    if c.get("locked_at"):
        out.append(f'<small>Locked {sydney(c["locked_at"])}</small>')
    elif c.get("locks_at"):
        out.append(f'<small>Chosen {sydney(c["named_at"])}. The five scores lock {sydney(c["locks_at"])}</small>')
    for letter, m in zip("AB", c.get("matches") or ()):
        out.append(f'<div class="m"><span><small>Match {letter} · {escape(m["league"])}</small><b>{escape(m["home"])} v {escape(m["away"])}</b><small>{sydney(m["kickoff"])}</small></span><span class="fin">{escape(m["score"] or "")}</span></div>')
    if c["lines"]:
        out.append("<table><tr><th>Line</th><th>Match A</th><th>Match B</th><th>Chance</th></tr>")
        out += [f'<tr{" class=hit" if x["hit"] else ""}><td>{x["n"]}</td><td class="s">{escape(x["scores"][0])}</td><td class="s">{escape(x["scores"][1])}</td><td>{pct(x["chance"], 2)}</td></tr>' for x in c["lines"]]
        out.append(f'</table><div class="top"><b>All five together: {pct(c["coverage"])}</b><small>{escape("Corrected: " + pct(c["calibrated"]) if c["calibrated"] else "Raw estimate, not yet corrected")}</small></div>')
    if c.get("why"):
        out.append(f'<div class="m"><span>{escape(c["why"])}</span></div>')
    return "".join(out) + "</div>"


# ------------------------------------------------------------------ one match in detail

def research(st, m, fixture):
    v, words = m["views"], ("Football", "Bookmakers", "Combined")
    keys, home, away = ("football", "bookmakers", "combined"), fixture["home_team"], fixture["away_team"]
    st.caption(f"Weight used: football {m['weight']['football']:.0%}, bookmakers {m['weight']['bookmakers']:.0%} · {len(m['market']['bookmakers'])} bookmakers · the two calculations differ by {m['gap']:.0%} about the result")
    st.table([{"": label, **{w: f(v[k]) for w, k in zip(words, keys)}} for label, f in (
        (f"{home} win", lambda x: pct(x["result"]["home"])), ("Draw", lambda x: pct(x["result"]["draw"])), (f"{away} win", lambda x: pct(x["result"]["away"])), ("Goals expected", lambda x: "{:.2f} – {:.2f}".format(*x["expected_goals"])),
        ("Likeliest score", lambda x: f"{x['top'][0][0]} ({pct(x['top'][0][1])})"), ("Second", lambda x: f"{x['top'][1][0]} ({pct(x['top'][1][1])})"), ("Third", lambda x: f"{x['top'][2][0]} ({pct(x['top'][2][1])})"),
        ("Likeliest home win", lambda x: x["likeliest"]["home"]["score"]), ("Likeliest draw", lambda x: x["likeliest"]["draw"]["score"]), ("Likeliest away win", lambda x: x["likeliest"]["away"]["score"]),
        ("Both teams score", lambda x: pct(x["both_score"])), ("Over 2.5 goals", lambda x: pct(x["over"]["2.5"])), ("Four or more goals", lambda x: pct(x["high_scoring"])))])
    st.write("**How many goals each team scores** (combined)")
    st.table([{"Team": t, **{n: pct(p, 0) for n, p in zip(("0", "1", "2", "3", "4", "5+"), v["combined"][k])}} for t, k in ((home, "home_goals"), (away, "away_goals"))])
    teams = (m.get("teams") or {}).get("teams") or ()
    if teams:
        st.write("**Both teams, from verified results**")
        row = lambda label, f: {"": label, home[:24]: f(teams[0]), away[:24] + (" " if away[:24] == home[:24] else ""): f(teams[1])}      # noqa: E731
        form = lambda n: lambda t: "{won}-{drawn}-{lost}, goals {goals}:{conceded}".format(**t["last"][str(n)])                          # noqa: E731
        st.table([row("Attack (1 is average)", lambda t: f"{t['attack']:.2f}"), row("Goals allowed (1 is average, lower is better)", lambda t: f"{t['defence']:.2f}"), row("Last 5: won-drawn-lost", form(5)), row("Last 10", form(10)), row("Last 20", form(20)),
                  row("At home", lambda t: "{won}-{drawn}-{lost}".format(**t["home"])), row("Away", lambda t: "{won}-{drawn}-{lost}".format(**t["away"])), row("Rest", lambda t: f"{t['rest_days']:.0f} days" if t["rest_days"] else "–"),
                  row("League place", lambda t: "{position} of {teams}".format(**t["table"]) if t["table"] else "–")])
    players = m.get("players") or {}
    for side, team in (("home", home), ("away", away)):
        p = players.get(side)
        if not p:
            continue
        st.write(f"**{team}** · line-up {p['lineup']}" + (f" · {p['formation']}" if p.get("formation") else ""))
        if p["absent"]:
            st.write("Absences: " + ", ".join(f"{a['name'] or a['id']} ({a['state']}{', ' + a['reason'] if a['reason'] else ''})" for a in p["absent"]))
        if p["players"]:
            st.dataframe([{"Player": r["name"] or r["id"], "Position": r["position"] or "–", "Starts": pct(r["start_chance"], 0), "Minutes": r["minutes"], "Goals": r["goals"], "Assists": r["assists"], "Absent": r["absence"] or ""} for r in p["players"][:18]], hide_index=True, use_container_width=True)
    if players.get("absences"):
        st.caption(f"Absence list: {players['absences']['state']}" + (f", {players['absences']['why']}" if players["absences"].get("why") else ""))
    effect = m.get("lineup_effect")
    if effect:
        st.caption(f"With the line-up effect the goal rates would be {effect['rates'][0]:.2f} and {effect['rates'][1]:.2f} instead of {m['football']['rates'][0]:.2f} and {m['football']['rates'][1]:.2f}. It is measured, not used.")
    st.caption("Not known: " + "; ".join(m["missing"]))


def pick(st, root, now):
    today = max(C.sydney_day(now), C.FIRST_DAY)
    first = next((d for d in (C.later(today, n) for n in range(3)) if S.path_of(root, "decisions", d).exists() or S.nomination(root, d) and not S.withdrawn(root, d)), today)
    day = st.date_input("Match day in Sydney", value=date.fromisoformat(first)).isoformat()
    c = card(root, day, now)
    st.markdown(card_html(c), unsafe_allow_html=True)
    if c["state"] == "named":
        st.caption(f"Chosen from {c['compared']['pairs_compared']:,} pairs of {c['compared']['worked_out']} matches that both calculations could work out, out of {c['compared']['listed']} listed.")
    if not c["lines"]:
        return
    rec = S.decision(root, day)
    st.caption("A test. The official pick is on the match centre. Most days five lines lose: the figure above is the chance that one of them comes in.")
    named = S.nomination(root, day)
    if named and rec["route"] == "named":
        with st.expander("Why these two matches"):
            for x in named["why_these"]:
                st.write(x)
            st.write(f"The five lines stayed on {named['stability']['lines_kept_mean']} of 5 on average when one bookmaker or the weights were changed.")
            st.dataframe([{"Reason not used": k, "Matches": v} for k, v in named["refused"].items()], hide_index=True, use_container_width=True)
    for m, f in zip(rec["matches"], rec["fixtures"]):
        with st.expander(f"Research: {f['home_team']} v {f['away_team']}"):
            research(st, m, f)
    critic = C.read(S.path_of(root, "comparisons", day, "critic"))
    if critic:
        with st.expander("What could go wrong"):
            for x in critic["points"]:
                st.write("• " + x)


# ------------------------------------------------------------------ workers

def workers(st, root, now):
    rows = {a: C.read(agents.report_path(root, a)) for a in agents.AGENTS}
    state = {a: agents.liveness(r, now) for a, r in rows.items()}
    st.metric("Workers alive", f"{sum(s in ('running', 'successful') for s in state.values())} of {len(rows)}")
    st.caption("From each worker's own last report. Stale: no finished run for 90 minutes. Disconnected: none for six hours.")
    st.dataframe([{"Worker": a, "State": state[a].capitalize(), "Last success": sydney(r["last_success"]) if r and r.get("last_success") else "–", "Last task": (r or {}).get("last_task") or "–"} for a, r in rows.items()], hide_index=True, use_container_width=True)
    for a, r in rows.items():
        with st.expander(f"{a}: {agents.DUTIES[a][1]}"):
            if not r:
                st.write("No report yet.")
                continue
            st.write(f"Updated {sydney(r['finished'])}. Runs {r['runs']}. " + (f"Error: {r['error']}. Tried again {sydney(r['retry_at'])}" if r["error"] else "No error."))
            for x in r["problems"]:
                st.warning(x)
            st.json(r["evidence"], expanded=False)


# ------------------------------------------------------------------ accuracy

def span(x, digits=4):
    return "–" if not x or x.get("mean") is None else f"{x['mean']:.{digits}f}" + (f" ({x['low']:.{digits}f} to {x['high']:.{digits}f})" if x.get("low") is not None else "")


def accuracy(st, root):
    b = C.read(C.folder(root) / "scoreboard" / "board.json")
    if not b:
        st.info("The record begins with the first finished V67 match.")
        return
    p = b["pairs"]
    st.subheader("V67's own test picks")
    one, two, three = st.columns(3)
    one.metric("Won / lost", f"{p['won']} / {p['lost']}")
    two.metric("Expected wins", f"{p['expected']:.2f}")
    three.metric("Days without a pick", p["states"].get("no pick", 0))
    if p["range"]:
        st.caption(f"Hit rate {pct(p['rate'])}, 95% range {pct(p['range'][0], 0)} to {pct(p['range'][1], 0)}.")
    if p["history"]:
        st.dataframe([{"Day": r["day"], "Result": "Won" if r["won"] else "Lost", "Stated chance": pct(r["coverage"])} for r in reversed(p["history"])], hide_index=True, use_container_width=True)
    st.subheader("Every match forecast before kickoff")
    st.caption("Not picks. This is where the two calculations and their mixture can be compared soonest. Lower log loss is better.")
    st.dataframe([{"Source": n, "Matches": t["matches"], **({"Exact score": pct(t["exact"]["rate"]), "In its five likeliest": pct(t["five"]["rate"]), "Result": pct(t["result"]["rate"]), "Log loss": span(t["loss"])} if t["matches"] else {})}
                  for n, t in (("Football only", b["same_matches"]["football"]), ("Bookmakers only", b["same_matches"]["bookmakers"]), ("Combined", b["same_matches"]["combined"]))], hide_index=True, use_container_width=True)
    if b["weights"]["table"]:
        st.write("**Would another weight have been better?**")
        st.dataframe([{"Bookmakers' weight": pct(float(w), 0) + (" (in use)" if float(w) == b["weights"]["in_use"] else ""), "Log loss": f"{x['log_loss']:.4f}", "Gain on half": span(x["gain_on_half"])} for w, x in b["weights"]["table"].items()], hide_index=True, use_container_width=True)
    st.subheader("Beside the other engines")
    st.caption("Each row is that engine's own saved record. They chose different matches at different times, so the rows cannot be ranked against each other.")
    mine = {"kind": "shadow, its own pair", "settled": p["settled"], "won": p["won"], "expected": p["expected"], "range": p["range"], "matches": b["same_matches"]["combined"]["matches"], "log_loss": (b["same_matches"]["combined"].get("loss") or {}).get("mean")}
    st.dataframe([{"Engine": k, "Kind": r["kind"], "Finished": r["settled"], "Won": r["won"], "Expected": None if r["expected"] is None else round(r["expected"], 2), "95% range": f"{pct(r['range'][0], 0)} to {pct(r['range'][1], 0)}" if r["range"] else "–", "Matches compared": r["matches"], "Log loss": r["log_loss"]}
                  for k, r in {**b["others"], "V67": mine}.items()], hide_index=True, use_container_width=True)
    m = b["milestones"]
    st.caption(f"First review: {m['first_review']['days']} days and {m['first_review']['matches']} matches. Later: {m['later_review']['days']} days, {m['later_review']['doubles']} finished doubles and {m['later_review']['matches']:,} matches. Reaching them proves nothing by itself.")


def replay(st):
    r = C.read(Path(__file__).parent / "research" / "v67" / "results.json")
    if not r:
        st.info("No replay is stored here.")
        return
    st.warning("Replays of finished matches. None of this is a V67 result.")
    e = r["both"]["last"]["weights"]
    st.write(f"**The two calculations and their mixture** on {r['both']['last']['matches']:,} matches with prices")
    st.dataframe([{"Weights": k, "Log loss": f"{x['log_loss']:.4f}", "Exact score": pct(x["exact"]), "In its five likeliest": pct(x["in_five"]), "Gain on half": span(x["gain_on_half"])} for k, x in e.items()], hide_index=True, use_container_width=True)
    g = r["engines"]
    st.write(f"**All engines on the same {g['matches']} matches**, an hour before kickoff")
    st.dataframe([{"Engine": k, "Log loss": f"{x['log_loss']:.4f}", "Gain on V65": span(x["gain_on_v65"]), "Doubles hit": f"{g['disjoint_doubles'][k]['hits']} of {g['disjoint_doubles'][k]['doubles']}"} for k, x in g["engines"].items()], hide_index=True, use_container_width=True)
    st.caption("Full tables and limits: research/v67/REPORT.md in the repository.")


def about(st, root):
    s = C.settings(root)
    w = s["weights"]["bookmaker"]
    st.markdown(f"""**Football calculation.** Every verified result teaches the strength of both teams, their opponents and their league. No price is read.

**Bookmaker calculation.** At least three bookmakers' current prices, without their margin. No team fact is read.

**Together.** Each score's chance is {1 - w:.0%} football and {w:.0%} bookmakers. The weight comes from tests on finished matches and is still being checked on new ones.

**Choosing.** Every match that both can work out, every possible pair. The two matches are named from 6 pm two days before.

**Locking.** The five scores lock once, at midnight Sydney of the match day. Later checks are kept for research and change nothing.

**A win** needs both exact 90-minute scores on the same line.

V67 is a test. It cannot change the official pick.""")
    st.caption(f"{C.VERSION} · mode {C.mode(root)}")


def render(st, root):
    root, now = Path(root), datetime.now(timezone.utc)
    st.markdown(CSS, unsafe_allow_html=True)
    st.link_button("← Match centre", SITE)
    st.title("V67 Testing Engine")
    st.caption("A test beside the official engine. One pair and five scores a day.")
    asked = st.query_params.get("section")
    names = list(SECTIONS.values())
    at = names.index(SECTIONS[asked]) if asked in SECTIONS else 0
    shown = st.radio("Section", names, index=at, horizontal=True, label_visibility="collapsed")
    if C.mode(root) == "off":
        st.info("V67 is switched off. Saved records stay readable.")
    if shown == SECTIONS["pick"]:
        pick(st, root, now)
    elif shown == SECTIONS["accuracy"]:
        accuracy(st, root)
    elif shown == SECTIONS["agents"]:
        workers(st, root, now)
    elif shown == SECTIONS["replay"]:
        replay(st)
    else:
        about(st, root)


__all__ = ["SECTIONS", "card", "card_html", "render"]
