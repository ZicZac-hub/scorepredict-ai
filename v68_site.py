"""The V68 page: ``?view=v68``. It reads saved records only and cannot start, change or grade anything.

``payload`` turns the records of ``data/v68`` into plain values for the page in ``v68_web``. What no record says is sent as
missing, and the page says so. V65's official pick stands beside V68's test and is marked as the official one everywhere.
"""
from datetime import datetime, timezone
import math
from pathlib import Path
import threading
import time

import v68_agents as agents
import v68_ai as ai
import v68_check as check
import v68_collect as collector
import v68_config as C
import v68_consensus as N
import v68_dossier as D
import v68_math as M
import v68_notify as notify
import v68_pairs as L
import v68_results as R
import v68_select as S
import v68_unofficial as U

WEB = Path(__file__).resolve().parent/"v68_web"
SITE = "https://ziczacscorepredict-ai.streamlit.app/"
KEEP = 20.                                   # seconds one day's payload is used again
STATES = {"researching": "Researching", "provisional": "Provisional", "ready": "Ready to lock", "locked": "Locked", "pending": "Pending settlement", "won": "Won", "lost": "Lost", "postponed": "Postponed", "cancelled": "Cancelled", "abandoned": "Abandoned", "void": "Void",
          "disputed": "Result in dispute", "invalid": "Failed its check", "skipped": "No qualified pick", "off": "Not started", "waiting": "Waiting", "none": "No five was made"}
SHORT = {"V65": "Hybrid", "V66": "Football results only", "V67": "Bookmakers with football"}
ALL = ("V63", "V64", "V65", "V66", "V66 + Bookmakers", "V67", "V68")
PAGE_CSS = """<style>
[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stStatusWidget"],
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="stExpandSidebarButton"],#MainMenu,footer{display:none!important}
html,body,.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:#0a1f15!important;overflow:hidden!important}
[data-testid="stMainBlockContainer"],.block-container{padding:0!important;max-width:none!important}
[data-stale="true"]{opacity:1!important}
iframe[data-testid="stCustomComponentV1"],iframe[title*="ziczac_v68"]{position:fixed!important;top:0;left:0;width:100vw!important;height:100vh!important;height:100dvh!important;border:0!important;z-index:100000;display:block!important}
</style>"""
_COMPONENT, _CACHE, _LOCK = None, {}, threading.Lock()


def pick(x, *keys):
    return None if x is None else {k: x.get(k) for k in keys}


# ------------------------------------------------------------------ one day

def day_state(root, day, now):
    """(state, the sealed decision or the provisional forecast, grade, outlook). A damaged record shows no scores."""
    out = C.read(C.path_of(root, "outlook", day)) or {}
    if day < C.FIRST_DAY:
        return "off", None, {}, {}
    try:
        rec = S.decision(root, day)
        fine = rec is None or S.valid(rec) and rec["track"] == C.MAIN
    except ValueError:
        rec, fine = None, False
    if not fine:
        return "invalid", None, {}, out
    if rec:
        g = R.saved_grade(root, rec)
        if g.get("state") == "invalid":
            return "invalid", None, {}, out
        state = g.get("state") or "pending"
        return ("locked" if state == "pending" and now < C.utc(rec["first_kickoff"]) else state), rec, g, out
    if C.path_of(root, "skips", day).exists():
        skip = C.read(C.path_of(root, "skips", day)) or {}
        return "skipped", None, {}, skip.get("last_look") or out
    attempt = C.read(S.waiting(root, day)) or {}
    if attempt.get("route") in ("midnight", "late"):
        return "researching", None, {}, attempt
    if out.get("forecast"):
        expires = S.preview_expires(out["forecast"])
        if not expires or now >= expires:
            return "researching", None, {}, {**out, "why": "The preview prices expired or could not be verified. Waiting for a fresh comparison."}
        lock = S.opens(root, day, now)[0]
        ready = C.timedelta(0) <= lock - now < C.timedelta(hours=1) and expires >= lock + C.PRICE_LEAD
        return ("ready" if ready else "provisional"), {**out["forecast"], "cutoff": out["at"]}, {}, out
    return "researching", None, {}, out


def days(root, now, chosen):
    """The strip of days: everything from V68's first day, at most 21 back and six ahead."""
    today = C.sydney_day(now)
    some = [d for d in (C.later(today, n) for n in range(-21, 7)) if d >= C.FIRST_DAY]
    if chosen and chosen not in some and C.FIRST_DAY <= chosen <= C.later(today, 6):
        some = [chosen, *some]
    out = []
    for d in some:
        path = C.path_of(root, "decisions", d)
        if path.exists() or S.waiting(root, d).exists() or (C.read(C.path_of(root, "outlook", d)) or {}).get("forecast"):
            state, _, _, _ = day_state(root, d, now)
            out.append({"day": d, "state": state, "today": d == today})
            continue
        out.append({"day": d, "state": "skipped" if C.path_of(root, "skips", d).exists() else "researching", "today": d == today})
    return out


