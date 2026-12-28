"""Read-only Streamlit page behind the existing website access gate."""

from pathlib import Path
from datetime import datetime
from v66_data import SYD, UTC, utc, folder, read, VERSION, digest
from v66_live import verify

PAGES = [
    "V66 Independent",
    "V65 Official",
    "V65 vs V66",
    "V66 Double 5",
    "V66 Single Match",
    "V66 Win/Draw/Loss",
    "Upcoming Predictions",
    "Finished Matches",
    "Historical Results",
    "Model Accuracy",
    "Agent Status",
    "Learning Progress",
    "Data Quality",
    "Backtesting",
]


def view(root, d, suffix=""):
    base = folder(root)
    paths = [base / "decisions" / (d + suffix + ".json")]
    if not suffix:
        paths.extend(
            [
                base / "decisions" / (d + "-preferred.json"),
                base / "previews" / (d + "-preview.json"),
            ]
        )
    for p in paths:
        if p.exists():
            r = read(p)
            verify(r)
            grade = read(base / "results" / p.name, {})
            return dict(r, result=grade if grade.get("source_sha") == r["sha"] else {})
    return None


def local(t):
    stamp = datetime.fromtimestamp(t, UTC) if isinstance(t, (float, int)) else utc(t)
    return stamp.astimezone(SYD).strftime("%d %b %Y · %H:%M %Z")


def official(st, root, d):
    st.subheader("V65 Official")
    r = read(root / "zz_agents" / "exact_five_big" / "decisions" / (d + ".json"), {})
    if (
        r.get("prediction_engine") != "V65"
        or r.get("status") != "frozen"
        or digest({k: v for k, v in r.items() if k != "record_sha256"})
        != r.get("record_sha256")
    ):
        st.info("No verified V65 lock for this date.")
        return
    actual = []
    for leg in r["legs"]:
        f = leg["fixture"]
        st.write(f["home_team"] + " v " + f["away_team"])
        g = read(
            root / "v47_pro_five" / "results" / (str(f["fixture_id"]) + ".json"), {}
        )
        if (
            g.get("provider") == "API-Football"
            and g.get("score_basis") == "regulation"
            and utc(g["kickoff_utc"]) == utc(f["kickoff_utc"])
            and all(str(g[k]) == str(f[k]) for k in ("home_team_id", "away_team_id"))
        ):
            actual.append(f"{g['home_goals']}-{g['away_goals']}")
    st.table([{"Match 1": a, "Match 2": b} for a, b in r["lines"]])
    state = (
        ("win" if actual in r["lines"] else "loss") if len(actual) == 2 else "pending"
    )
    st.caption(f"Locked {local(r['issued'])} · {state} · {' / '.join(actual)}")
    return state


def card(st, r):
    st.subheader("V66 Independent")
    if not r:
        st.info("No saved forecast for this date and window.")
        return
    if r["version"] == "V66-A.1":
        st.caption(
            "Independent model · Live shadow testing · Bookmaker input 0% · V63 input 0% · V64 input 0% · V65 input 0%"
        )
    p = r["pair"]
    result = r["result"]
    if not p:
        st.info(r["reason"])
        return
    preview = r["window"] in ("preferred", "preview")
    st.caption(
        f"{r['version']} · {r['window']} · {'Provisional' if preview else 'Locked'} · {local(r['issued'])}"
    )
    for j, i in enumerate(p["ids"], 1):
        f = next(g for g in r["games"] if g["id"] == i)
        st.image(
            [
                f"https://media.api-sports.io/football/teams/{t}.png"
                for t in (f["h"], f["a"])
            ],
            width=32,
        )
        st.write(f"**{j}  {f['home']} v {f['away']}**")
        st.caption(f"{f['league']} · {local(f['ko'])}")
        st.write(
            "Expected goals  "
            + " / ".join(
                f"{a['mu']:.2f} ({a['interval'][0]:.2f}–{a['interval'][1]:.2f})"
                for a in f["rates"]
            )
        )
        st.caption(
            "Approximate 95% ranges for scoring rates · "
            + ", ".join(str(x["all"]["n"]) for x in f["evidence"]["teams"])
            + " previous games · Missing "
            + ", ".join(f["aux"]["missing"])
        )
        final = result.get("matches", {}).get(str(i))
        if final:
            st.write("Result  " + final.get("score", final["state"]))
    st.table(
        [{"Match 1": a, "Match 2": b, "Estimate": f"{q:.2%}"} for a, b, q in p["lines"]]
    )
    st.metric("Five-line coverage", f"{p['coverage']:.2%}")
    st.caption(
        f"Miss estimate {p['miss']:.2%} · Uncalibrated · Created {local(r['created'])}"
    )
    if not preview:
        st.write("Settlement  **" + result.get("state", "pending") + "**")
    if result.get("review"):
        st.write(result["review"])
        if result.get("rank"):
            st.caption(f"Actual combination ranked {result['rank']:,} of 10,000")
    with st.expander("Evidence and uncertainty"):
        st.write(
            f"API-Football · {r['training']['n']:,} prior regulation results · Venue attack and defence adjusted for opposition"
        )
        st.write(f"Distinct scores per match  {p['distinct']}")
        for f in r["games"]:
            if f["id"] in p["ids"]:
                st.json(f["evidence"], expanded=False)
                st.json(f["aux"], expanded=False)
    return result.get("state")


