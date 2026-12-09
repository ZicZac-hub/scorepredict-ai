"""Pro Five Doubles page: today's bookmaker-calibrated pick and its real record."""
from datetime import datetime, timezone
from functools import lru_cache
import json
from pathlib import Path

from sydney_display import sydney_timestamp
from v47_pro_five import OUT_NAME, ROOT, evaluate, freeze, sydney_day

STATUS = ROOT / OUT_NAME / "status.json"
BACKTEST = ROOT / OUT_NAME / "backtest.json"


@lru_cache(maxsize=4)
def _live(bucket):
    now = datetime.fromtimestamp(bucket * 300, timezone.utc)
    return freeze(now=now, publish=False), evaluate(now=now)


def _read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _time(value):
    return sydney_timestamp(value, "%a %d %b, %I:%M %p")


def _set_card(st, record, official):
    legs = record["fixtures"]
    badge = "✅ OFFICIAL · frozen before kickoff" if official else "🕒 LIVE PREVIEW · can still change"
    st.markdown(f"**{badge}**")
    threshold = record.get("strong_threshold", 0.11)
    if record["estimated_coverage"] >= threshold:
        st.success(f"💪 STRONG DAY · estimated chance {record['estimated_coverage']:.1%} "
                   f"(at or above {threshold:.0%}) · recommended")
    else:
        st.warning(f"⚠️ WEAK DAY · estimated chance {record['estimated_coverage']:.1%} "
                   f"(below {threshold:.0%}) · consider skipping today")
    for leg in legs:
        books = len(leg.get("bookmakers") or [])
        comp = leg.get("competition")
        comp = comp.get("name") or comp.get("code") if isinstance(comp, dict) else comp
        st.markdown(f"⚽ **{leg['home_team']} v {leg['away_team']}** · {_time(leg['kickoff_utc'])}  \n"
                    f"<small>{comp or ''} · {books} bookmakers · prices checked "
                    f"{_time(leg.get('prices_observed_utc'))}</small>",
                    unsafe_allow_html=True)
    st.table([{"#": i + 1, legs[0]["home_team"] + " v " + legs[0]["away_team"]: p["score1"],
               legs[1]["home_team"] + " v " + legs[1]["away_team"]: p["score2"],
               "Chance": f"{p['joint_probability']:.1%}",
               "Fair odds": f"{1 / p['joint_probability']:.1f}"}
              for i, p in enumerate(record["five_doubles"])])
    st.caption("Fair odds = 1 ÷ chance. A double is only good value if your bookmaker pays MORE than "
               "its fair odds; compare prices across bookmakers and take the best.")
    cover = record["estimated_coverage"]
    st.caption(f"Chance that one of these five wins: about {cover:.1%} (roughly 1 in {round(1 / cover)}). "
               + ("" if official else f"Locks automatically at {_time(record.get('freezes_at_utc'))} "
                  "(12am Sydney, or 20 minutes before kickoff if that is earlier)."))


SHADOW = ROOT / OUT_NAME / "sportmonks_shadow" / "status.json"
LABELS = {"v47_xg10": "V47 + 10% Sportmonks xG", "v47_xg20": "V47 + 20% Sportmonks xG",
          "v47_pred15": "V47 + 15% Sportmonks Predictions", "sportmonks_pred": "Sportmonks Predictions only"}


def _sportmonks(st):
    report = _read(SHADOW)
    st.markdown("### Sportmonks side-by-side test")
    if not report:
        st.caption("The first comparison report is being prepared.")
        return
    rule = report["rule"]["min_settled_fixtures"]
    if report.get("promoted"):
        st.success(f"Switched on: {LABELS[report['promoted']['method']]} beat V47 and is now used.")
    else:
        st.caption(f"Collecting evidence. Sportmonks is only switched on if it beats V47 on at least "
                   f"{rule} settled matches. Picks are unchanged until then.")
    rows = []
    for name, m in report["methods"].items():
        if name == "v47" or not m.get("settled_fixtures"):
            continue
        imp = m.get("log_loss_improvement_vs_v47") or {}
        rows.append({"Challenger": LABELS[name], "Settled matches": f"{m['settled_fixtures']}/{rule}",
                     "Log loss (V47 → challenger)": f"{m['v47_log_loss_same_fixtures']} → {m['score_log_loss']}",
                     "Better than V47?": "Yes" if imp.get("lower_95", 0) > 0 else
                     ("No" if imp.get("upper_95", 1) < 0 else "Not clear yet")})
    if rows:
        st.dataframe(rows, use_container_width=True, hide_index=True)
    if not report.get("predictions_add_on_records"):
        st.caption("Sportmonks Predictions add-on: off. If you buy it and set "
                   "SPORTMONKS_PREDICTIONS_ENABLED=true, it joins this test automatically.")


@lru_cache(maxsize=4)
def _live_results(bucket):
    import v47_result_five as rf
    now = datetime.fromtimestamp(bucket * 300, timezone.utc)
    return rf.freeze(now=now, publish=False), rf.evaluate(now=now)


def _result_card(st, rec, official):
    import v47_result_five as rf
    legs = rec["fixtures"]
    st.markdown("**" + ("✅ OFFICIAL · frozen before kickoff" if official else "🕒 LIVE PREVIEW · can still change") + "**")
    for leg in legs:
        comp = leg.get("competition")
        comp = comp.get("name") or comp.get("code") if isinstance(comp, dict) else comp
        st.markdown(f"⚽ **{leg['home_team']} v {leg['away_team']}** · {_time(leg['kickoff_utc'])}  \n"
                    f"<small>{comp or ''} · {len(leg.get('bookmakers') or [])} bookmakers</small>",
                    unsafe_allow_html=True)
    name = lambda leg, r: {"H": leg["home_team"] + " win", "D": "Draw", "A": leg["away_team"] + " win"}[r]
    st.table([{"#": i + 1, legs[0]["home_team"] + " v " + legs[0]["away_team"]: name(legs[0], p["result1"]),
               legs[1]["home_team"] + " v " + legs[1]["away_team"]: name(legs[1], p["result2"]),
               "Chance": f"{p['joint_probability']:.1%}",
               "Fair odds": f"{1 / p['joint_probability']:.2f}"} for i, p in enumerate(rec["five_doubles"])])
    exact = rec.get("exact_five_for_pair")
    if exact:
        st.markdown(f"**Optional: exact scores for this same pair** (about {exact['coverage']:.0%} chance one wins)")
        st.table([{"#": i + 1, legs[0]["home_team"] + " v " + legs[0]["away_team"]: p["score1"],
                   legs[1]["home_team"] + " v " + legs[1]["away_team"]: p["score2"],
                   "Chance": f"{p['joint_probability']:.1%}"} for i, p in enumerate(exact["five_doubles"])])
    _result_money(st, rec)
    if rec.get("play", rec["estimated_coverage"] >= 0.88):
        st.success(f"✅ PLAY · estimated chance {rec['estimated_coverage']:.0%}")
    else:
        st.warning(f"⏸️ SKIP TODAY · estimated chance {rec['estimated_coverage']:.0%} is below "
                   f"{rec.get('play_threshold', 0.88):.0%}")
    st.caption("Estimates at the very top run slightly high; expect roughly 89–94% in practice. "
               "Both of today's sets lock together at 12am Sydney, or 20 minutes before the first picked match if that is earlier."
               + ("" if official else f" Latest lock time: {_time(rec.get('freezes_at_utc'))}."))


def _result_section(st, bucket):
    st.markdown("#### Result Five Double · highest chance of a 'win'")
    st.info("Five home/draw/away doubles on the two matches with the highest chance. It 'wins' almost "
            "every day (19 of 19 days on 2,294 settled matches) because it covers about 96% of outcomes, "
            "but at real bookmaker prices it returned about 0.70 per 1 staked with equal stakes and 0.87 "
            "with dutching: on most winning days it paid back less than was staked. Kept for the record.")
    try:
        scan, record = _live_results(bucket)
    except Exception:
        status = _read(STATUS) or {}
        scan, record = status.get("result_scan") or {"days": {}}, status.get("result_record") or {"rows": []}
    frozen = {r["day"] for r in record.get("rows", [])}
    for day, summary in sorted(scan.get("days", {}).items()):
        st.markdown(f"**{datetime.fromisoformat(day).strftime('%A %d %B')} (Sydney)**")
        rec = _read(ROOT / OUT_NAME / "result_sets" / f"{day}.json") if day in frozen else None
        if rec:
            _result_card(st, rec, True)
        elif summary.get("preview"):
            _result_card(st, summary["preview"], False)
        else:
            st.caption("Waiting for bookmaker prices.")
    weekly = record.get("weekly") or []
    if weekly:
        this = weekly[-1]
        limit = record.get("max_weekly_losses", 2)
        msg = f"This week ({this['week']}): {this['wins']} wins, {this['losses']} losses (limit {limit})."
        (st.success if this["within_limit"] else st.error)(msg)
        ok = sum(w["within_limit"] for w in weekly)
        st.caption(f"Weeks within the 2-loss limit: {ok} of {len(weekly)}.")
    v, h = record.get("verified_sets", 0), record.get("hits", 0)
    cols = st.columns(3)
    cols[0].metric("Result sets settled", v)
    cols[1].metric("Wins", h, f"{h / v:.0%}" if v else None)
    cols[2].metric("Pending", record.get("pending_sets", 0))
    if record.get("rows"):
        st.dataframe([{"Day": r["day"],
                       "Matches": " / ".join(f["home_team"] + " v " + f["away_team"] for f in r["fixtures"]),
                       "Final": " & ".join(s or "pending" for s in r["actual_scores"]),
                       "Result": "↩️ Void" if r["status"] == "void"
                       else {True: "✅ Win", False: "❌ Miss", None: "⏳"}[r["hit"]]}
                      for r in reversed(record["rows"])], use_container_width=True, hide_index=True)


