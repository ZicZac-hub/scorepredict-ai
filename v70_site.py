"""The V70 Testing Engine page: ``?view=v70``. It reads saved records only and cannot start, change or grade anything.

One card a day, never more. The replay numbers stand apart from the live record. A damaged record shows no scores.
"""
from datetime import datetime, timezone
from html import escape
from pathlib import Path

import v70_compare as Q
import v70_config as C
import v70_results as R
import v70_risk as K
import v70_validation as V
import v70_worker as W

SITE = "https://ziczacscorepredict-ai.streamlit.app/"
TOP = "Testing engine. V65 is the official pick."
NOTE = ("Most cards lose. At these odds the cards are expected to lose money over time. Check the odds again before you bet. "
        "A bookmaker may settle a postponed match differently. Gambling Help: 1800 858 858.")
REPLAYS = (("V69's method", "359 of 3,794 (9.5%)", "–"), ("Bet365's main prices alone", "401 of 3,794 (10.6%)", "+1.1 (0.0 to +2.3)"), ("V70: with the correction of the common scores", "428 of 3,794 (11.3%)", "+1.8 (+0.7 to +3.0)"))
REPLAY_NOTE = ("<small>One card a day on the same 3,794 days, 2009 to September 2026, mostly European leagues, without looking at exact-score odds. Every fitted part used earlier years only. The brackets hold the 95% range. They are never counted in the live record.</small>"
               "<p>On 1,606 stored matches since 7 December 2026 V70's forecasts beat V69's by 0.029 in log loss (0.015 to 0.044). <b>Expect about 12 to 16 winning cards in 100, long losing runs and many days without a card. More hits is not profit: "
               "on 74 replayed pairs with real Bet365 odds about $77 was expected back per $100.</b></p>")
LABELS = {"locked": "Locked", "pending": "Waiting for results", "disputed": "Disputed: two sources disagree", "won": "Won", "lost": "Lost", "void": "Void", "no card": "No card", "preview": "Not locked, can change", "waiting": "Not made yet", "damaged": "Failed its check", "off": "Not started"}
CSS = """<style>
.v70{--s:var(--surface,#102821);--l:var(--line,rgba(172,195,185,.22));--m:var(--mut,#acc3b9);--g:var(--mint,#56e7ad);--r:var(--red,#ff938b);--y:var(--gold,#f8cd64);
  border-radius:16px;padding:18px;margin:4px 0 14px;max-width:820px;background:var(--s);color:var(--text,#f5f8f4);box-shadow:inset 0 0 0 1px var(--l);font-variant-numeric:tabular-nums;font-family:"DM Sans",system-ui,sans-serif}
.v70 small,.v70 th{color:var(--m)}.v70 small{font-size:13px;line-height:1.45}
.v70 .top{display:flex;justify-content:space-between;gap:12px;align-items:center;flex-wrap:wrap}.v70 .top b{font-size:17px}.v70 .top+small{display:block;margin:4px 0 12px}
.v70 .state{font-weight:700;font-size:13px;padding:5px 11px;border-radius:6px;background:var(--raise,#193a30)}
.v70 .state.won{background:var(--g);color:var(--base,#071713)}.v70 .state.lost{color:var(--r);box-shadow:inset 0 0 0 1px var(--r);background:none}.v70 .state.preview{color:var(--y);box-shadow:inset 0 0 0 1px var(--y);background:none}
.v70 .m{display:flex;justify-content:space-between;gap:12px;align-items:center;padding:12px 0;border-top:1px solid var(--l)}
.v70 .m b{display:block;font-size:16px;overflow-wrap:anywhere}.v70 .fin{font:400 26px/1 Anton,Impact,sans-serif;white-space:nowrap}
.v70 .wrap{overflow-x:auto}.v70 table{width:100%;border-collapse:collapse;margin:8px 0;border:0}
.v70 :is(th,td){border:0!important;border-top:1px solid var(--l)!important;padding:10px 8px!important;text-align:left;vertical-align:top;font-size:15px}.v70 tr:first-child th{border-top:0!important}.v70 th{font-size:13px;font-weight:500}
.v70 td.s{font:400 21px/1.15 Anton,Impact,sans-serif}.v70 td.s small{display:block;font:400 12.5px/1.3 "DM Sans",system-ui,sans-serif}.v70 :is(td,th).n{text-align:right}.v70 tr.hit td{background:rgba(86,231,173,.16)}
.v70 .tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:12px 0 6px}.v70 .tile{padding:12px 14px;border-radius:12px;background:var(--deep,#0a1e18)}
.v70 .tile b{display:block;font:400 27px/1.1 Anton,Impact,sans-serif;margin-bottom:4px}
.v70.banner{background:none;box-shadow:inset 0 0 0 1px var(--y);color:var(--y);font-weight:700;padding:13px 16px}.v70.note{background:rgba(248,205,100,.09);padding:14px 16px;font-size:15px;line-height:1.5}
.v70 p{margin:8px 0 0;line-height:1.5}
.v70 .risk{margin:12px 0 4px;padding:12px 14px;border-radius:12px;box-shadow:inset 0 0 0 1px var(--y)}.v70 .risk b{color:var(--y)}.v70 .risk ul{margin:6px 0 0;padding-left:18px}.v70 .risk li{margin:5px 0;line-height:1.45;font-size:15px;overflow-wrap:anywhere}
.v70 .state.disputed{color:var(--y);box-shadow:inset 0 0 0 1px var(--y);background:none}
@media(max-width:480px){.v70{padding:15px 13px}.v70 :is(th,td){padding:9px 5px!important;font-size:14px}.v70 td.s{font-size:19px}}
</style>"""