def engine(name, v):
    """One column of the consensus panel."""
    there = v["state"] == N.ANSWERED
    return {"name": name, "about": SHORT[name], "state": "answered" if there else "unavailable", "why": v.get("why"), "own_matches": v.get("own_matches"), "own_best": v.get("own_best_coverage"), "coverage": v.get("coverage"), "percentile": v.get("percentile"), "results": v.get("results"), "goals": v.get("expected_goals"),
            "lines": v.get("lines"), "answered": v.get("answered_matches"), "cutoff": v.get("cutoff"), "seal": (v.get("sealed") or "")[:12]}


def double(root, day, rec, g, board):
    """The five lines with every engine's vote, the pair and what agreement means so far."""
    c, five = rec["consensus"], rec["line_rule"]["five_likeliest"]
    votes = {k: [tuple(x) for x in v.get("lines") or ()] for k, v in rec["engines"].items()}
    scores = g.get("scores") or [None, None]
    level = c["classification"]["level"]
    lines = [{"n": d["line"], "a": d["scores"][0], "b": d["scores"][1], "chance_a": d["chance_a"], "chance_b": d["chance_b"], "chance": d["chance"], "votes": {k: tuple(d["scores"]) in votes[k] if rec["engines"][k].get("lines") else None for k in C.ENGINES},
              "agree": sum(tuple(d["scores"]) in x for x in votes.values()), "hit": g.get("line") == d["line"], "moved": d["scores"] not in five} for d in rec["detail"]]
    missing, rule = c["evidence_missing"], rec["line_rule"]
    return {"rule": {"name": M.STRATEGIES[rule["strategy"]], "step": rule.get("step"), "keep": rule["keep"]}, "beside": [{"name": k, **pick(x, "lines", "coverage", "rule", "different")} for k, x in sorted((rec.get("beside") or {}).items(), key=lambda r: (r[0][0].isdigit(), r[0]))],
            "matches": [{"letter": letter, **pick(m["fixture"], "fixture_id", "home_team", "away_team", "league", "country", "kickoff_utc"), "score": s, "bookmakers": m["quality"]["bookmakers"], "price_age": m["quality"]["price_age_minutes"], "missing": m["quality"]["missing"], "lineups": "confirmed line-ups" in m["quality"]["known"], "gap": m["gap"]} for letter, m, s in zip("AB", rec["matches"], scores)],
            "lines": lines, "coverage": rec["coverage"], "miss": rec["miss"], "engines": [engine(k, rec["engines"][k]) for k in C.ENGINES],
            "alignment": {"same_pair": c["same_pair"]["count"], "same_pair_engines": c["same_pair"]["engines"], "available": len(c["answered"]), "shared_by_all": c["shared_lines"]["all_three"], "shared_by_two": c["shared_lines"]["two_of_three"], "between": c["shared_lines"]["between"], "high": c["high_confidence"], "level": level, "name": c["classification"]["name"], "why": c["classification"]["why"],
                          "shared_bookmakers": {k: len(v) for k, v in c["shared_bookmakers"].items()}, "so_far": pick((board.get("levels") or {}).get(level) or {}, "settled", "won", "range", "expected")},
            "quality": {"state": "Insufficient" if len(c["answered"]) < 3 else "Partial" if missing or c["conflicts"] else "Complete", "missing": missing, "conflicts": c["conflicts"]},
            "weaknesses": rec["weaknesses"], "fifth": rec["fifth_line"], "alternative": pick(rec["alternative_five"], "lines", "coverage", "rule", "different"), "likeliest_five": {"lines": five, "coverage": rec["line_rule"]["five_likeliest_coverage"]}, "every": rec["all_pairs"]}