def _live_exact70(bucket):
    import v47_exact70 as x
    now = datetime.fromtimestamp(bucket * 300, timezone.utc)
    return x.freeze(now=now, publish=False), x.evaluate(now=now)


def _exact70_card(st, rec, official):
    legs = rec["fixtures"]
    st.markdown("**" + ("✅ OFFICIAL · frozen before kickoff" if official else "🕒 LIVE PREVIEW · can still change") + "**")
    for leg in legs:
        comp = leg.get("competition")
        comp = comp.get("name") or comp.get("code") if isinstance(comp, dict) else comp
        st.markdown(f"⚽ **{leg['home_team']} v {leg['away_team']}** · {_time(leg['kickoff_utc'])}  \n"
                    f"<small>{comp or ''} · {len(leg.get('bookmakers') or [])} bookmakers</small>",
                    unsafe_allow_html=True)
    m1 = legs[0]["home_team"] + " v " + legs[0]["away_team"]
    m2 = legs[1]["home_team"] + " v " + legs[1]["away_team"]
    st.success(f"🎯 {rec['line_count']} exact-score doubles · estimated chance one wins "
               f"{rec['estimated_coverage']:.0%} (target {rec['target']:.0%})")
    st.markdown("**How to place: for each score of the first match, double it with each listed score "
                "of the second match.**")
    st.table([{m1: g["score1"], m2 + " (double with each)": ", ".join(g["scores2"]),
               "Lines": len(g["scores2"]), "Chance": f"{g['chance']:.1%}"} for g in rec["groups"]])
    with st.expander(f"All {rec['line_count']} lines with fair odds"):
        st.dataframe([{"#": i + 1, m1: p["score1"], m2: p["score2"], "Chance": f"{p['joint_probability']:.2%}",
                       "Fair odds": f"{1 / p['joint_probability']:.0f}"} for i, p in enumerate(rec["lines"])],
                     use_container_width=True, hide_index=True)
    st.caption("All of today's sets lock together at 12am Sydney, or 20 minutes before the first picked match if that is earlier."
               + ("" if official else f" Latest lock time: {_time(rec.get('freezes_at_utc'))}."))


def _exact70_section(st, bucket):
    st.markdown("#### Exact-score double · 70% target (more than your 10-line limit)")
    st.info("One pair a day, with as many exact-score combinations as it takes to reach a 70% chance "
            "(the pair needing the fewest is chosen). Tested on 1,451 settled matches over 19 days: "
            "median 83 lines a day, won 17 of 19 days (89%).")
    st.warning("High hit rate is not profit: at median bookmaker prices the test returned about 0.88 "
               "for every 1 staked across all lines (a loss), because of the bookmakers' margin. "
               "19 days is a small sample. Stake small.")
    try:
        scan, record = _live_exact70(bucket)
    except Exception:
        status = _read(STATUS) or {}
        scan, record = status.get("exact70_scan") or {"days": {}}, status.get("exact70_record") or {"rows": []}
    frozen = {r["day"] for r in record.get("rows", [])}
    for day, summary in sorted(scan.get("days", {}).items()):
        st.markdown(f"**{datetime.fromisoformat(day).strftime('%A %d %B')} (Sydney)**")
        rec = _read(ROOT / OUT_NAME / "exact70_sets" / f"{day}.json") if day in frozen else None
        if rec:
            _exact70_card(st, rec, True)
        elif summary.get("preview"):
            _exact70_card(st, summary["preview"], False)
        else:
            st.caption({"no_pair_reaches_target": "No pair reaches 70% within the line limit today.",
                        "decision_expired_retry": "Retrying with the next available pair."}.get(
                summary.get("status"), "Waiting for bookmaker prices."))
    weekly = record.get("weekly") or []
    if weekly:
        this = weekly[-1]
        msg = (f"This week ({this['week']}): {this['wins']} wins, {this['losses']} losses "
               f"(limit {record.get('max_weekly_losses', 2)}).")
        (st.success if this["within_limit"] else st.error)(msg)
    v, h = record.get("verified_sets", 0), record.get("hits", 0)
    cols = st.columns(3)
    cols[0].metric("Exact doubles settled", v)
    cols[1].metric("Wins", h, f"{h / v:.0%}" if v else None)
    cols[2].metric("Pending", record.get("pending_sets", 0))
    if record.get("rows"):
        st.dataframe([{"Day": r["day"],
                       "Matches": " / ".join(f["home_team"] + " v " + f["away_team"] for f in r["fixtures"]),
                       "Lines": r["line_count"],
                       "Final": " & ".join(s or "pending" for s in r["actual_scores"]),
                       "Result": "↩️ Void" if r["status"] == "void"
                       else {True: "✅ Win", False: "❌ Miss", None: "⏳"}[r["hit"]]}
                      for r in reversed(record["rows"])], use_container_width=True, hide_index=True)



# --------------------------------------------------------------- V48 daily pair (Bet 1 five + Bet 2 ten)

PAIR_DIR = "pair_sets"
RESEARCH = ROOT / OUT_NAME / "value_research.json"
REPLAY_SNAPSHOT = ROOT / "diagnostics" / "v48_shared_cutoff_replay.json"
FIVE_ATTRIBUTION = {
    "hit": "Both scores matched the same line",
    "one_leg_score_outside_selected_options": "One final score was absent",
    "both_leg_scores_outside_selected_options": "Both final scores were absent",
    "leg_scores_present_but_not_in_same_combination": "Both scores appeared on different lines",
}


@lru_cache(maxsize=4)
def _live_pair(bucket):
    import v48_daily_pair as t
    now = datetime.fromtimestamp(bucket * 300, timezone.utc)
    return t.freeze(now=now, publish=False), t.evaluate(now=now)


@lru_cache(maxsize=8)
def _custom_dossier(day, bucket):
    """Research for the owner's own pair, built from what is stored now."""
    import v48_dossier
    rec = _read(ROOT / OUT_NAME / "custom_sets" / f"{day}.json") or {}
    legs = rec.get("fixtures") or []
    if len(legs) != 2:
        return None
    lines = (rec["five"]["lines"] + rec["ten_next"]["lines"])[:10]   # Bet 2 = the ten most likely
    cutoff = min(datetime.now(timezone.utc), min(datetime.fromisoformat(x["kickoff_utc"]) for x in legs))
    return v48_dossier.build(ROOT, legs, cutoff, lines=lines)


def _pct(x):
    return f"{x:.0%}" if x is not None else "–"


def _money_box(st, money, lines):
    if not money:
        st.caption("💰 Money check: no single bookmaker priced both matches' scores yet.")
        return
    lo, hi = money["payout_if_won_best_book"]
    best, med = money["expected_return_per_unit_best_book"], money["expected_return_per_unit_median"]
    n = money["priced_lines"]
    text = (f"💰 **Money check.** Stake 1 on each of the {n} priced lines = {n} staked. If one wins you "
            f"get back **{lo:.0f} to {hi:.0f}** at the best bookmaker. Average return for every 1 staked: "
            f"**{best:.2f}** at the best bookmaker, **{med:.2f}** at a typical one")
    if best < 1:
        st.warning(text + f". On average this loses about {1 - best:.0%}–{1 - med:.0%} of the stake, "
                   "because bookmakers build a big margin into exact-score prices. Only stake what you "
                   "are happy to lose, and always take the best price.")
    else:
        st.info(text + ". The best bookmaker is paying above the consensus price today. That has not "
                "been shown to repeat reliably, so treat it as a small bonus, not an edge.")