def sydney(value, short=False):
    at = C.utc(value).astimezone(C.SYDNEY)
    return at.strftime("%H:%M") if short else at.strftime("%a %d %b, %H:%M") + " Sydney"


def day_name(day):
    return datetime.fromisoformat(day).strftime("%a %d %b %Y")


def pct(x, digits=1):
    return "–" if x is None else f"{100*x:.{digits}f}%"


def dollars(x):
    return "–" if x is None else f"${x:,.0f}"


# ------------------------------------------------------------------ one day in plain values

def one_day(root, day, now, settings, off=False):
    """What the page may say about one day. Scores only from a genuine card, or from an open preview that is marked as one."""
    now = C.utc(now)
    base = {"day": day, "state": "waiting", "card": None, "why": [], "grade": {}, "now": now}
    if settings is None or day < settings["first_day"]:
        return {**base, "state": "off", "why": ["V70 is not started"] if settings is None else [f"V70 starts with the matches of {day_name(settings['first_day'])}"]}
    kind, rec = W.saved(root, day)
    if kind == "damaged":
        return {**base, "state": "damaged", "why": ["The saved record failed its check, so its scores are withheld"]}
    if kind == "no card":
        return {**base, "state": "no card", "why": rec["why"], "issued": rec["issued"]}
    if kind == "card":
        g = R.saved_grade(root, day, kind, rec)
        card = (g or {}).get("card") or {}
        state = card.get("state") or "pending"
        state = "disputed" if state == "pending" and any(m["state"] == "disputed" for m in card.get("matches", ())) else state
        return {**base, "state": "locked" if state == "pending" and now < C.utc(rec["first_kickoff"]) else state, "card": rec, "grade": card, "issued": rec["issued"],
                "why": ["The saved grade failed its check"] if g is None else [card["why"]] if card.get("why") else []}
    if off:
        return {**base, "why": ["V70 is switched off, so no card is made"]}
    if now >= C.ends(day):
        return {**base, "why": ["The night is over. The reason is written down with the next pass"]}
    if now < C.opens(day):
        return {**base, "why": [f"The first preview comes at {sydney(C.opens(day))}. The card locks at midnight"]}
    rec = W.notes(root, day)
    if not rec["looks"] or "card" not in rec:
        return {**base, "why": ["The first look is not saved yet"], "next": C.opens(day)}
    return {**base, "state": "preview", "card": rec["card"], "why": rec["why"], "made": rec["made"], "night": now >= C.midnight(day), "next": W.next_look(day, now, rec["looks"]), "code": rec.get("code"), "counts": rec.get("counts"), "refused": rec.get("refused")}


