"""Telegram messages of V68. They are written and logged, and sent only when the owner has named a place for them.

Without ``TELEGRAM_BOT_TOKEN``, ``TELEGRAM_CHAT_ID`` and the repository variable ``V68_TELEGRAM=send`` every message stays a dry run
in ``data/v68/telegram``: the exact text, and that nothing left the project. One event gives one message, whatever runs twice.
The token is never written, and a fault is logged as a word.
"""
from html import escape
import re

import requests

import v68_config as C
import v68_results as R
import v68_select as S

SITE = "https://ziczacscorepredict-ai.streamlit.app/?view=v68"
PER_DAY, TRIES = 20, 5
LABEL = "TESTING engine, not the official pick"


def folder(root):
    return C.folder(root)/"telegram"


def sydney(value):
    return C.utc(value).astimezone(C.SYDNEY).strftime("%a %d %b %H:%M")


def mode(env):
    if str(env.get("V68_TELEGRAM") or "").strip().lower() != "send":
        return "dry run"
    return "send" if env.get("TELEGRAM_BOT_TOKEN") and env.get("TELEGRAM_CHAT_ID") else "no destination"


def pair_text(rec):
    lines = [f"{'AB'[i]}: {escape(f['home_team'])} v {escape(f['away_team'])}, {sydney(f['kickoff_utc'])}" for i, f in enumerate(rec["fixtures"])]
    lines += ["", *[f"{n}. {a} and {b}" for n, (a, b) in enumerate(rec["lines"], 1)], "", f"All five together: {rec['coverage']:.1%}. They miss with {rec['miss']:.0%}"]
    return lines + [f"Alignment: {rec['consensus']['classification']['name']}, {rec['consensus']['same_pair']['count']} of 3 engines chose this pair"]


def message(kind, day, lines):
    return "\n".join([f"<b>ZicZac Predict AI</b> · V68", f"<b>{escape(kind)}</b> · {day} Sydney", LABEL, "", *lines, "", SITE])


def events(root, now):
    """[(event id, kind, text)] of everything that is worth a message now. The id makes a second one impossible."""
    out, today = [], C.sydney_day(now)
    for day in (C.later(today, n) for n in (-2, -1, 0, 1)):
        if day < C.FIRST_DAY:
            continue
        try:
            rec = S.decision(root, day)
            if rec and (not S.valid(rec) or rec["track"] != C.MAIN):
                raise ValueError("invalid decision")
        except ValueError:
            out.append((f"{day}-damaged", "Record failed its check", message("Record failed its check", day, ["The saved forecast was changed after it was saved. Its scores are withheld."])))
            continue
        if rec is None:
            none = C.read(C.path_of(root, "skips", day))
            if none:
                out.append((f"{day}-no-pick", "No qualified pick", message("No qualified pick", day, [escape(x) for x in none["why"]])))
            changes = (C.read(C.folder(root)/"timeline"/f"{day}.json") or {}).get("changes") or []
            if len(changes) > 1 and changes[-1]["what"] == "another pair" and C.midnight(day) - now < C.timedelta(hours=6):
                c = changes[-1]
                out.append((f"{day}-change-{C.digest(c)[:10]}", "Provisional pair changed", message("Provisional pair changed", day, [*(escape(m) for m in c["matches"]), "Not locked yet. It can change again."])))
            continue
        out.append((f"{day}-lock", "Testing prediction locked", message("Testing prediction locked", day, [f"Locked {sydney(rec['issued'])}", "", *pair_text(rec)])))
        level = rec["consensus"]["classification"]["level"]
        if level in ("exceptional", "high"):
            out.append((f"{day}-{level}", rec["consensus"]["classification"]["name"], message(rec["consensus"]["classification"]["name"], day, [*pair_text(rec), "More agreement has not been shown to mean more hits."])))
        for stage in C.STAGES:
            s = C.read(S.stage_path(root, day, stage)) or {}
            if S.linked_stage(s, stage, rec) and all("confirmed line-ups" in m["quality"]["known"] for m in s["matches"]):
                out.append((f"{day}-lineups", "Line-ups confirmed", message("Line-ups confirmed", day, [f"{S.named(m['fixture'])}: both elevens are out" for m in s["matches"]] + [f"The same calculation now keeps {s['kept_lines']} of the 5 locked lines. The lock stays as it is."])))
                break
        g = R.saved_grade(root, rec)
        if g.get("state") in R.DONE:
            word = "Double 5 won" if g["state"] == "won" else "Double 5 lost"
            out.append((f"{day}-result-{'-'.join(g['scores'])}", word, message(word, day, [f"{S.named(f)}: {s}" for f, s in zip(rec["fixtures"], g["scores"])] + ([f"Line {g['line']} came in"] if g["line"] else ["None of the five lines came in"]))))
    board = C.read(C.folder(root)/"scoreboard.json") or {}
    done = [h for h in (board.get("main") or {}).get("history") or () if h["day"] == C.later(today, -1)]
    if done:
        m = board["main"]
        out.append((f"{done[-1]['day']}-report", "Daily report", message("Daily report", done[-1]["day"], [f"V68 so far: {m['won']} of {m['settled']} won, {m['expected']:.1f} expected", f"Matches compared: {board['matches']['matches']}"])))
    for path in (C.folder(root)/"agents").glob("*.json"):
        r = C.read(path) or {}
        if r.get("failures", 0) >= 3:
            out.append((f"{today}-worker-{path.stem}", "Worker fault", message("Worker fault", today, [f"{escape(str(r.get('name') or path.stem))} failed {r['failures']} times in a row: {escape(str(r.get('error') or ''))[:160]}"])))
    return out