def _dossier(st, dossier):
    if not dossier:
        return
    with st.expander("🔎 Match research for this pair (for your judgement; it does not change the chances)"):
        st.caption("The chances come from bookmaker prices, which already move on team news. On 2,294 "
                   "settled games, none of the extra facts tested (xG, lineups, rest days, bookmaker "
                   "disagreement, fresher prices) improved them by more than noise.")
        for leg in dossier.get("legs", []):
            st.markdown(f"#### {leg['match']}")
            mv = leg.get("movement") or {}
            now = mv.get("now") or {}
            if now:
                line = (f"Bookmakers now: home {now['home_win']:.0%} · draw {now['draw']:.0%} · "
                        f"away {now['away_win']:.0%} · over 2.5 goals {now['over_2_5']:.0%} · "
                        f"top score {mv['top_score_now'][0]} ({mv['top_score_now'][1]:.0%}) · "
                        f"{mv.get('bookmakers_now')} bookmakers")
                if mv.get("first"):
                    big = mv["biggest_move"]
                    names = {"home_win": "home win", "draw": "draw", "away_win": "away win",
                             "over_2_5": "over 2.5 goals"}
                    line += (f"  \nPrice movement since {_time(mv['from_utc'])}: biggest change "
                             f"{names[big['market']]} {big['change']:+.1%}")
                    if abs(big["change"]) >= 0.05:
                        line += " ⚠️ big move, often team news"
                else:
                    line += "  \nPrice movement: only one price check so far."
                st.markdown(line)
            ag = leg.get("agreement")
            if ag:
                st.caption(f"Bookmaker agreement on {ag['score']}: {ag['lowest']:.0%} ({ag['lowest_book']}) "
                           f"to {ag['highest']:.0%} ({ag['highest_book']}) across {ag['books']} bookmakers.")
            tr = leg.get("league_track_record")
            if tr:
                st.caption(f"League record ({tr['games']} settled games): the five most likely scores came in "
                           f"{tr['top5_actual']:.0%} of the time (prices said {tr['top5_predicted']:.0%}); "
                           f"average {tr['mean_goals']:.1f} goals a game.")
            rows = []
            for side in ("home", "away"):
                team = (leg.get("teams") or {}).get(side) or {}
                sm = team.get("summary")
                if sm:
                    long = team.get("long_summary") or {}
                    rows.append({"Team": team["name"], "Last 10 (newest first)": sm["form"],
                                 "Scored/game (last 10)": sm["goals_for_per_game"],
                                 "Conceded/game (last 10)": sm["goals_against_per_game"],
                                 "Past games checked": team.get("history_games", sm["games"]),
                                 "Scored/conceded (all)": f"{long['goals_for_per_game']}/"
                                                          f"{long['goals_against_per_game']}" if long else "",
                                 "Most common scores (all)": ", ".join(long.get("common_scores") or []),
                                 "Recent scores": ", ".join(g["score"] for g in team["games"][:6]),
                                 "Source": team["source"]})
            if rows:
                st.dataframe(rows, use_container_width=True, hide_index=True)
            else:
                st.caption("No recent finals stored for these teams yet.")
            if leg.get("head_to_head"):
                st.caption("Head-to-head (latest): " + "; ".join(
                    f"{g['date']} {g['home']} {g['home_goals']}-{g['away_goals']} {g['away']}"
                    for g in leg["head_to_head"][:10]))
            if leg.get("injuries") is not None:
                inj = leg["injuries"]
                st.caption(("Injuries/suspensions: " + "; ".join(
                    f"{i['player']} ({i['team']}, {i.get('reason') or i.get('type')})" for i in inj[:12]))
                    if inj else "Injuries/suspensions: none reported.")
            elif not leg.get("api_research_at_utc"):
                st.caption("Up to three seasons of each team's games (usually 100+), head-to-head and "
                           "injuries from API-Football are collected automatically within 8 hours of kickoff.")


def _history(st, check):
    """The 100+ game history model next to the bookmakers' lines."""
    if not check:
        return
    if check.get("status") != "ok":
        st.caption("📚 Team history check: waiting for at least 15 past games per team (collected "
                   "automatically within 8 hours of kickoff: up to three seasons, usually 100+ games).")
        return
    st.markdown("**📚 Team history check** (each team's past games, newest count most)")
    for leg in check["legs"]:
        st.caption(f"{leg['match']}: {leg['games'][0]} + {leg['games'][1]} past games "
                   f"({leg['venue_games'][0]} home games of the home side, {leg['venue_games'][1]} away games "
                   f"of the away side) → history expects {leg['expected_goals'][0]:.2f}–{leg['expected_goals'][1]:.2f}. "
                   "History's top scores: " + ", ".join(f"{s} ({p:.0%})" for s, p in leg["history_top_scores"][:3])
                   + " · bookmakers' top scores: "
                   + ", ".join(f"{s} ({p:.0%})" for s, p in leg["bookmaker_top_scores"][:3]))
    agree = check.get("history_agrees_on_five")
    five_b, five_h = check.get("five_chance_bookmakers"), check.get("five_chance_history")
    if five_b is not None and five_h is not None:
        st.caption(f"Bet 1 chance: bookmakers {five_b:.1%}, team history {five_h:.1%}. History's own top five "
                   f"lines include {agree} of these five.")


def _bet_table(st, legs, bet, start):
    m1 = legs[0]["home_team"] + " v " + legs[0]["away_team"]
    m2 = legs[1]["home_team"] + " v " + legs[1]["away_team"]
    priced = {(x["score1"], x["score2"]): x for x in ((bet.get("money") or {}).get("lines") or [])}
    rows = []
    for i, p in enumerate(bet["lines"]):
        x = priced.get((p["score1"], p["score2"])) or {}
        rows.append({"#": start + i, m1: p["score1"], m2: p["score2"],
                     "Chance": f"{p['joint_probability']:.1%}",
                     "Fair odds": f"{1 / p['joint_probability']:.0f}",
                     "Best price": f"{x['best_price']:.0f} ({x['best_book']})" if x.get("best_price") else "–",
                     "Typical price": f"{x['median_price']:.0f}" if x.get("median_price") else "–"})
    st.table(rows)


def _legs(st, legs, scores=None):
    for i, leg in enumerate(legs):
        comp = leg.get("competition")
        comp = comp.get("name") or comp.get("code") if isinstance(comp, dict) else comp
        final = f" · final **{scores[i]}**" if scores and scores[i] else ""
        st.markdown(f"⚽ **{leg['home_team']} v {leg['away_team']}** · {_time(leg['kickoff_utc'])}{final}  \n"
                    f"<small>{comp or ''} · {len(leg.get('bookmakers') or [])} bookmakers</small>",
                    unsafe_allow_html=True)


def _bet_block(st, title, legs, bet, start, result=None):
    cov = bet["estimated_coverage"]
    st.markdown(f"### {title}")
    _bet_table(st, legs, bet, start)
    msg = f"Chance one of these {bet['line_count']} wins: **{cov:.1%}** (about 1 day in {round(1 / cov)})."
    if result is not None:
        (st.success if result else st.error)(("✅ Won. " if result else "❌ Missed. ") + msg)
    else:
        st.markdown(msg)
    _money_box(st, bet.get("money"), bet["lines"])


def _pair_card(st, rec, official, scores=None, graded=None):
    legs = rec["fixtures"]
    st.markdown("**" + ("✅ OFFICIAL · frozen before kickoff" if official else
                        "🕒 LIVE PREVIEW · can still change") + "**")
    _legs(st, legs, scores)
    _bet_block(st, "Bet 1 · Five exact-score doubles (highest chances)", legs, rec["five"], 1,
               (graded or {}).get("five", {}).get("hit"))
    _bet_block(st, "Bet 2 · Ten exact-score doubles (Bet 1's five + the next five)", legs, rec["ten"], 1,
               (graded or {}).get("ten", {}).get("hit"))
    frontier = rec.get("coverage_frontier") or {}
    targets = [f"**{frontier[key]} lines** for {target}%" for key, target in (
        ("lines_for_50_pct", 50), ("lines_for_70_pct", 70)
    ) if frontier.get(key) is not None]
    if targets:
        st.markdown("Modeled coverage on this pair requires " + " and ".join(targets) + ".")
        st.caption("The counts come from this pair's pre-kickoff score probabilities and assume independent matches.")
    classification = ((graded or {}).get("five_attribution") or {}).get("classification")
    if classification in FIVE_ATTRIBUTION and classification != "hit":
        st.caption(f"Bet 1 result: {FIVE_ATTRIBUTION[classification]}.")
    _history(st, (rec.get("dossier") or {}).get("history_check"))
    _dossier(st, rec.get("dossier"))
    st.caption("Bet 2 contains Bet 1's five lines, so if one of the top five comes in, both bets win. "
               "All of the day's sets lock together at 12am Sydney, or 20 minutes before the first picked match if that is earlier."
               + ("" if official else f" Latest lock time: {_time(rec.get('freezes_at_utc'))}."))


