"""One live check of the Claude helper with four real questions. On this branch only, never merged. Prints what the checks keep. No key."""
import json, os, tempfile
from datetime import datetime, timezone
from pathlib import Path
import v68_helper as H
FIX = {"millwall": {"fixture_id": "1563376", "kickoff_utc": "2027-01-01T12:30:00+00:00", "home_team": "Millwall", "away_team": "Wolves", "home_team_id": "58", "away_team_id": "39", "league": "Championship", "country": "England"},
       "gharraf": {"fixture_id": "1628089", "kickoff_utc": "2026-12-31T13:30:00+00:00", "home_team": "Gharraf", "away_team": "Al-Karma", "home_team_id": "26600", "away_team_id": "25063", "league": "Iraqi League", "country": "Iraq"}}
USE = []
_request = H.request
def watched(*a, **k):
    got = _request(*a, **k); USE.append({k: v for k, v in (got.get("usage") or {}).items() if v}); return got
H.request = watched
real, seen = H.converse, {}
def talk(key, kind, text, post):
    try:
        out = real(key, kind, text, post)
    except Exception as exc:
        r = getattr(exc, "response", None)
        seen[text] = {"fault": type(exc).__name__, "status": getattr(r, "status_code", None), "said": (r.text[:600] if r is not None else str(exc)[:300])}
        raise
    seen[text] = {"answer": out[0][:2500], "model": out[4], "dollars": out[2], "searches": out[3], "pages": {u: [len(p["text"]), p["retrieved_at"]] for u, p in out[1].items()}}
    return out
H.converse = talk
root = Path(tempfile.mkdtemp())/"data"; key = os.environ["ANTHROPIC_API_KEY"].strip(); clock = lambda: datetime.now(timezone.utc)
FIX["costa"] = {"fixture_id": "1667379", "kickoff_utc": "2026-12-31T02:00:00+00:00", "home_team": "CS Cartagines", "away_team": "Deportivo Saprissa", "home_team_id": "820", "away_team_id": "816", "league": "Primera División", "country": "Costa Rica"}
jobs = [(k, "2026-12-31", FIX[m], 1) for k, m in (x.split(":") for x in os.environ["JOBS"].split(","))]
for q in jobs:
    states, paid = H.ask_many(root, [q], key, clock)
    text = H.ASK[q[0]].format(match=H.match_text(q[2])); a = (H.asks(root, q[1], q[2]["fixture_id"], q[0]) or [None])[-1]
    print("CHECK " + json.dumps({"kind": q[0], "match": q[2]["home_team"], "state": list(states.values()), "dollars": round(paid, 4), "seconds": a and a["seconds"], "raw": seen.get(text), "found": a and a["found"], "left_out": a and a["left_out"]}, ensure_ascii=False).replace(key, "***"), flush=True)
print("USAGE " + json.dumps(USE))
print("TOTAL", H.spent(root, clock().date().isoformat()))
