"""The V69 Testing Engine page: ``?view=v69``. It reads saved records only and cannot start, change or grade anything.

One card a day, never more. The replay numbers stand apart from the live record. A damaged record shows no scores.
"""
from datetime import datetime, timezone
from html import escape
from pathlib import Path

import v69_config as C
import v69_results as R
import v69_worker as W

SITE = "https://ziczacscorepredict-ai.streamlit.app/"
TOP = "Testing engine. V65 is the official pick."
NOTE = ("Most cards lose. At these odds the cards are expected to lose money over time. Check the odds again before you bet. "
        "A bookmaker may settle a postponed match differently. Gambling Help: 1800 858 858.")
REPLAYS = (("All leagues, three replay periods", "1,334 of 8,469 cards won (15.8%)"),
           ("1 January to 18 November 2026, all leagues", "53 of 320 (16.6%)"),
           ("Same period, leagues where the provider lists prices", "43 of 297 (14.5%)"),
           ("Real Bet365 odds at midnight, 19 November to 31 December 2026", "Card on 41 of 43 days, 7 won, stated 11.4%, needed 13.4% to break even"))
LABELS = {"locked": "Locked", "pending": "Waiting for results", "won": "Won", "lost": "Lost", "void": "Void", "no card": "No card", "preview": "Not locked, can change", "waiting": "Not made yet", "damaged": "Failed its check", "off": "Not started"}
CSS = """<style>
.v69{--s:var(--surface,#102821);--l:var(--line,rgba(172,195,185,.22));--m:var(--mut,#acc3b9);--g:var(--mint,#56e7ad);--r:var(--red,#ff938b);--y:var(--gold,#f8cd64);
  border-radius:16px;padding:18px;margin:4px 0 14px;max-width:820px;background:var(--s);color:var(--text,#f5f8f4);box-shadow:inset 0 0 0 1px var(--l);font-variant-numeric:tabular-nums;font-family:"DM Sans",system-ui,sans-serif}
.v69 small,.v69 th{color:var(--m)}.v69 small{font-size:13px;line-height:1.45}
.v69 .top{display:flex;justify-content:space-between;gap:12px;align-items:center;flex-wrap:wrap}.v69 .top b{font-size:17px}.v69 .top+small{display:block;margin:4px 0 12px}
.v69 .state{font-weight:700;font-size:13px;padding:5px 11px;border-radius:6px;background:var(--raise,#193a30)}
.v69 .state.won{background:var(--g);color:var(--base,#071713)}.v69 .state.lost{color:var(--r);box-shadow:inset 0 0 0 1px var(--r);background:none}.v69 .state.preview{color:var(--y);box-shadow:inset 0 0 0 1px var(--y);background:none}
.v69 .m{display:flex;justify-content:space-between;gap:12px;align-items:center;padding:12px 0;border-top:1px solid var(--l)}
.v69 .m b{display:block;font-size:16px;overflow-wrap:anywhere}.v69 .fin{font:400 26px/1 Anton,Impact,sans-serif;white-space:nowrap}
.v69 .wrap{overflow-x:auto}.v69 table{width:100%;border-collapse:collapse;margin:8px 0;border:0}
.v69 :is(th,td){border:0!important;border-top:1px solid var(--l)!important;padding:10px 8px!important;text-align:left;vertical-align:top;font-size:15px}.v69 tr:first-child th{border-top:0!important}.v69 th{font-size:13px;font-weight:500}
.v69 td.s{font:400 21px/1.15 Anton,Impact,sans-serif}.v69 td.s small{display:block;font:400 12.5px/1.3 "DM Sans",system-ui,sans-serif}.v69 :is(td,th).n{text-align:right}.v69 tr.hit td{background:rgba(86,231,173,.16)}
.v69 .tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:12px 0 6px}.v69 .tile{padding:12px 14px;border-radius:12px;background:var(--deep,#0a1e18)}
.v69 .tile b{display:block;font:400 27px/1.1 Anton,Impact,sans-serif;margin-bottom:4px}
.v69.banner{background:none;box-shadow:inset 0 0 0 1px var(--y);color:var(--y);font-weight:700;padding:13px 16px}.v69.note{background:rgba(248,205,100,.09);padding:14px 16px;font-size:15px;line-height:1.5}
.v69 p{margin:8px 0 0;line-height:1.5}
@media(max-width:480px){.v69{padding:15px 13px}.v69 :is(th,td){padding:9px 5px!important;font-size:14px}.v69 td.s{font-size:19px}}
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
    base = {"day": day, "state": "waiting", "card": None, "why": [], "grade": {}, "research_only": None}
    if settings is None or day < settings["first_day"]:
        return {**base, "state": "off", "why": ["V69 is not started"] if settings is None else [f"V69 starts with the matches of {day_name(settings['first_day'])}"]}
    kind, rec = W.saved(root, day)
    if kind == "damaged":
        return {**base, "state": "damaged", "why": ["The saved record failed its check, so its scores are withheld"]}
    if kind == "no card":
        return {**base, "state": "no card", "why": rec["why"], "research_only": rec.get("research_only"), "issued": rec["issued"]}
    if kind == "card":
        g = R.saved_grade(root, day, kind, rec)
        card = (g or {}).get("card") or {}
        state = card.get("state") or "pending"
        return {**base, "state": "locked" if state == "pending" and now < C.utc(rec["first_kickoff"]) else state, "card": rec, "grade": card, "issued": rec["issued"], "research_only": rec.get("research_only"),
                "why": ["The saved grade failed its check"] if g is None else [card["why"]] if card.get("why") else []}
    if off:
        return {**base, "why": ["V69 is switched off, so no card is made"]}
    if now >= C.ends(day):
        return {**base, "why": ["The night is over. The reason is written down with the next pass"]}
    if now < C.opens(day):
        return {**base, "why": [f"The first preview comes at {sydney(C.opens(day))}. The card locks at midnight"]}
    rec = W.notes(root, day)
    if not rec["looks"]:
        return {**base, "why": ["The first look is not saved yet"]}
    return {**base, "state": "preview", "card": rec["card"], "why": rec["why"], "made": rec["made"], "research_only": rec.get("research_only"), "night": now >= C.midnight(day)}


# ------------------------------------------------------------------ the page's parts

def html(st, body, kind=""):
    st.markdown(f'<div class="v69{" " + kind if kind else ""}">{body}</div>', unsafe_allow_html=True)


def table(head, rows, numbers=()):
    cells = lambda row, tag: "".join(f'<{tag}{" class=n" if i in numbers else ""}>{escape(str(x))}</{tag}>' for i, x in enumerate(row))          # noqa: E731
    return f'<div class="wrap"><table><tr>{cells(head, "th")}</tr>' + "".join(f"<tr>{cells(r, 'td')}</tr>" for r in rows) + "</table></div>"


def tiles(some):
    return '<div class="tiles">' + "".join(f'<div class="tile"><b>{escape(str(v))}</b><small>{escape(k)}</small></div>' for k, v in some) + "</div>"


def matches(fixtures, scores=(None, None)):
    return "".join(f'<div class="m"><span><small>Match {letter} · {escape(" · ".join(str(x) for x in (f["country"], f["league"]) if x))}</small><b>{escape(f["home_team"])} v {escape(f["away_team"])}</b><small>{sydney(f["kickoff_utc"])}</small></span><span class="fin">{escape(s or "")}</span></div>'
                   for letter, f, s in zip("AB", fixtures, scores))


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
        out.append(tiles((("Stated chance", pct(c["coverage"])), ("Win rate needed to break even", pct(c["needed_to_break_even"])), ("Expected return per $100", dollars(c["expected_back_per_100"])))))
        out.append(f'<small>Bookmaker: {escape(c["bookmaker"])}. Odds received {sydney(c["odds_received"][0])} and {sydney(c["odds_received"][1])}. '
                   'The win rate needed assumes more money on the lines with shorter odds. The expected return assumes the same stake on each line.</small>'
                   '<p><b>Check first that your own account shows both matches with these scores.</b> The odds come from the data provider, not from your account.</p>')
    for x in d["why"]:
        out.append(f"<p>{escape(x[:1].upper() + x[1:])}</p>")
    r = d["research_only"]
    if r and not r.get("same_as_the_card"):
        out.append(f'<p><small>Best pair of every league, {escape(W.RESEARCH)}: {escape(" and ".join(f["home_team"] + " v " + f["away_team"] for f in r["fixtures"]))}, {pct(r["coverage"])}</small></p>')
    return "".join(out)


def record(st, board):
    st.subheader("V69's live record")
    if not board:
        html(st, "<small>It begins with the first locked card. No replay is counted here.</small>")
        return
    p, days, low = board["paper"], board["days"], board["range_per_100_cards"]
    body = tiles((("Won, of settled cards", f'{board["won"]} of {board["settled"]}'), ("Wins per 100 settled cards", "–" if board["won_per_100_cards"] is None else f'{board["won_per_100_cards"]:.1f}'),
                  ("Wins per 100 scheduled days, every day without a card included", "–" if board["won_per_100_scheduled_days"] is None else f'{board["won_per_100_scheduled_days"]:.1f}'),
                  ("Returned per $100 staked, on paper", dollars(p["return_per_100"])), ("Longest losing run", p["longest_losing_run"])))
    body += f'<small>{days["pending"]} waiting, {days["void"]} void, {days["no card"]} without a card. Wins expected from the stated chances: {board["expected_wins"]:.1f}. ' + (f"The real rate per 100 cards lies between {low[0]:.0f} and {low[1]:.0f} (95% range). " if low else "") + "Only cards that were sealed before their first kickoff.</small>"
    if board["history"]:
        body += table(("Day", "State", "Scores", "Stated", "Back"), [(day_name(r["day"])[:-5], LABELS[r["state"]], " & ".join(r["scores"]) if r["scores"] else "–", pct(r["stated"]), dollars(r["returned"])) for r in board["history"][:60]], (3, 4))
    html(st, body)
    if board["damaged"]:
        st.warning("Left out because their saved record failed its check: " + ", ".join(board["damaged"]))


def comparison(st, board):
    st.subheader("Beside V65 and V68")
    rows, says = [], []
    for name in R.OTHERS:
        x = ((board or {}).get("against") or {}).get(name) or {"days": 0}
        rows.append((name, x["days"], *([x["V69"], x[name], x["only_V69"], x["only_" + name]] if x["days"] else ["–"]*4)))
        if x["days"]:
            says.append("V69 against {}: between {:+.0f} and {:+.0f} wins in 100 days (95% interval), exact paired test {}.".format(name, *(100*v for v in x["gain_95"]), "–" if x["p"] is None else f"{x['p']:.2f}"))
    html(st, table(("Engine", "Same days", "V69 won", "It won", "Only V69", "Only it"), rows, range(1, 6)) + "".join(f"<p>{escape(x)}</p>" for x in says)
         + f"<p><small>Only days on which both cards are settled. First review after {C.FIRST_REVIEW} settled V69 cards. V65 may be replaced only if the whole 95% interval of V69's gain lies above zero and the owner approves it. If V65 wins 10% and V69 wins 14%, it takes about 1,000 days with both cards to show that. V69 has no card on many days, so in practice it takes longer.</small></p>")


def empty_days(st, board):
    some = [r for r in (board or {}).get("history") or () if r["state"] == "no card"]
    st.subheader("Days without a card")
    html(st, table(("Day", "Reason"), [(day_name(r["day"]), "; ".join(r["why"])) for r in some[:30]]) if some else "<small>No such day so far. A day without a valid card is never filled in later.</small>")


def replays(st):
    st.subheader("Replays, not live results")
    html(st, table(("Test", "Result"), REPLAYS) + "<small>Finished matches, worked out again with what was known before them. They are never counted in the live record. In the Bet365 test of every league each $100 staked "
         "was expected to return about $72 to $88. Seven wins is too few to show a profit.</small>"
         "<p>All of these tests used every league. Cards from the chosen leagues win less often and pay more when they win. In a replay of them with real Bet365 odds, 19 November to 31 December 2026, 3 of 39 cards won (7.7%), stated 8.1%, needed 9.4% to break even. "
         "Without looking at odds, 41 of 579 won in 2025 and 2026 (7.1%), stated 10.2%. That was with the first 40 leagues. "
         "On 2 January 2027, before the second card, the owner added Algeria, Egypt, Morocco, South Africa and Tunisia. With them 76 of 613 won (12.4%), stated 12.4%, and with real Bet365 odds 5 of 41, stated 10.1%. "
         "The same day he set the 10% limit. Of those 613 cards, 494 had 10% or more and 69 of them won (14.0%). Of the 119 below it 7 won (5.9%). With real Bet365 odds the limit left 17 cards on 44 days, 2 won, stated 12.2%, needed 14.6%. "
         "<b>Expect about 12 to 14 winning cards in 100, and many days without a card. The cards are still expected to lose money: about $87 back per $100.</b></p>")


def render(st, root):
    root, now = Path(root), datetime.now(timezone.utc)
    st.markdown(CSS, unsafe_allow_html=True)
    st.link_button("← Match centre", SITE)
    st.title("V69 Testing Engine")
    html(st, TOP, "banner")
    settings = None
    try:
        settings = C.settings(root) if (C.folder(root)/"settings.json").exists() else None
    except (*C.BAD, OSError):
        st.error("V69's settings failed their check. It makes no card until they are repaired.")
    off = C.mode(root) == "off"
    if settings and off:
        st.info("V69 is switched off. Saved records stay readable.")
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
    record(st, board)
    comparison(st, board)
    empty_days(st, board)
    replays(st)
    books = " or ".join(settings["bookmakers"]) if settings else "the owner's bookmaker"
    leagues = f", in {len(settings['leagues'])} well-known leagues of " + ", ".join(sorted({x["country"] if x["country"] != "World" else "the big continental cups" for x in settings["leagues"]}, key=lambda c: (c[0].islower(), c))) if settings else ""
    html(st, "<b>How it works</b><p>V69 is the equal average of four football forecasts. Only results of finished matches count. Prices, injuries, line-ups and AI opinions have no weight. "
         f"The card is the likeliest pair of two matches for which {escape(books)} prices all five lines{escape(leagues)}. When the five lines have less than {100*C.LEAST_CHANCE:g}% together, there is no card that day. It locks at midnight Sydney, or at 11 pm when one of its matches starts before 1 am. A locked card never changes. A win needs both exact 90-minute scores on the same line.</p>")
    st.caption(f"{C.VERSION} · mode {C.mode(root)}")


__all__ = ["card_html", "one_day", "render"]
