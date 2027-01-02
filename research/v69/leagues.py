"""What other leagues would have done for V69: the daily card of 2025 and 2026 again, from stored results, without odds. Reads only.

    python research/v69/leagues.py                              the owner's list today
    python research/v69/leagues.py --add 186,233,288            the list without these leagues and with them, day by day
    python research/v69/leagues.py --least 10                   the same cards at or above this stated chance, and those below it

It changes no setting. The leagues themselves are changed with ``python v69_worker.py --leagues``. A replay is never a live result, and it
does not know whether a bookmaker priced the match. The score corrections were fitted on 2025, the same for every list compared here.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import v69_data as D                                                           # noqa: E402
import v69_model as N                                                          # noqa: E402
import v69_results as R                                                        # noqa: E402


def cards(rows, x, frozen, leagues, first, end):
    """{day: (won, stated chance)} of the best pair of these leagues."""
    days, out = {}, {}
    for r in rows:
        day = N.match_day(r[1])
        if first <= day < end and r[7] in leagues and N.enough_history(x[r[2]]):
            days.setdefault(day, []).append(r)
    for day, m in sorted(days.items()):
        if len(m) >= N.LEAST_MATCHES:
            q, _ = N.score_tables([x[r[2]] for r in m], frozen)
            _, top = N.choose(q, [r[3] for r in m], [r[4] for r in m], [r[1] for r in m])
            if top:
                a, b = (m[k] for k in top["matches"])
                out[day] = bool(N.grade(top["lines"], a[5:7], b[5:7])), top["chance"]
    return out


def say(c):
    won = sum(w for w, _ in c.values())
    return {"cards": len(c), "won": won, "won_per_100": round(100*won/len(c), 1) if c else None, "stated_per_100": round(100*sum(p for _, p in c.values())/len(c), 1) if c else None,
            "range_per_100": [round(100*v, 1) for v in R.wilson(won, len(c)) or ()], "longest_losing_run": R.longest_loss([w for w, _ in c.values()])}


def split(c, least):
    """The cards at or above a stated chance in percent, and those below it, of each year."""
    out = {}
    for year in ("", *sorted({d[:4] for d in c})):
        for name, high in ((f"{least:g}% or more", True), (f"below {least:g}%", False)):
            out[f"{year or 'all'}, {name}"] = say({d: v for d, v in c.items() if d.startswith(year) and (v[1] >= least/100) == high})
    return out


def study(root, add, first="2025-01-01", end="2027-01-02", least=None):
    rows = D.history(root, datetime.now(timezone.utc))
    x, frozen = N.walk(rows), N.settings()
    mine = {v["id"] for v in json.loads((Path(root)/"v69/settings.json").read_text(encoding="utf-8"))["leagues"]}
    mine -= add
    now = cards(rows, x, frozen, mine, first, end)
    out = {"replay": True, "days": [first, end], "list_without_them" if add else "list_today": {"leagues": len(mine), **say(now)}}
    if least is not None:
        out["split"] = split(now, least)
    if add:
        new = cards(rows, x, frozen, mine | add, first, end)
        both = [d for d in now if d in new]
        gained, lost = sum(new[d][0] and not now[d][0] for d in both), sum(now[d][0] and not new[d][0] for d in both)
        out["with_them"] = {"leagues": sorted(add), **say(new)}
        out["same_days"] = {"days": len(both), "gained": gained, "lost": lost, "p": R.exact_test(gained, lost), "gain_95_per_100": [round(100*v, 1) for v in R.gain_interval(gained, lost, len(both)) or ()]}
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--root", type=Path, default=HERE.parents[1]/"data")
    p.add_argument("--add", default="", help="the provider's league numbers, separated by commas")
    p.add_argument("--first", default="2025-01-01")
    p.add_argument("--end", default="2027-01-02", help="the first day that is not counted")
    p.add_argument("--least", type=float, help="a stated chance in percent: show the cards at or above it apart from those below it")
    a = p.parse_args()
    print(json.dumps(study(a.root, {int(v) for v in a.add.split(",") if v.strip()}, a.first, a.end, a.least), indent=1))
