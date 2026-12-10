"""Top Score: every upcoming game with bookmaker prices, and its one most likely exact score.

Owner's request (10 Dec 2026): show every listed game with only its single
highest-probability score. Each chance is V49's probability (bookmaker-led
correct-score prices de-margined, then smoothed with a fitted goal model).
Games are the app's own priced fixtures for roughly the next 30 hours.

This is a live list, not a locked pick: the scores can change until kick-off as
prices move. Measured on 2,417 settled league games (see V49_NEW_METHOD_TEST.md
section 12), the single most likely score came in about 12-13% of the time.
"""
from datetime import datetime, timezone
from functools import lru_cache

HIT_RATE_NOTE = ("On 2,417 past games the single most likely score came in about 1 time in 8 "
                 "(12-13%); in Champions League games it is lower.")


def _top(probs):
    return max(probs.items(), key=lambda kv: (kv[1], -kv[0][0], -kv[0][1]))


def top_scores(root=None, now=None):
    """One row per upcoming priced game: its most likely score on V49 probabilities, by kickoff."""
    import v47_pro_five as v
    import v50_big_games as big
    cutoff = v.utc(now or datetime.now(timezone.utc))
    out = []
    for row in v.candidate_rows(root or v.ROOT, cutoff):
        market = row.get("market")
        if not market or not row.get("probs"):
            continue
        f = row["forecast"]
        kickoff = v.utc(f["kickoff_utc"])
        if kickoff <= cutoff:
            continue
        probs = big.smoothed(row)
        (home_goals, away_goals), chance = _top(probs)
        home, draw, away = big.win_chances(probs)
        league = big.league_id(f)
        comp = f.get("competition")
        if isinstance(comp, dict):
            comp = comp.get("name") or comp.get("code")
        out.append({"fixture_id": str(f["fixture_id"]), "kickoff_utc": kickoff.isoformat(),
                    "sydney_day": v.sydney_day(f["kickoff_utc"]),
                    "home_team": f["home_team"], "away_team": f["away_team"],
                    "competition": big.BIG.get(league) or str(comp or "").replace("World · ", ""),
                    "big_game": league in big.BIG,
                    "score": f"{home_goals}-{away_goals}", "chance": chance,
                    "home_win": home, "draw": draw, "away_win": away,
                    "bookmakers": len(market.get("bookmakers") or [])})
    out.sort(key=lambda r: (r["kickoff_utc"], r["home_team"]))
    return out


@lru_cache(maxsize=4)
def _cached(bucket):
    return top_scores(now=datetime.fromtimestamp(bucket * 300, timezone.utc))


def render(st):
    import v47_pro_five as v
    st.subheader("🎯 Top score · one most likely score for every game")
    st.info("Every upcoming game with bookmaker prices, with **one** score: its most likely exact score on V49's "
            "probabilities. Updated every few minutes until kick-off. " + HIT_RATE_NOTE +
            " This is information only, not a locked pick.")
    bucket = int(datetime.now(timezone.utc).timestamp() // 300)
    try:
        rows = _cached(bucket)
    except Exception:  # keep the page usable
        st.error("The game list could not be loaded right now. Please try again in a few minutes.")
        return
    if not rows:
        st.caption("No upcoming games with bookmaker prices in the next 30 hours.")
        return
    c1, c2 = st.columns(2)
    big_only = c1.toggle("Big games only", value=False, key="zz_top_big_only",
                         help="Champions League, Europa League, Conference League and the top five European leagues.")
    search = c2.text_input("Search team or league", value="", key="zz_top_search").strip().lower()
    shown = [r for r in rows if (not big_only or r["big_game"])
             and (not search or search in f"{r['home_team']} {r['away_team']} {r['competition']}".lower())]
    st.caption(f"{len(shown)} of {len(rows)} games · times in Sydney")
    for day in sorted({r["sydney_day"] for r in shown}):
        day_rows = [r for r in shown if r["sydney_day"] == day]
        st.markdown(f"#### {datetime.fromisoformat(day).strftime('%A %d %B')} · {len(day_rows)} games")
        table = [{"Time": v.utc(r["kickoff_utc"]).astimezone(v.SYDNEY).strftime("%-I:%M%p").lower(),
                  "Match": f"{r['home_team']} v {r['away_team']}",
                  "Top score": r["score"], "Chance": f"{r['chance']:.1%}",
                  "League": ("🏆 " if r["big_game"] else "") + r["competition"]} for r in day_rows]
        st.dataframe(table, hide_index=True, use_container_width=True,
                     height=min(38 * (len(table) + 1) + 3, 560))