def _custom_card(st, day, rec, bucket):
    """The owner's own locked set shown as the same two bets (top 5; top 10 = top 5 + next 5)."""
    from v47_pro_five import _final, _results
    import v48_daily_pair
    legs = rec["fixtures"]
    st.markdown("**✅ YOUR OWN LOCKED SET for this day** (frozen before kickoff)")
    finals = _results(ROOT)
    scores = []
    for leg in legs:
        goals = _final(leg, finals.get(("API-Football", leg["fixture_id"])), datetime.now(timezone.utc))
        scores.append(f"{goals[0]}-{goals[1]}" if goals else None)
    _legs(st, legs, scores)
    import v48_money
    locked = rec["five"]["lines"] + rec["ten_next"]["lines"]   # the 15 lines the owner locked, in order
    for title, bet, start in (("Bet 1 · Five exact-score doubles (highest chances)",
                               {"lines": locked[:5]}, 1),
                              ("Bet 2 · Ten exact-score doubles (Bet 1's five + the next five)",
                               {"lines": locked[:10]}, 1)):
        try:  # prices as they stood when the owner locked the set
            money = v48_money.exact_money(ROOT, legs, bet["lines"], rec.get("predicted_at_utc"))
        except Exception:
            money = None
        bet = dict(bet, line_count=len(bet["lines"]), money=money,
                   estimated_coverage=sum(x["joint_probability"] for x in bet["lines"]))
        _bet_block(st, title, legs, bet, start, v48_daily_pair.grade(bet["lines"], scores))
    if len(locked) > 10:
        st.caption(f"Your original lock for this day had {len(locked)} lines; lines 11–{len(locked)} are not "
                   "part of either bet in the new format.")
    try:
        dossier = _custom_dossier(day, bucket)
    except Exception:
        dossier = None
    if dossier:
        _history(st, dossier.get("history_check"))
        _dossier(st, dossier)


def _record(st, record, name, label):
    rec = record.get(name) or {}
    v, h = rec.get("verified_sets", 0), rec.get("hits", 0)
    money = rec.get("money") or {}
    cols = st.columns(3)
    cols[0].metric(f"{label}: days with both finals", v)
    cols[1].metric(f"{label}: wins", h, f"{h / v:.0%}" if v else None, delta_color="off")
    cols[2].metric(f"{label}: units won/lost", f"{money.get('profit', 0):+.0f}" if money.get("sets") else "–",
                   f"{money.get('staked', 0)} staked at best prices" if money.get("sets") else None,
                   delta_color="off")
    weekly = rec.get("weekly") or []
    if weekly:
        this = weekly[-1]
        (st.success if this["within_limit"] else st.warning)(
            f"{label} this week ({this['week']}): {this['wins']} wins, {this['losses']} losses "
            f"(your limit {record.get('max_weekly_losses', 2)}).")


def _five_target(st, review):
    st.markdown("#### Five exact-score doubles · 70 wins out of 100")
    cols = st.columns(3)
    size = review["cohort_size"]
    cols[0].metric("Daily sets issued", f"{review['issued']} / {size}")
    cols[1].metric("Both finals verified", f"{review['verified']} / {size}")
    cols[2].metric("Wins toward target", f"{review['hits']} / {review['target_hits']}")
    status = review["status"]
    if status == "met":
        st.success(f"Target met in this sample. {review['hits']} of {size} sets won.")
    elif status == "below_target":
        st.warning(f"Target missed. {review['hits']} of {size} sets won.")
    elif status == "waiting_for_verification":
        st.info("The cohort is full. The result will be scored once both finals are verified for every set.")
    else:
        st.info("The 100-set review is still collecting daily forecasts.")
    interval = review.get("wilson_95")
    if interval:
        st.caption(f"95% Wilson interval for the verified sample: {interval[0]:.1%}–{interval[1]:.1%}.")
    st.caption("The review uses the first 100 eligible automated daily sets frozen before kickoff. "
               "A win requires both regulation-time scores to match one of the five lines.")


def _policy_lines(st, rec):
    """How the official pair was chosen (from 11 Dec): big games, research and V49 approval."""
    policy = rec.get("policy") or {}
    if not policy:
        return
    names = {"big_games_researched": "🏆 Big games, researched",
             "fallback_all_leagues_v49": "No two big games qualified today, so all leagues were used (V49 rules)",
             "classic_v48": "Original rule used (no big-games pair available)"}
    approval = policy.get("v49_approval") or {}
    checks = approval.get("checks") or {}
    tick = ("✅ approved by V49" if approval.get("decision") == "research_pick_approved"
            else "⚠️ V49 replaced the researched pick with its own" if approval.get("decision") == "v49_pick_used"
            else "")
    research = policy.get("research") or {}
    st.caption(f"{names.get(policy.get('name'), policy.get('name'))} · {tick}"
               + (f" (V49 ranks this pair #{checks.get('pair_rank_for_v49')}, "
                  f"{checks.get('lines_in_v49_top_ten')} of 5 lines in its own top ten)" if checks else "")
               + (f" · research revision {research.get('revision')}" if research
                  else " · no team-news research file yet (pure market)"))
    legs = [leg for leg in rec.get("fixtures") or [] if leg.get("research")]
    if not legs:
        return
    with st.expander("Research: goals expected, win chances, home/away form, head-to-head"):
        for leg in legs:
            r = leg["research"]
            goals = r.get("expected_goals") or {}
            market, mine = goals.get("market") or [0, 0], goals.get("researched") or [0, 0]
            text = (f"**{leg['home_team']} v {leg['away_team']}** · {r.get('league_name') or leg.get('competition')}  \n"
                    f"Goals expected: home **{mine[0]:.2f}**, away **{mine[1]:.2f}** (bookmakers {market[0]:.2f} / "
                    f"{market[1]:.2f}) · home {r['home_win']:.0%}, draw {r['draw']:.0%}, away {r['away_win']:.0%}")
            prof = r.get("scoring_profile") or {}
            home, away = prof.get("home_team_at_home"), prof.get("away_team_away")
            if home:
                text += (f"  \n{leg['home_team']} at home (last {home['games']}): {home['record']}, scored "
                         f"{home['scored_per_game']:.1f} and conceded {home['conceded_per_game']:.1f} a game")
            if away:
                text += (f"  \n{leg['away_team']} away (last {away['games']}): {away['record']}, scored "
                         f"{away['scored_per_game']:.1f} and conceded {away['conceded_per_game']:.1f} a game")
            if prof.get("head_to_head"):
                text += "  \nHead-to-head: " + ", ".join(f"{g['home']} {g['score']} {g['away']}"
                                                         for g in prof["head_to_head"][:3])
            if r.get("notes"):
                text += "  \n" + " ".join(r["notes"])
            st.markdown(text)