def explained(rec, out, locked, dossier, answers, s):
    """The A to Z of one pick: [question, answer or list]. Only what a record says. A gap is said as a gap."""
    sel = rec.get("selection") or {}
    names, line = [S.named(f) for f in rec["fixtures"]], lambda x: " and ".join(x)
    pct = lambda x, n=1: f"{100*x:.{n}f}%"                                                                                # noqa: E731
    listed, open_, worked = (sel.get(k, out.get(o)) for k, o in (("listed", "listed"), ("open_senior_matches", "open_senior_matches"), ("worked_out", "worked_out")))
    compared, eligible, refused = sel.get("pairs_compared", out.get("pairs_compared")), sel.get("pairs_eligible", out.get("pairs_eligible")), sel.get("refused", out.get("refused")) or {}
    rows = [["How many matches were there?", f"{listed} listed for this Sydney day. {open_} were open senior matches. {worked} had three fresh price lists, enough earlier matches and at least two engines' forecasts, so they could be compared."],
            ["How many pairs were possible?", f"{open_*(open_ - 1)//2:,} from the open matches. All {compared:,} pairs of four different teams among the {worked} worked-out matches were compared, and {eligible:,} passed every check. There is no shortlist."],
            ["Which matches were left out, and why?", [f"{k}: {n}" for k, n in list(refused.items())[:12]] or "none"],
            ["Why these two?", f"{line(names)} have the highest chance of five lines together, {pct(rec['line_rule']['five_likeliest_coverage'], 2)} with the five likeliest. That is the only rule. Nothing is taken off or added for agreement, fame or age of the evidence."]]
    alt = sel.get("alternatives") or out.get("alternatives") or []
    rows.append(["Was a likelier pair rejected?", ("No. " if alt else "No other pair was eligible. ") + (f"The next best was {line(alt[0]['matches'])} with {pct(alt[0]['coverage'], 2)}." if alt else "")])
    for k in C.ENGINES:
        v = rec["engines"][k]
        if v.get("lines"):
            own = "the same pair" if k in rec["consensus"]["same_pair"]["engines"] else line(v["own_matches"]) if v.get("own_matches") else "no pair"
            rows.append([f"What did {k} say?", f"For this pair its five are {', '.join(line(x) for x in v['lines'])}, together {pct(v['coverage'])}. By itself it would have chosen {own}."])
        else:
            rows.append([f"What did {k} say?", f"No answer: {v.get('why')}. That is not counted as agreement."])
    for name in ai.SERVICES:
        some = [(a["match"], a["answer"], a["received"]) for x in answers.values() for n, a in x.items() if n == name]
        if some or name == "claude":
            rows.append([f"What did {ai.NAMES[name]} find?", [f"{m}: likely {', '.join(a['likely_scores'][:3])}. {a['how_the_favourite_could_fail']}" + "".join(f" {n['fact']} ({n['source']})" for n in a["news"][:3]) for m, a, _ in some] or "Nothing yet. No answer of this service is stored for these matches, and none is made up."])
    weights = [f"Match {letter} " + ", ".join(f"{k} {pct(m['shares'][k])}" for k in C.ENGINES)
               for letter, m in zip("AB", rec["matches"])]
    rows.append(["How were the engines weighted?", [*weights, (rec.get("weights") or s)["why"]]])
    rows.append(["How many goals were expected?", [f"{n}: {m['comparison']['engines']['V68']['expected_goals'][0]:.2f} to {m['comparison']['engines']['V68']['expected_goals'][1]:.2f}" for n, m in zip(names, rec["matches"])]])
    rows.append(["Why these exact scores?", "All 10,000 pairs of a score of match A and a score of match B were ranked. " + " ".join(f"Line {d['line']}: {line(d['scores'])}, {pct(d['chance_a'])} times {pct(d['chance_b'])} is {pct(d['chance'], 2)}." for d in rec["detail"])])
    f5 = rec["fifth_line"]
    swaps = f5 and (f5.get("swaps") or [{"in": f5["replacement"], "out": f5["original"]}])
    rows.append(["Are these the five likeliest?", "Yes. They cover both teams already, or other lines would have cost too much." if not f5 else
                 f"Not all. {'. '.join(line(x['in']['line']) + ' stands there instead of ' + line(x['out']['line']) for x in swaps)}. That is so the five do not all lean on one team. It costs {pct(f5['coverage_before'] - f5['coverage_after'], 2)} of chance and removes: {', '.join(k.replace(':', ' ') for k in f5['risk_removed']) or 'nothing'}."])
    shared = sorted((w for w in rec["weaknesses"] if S.shared_risk(rec, w)), key=lambda w: -w["ends_all"])
    top = shared[0] if shared else None
    rows.append(["What would break every line?", [f"{w['text']}. Risk to all five is {pct(w['ends_all'], 0)}" for w in shared[:6]] or "No shared risk was flagged."])
    spread = [m["comparison"]["engines"]["V68"]["entropy"] for m in rec["matches"]]
    rows.append(["Which match is less certain?", f"{names[spread.index(max(spread))]}: its chance is spread over more scores." + (f" The largest shared risk is in match {top['match']}." if top else "")])
    rows.append(["What was missing?", rec["consensus"]["evidence_missing"] + [f"{n}: {x}" for n, m in zip(names, rec["matches"]) for x in m["quality"]["missing"] if x not in S.MANDATORY] or "Every counted piece of evidence was there."])
    if dossier:
        gone = [f"{m['fixture'][side + '_team']}: " + ", ".join(str(a.get("name") or a["id"]) for a in p["absent"]) for m in dossier["matches"] for side in ("home", "away") for p in [(m.get("players") or {}).get(side) or {}] if p.get("absent")]
        rows.append(["Who was unavailable?", gone or [f"{S.named(m['fixture'])}: absence list {((m.get('players') or {}).get('absences') or {}).get('state') or 'not known'}. An empty list does not mean that everybody is fit." for m in dossier["matches"]]])
    rows.append(["When was it locked?", f"{notify.sydney(rec['issued'])} Sydney, from evidence received by {notify.sydney(rec['cutoff'])}. The first kickoff is {notify.sydney(rec['first_kickoff'])}. Seal {rec['sha256'][:16]}." if locked else "Not yet. This is a provisional view and can change until the lock."])
    return [{"q": q, "a": a} for q, a in rows]


def official(root, day, now, found=None):
    """V65's official double of the day, only from its own saved record."""
    v = R.official(root, day)
    if not v:
        import v65_early
        named = v65_early.nomination(day, Path(root))
        if named:
            return {"state": "named", "matches": [f"{g['home_team']} v {g['away_team']}" for g in named["games"]], "asked": named.get("asked")}
        return {"state": "none", "why": "V65 has no saved official double for this day yet"}
    state = R._official_state(v, found) if found else "pending"
    return {"state": state, "engine": v["engine"], "matches": [{"name": S.named(f), "kickoff": f["kickoff_utc"], "league": f.get("league") or f.get("competition")} for f in v["fixtures"]], "lines": v["lines"], "coverage": v["coverage"], "issued": v["issued"]}