def render(st, root):
    today = datetime.now(SYD).date()
    base = folder(root)
    st.link_button(
        "←  Official match centre", "https://ziczacscorepredict-ai.streamlit.app/"
    )
    st.caption("ZICZAC    /    SYDNEY    /    RESEARCH")
    st.title("V66 Independent")
    st.write("Live test model · Exploratory forecasts · V65 remains official")
    page = st.selectbox("Section", PAGES)
    d = st.date_input("Sydney match date", value=today).isoformat()
    if page == "Agent Status":
        from zz_agent_tools import AGENTS

        for a in AGENTS:
            item = read(base / "agents" / (a + ".json"))
            with st.expander(
                a
                + " · "
                + (item.get("error") or local(item["at"]) if item else "No receipt")
            ):
                if item:
                    st.json(item)
                else:
                    st.write("Waiting for execution")
        return
    if page == "Backtesting":
        report = read(Path(__file__).parent / "research/v66/summary.json", {})
        st.write(
            "Exploratory archive replay · comparisons use one pair per Sydney day."
        )
        if report:
            st.dataframe(report, hide_index=True)
        else:
            st.info("No completed replay here.")
        return
    if page in ("Model Accuracy", "Learning Progress"):
        accuracy = read(base / "accuracy.json", {})
        if accuracy:
            st.dataframe(
                [dict(window=k, **v) for k, v in accuracy.items()], hide_index=True
            )
        else:
            st.info("Waiting for verified results.")
        st.caption(
            "Initial review requires 28 standard days and 400 matches. Full review requires 60 days, 60 settled pairs and 1,000 matches. No automatic promotion."
        )
        return
    if page in ("Upcoming Predictions", "Historical Results", "Finished Matches"):
        days = sorted(
            {
                p.stem[:10]
                for name in ("decisions", "previews")
                for p in (base / name).glob("*.json")
            },
            reverse=page != "Upcoming Predictions",
        )
        count = 0
        for date in days:
            r = view(root, date)
            if not r or not r["pair"]:
                continue
            if page == "Upcoming Predictions" and any(
                g["ko"] <= datetime.now(UTC).timestamp()
                for g in r["games"]
                if g["id"] in r["pair"]["ids"]
            ):
                continue
            if page == "Finished Matches" and r["result"].get("state") not in (
                "win",
                "loss",
            ):
                continue
            with st.expander(date + " · " + r["result"].get("state", r["window"])):
                card(st, r)
            count += 1
        if not count:
            st.info("No matching records yet.")
        return
    if page == "V65 Official":
        official(st, root, d)
        return
    slot = st.selectbox("Forecast window", ["Daily", "T-120", "T-60", "T-30"])
    try:
        r = view(root, d, "" if slot == "Daily" else "-" + slot)
    except (ValueError, KeyError, TypeError):
        st.error("Record failed verification. Scores withheld.")
        return
    if page == "V65 vs V66":
        a, b = st.columns(2)
        with a:
            left = official(st, root, d)
        with b:
            right = card(st, r)
        if left in ("win", "loss") and right in ("win", "loss"):
            st.write(
                "Same outcome"
                if left == right
                else ("V65" if left == "win" else "V66") + " won this day"
            )
        return
    if page == "Data Quality":
        st.json(read(base / "collection.json", {"state": "awaiting source receipt"}))
        if r:
            st.json(dict(training=r["training"], excluded=r["skipped"]))
        return
    if page in ("V66 Single Match", "V66 Win/Draw/Loss") and r and r["games"]:
        f = st.selectbox(
            "Fixture", r["games"], format_func=lambda g: g["home"] + " v " + g["away"]
        )
        st.write(local(f["ko"]) + " · " + f["league"])
        st.table(
            [
                {"Outcome": s, "Estimate": f"{p:.2%}"}
                for s, p in zip(("Home", "Draw", "Away"), f["wdl"])
            ]
        )
        st.table([{"Score": s, "Estimate": f"{p:.2%}"} for s, p in f["top"]])
        st.write(
            r["result"]
            .get("matches", {})
            .get(str(f["id"]), {})
            .get("score", "Awaiting verified result")
        )
        return
    card(st, r)