def _pair_section(st, bucket):
    st.markdown("## ⭐ Today's pair · two exact-score bets (top 5 and top 10)")
    st.info("One pair a day. **From 11 December** (your request) the pair comes from **big games**: the "
            "Champions League, Europa League, Conference League and the top five European leagues. Each game's "
            "goals are checked against researched team news, home and away form, head-to-head and injuries, and "
            "V49 must approve the pick. **Bet 1** is the five most likely doubles; **Bet 2** is the same five "
            "plus the next five (ten doubles). Big games are harder to call exactly, so the chance per night is "
            "lower than before; the record below will show the real result.")
    try:
        scan, record = _live_pair(bucket)
    except Exception:
        status = _read(STATUS) or {}
        scan, record = status.get("pair_scan") or {"days": {}}, status.get("pair_record") or {"rows": []}
    graded = {r["day"]: r for r in record.get("rows", [])}
    days = dict(scan.get("days", {}))
    today = sydney_day(datetime.fromtimestamp(bucket * 300, timezone.utc))
    if today in graded:
        days.setdefault(today, {})
    shown = False
    for day, summary in sorted(days.items()):
        if summary.get("status") == "owner_custom_set":
            custom = _read(ROOT / OUT_NAME / "custom_sets" / f"{day}.json")
            if custom:
                shown = True
                st.markdown(f"**{datetime.fromisoformat(day).strftime('%A %d %B')} (Sydney)**")
                _custom_card(st, day, custom, bucket)
            continue
        rec = _read(ROOT / OUT_NAME / PAIR_DIR / f"{day}.json") if day in graded else None
        if not rec and not summary.get("preview"):
            continue
        shown = True
        st.markdown(f"**{datetime.fromisoformat(day).strftime('%A %d %B')} (Sydney)**")
        row = graded.get(day) or {}
        _policy_lines(st, rec or summary["preview"])
        _pair_card(st, rec or summary["preview"], bool(rec), row.get("actual_scores"), row)
    if not shown:
        st.caption("Waiting for three or more bookmakers on each of two senior league matches.")
    review = record.get("target_review")
    if not review:
        st.caption("The verified daily record is currently unavailable.")
        return
    _five_target(st, review)
    trial = record.get("bookmaker_challenger")
    if trial:
        with st.expander("Bookmaker agreement trial"):
            st.caption("The trial freezes an alternative set of five lines on the same pair and grades both versions "
                       "after both finals are verified. The trial gives less weight to scores with weak bookmaker support.")
            matched = trial["verified_sets"]
            if matched:
                st.write(f"Across {matched} verified sets, Bet 1 won {trial['baseline_hits']} and the trial "
                         f"won {trial['challenger_hits']}. The trial added {trial['gained_hits']} wins "
                         f"and lost {trial['lost_hits']} baseline wins.")
            else:
                st.write("No prospective comparisons have two verified finals yet.")
    st.markdown("#### Automated daily record")
    _record(st, record, "five", "Bet 1 (Five)")
    _record(st, record, "ten", "Bet 2 (Ten)")
    if record.get("rows"):
        mark = {True: "✅", False: "❌", None: "⏳"}
        st.dataframe([{"Day": r["day"],
                       "Matches": " / ".join(f["home_team"] + " v " + f["away_team"] for f in r["fixtures"]),
                       "Final": " & ".join(s or "pending" for s in r["actual_scores"]),
                       "Status": r["status"],
                       "Bet 1 (Five)": "↩️" if r["status"] == "void" else mark[r["five"]["hit"]],
                       "Five-line result": FIVE_ATTRIBUTION.get(
                           (r.get("five_attribution") or {}).get("classification"), ""),
                       "Bet 2 (Ten)": "↩️" if r["status"] == "void" else mark[r["ten"]["hit"]],
                       "Units": " / ".join(f"{r[n]['money']['profit']:+.1f}" for n in ("five", "ten")
                                           if r[n].get("money"))}
                      for r in reversed(record["rows"])], use_container_width=True, hide_index=True)


@lru_cache(maxsize=4)
def _live_v49(bucket):
    import v49_dc_challenger as t
    now = datetime.fromtimestamp(bucket * 300, timezone.utc)
    return t.freeze(now=now, publish=False), t.evaluate(now=now)


def _v49_section(st, bucket):
    """The new method on test, side by side with the official pair (never replaces it)."""
    st.markdown("## 🧪 New method on test · V49 challenger")
    st.info("Same two bets (top 5 and top 10), picked a new way: each match's score chances are smoothed "
            "with a fitted goal model, matches where a clear favourite's most likely score is 2-0 are "
            "skipped, only matches priced by at least four bookmakers are used, and the pair is chosen by "
            "its ten best lines. On the last 19 days it would have won Bet 1 on 5 days and Bet 2 on 8 days "
            "(the official pick: 2 and 3); over many random versions of each day's fixtures, Bet 1 won "
            "17.5% of the time against 11.5%. That was measured on days already used to build it, so it is "
            "**not proven**: it is locked before kickoff every day from 9 December and scored here against "
            "the official pick. Your official pick is still the one above.")
    try:
        scan, record = _live_v49(bucket)
    except Exception:
        status = _read(STATUS) or {}
        scan, record = status.get("v49_scan") or {"days": {}}, status.get("v49_record") or {"rows": []}
    graded = {r["day"]: r for r in record.get("rows", [])}
    for day, summary in sorted(scan.get("days", {}).items()):
        rec = _read(ROOT / OUT_NAME / "v49_sets" / f"{day}.json") if day in graded else None
        rec = rec or summary.get("preview")
        if not rec:
            continue
        row = graded.get(day) or {}
        st.markdown(f"**{datetime.fromisoformat(day).strftime('%A %d %B')} (Sydney)** · "
                    + ("✅ locked before kickoff" if day in graded else "🕒 preview, can still change"))
        _legs(st, rec["fixtures"], row.get("actual_scores"))
        for name, title in (("five", "Bet 1 · Five"), ("ten", "Bet 2 · Ten")):
            _bet_block(st, f"V49 {title}", rec["fixtures"], rec[name], 1, (row.get(name) or {}).get("hit"))
    head = record.get("head_to_head") or {}
    if any((head.get(n) or {}).get("days") for n in ("five", "ten")):
        st.markdown("#### Head to head on the same days (real results)")
        for n, label in (("five", "Bet 1 (Five)"), ("ten", "Bet 2 (Ten)")):
            h = head.get(n) or {}
            st.markdown(f"**{label}:** V49 won {h.get('v49_wins', 0)} of {h.get('days', 0)} days · "
                        f"official pick won {h.get('v48_wins', 0)}")
    else:
        st.caption("Head-to-head record starts when the first V49 pick (9 December) is settled.")


@lru_cache(maxsize=4)
def _live_seven(bucket):
    import v49_single_seven as s
    now = datetime.fromtimestamp(bucket * 300, timezone.utc)
    return s.freeze(now=now, publish=False), s.evaluate(now=now)


def _seven_section(st, bucket):
    """One match a day, its seven most likely exact scores (tracked test pick)."""
    st.markdown("## 🎯 One match, top 7 exact scores · test")
    st.info("Seven single bets on one match: the day's league game whose seven most likely scores have "
            "the highest chance (V49 rules). On the last 19 days it would have won 14; on many random "
            "versions of each day about 8 in 10. It still pays back less than it costs on average "
            "(about 0.89 per 1 staked), and a losing day comes about 1 day in 4. Tracked from 9 "
            "December; it never changes your official pick.")
    try:
        scan, record = _live_seven(bucket)
    except Exception:
        status = _read(STATUS) or {}
        scan, record = status.get("v49_seven_scan") or {"days": {}}, status.get("v49_seven_record") or {"rows": []}
    graded = {r["day"]: r for r in record.get("rows", [])}
    for day, summary in sorted(scan.get("days", {}).items()):
        rec = _read(ROOT / OUT_NAME / "v49_seven_sets" / f"{day}.json") if day in graded else None
        rec = rec or summary.get("preview")
        if not rec:
            continue
        row = graded.get(day) or {}
        st.markdown(f"**{datetime.fromisoformat(day).strftime('%A %d %B')} (Sydney)** · "
                    + ("✅ locked before kickoff" if day in graded else "🕒 preview, can still change"))
        _legs(st, [rec["fixture"]], [row.get("actual_score")])
        bet = rec["seven"]
        st.markdown("  \n".join(f"{i}. **{x['score']}** · {x['probability']:.1%}"
                                for i, x in enumerate(bet["lines"], 1)))
        msg = f"Chance one of these 7 comes in: **{bet['estimated_coverage']:.1%}**."
        hit = (row.get("seven") or {}).get("hit")
        if hit is not None:
            (st.success if hit else st.error)(("✅ Won. " if hit else "❌ Missed. ") + msg)
        else:
            st.markdown(msg)
    total = record.get("seven") or {}
    if total.get("verified_sets"):
        money = total.get("money") or {}
        st.markdown(f"**Record:** won {total['hits']} of {total['verified_sets']} days · "
                    f"staked {money.get('staked', 0)} units, returned {money.get('returned', 0)} "
                    f"({money.get('profit', 0):+} units)")
    else:
        st.caption("Record starts when the first pick (9 December) is settled.")


@lru_cache(maxsize=4)
def _live_v50(bucket):
    import v50_big_games as b
    now = datetime.fromtimestamp(bucket * 300, timezone.utc)
    return b.freeze(now=now, publish=False), b.evaluate(now=now)


def _v50_data(bucket):
    try:
        return _live_v50(bucket)
    except Exception:
        status = _read(STATUS) or {}
        return status.get("v50_scan") or {}, status.get("v50_record") or {}


def _v50_rec(folder, day, summary, graded):
    """Locked record if it exists, else the live preview (and whether it is locked)."""
    rec = _read(ROOT / OUT_NAME / folder / f"{day}.json") if day in graded else None
    return (rec, True) if rec else ((summary or {}).get("preview"), False)


def _day_title(st, day, locked):
    st.markdown(f"**{datetime.fromisoformat(day).strftime('%A %d %B')} (Sydney)** · "
                + ("✅ locked before kickoff" if locked else "🕒 preview, can still change"))


