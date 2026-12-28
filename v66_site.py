"""Read-only Streamlit page behind the existing website access gate."""

from pathlib import Path
from datetime import datetime
from v66_data import SYD, UTC, utc, folder, read, VERSION, digest
from v66_live import verify

PAGES = [
    "V66 Independent",
    "V66 + Bookmakers",
    "Storage",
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
    st.title("V66 Research")
    st.write("Live test model · Exploratory forecasts · V65 remains official")
    target = {
        "agents": "Agent Status",
        "books": "V66 + Bookmakers",
        "storage": "Storage",
        "accuracy": "Model Accuracy",
    }.get(st.query_params.get("section"), PAGES[0])
    page = st.selectbox("Section", PAGES, index=PAGES.index(target))
    d = st.date_input("Sydney match date", value=today).isoformat()
    if page == "Agent Status":
        return operations(st, root)
    if page == "V66 + Bookmakers":
        return market_page(st, root, d)
    if page == "Storage":
        return storage(st, root)
    if page == "Backtesting":
        backtest(st, read(Path(__file__).parent / "research/v66/long_replay.json", {}))
        report = read(Path(__file__).parent / "research/v66/summary.json", {})
        st.write("**First replay** · 12 to 28 December 2026, one pair per Sydney day")
        if report:
            st.dataframe(report, hide_index=True)
        else:
            st.info("No completed replay here.")
        return
    if page == "Model Accuracy":
        return accuracy(st, root)
    if page == "Learning Progress":
        table = read(base / "accuracy.json", {})
        if table:
            st.dataframe(
                [dict(window=k, **v) for k, v in table.items()], hide_index=True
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


def operations(st, root):
    from zz_agent_tools import AGENTS
    from zz_agent_v66 import worker_status

    now = datetime.now(UTC)
    seen = {a: worker_status(root, a, now) for a in AGENTS}
    good = sum(r["status"] in ("Running", "Successful") for r in seen.values())
    st.metric("Workers running or successful", f"{good} / {len(seen)}")
    st.caption(
        "Sydney time · Stale means a report is over 15 minutes late. Disconnected means none has come for three hours. "
        "A worker is never shown as successful because it is switched on, only because its last report says so."
    )
    st.table(
        [
            {"Worker": a.upper(), "Status": r["status"], "Last success": local(r["last"]) if r["last"] else "—"}
            for a, r in seen.items()
        ]
    )
    for a, r in seen.items():
        with st.expander(f"{a.upper()} · {AGENTS[a]} · {r['status']}"):
            st.write(r["text"])
            if r["due"]:
                st.caption("Next report due " + local(r["due"]))
            item = read(folder(root) / "agents" / (a + ".json"), {})
            if item:
                st.json(item, expanded=False)
    st.button("Refresh worker status")


def _part(box):
    return f"{box['hits']} ({box['rate']:.1%})" if box else "—"


def _span(box, digits=3):
    if not box:
        return "—"
    out = f"{box['mean']:.{digits}f}"
    return out if box["low"] is None else out + f" ({box['low']:.{digits}f} to {box['high']:.{digits}f})"


def _ci(r):
    return f"{r[0]:.0%} to {r[1]:.0%}" if r else "—"


def _columns(st, names, rows):
    st.table([{"": label, **dict(zip(names, values))} for label, values in rows])


def accuracy(st, root):
    """The three models side by side. Prospective records only."""
    board = read(folder(root) / "scoreboard.json", {})
    if not board:
        st.info("The first comparison is written at the next audit.")
        return
    arms, names = ("V65", "V66", "V66-M"), ("V65", "V66", "V66 + Books")
    pairs, own = [board["pairs"][a] for a in arms], [board["matches"][a] for a in arms]
    st.subheader("All three models")
    if not board["enough"]:
        need = board["need"]
        st.warning(
            f"Too early to call any model better. That needs {need['pairs']} settled doubles and {need['matches']:,} settled "
            f"matches over {need['days']} days for each model."
        )
    st.write("**Daily five double** · each model's own pick")
    _columns(st, names, [
        ("Picks", [str(p["predictions"]) for p in pairs]),
        ("Hits / misses", [f"{p['hits']} / {p['misses']}" for p in pairs]),
        ("Pending / void", [f"{p['pending']} / {p['void']}" for p in pairs]),
        ("Hit rate, 95% range", [_ci(p["range"]) for p in pairs]),
        ("Hits expected", [f"{p['expected']:.2f}" if p["settled"] else "—" for p in pairs]),
        ("Brier score", [f"{p['brier']:.3f}" if p["settled"] else "—" for p in pairs]),
        ("Log loss", [f"{p['log_loss']:.3f}" if p["settled"] else "—" for p in pairs]),
        ("Days without a pick", [f"{p['days_without_pick']} of {p['days']}" for p in pairs]),
    ])
    st.write("**Every match each model sealed before kickoff**")
    rows = [("Sealed", [str(m["sealed"]) for m in own]), ("Settled", [str(m["n"]) for m in own]),
            ("Pending / void", [f"{m['pending']} / {m['void']}" for m in own])]
    rows += [(label, [_part(m.get(k)) for m in own]) for label, k in (
        ("Exact score", "exact"), ("In its five likeliest", "five"), ("Win, draw or loss", "result"))]
    rows += [(label, [_span(m.get(k)) for m in own]) for label, k in (
        ("Score log loss", "loss"), ("Score Brier", "brier"), ("Result log loss", "result_loss"), ("Result Brier", "result_brier"))]
    _columns(st, names, rows)
    st.write("**The same matches only**")
    shown = False
    for part in board["common"]:
        if not part["n"]:
            continue
        shown = True
        cols = [names[arms.index(a)] for a in part["arms"]]
        score = [part["scores"][a] for a in part["arms"]]
        st.write(" and ".join(cols) + f" · {part['n']} settled matches")
        _columns(st, cols, [
            ("Exact score", [_part(m["exact"]) for m in score]),
            ("In its five likeliest", [_part(m["five"]) for m in score]),
            ("Win, draw or loss", [_part(m["result"]) for m in score]),
            ("Score log loss", [_span(m["loss"]) for m in score]),
            ("Score Brier", [_span(m["brier"]) for m in score]),
        ])
    if not shown:
        st.info("No match has been settled for two models yet.")
    st.caption(
        "Lower is better for log loss and Brier. V65 seals a match about an hour before kickoff and V66 at midnight in "
        "Sydney, so V65 knows more by then. Replays of old matches are not counted here. See Backtesting."
    )
    same = board["same_days"]
    st.caption(f"Days both V65 and V66 have a settled double: {same['days']} · V65 hit {same['v65']} · V66 hit {same['v66']}")
    if any(board["records_refused"].values()) or board["results_in_dispute"]:
        st.error(f"Left out for review: {sum(board['records_refused'].values())} records and {len(board['results_in_dispute'])} disputed results.")
    for a, name, m in zip(arms, names, own):
        if not m["n"]:
            continue
        with st.expander(f"{name} · by stated chance and league"):
            st.table([
                {"Stated chance": f"{b['low']:.0%} to {b['high']:.0%}", "Matches": b["n"], "Said": f"{b['stated']:.1%}", "Hit": f"{b['actual']:.1%}"}
                for b in m["calibration"]
            ])
            st.table([{"League": x["league"], "Matches": x["n"], "Exact": x["exact"], "Result": x["result"]} for x in m["leagues"]])


def backtest(st, long):
    """What the same method would have done on old matches. Never mixed with the live record."""
    if not long:
        return
    now, best = long["doubles"]["A today | any"], max(long["doubles"].values(), key=lambda r: r["rate"])
    st.subheader("Two years replayed")
    st.write(
        f"Over {now['days']} days V66's own pick would have hit **{now['hits']} times, {now['rate']:.1%}** "
        f"(95% range {now['range'][0]:.1%} to {now['range'][1]:.1%}). It promised {now['stated']:.1%}, which is too much. "
        f"The best of {len(long['matches'])} versions tried reached {best['rate']:.1%}, and the ranges of all versions overlap."
    )
    st.table([
        {"Version": k, "Score log loss": f"{r['log_loss']:.4f}", "Exact": f"{r['exact']:.1%}", "Double hits": f"{long['doubles'][k + ' | any']['rate']:.1%}", "Promised": f"{long['doubles'][k + ' | any']['stated']:.1%}"}
        for k, r in long["matches"].items()
    ])
    st.caption(
        f"{next(iter(long['matches'].values()))['n']:,} matches. Each week was forecast from matches played before it. Old results are "
        "assumed known three hours after kickoff. A replay is not a live result and is not counted under Model Accuracy."
    )


def last_data(root):
    """When match data last arrived from API-Football, from the saved feeds themselves."""
    times = [p.stem.split("-", 3)[-1] for p in (folder(root) / "raw").glob("*.json")]
    try:
        return datetime.strptime(max(times), "%Y%m%dT%H%M%S%f").replace(tzinfo=UTC)
    except ValueError:
        return None


def storage(st, root):
    base = folder(root)
    recovery = read(base / "storage" / "recovery.json", {})
    seen = last_data(root)
    st.subheader("Storage")
    st.table([
        {"": "Last match data received", "Now": local(seen.timestamp()) if seen else "—"},
        {"": "V66 daily and research locks", "Now": str(len(list((base / "decisions").glob("*.json"))))},
        {"": "V66 + Bookmakers locks", "Now": str(len(list((base / "market_locks").glob("*.json"))))},
        {"": "Recovery test on this data", "Now": recovery.get("state", "awaiting check")},
        {"": "Tested", "Now": local(recovery["at"]) if recovery.get("at") else "—"},
    ])
    st.write("**Private PostgreSQL in Sydney**")
    st.write(
        "The database copies the published records by itself: V66 every 5 minutes, the official picks and all ten agents' "
        "work every 20 minutes, and the full match and prediction history every hour. It rebuilds and checks everything "
        "it holds once a day. Raw provider answers and full price lists are too large for the free plan. They stay on "
        "GitHub, and the database holds the fingerprint of each file."
    )
    st.link_button("Open private database", "https://supabase.com/dashboard/project/quvgqsapfyqicgfkouvu/editor?schema=ziczac_archive")
    st.caption(
        "This page cannot see the database, which has no public address. Its real state is in the views "
        "ziczac_archive.health and v66_private.health. A timetable alone does not prove a successful copy."
    )


WHY = {
    "MISSING": "No correct-score prices",
    "PROVIDER_EXPIRED": "Prices too old at the bookmaker feed",
    "RECEIPT_EXPIRED": "Prices not checked recently enough",
    "started, stale or changed": "Started, moved, or no fresh fixture data",
}


def skipped(st, checks):
    """Why matches could not be priced, in words."""
    rows = [
        {"Reason": WHY.get(k, k.replace("_", " ").capitalize()), "Matches": n}
        for k, n in sorted((checks or {}).items(), key=lambda kv: -kv[1]) if k != "eligible" and n
    ]
    if rows:
        st.write(f"Matches with usable prices: **{(checks or {}).get('eligible', 0)}** · a pair needs two")
        st.table(rows)


def market_page(st, root, d):
    base = folder(root)
    st.subheader("V66 + Bookmakers")
    st.caption(
        "Separate shadow test · V66 mixed with the bookmakers' prices after their margin is removed. The weight of the prices is learned from finished matches. A score nobody quotes keeps V66's own chance."
    )
    market = read(base / "market_status.json", {})
    state = market.get("days", {}).get(d, {})
    lock = base / "market_locks" / (d + ".json")
    preview = not lock.exists()
    r = read(base / "market_previews" / lock.name if preview else lock)
    if market.get("at"):
        st.caption("Last price check · " + local(market["at"]))
    if (
        not r
        or preview
        and (state.get("sha") != r["sha"] or state.get("state") != "preview")
    ):
        st.info(
            "No verified pair. Each match needs fresh 90-minute score lists from at least three bookmakers."
        )
        if state:
            st.write(state["state"].capitalize())
            skipped(st, state.get("checks"))
        return
    verify(r)
    legs = [next(g for g in r["games"] if g["id"] == i) for i in r["pair"]["ids"]]
    if preview and any(
        datetime.now(UTC) > utc(g["prices"]["check"]["expires"])
        or datetime.now(UTC).timestamp() >= g["ko"]
        for g in legs
    ):
        st.info("The preview has expired. Waiting for new prices.")
        return
    result = read(base / "market_results" / lock.name, {})
    if result.get("source_sha") != r["sha"]:
        result = {}
    st.caption(r["version"] + " · " + r["window"] + " · " + local(r["issued"]))
    for j, g in enumerate(legs, 1):
        st.write(f"**{j}  {g['home']} v {g['away']}**")
        st.caption(g["league"] + " · " + local(g["ko"]))
        st.write("Bookmakers · " + ", ".join(g["prices"]["accepted"]))
        final = result.get("matches", {}).get(str(g["id"]), {})
        if final:
            st.write("Recorded result", final.get("score", final["state"]))
    p = r["pair"]
    st.table(
        [{"Match 1": x, "Match 2": y, "Estimate": f"{z:.2%}"} for x, y, z in p["lines"]]
    )
    st.metric("Five-line coverage", f"{p['coverage']:.2%}")
    learned = r.get("share_from") or {}
    st.caption(
        f"Prices count for {r['share']:.0%}, V66 for {1 - r['share']:.0%}"
        + (f" · learned from {learned['study']:,} earlier matches and {learned['own']} of its own" if learned.get("study") else "")
    )
    st.caption(
        "Uncalibrated estimate · "
        + ("Provisional" if preview else "Locked · " + result.get("state", "pending"))
    )
    with st.expander("Price evidence and excluded matches"):
        skipped(st, dict(r["skipped"], eligible=len(r["games"])))
        for g in legs:
            st.json(g["prices"])