# ------------------------------------------------------------------ the page's parts

def html(st, body, kind=""):
    st.markdown(f'<div class="v70{" " + kind if kind else ""}">{body}</div>', unsafe_allow_html=True)


def table(head, rows, numbers=()):
    cells = lambda row, tag: "".join(f'<{tag}{" class=n" if i in numbers else ""}>{escape(str(x))}</{tag}>' for i, x in enumerate(row))          # noqa: E731
    return f'<div class="wrap"><table><tr>{cells(head, "th")}</tr>' + "".join(f"<tr>{cells(r, 'td')}</tr>" for r in rows) + "</table></div>"


def tiles(some):
    return '<div class="tiles">' + "".join(f'<div class="tile"><b>{escape(str(v))}</b><small>{escape(k)}</small></div>' for k, v in some) + "</div>"


def matches(fixtures, scores=(None, None)):
    return "".join(f'<div class="m"><span><small>Match {letter} · {escape(" · ".join(str(x) for x in (f["country"], f["league"]) if x))}</small><b>{escape(f["home_team"])} v {escape(f["away_team"])}</b><small>{sydney(f["kickoff_utc"])}</small></span><span class="fin">{escape(s or "")}</span></div>'
                   for letter, f, s in zip("AB", fixtures, scores))


def name(f):
    return f"{f['home_team']} v {f['away_team']}"


def where_from(c):
    """Which prices each forecast comes from, and the goals they expect."""
    out = []
    for f, x in zip(c["fixtures"], c["sources"]):
        if x["source"] == "prices":
            r, g = (x["main"]["prices"][k] for k in ("1x2", "over_under"))
            words = f"{x['main']['bookmaker']} {r['Home']:.2f} / {r['Draw']:.2f} / {r['Away']:.2f}, over 2.5 {g['Over 2.5']:.2f}, under 2.5 {g['Under 2.5']:.2f}. That expects {x['rates'][0]:.1f} and {x['rates'][1]:.1f} goals"
        else:
            words = "no match-result and over/under prices, so this one is V69's football forecast"
        out.append(f"<small><b>{escape(name(f))}</b>: {escape(words)}</small>")
    return "<p>" + "<br>".join(out) + "</p>"


def fixed(c):
    """The goal counts that all five lines share."""
    some = [f"{c['fixtures'][x['match']][x['side'] + '_team']} {x['goals']}" for x in c["fixed_goals"]]
    return f"<p><small>The same in all five lines: {escape(', '.join(some))}. Any other number there loses the card.</small></p>" if some else ""


def ago(hours):
    return f"{60*hours:.0f} minutes" if hours < 1 else f"{hours:.1f} hours"


def evidence(c, now=None):
    """Since when each price stands, and what is not known. Cards from before ``v70_validation`` have no such proof and show none."""
    if "validation" not in c:
        return ""
    at, out = C.utc(c["cutoff"]) if c.get("cutoff") else None, []
    for f, e, n in zip(c["fixtures"], c["validation"]["evidence"], c.get("team_news") or (None, None)):
        times = [C.utc(x["updated"]) for x in e["exact"].values()] + ([C.utc(e["main"]["updated"])] if e["main"] else [])
        words = f"Bet365 set the oldest of these prices at {sydney(min(times), True)}, received {sydney(e['exact_answer']['received'], True)}"
        words += f", {ago((at - min(times)).total_seconds()/3600)} old at the look" if at else ""
        if n:
            words += f". Line-ups: {n['line_ups']}. Absences: {n['absences']}" + (f" ({len(n['listed']['home'])} and {len(n['listed']['away'])} players listed)" if n["absences"] == "reported" else "")
        out.append(f"<small><b>{escape(name(f))}</b>: {escape(words)}</small>")
    return "<p>" + "<br>".join(out) + "<br><small>Line-ups, absences and expected goals are not in V70's scores. What is not listed is not known. It does not mean that everybody is fit.</small></p>"