def one_day(root, day, now, s, board, found):
    state, rec, g, out = day_state(root, day, now)
    locked = bool(rec and rec.get("sha256"))
    if locked:
        # The last preview can be hours older than the final comparison.
        slate = C.read(C.path_of(root, "slates", day)) or {}
        linked = C.intact(slate) and slate["sha256"] == rec.get("slate_sha256")
        cards = sorted(slate["matches"], key=lambda c: -c["five_scores"]) if linked else []
        out = {**rec["selection"], "at": rec["cutoff"], "candidates": cards}
    base = {"day": day, "state": state, "label": STATES[state], "helper": helper(root, day, rec), "official": official(root, day, now, found), "named": named_pairs(root, day, now, found), "seen": pick(out, "at", "listed", "open_senior_matches", "worked_out", "pairs_compared", "pairs_eligible", "why", "football") if out else None, "refused": (out or {}).get("refused"), "engines_now": (out or {}).get("engines"), "candidates": ((out or {}).get("candidates") or [])[:24],
            "timeline": ((C.read(C.folder(root)/"timeline"/f"{day}.json") or {}).get("changes") or [])[-14:][::-1]}
    if state not in ("off", "skipped", "invalid") and not locked:
        if rec:
            base["preview_expires"] = S.preview_expires(rec).isoformat()
        first, midnight = S.opens(root, day, now)
        if now < midnight:
            base["lock_at"] = (first if now < first else midnight).isoformat()
    if state == "invalid":
        base["why"] = ["The saved record failed its check, so its scores are withheld"]
    if state == "skipped":
        base["why"] = (C.read(C.path_of(root, "skips", day)) or {}).get("why")
    if rec is None:
        return base
    dossier = agents.dossier_of(root, day, rec)
    answers = {k: v for k, v in ai.answers(root, day).items() if k in {f["fixture_id"] for f in rec["fixtures"]}}
    sel = rec.get("selection") or {}
    extra = C.read(C.path_of(root, "comparisons", day, "lines")) if locked else None
    if extra and (not C.intact(extra) or extra.get("decision") != rec.get("sha256")):
        extra = None
    base.update(double=double(root, day, rec, g, board), locked=locked, issued=rec.get("issued"), cutoff=rec["cutoff"], first_kickoff=rec["first_kickoff"], id=rec.get("id"), seal=rec.get("sha256"), revision=rec.get("revision"), route=rec.get("route"), why_this=explained(rec, out, locked, dossier, answers, s),
                alternatives=(sel.get("alternatives") or (out or {}).get("alternatives") or [])[:8], rules=sel.get("other_rules"), moments=moments(root, day, rec, now) if locked else [], review=R.saved_review(root, rec, g) if locked else None, corrections=g.get("corrections") or [],
                ways=[{"name": k, "about": M.STRATEGIES.get(k) or f"line five may cost at most {100 - float(k[5:-1]):g}% of the chance", **pick(x, "lines", "coverage")} for k, x in ((extra or {}).get("strategies") or {}).items()], left_out=((extra or {}).get("left_out") or {}).get("pairs", [])[:15],
                research=[research(m, n, f["fixture_id"], answers) for m, n, f in zip(rec["matches"], (dossier or {}).get("matches") or (None, None), rec["fixtures"])], research_at=dossier and dossier["cutoff"])
    return base


def helper(root, day, rec):
    """What Claude found on the web for this day, its unofficial pick and how its finds compare with API-Football so far."""
    p, r = C.read(U.pick_path(root, day)), C.read(U.H.folder(root)/"results"/f"{day}.json") or {}
    fine = p if p and U.sound(p) else None
    shown = fine and {**pick(fine, "state", "why", "lines", "chances", "coverage", "made", "first_kickoff", "web_matches_in_the_pair", "same_pair_as_V68", "V68_coverage"), "matches": [{**pick(f, "home_team", "away_team", "league", "kickoff_utc"), "prices": m["prices"], "bookmakers": m.get("bookmakers"), "sites": m.get("sites")} for f, m in zip(fine.get("fixtures") or (), fine.get("matches") or ())],
                      "result": r.get("state") if r.get("pick") == fine["sha256"] else None, "scores": r.get("scores") if r.get("pick") == fine["sha256"] else None}
    return {"pick": shown, "damaged": bool(p) and fine is None, "finds": finds_of(root, day, (rec or {}).get("fixtures") or ()), "checks": [check.view(c) for c in check.cards(root, day)], "before_the_lock": pick((rec or {}).get("claude_check"), "state", "said") if (rec or {}).get("claude_check") else None}