def run(root, now, env, post=None):
    """Write each new message once, and send what may be sent. Returns counts."""
    how, now, made, sent, faults = mode(env), C.utc(now), 0, 0, []
    for name, kind, text in events(root, now):
        path = folder(root)/f"{re.sub(r'[^A-Za-z0-9_.-]', '-', name)[:120]}.json"
        if not path.exists():
            made += C.write(path, {"id": name, "kind": kind, "text": text, "written": now.isoformat(), "state": "dry run" if how != "send" else "waiting", "tries": 0}, once=True)
    if how == "send":
        rows = [(p, C.read(p)) for p in sorted(folder(root).glob("*.json"))]
        today = sum(1 for _, r in rows if r and str(r.get("sent") or "")[:10] == now.date().isoformat())
        for path, r in rows:
            if not r or r["state"] != "waiting" or r["tries"] >= TRIES or today + sent >= PER_DAY or r.get("next_try") and now < C.utc(r["next_try"]):
                continue
            r["tries"] += 1
            try:
                got = (post or requests.post)(f"https://api.telegram.org/bot{env['TELEGRAM_BOT_TOKEN']}/sendMessage", json={"chat_id": env["TELEGRAM_CHAT_ID"], "text": r["text"], "parse_mode": "HTML", "disable_web_page_preview": True}, timeout=15)
                got.raise_for_status()
                r.update(state="sent", sent=now.isoformat())
                sent += 1
            except Exception as exc:  # noqa: BLE001  the address holds the token, so only the kind of fault is kept
                r.update(fault=type(exc).__name__, next_try=(now + C.timedelta(minutes=2**r["tries"])).isoformat(), state="given up" if r["tries"] >= TRIES else "waiting")
                faults.append(type(exc).__name__)
            C.write(path, r)
    return {"mode": how, "new_messages": made, "sent": sent, "faults": faults}


def log(root, most=30):
    rows = [r for p in folder(root).glob("*.json") for r in [C.read(p)] if r]
    return sorted(rows, key=lambda r: r["written"], reverse=True)[:most]


__all__ = ["LABEL", "events", "log", "message", "mode", "run"]