def risk(c):
    """What could break the card: first the warnings, then the numbers behind them. It changes no pick."""
    r = c.get("risk")
    if not r:
        return ""
    some = lambda s: "–" if s is None else f"{s['all']:,}"                                     # noqa: E731
    own = lambda s: "–" if s is None else f"{s['same_league']:,}" if s["league_in_index"] else "no data"         # noqa: E731
    rows = [(name(f), pct(x["market_draw"]), pct(x["draw"]), pct(x["0-0"]), pct(x["1-1"]), some(x["similar"]), own(x["similar"])) for f, x in zip(c["fixtures"], r["legs"])]
    six = r["sixth"]
    words = f"The sixth line, {' / '.join(six['line'])}, has {pct(six['chance'], 2)} and missed the card by {100*six['gap']:.2f} points."
    if r["second_pair"] is not None:
        words += f" The second pair, {' and '.join(c['next_pairs'][0]['matches'])}, has {pct(r['second_pair'], 2)} together, {100*r['lead']:.2f} points less."
    dates = [x["similar"] for x in r["legs"] if x["similar"] and x["similar"]["first"]]
    span = f" The similar matches were played between {min(d['first'] for d in dates)} and {max(d['last'] for d in dates)}." if dates else ""
    return ('<div class="risk"><b>What could break this card</b><ul>' + "".join(f"<li>{escape(x)}</li>" for x in K.warnings(c, r)) + "</ul></div>"
            + table(("Match", "Draw, prices", "Draw, V70", "0-0", "1-1", "Similar", "Same league"), rows, range(1, 7)) + f"<p><small>{escape(words + span)} Similar: past matches with both teams' expected goals within 0.10. These numbers change no pick.</small></p>")


def why_missed(c, m):
    """A lost card in words. It changes no pick."""
    far = m["nearest"]
    if m["kind"] == "not together":
        words = "Both real scores were on the card, but on different lines"
    else:
        words = ". ".join(f"{name(f)} ended {x['score']}, which was on no line. V70 had it {nth(x['rank'])} with {pct(x['chance'])}" for f, x in zip(c["fixtures"], m["legs"]) if not x["on_a_line"])
    return f"<p><b>Why it missed.</b> {escape(words)}. The nearest line was line {far['line']}, {far['goals']} goal{'' if far['goals'] == 1 else 's'} away.</p>"