def _board_game(st, leg, graded=None):
    pred = leg["v50_prediction"]
    final = (graded or {}).get("actual_score")
    rank = (graded or {}).get("rank")
    tail = ""
    if final and final != "void":
        tail = f" · final **{final}** " + (f"✅ (our #{rank})" if rank else "❌ (not in our top 5)")
    st.markdown(f"⚽ **{leg['home_team']} v {leg['away_team']}** · {_time(leg['kickoff_utc'])}{tail}  \n"
                f"<small>{leg.get('league_name') or ''} · {len(leg.get('bookmakers') or [])} bookmakers · "
                f"home {pred['home_win']:.0%} · draw {pred['draw']:.0%} · away {pred['away_win']:.0%} · "
                f"about {pred['expected_goals']:.1f} goals expected</small>  \n"
                + " · ".join(f"**{x['score']}** {x['probability']:.1%}" for x in pred["top_scores"]),
                unsafe_allow_html=True)


def _named(legs):
    return [dict(leg, competition=leg.get("league_name") or leg.get("competition")) for leg in legs]


def _v50_section(st, bucket):
    """Champions League board, big-game Seven and big-game double (tracked, never official)."""
    st.markdown("## 🏆 Champions League & big games · V50 test")
    st.info("Every Champions League, Europa League and Conference League game of the day with its five most "
            "likely exact scores, plus one big game's top 7 scores and a big-game double (same V49 rules). "
            "Honest warning from the research: Champions League games are the hardest exact scores in our "
            "data. Bookmakers expect about 3.6 goals a game this season, so the chances spread out (the most "
            "likely score averages 10% against 12% in other leagues). On the last 20 days the big-game double "
            "would have won Bet 1 on 1 of 15 days and Bet 2 on 3; the big-game Seven 10 of 18 days. Locked at "
            "12am Sydney with the other picks from 10 December; it never changes your official pick.")
    scan, record = _v50_data(bucket)
    board = (record.get("board") or {})
    graded = {r["day"]: r for r in board.get("rows", [])}
    big = record.get("big") or {}
    big_graded = {r["day"]: r for r in big.get("rows", [])}
    days = sorted(set((scan.get("board") or {}).get("days", {})) | set((scan.get("big") or {}).get("days", {})))
    shown = False
    for day in days:
        rec, locked = _v50_rec("v50_board_sets", day, (scan.get("board") or {}).get("days", {}).get(day), graded)
        pair, pair_locked = _v50_rec("v50_big_sets", day, (scan.get("big") or {}).get("days", {}).get(day),
                                     big_graded)
        if not rec and not pair:
            continue
        shown = True
        _day_title(st, day, locked or pair_locked)
        row = graded.get(day) or {}
        games = {g["fixture_id"]: g for g in row.get("games", [])}
        if rec and rec.get("fixtures"):
            st.markdown("#### Champions League / Europa / Conference · top 5 scores")
            for leg in rec["fixtures"]:
                _board_game(st, leg, games.get(leg["fixture_id"]))
        seven = (rec or {}).get("big_seven")
        if seven:
            st.markdown("#### Big-game Seven · one match, its 7 most likely scores")
            g7 = row.get("seven") or {}
            _legs(st, _named([seven["fixture"]]),
                  [g7.get("actual_score") if g7.get("actual_score") != "void" else None])
            st.markdown("  \n".join(f"{i}. **{x['score']}** · {x['probability']:.1%}"
                                    for i, x in enumerate(seven["lines"], 1)))
            msg = f"Chance one of these 7 comes in: **{seven['estimated_coverage']:.1%}**."
            if g7.get("hit") is not None:
                (st.success if g7["hit"] else st.error)(("✅ Won. " if g7["hit"] else "❌ Missed. ") + msg)
            else:
                st.markdown(msg)
        if pair:
            prow = big_graded.get(day) or {}
            st.markdown("#### Big-game double")
            _legs(st, _named(pair["fixtures"]), prow.get("actual_scores"))
            for name, title in (("five", "Bet 1 · Five"), ("ten", "Bet 2 · Ten")):
                _bet_block(st, f"Big games {title}", pair["fixtures"], pair[name], 1,
                           (prow.get(name) or {}).get("hit"))
    if not shown:
        st.caption("No Champions League, Europa League, Conference League or top-five league games with enough "
                   "bookmaker prices in the next 30 hours.")
    total = board.get("summary") or {}
    if total.get("games_graded"):
        st.markdown(f"**Board record:** {total['games_graded']} games settled · our #1 score came in "
                    f"{total['top1_hits']} times (prices said about {total['top1_expected']:.1f}) · in our "
                    f"top 3: {total['top3_hits']} · in our top 5: {total['top5_hits']}")
    seven = total.get("seven") or {}
    if seven.get("verified_sets"):
        money = seven.get("money") or {}
        st.markdown(f"**Big-game Seven record:** won {seven['hits']} of {seven['verified_sets']} days · "
                    f"{money.get('profit', 0):+} units at the best prices")
    for name, label in (("five", "Bet 1 (Five)"), ("ten", "Bet 2 (Ten)")):
        h = (big.get("head_to_head") or {}).get(name) or {}
        if h.get("days"):
            st.markdown(f"**Big-game double {label}:** won {h['v50_wins']} of {h['days']} days · "
                        f"official pick won {h['v48_wins']}")


def _cl_pro_section(st, bucket):
    """Champions League Pro Five: CL games only, market probabilities nudged by researched team news."""
    st.markdown("## ⭐ Champions League Pro Five · researched test")
    st.info("Five (and ten) exact-score doubles from Champions League games only. Start: the bookmakers' score "
            "chances, smoothed (V49). Then each team's expected goals is nudged a little for researched team "
            "news: injuries, suspensions, form and how both sides have been scoring. The notes and sources are "
            "locked with the pick. Honest warning: bookmakers already price most team news, so the nudges are "
            "small and not proven. The best Champions League five-line double is usually about a 5-6% chance "
            "(about 1 night in 17). Locked at 12am Sydney; it never changes your official pick.")
    scan, record = _v50_data(bucket)
    pro = record.get("cl_pro") or {}
    graded = {r["day"]: r for r in pro.get("rows", [])}
    shown = False
    for day, summary in sorted(((scan.get("cl_pro") or {}).get("days") or {}).items()):
        rec, locked = _v50_rec("v50_cl_pro_sets", day, summary, graded)
        if not rec:
            continue
        shown = True
        row = graded.get(day) or {}
        _day_title(st, day, locked)
        st.caption("Research: " + ("✅ team news applied" if rec.get("research") else "none yet (pure market)"))
        approval = rec.get("v49_approval") or {}
        checks = approval.get("checks") or {}
        if approval.get("decision") == "research_pick_approved":
            st.success(f"✅ Verified and approved by V49: V49 ranks this pair #{checks.get('pair_rank_for_v49')}, "
                       f"{checks.get('lines_in_v49_top_ten')} of 5 lines are in V49's own top ten, and V49 rates "
                       f"the five at {checks.get('share_of_v49_best', 0):.0%} of its own best five.")
        elif approval.get("decision") == "v49_pick_used":
            st.warning("⚠️ The researched pick failed a V49 check, so V49's own Champions League pick is used.")
        _legs(st, _named(rec["fixtures"]), row.get("actual_scores"))
        for leg in rec["fixtures"]:
            pred = leg.get("cl_pro_prediction") or {}
            if pred.get("notes"):
                st.caption(f"**{leg['home_team']} v {leg['away_team']}** (goal nudges: home "
                           f"×{pred['home_attack']:.2f}, away ×{pred['away_attack']:.2f}): " + " ".join(pred["notes"]))
        for name, title in (("five", "Bet 1 · Five"), ("ten", "Bet 2 · Ten")):
            _bet_block(st, f"Champions League Pro {title}", rec["fixtures"], rec[name], 1,
                       (row.get(name) or {}).get("hit"))
        dossier = rec.get("dossier") or {}
        if any(leg.get("api_research_at_utc") for leg in dossier.get("legs") or []):
            with st.expander("API research (API-Football): injuries, head-to-head, form"):
                for leg in dossier["legs"]:
                    hurt = ", ".join(f"{i.get('player')} ({i.get('team')}, {i.get('reason') or i.get('type')})"
                                     for i in (leg.get("injuries") or [])[:12]) or "none listed"
                    h2h = leg.get("head_to_head") or []
                    st.markdown(f"**{leg['match']}**  \nInjuries / suspensions: {hurt}  \n"
                                f"Head-to-head games on record: {len(h2h)}"
                                + (" · last: " + ", ".join(f"{g.get('home')} {g.get('home_goals')}-"
                                                            f"{g.get('away_goals')} {g.get('away')}" for g in h2h[:3])
                                   if h2h else ""))
        games = rec.get("all_games") or []
        if games:
            with st.expander(f"Research notes · all {len(games)} Champions League games"):
                for g in games:
                    st.markdown(f"**{g['home_team']} v {g['away_team']}** · {_time(g['kickoff_utc'])} · "
                                + " · ".join(f"{x['score']} {x['probability']:.1%}" for x in g["top_scores"][:3])
                                + f"  \n<small>goal nudges: home ×{g['home_attack']:.2f}, away "
                                  f"×{g['away_attack']:.2f}. " + " ".join(g.get("notes") or []) + "</small>",
                                unsafe_allow_html=True)
    if not shown:
        st.caption("No two Champions League games with four or more bookmakers in the next 30 hours.")
    for name, label in (("five", "Bet 1 (Five)"), ("ten", "Bet 2 (Ten)")):
        h = (pro.get("head_to_head") or {}).get(name) or {}
        if h.get("days"):
            st.markdown(f"**{label}:** Champions League Pro won {h['v50_wins']} of {h['days']} nights · "
                        f"official pick won {h['v48_wins']}")