def finds_of(root, day, fixtures):
    """What Claude found for these matches, one entry for each."""
    finds = []
    for f in fixtures:
        fid = f["fixture_id"]
        news, sheets = U.H.asks(root, day, fid, "news"), U.H.asks(root, day, fid, "line-ups")
        best = next((a for a in reversed(sheets) if a["found"]["state"] == "confirmed by two sites"), sheets[-1] if sheets else None)
        finds.append({"match": S.named(f), "teams": [f["home_team"], f["away_team"]], "news": news and {"received": news[-1]["received"], "absent": news[-1]["found"]["absent"], "opened": len(news[-1]["pages"])} or None,
                      "lineups": best and {"received": best["received"], **pick(best["found"], "state", "home", "away", "sites"), "opened": len(best["pages"])}, "real": pick(C.read(U.compared_path(root, day, fid, "line-ups")), "right", "of", "state", "said_absent_but_started"), "prices": pick(C.read(U.compared_path(root, day, fid, "prices")), "state", "apart", "shared_of_five", "five_likeliest", "minutes_between", "why")})
    return finds


# ------------------------------------------------------------------ V68's five for the pairs that others named

def named_pairs(root, day, now, found):
    """V68's five for V65's official pair and the owner's own pairs. A pair without one says why. No score of a damaged record."""
    out, answers = [], None
    try:
        rows = L.chosen(root, day, now)
    except (*C.BAD, OSError):
        return [{"title": "Named pairs", "state": "invalid", "label": STATES["invalid"], "matches": [], "why": ["The saved record of a named pair could not be read, so its scores are withheld"]}]
    for row in rows:
        base = {"track": row["track"], "title": L.TRACKS[row["track"]], "named_at": row["asked"], "matches": [{"name": x} for x in row["matches"]]}
        name, fixtures = row["name"], row["fixtures"]
        if fixtures is None:
            out.append({**base, "state": "waiting", "label": STATES["waiting"], "why": [row["why"]]})
            continue
        base["matches"] = [{"name": S.named(f), "kickoff_utc": f["kickoff_utc"], "league": f["league"]} for f in fixtures]
        base.update(opens=L.opens(day, row).isoformat(), closes=L.closes(row).isoformat())
        try:
            rec = L.saved(root, day, name)
            if L.made(rec) and not L.valid(rec):
                raise ValueError("it fails its own check")
        except ValueError:
            out.append({**base, "state": "invalid", "label": STATES["invalid"], "why": ["The saved record failed its check, so its scores are withheld"]})
            continue
        locked = L.made(rec)
        one = rec if locked else C.read(L.view_path(root, day, name)) or {}
        if not locked and (rec or now >= L.closes(row)):
            out.append({**base, "state": "none", "label": STATES["none"], "why": (rec or {}).get("why") or ["The deadline passed without a five"]})
            continue
        if not locked and one.get("status") == "provisional" and not (S.preview_expires(one) and now < S.preview_expires(one)):
            one = {"why": ["The provisional five had prices that are now too old. A new look follows"]}
        if not one.get("lines"):
            waits = (C.read(L.notes_path(root, day)) or {}).get(name) or {}
            out.append({**base, "state": "waiting", "label": STATES["waiting"], "why": [waits["why"]] if waits.get("why") and now >= L.opens(day, row) else one.get("why") or ["V68 has not looked at this pair yet"]})
            continue
        g = L.grade_of(root, day, name, rec) if locked else {}
        state = "provisional" if not locked else g.get("state") or "pending"
        state = "locked" if locked and state == "pending" and now < C.utc(rec["first_kickoff"]) else state
        v65 = L.rival(root, day, one, found) if locked else None
        theirs = {tuple(x) for x in v65["lines"]} if v65 and v65["same_pair"] else None
        scores, later = g.get("scores") or [None, None], L.moments(root, day, name, rec) if locked else []
        answers = ai.answers(root, day) if answers is None else answers
        dossier = L.dossier(root, day, name, one)
        base["matches"] = [{**x, "score": s, "bookmakers": m["quality"]["bookmakers"], "missing": m["quality"]["missing"]} for x, s, m in zip(base["matches"], scores, one["matches"])]
        done = locked and g.get("state") in R.DONE
        out.append({**base, "state": state, "label": STATES[state], "locked": locked, "issued": one.get("issued"), "cutoff": one.get("cutoff") or one.get("at"), "seal": (one.get("sha256") or "")[:16], "coverage": one["coverage"], "miss": one["miss"], "step": one["line_rule"]["step"], "claude": pick(one.get("claude_check"), "state", "said") if one.get("claude_check") else None,
                    "lines": [{"n": d["line"], "a": d["scores"][0], "b": d["scores"][1], "chance": d["chance"], "in_V65": None if theirs is None else tuple(d["scores"]) in theirs, "hit": g.get("line") == d["line"]} for d in one["detail"]],
                    "V65": v65 and {**pick(v65, "lines", "coverage", "same_pair", "state", "matches"), "not_in_V68": [x for x in v65["lines"] if x not in one["lines"]] if v65["same_pair"] else []},
                    "engines": [{"name": k, "coverage": one["engines"][k].get("coverage"), "lines": one["engines"][k].get("lines"), "why": one["engines"][k].get("why")} for k in C.ENGINES], "shared_by_all": one["consensus"]["shared_lines"]["all_three"], "missing": one["consensus"]["evidence_missing"],
                    "risks": sorted((w for w in one["weaknesses"] if S.shared_risk(one, w)), key=lambda w: -w["ends_all"])[:5], "second": pick(one["beside"]["6 to 10"], "lines", "coverage"), "moments": moments(root, day, rec, now, lambda t: L.moment_path(root, day, name, t)) if locked else [],
                    "review": {**pick(R.review(rec, g, None, later, None), "kind", "rank", "what_broke_the_lines", "notes", "explanation"), "scores": scores} if done else None,
                    "research": [research(m, n, f["fixture_id"], answers) for m, n, f in zip(one["matches"], (dossier or {}).get("matches") or (None, None), fixtures)], "research_at": dossier and dossier["cutoff"], "finds": finds_of(root, day, fixtures)})
    return out