def nth(n):
    return f"{n}{'th' if 10 < n % 100 < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def card_html(d):
    """One day's card. ``d``: from ``one_day``."""
    state, c, g = d["state"], d["card"], d["grade"]
    out = [f'<div class="top"><b>{day_name(d["day"])}</b><span class="state {state.split()[0]}">{LABELS[state]}</span></div>']
    if d.get("issued"):
        out.append(f'<small>{"Locked" if c else "Written"} {sydney(d["issued"])}</small>')
    elif d.get("made"):
        out.append(f'<small>{"Tried again every ten minutes until 4 am. " if d.get("night") else "Preview. The card locks at midnight, or at 11 pm when one of its matches starts before 1 am. "}Made {sydney(d["made"])}. It is not a card until it is locked</small>')
    if c:
        out.append(matches(c["fixtures"], g.get("scores") or (None, None)))
        out.append('<div class="wrap"><table><tr><th>Line</th><th>Match A</th><th>Match B</th><th class="n">Chance</th><th class="n">Odds</th></tr>')
        for n, (line, chance, odds, legs) in enumerate(zip(c["lines"], c["chances"], c["odds"], c["odds_of_each_score"]), 1):
            out.append(f'<tr{" class=hit" if g.get("line") == n else ""}><td>{n}</td>' + "".join(f'<td class="s">{escape(s)}<small>{o:.2f}</small></td>' for s, o in zip(line, legs)) + f'<td class="n">{pct(chance, 2)}</td><td class="n">{odds:.2f}</td></tr>')
        out.append("</table></div>")
        out.append(tiles((("All five lines together, V70's estimate", pct(c["coverage"], 2)),)))
        out.append(risk(c))
        out.append(where_from(c) + fixed(c) + evidence({**c, "cutoff": c.get("cutoff") or d.get("made")}))
        out.append(tiles((("Stated chance", pct(c["coverage"])), ("Win rate needed to break even", pct(c["needed_to_break_even"])), ("Expected return per $100", dollars(c["expected_back_per_100"])))))
        out.append(f'<small>Bookmaker: {escape(c["bookmaker"])}. Odds received {sydney(c["odds_received"][0])} and {sydney(c["odds_received"][1])}. '
                   'The win rate needed assumes more money on the lines with shorter odds. The expected return assumes the same stake on each line.</small>'
                   '<p><b>Check first that your own account shows both matches with these scores.</b> The odds come from the data provider, not from your account.</p>')
    if g.get("missed"):
        out.append(why_missed(c, g["missed"]))
    for x in d["why"]:
        out.append(f"<p>{escape(x[:1].upper() + x[1:])}</p>")
    if d.get("counts"):
        k = d["counts"]
        out.append(f"<p><small>{k.get('usable_in_my_leagues', 0)} usable matches in the chosen leagues, {k.get('with_my_bookmakers', 0)} of them with exact scores at the bookmaker. {k.get('refused', 0)} matches of all leagues were left out because their prices failed a check.</small></p>")
    if d.get("refused"):
        out.append("<details><summary><small>Left out in the chosen leagues</small></summary>" + table(("Match", "Why"), [(x["match"], x["why"]) for x in d["refused"][:40]]) + "</details>")
    if d.get("next"):
        out.append(f"<p><b>Next look:</b> {sydney(d['next'])}{until(d['next'], d.get('now'))}.</p>")
    mark = (c or {}).get("code") or d.get("code")
    if mark:
        out.append(f"<p><small>Rules: {escape(((c or {}).get('validation') or {}).get('version') or 'before v70-validation-2')} · code {escape(str(mark))}" + (f" · revision {escape(str(c['revision'])[:10])}" if (c or {}).get("revision") else "") + "</small></p>")
    return "".join(out)


def until(moment, now):
    """How long it is until then, in words."""
    left = (C.utc(moment) - C.utc(now)).total_seconds()/60 if now else 0
    return "" if left < 1 else f", in {left:.0f} minutes" if left < 60 else f", in {int(left//60)} h {int(left % 60)} min"


