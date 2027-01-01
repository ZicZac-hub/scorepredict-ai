"""Checks V69's model against its saved answers, from the repository's own stored results. Reads only. Run it from the repository's folder.

    python research/v69/check.py --replay                          1 January to 18 November 2026 again, compared with golden_cards_2026.csv
    python research/v69/check.py --day 2027-01-03 --book Bet365    a rehearsal with what is stored now. Never a pick
"""
import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import v69_data as D                                                           # noqa: E402
import v69_model as N                                                          # noqa: E402


def replay(root):
    rows = D.history(root, datetime.now(timezone.utc))
    x, frozen = N.walk(rows), N.settings()
    saved = {r["day"]: r for r in csv.DictReader(open(HERE/"golden_cards_2026.csv", encoding="utf-8"))}
    refused = set(json.loads((HERE/"golden_refused_leagues.json").read_text(encoding="utf-8")))
    days, cards, won, same, other = {}, 0, 0, 0, []
    for r in rows:
        day = N.match_day(r[1])
        if "2026-01-01" <= day < "2026-11-19" and r[7] not in refused and N.enough_history(x[r[2]]):
            days.setdefault(day, []).append(r)
    for day, m in sorted(days.items()):
        if len(m) < N.LEAST_MATCHES:
            continue
        q, _ = N.score_tables([x[r[2]] for r in m], frozen)
        _, top = N.choose(q, [r[3] for r in m], [r[4] for r in m], [r[1] for r in m])
        a, b = (m[k] for k in top["matches"])
        lines = " | ".join(f"{s[0]}-{s[1]} & {t[0]}-{t[1]}" for s, t, _ in top["lines"])
        old = saved.get(day) or {}
        good = (old.get("fixture_a"), old.get("fixture_b"), old.get("lines")) == (str(a[2]), str(b[2]), lines)
        cards, won, same = cards + 1, won + N.grade(top["lines"], a[5:7], b[5:7]), same + good
        other += [] if good else [day]
    return {"stored_results": len(rows), "cards": cards, "won": won, "identical_to_saved": same, "different_days": other, "expected": "320 cards, 53 won, 320 identical"}


def rehearsal(root, day, books):
    now = datetime.now(timezone.utc)
    card, best, use, counts, _ = D.look(root, day, now, books)

    def say(c):
        return c and {"matches": [f"{use[i]['home']} v {use[i]['away']} ({use[i].get('country')}, {use[i]['league']})" for i in c["matches"]], "chance": round(c["chance"], 4),
                      "lines": [f"{s[0]}-{s[1]} & {t[0]}-{t[1]}: {p:.2%}" for s, t, p in c["lines"]], "offer": c["offer"]}
    return {"rehearsal_only": True, "day": day, "made": now.isoformat(), "counts": counts, "card": say(card), "best_of_every_league": say(best)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--root", type=Path, default=HERE.parents[1]/"data")
    p.add_argument("--replay", action="store_true")
    p.add_argument("--day")
    p.add_argument("--book", action="append", help="a bookmaker the owner uses, as the provider writes it. May be given more than once")
    a = p.parse_args()
    if a.replay:
        print(json.dumps(replay(a.root), indent=1))
    if a.day:
        print(json.dumps(rehearsal(a.root, a.day, a.book), indent=1, ensure_ascii=False))