def moments(root, day, rec, now, where=None):
    """``where``: gives the file of a moment when the pair is not V68's own."""
    out = []
    for name, minutes in C.STAGES.items():
        x, at = C.read(where(name) if where else S.stage_path(root, day, name)), C.utc(rec["first_kickoff"]) - C.timedelta(minutes=minutes)
        if x and (not C.intact(x) or x.get("day") != day or x.get("track") != name or
                  x.get("status") == "forecast" and not S.linked_stage(x, name, rec)):
            x = {"status": "invalid", "why": ["The check does not match the sealed decision."]}
        g = R.saved_grade(root, x) if where is None and x and x.get("status") == "forecast" else {}
        out.append({"name": name, "at": at.isoformat(), "state": (x or {}).get("status") or ("to come" if now < at + C.STAGE_WAIT else "not made"), "why": (x or {}).get("why"), "coverage": (x or {}).get("coverage"), "kept": (x or {}).get("kept_lines"), "lines": (x or {}).get("lines"), "moved": (x or {}).get("moved"), "result": g.get("state")})
    return out


# ------------------------------------------------------------------ one match

def plain_view(q):
    v = M.X.view(q)
    return {"result": v["result"], "goals": v["expected_goals"], "top": v["top"][:3], "both": v["both_score"], "over": v["over"]["2.5"]}


def research(m, d, fid, answers):
    """Everything about one match: the engines beside each other, the grid, both teams, players, prices and courses."""
    grids = {**{k: x for k, x in m["engines"].items()}, **{k: x for k, x in m["benchmarks"].items() if k in ALL}, "V68": m["grid"]}
    v = M.X.view(m["grid"])
    out = {"name": S.named(m["fixture"]), "fixture": m["fixture"], "models": [{"name": k, **(plain_view(grids[k]) if grids.get(k) is not None else {"why": m["why_not"].get(k) or "no answer"})} for k in ALL], "apart": m["comparison"]["distance"], "grid": [[round(float(x), 4) for x in row[:6]] for row in m["grid"][:6]],
           "view": {"result": v["result"], "goals": v["expected_goals"], "both": v["both_score"], "home_clean": v["home_clean_sheet"], "away_clean": v["away_clean_sheet"], "home_goals": v["home_goals"], "away_goals": v["away_goals"], "over": m["comparison"]["engines"]["V68"]["over"], "top": v["top"][:10], "likeliest": v["likeliest"]},
           "range_80": m.get("range_80"), "rates": m.get("rates"), "quality": m["quality"], "ai": [{"service": ai.NAMES[k], **pick(a, "model", "received", "searched_the_web", "sources_dropped", "answer")} for k, a in (answers.get(fid) or {}).items()]}
    if not d:
        return {**out, "dossier": None}
    p, c, price, move = d.get("players") or {}, d.get("courses") or {}, d.get("prices") or {}, d.get("movement") or {}
    strength = (d.get("strength") or {}).get("teams") or [None, None]
    teams = [{"team": t["team"], "here": t["here"], "known": t["matches_known"], "windows": {k: pick(x, "matches", "won", "drawn", "lost", "scored", "conceded", "clean_sheets", "without_a_goal", "both_scored", "over_2_5") for k, x in t["last"].items()}, "home": pick(t["home"], "matches", "won", "drawn", "lost", "scored", "conceded"), "away": pick(t["away"], "matches", "won", "drawn", "lost", "scored", "conceded"),
              "season": pick(t["this_season"], "matches", "won", "drawn", "lost", "scored", "conceded"), "comeback": t["last"].get("50", t["last"].get("20", {})).get("behind_at_half_time"), "ahead": t["last"].get("50", t["last"].get("20", {})).get("ahead_at_half_time"), "usual": t["usual_scores"][:4], "rest": t["rest_days"], "busy": t["matches_in_7_14_28_days"], "schedule": t["schedule"],
              "attack": st and st["attack"], "defence": st and st["defence"], "stronger": st and st["against_stronger"], "weaker": st and st["against_weaker"], "table": st and st.get("table"), "measured": {k: v for k, v in x.items() if k not in ("source",)}} for t, st, x in zip(d["teams"], strength, d["measured"])]
    squad = lambda side: (lambda x: {"lineup": x.get("lineup"), "formation": x.get("formation"), "usual": max(x["usual_formations"], key=x["usual_formations"].get) if x.get("usual_formations") else None, "absent": [{"name": a.get("name") or a["id"], "state": a.get("state"), "reason": a.get("reason")} for a in x.get("absent") or ()][:14],          # noqa: E731
                                     "players": [pick(r, "name", "id", "position", "start_chance", "minutes", "goals", "assists", "absence") for r in (x.get("players") or ())[:16]]})(p.get(side) or {})
    return {**out, "dossier": {"teams": teams, "meetings": pick(d["meetings"], "known", "last_10", "latest", "older_than_two_years", "note"), "absences": p.get("absences"), "home": squad("home"), "away": squad("away"),
                               "prices": pick(price, "why", "bookmakers", "rates_said_by_prices", "outliers", "capped", "largest_move_without_one", "exact_scores_against_other_markets", "distance_from_middle", "almost_the_same", "not_offered", "handicaps"), "movement": move, "courses": {k: v for k, v in c.items() if k != "seeds"},
                               "families": {k: {"top": x["top"][:3], "apart": x["distance_from_the_grid_in_use"]} for k, x in (d.get("score_models") or {}).items() if isinstance(x, dict) and "top" in x}, "findings": d["findings"], "not_collected": d["not_collected"]}}