def _strong_section(st, bucket):
    """Strong-team double (tracked, never official)."""
    st.markdown("## 💪 Strong-team double · V50 test")
    st.info("Same two bets (top 5 and top 10 doubles) but both matches must have a strong favourite: one "
            "side wins at least 60% of the time. Honest warning from the research: strong teams win, but "
            "their exact score is not easier to guess. Their most likely score came in 10.2% of the time "
            "against 11.7% predicted, because they often win 3-0, 3-1 or 4-1 instead of 2-0. On the last 20 "
            "days this double would have won Bet 1 on 1 day and Bet 2 on 3 days (V49: 5 and 8). Locked at "
            "12am Sydney from 10 December; it never changes your official pick.")
    scan, record = _v50_data(bucket)
    strong = record.get("strong") or {}
    graded = {r["day"]: r for r in strong.get("rows", [])}
    shown = False
    for day, summary in sorted(((scan.get("strong") or {}).get("days") or {}).items()):
        rec, locked = _v50_rec("v50_strong_sets", day, summary, graded)
        if not rec:
            continue
        shown = True
        row = graded.get(day) or {}
        _day_title(st, day, locked)
        _legs(st, _named(rec["fixtures"]), row.get("actual_scores"))
        st.caption(" · ".join(f"{leg['home_team']} v {leg['away_team']}: favourite wins "
                              f"{leg['v50_prediction']['favourite_win']:.0%}" for leg in rec["fixtures"]))
        for name, title in (("five", "Bet 1 · Five"), ("ten", "Bet 2 · Ten")):
            _bet_block(st, f"Strong teams {title}", rec["fixtures"], rec[name], 1, (row.get(name) or {}).get("hit"))
    if not shown:
        st.caption("No two matches with a strong favourite and four or more bookmakers in the next 30 hours.")
    for name, label in (("five", "Bet 1 (Five)"), ("ten", "Bet 2 (Ten)")):
        h = (strong.get("head_to_head") or {}).get(name) or {}
        if h.get("days"):
            st.markdown(f"**{label}:** strong-team double won {h['v50_wins']} of {h['days']} days · "
                        f"official pick won {h['v48_wins']}")


def _truth_section(st):
    st.markdown("## Historical replay and pricing")
    rep = _read(RESEARCH) or {}
    shared = rep.get("shared_cutoff") or {}
    if "five_diagnostics" not in shared:
        shared = _read(REPLAY_SNAPSHOT) or shared
    st.markdown("#### Replay with one cutoff for both matches")
    if (shared.get("exact_five") or {}).get("days"):
        st.dataframe([{"Bet": label, "Days won": f"{result['hits']} of {result['days']}",
                       "Hit rate": _pct(result["hit_rate"])}
                      for label, result in (
                          ("Five exact-score doubles", shared["exact_five"]),
                          ("Ten exact-score doubles", shared["ten_with_five"]),
                      )], use_container_width=True, hide_index=True)
        st.caption(f"The replay examined {shared['fixtures']:,} fixtures across {shared['days']} Sydney "
                   "matchdays. Both matches use bookmaker prices captured by the same decision time.")
        diagnostics = shared.get("five_diagnostics") or {}
        with st.expander("Why five exact-score lines missed"):
            if counts := diagnostics.get("classifications"):
                st.table([{"What happened": description, "Verified days": counts.get(key, 0)}
                          for key, description in FIVE_ATTRIBUTION.items()])
            target = diagnostics.get("lines_for_70_pct")
            if target:
                st.write(f"The model needed a median of **{target['median']:g} lines** to cover 70% "
                         f"on the selected pairs, ranging from {target['min']} to {target['max']}.")
            bound = diagnostics.get("five_line_dependence_bound")
            if bound:
                st.caption(f"Using the saved probabilities for each match, even perfect alignment of "
                           f"the two matches could cover at most {bound['max']:.1%} with five lines on any "
                           "of these pairs.")
        replay_trial = shared.get("bookmaker_challenger") or {}
        if matched := replay_trial.get("verified_sets"):
            st.caption(f"On the same {matched} fully settled pairs, Bet 1 won {replay_trial['baseline_hits']} "
                       f"and the bookmaker agreement trial won {replay_trial['challenger_hits']}.")
    else:
        st.caption("There are no replay results available with both matches priced before one shared cutoff.")
    st.markdown("#### Earlier benchmark with separate fixture cutoffs")
    five = ((rep.get("exact_five") or {}).get("top_1_per_day")) or {}
    ten = ((rep.get("ten_with_five") or {}).get("top_1_per_day")) or {}
    res = rep.get("result_five") or {}
    rows = []
    if five:
        rows.append({"Bet each day": "Bet 1: top 5 exact-score doubles", "Days won": f"{five['hits']} of {five['sets']}",
                     "Hit rate": _pct(five["hit_rate"]),
                     "Back per 1 staked (best bookmaker)": f"{five['return_per_unit_best_book']:.2f}"})
    if ten:
        rows.append({"Bet each day": "Bet 2: top 10 exact-score doubles (includes Bet 1)",
                     "Days won": f"{ten['hits']} of {ten['sets']}", "Hit rate": _pct(ten["hit_rate"]),
                     "Back per 1 staked (best bookmaker)": f"{ten['return_per_unit_best_book']:.2f}"})
    if res.get("days"):
        rows.append({"Bet each day": "5 home/draw/away doubles", "Days won": f"{res['wins']} of {res['days']}",
                     "Hit rate": _pct(res["wins"] / res["days"]),
                     "Back per 1 staked (best bookmaker)":
                         f"{res['flat_stakes']['return_per_unit']['mean']:.2f} flat, "
                         f"{res['dutched_stakes']['return_per_unit']['mean']:.2f} dutched"})
    if rows:
        st.dataframe(rows, use_container_width=True, hide_index=True)
    if rep.get("fixtures_with_3plus_price_lists"):
        st.caption(f"Measured on {rep['fixtures_with_3plus_price_lists']:,} settled matches over {rep['days']} "
                   "days. Each fixture used prices available at its own 20-minute cutoff, which could "
                   "give the later match newer prices than the daily forecast could use.")


def _result_money(st, rec):
    import v48_money
    try:
        cutoff = rec.get("predicted_at_utc") or rec.get("observed_at_utc")
        money = v48_money.result_money(ROOT, rec["fixtures"], rec["five_doubles"], cutoff)
    except Exception:
        return
    likely = max(money["lines"], key=lambda r: r["joint_probability"])
    est = " (estimated from the usual bookmaker margin)" if money["estimated"] else ""
    st.warning(f"💰 **Money check{est}.** Staking 1 on each of the five (5 in total): the most likely line "
               f"pays back **{money['flat_most_likely_line_returns']:.2f}**, a loss of "
               f"{5 - money['flat_most_likely_line_returns']:.2f} even though the set 'wins'. Split the stakes "
               f"evenly by price (dutching: {', '.join(f'{x:.2f}' for x in money['dutched_stakes'])}) and "
               f"any win pays back **{money['dutched_win_returns']:.2f}** for 5 staked.")