def record(st, board):
    st.subheader("V70's live record")
    if not board:
        html(st, "<small>It begins with the first locked card. No replay is counted here.</small>")
        return
    p, days, low = board["paper"], board["days"], board["range_per_100_cards"]
    body = tiles((("Won, of settled cards", f'{board["won"]} of {board["settled"]}'), ("Wins per 100 settled cards", "–" if board["won_per_100_cards"] is None else f'{board["won_per_100_cards"]:.1f}'),
                  ("Wins per 100 scheduled days, every day without a card included", "–" if board["won_per_100_scheduled_days"] is None else f'{board["won_per_100_scheduled_days"]:.1f}'),
                  ("Returned per $100 staked, on paper", dollars(p["return_per_100"])), ("Longest losing run", p["longest_losing_run"])))
    body += f'<small>{days["pending"]} waiting, {days.get("disputed", 0)} of them disputed, {days["void"]} void, {days["no card"]} without a card. Wins expected from the stated chances: {board["expected_wins"]:.1f}. ' + (f"The real rate per 100 cards lies between {low[0]:.0f} and {low[1]:.0f} (95% range). " if low else "") + "Only cards that were sealed before their first kickoff.</small>"
    if board.get("calibration"):
        body += table(("Stated chance", "Cards", "Won", "Expected"), [(f"{100*x['from']:g}% to {100*x['to']:g}%" if x["from"] and x["to"] <= 1 else f"from {100*x['from']:g}%" if x["from"] else f"under {100*x['to']:g}%", x["cards"], x["won"], f"{x['expected']:.1f}") for x in board["calibration"]], (1, 2, 3))
    if board["history"]:
        body += table(("Day", "State", "Scores", "Stated", "Back"), [(day_name(r["day"])[:-5], LABELS["disputed" if r.get("disputed") else r["state"]], " & ".join(r["scores"]) if r["scores"] else "–", pct(r["stated"]), dollars(r["returned"])) for r in board["history"][:60]], (3, 4))
    html(st, body)
    if board["damaged"]:
        st.warning("Left out because their saved record failed its check: " + ", ".join(board["damaged"]))


def forecasts(st, board):
    """The first question: are V70's forecasts of single matches better than V69's?"""
    st.subheader("The first test: single matches, V70 against V69")
    f = (board or {}).get("forecasts") or {"matches": 0, "days_gone": 0, "gain": None, "gain_95": None, "waiting": 0, "open": False}
    body = tiles((("Days in testing", f"{f['days_gone']} of {C.REVIEW_DAYS}"), ("Matches with a score", f"{f['matches']:,} of {C.REVIEW_MATCHES:,}"), ("V70's gain per match, log loss", "–" if f["gain"] is None else f"{f['gain']:+.3f}")))
    says = "No match has a score yet." if not f["matches"] else "Above zero V70 is better." + (f" The real gain lies between {f['gain_95'][0]:+.3f} and {f['gain_95'][1]:+.3f} (95% range)." if f["gain_95"] else "")
    if f["open"]:
        says += " The review can be made now: " + ("V70's forecasts are better than V69's." if f["better_than_V69"] else "it is not shown that V70's forecasts are better than V69's.")
    html(st, body + f"<p>{escape(says)}</p><p><small>Every night V70 seals its forecast of each match that has Bet365's match-result and over/under prices, in every league, beside V69's forecast of the same match. Log loss looks at the chance that each gave the real score. "
         f"The review comes after {C.REVIEW_DAYS} days and {C.REVIEW_MATCHES:,} matches, because a difference in winning cards would take years to prove. {f['waiting']} matches are waiting for a score.</small></p>")


def comparison(st, board):
    st.subheader("Cards beside V69, V65 and V68")
    rows, says = [], []
    for other in R.OTHERS:
        x = ((board or {}).get("against") or {}).get(other) or {"days": 0}
        rows.append((other, x["days"], *([x["V70"], x[other], x["only_V70"], x["only_" + other]] if x["days"] else ["–"]*4)))
        if x["days"]:
            says.append("V70 against {}: between {:+.0f} and {:+.0f} wins in 100 days (95% interval), exact paired test {}.".format(other, *(100*v for v in x["gain_95"]), "–" if x["p"] is None else f"{x['p']:.2f}"))
    html(st, table(("Engine", "Same days", "V70 won", "It won", "Only V70", "Only it"), rows, range(1, 6)) + "".join(f"<p>{escape(x)}</p>" for x in says)
         + "<p><small>Only days on which both cards are settled. V65 stays official until the owner decides otherwise.</small></p>")