# ------------------------------------------------------------------ the record, the experiments and the machinery

def record(root, board):
    rows = []
    for path in sorted((C.folder(root)/"decisions").glob("????-??-??.json"), reverse=True)[:200]:
        rec = C.read(path) or {}
        if S.valid(rec) and rec["day"] == path.stem and rec["track"] == C.MAIN:
            g = R.saved_grade(root, rec)
            rows.append({"day": path.stem, "matches": [S.named(f) for f in rec["fixtures"]], "leagues": [f["league"] for f in rec["fixtures"]], "kickoffs": [f["kickoff_utc"] for f in rec["fixtures"]], "lines": rec["lines"], "coverage": rec["coverage"], "level": rec["consensus"]["classification"]["name"], "state": g.get("state") or "pending", "scores": g.get("scores"), "line": g.get("line"), "issued": rec["issued"], "seal": rec["sha256"][:16]})
    study = C.read(agents.STUDY) or {}
    return {"board": {k: v for k, v in board.items() if k != "outside_ai"}, "outside_ai": board.get("outside_ai") or {}, "history": rows, "skipped": [{"day": p.stem, "why": (C.read(p) or {}).get("why")} for p in sorted((C.folder(root)/"skips").glob("????-??-??.json"), reverse=True)[:60]], "protocol": C.read(C.folder(root)/"protocol.json"),
            "replay": study and {**pick(study, "matches", "from", "to", "made", "kind"), "engines": {k: pick(v, "log_loss", "in_five", "exact", "gain_on_v65") for k, v in study["engines"].items()}, "doubles": {k: v.get("the_days_pair") for k, v in (study.get("best_pairs") or {}).items() if isinstance(v, dict)}, "pool": study.get("pool_size")}}


def system(root, now, s):
    rows = []
    for a, (n, name, kind, every, duty, influence) in agents.AGENTS.items():
        r = C.read(agents.report_path(root, a)) or {}
        rows.append({"id": a, "n": n, "name": name, "kind": kind, "every": every, "duty": duty, "influence": influence, "state": agents.liveness(r, now), **{k: r.get(k) for k in ("version", "last_success", "next_run", "finished", "seconds", "summary", "matches", "error", "requests", "dollars", "runs", "failures")},
                     "findings": (r.get("findings") or [])[:12], "missing": (r.get("missing") or [])[:12], "sources": r.get("sources") or [], "advice": r.get("recommendations") or [], "problems": (r.get("problems") or [])[:8]})
    base, health = C.folder(root), (C.read(agents.report_path(root, "system-health")) or {}).get("evidence") or {}
    state, asked = C.read(ai.state_path(root)) or {}, (C.read(agents.report_path(root, "data-collection")) or {}).get("evidence") or {}
    used = C.read(base/"usage"/f"{C.utc(now).date().isoformat()}.json") or {}
    services = dict(state.get("services") or {})
    for agent in ("claude-research", "outside-ai"):
        report = C.read(agents.report_path(root, agent)) or {}
        for name, row in ((report.get("evidence") or {}).get("services") or {}).items():
            if row.get("state") == "switched off":
                services[name] = {**services.get(name, {}), **row}
            else:
                services.setdefault(name, row)
    return {"agents": sorted(rows, key=lambda r: r["n"]), "ai": [{"name": ai.NAMES[k], **pick(services.get(k) or {"state": "not asked yet"}, "state", "model", "last_answer", "answers", "retry_at", "missing", "checked")} for k in ai.SERVICES], "ai_spent": state.get("spent") or {}, "claude_today": ai.day_record(root, now.date().isoformat()), "ai_questions": ai.PER_DAY,
            "api": {"account": asked.get("account"), "own_used": used.get("sent", 0), "own_limit": collector.PER_DAY, "by": used.get("by") or {}, "faults": asked.get("faults") or [], "why_not": asked.get("why_not"), "newest_fixture_list": health.get("newest_fixture_list")},
            "helper": {**pick(C.read(U.H.state_path(root)) or {}, "state", "checked", "retry_at"), "record": U.record(root)}, "database": C.read(base/"database.json"), "records": {k: sum(1 for _ in (base/k).rglob("*.json")) for k in ("decisions", "named", "pairs", "pair_moments", "pair_results", "stages", "engines", "slates", "comparisons", "dossiers", "results", "reviews", "skips", "ai", "helper", "bookmakers", "lineups", "injuries")}, "bytes": health.get("bytes"),
            "integrity": pick(C.read(agents.report_path(root, "data-integrity")) or {}, "summary", "problems", "finished"), "auditor": pick(C.read(agents.report_path(root, "independent-auditor")) or {}, "summary", "problems", "finished"), "telegram": {"mode": (health.get("telegram") or {}).get("mode") or "dry run", "log": [pick(r, "kind", "text", "written", "state") for r in notify.log(root, 12)]},
            "code": S.CODE, "ran": health.get("code"), "revision": health.get("revision"), "version": C.VERSION, "mode": C.mode(root), "weights": pick(s, "weights", "matches", "training_cutoff", "why", "lines", "range_when_days_are_drawn_again", "sha256"), "rollback": health.get("rollback") or "repository variable V68_ENGINE=off, or data/v68/switch.json to off",
            "candidate": next((C.read(p) for p in sorted((base/"candidates").glob("*.json"), reverse=True)), None)}