def render(st):
    st.subheader("🎯 Your one pair a day · V48")
    bucket = int(datetime.now(timezone.utc).timestamp() // 300)
    try:
        _pair_section(st, bucket)
    except Exception:  # keep the rest of the page available
        st.error("Today's pair could not be shown right now; it is still locked and graded automatically.")
    st.markdown("---")
    try:
        _v49_section(st, bucket)
    except Exception:
        st.caption("The V49 test pick could not be shown right now; it is still locked and graded automatically.")
    st.markdown("---")
    try:
        _seven_section(st, bucket)
    except Exception:
        st.caption("The one-match pick could not be shown right now; it is still locked and graded automatically.")
    st.markdown("---")
    try:
        _cl_pro_section(st, bucket)
    except Exception:
        st.caption("The Champions League Pro pick could not be shown right now; it is still locked and graded "
                   "automatically.")
    st.markdown("---")
    try:
        _v50_section(st, bucket)
    except Exception:
        st.caption("The big-games picks could not be shown right now; they are still locked and graded automatically.")
    st.markdown("---")
    try:
        _strong_section(st, bucket)
    except Exception:
        st.caption("The strong-team pick could not be shown right now; it is still locked and graded automatically.")
    st.markdown("---")
    try:
        _truth_section(st)
    except Exception:
        pass
    st.markdown("---")
    st.markdown("### Other sets (recorded and graded for research; not the daily pick)")
    st.caption("These use other pairs or more than ten lines, so they are kept for the record only. "
               "Your daily pick is the one pair above.")
    tab_result, tab_70, tab_five = st.tabs(["Result Five Double", "Exact 70% (80+ lines)",
                                            "Exact five (separate pair)"])
    with tab_result:
        _result_section(st, bucket)
    with tab_70:
        _exact70_section(st, bucket)
    with tab_five:
        _exact_section(st)


def _exact_section(st):
    st.info("V47.2 uses the bookmakers' own correct-score prices (margin removed, median of all "
            "books, slightly sharpened), blended with the V8 model where it exists. It searches "
            "league games in the 14 modelled leagues and the most predictable low-scoring leagues "
            "worldwide (at least 3 bookmakers; cups, friendlies, youth/reserve and women's games "
            "are left out because their score prices proved overconfident), then picks the two matches whose scores "
            "are most predictable. Prices are refreshed after lineups and again shortly "
            "before the set locks, 20 minutes before the first kickoff.")
    st.caption("This research series uses its own pair selection. The 100-set review above scores "
               "the automated daily Bet 1.")
    bucket = int(datetime.now(timezone.utc).timestamp() // 300)
    try:
        scan, record = _live(bucket)
    except Exception:  # fall back to the scheduled snapshot
        status = _read(STATUS) or {}
        scan, record = status.get("scan") or {"days": {}}, status.get("record") or {"rows": []}
    frozen = {r["day"]: r for r in record.get("rows", [])}
    shown = False
    for day, summary in sorted(scan.get("days", {}).items()):
        st.markdown(f"### {datetime.fromisoformat(day).strftime('%A %d %B')} (Sydney)")
        shown = True
        if day in frozen:
            path = ROOT / OUT_NAME / "sets" / f"{day}.json"
            rec = _read(path)
            if rec:
                _set_card(st, rec, True)
                continue
        if summary.get("preview"):
            _set_card(st, summary["preview"], False)
        else:
            st.write({"waiting_for_bookmaker_prices": "Waiting for bookmaker correct-score prices on at least two matches.",
                      "no_valid_pair": "No two matches with prices and four different teams yet.",
                      "decision_expired_retry": "Retrying with the next available pair."}.get(
                summary.get("status"), str(summary.get("status", "")).replace("_", " ")))
    if not shown:
        st.write("No saved forecasts for the next 30 hours yet. The scheduled collector adds them automatically.")

    st.markdown("### Real record (frozen before kickoff, verified finals)")
    v, h, p = record.get("verified_sets", 0), record.get("hits", 0), record.get("pending_sets", 0)
    cols = st.columns(3)
    cols[0].metric("Settled sets", v)
    cols[1].metric("Wins", h, f"{h / v:.0%}" if v else None)
    cols[2].metric("Pending", p)
    if record.get("void_sets"):
        st.caption(f"{record['void_sets']} set(s) void because a match was postponed or cancelled; "
                   "they are not counted as wins or misses.")
    strong = record.get("strong_days") or {}
    if strong.get("verified_sets"):
        st.caption(f"Strong days only: {strong['hits']} wins from {strong['verified_sets']} settled sets "
                   f"({strong['hit_rate']:.0%}).")
    if record.get("rows"):
        st.dataframe([{"Day": r["day"],
                       "Matches": " / ".join(f["home_team"] + " v " + f["away_team"] for f in r["fixtures"]),
                       "Picks": ", ".join(x["score1"] + " & " + x["score2"] for x in r["five_doubles"]),
                       "Final": " & ".join(s or "pending" for s in r["actual_scores"]),
                       "Type": "💪 Strong" if r.get("strong_day") else ("⚠️ Weak" if r.get("strong_day") is False else ""),
                       "Result": "↩️ Void (postponed/cancelled)" if r.get("status") == "void"
                       else {True: "✅ Win", False: "❌ Miss", None: "⏳"}[r["hit"]]}
                      for r in reversed(record["rows"])], use_container_width=True, hide_index=True)

    _sportmonks(st)

    bt = _read(BACKTEST)
    if bt:
        st.markdown("### Why V47 (tested on past results)")
        hold = bt["cohorts"]["holdout_half"]
        allc = bt["cohorts"]["all"]
        st.dataframe([
            {"Model": "Old V8", "Score log loss (lower is better)": hold["single_match"]["v8"]["score_log_loss"],
             "Five-double win rate": f"{allc['five_doubles']['v8']['pair_hit_rate']:.1%}",
             "Hold-out win rate": f"{hold['five_doubles']['v8']['pair_hit_rate']:.1%}"},
            {"Model": "V47.2 Pro", "Score log loss (lower is better)": hold["single_match"]["v47"]["score_log_loss"],
             "Five-double win rate": f"{allc['five_doubles']['v47']['pair_hit_rate']:.1%}",
             "Hold-out win rate": f"{hold['five_doubles']['v47']['pair_hit_rate']:.1%}"},
        ], use_container_width=True, hide_index=True)
        wv = bt.get("worldwide_validation") or {}
        if wv.get("other_league_fixtures"):
            st.caption(f"Worldwide check: {wv['other_league_fixtures']} settled matches from other leagues so far; "
                       f"all-league five-double win rate {wv['all_leagues']['five_doubles']['pair_hit_rate']:.1%} "
                       f"vs modelled leagues {wv['modelled_leagues_only']['five_doubles']['pair_hit_rate']:.1%}.")
        else:
            st.caption("Worldwide leagues: final scores are being collected automatically; "
                       "their real win rate will appear here.")
        av = bt.get("archive_validation") or {}
        eb = av.get("exact_best_pair_per_day") or {}
        if eb.get("days"):
            st.caption(f"Previous games collected: {av['fixtures']} settled matches over {av['days']} days. "
                       f"The one best exact-score pair of each day won {eb['hits']} of {eb['days']} days "
                       f"({eb['hit_rate']:.0%}); the prices said {eb['mean_estimated']:.0%}.")
            tops = {t["top"]: t for t in av.get("top_pairs_per_day") or [] if t.get("pairs")}
            if 10 in tops:
                t = tops[10]
                st.caption(f"Real check on a bigger sample: each day's 10 highest-rated exact pairs won "
                           f"{t['hits']} of {t['pairs']} ({t['actual_hit_rate']:.1%}); the prices said "
                           f"{t['mean_estimated']:.1%}.")
        tc = av.get("temper_check") or {}
        if tc.get("from_day"):
            st.caption(f"New rule on trial since {tc['from_day']}: very concentrated games are no longer "
                       f"sharpened. Side-by-side on new games so far: {tc['days']} days, {tc['games']} games; "
                       f"top {tc['top_pairs_per_day']} pairs a day won {tc['hits_with_rule']} times with the rule, "
                       f"{tc['hits_without_rule']} without. It switches itself off if it does worse after "
                       f"10 days and 1,500 games.")
        mc = av.get("multi_market_check") or {}
        if mc.get("from_day"):
            change = mc.get("log_loss_change")
            st.caption(f"Other markets on trial since {mc['from_day']}: match-winner, over/under and "
                       f"both-teams-to-score prices are blended in at 25%. New games so far: {mc['games']} "
                       f"over {mc['days']} days" + (f"; accuracy change {change:+.4f} (negative is better)"
                                                     if change is not None else "") +
                       ". It switches itself off if accuracy gets worse after 10 days and 1,500 games.")
        st.caption(f"{bt['cohorts']['all']['single_match']['v47']['fixtures']} settled matches "
                   f"{bt['first_day']} to {bt['last_day']}; settings chosen on the first half, "
                   "hold-out is the second half. Win rates average every same-day pair, which share "
                   "matches, so they are estimates rather than independent results.")