def tried(st, board):
    """The logged experiments. Their cards are never shown as picks."""
    st.subheader("Other ways to choose, logged only")
    some = (board or {}).get("comparisons") or {}
    zero = {"days": 0, "cards": 0, "settled": 0, "won": 0, "both_settled": 0, "only_V70_won": 0, "only_it_won": 0}
    rows = [(n[:1].upper() + n[1:], *((some.get(n) or zero)[k] for k in ("days", "cards", "settled", "won", "both_settled", "only_V70_won", "only_it_won"))) for n in Q.METHODS]
    html(st, table(("Method", "Nights", "Cards", "Settled", "Won", "Both settled", "Only V70 won", "Only it won"), rows, range(1, 8))
         + "<p><small>Each one chooses from the same matches and prices at the same moment as V70, and is written down before the kickoffs. They are experiments, not picks. No method replaces V70 by itself, and a few days prove nothing.</small></p>")


def empty_days(st, board):
    some = [r for r in (board or {}).get("history") or () if r["state"] == "no card"]
    st.subheader("Days without a card")
    html(st, table(("Day", "Reason"), [(day_name(r["day"]), "; ".join(r["why"])) for r in some[:30]]) if some else "<small>No such day so far. A day without a valid card is never filled in later.</small>")


def replays(st):
    st.subheader("Replays, not live results")
    html(st, table(("Method", "Cards won", "Gain per 100 cards"), REPLAYS, (1, 2)) + REPLAY_NOTE)


def render(st, root):
    root, now = Path(root), datetime.now(timezone.utc)
    st.markdown(CSS, unsafe_allow_html=True)
    st.link_button("← Match centre", SITE)
    st.title("V70 Testing Engine")
    html(st, TOP, "banner")
    settings = None
    try:
        settings = C.settings(root) if (C.folder(root)/"settings.json").exists() else None
    except (*C.BAD, OSError):
        st.error("V70's settings failed their check. It makes no card until they are repaired.")
    off = C.mode(root) == "off"
    if settings and off:
        st.info("V70 is switched off. Saved records stay readable.")
    today = C.sydney_day(now)
    tomorrow = C.later(today, 1)
    st.subheader("Today's card")
    html(st, card_html(one_day(root, today, now, settings, off)))
    html(st, escape(NOTE), "note")
    ahead = one_day(root, tomorrow, now, settings, off)
    st.subheader("Tomorrow's card" if ahead["state"] == "locked" else "Tomorrow's preview, not locked")
    html(st, card_html(ahead))
    board = C.read(C.folder(root)/"scoreboard.json")
    board = board if C.intact(board) and board.get("version") == C.VERSION else None
    forecasts(st, board)
    record(st, board)
    comparison(st, board)
    tried(st, board)
    empty_days(st, board)
    replays(st)
    books = " or ".join(settings["bookmakers"]) if settings else "the owner's bookmaker"
    leagues = f", in {len(settings['leagues'])} leagues of " + ", ".join(sorted({x["country"] if x["country"] != "World" else "the big continental cups" for x in settings["leagues"]}, key=lambda c: (c[0].islower(), c))) if settings else ""
    html(st, "<b>How it works</b><p>Bet365's match-result and over/under 2.5 prices say how many goals each team is expected to score. V70 turns that into a chance for every exact score, and a fixed correction from past matches adjusts the common scores. "
         "A match without those prices gets V69's football forecast. "
         f"The card is the likeliest pair of two matches for which {escape(books)} prices all five lines{escape(leagues)}. When the five lines have less than {100*C.LEAST_CHANCE:g}% together, there is no card that day. It locks at midnight Sydney, or at 11 pm when one of its matches starts before 1 am. A locked card never changes. "
         "Every price must have been set by the bookmaker in the 12 hours before the look, and again at the lock. When a price behind the card moves between the two, the card is dropped and the whole day is looked at again. A win needs both exact 90-minute scores on the same line.</p>")
    st.caption(f"{C.VERSION} · {V.VERSION} · mode {C.mode(root)}")


__all__ = ["card_html", "one_day", "render"]