def usable(day):
    try:
        return C.date.fromisoformat(str(day)).isoformat()
    except ValueError:
        return None


def first_shown(root, now):
    """The day the page opens with: the nearest one whose matches are not over."""
    today = max(C.sydney_day(now), C.FIRST_DAY)
    for d in (today, C.later(today, 1)):
        rec = C.path_of(root, "decisions", d)
        if not rec.exists() or day_state(root, d, now)[0] not in set(R.CLOSED) - {"invalid"}:
            return d
    return today


def payload(root, now=None, day=None):
    """Everything the page shows for one day, in plain values that are valid JSON."""
    root, now = Path(root), C.utc(now or datetime.now(timezone.utc))
    day = usable(day) or first_shown(root, now)
    key, at = (str(root), day), time.monotonic()
    with _LOCK:
        held = _CACHE.get(key)
        if held and at - held[0] < KEEP and held[2] == C.sydney_day(now) and (held[3] is None or now < held[3]):
            return {**held[1], "now": now.isoformat()}
    s, board = C.settings(root), C.read(C.folder(root)/"scoreboard.json") or {}
    found = R.Scores(root, now)
    out = {"now": now.isoformat(), "today": C.sydney_day(now), "first_day": C.FIRST_DAY, "mode": C.mode(root), "version": C.VERSION, "days": days(root, now, day), "day": one_day(root, day, now, s, board, found), "ahead": [ahead(root, d, now) for d in (C.later(C.sydney_day(now), n) for n in range(7)) if d >= C.FIRST_DAY], "record": record(root, board), "system": system(root, now, s), "states": STATES, "site": SITE}
    out = clean(out)
    out["mark"] = C.digest({k: v for k, v in out.items() if k != "now"})[:20]
    with _LOCK:
        if len(_CACHE) > 12:
            _CACHE.clear()
        expiry = min((C.utc(d["preview_expires"]) for d in (out["day"], *out["ahead"]) if d.get("preview_expires")), default=None)
        _CACHE[key] = at, out, C.sydney_day(now), expiry
    return out


def ahead(root, day, now):
    state, rec, _, out = day_state(root, day, now)
    expires = S.preview_expires(rec).isoformat() if state in ("ready", "provisional") else None
    return {"day": day, "state": state, "label": STATES[state], "preview_expires": expires, "matches": rec and [S.named(f) for f in rec["fixtures"]], "kickoffs": rec and [f["kickoff_utc"] for f in rec["fixtures"]], "coverage": rec and rec["coverage"], "level": rec and rec["consensus"]["classification"]["name"], "open": out.get("open_senior_matches"), "worked": out.get("worked_out"), "at": out.get("at"), "football": (out.get("football") or [])[:2] if rec is None else None}


def clean(x):
    """The same with every number finite, so that a browser can read it."""
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if hasattr(x, "item"):
        x = x.item()
    return None if isinstance(x, float) and not math.isfinite(x) else x


def _component():
    global _COMPONENT
    if _COMPONENT is None:
        import streamlit.components.v1 as components
        _COMPONENT = components.declare_component("ziczac_v68", path=str(WEB))
    return _COMPONENT


def render(st, root):
    st.markdown(PAGE_CSS, unsafe_allow_html=True)
    asked = st.session_state.get("ziczac_v68")
    asked = asked if isinstance(asked, dict) else {}
    try:
        data = payload(root, day=asked.get("day") or st.query_params.get("date"))
    except Exception as exc:  # noqa: BLE001  the page says that it could not read the records, and nothing else breaks
        data = {"problem": f"The saved V68 records could not be read ({type(exc).__name__}). The page tries again in a minute.", "mark": "problem", "now": datetime.now(timezone.utc).isoformat()}
    if asked.get("have") and asked["have"] == data["mark"]:
        data = {"same": True, "mark": data["mark"], "now": data["now"]}
    _component()(data={**data, "answers": asked.get("at")}, section=str(st.query_params.get("section", "")), key="ziczac_v68", default=None)


__all__ = ["payload", "render"]
_ = D
